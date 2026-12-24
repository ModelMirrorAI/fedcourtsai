"""The decision-below join: a SCOTUS petition's lower-court ruling on CourtListener.

Every test is offline: the client's transport is an ``httpx.MockTransport``
routing on the request path and query, so the join exercises the real client
(its governor, its retries, its path construction) with no network. The
payloads are trimmed to the fields CourtListener's v4 serializers carry.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import date
from pathlib import Path
from typing import Any

import httpx
import pytest
import yaml
from typer.testing import CliRunner

import fedcourtsai.cli as cli_module
from fedcourtsai import corpus, provision
from fedcourtsai.courtlistener import CourtListenerClient, RateLimiter, default_rate_limiter
from fedcourtsai.pipeline import decision_below
from fedcourtsai.pipeline.decision_below import (
    MAX_ENTRY_DOCKETS,
    MAX_ENTRY_PAGES,
    MAX_FILL_CASES,
    MAX_LOWER_NUMBERS,
    MAX_OPINIONS,
    MAX_REQUESTS_PER_CASE,
    MAX_SAMPLE,
    MAX_SEARCH_REQUESTS,
    CaseInput,
    ClusterMatch,
    LowerCourtFacts,
    appellate_core,
    docket_document,
    facts_for_row,
    fill_candidates,
    fill_decision_below,
    html_text,
    lower_court_facts,
    match_case,
    match_cases,
    number_names,
    opinion_document,
    opinion_text,
    read_entry,
    read_rehearing,
    sample_rows,
    split_lower_numbers,
    unmapped_class,
)
from fedcourtsai.pipeline.documents import LOWER_COURT_KINDS
from fedcourtsai.schemas import Stage
from tests.workflow_argv import command_argv

_BASE = "https://www.courtlistener.com/api/rest/v4/"
_JUDGMENT = date(2025, 4, 9)
_DOCKETED = date(2025, 7, 28)


def _link(resource: str, ident: int | str) -> str:
    return f"{_BASE}{resource}/{ident}/"


def _payload(**overrides: Any) -> dict[str, Any]:
    """A supremecourt.gov cert docket JSON, trimmed to the lower-court fields."""
    payload: dict[str, Any] = {
        "CaseNumber": "25-100 ",
        "DocketedDate": "July 28, 2025",
        "LowerCourt": "United States Court of Appeals for the Fifth Circuit",
        "LowerCourtCaseNumbers": "(24-50496)",
        "LowerCourtDecision": "April 9, 2025",
        "ProceedingsandOrder": [],
    }
    payload.update(overrides)
    return payload


def _facts(**overrides: Any) -> LowerCourtFacts:
    return lower_court_facts(_payload(**overrides))


# --- reading the SCOTUS docket ---------------------------------------------------


def test_lower_court_facts_reads_the_served_fields() -> None:
    facts = lower_court_facts(
        _payload(
            LowerCourtCaseNumbers="(24-812, 24-901, 24-2901)",
            LowerCourtRehearingDenied="September 2, 2025",
        )
    )
    assert facts.scotus_docket_number == "25-100"
    assert facts.scotus_docketed == _DOCKETED
    assert facts.court_id == "ca5"
    assert facts.docket_numbers == ["24-812", "24-901", "24-2901"]
    assert facts.judgment_date == _JUDGMENT
    assert facts.rehearing_denied == date(2025, 9, 2)


def test_lower_court_facts_tolerates_absent_and_unparseable_values() -> None:
    facts = lower_court_facts({"LowerCourt": "  ", "LowerCourtDecision": "sometime"})
    assert facts.court_name is None
    assert facts.court_id is None
    assert facts.docket_numbers == []
    assert facts.judgment_date is None


@pytest.mark.parametrize(
    "served",
    [
        "April 9, 2025 <br>Rule 12.4",
        "April 9, 2025<br>Rule 12.4",
        "April 9, 2025 <BR/>Rule 12.4",
        "April 9, 2025 <br />Rule 12.4<br>",
        "Apr 9, 2025 <br>Rule 12.4",
        "04/09/2025 <br>Rule 12.4",
        "April 9, 2025\n<br>Rule 12.4",
    ],
)
def test_lower_court_facts_reads_the_date_ahead_of_a_note_on_its_own_line(served: str) -> None:
    # A petition that seeks review of more than one judgment carries a Rule 12.4
    # note under the judgment date, in the same field.
    assert _facts(LowerCourtDecision=served).judgment_date == _JUDGMENT
    assert _facts(LowerCourtRehearingDenied=served).rehearing_denied == _JUDGMENT


@pytest.mark.parametrize(
    "served",
    [
        "<br>Rule 12.4",
        "Rule 12.4",
        "Rule 12.4 <br>April 9, 2025",
        "April 9, 2025 Rule 12.4",
        "April 9, 2025 and May 1, 2025 <br>Rule 12.4",
        "sometime <br>April 9, 2025",
        "April 9, 2025 <br>Rule 12.4 <br>May 1, 2025",
        "April 9, 2025 <br>05/01/2025",
    ],
)
def test_lower_court_facts_reads_no_date_where_none_leads_the_field(served: str) -> None:
    assert _facts(LowerCourtDecision=served).judgment_date is None


def test_split_lower_numbers_keeps_order_and_drops_duplicates() -> None:
    assert split_lower_numbers("(2025-1812, 2025-1813)") == ["2025-1812", "2025-1813"]
    assert split_lower_numbers("(21-1; 21-1; 21-2)") == ["21-1", "21-2"]
    assert split_lower_numbers(None) == []


@pytest.mark.parametrize(
    ("number", "core"),
    [
        ("24-50496", "24050496"),
        # A four-digit year folds to the two-digit core, as upstream's rule does.
        ("2025-1812", "25001812"),
        ("No. 24\N{EN DASH}50496", "24050496"),
        ("130596", None),
    ],
)
def test_appellate_core_mirrors_upstreams_rule(number: str, core: str | None) -> None:
    assert appellate_core(number) == core


def test_number_names_accepts_either_spelling_and_nothing_else() -> None:
    assert number_names("25-1812", "2025-1812")
    assert number_names("No. 24-50496", "24-50496")
    assert not number_names("24-50497", "24-50496")
    assert not number_names(None, "24-50496")


@pytest.mark.parametrize(
    ("name", "label"),
    [
        ("Supreme Court of Illinois", "state court"),
        ("District Court of Appeals of Florida, Sixth District", "state court"),
        ("Court of Appeals of Arizona, Division Two", "state court"),
        (
            "United States Court of Appeals for the Armed Forces",
            "military or specialized federal court",
        ),
        ("United States District Court for the District of Columbia", "federal district court"),
        ("Tribunal of Somewhere", "unrecognized tribunal"),
    ],
)
def test_unmapped_class_names_the_kind_of_court(name: str, label: str) -> None:
    assert unmapped_class(name) == label


# --- the rehearing reading -------------------------------------------------------


def test_read_entry_tells_a_petition_from_its_disposition() -> None:
    petition = read_entry("PETITION for rehearing en banc filed by Appellant Jane Doe.")
    assert petition.petition and not petition.denied
    denial = read_entry(
        "ORDER denying petition for rehearing en banc. Judge Ho dissents from the denial."
    )
    assert denial.denied and denial.dissent and not denial.petition
    granted = read_entry("ORDER granting rehearing en banc. The panel opinion is vacated.")
    assert granted.granted and not granted.denied
    panel_only = read_entry("ORDER denying petition for panel rehearing.")
    assert not (panel_only.petition or panel_only.denied or panel_only.granted)


def test_read_entry_ignores_a_motion_about_the_time_to_petition() -> None:
    extension = read_entry(
        "ORDER granting motion for extension of time to file petition for rehearing en banc."
    )
    assert not (extension.petition or extension.granted or extension.denied)
    extended = read_entry("Time to file petition for rehearing en banc extended to 05/01/2025.")
    assert not (extended.petition or extended.granted or extended.denied)


def test_read_entry_reads_a_disposition_stated_on_the_phrase() -> None:
    # A mandate entry recites the petition it follows; the denial still reads.
    mandate = read_entry("MANDATE ISSUED. Petition for rehearing en banc denied.")
    assert mandate.denied and not mandate.petition
    ordered = read_entry("Rehearing en banc is ordered.")
    assert ordered.granted and not ordered.denied


# A poll order in the Eleventh Circuit's form: the only grant word is negated,
# and no denial verb appears.
_POLL_DENIAL = (
    "PUBLISHED ORDER: A judge of this Court having requested a poll on whether this "
    + "appeal should be reheard by the Court sitting en banc, and a majority of the judges "
    + "in active service on this Court having voted against granting rehearing en banc, "
    + "the Court sua sponte ORDERS that this appeal will not be reheard en banc. Judge Doe, "
    + "respecting the denial of the rehearing en banc; Judge Roe dissenting."
)
# A denial in the Third Circuit's form: words stand between "rehearing" and
# "en banc", and the judges who voted for rehearing are named.
_SPACED_DENIAL = (
    "ORDER (DOE, Chief Judge, ROE and POE, Circuit Judges) The petition for rehearing "
    + "filed by the Appellant having been submitted to the judges who participated in the "
    + "decision of this Court and to all the other available circuit judges of the circuit "
    + "in regular active service, and no judge who concurred in the decision having asked "
    + "for rehearing, and a majority of the judges of the circuit in regular service not "
    + "having voted for rehearing, the petition for rehearing by the panel and the Court "
    + "en banc, is DENIED. Judges Roe and Poe would have granted rehearing. Judge Roe "
    + "files the attached dissent sur denial of rehearing."
)


def test_read_entry_reads_a_poll_order_against_rehearing_as_a_denial() -> None:
    poll = read_entry(_POLL_DENIAL)
    assert poll.denied and poll.dissent and not (poll.granted or poll.petition)


def test_read_entry_sees_en_banc_across_a_short_gap() -> None:
    spaced = read_entry(_SPACED_DENIAL)
    assert spaced.denied and spaced.dissent and not (spaced.granted or spaced.petition)
    # Only joining words span the gap: a panel ruling docketed beside some
    # other en banc matter is still a panel ruling.
    for panel_only in (
        "ORDER denying petition for panel rehearing. En banc brief stricken.",
        "ORDER: panel rehearing is denied, and the petition for en banc review remains pending.",
        "ORDER denying petition for panel rehearing and motion of amici to file en banc brief.",
        "ORDER denying motion for rehearing of the order denying initial hearing en banc.",
    ):
        apart = read_entry(panel_only)
        assert not (apart.petition or apart.denied or apart.granted), panel_only
    # A motion about the time to petition is still set aside.
    time_motion = read_entry(
        "ORDER granting motion to extend time to file petition for rehearing by the panel "
        + "and the Court en banc."
    )
    assert not (time_motion.petition or time_motion.denied or time_motion.granted)


@pytest.mark.parametrize(
    "text",
    [
        "ORDER: the Court declines to grant rehearing en banc.",
        "ORDER: rehearing en banc is not granted.",
        "ORDER: the judges did not vote to rehear; the appeal will not be reheard en banc.",
        "ORDER: the Court refuses to grant rehearing en banc.",
        "ORDER: a majority having voted against granting rehearing en banc, it is ORDERED "
        + "that this case will not be reheard en banc.",
        "ORDER: rehearing en banc has not yet been granted; the mandate is stayed.",
        "MANDATE ISSUED. Rehearing by the court en banc not having been granted.",
    ],
)
def test_read_entry_reads_a_negated_grant_as_a_denial(text: str) -> None:
    found = read_entry(text)
    assert found.denied and not found.granted


def test_read_entry_still_reads_a_plain_grant() -> None:
    reheard = read_entry("It is ORDERED that this appeal be reheard by the Court en banc.")
    assert reheard.granted and not reheard.denied
    vote = read_entry("ORDER: a majority having voted to grant it, rehearing en banc is GRANTED.")
    assert vote.granted and not vote.denied


@pytest.mark.parametrize(
    "text",
    [
        # A recital on a grant order is not the court's denial.
        "ORDER: rehearing en banc GRANTED as to Part II. Judge Roe would grant in full.",
        "ORDER: Rehearing en banc GRANTED. Judge Poe, not having voted for rehearing, dissents.",
        "ORDER granting rehearing en banc. Judge Poe did not vote to grant.",
        "ORDER filed: rehearing en banc granted. The motion to expedite is not granted.",
        "ORDER granting petition for rehearing en banc in the appeal against Grant County.",
    ],
)
def test_read_entry_keeps_a_grant_beside_a_negated_recital(text: str) -> None:
    found = read_entry(text)
    assert found.granted and not found.denied


def test_read_entry_takes_a_judges_would_grant_as_neither() -> None:
    noted = read_entry("ORDER on petition for rehearing en banc. Judge Roe would grant it.")
    assert not (noted.granted or noted.denied)


# The Eighth Circuit's denial order lists the judges who voted for rehearing.
_WOULD_GRANT_DENIAL = (
    "JUDGE ORDER: The petition for rehearing en banc is denied. The petition for panel "
    + "rehearing is also denied. Judge Roe, Judge Poe, and Judge Doe would grant the petition "
    + "for rehearing en banc. Judge Poe would grant the petition for panel rehearing. "
    + "PUBLISHED ORDER."
)


@pytest.mark.parametrize(
    "text",
    [
        _WOULD_GRANT_DENIAL,
        "ORDER: Petition for rehearing en banc DENIED. Judge Roe would grant the petition.",
        "ORDER denying rehearing en banc. Judges Roe and Poe would have granted rehearing "
        + "en banc.",
        "ORDER: the petition for rehearing by the panel and the court en banc is denied; "
        + "Judge Roe would grant rehearing enbanc.",
        # An abbreviation's full stop does not end the note's clause.
        "ORDER: The petitions for panel rehearing and rehearing en banc are denied. Judge Roe "
        + "would grant the petition filed by the U.S. for rehearing en banc.",
        # A panel named for another reason leaves a bare note about the one petition.
        "ORDER: The panel has voted to deny the petition for rehearing en banc. The petition "
        + "for rehearing en banc is DENIED. Judge Roe would grant the petition.",
    ],
)
def test_read_entry_notes_a_would_grant_on_an_en_banc_denial_as_a_dissent(text: str) -> None:
    found = read_entry(text)
    assert found.denied and not found.granted
    assert found.dissent


@pytest.mark.parametrize(
    "text",
    [
        "JUDGE ORDER: The petition for rehearing en banc is denied. The petition for panel "
        + "rehearing is also denied. PUBLISHED ORDER.",
        # A vote for panel rehearing alone is not a dissent from the en banc denial.
        "ORDER: The petition for rehearing en banc is denied. The petition for panel rehearing "
        + "is also denied. Judge Poe would grant the petition for panel rehearing.",
        # Beside a denial of both, a note that names neither does not say which.
        "ORDER: The petitions for panel rehearing and rehearing en banc are denied. Judge Poe "
        + "would grant the petition.",
        "ORDER: The petition for rehearing and rehearing en banc is denied. Judge Poe would "
        + "grant the petition.",
        # A vote for other relief is not a vote for rehearing.
        "ORDER: The petition for rehearing en banc is denied. The motion to stay the mandate "
        + "is denied. Judge Roe would grant the motion to stay the mandate.",
        "ORDER: Petition for rehearing en banc is denied. Judge Roe would grant the motion "
        + "for leave to file an oversized en banc petition.",
        "ORDER: Petition for rehearing en banc denied without prejudice. The court would grant "
        + "a renewed petition if filed after remand.",
        "ORDER: Petition for rehearing en banc denied. No judge would grant rehearing en banc.",
        "ORDER: Petition for rehearing en banc denied. Judge Roe would not grant it.",
    ],
)
def test_read_entry_keeps_a_denial_without_an_en_banc_would_grant_dissentless(
    text: str,
) -> None:
    found = read_entry(text)
    assert found.denied and not found.granted
    assert not found.dissent


def test_read_entry_notes_no_dissent_from_a_would_grant_on_a_grant_order() -> None:
    found = read_entry(
        "ORDER: rehearing en banc GRANTED as to Part II. Judge Roe would grant in full."
    )
    assert found.granted and not found.dissent


def test_read_rehearing_notes_the_would_grant_dissent_on_the_reading() -> None:
    reading = read_rehearing(
        [_dated(12, "2026-05-22", _WOULD_GRANT_DENIAL)], rehearing_denied=date(2026, 5, 22)
    )
    assert reading.disposition == "denied"
    assert reading.dissent_noted is True


def test_read_rehearing_reads_both_circuit_forms_as_denied_with_a_dissent() -> None:
    for order in (_POLL_DENIAL, _SPACED_DENIAL):
        reading = read_rehearing(
            [_dated(47, "2025-04-08", order)], rehearing_denied=date(2025, 4, 8)
        )
        assert reading.disposition == "denied"
        assert reading.dissent_noted is True
        assert reading.petition_filed is True
        assert not reading.denial_unrecorded


def _entries(*descriptions: str) -> list[tuple[int, Mapping[str, Any]]]:
    return [
        (11, {"entry_number": 40 + n, "date_filed": "2025-04-20", "description": d})
        for n, d in enumerate(descriptions)
    ]


def test_read_rehearing_cites_the_entries_that_set_it() -> None:
    entries = [
        (11, {"entry_number": 40, "date_filed": "2025-04-20", "description": "Letter filed."}),
        (
            11,
            {
                "entry_number": 41,
                "date_filed": "2025-04-23",
                "description": "PETITION for rehearing en banc filed.",
            },
        ),
        (
            11,
            {
                "entry_number": 45,
                "date_filed": "2025-06-02",
                "description": "",
                "recap_documents": [
                    {"description": "ORDER denying rehearing en banc; Judge Ho dissenting."}
                ],
            },
        ),
    ]
    reading = read_rehearing(entries)
    assert reading.entries_read == 3
    assert reading.complete is True
    assert reading.petition_filed is True
    assert reading.disposition == "denied"
    assert reading.dissent_noted is True
    assert [(c.entry_number, c.date_filed) for c in reading.cites] == [
        (41, date(2025, 4, 23)),
        (45, date(2025, 6, 2)),
    ]


def test_read_rehearing_says_no_only_after_a_complete_read() -> None:
    quiet = _entries("Letter filed.", "Bill of costs filed.")
    assert read_rehearing(quiet, complete=True).petition_filed is False
    partial = read_rehearing(quiet, complete=False)
    assert partial.petition_filed is None
    assert partial.complete is False
    # A positive reading stands either way; a missing dissent does not.
    denied = _entries("ORDER denying petition for rehearing en banc.")
    assert read_rehearing(denied, complete=False).petition_filed is True
    assert read_rehearing(denied, complete=False).dissent_noted is None
    assert read_rehearing(denied, complete=True).dissent_noted is False


def _dated(number: int, filed: str, description: str, *docs: str) -> tuple[int, Mapping[str, Any]]:
    return (
        11,
        {
            "entry_number": number,
            "date_filed": filed,
            "description": description,
            "recap_documents": [{"description": d} for d in docs],
        },
    )


def test_a_dissent_docketed_beside_the_denial_is_read() -> None:
    # A circuit that files each writing on its own entry: the order names no
    # dissent, and the dissent sits on the next entry of the same day.
    entries = [
        _dated(168, "2025-04-09", "OPINION, Concurring & Dissenting, by judge RJS, FILED."),
        _dated(188, "2025-04-23", "PETITION FOR REHEARING/REHEARING EN BANC, FILED."),
        _dated(195, "2025-06-02", "ORDER, petition for rehearing en banc denied, FILED."),
        _dated(196, "2025-06-02", "OPINION, Concurring, by judge WJN, FILED."),
        _dated(
            198,
            "2025-06-02",
            "OPINION, Dissenting, by judge SJM, FILED.",
            "Concurring or Dissenting Opinion FILED",
        ),
    ]
    reading = read_rehearing(entries, judgment_date=_JUDGMENT)
    assert reading.disposition == "denied"
    assert reading.dissent_noted is True
    assert [c.entry_number for c in reading.cites] == [188, 195, 198]
    assert reading.through == date(2025, 6, 2)
    # The panel's own partial dissent, on the judgment date, is not one from
    # the rehearing order even where that order came the same day.
    same_day = [
        _dated(168, "2025-04-09", "OPINION, Concurring & Dissenting, by judge RJS, FILED."),
        _dated(169, "2025-04-09", "ORDER, rehearing en banc denied, FILED."),
    ]
    assert read_rehearing(same_day, judgment_date=_JUDGMENT).dissent_noted is False


def test_an_either_kind_label_leaves_the_dissent_unknown() -> None:
    entries = [
        _dated(165, "2025-06-02", "", "ORDER denying petition for rehearing en banc"),
        _dated(166, "2025-06-02", "", "Concurring or Dissenting Opinion FILED"),
    ]
    reading = read_rehearing(entries, judgment_date=_JUDGMENT)
    assert reading.disposition == "denied"
    assert reading.dissent_noted is None
    assert [c.entry_number for c in reading.cites] == [165]
    assert decision_below.read_separate_writing("Letter filed.") is False
    # An amended opinion filed with the order recites the panel's dissent.
    amended = [
        _dated(70, "2025-06-02", "ORDER: opinion amended; rehearing en banc denied."),
        _dated(71, "2025-06-02", "FILED AMENDED OPINION. Dissent by Judge Doe."),
    ]
    assert read_rehearing(amended, judgment_date=_JUDGMENT).dissent_noted is None
    # A writing on another docket the same day is not this order's.
    other = [
        _dated(70, "2025-06-02", "ORDER denying petition for rehearing en banc."),
        (12, {"entry_number": 9, "date_filed": "2025-06-02", "description": "Dissenting opinion."}),
    ]
    assert read_rehearing(other, judgment_date=_JUDGMENT).dissent_noted is False


def _writing(ident: int, filed: str, *, after: bool = True) -> ClusterMatch:
    return ClusterMatch(
        cluster_id=ident,
        docket_id=11,
        date_filed=date.fromisoformat(filed),
        on_judgment_date=not after,
        after_judgment=after,
    )


def test_a_cluster_published_with_the_order_leaves_the_dissent_unknown() -> None:
    # A court that publishes its order with the writings attached and dockets
    # it as an order: no entry names a dissent, and the cluster may hold one.
    entries = [
        _dated(59, "2025-04-23", "Petition for rehearing en banc filed."),
        _dated(62, "2025-06-02", "ORDER FILED. The petition for rehearing en banc is denied."),
    ]
    assert read_rehearing(entries, judgment_date=_JUDGMENT).dissent_noted is False
    reading = read_rehearing(
        entries, judgment_date=_JUDGMENT, clusters=[_writing(502, "2025-06-02")]
    )
    assert reading.disposition == "denied"
    assert reading.dissent_noted is None
    assert reading.disposition_day_clusters == [502]
    # The denial date the SCOTUS docket states counts beside the entry's own day.
    stated = read_rehearing(
        entries,
        judgment_date=_JUDGMENT,
        rehearing_denied=date(2025, 6, 4),
        clusters=[_writing(503, "2025-06-04"), _writing(502, "2025-06-02")],
    )
    assert stated.dissent_noted is None
    assert stated.disposition_day_clusters == [502, 503]
    # A cluster of another day, or the panel's own on the judgment date, says
    # nothing about the order.
    apart = read_rehearing(
        entries,
        judgment_date=_JUDGMENT,
        clusters=[_writing(504, "2025-05-20"), _writing(500, "2025-06-02", after=False)],
    )
    assert apart.dissent_noted is False
    assert apart.disposition_day_clusters == []
    # A dissent an entry names stays a dissent.
    named = [
        *entries,
        _dated(63, "2025-06-02", "OPINION, Dissenting, by judge SJM, FILED."),
    ]
    noted = read_rehearing(named, judgment_date=_JUDGMENT, clusters=[_writing(502, "2025-06-02")])
    assert noted.dissent_noted is True
    assert noted.disposition_day_clusters == [502]
    # A partial read with such a cluster stays unknown, as it was without one.
    partial = read_rehearing(
        entries, complete=False, judgment_date=_JUDGMENT, clusters=[_writing(502, "2025-06-02")]
    )
    assert partial.dissent_noted is None
    assert partial.disposition_day_clusters == [502]
    assert (
        read_rehearing(entries, judgment_date=_JUDGMENT, clusters_whole=False).dissent_noted is None
    )
    # Without a disposition there is no order for a cluster to be filed with.
    pending = read_rehearing(
        entries[:1],
        judgment_date=_JUDGMENT,
        rehearing_denied=date(2025, 6, 2),
        clusters=[_writing(502, "2025-06-02")],
    )
    assert pending.disposition is None
    assert pending.dissent_noted is None
    assert pending.disposition_day_clusters == []


def test_entries_that_stop_before_the_stated_denial_report_no_absence() -> None:
    # Upstream holds the docket up to the opinion; the SCOTUS docket says
    # rehearing was denied two months later.
    held = [_dated(52, "2025-04-09", "", "Opinion Issued")]
    denied_on = date(2025, 6, 2)
    short = read_rehearing(held, judgment_date=_JUDGMENT, rehearing_denied=denied_on)
    assert short.short_of_denial is True
    assert short.petition_filed is None and short.disposition is None
    # Entries that reach the denial date stand: a panel rehearing was denied
    # and no en banc petition was among them.
    reaching = [*held, _dated(60, "2025-06-02", "ORDER denying petition for panel rehearing.")]
    covered = read_rehearing(reaching, judgment_date=_JUDGMENT, rehearing_denied=denied_on)
    assert covered.short_of_denial is False
    assert covered.petition_filed is False
    # With no denial stated there is nothing to fall short of.
    assert read_rehearing(held, judgment_date=_JUDGMENT).petition_filed is False


def test_orders_that_do_not_say_what_they_ordered_report_no_absence() -> None:
    # A court's feed labels each filing by kind and nothing more: the entries
    # reach the denial the SCOTUS docket states, and the order is among them.
    denied_on = date(2025, 6, 2)
    thin = [
        _dated(64, "2025-04-09", "", "Unpublished per curiam opinion filed"),
        _dated(73, "2025-06-01", "", "Court order filed"),
        _dated(76, "2025-06-02", "", "Court order filed"),
    ]
    reading = read_rehearing(thin, judgment_date=_JUDGMENT, rehearing_denied=denied_on)
    assert reading.short_of_denial is False
    assert reading.denial_unrecorded is True
    assert reading.blank_entries == 0
    assert reading.petition_filed is None and reading.disposition is None
    # With no denial stated the same entries have nothing to account for.
    assert read_rehearing(thin, judgment_date=_JUDGMENT).petition_filed is False
    # A motion for time to seek rehearing, denied, is not the ruling either.
    timed = [*thin, _dated(70, "2025-05-01", "Motion to extend time for rehearing denied.")]
    late = read_rehearing(timed, judgment_date=_JUDGMENT, rehearing_denied=denied_on)
    assert late.denial_unrecorded is True
    # Nor is a petition docketed beside the denial of some other motion.
    beside = [*thin, _dated(71, "2025-05-02", "Petition for panel rehearing. Stay motion denied.")]
    other = read_rehearing(beside, judgment_date=_JUDGMENT, rehearing_denied=denied_on)
    assert other.denial_unrecorded is True and other.petition_filed is None
    # An en banc petition found without its ruling says so too.
    sought = [*thin, _dated(71, "2025-05-02", "Petition for rehearing en banc filed.")]
    found = read_rehearing(sought, judgment_date=_JUDGMENT, rehearing_denied=denied_on)
    assert found.petition_filed is True and found.denial_unrecorded is True
    # A partial read may hold the ruling on a page it did not reach.
    partial = read_rehearing(
        thin, complete=False, judgment_date=_JUDGMENT, rehearing_denied=denied_on
    )
    assert partial.denial_unrecorded is False and partial.petition_filed is None


def test_an_entry_with_no_text_leaves_the_petition_unknown() -> None:
    blank = [
        _dated(64, "2025-04-09", "", "Opinion Issued"),
        _dated(65, "2025-04-20", ""),
        _dated(66, "2025-04-21", "", ""),
        (11, {"entry_number": 67, "date_filed": "2025-04-22", "description": None}),
    ]
    reading = read_rehearing(blank, judgment_date=_JUDGMENT)
    assert reading.blank_entries == 3
    assert reading.petition_filed is None
    # The text may sit on the document where the entry carries none.
    on_document = [
        _dated(65, "2025-04-20", "", "Petition for rehearing en banc"),
        _dated(66, "2025-06-02", "", "ORDER denying petition for rehearing en banc"),
    ]
    read = read_rehearing(on_document, judgment_date=_JUDGMENT)
    assert read.blank_entries == 0
    assert read.petition_filed is True and read.disposition == "denied"
    assert read.dissent_noted is False
    # A blank entry beside the order could be a dissent from it.
    beside = [*on_document, _dated(67, "2025-06-02", "")]
    unsure = read_rehearing(beside, judgment_date=_JUDGMENT)
    assert unsure.petition_filed is True and unsure.dissent_noted is None
    undated = [*on_document, (11, {"entry_number": 68, "date_filed": None, "description": ""})]
    assert read_rehearing(undated, judgment_date=_JUDGMENT).dissent_noted is None


def test_the_docket_row_says_what_could_not_be_read() -> None:
    def entry(number: int, filed: str, *docs: str) -> dict[str, Any]:
        return {
            "entry_number": number,
            "date_filed": filed,
            "description": "",
            "recap_documents": [{"description": d} for d in docs],
        }

    thin = _matched_upstream(
        entries={11: [entry(64, "2025-04-09", "Opinion"), entry(76, "2025-06-02", "Court order")]}
    )
    with _client(thin) as client:
        found = match_case(
            client, _facts(LowerCourtRehearingDenied="June 2, 2025"), case_id="scotus/1"
        )
    document = docket_document(found, today=_TODAY)
    assert document is not None
    assert "petition filed: could not be read" in document.text
    assert "disposition: could not be read" in document.text
    assert "none in the entries read" not in document.text
    assert "states rehearing was denied on 2025-06-02, and no entry read records" in document.text
    blank = _matched_upstream(
        entries={11: [entry(64, "2025-04-09", "Opinion"), entry(65, "2025-04-20")]}
    )
    with _client(blank) as client:
        unread = docket_document(match_case(client, _facts(), case_id="scotus/1"), today=_TODAY)
    assert unread is not None
    assert "petition filed: could not be read" in unread.text
    assert "1 of the entries read carries no text on CourtListener" in unread.text


def test_the_docket_row_says_when_a_grant_stands_beside_a_stated_denial() -> None:
    granted = {
        "entry_number": 70,
        "date_filed": "2025-06-02",
        "description": "ORDER granting rehearing en banc.",
    }
    upstream = _matched_upstream(
        entries={
            11: [{"entry_number": 52, "date_filed": "2025-04-09", "description": "Op."}, granted]
        }
    )
    with _client(upstream) as client:
        found = match_case(
            client, _facts(LowerCourtRehearingDenied="June 2, 2025"), case_id="scotus/1"
        )
    document = docket_document(found, today=_TODAY)
    assert document is not None
    assert "disposition: granted" in document.text
    assert "the SCOTUS docket states rehearing was denied on 2025-06-02" in document.text
    with _client(upstream) as client:
        plain = docket_document(match_case(client, _facts(), case_id="scotus/1"), today=_TODAY)
    assert plain is not None and "disposition: granted" in plain.text
    assert "states rehearing was denied" not in plain.text


def test_the_docket_row_says_when_its_entries_stop_short() -> None:
    upstream = _matched_upstream(
        entries={11: [{"entry_number": 52, "date_filed": "2025-04-09", "description": "Opinion."}]}
    )
    with _client(upstream) as client:
        found = match_case(
            client, _facts(LowerCourtRehearingDenied="June 2, 2025"), case_id="scotus/1"
        )
    document = docket_document(found, today=_TODAY)
    assert document is not None
    text = document.text
    assert document.entry_date == "2025-04-09"
    assert "(all of them), the latest filed 2025-04-09:" in text
    assert "petition filed: not found" in text
    assert "no entry as late as the rehearing denial the SCOTUS docket states (2025-06-02)" in text
    # A complete read that reaches no stated denial words its absence as one.
    with _client(upstream) as client:
        quiet = docket_document(match_case(client, _facts(), case_id="scotus/1"), today=_TODAY)
    assert quiet is not None and "petition filed: none in the entries read" in quiet.text


def test_read_rehearing_with_no_entries_answers_unknown_not_no() -> None:
    reading = read_rehearing([], complete=True)
    assert reading.entries_read == 0
    assert reading.petition_filed is None
    assert reading.disposition is None


# --- the join --------------------------------------------------------------------


class _Upstream:
    """Canned CourtListener v4 payloads, served by path and query.

    ``cluster_pages`` answers the cluster list by ``(docket__court,
    docket__docket_number)``, applying its ``date_filed__lte`` filter unless
    ``ignore_date_filter`` says the filter was not applied upstream.
    ``search_hits`` answers every opinion search, and ``docket_rows`` a docket
    fetched by id.
    """

    def __init__(  # noqa: PLR0913 - one canned answer per endpoint and fault
        self,
        *,
        dockets_by_number: Mapping[tuple[str, str], list[dict[str, Any]]] | None = None,
        dockets_by_core: Mapping[tuple[str, str], list[dict[str, Any]]] | None = None,
        cluster_pages: Mapping[tuple[str, str], list[dict[str, Any]]] | None = None,
        cluster_next: bool = False,
        ignore_date_filter: bool = False,
        opinions: Mapping[int, dict[str, Any]] | None = None,
        entries: Mapping[int, list[dict[str, Any]]] | None = None,
        entries_status: int = 200,
        entries_next: bool = False,
        search_hits: list[dict[str, Any]] | None = None,
        docket_rows: Mapping[int, dict[str, Any]] | None = None,
    ) -> None:
        self.by_number = dockets_by_number or {}
        self.by_core = dockets_by_core or {}
        self.cluster_pages = cluster_pages or {}
        self.cluster_next = cluster_next
        self.ignore_date_filter = ignore_date_filter
        self.opinions = opinions or {}
        self.entries = entries or {}
        self.entries_status = entries_status
        self.entries_next = entries_next
        self.search_hits = search_hits or []
        self.docket_rows = docket_rows or {}
        self.requests: list[httpx.Request] = []

    @staticmethod
    def _page(rows: list[dict[str, Any]], more: bool) -> httpx.Response:
        nxt = "https://www.courtlistener.com/api/rest/v4/next/" if more else None
        return httpx.Response(200, json={"count": len(rows), "next": nxt, "results": rows})

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        params = request.url.params
        parts = request.url.path.strip("/").split("/")
        if parts[-1] == "dockets":
            court = params.get("court", "")
            if "docket_number_core" in params:
                rows = self.by_core.get((court, params["docket_number_core"]), [])
            else:
                rows = self.by_number.get((court, params.get("docket_number", "")), [])
            return self._page(rows, False)
        if parts[-1] == "clusters":
            key = (params.get("docket__court", ""), params.get("docket__docket_number", ""))
            rows = list(self.cluster_pages.get(key, []))
            bound = params.get("date_filed__lte")
            if bound and not self.ignore_date_filter:
                rows = [r for r in rows if r["date_filed"] <= bound]
            return self._page(rows, self.cluster_next)
        if parts[-1] == "docket-entries":
            if self.entries_status != 200:
                return httpx.Response(self.entries_status, json={"detail": "refused"})
            docket = int(params["docket"])
            rows = self.entries.get(docket, [])
            # Upstream pages entries by cursor: the next link re-asks for the
            # same docket with a cursor token.
            since = params.get("date_filed__gte")
            echo = f"&date_filed__gte={since}" if since else ""
            nxt = f"{_BASE}docket-entries/?cursor=c{len(self.requests)}&docket={docket}{echo}"
            return httpx.Response(
                200,
                json={
                    "count": len(rows),
                    "next": nxt if self.entries_next else None,
                    "results": rows,
                },
            )
        if parts[-1] == "search":
            return self._page(self.search_hits, False)
        return self._one(parts[-2], int(parts[-1]))

    def _one(self, resource: str, ident: int) -> httpx.Response:
        held = {"dockets": self.docket_rows, "opinions": self.opinions}.get(resource, {})
        if ident not in held:
            return httpx.Response(404, json={"detail": "Not found."})
        return httpx.Response(200, json=held[ident])


def _client(handler: _Upstream, limiter: RateLimiter | None = None) -> CourtListenerClient:
    client = CourtListenerClient(
        rate_limiter=limiter or default_rate_limiter(10_000, 10_000, 10_000)
    )
    client._client = httpx.Client(base_url=_BASE, transport=httpx.MockTransport(handler))
    return client


@pytest.fixture(autouse=True)
def _no_backoff_sleep(monkeypatch: pytest.MonkeyPatch) -> None:
    """Make tenacity's between-retry backoff instant so tests don't really sleep."""
    get: Any = CourtListenerClient._get
    monkeypatch.setattr(get.retry, "sleep", lambda _seconds: None)


def _docket(ident: int, number: str = "24-50496", **extra: Any) -> dict[str, Any]:
    return {
        "id": ident,
        "court": _link("courts", "ca5"),
        "court_id": "ca5",
        "docket_number": number,
        "case_name": "Doe v. Roe",
        "panel_str": "",
        "clusters": [],
        **extra,
    }


def _cluster(
    ident: int, filed: str, *, docket: int = 11, opinions: Sequence[int] = ()
) -> dict[str, Any]:
    return {
        "id": ident,
        "docket": _link("dockets", docket),
        "date_filed": filed,
        "judges": "Smith, Ho, Oldham",
        "panel": [_link("people", 1), _link("people", 2), _link("people", 3)],
        "precedential_status": "Published",
        "sub_opinions": [_link("opinions", o) for o in opinions],
    }


_OPINION = {
    "id": 900,
    "type": "010combined",
    "author_str": "Ho",
    "per_curiam": False,
    "joined_by_str": "",
    "download_url": "https://www.ca5.uscourts.gov/opinions/pub/24/24-50496-CV0.pdf",
    "local_path": "pdf/2025/04/09/doe_v._roe.pdf",
    "plain_text": "United States Court of Appeals for the Fifth Circuit ...",
}

_POST_JUDGMENT = [
    {
        "entry_number": 41,
        "date_filed": "2025-04-23",
        "description": "PETITION for rehearing en banc filed.",
    },
    {
        "entry_number": 45,
        "date_filed": "2025-06-02",
        "description": "ORDER denying petition for rehearing en banc. Judge Ho, " + "dissenting.",
    },
]


def _matched_upstream(**overrides: Any) -> _Upstream:
    kwargs: dict[str, Any] = {
        "dockets_by_number": {("ca5", "24-50496"): [_docket(11)]},
        "cluster_pages": {
            ("ca5", "24-50496"): [
                _cluster(500, "2025-04-09", opinions=[900]),
                # An earlier order on the same docket, dated before the judgment.
                _cluster(501, "2024-11-01"),
            ]
        },
        "opinions": {900: _OPINION},
        "entries": {11: _POST_JUDGMENT},
    }
    kwargs.update(overrides)
    return _Upstream(**kwargs)


def test_match_case_finds_the_cluster_on_the_judgment_date() -> None:
    upstream = _matched_upstream()
    with _client(upstream) as client:
        found = match_case(client, _facts(), case_id="scotus/1")
    assert found.status == "matched"
    assert [d.docket_id for d in found.dockets] == [11]
    on_date = [c for c in found.clusters if c.on_judgment_date]
    assert [c.cluster_id for c in on_date] == [500]
    assert on_date[0].docket_id == 11
    assert on_date[0].judges == "Smith, Ho, Oldham"
    assert on_date[0].panel_links == 3
    (opinion,) = on_date[0].opinions
    assert opinion.has_download_url and opinion.has_local_file and opinion.has_plain_text
    # The earlier cluster is reported but its opinions are not read.
    assert [c.opinions for c in found.clusters if not c.on_judgment_date] == [[]]
    assert found.clusters_truncated is False
    assert found.rehearing is not None
    assert found.rehearing.complete is True
    assert found.rehearing.disposition == "denied"
    assert found.rehearing.dissent_noted is True
    # docket list, cluster list, one opinion, one page of entries.
    assert found.requests == 4 == len(upstream.requests)
    clusters_request = upstream.requests[1]
    assert clusters_request.url.params["date_filed__lte"] == "2025-07-28"
    assert upstream.requests[-1].url.params["date_filed__gte"] == "2025-04-09"
    # The opinion text is not carried into the report.
    assert "Fifth Circuit ..." not in found.model_dump_json()


def test_match_case_falls_back_to_the_core_for_a_four_digit_year() -> None:
    row = {**_docket(21, "25-1812"), "court_id": "cafc", "court": _link("courts", 0)}
    upstream = _Upstream(
        dockets_by_core={("cafc", "25001812"): [row]},
        cluster_pages={("cafc", "25-1812"): [_cluster(700, "2025-04-09", docket=21)]},
    )
    facts = _facts(
        LowerCourt="United States Court of Appeals for the Federal Circuit",
        LowerCourtCaseNumbers="(2025-1812)",
    )
    with _client(upstream) as client:
        found = match_case(client, facts)
    assert [d.docket_id for d in found.dockets] == [21]
    assert found.status == "matched"
    asked = [dict(r.url.params) for r in upstream.requests if r.url.path.endswith("/dockets/")]
    assert asked == [
        {"court": "cafc", "docket_number": "2025-1812"},
        {"court": "cafc", "docket_number_core": "25001812"},
    ]
    # The cluster list asks by the number the checked row carries.
    (clusters,) = [r for r in upstream.requests if r.url.path.endswith("/clusters/")]
    assert clusters.url.params["docket__docket_number"] == "25-1812"


def test_match_case_drops_a_row_in_another_court_or_under_another_number() -> None:
    foreign_court = {**_docket(31), "court_id": "ca9", "court": _link("courts", 0)}
    foreign_number = _docket(32, "24-50497")
    upstream = _Upstream(dockets_by_number={("ca5", "24-50496"): [foreign_court, foreign_number]})
    with _client(upstream) as client:
        found = match_case(client, _facts())
    assert found.status == "no_docket"
    assert found.dockets == []


def test_match_case_ignores_a_cluster_dated_after_the_docketing() -> None:
    # Upstream ignoring the date filter must not let a later cluster in.
    upstream = _Upstream(
        dockets_by_number={("ca5", "24-50496"): [_docket(11)]},
        cluster_pages={
            ("ca5", "24-50496"): [_cluster(600, "2025-09-01"), _cluster(601, "2025-03-01")]
        },
        ignore_date_filter=True,
    )
    with _client(upstream) as client:
        found = match_case(client, _facts())
    assert found.status == "no_cluster_on_date"
    assert [c.cluster_id for c in found.clusters] == [601]


def test_match_case_drops_a_cluster_on_a_row_it_did_not_check() -> None:
    upstream = _matched_upstream(
        cluster_pages={("ca5", "24-50496"): [_cluster(500, "2025-04-09", docket=99)]}
    )
    with _client(upstream) as client:
        found = match_case(client, _facts())
    assert found.status == "no_cluster"
    assert found.clusters == []


def test_match_case_follows_no_link_off_the_api() -> None:
    cluster = _cluster(500, "2025-04-09")
    cluster["sub_opinions"] = ["https://evil.test/api/rest/v4/opinions/900/"]
    upstream = _matched_upstream(cluster_pages={("ca5", "24-50496"): [cluster]})
    with _client(upstream) as client:
        found = match_case(client, _facts())
    assert found.status == "matched"
    assert found.clusters[0].opinions == []
    assert all(r.url.host == "www.courtlistener.com" for r in upstream.requests)
    assert not any("/opinions/" in r.url.path for r in upstream.requests)


def test_match_case_flags_a_cluster_list_past_one_page() -> None:
    upstream = _matched_upstream(cluster_next=True)
    with _client(upstream) as client:
        found = match_case(client, _facts())
    assert found.clusters_truncated is True


# --- the opinion search ------------------------------------------------------------

_COMBINED = "24-50496 (L); 24-50499 (L)"
_CAPTION = (
    "In the United States Court of Appeals for the Fifth Circuit\n"
    + "No. 24-50496-cv (L)\nNo. 24-50498-cv (CON)\nDOE, Plaintiff-Appellant, v. ROE"
)


def _hit(docket: int = 71, *, filed: str = "2025-04-09", court: str = "ca5") -> dict[str, Any]:
    return {"cluster_id": 800, "docket_id": docket, "court_id": court, "dateFiled": filed}


def _consolidated_upstream(number: str = _COMBINED, **overrides: Any) -> _Upstream:
    """Member rows with no cluster, and the opinions on a row the feed numbered itself."""
    kwargs: dict[str, Any] = {
        "dockets_by_number": {
            ("ca5", "24-50496"): [_docket(11)],
            ("ca5", "24-50498"): [_docket(12, "24-50498")],
        },
        "search_hits": [_hit()],
        "docket_rows": {71: _docket(71, number, case_name="Doe v. Roe; Poe v. Roe")},
        "cluster_pages": {
            ("ca5", number): [
                _cluster(800, "2025-04-09", docket=71, opinions=[900]),
                _cluster(801, "2025-06-02", docket=71, opinions=[901]),
            ]
        },
        "opinions": {900: {**_OPINION, "plain_text": _CAPTION}, 901: _AMENDED_ORDER},
        "entries": {11: _POST_JUDGMENT},
    }
    kwargs.update(overrides)
    return _Upstream(**kwargs)


_AMENDED_ORDER = {**_OPINION, "id": 901, "plain_text": "ORDER. Rehearing en banc is denied."}


def test_lists_number_reads_each_part_of_a_combined_number() -> None:
    assert decision_below.lists_number(_COMBINED, "24-50496")
    assert decision_below.lists_number(_COMBINED, "24-50499")
    assert decision_below.lists_number("2024-50496 (CON), 24-1", "24-50496")
    assert decision_below.lists_number("24-50496", "24-50496")
    assert not decision_below.lists_number(_COMBINED, "24-5049")
    assert not decision_below.lists_number(_COMBINED, "24-50498")
    assert not decision_below.lists_number(None, "24-50496")


def test_caption_names_wants_the_number_alone_and_near_the_top() -> None:
    assert decision_below.caption_names(_CAPTION, "24-50498")
    assert decision_below.caption_names("no. 24-50498.", "No. 24-50498")
    # A longer serial, a longer prefix, and a number met past the caption.
    assert not decision_below.caption_names("No. 24-504981-cv", "24-50498")
    assert not decision_below.caption_names("No. 124-50498", "24-50498")
    assert not decision_below.caption_names("No. 2:24-50498", "24-50498")
    assert not decision_below.caption_names("No. 24-50498-2", "24-50498")
    deep = "x" * decision_below.CAPTION_CHARS + " No. 24-50498"
    assert not decision_below.caption_names(deep, "24-50498")
    assert not decision_below.caption_names(_CAPTION, "  ")


def test_an_opinion_on_a_combined_number_docket_is_found_by_search() -> None:
    upstream = _consolidated_upstream()
    with _client(upstream) as client:
        walk = decision_below._Walk(client)
        found = decision_below._match(walk, _facts(), case_id="scotus/1")
    assert found.status == "matched"
    assert "found by opinion search" in found.reason
    assert [(d.docket_id, d.lead_by) for d in found.dockets] == [(11, None), (71, "docket_number")]
    assert [
        (c.cluster_id, c.docket_id, c.on_judgment_date, c.after_judgment) for c in found.clusters
    ] == [
        (800, 71, True, False),
        (801, 71, False, True),
    ]
    assert [[o.opinion_id for o in c.opinions] for c in found.clusters] == [[900], [901]]
    (search,) = [r for r in upstream.requests if r.url.path.endswith("/search/")]
    assert dict(search.url.params) == {
        "type": "o",
        "court": "ca5",
        "q": '"24-50496"',
        "filed_after": "2025-04-09",
        "filed_before": "2025-04-09",
    }
    # dockets, clusters, search, the row, its clusters, two opinions, and the
    # entries of each row.
    assert found.requests == 9 == len(upstream.requests)
    document = opinion_document(found, walk.texts, today=_TODAY, char_cap=10_000)
    assert document is not None
    assert document.url == "https://www.courtlistener.com/opinion/801/"
    assert "DOE, Plaintiff-Appellant" in document.text
    record = docket_document(found, today=_TODAY)
    assert record is not None
    assert record.url == "https://www.courtlistener.com/docket/11/"
    assert f"CourtListener docket 71: Doe v. Roe; Poe v. Roe, No. {_COMBINED}" in record.text
    assert "Found by opinion search rather than by case number" in record.text
    assert "its docket number lists one of the case numbers above" in record.text
    assert "Opinion on the judgment date: none" not in record.text


def test_a_member_appeal_is_tied_by_the_opinions_caption() -> None:
    # The petition names only a member appeal the combined number leaves out.
    upstream = _consolidated_upstream()
    facts = _facts(LowerCourtCaseNumbers="(24-50498)")
    with _client(upstream) as client:
        found = match_case(client, facts, case_id="scotus/1")
    assert found.status == "matched"
    assert [(d.docket_id, d.lead_by) for d in found.dockets] == [(12, None), (71, "caption")]
    # The caption read is the judgment-date opinion's own read, asked once.
    assert [r.url.path for r in upstream.requests].count("/api/rest/v4/opinions/900/") == 1
    record = docket_document(found, today=_TODAY)
    assert record is not None
    assert "the caption of its opinion on the judgment date lists one of" in record.text


def test_a_member_appeal_is_not_tied_by_text_reduced_from_markup() -> None:
    # The same member appeal, its opinion held only as markup that names the number.
    marked = {**_OPINION, "plain_text": "", "html_with_citations": f"<p>{_CAPTION}</p>"}
    upstream = _consolidated_upstream(opinions={900: marked, 901: _AMENDED_ORDER})
    facts = _facts(LowerCourtCaseNumbers="(24-50498)")
    with _client(upstream) as client:
        found = match_case(client, facts, case_id="scotus/1")
    assert [(d.docket_id, d.lead_by) for d in found.dockets] == [(12, None)]


def test_a_hit_that_only_cites_the_number_is_dropped() -> None:
    citing = {**_OPINION, "plain_text": "Roe v. Poe\nNo. 24-60001\n" + "x" * 5000 + " 24-50496"}
    upstream = _consolidated_upstream("24-60001", opinions={900: citing})
    with _client(upstream) as client:
        found = match_case(client, _facts())
    assert found.status == "no_cluster"
    assert [d.docket_id for d in found.dockets] == [11]
    assert found.clusters == []
    assert found.requests == len(upstream.requests) <= MAX_REQUESTS_PER_CASE


@pytest.mark.parametrize(
    "overrides",
    [
        # A hit in another court, or filed on another day, is never fetched.
        {"search_hits": [_hit(court="ca9"), _hit(filed="2025-04-10")]},
        # A fetched row that names another court.
        {"docket_rows": {71: {**_docket(71, _COMBINED), "court_id": "ca9"}}},
        # A row with no cluster on the judgment date.
        {"cluster_pages": {("ca5", _COMBINED): [_cluster(801, "2025-06-02", docket=71)]}},
        # A cluster that hangs on some other row.
        {"cluster_pages": {("ca5", _COMBINED): [_cluster(800, "2025-04-09", docket=99)]}},
    ],
)
def test_a_searched_row_is_checked_before_it_counts(overrides: dict[str, Any]) -> None:
    upstream = _consolidated_upstream(**overrides)
    with _client(upstream) as client:
        found = match_case(client, _facts())
    assert found.status == "no_cluster"
    assert [d.docket_id for d in found.dockets] == [11]
    assert found.clusters == []
    if "search_hits" in overrides:
        assert not any(r.url.path.endswith("/dockets/71/") for r in upstream.requests)


def test_the_search_is_not_asked_where_it_cannot_help() -> None:
    # A cluster on the judgment date already hangs on a checked row.
    matched = _matched_upstream(search_hits=[_hit()])
    # No judgment date: nothing dates the opinion asked for.
    undated = _consolidated_upstream()
    with _client(matched) as client:
        match_case(client, _facts())
    with _client(undated) as client:
        found = match_case(client, _facts(LowerCourtDecision=""))
    assert found.status == "no_cluster"
    for upstream in (matched, undated):
        assert not any(r.url.path.endswith("/search/") for r in upstream.requests)


def test_a_number_that_could_break_the_query_is_left_out_of_it() -> None:
    upstream = _consolidated_upstream()
    facts = _facts().model_copy(update={"docket_numbers": ['24-50496" OR "x', "24-50498"]})
    with _client(upstream) as client:
        match_case(client, facts)
    (search,) = [r for r in upstream.requests if r.url.path.endswith("/search/")]
    assert search.url.params["q"] == '"24-50498"'


def test_the_search_adds_at_most_its_stated_requests() -> None:
    hits = [_hit(71), _hit(72), _hit(73)]
    rows = {n: _docket(n, f"24-6000{n}") for n in (71, 72, 73)}
    pages = {
        ("ca5", f"24-6000{n}"): [_cluster(800 + n, "2025-04-09", docket=n, opinions=[900 + n])]
        for n in (71, 72, 73)
    }
    opinions = {900 + n: {**_OPINION, "id": 900 + n, "plain_text": "Other v. Case"} for n in rows}
    upstream = _consolidated_upstream(
        search_hits=hits, docket_rows=rows, cluster_pages=pages, opinions=opinions
    )
    with _client(upstream) as client:
        found = match_case(client, _facts())
    assert found.status == "no_cluster"
    added = [
        r
        for r in upstream.requests
        if r.url.path.endswith("/search/")
        or "/opinions/" in r.url.path
        or r.url.params.get("docket__docket_number", "").startswith("24-6000")
        or r.url.path.rstrip("/").split("/")[-1] in {"71", "72", "73"}
    ]
    assert len(added) == MAX_SEARCH_REQUESTS
    assert not any(r.url.path.endswith("/dockets/73/") for r in upstream.requests)


def test_a_combined_number_with_no_separator_falls_to_the_caption() -> None:
    upstream = _consolidated_upstream("24-50496 (L) 24-50499 (CON)")
    with _client(upstream) as client:
        found = match_case(client, _facts())
    assert [(d.docket_id, d.lead_by) for d in found.dockets] == [(11, None), (71, "caption")]


def test_two_searched_rows_each_bring_their_own_clusters() -> None:
    # The feed filed the panel opinion and an amended one on rows of their own.
    second = "24-50496 (L)"
    upstream = _consolidated_upstream(
        search_hits=[_hit(71), _hit(72)],
        docket_rows={71: _docket(71, _COMBINED), 72: _docket(72, second)},
        cluster_pages={
            ("ca5", _COMBINED): [_cluster(800, "2025-04-09", docket=71, opinions=[900])],
            ("ca5", second): [
                _cluster(810, "2025-04-09", docket=72, opinions=[901]),
                _cluster(811, "2025-06-02", docket=72),
            ],
        },
    )
    with _client(upstream) as client:
        found = match_case(client, _facts())
    assert [(d.docket_id, d.lead_by) for d in found.dockets] == [
        (11, None),
        (71, "docket_number"),
        (72, "docket_number"),
    ]
    assert [(c.cluster_id, c.docket_id) for c in found.clusters] == [
        (800, 71),
        (810, 72),
        (811, 72),
    ]


def test_a_fault_on_the_search_path_leaves_the_number_joins_answer() -> None:
    # The search's row is gone upstream, and so is the caption's opinion.
    gone_row = _consolidated_upstream(docket_rows={})
    gone_opinion = _consolidated_upstream("24-60001", opinions={})
    for upstream in (gone_row, gone_opinion):
        with _client(upstream) as client:
            report = match_cases(client, [CaseInput(label="a", facts=_facts())])
        (found,) = report.matches
        assert found.status == "no_cluster"
        assert [d.docket_id for d in found.dockets] == [11]
        assert found.rehearing is not None and found.rehearing.disposition == "denied"
        assert report.stopped is None


def test_the_worst_case_with_a_search_stays_inside_the_stated_count() -> None:
    numbers = [f"24-5049{n}" for n in range(MAX_LOWER_NUMBERS)]
    by_number = {("ca5", n): [_docket(10 + i, n)] for i, n in enumerate(numbers)}
    # Each row found by number carries a later cluster only, so the search runs.
    pages = {
        ("ca5", n): [_cluster(500 + i, "2025-06-02", docket=10 + i, opinions=[910 + i])]
        for i, n in enumerate(numbers)
    }
    pages[("ca5", "24-60071")] = [_cluster(800, "2025-04-09", docket=71, opinions=[900])]
    pages[("ca5", "24-60072")] = [_cluster(801, "2025-04-09", docket=72, opinions=[901])]
    opinions = {910 + i: {**_OPINION, "id": 910 + i} for i in range(MAX_LOWER_NUMBERS)}
    opinions[900] = {**_OPINION, "plain_text": "Other v. Case"}
    opinions[901] = {**_OPINION, "id": 901, "plain_text": "No. 24-50490-cv (CON)"}
    upstream = _Upstream(
        dockets_by_number=by_number,
        cluster_pages=pages,
        opinions=opinions,
        search_hits=[_hit(71), _hit(72)],
        docket_rows={71: _docket(71, "24-60071"), 72: _docket(72, "24-60072")},
        entries_next=True,
    )
    with _client(upstream) as client:
        found = match_case(client, _facts(LowerCourtCaseNumbers=f"({', '.join(numbers)})"))
    assert found.status == "matched"
    assert [d.lead_by for d in found.dockets] == [None, None, None, "caption"]
    assert found.requests == len(upstream.requests) <= MAX_REQUESTS_PER_CASE
    assert sum(len(c.opinions) for c in found.clusters) == MAX_OPINIONS


@pytest.mark.parametrize("status", [403, 404, 500])
def test_a_fault_on_the_entries_leaves_the_match_and_says_why(status: int) -> None:
    upstream = _matched_upstream(entries_status=status)
    with _client(upstream) as client:
        found = match_case(client, _facts())
    assert found.status == "matched"
    assert found.rehearing is not None
    assert found.rehearing.entries_read == 0
    assert found.rehearing.petition_filed is None
    assert found.rehearing.unavailable is not None
    assert str(status) in found.rehearing.unavailable


def test_a_throttle_on_the_entries_still_stops_the_batch() -> None:
    upstream = _matched_upstream(entries_status=429)
    with _client(upstream) as client:
        report = match_cases(client, [CaseInput(label="a", facts=_facts())])
    assert report.matches == []
    assert report.deferred == ["a"]


def test_entries_past_the_page_cap_leave_the_negatives_unknown() -> None:
    quiet = [{"entry_number": 50, "date_filed": "2025-05-01", "description": "Letter filed."}]
    upstream = _matched_upstream(entries={11: quiet}, entries_next=True)
    with _client(upstream) as client:
        found = match_case(client, _facts())
    assert found.rehearing is not None
    assert found.rehearing.complete is False
    assert found.rehearing.petition_filed is None
    entry_pages = [r for r in upstream.requests if r.url.path.endswith("/docket-entries/")]
    assert len(entry_pages) == MAX_ENTRY_PAGES


def test_rows_past_the_row_cap_leave_the_negatives_unknown() -> None:
    rows = [_docket(11 + n) for n in range(MAX_ENTRY_DOCKETS + 1)]
    quiet = [{"entry_number": 50, "date_filed": "2025-05-01", "description": "Letter filed."}]
    upstream = _matched_upstream(
        dockets_by_number={("ca5", "24-50496"): rows},
        entries={row["id"]: quiet for row in rows},
    )
    with _client(upstream) as client:
        found = match_case(client, _facts())
    assert found.rehearing is not None
    assert found.rehearing.complete is False
    assert found.rehearing.petition_filed is None


def test_no_judgment_date_skips_the_entries_and_says_so() -> None:
    upstream = _matched_upstream()
    with _client(upstream) as client:
        found = match_case(client, _facts(LowerCourtDecision=None))
    assert found.rehearing is not None
    assert found.rehearing.unavailable is not None
    assert "judgment date" in found.rehearing.unavailable
    assert not any(r.url.path.endswith("/docket-entries/") for r in upstream.requests)


def test_a_case_never_exceeds_the_worst_case_request_count() -> None:
    numbers = ", ".join(f"24-5049{n}" for n in range(5))
    rows = {
        ("ca5", f"24-5049{n}"): [_docket(10 + n, f"24-5049{n}")] for n in range(MAX_LOWER_NUMBERS)
    }
    pages = {
        ("ca5", f"24-5049{n}"): [
            _cluster(500 + n, "2025-04-09", docket=10 + n, opinions=[900, 901])
        ]
        for n in range(MAX_LOWER_NUMBERS)
    }
    upstream = _Upstream(
        dockets_by_number=rows,
        cluster_pages=pages,
        opinions={900: _OPINION, 901: {**_OPINION, "id": 901}},
        entries_next=True,
    )
    with _client(upstream) as client:
        found = match_case(client, _facts(LowerCourtCaseNumbers=f"({numbers})"))
    assert found.requests == len(upstream.requests) <= MAX_REQUESTS_PER_CASE
    assert sum(len(c.opinions) for c in found.clusters) == MAX_OPINIONS


def test_an_unmapped_court_spends_nothing() -> None:
    upstream = _Upstream()
    with _client(upstream) as client:
        found = match_case(client, _facts(LowerCourt="Supreme Court of Illinois"))
    assert found.status == "unmapped_court"
    assert found.reason.startswith("state court")
    assert upstream.requests == []


def test_a_docket_with_no_lower_court_spends_nothing() -> None:
    upstream = _Upstream()
    with _client(upstream) as client:
        found = match_case(client, _facts(LowerCourt=None, LowerCourtCaseNumbers=None))
    assert found.status == "no_lower_court"
    assert upstream.requests == []


def _always(status: int) -> CourtListenerClient:
    def answer(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status, json={"detail": "no"})

    client = CourtListenerClient(rate_limiter=default_rate_limiter(10_000, 10_000, 10_000))
    client._client = httpx.Client(base_url=_BASE, transport=httpx.MockTransport(answer))
    return client


@pytest.mark.parametrize(("status", "words"), [(429, "throttling"), (401, "credential")])
def test_match_cases_stops_at_a_batch_wall_and_defers_the_rest(status: int, words: str) -> None:
    cases = [
        CaseInput(label="unmapped", facts=_facts(LowerCourt="Supreme Court of Ohio")),
        CaseInput(label="a", facts=_facts()),
        CaseInput(label="b", facts=_facts()),
    ]
    with _always(status) as client:
        report = match_cases(client, cases)
    assert [m.status for m in report.matches] == ["unmapped_court"]
    assert report.stopped is not None and words in report.stopped
    assert report.deferred == ["a", "b"]


def test_match_cases_records_a_one_case_failure_and_continues() -> None:
    cases = [CaseInput(label="a", facts=_facts()), CaseInput(label="b", facts=_facts())]
    with _always(500) as client:
        report = match_cases(client, cases)
    assert report.counts == {"failed": 2}
    assert report.stopped is None
    assert all(m.requests >= 1 for m in report.matches)


# --- the inputs ------------------------------------------------------------------


def _row(case_id: str, number: str, **extra: Any) -> corpus.CorpusRow:
    return corpus.CorpusRow(case_id=case_id, court="scotus", docket_number=number, **extra)


def test_facts_for_row_prefers_the_live_snapshot(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    with corpus.connect(db) as conn:
        corpus.upsert_rows(
            conn,
            [
                _row(
                    "scotus/1",
                    "25-100",
                    originating_court="ca5",
                    originating_docket_number="24-50496",
                    date_filed=_DOCKETED,
                ),
                _row(
                    "scotus/2",
                    "25-101",
                    originating_court_name="United States Court of Appeals for the Ninth Circuit",
                    originating_docket_number="23-55501",
                ),
            ],
        )
        corpus.upsert_snapshot(conn, "scotus/1", date(2025, 8, 1), _payload())
        first, second = corpus.get_row(conn, "scotus/1"), corpus.get_row(conn, "scotus/2")
        assert first is not None and second is not None
        with_snapshot = facts_for_row(conn, first)
        without = facts_for_row(conn, second)
    assert with_snapshot.judgment_date == _JUDGMENT
    assert with_snapshot.court_id == "ca5"
    # The row's own linkage carries the court and number but no judgment date.
    assert without.court_id == "ca9"
    assert without.docket_numbers == ["23-55501"]
    assert without.judgment_date is None


def test_sample_rows_takes_the_newest_circuit_petitions(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    with corpus.connect(db) as conn:
        corpus.upsert_rows(
            conn,
            [
                _row("scotus/10", "24-900", originating_court="ca2"),
                _row("scotus/11", "25-5", originating_court="ca3"),
                _row("scotus/12", "25-40", originating_court_name="Supreme Court of Ohio"),
                _row("scotus/13", "25A12", originating_court="ca4"),
                _row(
                    "scotus/14",
                    "25-30",
                    originating_court_name="United States Court of Appeals for the Tenth Circuit",
                ),
            ],
        )
        picked = sample_rows(conn, 2)
    assert [r.case_id for r in picked] == ["scotus/14", "scotus/11"]


# --- the command -----------------------------------------------------------------


def test_command_refuses_to_run_without_a_token(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("FEDCOURTS_COURTLISTENER_API_TOKEN", raising=False)
    result = CliRunner().invoke(cli_module.app, ["decision-below", "--docket", "25-100"])
    assert result.exit_code == 2
    assert "token" in result.output


def test_command_refuses_an_empty_request() -> None:
    result = CliRunner().invoke(cli_module.app, ["decision-below"])
    assert result.exit_code == 2


def test_command_caps_the_sample() -> None:
    too_many = str(MAX_SAMPLE + 1)
    result = CliRunner().invoke(cli_module.app, ["decision-below", "--sample", too_many])
    assert result.exit_code == 2
    assert str(MAX_SAMPLE) in result.output


def test_command_matches_a_named_scotus_number(monkeypatch: pytest.MonkeyPatch) -> None:
    class _Court:
        def __init__(self, **_: Any) -> None:
            pass

        def __enter__(self) -> _Court:
            return self

        def __exit__(self, *exc: object) -> None:
            return None

        def get_docket(self, term: int, serial: int) -> dict[str, Any] | None:
            assert (term, serial) == (25, 100)
            return _payload()

    upstream = _matched_upstream()
    monkeypatch.setenv("FEDCOURTS_COURTLISTENER_API_TOKEN", "test-token")
    monkeypatch.setattr(cli_module, "SupremeCourtClient", _Court)
    monkeypatch.setattr(cli_module, "_client", lambda _lane: _client(upstream))
    result = CliRunner().invoke(cli_module.app, ["decision-below", "--docket", "25-100"])
    assert result.exit_code == 0, result.output
    assert "1 of 1 matched" in result.output
    assert '"status": "matched"' in result.output
    # The token reaches the client through settings, never the report.
    assert "test-token" not in result.output


def test_a_body_that_is_not_an_object_fails_its_case_only() -> None:
    def listy(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=["not", "an", "object"])

    client = CourtListenerClient(rate_limiter=default_rate_limiter(10_000, 10_000, 10_000))
    client._client = httpx.Client(base_url=_BASE, transport=httpx.MockTransport(listy))
    cases = [CaseInput(label="a", facts=_facts()), CaseInput(label="b", facts=_facts())]
    with client:
        report = match_cases(client, cases)
    assert report.counts == {"failed": 2}
    assert all("not an object" in m.reason for m in report.matches)


# --- the fill ------------------------------------------------------------------

_TODAY = date(2026, 10, 30)


def test_an_entry_filed_after_the_docketing_is_not_read() -> None:
    # A petition on remand, filed after the SCOTUS docketing, would tell a cell
    # what came of the petition; the reading stops at the docketing.
    later = {
        "entry_number": 60,
        "date_filed": "2025-09-15",
        "description": "PETITION for rehearing en banc filed on remand.",
    }
    undated = {"entry_number": 61, "description": "ORDER granting rehearing en banc."}
    upstream = _matched_upstream(entries={11: [*_POST_JUDGMENT, later, undated]})
    with _client(upstream) as client:
        found = match_case(client, _facts(), case_id="scotus/1")
    assert found.rehearing is not None
    assert found.rehearing.entries_read == 2
    assert [c.entry_number for c in found.rehearing.cites] == [41, 45]
    assert found.rehearing.disposition == "denied"


def _matched() -> tuple[decision_below.DecisionBelowMatch, dict[int, str]]:
    upstream = _matched_upstream()
    with _client(upstream) as client:
        walk = decision_below._Walk(client)
        found = decision_below._match(walk, _facts(), case_id="scotus/1")
    return found, walk.texts


def test_the_opinion_row_carries_the_text_on_the_judgment_date() -> None:
    found, texts = _matched()
    document = opinion_document(found, texts, today=_TODAY, char_cap=10_000)
    assert document is not None
    assert document.kind == "decision-below"
    assert document.case_id == "scotus/1"
    assert document.entry_date == "2025-04-09"
    assert document.url == "https://www.courtlistener.com/opinion/500/"
    assert document.text == _OPINION["plain_text"]
    assert document.truncated is False
    cut = opinion_document(found, texts, today=_TODAY, char_cap=20)
    assert cut is not None and cut.truncated and len(cut.text) == 20
    # No text upstream, or no cluster on or after the judgment date: no row.
    assert opinion_document(found, {}, today=_TODAY, char_cap=10_000) is None
    earlier = found.model_copy(
        update={"clusters": [c for c in found.clusters if not c.on_judgment_date]}
    )
    assert opinion_document(earlier, texts, today=_TODAY, char_cap=10_000) is None


_AMENDED = {**_OPINION, "id": 901, "plain_text": "AMENDED OPINION. Rehearing en banc is denied."}


def _amended_upstream(**overrides: Any) -> _Upstream:
    """The judgment-date opinion, then an amended one filed with the rehearing denial."""
    kwargs: dict[str, Any] = {
        "cluster_pages": {
            ("ca5", "24-50496"): [
                _cluster(500, "2025-04-09", opinions=[900]),
                _cluster(502, "2025-06-02", opinions=[901]),
                # After the SCOTUS docketing: an opinion on remand, never read.
                _cluster(503, "2025-09-15", opinions=[902]),
            ]
        },
        "opinions": {900: _OPINION, 901: _AMENDED},
    }
    kwargs.update(overrides)
    return _matched_upstream(**kwargs)


_PANEL_HTML = (
    '<opinion type="majority">\n<author>HO, Circuit Judge:</author>\n'
    + "<p>The Act of June 6, 1900, ch. 813, "
    + '<span class="citation no-link">31 Stat. 672</span>, says the lands '
    + 'shall <page-number label="754">*754</page-number>be subject to disposal under '
    + "the mining laws &amp; no others.<footnotemark>1</footnotemark> "
    + '<em><span class="citation" data-id="7"><a href="/opinion/7/roe-v-poe/" '
    + 'aria-description="Citation for case: Roe v. Poe">Roe v. Poe</a></span></em> '
    + "holds   as\nmuch.</p>\n"
    + "<heading><strong>I.</strong></heading>\n"
    + "<blockquote>So long as the lands remain public.</blockquote>\n"
    + "<disposition>We <strong>AFFIRM</strong>.</disposition>\n"
    + '<footnote label="1">\n<p>Section 4 allots the lands first.</p>\n</footnote>\n'
    + "</opinion>"
)
_PANEL_TEXT = "\n\n".join(
    [
        "HO, Circuit Judge:",
        "The Act of June 6, 1900, ch. 813, 31 Stat. 672, says the lands shall [*754] be "
        + "subject to disposal under the mining laws & no others.[1] Roe v. Poe holds as much.",
        "I.",
        "So long as the lands remain public.",
        "We AFFIRM.",
        "[1] Section 4 allots the lands first.",
    ]
)


def test_html_text_keeps_the_words_and_marks_pages_and_footnotes() -> None:
    assert html_text(_PANEL_HTML) == _PANEL_TEXT
    # A rendering of extracted text keeps its lines; other markup is read the same way.
    assert html_text('<pre class="inline">Line one\n  Line two</pre>') == "Line one\n  Line two"
    assert (
        html_text(
            '<div><p>Held<sup><a class="footnote" href="#fn1">1</a></sup> for '
            + 'the <span class="star-pagination">*12</span>appellant.<br>So ordered.</p>'
            + "<script>x()</script></div>"
        )
        == "Held[1] for the [*12] appellant. So ordered."
    )
    # A tag upstream never closed costs no text, and its bracket closes in its paragraph.
    assert html_text("<p>An <em>open tag<p>and more") == "An open tag\n\nand more"
    assert html_text('<p>x <page-number label="5">*5<p>more</p>') == "x [*5]\n\nmore"
    # An empty mark leaves no brackets, and an empty footnote's label is not carried on.
    assert html_text('<p>a <page-number label="7"/> b</p>') == "a b"
    assert html_text('<footnote label="1"></footnote><p>Body.</p>') == "Body."
    # A label is one short line; what a browser would not show as the opinion is left out.
    assert html_text('<footnote label="1]\n=== x ===\n and more"><p>Note.</p></footnote>') == (
        "[1] === x === and] Note."
    )
    assert html_text("<head><title>T</title></head><p>a</p><template>t</template>") == "a"
    # Stray end tags over a deep run of open ones are read in linear time.
    assert html_text("<b>" * 20_000 + "word" + "</i>" * 20_000) == "word"
    assert html_text("  <p> </p> ") == ""


def test_opinion_text_prefers_plain_text_and_falls_back_to_the_html_copy() -> None:
    assert opinion_text({"plain_text": "PLAIN", "html_with_citations": "<p>HTML</p>"}) == (
        "PLAIN",
        "plain_text",
    )
    assert opinion_text({"plain_text": " \n", "html_with_citations": "<p>HTML</p>"}) == (
        "HTML",
        "html_with_citations",
    )
    # Markup with no words in it, a field of another type, or neither field: no text.
    assert opinion_text({"plain_text": "", "html_with_citations": "<p> </p>"}) == (None, None)
    assert opinion_text({"plain_text": None, "html_with_citations": 7}) == (None, None)
    assert opinion_text({}) == (None, None)


_PANEL_LEAD = {
    **_OPINION,
    "type": "020lead",
    "download_url": None,
    "local_path": None,
    "plain_text": "",
    "html_with_citations": _PANEL_HTML,
}
_PANEL_DISSENT = {
    **_PANEL_LEAD,
    "id": 903,
    "type": "040dissent",
    "author_str": "Oldham",
    "html_with_citations": "<opinion><p>I respectfully dissent.</p></opinion>",
}


def test_a_panel_opinion_held_only_as_html_is_stored_ahead_of_no_text() -> None:
    """The panel opinion carried as markup, with an order on rehearing in plain text."""
    upstream = _amended_upstream(
        ignore_date_filter=True,
        cluster_pages={
            ("ca5", "24-50496"): [
                _cluster(500, "2025-04-09", opinions=[900, 903]),
                _cluster(502, "2025-06-02", opinions=[901]),
            ]
        },
        opinions={900: _PANEL_LEAD, 903: _PANEL_DISSENT, 901: _AMENDED},
    )
    with _client(upstream) as client:
        walk = decision_below._Walk(client)
        found = decision_below._match(walk, _facts(), case_id="scotus/1")
    assert found.status == "matched"
    panel, later = found.clusters
    assert [(o.opinion_id, o.has_plain_text, o.text_source) for o in panel.opinions] == [
        (900, False, "html_with_citations"),
        (903, False, "html_with_citations"),
    ]
    assert [(o.has_plain_text, o.text_source) for o in later.opinions] == [(True, "plain_text")]
    document = opinion_document(found, walk.texts, today=_TODAY, char_cap=10_000)
    assert document is not None
    note = ", text taken from CourtListener's HTML copy with the markup removed"
    assert document.text == "\n\n".join(
        [
            "=== 010combined (Ho), filed 2025-06-02, after the 2025-04-09 judgment the SCOTUS "
            + "docket names ===\nAMENDED OPINION. Rehearing en banc is denied.",
            f"=== 020lead (Ho), filed 2025-04-09{note} ===\n{_PANEL_TEXT}",
            f"=== 040dissent (Oldham), filed 2025-04-09{note} ===\nI respectfully dissent.",
        ]
    )


def test_a_lone_opinion_read_from_html_says_so_in_its_header() -> None:
    upstream = _matched_upstream(opinions={900: _PANEL_LEAD})
    with _client(upstream) as client:
        walk = decision_below._Walk(client)
        found = decision_below._match(walk, _facts(), case_id="scotus/1")
    document = opinion_document(found, walk.texts, today=_TODAY, char_cap=10_000)
    assert document is not None
    assert document.text == (
        "=== 020lead (Ho), text taken from CourtListener's HTML copy with the markup "
        + f"removed ===\n{_PANEL_TEXT}"
    )
    # An opinion with neither field still yields no row.
    bare = _matched_upstream(opinions={900: {**_PANEL_LEAD, "html_with_citations": ""}})
    with _client(bare) as client:
        walk = decision_below._Walk(client)
        found = decision_below._match(walk, _facts(), case_id="scotus/1")
    assert found.clusters[0].opinions[0].text_source is None
    assert opinion_document(found, walk.texts, today=_TODAY, char_cap=10_000) is None


def test_an_html_copy_beside_the_courts_own_text_is_not_stored_twice() -> None:
    """One cluster holding the court's file and a harvested copy split into two writings."""
    upstream = _matched_upstream(
        cluster_pages={
            ("ca5", "24-50496"): [_cluster(500, "2025-04-09", opinions=[900, 903, 904])]
        },
        opinions={900: _PANEL_LEAD, 903: _PANEL_DISSENT, 904: {**_OPINION, "id": 904}},
    )
    with _client(upstream) as client:
        walk = decision_below._Walk(client)
        found = decision_below._match(walk, _facts(), case_id="scotus/1")
    assert [o.text_source for o in found.clusters[0].opinions] == [
        "html_with_citations",
        "html_with_citations",
        "plain_text",
    ]
    document = opinion_document(found, walk.texts, today=_TODAY, char_cap=10_000)
    assert document is not None
    assert document.text == _OPINION["plain_text"]


def test_the_courts_own_copy_is_read_ahead_of_harvested_ones_listed_first() -> None:
    """Each cluster lists two harvested copies ahead of the court's file; the cap is three."""
    lead, dissent = {**_PANEL_LEAD, "id": 950}, {**_PANEL_DISSENT, "id": 951}
    order_lead, order_dissent = {**_PANEL_LEAD, "id": 960}, {**_PANEL_DISSENT, "id": 961}
    upstream = _amended_upstream(
        ignore_date_filter=True,
        cluster_pages={
            ("ca5", "24-50496"): [
                _cluster(500, "2025-04-09", opinions=[950, 951, 900]),
                _cluster(502, "2025-06-02", opinions=[960, 961, 901]),
            ]
        },
        opinions={
            900: _OPINION,
            901: _AMENDED,
            950: lead,
            951: dissent,
            960: order_lead,
            961: order_dissent,
        },
    )
    with _client(upstream) as client:
        walk = decision_below._Walk(client)
        found = decision_below._match(walk, _facts(), case_id="scotus/1")
    panel, later = found.clusters
    # The later cluster takes two reads, the held one goes to the panel's own file.
    assert [o.opinion_id for o in later.opinions] == [901, 960]
    assert [o.opinion_id for o in panel.opinions] == [900]
    document = opinion_document(found, walk.texts, today=_TODAY, char_cap=10_000)
    assert document is not None
    first, second = document.text.split("\n\n")
    assert first.endswith("===\nAMENDED OPINION. Rehearing en banc is denied.")
    assert second == "=== 010combined (Ho), filed 2025-04-09 ===\n" + str(_OPINION["plain_text"])


def test_an_amended_opinion_filed_before_the_docketing_is_read_first() -> None:
    upstream = _amended_upstream(ignore_date_filter=True)
    with _client(upstream) as client:
        walk = decision_below._Walk(client)
        found = decision_below._match(walk, _facts(), case_id="scotus/1")
    assert found.status == "matched"
    assert [(c.cluster_id, c.on_judgment_date, c.after_judgment) for c in found.clusters] == [
        (500, True, False),
        (502, False, True),
    ]
    document = opinion_document(found, walk.texts, today=_TODAY, char_cap=10_000)
    assert document is not None
    # The newest cluster leads, names its date, and dates the row.
    assert document.url == "https://www.courtlistener.com/opinion/502/"
    assert document.entry_date == "2025-06-02"
    first, second = document.text.split("\n\n")
    assert first.startswith(
        "=== 010combined (Ho), filed 2025-06-02, after the 2025-04-09 judgment the SCOTUS "
        + "docket names ===\nAMENDED OPINION."
    )
    assert second.startswith("=== 010combined (Ho), filed 2025-04-09 ===\nUnited States")
    record = docket_document(found, today=_TODAY)
    assert record is not None
    assert "Opinion cluster 500 (2025-04-09): Published" in record.text
    assert "opinion id(s): 900" in record.text
    assert "Later opinion cluster 502 (2025-06-02, after the judgment date)" in record.text


def test_the_docket_row_names_a_writing_published_with_the_order() -> None:
    quiet = [
        {
            "entry_number": 41,
            "date_filed": "2025-04-23",
            "description": "PETITION for rehearing en banc filed.",
        },
        {
            "entry_number": 45,
            "date_filed": "2025-06-02",
            "description": "ORDER FILED. The petition for rehearing en banc is denied.",
        },
    ]
    with _client(_amended_upstream(entries={11: quiet})) as client:
        found = match_case(client, _facts(), case_id="scotus/1")
    assert found.rehearing is not None
    assert found.rehearing.dissent_noted is None
    assert found.rehearing.disposition_day_clusters == [502]
    record = docket_document(found, today=_TODAY)
    assert record is not None
    assert "  disposition: denied" in record.text
    assert "  dissent noted: not named in the entries read" in record.text
    assert "dissent noted: none in the entries read" not in record.text
    assert (
        "  Published the day rehearing was disposed of: opinion cluster 502 (2025-06-02). "
        + "What the court published that day may be an amended opinion, or its order with"
    ) in record.text
    assert "no absence of a dissent is reported" in record.text
    # Two clusters that day are both named, in the reading's order.
    pair = _amended_upstream(
        entries={11: quiet},
        cluster_pages={
            ("ca5", "24-50496"): [
                _cluster(500, "2025-04-09", opinions=[900]),
                _cluster(505, "2025-06-02"),
                _cluster(502, "2025-06-02", opinions=[901]),
            ]
        },
    )
    with _client(pair) as client:
        both = docket_document(match_case(client, _facts(), case_id="scotus/1"), today=_TODAY)
    assert both is not None
    assert "opinion cluster 502 (2025-06-02), 505 (2025-06-02). What" in both.text
    # A cluster list that ran past one page may hold such a cluster unseen.
    with _client(_matched_upstream(entries={11: quiet}, cluster_next=True)) as client:
        cut = match_case(client, _facts(), case_id="scotus/1")
    assert cut.clusters_truncated and cut.rehearing is not None
    assert cut.rehearing.dissent_noted is None
    assert cut.rehearing.disposition_day_clusters == []
    # With no cluster that day the absence is worded as one, and where an
    # entry names the dissent the record says yes and adds no note.
    with _client(_matched_upstream(entries={11: quiet})) as client:
        plain = docket_document(match_case(client, _facts(), case_id="scotus/1"), today=_TODAY)
    assert plain is not None
    assert "  dissent noted: none in the entries read" in plain.text
    assert "Published the day rehearing was disposed of" not in plain.text
    with _client(_amended_upstream()) as client:
        named = docket_document(match_case(client, _facts(), case_id="scotus/1"), today=_TODAY)
    assert named is not None
    assert "  dissent noted: yes" in named.text
    assert "Published the day rehearing was disposed of" not in named.text


def test_a_later_cluster_alone_is_stored_and_says_what_it_is() -> None:
    upstream = _amended_upstream(
        cluster_pages={("ca5", "24-50496"): [_cluster(502, "2025-06-02", opinions=[901])]}
    )
    # Filed on the day rehearing was denied: a writing on rehearing, not the
    # opinion on the judgment, so it makes no match.
    facts = _facts(LowerCourtRehearingDenied="June 2, 2025")
    with _client(upstream) as client:
        walk = decision_below._Walk(client)
        found = decision_below._match(walk, facts, case_id="scotus/1")
    assert found.status == "no_cluster_on_date"
    assert [c.follows_judgment for c in found.clusters] == [False]
    document = opinion_document(found, walk.texts, today=_TODAY, char_cap=10_000)
    assert document is not None
    assert document.text.startswith("=== 010combined (Ho), filed 2025-06-02, after the")
    record = docket_document(found, today=_TODAY)
    assert record is not None
    assert "Opinion on the judgment date: none on CourtListener" in record.text
    # The later cluster dates the docket record too, past the entries it cites.
    quiet = found.model_copy(update={"rehearing": None})
    dated = docket_document(quiet, today=_TODAY)
    assert dated is not None and dated.entry_date == "2025-06-02"


_EXPLAINED = {**_OPINION, "id": 905, "plain_text": "OPINION. We explain our earlier order."}


def _order_then_opinion_upstream(**overrides: Any) -> _Upstream:
    """A judgment entered by order: the opinion follows, then writings on rehearing."""
    kwargs: dict[str, Any] = {
        "cluster_pages": {
            ("ca5", "24-50496"): [
                _cluster(504, "2025-05-20", opinions=[905]),
                _cluster(502, "2025-06-02", opinions=[901]),
            ]
        },
        "opinions": {901: _AMENDED, 905: _EXPLAINED},
    }
    kwargs.update(overrides)
    return _matched_upstream(**kwargs)


def test_the_opinion_that_follows_a_judgment_order_makes_the_match() -> None:
    upstream = _order_then_opinion_upstream()
    facts = _facts(LowerCourtRehearingDenied="June 2, 2025")
    with _client(upstream) as client:
        walk = decision_below._Walk(client)
        found = decision_below._match(walk, facts, case_id="scotus/1")
    assert found.status == "matched"
    assert found.reason == (
        "no cluster dated 2025-04-09; 1 cluster(s) dated 2025-05-20, the earliest filed "
        + "after it, read as the opinion on a judgment entered by order"
    )
    assert [
        (c.cluster_id, c.on_judgment_date, c.after_judgment, c.follows_judgment)
        for c in found.clusters
    ] == [(504, False, True, True), (502, False, True, False)]
    document = opinion_document(found, walk.texts, today=_TODAY, char_cap=10_000)
    assert document is not None
    first, second = document.text.split("\n\n")
    assert first.startswith(
        "=== 010combined (Ho), filed 2025-06-02, after the 2025-04-09 judgment the SCOTUS "
        + "docket names ===\nAMENDED OPINION."
    )
    assert second.startswith(
        "=== 010combined (Ho), filed 2025-05-20, the earliest opinion after the 2025-04-09 "
        + "judgment the SCOTUS docket names, which has none of its own on CourtListener ===\n"
        + "OPINION. We explain"
    )
    record = docket_document(found, today=_TODAY)
    assert record is not None
    assert "Opinion cluster 504 (2025-05-20, after the judgment date): Published" in record.text
    assert "Later opinion cluster 502 (2025-06-02, after the judgment date)" in record.text
    assert (
        "Opinion on the judgment date: none on CourtListener\n"
        + "  The earliest opinion filed after it is cluster 504 (2025-05-20), read here as the "
        + "court's opinion on a judgment it entered by order: an inference from the dates, to "
        + "be checked against the petition's appendix.\n"
    ) in record.text


def test_a_cluster_on_the_judgment_date_leaves_no_later_one_marked() -> None:
    upstream = _amended_upstream(ignore_date_filter=True)
    with _client(upstream) as client:
        found = match_case(client, _facts(), case_id="scotus/1")
    assert found.status == "matched"
    assert not any(c.follows_judgment for c in found.clusters)


def test_clusters_sharing_the_earliest_later_date_are_all_marked() -> None:
    upstream = _order_then_opinion_upstream(
        cluster_pages={
            ("ca5", "24-50496"): [
                _cluster(504, "2025-05-20", opinions=[905]),
                _cluster(505, "2025-05-20"),
                # Before the judgment date: an earlier stage, never marked.
                _cluster(501, "2024-11-01"),
            ]
        }
    )
    with _client(upstream) as client:
        found = match_case(client, _facts(), case_id="scotus/1")
    assert found.status == "matched"
    assert {c.cluster_id: c.follows_judgment for c in found.clusters} == {
        504: True,
        505: True,
        501: False,
    }
    assert found.reason.startswith("no cluster dated 2025-04-09; 2 cluster(s) dated 2025-05-20")


def test_no_opinion_follows_a_judgment_without_a_docketing_date() -> None:
    upstream = _order_then_opinion_upstream()
    with _client(upstream) as client:
        found = match_case(client, _facts(DocketedDate=None), case_id="scotus/1")
    assert found.status == "no_cluster_on_date"
    assert not any(c.follows_judgment for c in found.clusters)


def test_writings_on_rehearing_leave_the_following_opinion_its_read() -> None:
    upstream = _order_then_opinion_upstream(
        cluster_pages={
            ("ca5", "24-50496"): [
                _cluster(504, "2025-05-20", opinions=[905]),
                _cluster(502, "2025-06-02", opinions=[901, 903, 904]),
            ]
        },
        opinions={n: {**_OPINION, "id": n} for n in (901, 903, 904, 905)},
    )
    with _client(upstream) as client:
        found = match_case(client, _facts(), case_id="scotus/1")
    read = {c.cluster_id: [o.opinion_id for o in c.opinions] for c in found.clusters}
    assert read == {504: [905], 502: [901, 903]}
    assert sum(len(ids) for ids in read.values()) == MAX_OPINIONS


def test_no_opinion_is_marked_where_the_judgment_date_was_not_read_whole() -> None:
    # A cluster list past one page, then an opinion search whose row is gone:
    # either could hide the opinion on the judgment date.
    truncated = _order_then_opinion_upstream(cluster_next=True)
    faulted = _order_then_opinion_upstream(search_hits=[_hit(71)], docket_rows={})
    for upstream in (truncated, faulted):
        with _client(upstream) as client:
            walk = decision_below._Walk(client)
            found = decision_below._match(walk, _facts(), case_id="scotus/1")
        assert found.status == "no_cluster_on_date"
        assert not any(c.follows_judgment for c in found.clusters)
        # The later opinions are still read and stored.
        assert opinion_document(found, walk.texts, today=_TODAY, char_cap=10_000) is not None


def test_a_cluster_filed_after_the_rehearing_denial_is_not_marked() -> None:
    upstream = _order_then_opinion_upstream()
    facts = _facts(LowerCourtRehearingDenied="May 1, 2025")
    with _client(upstream) as client:
        found = match_case(client, facts, case_id="scotus/1")
    assert found.status == "no_cluster_on_date"
    assert not any(c.follows_judgment for c in found.clusters)


def test_a_later_cluster_is_not_read_without_a_docketing_date() -> None:
    upstream = _amended_upstream()
    with _client(upstream) as client:
        found = match_case(client, _facts(DocketedDate=None), case_id="scotus/1")
    assert [(c.cluster_id, c.after_judgment, len(c.opinions)) for c in found.clusters] == [
        (500, False, 1),
        (502, False, 0),
        (503, False, 0),
    ]


def test_the_opinion_cap_falls_on_the_superseded_cluster() -> None:
    upstream = _amended_upstream(
        cluster_pages={
            ("ca5", "24-50496"): [
                _cluster(500, "2025-04-09", opinions=[900, 903]),
                _cluster(502, "2025-06-02", opinions=[901, 904]),
            ]
        },
        opinions={n: {**_OPINION, "id": n} for n in (900, 901, 903, 904)},
    )
    with _client(upstream) as client:
        found = match_case(client, _facts(), case_id="scotus/1")
    read = {c.cluster_id: [o.opinion_id for o in c.opinions] for c in found.clusters}
    assert read == {500: [900], 502: [901, 904]}
    assert sum(len(ids) for ids in read.values()) == MAX_OPINIONS


def test_an_order_with_three_writings_leaves_the_panel_opinion_its_read() -> None:
    upstream = _amended_upstream(
        cluster_pages={
            ("ca5", "24-50496"): [
                _cluster(500, "2025-04-09", opinions=[900]),
                _cluster(502, "2025-06-02", opinions=[901, 903, 904]),
            ]
        },
        opinions={n: {**_OPINION, "id": n} for n in (900, 901, 903, 904)},
    )
    with _client(upstream) as client:
        found = match_case(client, _facts(), case_id="scotus/1")
    read = {c.cluster_id: [o.opinion_id for o in c.opinions] for c in found.clusters}
    assert read == {500: [900], 502: [901, 903]}


def test_the_docket_row_records_the_en_banc_reading_and_its_entries() -> None:
    found, _ = _matched()
    document = docket_document(found, today=_TODAY)
    assert document is not None
    assert document.kind == "lower-court-docket"
    assert document.url == "https://www.courtlistener.com/docket/11/"
    # Dated by the latest entry the reading cites.
    assert document.entry_date == "2025-06-02"
    text = document.text
    assert "Case number(s): 24-50496" in text
    assert "Judgment below (SCOTUS docket): 2025-04-09" in text
    assert "judges: Smith, Ho, Oldham" in text
    assert "petition filed: yes" in text
    assert "disposition: denied" in text
    assert "dissent noted: yes" in text
    assert "entry 45 on docket 11, filed 2025-06-02" in text
    # No docket row found: nothing to record.
    bare = found.model_copy(update={"status": "no_docket", "dockets": []})
    assert docket_document(bare, today=_TODAY) is None


def _seeded(db: Path) -> None:
    with corpus.connect(db) as conn:
        corpus.upsert_rows(
            conn,
            [
                _row(
                    "scotus/1",
                    "25-100",
                    originating_court="ca5",
                    originating_docket_number="24-50496",
                    date_filed=_DOCKETED,
                )
            ],
        )
        corpus.upsert_snapshot(conn, "scotus/1", date(2025, 8, 1), _payload())


def test_an_applied_fill_stores_both_rows_and_stamps_the_case(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    _seeded(db)
    with corpus.connect(db) as conn, _client(_matched_upstream()) as client:
        row = corpus.get_row(conn, "scotus/1")
        assert row is not None
        dry = fill_decision_below(conn, client, [row], apply=False, today=_TODAY, char_cap=10_000)
        assert dry.stored == {"decision-below": 1, "lower-court-docket": 1}
        assert corpus.documents_for_case(conn, "scotus/1") == []
        stamped = corpus.get_row(conn, "scotus/1")
        assert stamped is not None and stamped.decision_below_attempted_at is None
    with corpus.connect(db) as conn, _client(_matched_upstream()) as client:
        row = corpus.get_row(conn, "scotus/1")
        assert row is not None
        applied = fill_decision_below(
            conn, client, [row], apply=True, today=_TODAY, char_cap=10_000
        )
        assert applied.counts == {"matched": 1}
        kinds = [d.kind for d in corpus.documents_for_case(conn, "scotus/1")]
        assert kinds == ["decision-below", "lower-court-docket"]
        stamped = corpus.get_row(conn, "scotus/1")
        assert stamped is not None and stamped.decision_below_attempted_at == _TODAY


def test_a_fill_stopped_at_a_wall_stamps_nothing(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    _seeded(db)
    with corpus.connect(db) as conn, _always(429) as client:
        row = corpus.get_row(conn, "scotus/1")
        assert row is not None
        report = fill_decision_below(conn, client, [row], apply=True, today=_TODAY, char_cap=10_000)
        assert report.stopped is not None and report.deferred == ["scotus/1"]
        again = corpus.get_row(conn, "scotus/1")
        assert again is not None and again.decision_below_attempted_at is None


def test_fill_candidates_order_and_exclusions(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    stale = date(2026, 9, 1)
    recent = date(2026, 10, 20)
    with corpus.connect(db) as conn:
        corpus.upsert_rows(
            conn,
            [
                _row("scotus/1", "25-10", originating_court="ca2"),
                _row("scotus/2", "25-20", originating_court="ca2"),
                _row("scotus/3", "25-5", originating_court="ca2", salience_selected=True),
                _row("scotus/4", "25-30", originating_court="ca2"),
                _row("scotus/5", "25-40", originating_court="ca2"),
                _row("scotus/6", "25-50", originating_court="ca2", date_cert_denied=recent),
                _row("scotus/7", "25-60", originating_court_name="Supreme Court of Ohio"),
                _row("scotus/8", "25-70", originating_court="ca2"),
                _row("scotus/9", "25-80", originating_court="ca2", merits_decided=recent),
            ],
        )
        corpus.stamp_decision_below_attempt(conn, "scotus/4", stale)
        corpus.stamp_decision_below_attempt(conn, "scotus/5", recent)
        corpus.stamp_decision_below_attempt(conn, "scotus/8", stale)
        corpus.upsert_documents(
            conn,
            [
                corpus.CaseDocument(
                    case_id="scotus/8",
                    kind="decision-below",
                    url="https://www.courtlistener.com/opinion/1/",
                    fetched_at=stale,
                    text="stored",
                )
            ],
        )
        picked = fill_candidates(
            conn, today=_TODAY, max_cases=MAX_FILL_CASES, priority=frozenset({"scotus/1"})
        )
        capped = fill_candidates(conn, today=_TODAY, max_cases=2)
    # Priority and salience first (newest first within), then never-attempted
    # newest first, then the stale re-attempts, a stored opinion among them; a
    # recent stamp, a denial, a merits decision and a state court are not walked.
    assert [r.case_id for r in picked] == [
        "scotus/1",
        "scotus/3",
        "scotus/2",
        "scotus/8",
        "scotus/4",
    ]
    assert [r.case_id for r in capped] == ["scotus/3", "scotus/2"]


def test_a_stored_case_is_read_again_and_its_rows_replaced(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    _seeded(db)
    with corpus.connect(db) as conn:
        row = corpus.get_row(conn, "scotus/1")
        assert row is not None
        with _client(_matched_upstream()) as client:
            fill_decision_below(conn, client, [row], apply=True, today=_TODAY, char_cap=10_000)
        # The amended opinion reached upstream after the first walk.
        with _client(_amended_upstream()) as client:
            fill_decision_below(conn, client, [row], apply=True, today=_TODAY, char_cap=10_000)
        stored = {d.kind: d for d in corpus.documents_for_case(conn, "scotus/1")}
    assert stored["decision-below"].text.startswith("=== 010combined (Ho), filed 2025-06-02")
    assert "Later opinion cluster 502" in stored["lower-court-docket"].text


def test_a_faulted_entries_read_keeps_the_stored_docket_row(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    _seeded(db)
    with corpus.connect(db) as conn:
        row = corpus.get_row(conn, "scotus/1")
        assert row is not None
        with _client(_matched_upstream(entries_status=403)) as client:
            first = fill_decision_below(
                conn, client, [row], apply=True, today=_TODAY, char_cap=10_000
            )
        # Nothing stored yet: the row that says the entries were refused is written.
        assert first.stored == {"decision-below": 1, "lower-court-docket": 1}
        with _client(_matched_upstream()) as client:
            fill_decision_below(conn, client, [row], apply=True, today=_TODAY, char_cap=10_000)
        with _client(_matched_upstream(entries_status=403)) as client:
            again = fill_decision_below(
                conn, client, [row], apply=True, today=_TODAY, char_cap=10_000
            )
        stored = {d.kind: d for d in corpus.documents_for_case(conn, "scotus/1")}
    assert again.stored == {"decision-below": 1}
    assert "disposition: denied" in stored["lower-court-docket"].text


def _fill_documents() -> list[corpus.CaseDocument]:
    return [
        corpus.CaseDocument(
            case_id="scotus/1",
            kind=kind,
            url="https://www.courtlistener.com/opinion/1/",
            fetched_at=_TODAY,
            text="x",
        )
        for kind in ("decision-below", "lower-court-docket", "petition")
    ]


@pytest.mark.parametrize(
    "event_id",
    ["evt-petition-disposition", "evt-order-judgment"],
)
def test_a_cert_or_merits_cell_is_handed_both_fill_kinds(event_id: str) -> None:
    kept = provision.documents_for_moment(_fill_documents(), event_id)
    assert [d.kind for d in kept] == ["decision-below", "lower-court-docket", "petition"]


def test_an_interim_cell_is_handed_neither_fill_kind() -> None:
    """An application comes from a district court or an agency the fill does not
    join, so the interim stage is outside LOWER_COURT_STAGES."""
    kept = provision.documents_for_moment(_fill_documents(), "evt-brief-response-disposition")
    assert [d.kind for d in kept] == ["petition"]


def test_neither_fill_kind_is_withheld() -> None:
    assert not (provision.WITHHELD_KINDS & LOWER_COURT_KINDS)
    assert {Stage.cert, Stage.merits} == provision.LOWER_COURT_STAGES


def test_the_fill_command_stores_a_named_case(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "corpus"
    root.mkdir()
    _seeded(corpus.corpus_db_path(root))
    monkeypatch.setenv("FEDCOURTS_CORPUS_ROOT", str(root))
    monkeypatch.setenv("FEDCOURTS_DATA_ROOT", str(tmp_path / "data"))
    monkeypatch.setenv("FEDCOURTS_COURTLISTENER_API_TOKEN", "test-token")
    monkeypatch.setattr(cli_module, "_client", lambda _lane: _client(_matched_upstream()))
    result = CliRunner().invoke(
        cli_module.app, ["enrich-decision-below", "--apply", "--case", "scotus/1"]
    )
    assert result.exit_code == 0, result.output
    assert "stored 1 decision-below, 1 lower-court-docket" in result.output
    assert "test-token" not in result.output
    with corpus.connect(corpus.corpus_db_path(root)) as conn:
        assert len(corpus.documents_for_case(conn, "scotus/1")) == 2


def test_the_fill_command_caps_the_walk() -> None:
    result = CliRunner().invoke(
        cli_module.app, ["enrich-decision-below", "--max-cases", str(MAX_FILL_CASES + 1)]
    )
    assert result.exit_code == 2


_WORKFLOWS = Path(__file__).resolve().parent.parent / ".github" / "workflows"


def _step(workflow: str, job: str, predicate: Any) -> Mapping[str, Any]:
    wf = yaml.safe_load((_WORKFLOWS / workflow).read_text())
    step: Mapping[str, Any] = next(s for s in wf["jobs"][job]["steps"] if predicate(s))
    return step


@pytest.mark.parametrize(
    ("workflow", "job", "program", "expected"),
    [
        (
            "run-pull.yml",
            "live",
            (".venv/bin/fedcourts",),
            ["enrich-decision-below", "--apply", "--max-cases", "6"],
        ),
        (
            "run-analytics.yml",
            "decision-below",
            ("uv", "run", "fedcourts"),
            ["enrich-decision-below", "--max-cases", "25"],
        ),
    ],
)
def test_the_workflows_run_the_fill_with_flags_the_cli_accepts(
    workflow: str, job: str, program: tuple[str, ...], expected: list[str]
) -> None:
    """Both call sites are shell strings no Python check reaches, so a renamed
    flag would surface as a usage error in the job. Click validates every option
    before `--help` fires, so the parse is the check."""
    step = _step(workflow, job, lambda s: "enrich-decision-below" in str(s.get("run") or ""))
    calls = command_argv(step["run"], program)
    assert calls == [expected]
    result = CliRunner().invoke(cli_module.app, [*calls[0], "--help"])
    assert result.exit_code == 0, result.output


def test_the_live_fill_runs_on_the_opinion_steps_windows_and_tolerates_failure() -> None:
    """The fill spends CourtListener budget, so it runs on exactly the four full
    live windows the awaiting-grading step does, and like that step it can never
    fail the live pull whose facts the push and commit carry."""
    fill = _step("run-pull.yml", "live", lambda s: s.get("id") == "enrich-decision-below")
    opinion = _step("run-pull.yml", "live", lambda s: s.get("id") == "enrich-awaiting")
    assert fill["if"] == opinion["if"]
    assert fill["continue-on-error"] is True
    assert "FEDCOURTS_COURTLISTENER_API_TOKEN" in fill["env"]
