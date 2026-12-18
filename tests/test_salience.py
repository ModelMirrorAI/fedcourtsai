"""Tests for the salience gate: the frozen sal-v1 scorer and the selection pass."""

from __future__ import annotations

import itertools
import re
from dataclasses import fields
from datetime import date, timedelta
from pathlib import Path
from types import MappingProxyType
from typing import Literal

import pytest
import yaml
from typer.testing import CliRunner

from fedcourtsai import corpus
from fedcourtsai.cli import app
from fedcourtsai.config import SalienceConfig, load_salience_config
from fedcourtsai.paths import CasePaths
from fedcourtsai.pipeline import asof, caption, cell_context
from fedcourtsai.pipeline import counsel as counsel_module
from fedcourtsai.pipeline import salience as salience_module
from fedcourtsai.pipeline.cert_signals import DEFAULT_DISTRIBUTION_PARSE, DISTRIBUTION_PARSES
from fedcourtsai.pipeline.pull import _in_predict_scope
from fedcourtsai.pipeline.salience import (
    _ARRIVAL_EVENT_ID,
    _CIRCUIT_GRANT_RATE,
    ARRIVAL_SLICE_UNTIL,
    SALIENCE_VERSION,
    SCORERS,
    SalienceScorer,
    _selection_plan,
    apply_salience_selection,
    arrival_draw,
    carve_out,
    distribution_census,
    plan_cohorts,
    reconcile_salience_selection,
    registered_versions,
    salience_band,
    salience_bands,
    salience_score,
    scorer,
    unlatch_overselected,
)
from fedcourtsai.provision import redact_snapshot
from fedcourtsai.schemas import Disposition, EventKind, PredictionContext, Stage

REGULAR_CONFERENCE = date(2026, 1, 9)  # a Term conference (Oct-June)
LONG_CONFERENCE = date(2025, 9, 29)  # the Term's opening long conference (September)
# The selection pass's own date, which the interim reserve's age-out measures to.
_PASS_DATE = date(2026, 10, 29)


def _petition(  # noqa: PLR0913 - a keyword-only test fixture builder, one arg per row feature
    case_id: str,
    *,
    distribution_count: int | None = 1,
    cvsg: bool = False,
    circuit: str | None = None,
    conference: date | None = REGULAR_CONFERENCE,
    docket: str = "25-100",
    selected: bool = False,
    court: str = "scotus",
    date_cert_denied: date | None = None,
    petitioner_title: str | None = None,
) -> corpus.CorpusRow:
    return corpus.CorpusRow.model_validate(
        {
            "case_id": case_id,
            "court": court,
            "petitioner_title": petitioner_title,
            "docket_number": docket,
            "date_filed": date(2025, 10, 1),
            "distribution_count": distribution_count,
            "cvsg_date": date(2026, 1, 2) if cvsg else None,
            "originating_court": circuit,
            "distributed_for_conference": conference,
            "salience_selected": selected,
            "date_cert_denied": date_cert_denied,
        }
    )


# --- the frozen sal-v1 scorer --------------------------------------------------


def test_score_rises_with_relists() -> None:
    r0 = salience_score(_petition("scotus/0", distribution_count=1))  # 0 relists
    r1 = salience_score(_petition("scotus/1", distribution_count=2))  # 1 relist
    r2 = salience_score(_petition("scotus/2", distribution_count=3))  # 2 relists
    assert r0 < r1 < r2
    assert r2 == pytest.approx(0.394 + 0.1 * 0.05)  # relist-2 + default-circuit nudge


def test_cvsg_lifts_a_low_relist_petition_over_the_floor() -> None:
    plain = salience_score(_petition("scotus/a", distribution_count=1))
    cvsg = salience_score(_petition("scotus/b", distribution_count=1, cvsg=True))
    assert cvsg > plain
    assert cvsg == pytest.approx(0.283 + 0.1 * 0.05)
    assert cvsg >= SalienceConfig().floor  # a CVSG petition always clears the floor


def test_circuit_is_only_a_bounded_nudge_not_a_co_equal_signal() -> None:
    # A relist-0 petition from a high-grant circuit must NOT be lifted to that
    # circuit's grant rate (that would double-count the circuit's relist mix); the
    # circuit contributes at most ~0.046 and never clears the floor on its own.
    cadc = salience_score(_petition("scotus/c", distribution_count=1, circuit="cadc"))
    assert cadc == pytest.approx(0.008 + 0.1 * 0.457)
    assert cadc < SalienceConfig().floor


def test_unknown_relist_scores_the_overall_rate() -> None:
    unknown = salience_score(_petition("scotus/u", distribution_count=None))
    assert unknown == pytest.approx(0.024 + 0.1 * 0.05)


# --- the frozen sal-v1 bands ---------------------------------------------------


def test_bands_track_the_relist_cvsg_tier() -> None:
    # The band is the petition's grant-likelihood tier: relist-2+ / CVSG are high,
    # one relist is elevated, relist-0 / never-scanned are baseline.
    assert salience_band(_petition("scotus/h", distribution_count=3)) == "high"  # 2 relists
    assert salience_band(_petition("scotus/v", distribution_count=1, cvsg=True)) == "high"
    assert salience_band(_petition("scotus/e", distribution_count=2)) == "elevated"  # 1 relist
    assert salience_band(_petition("scotus/b", distribution_count=1)) == "baseline"  # 0 relists
    assert salience_band(_petition("scotus/u", distribution_count=None)) == "baseline"


def test_circuit_nudge_never_carries_a_petition_across_a_band_boundary() -> None:
    # The cutpoints sit in the gaps between the relist/CVSG tiers, so even the
    # strongest circuit nudge (cadc) keeps a petition in its trajectory's band.
    for circuit in ("ca1", "cadc"):
        assert salience_band(_petition("scotus/0", distribution_count=1, circuit=circuit)) == (
            "baseline"
        )
        assert salience_band(_petition("scotus/1", distribution_count=2, circuit=circuit)) == (
            "elevated"
        )
        assert salience_band(_petition("scotus/2", distribution_count=3, circuit=circuit)) == "high"


@pytest.mark.parametrize("version", registered_versions())
def test_the_carve_out_set_is_exactly_the_strongest_band(version: str) -> None:
    """The carved set must be a clean prefix of the band order, no band mixed.

    The always-include rule (config floor + code predicates) and the band
    boundaries are separate constants in separate files; what must hold is
    that every band is carved entirely or not at all (a mixed band would give
    the statpack a base rate conditioned on a population its own carve status
    splits) and the fully-carved bands must be the *exact expected prefix*
    per version — sal-v1's is (high,), the original carved-iff-strongest
    identity; the caption-banded versions' is (federal, high), whichever
    caption rule reads the class. Pinning the expected prefix keeps
    the check as strong as the original: a refit that silently carved an
    extra tier fails here. The enumeration
    drives the scorer over every relist state x circuit x CVSG x petitioner
    class, so it spans the achievable lattice of every registered version's
    features; the private constant is imported only to enumerate circuits.

    Parameterized over every registered version, so registering a second scorer
    cannot skip the check that the first one is held to."""
    banding = scorer(version)
    floor = load_salience_config(Path("config")).floor
    circuits = [*_CIRCUIT_GRANT_RATE, "xx-unknown", None]
    titles = (
        "United States",
        "State of Texas",
        "John Doe",
        # federal under caption-v2 only, so the lattice spans the class axis of
        # every registered caption rule and not just the one sal-v2 reads.
        "Office of the United States Trustee",
        None,
    )
    carved_by_band: dict[str, set[bool]] = {band: set() for band in banding.bands}
    for distribution_count in (1, 2, 3, None):
        for circuit in circuits:
            for cvsg in (False, True):
                for title in titles:
                    row = _petition(
                        "scotus/lattice",
                        distribution_count=distribution_count,
                        cvsg=cvsg,
                        circuit=circuit,
                        petitioner_title=title,
                    )
                    score = banding.score(row)
                    band = banding.band(row)
                    carved = banding.carve_out(row, score, floor)
                    carved_by_band[band].add(carved)
    for band, outcomes in carved_by_band.items():
        assert len(outcomes) <= 1, f"{version}: band {band!r} mixes carved and uncarved members"
    fully_carved = tuple(b for b in banding.bands if carved_by_band[b] == {True})
    expected = {
        "sal-v1": ("high",),
        "sal-v2": ("federal", "high"),
        "sal-v3": ("federal", "high"),
        # sal-v4 carves with sal-v3's own predicate, so its prefix must be the
        # same one: the parse pin moves the count a band is read off, never the
        # always-include rule.
        "sal-v4": ("federal", "high"),
        # sal-v5 carves with the same shape read through caption-v3; the
        # call-for-response relist rule moves only the count a tier is read off.
        "sal-v5": ("federal", "high"),
        # sal-v6 is sal-v5's relist rule over sal-v3's caption-v2 carve-in.
        "sal-v6": ("federal", "high"),
        # sal-v7 is sal-v6 with the carve-in read through caption-v4.
        "sal-v7": ("federal", "high"),
        # sal-v8 is sal-v7 with the carve-in read through caption-v5.
        "sal-v8": ("federal", "high"),
        # sal-v9 is sal-v8 with the carve-in read through caption-v6.
        "sal-v9": ("federal", "high"),
        # sal-v10 carves with sal-v9's own predicate: the parse pin moves the
        # count a band is read off, never the always-include rule.
        "sal-v10": ("federal", "high"),
        # Indexed, never `.get` with a self-satisfying fallback: a prefix
        # compared against a prefix of its own length passes for any version,
        # so a new registration must state its carve prefix here or KeyError.
    }[version]
    assert fully_carved == expected, f"{version}: carved bands {fully_carved}, expected {expected}"
    assert fully_carved, f"{version}: no band is carved — the always-include rule reaches nothing"


def test_sal_v3_is_sal_v2_read_through_the_wider_caption_rule() -> None:
    """The only thing sal-v3 moves is which captions read `federal`.

    Same ranking score, same band vocabulary, same carve-in shape — so on a
    caption both rules agree about, the two versions are indistinguishable, and
    on a caption only caption-v2 reads as federal, sal-v3 bands and carves it
    while sal-v2 leaves it on its trajectory tier. Pinning both halves is what
    keeps the delta attributable to the caption rule rather than to a quiet
    refit riding along with it."""
    v2, v3 = scorer("sal-v2"), scorer("sal-v3")
    assert v3.bands == v2.bands
    assert v3.selects_arrivals is v2.selects_arrivals
    floor = load_salience_config(Path("config")).floor

    for title in ("United States", "State of Texas", "John Doe", None):
        row = _petition("scotus/agreed", distribution_count=1, petitioner_title=title)
        assert v3.score(row) == v2.score(row), title
        assert v3.band(row) == v2.band(row), title
        assert v3.carve_out(row, v3.score(row), floor) == v2.carve_out(row, v2.score(row), floor)

    widened = _petition(
        "scotus/widened",
        distribution_count=1,  # relist-0: nothing but the caption can carve it in
        petitioner_title="Office of the United States Trustee",
    )
    assert v2.band(widened) == "baseline"
    assert v2.carve_out(widened, v2.score(widened), floor) is False
    assert v3.band(widened) == "federal"
    assert v3.carve_out(widened, v3.score(widened), floor) is True


def test_sal_v4_is_sal_v3_with_the_parse_pin_moved_and_nothing_else() -> None:
    """The registration's whole scope, pinned: same callables, one changed field.

    sal-v4 is registered under a statistical review scoped to "sal-v3 with the
    pinned distribution parse changed and nothing else", so the identity is not a
    remark about the code but the boundary of what was reviewed. Pinning the
    scoring callables as *the same objects* is stronger than pinning their
    outputs on a sample: a copied-and-then-edited band rule would agree on every
    row a test enumerated and still be a second implementation free to drift.

    The parse itself is not exercised here because it is not a scoring input the
    scorer reads — it is the label naming which reading of the DISTRIBUTED phrase
    filled `distribution_count` before the row reached the scorer, so on any one
    row the two versions score, band and carve identically by construction.
    """
    v3, v4 = scorer("sal-v3"), scorer("sal-v4")
    assert v4.distribution_parse == "dist-v2"
    assert v3.distribution_parse == "dist-v1"
    assert v4.score is v3.score
    assert v4.band is v3.band
    assert v4.carve_out is v3.carve_out
    assert v4.reachable is v3.reachable
    assert v4.admits is v3.admits is None
    assert v4.bands == v3.bands
    assert v4.selects_arrivals is v3.selects_arrivals
    # Every field but the version label and the parse, exhaustively — so a field
    # added to the record later cannot slip into sal-v4 unreviewed.
    moved = {"version", "distribution_parse"}
    assert {f.name for f in fields(SalienceScorer)} - moved == {
        "score",
        "band",
        "bands",
        "carve_out",
        "selects_arrivals",
        "reachable",
        "admits",
    }


def test_the_active_version_pins_the_default_parse_and_earlier_pins_stay() -> None:
    """An activation that changes the pinned parse is one commit moving two constants.

    A sal-v4 context frozen while the corpus `distribution_count` column still
    held `dist-v1` counts would compare a narrower prediction-time count against
    a wider resolution-time one, breaking the relist-increment claim's "the count
    never falls" premise upward. So the parse registry's default — the reading
    the column is written at — moves in the same commit as the active version,
    and the column is re-derived under the incoming parse before either does.
    sal-v4's activation moved the pair to `dist-v2`, and sal-v10's to `dist-v3`.
    """
    assert DEFAULT_DISTRIBUTION_PARSE == "dist-v3"
    # Not `salience_bands()`: sal-v10 shares sal-v9's band tuple object, so a
    # band comparison passes either way and would guard nothing. The parse is
    # the field the two versions differ in, so it is the one that distinguishes
    # an active sal-v9 from an active sal-v10.
    assert scorer().distribution_parse == "dist-v3"
    assert scorer().distribution_parse == DEFAULT_DISTRIBUTION_PARSE
    # The versions pointed away from stay registered and unmoved: activation
    # re-points the pointer, it never edits a version.
    assert SCORERS["sal-v9"].distribution_parse == "dist-v2"
    assert SCORERS["sal-v4"].distribution_parse == "dist-v2"
    assert SCORERS["sal-v3"].distribution_parse == "dist-v1"


# --- sal-v5: registered beside sal-v4, not active ------------------------------


def _v5_row(
    case_id: str = "scotus/v5",
    *,
    distribution_count: int | None = 2,
    distributed_after_call: int | None = None,
    opening_writ: str | None = None,
    petitioner_title: str | None = "John Doe",
    counsel: list[corpus.CounselEntry] | None = None,
    conference: date | None = REGULAR_CONFERENCE,
) -> corpus.CorpusRow:
    return corpus.CorpusRow(
        case_id=case_id,
        court="scotus",
        docket_number="25-100",
        petitioner_title=petitioner_title,
        date_filed=date(2025, 10, 1),
        distribution_count=distribution_count,
        distributed_after_call=distributed_after_call,
        opening_writ=opening_writ,
        counsel=counsel or [],
        distributed_for_conference=conference,
    )


def test_sal_v5_is_registered_and_never_active() -> None:
    """sal-v5 is scored and published beside the live scorer and never becomes it:
    its caption-v3 reading carries post-outcome information."""
    assert "sal-v5" in SCORERS
    assert SALIENCE_VERSION != "sal-v5"
    assert registered_versions()[0] != "sal-v5"
    v4, v5 = scorer("sal-v4"), scorer("sal-v5")
    assert v5.bands == v4.bands
    assert v5.distribution_parse == v4.distribution_parse == "dist-v2"
    assert v5.selects_arrivals is v4.selects_arrivals is True


def test_sal_v5_reads_as_sal_v4_without_any_of_its_three_inputs() -> None:
    """No call for response, no Solicitor General counsel, no Rule 20 entry: the
    three changes are the whole of sal-v5, so on such a row it scores, bands and
    carves exactly as sal-v4 does — which is also what it reads on a decided row
    whose new columns the back-fill has not reached."""
    v4, v5 = scorer("sal-v4"), scorer("sal-v5")
    floor = load_salience_config(Path("config")).floor
    for count in (None, 0, 1, 2, 3, 4):
        for title in ("United States", "State of Texas", "John Doe", "Michael Smith, Warden"):
            row = _v5_row(distribution_count=count, petitioner_title=title)
            assert v5.score(row) == v4.score(row), (count, title)
            assert v5.band(row) == v4.band(row), (count, title)
            assert v5.reachable_bands(row) == v4.reachable_bands(row), (count, title)
            assert v5.carve_out(row, v5.score(row), floor) == v4.carve_out(
                row, v4.score(row), floor
            )
            assert v5.in_segment(row) and v4.in_segment(row)


@pytest.mark.parametrize("version", ["sal-v5", "sal-v6", "sal-v7"])
def test_the_relist_rule_does_not_count_a_superseded_first_distribution(version: str) -> None:
    """A call for response takes the petition off its first conference, so the
    distribution after the response is the conference it was deferred to."""
    v4, v5 = scorer("sal-v4"), scorer(version)
    once_more = _v5_row(distribution_count=2, distributed_after_call=1)
    assert salience_module.call_for_response_superseded(once_more)
    assert v4.band(once_more) == "elevated"  # sal-v4 reads the second trip as a relist
    assert v5.band(once_more) == "baseline"
    # A real relist after that conference is a relist again.
    relisted = _v5_row(distribution_count=3, distributed_after_call=2)
    assert v4.band(relisted) == "high"
    assert v5.band(relisted) == "elevated"
    # A call before any distribution supersedes nothing.
    called_first = _v5_row(distribution_count=2, distributed_after_call=2)
    assert not salience_module.call_for_response_superseded(called_first)
    assert v5.band(called_first) == v4.band(called_first)
    # A call no distribution has followed yet supersedes nothing either.
    pending_call = _v5_row(distribution_count=2, distributed_after_call=0)
    assert v5.band(pending_call) == v4.band(pending_call) == "elevated"
    # Never parsed: still the unknown sentinel.
    unparsed = _v5_row(distribution_count=None, distributed_after_call=1)
    assert v5.score(unparsed) == v4.score(unparsed)


_PROPERTY_EVENTS = ("reschedule", "call", "redistribution", "relist")


def _docket_after(events: tuple[str, ...]) -> list[dict[str, str]]:
    """A live proceedings list: one distribution, then ``events`` in order.

    Each event is dated after the last, and each distribution names a fresh
    conference after every earlier one — a reschedule moves the petition to
    one, a redistribution follows a response, a relist follows a conference.
    """
    day = date(2025, 10, 1)
    conference = date(2025, 10, 10)
    entries = [
        {"Date": "Sep 30 2025", "Text": "Petition for a writ of certiorari filed."},
        {"Date": day.strftime("%b %d %Y"), "Text": "DISTRIBUTED for Conference of 10/10/2025."},
    ]

    def distribute() -> None:
        nonlocal conference
        conference = date.fromordinal(max(conference.toordinal(), day.toordinal()) + 10)
        entries.append(
            {
                "Date": day.strftime("%b %d %Y"),
                "Text": f"DISTRIBUTED for Conference of {conference:%m/%d/%Y}.",
            }
        )

    for event in events:
        day = date.fromordinal(day.toordinal() + 3)
        if event == "reschedule":
            entries.append({"Date": day.strftime("%b %d %Y"), "Text": "Rescheduled."})
            distribute()
        elif event == "call":
            entries.append(
                {"Date": day.strftime("%b %d %Y"), "Text": "Response Requested. (Due 30 days)"}
            )
        else:  # a redistribution after the response, or a relist after a conference
            day = date.fromordinal(max(day.toordinal(), conference.toordinal() + 1))
            distribute()
    return entries


@pytest.mark.parametrize("version", ["sal-v5", "sal-v6", "sal-v7"])
def test_the_relist_rule_band_never_weakens_over_any_order_of_docket_events(version: str) -> None:
    """The statpack's risk sets read a band as monotone over a petition's life.

    Every sequence of up to four events from {reschedule, call, redistribution,
    relist}, every prefix banded off the as-of projection (the same parsers
    ingest latches the columns with): the band of each version reading the
    call-for-response relist rule never weakens."""
    v5 = scorer(version)
    rank = {band: index for index, band in enumerate(v5.bands)}
    base = _v5_row(distribution_count=None)
    checked = 0
    for length in range(1, 5):
        for events in itertools.product(_PROPERTY_EVENTS, repeat=length):
            bands = []
            for cut in range(length + 1):
                payload = {"ProceedingsandOrder": _docket_after(events[:cut])}
                projected = asof.project_row(
                    base, payload, cutoff=None, provenance="dated", parse="dist-v2"
                ).row
                bands.append(v5.band(projected))
            ranks = [rank[band] for band in bands]
            assert ranks == sorted(ranks, reverse=True), (events, bands)
            checked += 1
    assert checked == 4 + 16 + 64 + 256


@pytest.mark.parametrize("version", ["sal-v5", "sal-v6", "sal-v7"])
def test_a_call_after_a_reschedule_or_relist_never_removes_a_counted_relist(version: str) -> None:
    """The two scenarios the review raised: a petition at two distributions after
    a reschedule (`elevated`) and at three (`high`) keeps its band when a call
    for response arrives, and only a distribution after the call is discounted."""
    v5 = scorer(version)
    base = _v5_row(distribution_count=None)

    def band(events: tuple[str, ...]) -> str:
        payload = {"ProceedingsandOrder": _docket_after(events)}
        row = asof.project_row(base, payload, cutoff=None, provenance="dated").row
        return v5.band(row)

    assert band(("reschedule",)) == "elevated"
    assert band(("reschedule", "call")) == "elevated"
    assert band(("reschedule", "relist")) == "high"
    assert band(("reschedule", "relist", "call")) == "high"
    # The redistribution after the call is the deferred conference, not a relist.
    assert band(("reschedule", "call", "redistribution")) == "elevated"


def test_sal_v5_bands_and_carves_an_sg_represented_warden_as_federal() -> None:
    """caption-v3 under sal-v5: the Warden caption is state under sal-v4, and the
    Solicitor General's appearance for the petitioner makes it federal — the
    band and the arrival carve-in both — at a relist-0 trajectory."""
    v4, v5 = scorer("sal-v4"), scorer("sal-v5")
    floor = load_salience_config(Path("config")).floor
    sg = corpus.CounselEntry(
        party="Michael Smith",
        attorney="D. John Sauer",
        role=corpus.CounselRole.petitioner,
        counsel_of_record=True,
    )
    row = _v5_row(distribution_count=1, petitioner_title="Michael Smith, Warden", counsel=[sg])
    assert v4.band(row) == "state"
    assert v4.carve_out(row, v4.score(row), floor) is False
    assert v5.band(row) == "federal"
    assert v5.reachable_bands(row) == ("federal",)
    assert v5.carve_out(row, v5.score(row), floor) is True
    # The same office opposing cert says nothing about who is asking.
    opposing = sg.model_copy(update={"role": corpus.CounselRole.respondent})
    respondent_side = _v5_row(
        distribution_count=1, petitioner_title="Michael Smith, Warden", counsel=[opposing]
    )
    assert v5.band(respondent_side) == "state"


def test_sal_v6_shares_sal_v5s_relist_rule_and_writ_scope() -> None:
    """sal-v6 is sal-v5's relist rule and writ scope, as the same callables, over
    sal-v4's band vocabulary, pinning the default parse."""
    assert "sal-v6" in SCORERS and "sal-v5" in SCORERS
    v4, v5, v6 = scorer("sal-v4"), scorer("sal-v5"), scorer("sal-v6")
    assert v6.bands == v4.bands
    assert v6.distribution_parse == "dist-v2"
    assert v6.selects_arrivals is True
    assert v6.score is v5.score
    assert v6.admits is v5.admits


def test_sal_v6_reads_the_petitioner_class_through_caption_v2() -> None:
    """The Solicitor General's office listed for the petitioner does not move a
    sal-v6 band, carve-in or ladder: the Warden caption reads `state`, as under
    sal-v4, where sal-v5's caption-v3 reads `federal`."""
    v4, v5, v6 = scorer("sal-v4"), scorer("sal-v5"), scorer("sal-v6")
    floor = load_salience_config(Path("config")).floor
    sg = corpus.CounselEntry(
        party="Michael Smith",
        attorney="D. John Sauer",
        role=corpus.CounselRole.petitioner,
        counsel_of_record=True,
    )
    row = _v5_row(distribution_count=1, petitioner_title="Michael Smith, Warden", counsel=[sg])
    assert v5.band(row) == "federal"
    assert v6.band(row) == v4.band(row) == "state"
    assert v6.reachable_bands(row) == v4.reachable_bands(row)
    assert v6.carve_out(row, v6.score(row), floor) is False


def test_sal_v6_reads_as_sal_v4_without_a_call_or_a_writ() -> None:
    """With no call for response and no Rule 20 entry, sal-v6 scores, bands,
    carves and ladders exactly as sal-v4, counsel or none: its only inputs
    beyond sal-v4's are the two that are absent."""
    v4, v6 = scorer("sal-v4"), scorer("sal-v6")
    floor = load_salience_config(Path("config")).floor
    sg = corpus.CounselEntry(
        party="United States", attorney="D. John Sauer", role=corpus.CounselRole.petitioner
    )
    for count in (None, 0, 1, 2, 3, 4):
        for title in ("United States", "State of Texas", "John Doe", "Michael Smith, Warden"):
            for counsel in ([], [sg]):
                row = _v5_row(distribution_count=count, petitioner_title=title, counsel=counsel)
                key = (count, title, bool(counsel))
                assert v6.score(row) == v4.score(row), key
                assert v6.band(row) == v4.band(row), key
                assert v6.reachable_bands(row) == v4.reachable_bands(row), key
                assert v6.carve_out(row, v6.score(row), floor) == v4.carve_out(
                    row, v4.score(row), floor
                ), key
                assert v6.in_segment(row), key


def test_sal_v10_is_the_active_version() -> None:
    """sal-v10 is the active scorer: the live pass scores, latches and stamps under
    it, it leads every all-versions report, and it pins the default parse, which
    moved with it. It is sal-v9 in everything but the parse pin, as the same
    callables; sal-v9 is sal-v8's relist rule, writ scope and parse pin, as
    sal-v8 is sal-v7's and sal-v7 is sal-v6's."""
    assert "sal-v10" in SCORERS
    assert SALIENCE_VERSION == "sal-v10"
    assert scorer().version == "sal-v10"
    assert registered_versions()[0] == "sal-v10"
    assert scorer().distribution_parse == DEFAULT_DISTRIBUTION_PARSE == "dist-v3"
    v6, v7, v8, v9 = (scorer(f"sal-v{n}") for n in (6, 7, 8, 9))
    v10 = scorer("sal-v10")
    assert v10.bands == v9.bands and v10.selects_arrivals is v9.selects_arrivals
    assert v10.score is v9.score and v10.band is v9.band and v10.admits is v9.admits
    assert v10.carve_out is v9.carve_out and v10.reachable is v9.reachable
    assert v9.bands == v8.bands == v7.bands == v6.bands
    assert {v.distribution_parse for v in (v6, v7, v8, v9)} == {"dist-v2"}
    assert v9.selects_arrivals is v8.selects_arrivals is v7.selects_arrivals is True
    assert v9.score is v8.score is v7.score is v6.score
    assert v9.admits is v8.admits is v7.admits is v6.admits


def _sg_for_petitioner(party: str, *, of_record: bool = True) -> corpus.CounselEntry:
    return corpus.CounselEntry(
        party=party,
        attorney="D. John Sauer",
        role=corpus.CounselRole.petitioner,
        counsel_of_record=of_record,
    )


def test_sal_v7_bands_and_carves_an_sg_represented_warden_as_federal() -> None:
    """The office as counsel of record for the captioned Warden moves the band,
    the carve-in and the ladder to `federal` under sal-v7, where sal-v6 reads the
    sub-national officer fallback's `state`."""
    v6, v7 = scorer("sal-v6"), scorer("sal-v7")
    floor = load_salience_config(Path("config")).floor
    row = _v5_row(
        distribution_count=1,
        petitioner_title="Juan Baltazar, Warden, et al.",
        counsel=[_sg_for_petitioner("Baltazar, Warden, et al.")],
    )
    assert v6.band(row) == "state"
    assert v7.band(row) == "federal"
    assert v7.reachable_bands(row) == ("federal",)
    assert v7.carve_out(row, v7.score(row), floor) is True
    assert v6.carve_out(row, v6.score(row), floor) is False


def test_sal_v7_never_reads_a_supporting_amicus_or_a_consolidation() -> None:
    """The two post-outcome shapes that set sal-v5 aside: the office listed under
    the petitioner for "United States" on a private or state petition. sal-v5
    reads both `federal`; sal-v7 reads each exactly as sal-v6 does."""
    v5, v6, v7 = scorer("sal-v5"), scorer("sal-v6"), scorer("sal-v7")
    for title in (
        "International Partners for Ethical Care, Inc., et al.",
        "Mark Brnovich, Attorney General of Arizona, et al.",
    ):
        row = _v5_row(
            distribution_count=1,
            petitioner_title=title,
            counsel=[_sg_for_petitioner("United States")],
        )
        assert v5.band(row) == "federal", title
        assert v7.band(row) == v6.band(row) != "federal", title
        assert v7.reachable_bands(row) == v6.reachable_bands(row), title


def test_sal_v7_reads_as_sal_v6_without_the_office_for_the_captioned_petitioner() -> None:
    """With no office entry for the captioned petitioner, sal-v7 scores, bands,
    carves, ladders and scopes exactly as sal-v6: caption-v4's counsel check is
    its only input beyond sal-v6's."""
    v6, v7 = scorer("sal-v6"), scorer("sal-v7")
    floor = load_salience_config(Path("config")).floor
    others = [
        [],
        [_sg_for_petitioner("United States")],
        [_sg_for_petitioner("Somebody Else")],
        [_sg_for_petitioner("John Doe", of_record=False)],
        [_sg_for_petitioner("John Doe").model_copy(update={"role": corpus.CounselRole.respondent})],
    ]
    for count in (None, 0, 1, 2, 3, 4):
        for after in (None, 1):
            for title in ("United States", "State of Texas", "John Doe", "Michael Smith, Warden"):
                for counsel in others:
                    row = _v5_row(
                        distribution_count=count,
                        distributed_after_call=after,
                        petitioner_title=title,
                        counsel=counsel,
                    )
                    key = (count, after, title, counsel)
                    assert v7.score(row) == v6.score(row), key
                    assert v7.band(row) == v6.band(row), key
                    assert v7.reachable_bands(row) == v6.reachable_bands(row), key
                    assert v7.carve_out(row, v7.score(row), floor) == v6.carve_out(
                        row, v6.score(row), floor
                    ), key
                    assert v7.in_segment(row) == v6.in_segment(row), key


@pytest.mark.parametrize("version", ["sal-v5", "sal-v6", "sal-v7"])
def test_the_writ_scope_leaves_rule_20_writs_out_of_scoring_and_selection(version: str) -> None:
    """A Rule 20 writ is outside the writ-scoped versions' segment: not scored, not cohorted, not
    carved in. A sealed certiorari petition captioned "In re …" stays in, because
    the opening entry, not the caption, classifies — and sal-v4 still scores both."""
    config = SalienceConfig(per_conference_capacity=5, floor=0.28)
    writ = _v5_row(
        "scotus/writ",
        distribution_count=3,  # relist-2: `high`, carved in under any version that sees it
        opening_writ="rule-20",
        petitioner_title="In re Smith",
    )
    sealed = _v5_row(
        "scotus/sealed",
        distribution_count=3,
        opening_writ="certiorari",
        petitioner_title="In re Grand Jury Subpoena",
    )
    unparsed = _v5_row("scotus/unparsed", distribution_count=3, opening_writ=None)
    rows = [writ, sealed, unparsed]
    v5 = scorer(version)
    assert not v5.in_segment(writ)
    assert v5.in_segment(sealed) and v5.in_segment(unparsed)
    assert corpus.is_rule_20_writ(writ) and not corpus.is_rule_20_writ(sealed)

    v5_scores, v5_pick, v5_eligible, _ = plan_cohorts(rows, config, version=v5)
    assert v5_eligible == 2
    assert set(v5_scores) == {"scotus/sealed", "scotus/unparsed"}
    assert set(v5_pick) == {"scotus/sealed", "scotus/unparsed"}

    v4_scores, v4_pick, v4_eligible, _ = plan_cohorts(rows, config, version=scorer("sal-v4"))
    assert "scotus/writ" in v4_scores
    assert v4_eligible == 3
    assert set(v4_pick) == {"scotus/writ", "scotus/sealed", "scotus/unparsed"}


def test_the_live_pass_leaves_a_rule_20_writ_out_under_the_active_version(
    tmp_path: Path,
) -> None:
    """The live pass's scope is the active version's (sal-v6's writ scope, shared
    by sal-v7, sal-v8 and sal-v9), so a Rule 20 writ is neither scored nor latched, while a
    certiorari petition beside it is."""
    writ = _v5_row("scotus/writ", distribution_count=3, opening_writ="rule-20")
    cert = _v5_row("scotus/cert", distribution_count=3, opening_writ="certiorari")
    db = _seed(tmp_path, [writ, cert])
    with corpus.connect(db) as conn:
        result = reconcile_salience_selection(
            conn,
            _data_root(tmp_path),
            SalienceConfig(per_conference_capacity=1),
            apply=True,
            as_of=_PASS_DATE,
        )
    assert result.version == "sal-v10"
    assert _selected_ids(db) == {"scotus/cert"}


def test_the_live_pass_stamps_a_refused_writ_as_deferred(tmp_path: Path) -> None:
    """A Rule 20 writ the active segment refuses is stamped with the active
    version and no score, so the gate reads it as deferred rather than failing
    open into the predict scope, and a score an older version left on it is
    cleared."""
    writ = _v5_row("scotus/writ", distribution_count=3, opening_writ="rule-20")
    fresh = _v5_row("scotus/fresh-writ", distribution_count=3, opening_writ="rule-20")
    cert = _v5_row("scotus/cert", distribution_count=3, opening_writ="certiorari")
    db = _seed(tmp_path, [writ, fresh, cert])
    with corpus.connect(db) as conn:
        conn.execute(
            "UPDATE cases SET salience_score = 0.4, salience_version = 'sal-v4' "
            "WHERE case_id = 'scotus/writ'"
        )
        conn.commit()
        reconcile_salience_selection(
            conn,
            _data_root(tmp_path),
            SalienceConfig(per_conference_capacity=1),
            apply=True,
            as_of=_PASS_DATE,
        )
        for case_id in ("scotus/writ", "scotus/fresh-writ"):
            row = corpus.get_row(conn, case_id)
            assert row is not None
            assert row.salience_version == SALIENCE_VERSION
            assert row.salience_score is None
            assert corpus.is_salience_deferred(row)
        kept = corpus.get_row(conn, "scotus/cert")
        assert kept is not None and kept.salience_score is not None
        assert not corpus.is_salience_deferred(kept)


def test_the_active_scorer_is_what_the_bare_helpers_dispatch_to() -> None:
    """The module-level helpers are delegations, not a second implementation.

    Every existing caller reads `salience_score` / `salience_band` /
    `carve_out` as "the live scorer", so those names have to stay pinned to the
    registry's active entry rather than to whichever function happens to be
    defined beside them."""
    row = _petition("scotus/1", distribution_count=3, circuit="ca9")
    active = scorer()
    assert active.version == SALIENCE_VERSION
    assert active.score(row) == salience_score(row)
    assert active.band(row) == salience_band(row)
    assert active.bands == salience_bands()
    assert active.carve_out(row, salience_score(row), 0.28) == carve_out(
        row, salience_score(row), 0.28
    )


def test_registered_versions_leads_with_the_active_one() -> None:
    """Report cell order is stable across runs and puts the live scorer first."""
    versions = registered_versions()
    assert versions[0] == SALIENCE_VERSION
    assert set(versions) == set(SCORERS)
    assert list(versions[1:]) == sorted(versions[1:])


def test_an_unregistered_version_raises_rather_than_falling_back() -> None:
    """A caller asking for a scorer this process cannot produce wants an error.

    Falling back to the active scorer would silently return output banded under
    a version the caller did not ask for — which is exactly the confusion the
    version pin exists to prevent."""
    with pytest.raises(KeyError):
        scorer("sal-v0")


def test_every_registered_scorer_reports_its_own_version() -> None:
    """The registry key and the record's label cannot drift apart."""
    for version, entry in SCORERS.items():
        assert entry.version == version
        assert entry.bands, f"{version} declares no bands"
        assert len(set(entry.bands)) == len(entry.bands), f"{version} repeats a band name"


def test_salience_bands_are_ordered_strongest_first() -> None:
    assert salience_bands() == ("federal", "high", "state", "elevated", "baseline")


# --- the selection pass --------------------------------------------------------


def _data_root(tmp_path: Path) -> Path:
    """The git ledger root the pass mints each arrival event's `event.yaml` into."""
    return tmp_path / "data"


def _seed(tmp_path: Path, rows: list[corpus.CorpusRow]) -> Path:
    db = corpus.corpus_db_path(tmp_path / "corpus")
    with corpus.connect(db) as conn:
        corpus.upsert_rows(conn, rows)
    return db


def _selected_ids(db: Path) -> set[str]:
    with corpus.connect(db) as conn:
        return {r.case_id for r in corpus.iter_rows(conn, court="scotus") if r.salience_selected}


def test_ranks_and_caps_to_n_with_carveouts_above_n(tmp_path: Path) -> None:
    # Five below-floor relist-0 petitions (ranked, cap bites) plus one CVSG
    # carve-out. N=3: the CVSG is always in, and the top 3 of the five ranked fill
    # to N — so the realized selected count is 4, above N (carve-outs sit above N).
    rows = [_petition(f"scotus/{i}", distribution_count=1) for i in range(5)]
    rows.append(_petition("scotus/cvsg", distribution_count=1, cvsg=True))
    db = _seed(tmp_path, rows)
    config = SalienceConfig(per_conference_capacity=3, floor=0.28)
    with corpus.connect(db) as conn:
        result = reconcile_salience_selection(
            conn, _data_root(tmp_path), config, apply=True, as_of=_PASS_DATE
        )
    selected = _selected_ids(db)
    assert "scotus/cvsg" in selected  # carve-out, above N
    # The five relist-0 rows tie on score, so the cap takes the 3 lowest case_ids.
    assert {"scotus/0", "scotus/1", "scotus/2"} <= selected
    assert "scotus/3" not in selected and "scotus/4" not in selected
    assert result.newly_selected == 4
    assert result.version == SALIENCE_VERSION


def test_selection_is_sticky_across_runs(tmp_path: Path) -> None:
    # Round 1 selects the top-2 of three relist-0 petitions (a, b by case_id).
    # Round 2 adds a relist-1 petition that out-ranks them; the cap would now drop
    # 'b', but the one-way latch keeps it — a case selected once stays selected.
    db = _seed(tmp_path, [_petition(f"scotus/{c}", distribution_count=1) for c in "abc"])
    config = SalienceConfig(per_conference_capacity=2, floor=0.28)
    with corpus.connect(db) as conn:
        reconcile_salience_selection(
            conn, _data_root(tmp_path), config, apply=True, as_of=_PASS_DATE
        )
    assert _selected_ids(db) == {"scotus/a", "scotus/b"}
    with corpus.connect(db) as conn:
        corpus.upsert_rows(conn, [_petition("scotus/hot", distribution_count=2)])  # relist-1
        result = reconcile_salience_selection(
            conn, _data_root(tmp_path), config, apply=True, as_of=_PASS_DATE
        )
    # 'hot' joins; 'b' stays despite dropping out of the fresh top-2. Never de-selected.
    assert _selected_ids(db) == {"scotus/a", "scotus/b", "scotus/hot"}
    assert result.newly_selected == 1  # only 'hot' is new this run


def test_capacity_is_per_conference(tmp_path: Path) -> None:
    # Two conferences, each capped independently at N=1.
    rows = [
        _petition(f"scotus/x{i}", distribution_count=1, conference=REGULAR_CONFERENCE)
        for i in range(3)
    ]
    rows += [
        _petition(f"scotus/y{i}", distribution_count=1, conference=date(2026, 2, 20))
        for i in range(3)
    ]
    db = _seed(tmp_path, rows)
    with corpus.connect(db) as conn:
        reconcile_salience_selection(
            conn,
            _data_root(tmp_path),
            SalienceConfig(per_conference_capacity=1, floor=0.28),
            apply=True,
            as_of=_PASS_DATE,
        )
    selected = _selected_ids(db)
    assert len([s for s in selected if s.startswith("scotus/x")]) == 1
    assert len([s for s in selected if s.startswith("scotus/y")]) == 1


def test_long_conference_uses_the_larger_cap(tmp_path: Path) -> None:
    rows = [
        _petition(f"scotus/{i}", distribution_count=1, conference=LONG_CONFERENCE) for i in range(4)
    ]
    db = _seed(tmp_path, rows)
    config = SalienceConfig(per_conference_capacity=1, long_conference_capacity=3, floor=0.28)
    with corpus.connect(db) as conn:
        reconcile_salience_selection(
            conn, _data_root(tmp_path), config, apply=True, as_of=_PASS_DATE
        )
    assert len(_selected_ids(db)) == 3  # the long-conference cap, not the regular 1


def test_petition_not_yet_distributed_is_scored_but_not_selected(tmp_path: Path) -> None:
    db = _seed(tmp_path, [_petition("scotus/pending", distribution_count=3, conference=None)])
    with corpus.connect(db) as conn:
        reconcile_salience_selection(
            conn, _data_root(tmp_path), SalienceConfig(), apply=True, as_of=_PASS_DATE
        )
        row = corpus.get_row(conn, "scotus/pending")
    assert row is not None
    assert row.salience_score is not None  # scored
    assert row.salience_selected is False  # but not selected — not up for prediction yet


def test_decided_petition_is_scored_but_never_cohorted(tmp_path: Path) -> None:
    # A historical, already-decided docket still carries a distribution
    # conference, but it has no open event left to predict — the pass must
    # score it (the board wants a band) without ever latching it selected.
    db = _seed(
        tmp_path,
        [_petition("scotus/decided", distribution_count=3, date_cert_denied=date(2026, 1, 12))],
    )
    with corpus.connect(db) as conn:
        result = reconcile_salience_selection(
            conn, _data_root(tmp_path), SalienceConfig(), apply=True, as_of=_PASS_DATE
        )
        row = corpus.get_row(conn, "scotus/decided")
    assert row is not None
    assert row.salience_score is not None  # scored
    assert row.salience_selected is False  # never cohorted, so never latched
    assert result.newly_selected == 0


def test_decided_petition_never_displaces_an_open_petition_within_capacity(tmp_path: Path) -> None:
    # A decided high-relist docket sharing a conference with a still-open,
    # lower-relist one must not eat into the open petition's cap — it is
    # excluded from the cohort entirely, not merely outranked.
    rows = [
        _petition("scotus/decided", distribution_count=3, date_cert_denied=date(2026, 1, 12)),
        _petition("scotus/open", distribution_count=1),
    ]
    db = _seed(tmp_path, rows)
    config = SalienceConfig(per_conference_capacity=1, floor=0.28)
    with corpus.connect(db) as conn:
        reconcile_salience_selection(
            conn, _data_root(tmp_path), config, apply=True, as_of=_PASS_DATE
        )
    assert _selected_ids(db) == {"scotus/open"}


def test_out_of_scope_petition_is_not_scored(tmp_path: Path) -> None:
    # A non-cert SCOTUS form (an application, 25A100) is Tier-0 out of scope, so
    # the pass never scores or selects it.
    db = _seed(tmp_path, [_petition("scotus/app", docket="25A100", distribution_count=3)])
    with corpus.connect(db) as conn:
        result = reconcile_salience_selection(
            conn, _data_root(tmp_path), SalienceConfig(), apply=True, as_of=_PASS_DATE
        )
        row = corpus.get_row(conn, "scotus/app")
    assert result.eligible_cases == 0
    assert row is not None and row.salience_score is None and row.salience_selected is False


def test_dry_run_writes_nothing(tmp_path: Path) -> None:
    db = _seed(tmp_path, [_petition("scotus/1", distribution_count=3)])
    with corpus.connect(db) as conn:
        result = reconcile_salience_selection(
            conn, _data_root(tmp_path), SalienceConfig(), apply=False, as_of=_PASS_DATE
        )
        row = corpus.get_row(conn, "scotus/1")
    assert result.applied is False and result.scored == 1
    assert row is not None and row.salience_score is None and row.salience_selected is False


def test_selection_plan_equals_wrapper_free_plan_cohorts(tmp_path: Path) -> None:
    # The conn-free core must be bit-identical to the live pass over the same
    # rows — including the scores dict's insertion order and to_select's cohort
    # extension order — so a replay through `plan_cohorts` reproduces the gate.
    rows = [
        _petition("scotus/a", distribution_count=1),  # ranked, ties on score
        _petition("scotus/b", distribution_count=1),
        _petition("scotus/c", distribution_count=1, selected=True),  # already latched
        _petition("scotus/hot", distribution_count=3),  # above-floor carve-out
        _petition("scotus/cvsg", distribution_count=1, cvsg=True),  # CVSG carve-out
        _petition("scotus/late", distribution_count=2, conference=date(2026, 2, 20)),
        _petition("scotus/pending", distribution_count=2, conference=None),  # no cohort
        _petition(  # decided: scored, never cohorted
            "scotus/done", distribution_count=3, date_cert_denied=date(2026, 1, 12)
        ),
        _petition("scotus/app", docket="25A100"),  # Tier-0 out of scope: filtered
        _petition("scotus/ifp", docket="25-5100"),  # Tier-0 IFP: filtered
        # A granted IFP docket is back in predict scope for its merits events
        # only; the cert-stage gate still never scores it.
        _petition("scotus/ifp-granted", docket="25-5101").model_copy(
            update={"disposition": Disposition.granted, "date_cert_granted": date(2026, 1, 12)}
        ),
    ]
    db = _seed(tmp_path, rows)
    config = SalienceConfig(per_conference_capacity=1, floor=0.28)
    with corpus.connect(db) as conn:
        direct = _selection_plan(conn, config, as_of=_PASS_DATE)
        eligible = [
            row
            for row in corpus.iter_rows(conn, court="scotus")
            if corpus.out_of_scope_reason_full(conn, row) is None
            and not corpus.is_ifp_petition(row)
        ]
    assert plan_cohorts(eligible, config) == direct
    scores, to_select, eligible_count, conferences = direct
    assert eligible_count == 8  # the two Tier-0 rows and the IFP grant never enter
    assert "scotus/ifp-granted" not in scores
    assert conferences == 2
    # The equivalence above is order-sensitive on both compound members.
    assert list(plan_cohorts(eligible, config)[0]) == list(scores)
    assert plan_cohorts(eligible, config)[1] == to_select


# --- config --------------------------------------------------------------------


def test_load_salience_config_reads_the_tracking_section(tmp_path: Path) -> None:
    (tmp_path / "tracking.yaml").write_text(
        "salience:\n  per_conference_capacity: 42\n  long_conference_capacity: 99\n  floor: 0.5\n"
    )
    config = load_salience_config(tmp_path)
    assert config.per_conference_capacity == 42
    assert config.long_conference_capacity == 99
    assert config.floor == 0.5


def test_load_salience_config_defaults_when_absent(tmp_path: Path) -> None:
    config = load_salience_config(tmp_path)  # no tracking.yaml
    assert config.per_conference_capacity == 4
    assert config.long_conference_capacity == 8
    assert config.floor == 0.28
    assert config.base_rate_lookback_terms == 0  # unbounded: every prior Term


def test_load_salience_config_reads_the_base_rate_lookback(tmp_path: Path) -> None:
    (tmp_path / "tracking.yaml").write_text("salience:\n  base_rate_lookback_terms: 5\n")
    assert load_salience_config(tmp_path).base_rate_lookback_terms == 5


def test_salience_config_rejects_a_negative_lookback() -> None:
    with pytest.raises(ValueError):
        SalienceConfig(base_rate_lookback_terms=-1)


def test_salience_config_rejects_a_smaller_long_conference_cap() -> None:
    with pytest.raises(ValueError, match="long_conference_capacity must be >="):
        SalienceConfig(per_conference_capacity=200, long_conference_capacity=100)


# --- the production caps under long-conference pressure -------------------------
#
# Every test above uses an artificial N of 1-3 over a handful of rows, which
# proves the mechanics but never exercises the caps actually configured. The
# September long conference is the first time the cap binds in production — it
# distributes ~276 petitions at once against `long_conference_capacity`, and the
# realized count is what the release costs. These tests pin that number and the
# invariants that must hold when the cohort is far larger than N.

# A long-conference composition. It clears the summer backlog, so newly-filed
# first distributions dominate; a minority arrive already relisted from the prior
# Term's close, and a handful carry a CVSG. Counts sum to 276, the observed
# long-conference distribution volume recorded in `config/tracking.yaml`.
_LC_RELIST_0 = 240  # first distribution — baseline band, score ~0.008 + circuit nudge
_LC_RELIST_1 = 25  # elevated band (~0.078); still below the floor
_LC_RELIST_2 = 8  # ~0.394 — at/above the floor, so a carve-out
_LC_CVSG = 3  # carve-out by CVSG regardless of relist count
_LC_TOTAL = _LC_RELIST_0 + _LC_RELIST_1 + _LC_RELIST_2 + _LC_CVSG
_LC_CARVE_OUTS = _LC_RELIST_2 + _LC_CVSG


def _long_conference_cohort() -> list[corpus.CorpusRow]:
    """~276 petitions distributed for one long conference, realistically mixed."""
    rows: list[corpus.CorpusRow] = []
    # Zero-padded ids so the cap's lexical case_id tie-break is numeric order here,
    # which is what makes the kept prefix predictable rather than incidental.
    for i in range(_LC_RELIST_0):
        rows.append(
            _petition(f"scotus/r0-{i:04d}", distribution_count=1, conference=LONG_CONFERENCE)
        )
    for i in range(_LC_RELIST_1):
        rows.append(
            _petition(f"scotus/r1-{i:04d}", distribution_count=2, conference=LONG_CONFERENCE)
        )
    for i in range(_LC_RELIST_2):
        rows.append(
            _petition(f"scotus/r2-{i:04d}", distribution_count=3, conference=LONG_CONFERENCE)
        )
    for i in range(_LC_CVSG):
        rows.append(
            _petition(
                f"scotus/cv-{i:04d}", distribution_count=1, cvsg=True, conference=LONG_CONFERENCE
            )
        )
    return rows


def test_long_conference_realized_count_is_n_plus_carveouts(tmp_path: Path) -> None:
    """The number the September release costs: N ranked picks PLUS the carve-outs.

    `N` is a guaranteed floor, not a ceiling, so the realized count is strictly
    above it — the property that makes the budget a floor too. Pinned against the
    configured caps rather than an artificial one, because a change to either the
    cap or the carve-out rule should move this number visibly.
    """
    db = _seed(tmp_path, _long_conference_cohort())
    config = load_salience_config(Path("config"))  # the caps actually in force
    with corpus.connect(db) as conn:
        result = reconcile_salience_selection(
            conn, _data_root(tmp_path), config, apply=True, as_of=_PASS_DATE
        )

    selected = _selected_ids(db)
    assert result.eligible_cases == _LC_TOTAL
    assert len(selected) == config.long_conference_capacity + _LC_CARVE_OUTS
    assert result.newly_selected == len(selected)
    # The whole cohort is scored even though most of it is not funded: the board
    # publishes a ranking over the candidate pool, not just the selected slice.
    assert result.scored == _LC_TOTAL
    assert result.conferences == 1


def test_every_carveout_survives_a_cohort_far_larger_than_n(tmp_path: Path) -> None:
    """No case at or above the floor is ever below the capacity line.

    The load-bearing promise of the design — "a major case can never fall below
    the capacity line" — and the one that cannot be checked at fixture scale,
    because the cap has to actually bite for the question to mean anything.
    """
    db = _seed(tmp_path, _long_conference_cohort())
    config = load_salience_config(Path("config"))
    with corpus.connect(db) as conn:
        reconcile_salience_selection(
            conn, _data_root(tmp_path), config, apply=True, as_of=_PASS_DATE
        )

    selected = _selected_ids(db)
    assert all(f"scotus/r2-{i:04d}" in selected for i in range(_LC_RELIST_2))
    assert all(f"scotus/cv-{i:04d}" in selected for i in range(_LC_CVSG))
    # And the cap did bite, so the assertion above is not vacuous.
    assert len(selected) < _LC_TOTAL


def test_the_cap_prefers_higher_scores_before_it_fills_with_ties(tmp_path: Path) -> None:
    """Ranking, not arrival order: every relisted petition is funded before any
    first-distribution one, because the cohort is ranked by score before the fill."""
    db = _seed(tmp_path, _long_conference_cohort())
    config = load_salience_config(Path("config"))
    with corpus.connect(db) as conn:
        reconcile_salience_selection(
            conn, _data_root(tmp_path), config, apply=True, as_of=_PASS_DATE
        )

    selected = _selected_ids(db)
    capacity = config.long_conference_capacity
    funded_r1 = sum(1 for s in selected if s.startswith("scotus/r1-"))
    funded_r0 = sum(1 for s in selected if s.startswith("scotus/r0-"))
    # Relist-1 outranks relist-0, so the rank fill is spent on relist-1 first and
    # reaches relist-0 only once every relist-1 petition is funded. Expressed
    # against the configured capacity rather than a literal, so the property
    # under test is the RANKING and the test survives a re-sizing of the gate.
    assert funded_r1 == min(_LC_RELIST_1, capacity)
    assert funded_r0 == max(0, capacity - _LC_RELIST_1)
    assert funded_r0 + funded_r1 == capacity  # the fill is exactly the cap
    # The tail of the weaker band is always cut: the cohort is far larger than
    # any capacity this gate is funded at.
    assert f"scotus/r0-{_LC_RELIST_0 - 1:04d}" not in selected


def test_selection_over_a_large_cohort_is_reproducible(tmp_path: Path) -> None:
    """Two independent passes over identical input select an identical set.

    Replay is a pure read of committed columns, which only holds if the ranking is
    deterministic where scores tie — and at this scale almost everything ties.
    """
    config = load_salience_config(Path("config"))
    runs = []
    for name in ("a", "b"):
        db = _seed(tmp_path / name, _long_conference_cohort())
        with corpus.connect(db) as conn:
            reconcile_salience_selection(
                conn, _data_root(tmp_path), config, apply=True, as_of=_PASS_DATE
            )
        runs.append(_selected_ids(db))
    assert runs[0] == runs[1]


# --- the interim reserve --------------------------------------------------------


def _application(  # noqa: PLR0913 - a keyword-only test fixture builder, one arg per row feature
    case_id: str,
    docket: str,
    *,
    kind: str | None = "substantive",
    requested: bool = False,
    referred: bool = False,
    amici: int = 0,
    selected: bool = False,
    disposition: str | None = None,
    filed: date | None = None,
) -> corpus.CorpusRow:
    return corpus.CorpusRow.model_validate(
        {
            "case_id": case_id,
            "court": "scotus",
            "docket_number": docket,
            "date_filed": filed,
            "application_kind": kind,
            "response_requested": requested,
            "referred_to_court": referred,
            "amicus_briefs": amici,
            "salience_selected": selected,
            "disposition": disposition,
            "date_decided": date(2026, 1, 20) if disposition else None,
        }
    )


def test_unlatch_overselected_clears_the_resize_overhang(tmp_path: Path) -> None:
    """The one-time reconcile for a capacity resize: the from-scratch pick
    survives, the pre-resize overflow clears, carve-outs stay above N, a dry
    run writes nothing, and a second apply clears nothing (idempotent)."""
    rows = [_petition(f"scotus/{c}", distribution_count=1) for c in "abcde"]
    rows.append(_petition("scotus/cvsg", distribution_count=1, cvsg=True))
    db = _seed(tmp_path, rows)
    with corpus.connect(db) as conn:
        reconcile_salience_selection(
            conn,
            _data_root(tmp_path),
            SalienceConfig(per_conference_capacity=3, floor=0.28),
            apply=True,
            as_of=_PASS_DATE,
        )
    assert _selected_ids(db) == {"scotus/a", "scotus/b", "scotus/c", "scotus/cvsg"}
    resized = SalienceConfig(per_conference_capacity=1, floor=0.28)
    with corpus.connect(db) as conn:
        dry = unlatch_overselected(conn, resized, apply=False)
    assert dry.applied is False and dry.unlatched == 2 and dry.retained == 2
    assert _selected_ids(db) == {"scotus/a", "scotus/b", "scotus/c", "scotus/cvsg"}
    with corpus.connect(db) as conn:
        applied = unlatch_overselected(conn, resized, apply=True)
    assert applied.applied is True and applied.unlatched == 2
    assert applied.unlatched_case_ids == ["scotus/b", "scotus/c"]
    assert _selected_ids(db) == {"scotus/a", "scotus/cvsg"}
    with corpus.connect(db) as conn:
        again = unlatch_overselected(conn, resized, apply=True)
    assert again.unlatched == 0 and again.retained == 2


def test_unlatch_overselected_spares_decided_rows_and_applications(tmp_path: Path) -> None:
    """The reconcile's blast radius is pending cohort petitions only: a decided
    petition keeps its latch as the historical record of selection, and a
    latched pending application (the interim reserve's occupancy) is its own
    sticky contract."""
    rows = [
        _petition("scotus/pending", distribution_count=1, selected=True),
        _petition(
            "scotus/decided",
            distribution_count=1,
            selected=True,
            date_cert_denied=date(2026, 2, 1),
        ),
        _application("scotus/9525000001", "25A1", selected=True),
    ]
    db = _seed(tmp_path, rows)
    with corpus.connect(db) as conn:
        result = unlatch_overselected(
            conn, SalienceConfig(per_conference_capacity=1, floor=0.28), apply=True
        )
    # The lone pending petition survives at N=1; the decided row and the
    # application were never candidates, so nothing clears.
    assert result.unlatched == 0 and result.latched_pending == 1
    assert _selected_ids(db) == {"scotus/pending", "scotus/decided", "scotus/9525000001"}


def test_unlatch_overselected_counts_what_it_spares(tmp_path: Path) -> None:
    """The ledger reconciles against the corpus: a latched pending petition
    outside every cohort — never distributed, or Tier-0 excluded (IFP) — is
    spared AND counted, so "cleared X of Y" reads against a stated remainder."""
    rows = [
        _petition("scotus/incohort", distribution_count=1, selected=True),
        _petition("scotus/undistributed", distribution_count=1, selected=True, conference=None),
        _petition("scotus/ifp", distribution_count=1, selected=True, docket="25-5044"),
    ]
    db = _seed(tmp_path, rows)
    with corpus.connect(db) as conn:
        result = unlatch_overselected(
            conn, SalienceConfig(per_conference_capacity=1, floor=0.28), apply=True
        )
    assert result.latched_pending == 1  # only the cohort member was examined
    assert result.spared_undistributed == 1
    assert result.spared_out_of_scope == 1
    assert _selected_ids(db) == {"scotus/incohort", "scotus/undistributed", "scotus/ifp"}


def test_unlatch_ranks_a_cohort_whole_beside_a_filled_reserve(tmp_path: Path) -> None:
    """The reconcile fills a cohort to its whole capacity, as the live pass
    does: a filled interim reserve costs neither of them a cert pick."""
    rows = [_petition(f"scotus/{c}", distribution_count=1) for c in "abc"]
    rows.append(_application("scotus/9525000001", "25A1"))
    db = _seed(tmp_path, rows)
    config = SalienceConfig(per_conference_capacity=2, floor=0.28, interim_reserve_slots=1)
    with corpus.connect(db) as conn:
        reconcile_salience_selection(
            conn, _data_root(tmp_path), config, apply=True, as_of=_PASS_DATE
        )
    # The live pass funds the application and both cert fills; latch 'c' by
    # hand to simulate a latch from before a resize.
    with corpus.connect(db) as conn:
        corpus.latch_salience_selected(conn, ["scotus/c"])
        result = unlatch_overselected(conn, config, apply=True)
    assert result.unlatched == 1 and result.retained == 2  # 'a' and 'b' kept
    assert _selected_ids(db) == {"scotus/9525000001", "scotus/a", "scotus/b"}


def test_unlatch_then_live_pass_is_stable(tmp_path: Path) -> None:
    """No oscillation: after an applied reconcile, the live selection pass under
    the same config re-latches nothing — the cleared rows re-enter as
    candidates and lose to the same retained set."""
    db = _seed(tmp_path, [_petition(f"scotus/{c}", distribution_count=1) for c in "abcd"])
    with corpus.connect(db) as conn:
        reconcile_salience_selection(
            conn,
            _data_root(tmp_path),
            SalienceConfig(per_conference_capacity=3, floor=0.28),
            apply=True,
            as_of=_PASS_DATE,
        )
    resized = SalienceConfig(per_conference_capacity=1, floor=0.28)
    with corpus.connect(db) as conn:
        unlatch_overselected(conn, resized, apply=True)
    assert _selected_ids(db) == {"scotus/a"}
    with corpus.connect(db) as conn:
        result = reconcile_salience_selection(
            conn, _data_root(tmp_path), resized, apply=True, as_of=_PASS_DATE
        )
    assert result.newly_selected == 0
    assert _selected_ids(db) == {"scotus/a"}


def test_reserve_selects_pending_applications_beside_the_cert_fill(tmp_path: Path) -> None:
    # Three below-floor petitions at N=2 beside one pending substantive
    # application, reserve 1: the application is selected and the cert rank
    # fill stays at 2 — the reserve is a quota of its own beside N.
    rows = [_petition(f"scotus/{c}", distribution_count=1) for c in "abc"]
    rows.append(_application("scotus/9525000001", "25A1"))
    db = _seed(tmp_path, rows)
    config = SalienceConfig(per_conference_capacity=2, floor=0.28, interim_reserve_slots=1)
    with corpus.connect(db) as conn:
        reconcile_salience_selection(
            conn, _data_root(tmp_path), config, apply=True, as_of=_PASS_DATE
        )
    assert _selected_ids(db) == {"scotus/9525000001", "scotus/a", "scotus/b"}


def test_reserve_displaces_neither_a_carve_out_nor_a_ranked_pick(tmp_path: Path) -> None:
    # Carve-outs sit above N and the reserve beside it: a CVSG petition and
    # the one ranked pick both survive a reserve as large as the cap.
    rows = [
        _petition("scotus/cvsg", distribution_count=1, cvsg=True),
        _petition("scotus/ranked", distribution_count=1),
        _application("scotus/9525000001", "25A1"),
    ]
    db = _seed(tmp_path, rows)
    config = SalienceConfig(per_conference_capacity=1, floor=0.28, interim_reserve_slots=1)
    with corpus.connect(db) as conn:
        reconcile_salience_selection(
            conn, _data_root(tmp_path), config, apply=True, as_of=_PASS_DATE
        )
    assert _selected_ids(db) == {"scotus/9525000001", "scotus/cvsg", "scotus/ranked"}


def test_reserve_slots_in_use_leave_the_cert_fill_whole(tmp_path: Path) -> None:
    # One pending application under a reserve of 5 takes one slot and nothing
    # from the cohort: all three petitions fill N=3.
    rows = [_petition(f"scotus/{c}", distribution_count=1) for c in "abc"]
    rows.append(_application("scotus/9525000001", "25A1"))
    db = _seed(tmp_path, rows)
    config = SalienceConfig(per_conference_capacity=3, floor=0.28, interim_reserve_slots=5)
    with corpus.connect(db) as conn:
        reconcile_salience_selection(
            conn, _data_root(tmp_path), config, apply=True, as_of=_PASS_DATE
        )
    assert _selected_ids(db) == {"scotus/9525000001", "scotus/a", "scotus/b", "scotus/c"}


def test_reserve_picks_climb_the_escalation_ladder(tmp_path: Path) -> None:
    # Pick order is the two-signal ladder, strongest first — a requested
    # response, then the amicus count — a deterministic ordering, not a
    # scored rate.
    rows = [
        _application("scotus/9525000001", "25A1"),  # no signals
        _application("scotus/9525000002", "25A2", requested=True),
        _application("scotus/9525000003", "25A3", amici=2),
    ]
    db = _seed(tmp_path, rows)
    config = SalienceConfig(interim_reserve_slots=2)
    with corpus.connect(db) as conn:
        reconcile_salience_selection(
            conn, _data_root(tmp_path), config, apply=True, as_of=_PASS_DATE
        )
    # The requested-response application outranks the amicus-carrying one; the
    # signal-less one waits for a freed slot.
    assert _selected_ids(db) == {"scotus/9525000002", "scotus/9525000003"}


def test_reserve_ladder_orders_by_amicus_count_and_breaks_ties_on_case_id(
    tmp_path: Path,
) -> None:
    # Within a rung the amicus count orders (more first); an exact tie breaks
    # deterministically on case_id, ascending.
    rows = [
        _application("scotus/9525000004", "25A4", amici=1),
        _application("scotus/9525000003", "25A3", amici=3),
        _application("scotus/9525000002", "25A2", amici=1),
    ]
    db = _seed(tmp_path, rows)
    config = SalienceConfig(interim_reserve_slots=2)
    with corpus.connect(db) as conn:
        reconcile_salience_selection(
            conn, _data_root(tmp_path), config, apply=True, as_of=_PASS_DATE
        )
    # amici=3 first, then the amici=1 tie resolves to the lower case_id.
    assert _selected_ids(db) == {"scotus/9525000002", "scotus/9525000003"}


def test_reserve_ladder_ignores_the_referral_signal(tmp_path: Path) -> None:
    # The exclusion is the contract: a referral is usually the disposition
    # entry itself, so it carries no forecast horizon and buys no rank — a
    # referred-but-otherwise-signal-less application does NOT outrank one
    # carrying amici.
    rows = [
        _application("scotus/9525000001", "25A1", referred=True),
        _application("scotus/9525000002", "25A2", amici=1),
    ]
    db = _seed(tmp_path, rows)
    config = SalienceConfig(interim_reserve_slots=1)
    with corpus.connect(db) as conn:
        reconcile_salience_selection(
            conn, _data_root(tmp_path), config, apply=True, as_of=_PASS_DATE
        )
    assert _selected_ids(db) == {"scotus/9525000002"}


def test_reserve_slots_are_occupied_until_resolution(tmp_path: Path) -> None:
    # A still-pending selected application keeps its slot (the sticky latch),
    # so a newcomer waits; once the occupant resolves, the freed slot goes to
    # the newcomer on the next pass — and the resolved one is never de-selected.
    db = _seed(
        tmp_path,
        [
            _application("scotus/9525000001", "25A1", selected=True),
            _application("scotus/9525000002", "25A2", requested=True),
        ],
    )
    config = SalienceConfig(interim_reserve_slots=1)
    with corpus.connect(db) as conn:
        first = reconcile_salience_selection(
            conn, _data_root(tmp_path), config, apply=True, as_of=_PASS_DATE
        )
    assert first.newly_selected == 0  # the slot is occupied
    assert _selected_ids(db) == {"scotus/9525000001"}
    with corpus.connect(db) as conn:
        corpus.upsert_rows(
            conn, [_application("scotus/9525000001", "25A1", selected=True, disposition="denied")]
        )
        second = reconcile_salience_selection(
            conn, _data_root(tmp_path), config, apply=True, as_of=_PASS_DATE
        )
    assert second.newly_selected == 1
    assert _selected_ids(db) == {"scotus/9525000001", "scotus/9525000002"}


def test_a_twice_stored_application_number_takes_one_reserve_slot(tmp_path: Path) -> None:
    # One pending number under two case ids: the second row (the higher docket
    # id) takes no slot, though its signal would rank it first; and once one
    # of the number's rows is latched, the number holds one slot and its other
    # row does not contend, so the number holds one slot at most.
    rows = [
        _application("scotus/9525000001", "25A1"),
        _application("scotus/9525000009", "25A1", requested=True),
        _application("scotus/9525000002", "25A2"),
    ]
    db = _seed(tmp_path, rows)
    config = SalienceConfig(interim_reserve_slots=2)
    with corpus.connect(db) as conn:
        reconcile_salience_selection(
            conn, _data_root(tmp_path), config, apply=True, as_of=_PASS_DATE
        )
    assert _selected_ids(db) == {"scotus/9525000001", "scotus/9525000002"}

    held = [
        _application("scotus/9525000009", "25A1", selected=True),
        _application("scotus/9525000001", "25A1"),
        _application("scotus/9525000002", "25A2"),
    ]
    db = _seed(tmp_path / "held", held)
    with corpus.connect(db) as conn:
        result = reconcile_salience_selection(
            conn, _data_root(tmp_path), config, apply=True, as_of=_PASS_DATE
        )
    assert result.newly_selected == 1
    assert _selected_ids(db) == {"scotus/9525000002", "scotus/9525000009"}

    # Latched under both rows already: the number stays funded twice (the latch
    # never clears) but holds one slot, so the second slot still goes to 25A2.
    both = [
        _application("scotus/9525000009", "25A1", selected=True),
        _application("scotus/9525000001", "25A1", selected=True),
        _application("scotus/9525000002", "25A2"),
    ]
    db = _seed(tmp_path / "both", both)
    with corpus.connect(db) as conn:
        result = reconcile_salience_selection(
            conn, _data_root(tmp_path), config, apply=True, as_of=_PASS_DATE
        )
    assert result.newly_selected == 1
    assert "scotus/9525000002" in _selected_ids(db)


def _store_proceedings(db: Path, case_id: str, *texts: str) -> None:
    """Store one live-shaped snapshot carrying ``texts`` as its proceedings."""
    with corpus.connect(db) as conn:
        corpus.upsert_snapshot(
            conn,
            case_id,
            date(2026, 10, 1),
            {"ProceedingsandOrder": [{"Date": "Oct 01 2026", "Text": text} for text in texts]},
        )


def test_reserve_releases_an_occupant_whose_snapshot_reads_disposed(tmp_path: Path) -> None:
    # The resolver's exact vocabulary misses a disposal phrased around the
    # relief, so the row stays unresolved; its stored docket reads as disposed
    # under the high-recall scan the forward queue trusts, so the slot frees
    # for the newcomer. The released occupant keeps its latch.
    db = _seed(
        tmp_path,
        [
            _application("scotus/9525000001", "25A1", selected=True),
            _application("scotus/9525000002", "25A2", requested=True),
        ],
    )
    _store_proceedings(
        db,
        "scotus/9525000001",
        "Application (25A1) for a stay, submitted to Justice Kagan.",
        "Stay granted pending disposition of the petition for a writ of certiorari.",
    )
    config = SalienceConfig(interim_reserve_slots=1)
    with corpus.connect(db) as conn:
        result = reconcile_salience_selection(
            conn, _data_root(tmp_path), config, apply=True, as_of=_PASS_DATE
        )
    assert result.newly_selected == 1
    assert _selected_ids(db) == {"scotus/9525000001", "scotus/9525000002"}
    assert [(o.case_id, o.holds_slot, o.snapshot_date) for o in result.reserve_occupants] == [
        ("scotus/9525000001", False, date(2026, 10, 1))
    ]


@pytest.mark.parametrize(
    "texts",
    [
        (),  # no stored snapshot at all
        ("Application (25A1) for a stay, submitted to Justice Kagan.",),
        (  # a side-motion order is not a disposal of the application
            "Application (25A1) for a stay, submitted to Justice Kagan.",
            "Motion for leave to file amicus brief granted.",
        ),
    ],
)
def test_reserve_occupant_without_a_disposal_holds_its_slot(
    tmp_path: Path, texts: tuple[str, ...]
) -> None:
    db = _seed(
        tmp_path,
        [
            _application("scotus/9525000001", "25A1", selected=True),
            _application("scotus/9525000002", "25A2", requested=True),
        ],
    )
    if texts:
        _store_proceedings(db, "scotus/9525000001", *texts)
    config = SalienceConfig(interim_reserve_slots=1)
    with corpus.connect(db) as conn:
        result = reconcile_salience_selection(
            conn, _data_root(tmp_path), config, apply=False, as_of=_PASS_DATE
        )
    assert result.newly_selected == 0
    assert [
        (o.case_id, o.holds_slot, o.snapshot_read_failed) for o in result.reserve_occupants
    ] == [("scotus/9525000001", True, False)]


def test_reserve_occupant_holds_its_slot_when_the_snapshot_read_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # A content-store failure leaves the reserve as full as it was rather than
    # failing the pass (which in the live window precedes the corpus push).
    db = _seed(
        tmp_path,
        [
            _application("scotus/9525000001", "25A1", selected=True),
            _application("scotus/9525000002", "25A2", requested=True),
        ],
    )

    def _unreadable(*_args: object, **_kwargs: object) -> None:
        raise RuntimeError("store unavailable")

    monkeypatch.setattr(corpus, "latest_snapshot", _unreadable)
    with corpus.connect(db) as conn:
        result = reconcile_salience_selection(
            conn,
            _data_root(tmp_path),
            SalienceConfig(interim_reserve_slots=1),
            apply=False,
            as_of=_PASS_DATE,
        )
    assert result.newly_selected == 0
    assert [
        (o.holds_slot, o.snapshot_date, o.snapshot_read_failed) for o in result.reserve_occupants
    ] == [(True, None, True)]


def test_a_released_occupants_twin_does_not_take_the_freed_slot() -> None:
    # The twin reads the same disposed number, so the freed slot passes to the
    # next number rather than back to it.
    rows = [
        _application("scotus/9525000009", "25A1", selected=True),
        _application("scotus/9525000001", "25A1"),
        _application("scotus/9525000002", "25A2"),
    ]
    picks = plan_cohorts(
        rows,
        SalienceConfig(interim_reserve_slots=1),
        released=lambda row: row.case_id == "scotus/9525000009",
        application_twins=frozenset({"scotus/9525000009"}),
    )[1]
    assert picks == ["scotus/9525000002"]


def test_plan_cohorts_frees_only_the_occupants_it_releases() -> None:
    # The connection-free core: with no `released` test (the gate replay) every
    # pending occupant holds its slot; releasing one frees exactly that slot.
    rows = [
        _application("scotus/9525000001", "25A1", selected=True),
        _application("scotus/9525000002", "25A2", selected=True),
        _application("scotus/9525000003", "25A3", requested=True),
    ]
    config = SalienceConfig(interim_reserve_slots=2)
    asked: list[str] = []

    def released(row: corpus.CorpusRow) -> bool:
        asked.append(row.case_id)
        return row.case_id == "scotus/9525000002"

    assert plan_cohorts(rows, config)[1] == []
    assert plan_cohorts(rows, config, released=released)[1] == ["scotus/9525000003"]
    assert asked == ["scotus/9525000001", "scotus/9525000002"]  # occupants only


# 25A622's age at the pass date, and 26A163's: one past the 180-day horizon,
# one inside it.
_AGED_FILED = date(2025, 11, 25)  # 338 days before _PASS_DATE
_FRESH_FILED = date(2026, 8, 5)  # 85 days before _PASS_DATE


def test_plan_cohorts_ages_out_an_occupant_past_the_horizon() -> None:
    # The occupant filed 338 days before the pass gives up its slot and keeps
    # its latch (it is not re-picked); the one filed 85 days before holds its.
    rows = [
        _application("scotus/9525000001", "25A1", selected=True, filed=_AGED_FILED),
        _application("scotus/9525000002", "25A2", selected=True, filed=_FRESH_FILED),
        _application("scotus/9525000003", "25A3", requested=True, filed=_FRESH_FILED),
    ]
    config = SalienceConfig(interim_reserve_slots=2, interim_reserve_age_out_days=180)
    assert plan_cohorts(rows, config, as_of=_PASS_DATE)[1] == ["scotus/9525000003"]
    # With no pass date (the gate replay) nothing ages out.
    assert plan_cohorts(rows, config)[1] == []


def test_plan_cohorts_keeps_an_occupant_on_the_horizon_and_an_undated_one() -> None:
    # Exactly at the horizon is not past it, and a row with no filing date has
    # no age to measure.
    rows = [
        _application(
            "scotus/9525000001",
            "25A1",
            selected=True,
            filed=date.fromordinal(_PASS_DATE.toordinal() - 180),
        ),
        _application("scotus/9525000002", "25A2", selected=True),
        _application("scotus/9525000003", "25A3", requested=True),
    ]
    config = SalienceConfig(interim_reserve_slots=2, interim_reserve_age_out_days=180)
    assert plan_cohorts(rows, config, as_of=_PASS_DATE)[1] == []


def test_an_application_past_the_horizon_does_not_contend() -> None:
    # A freed slot never goes to an application the next pass would free again:
    # the aged contender is passed over though its ladder rung ranks it first.
    rows = [
        _application("scotus/9525000001", "25A1", requested=True, filed=_AGED_FILED),
        _application("scotus/9525000002", "25A2", filed=_FRESH_FILED),
    ]
    config = SalienceConfig(interim_reserve_slots=1, interim_reserve_age_out_days=180)
    assert plan_cohorts(rows, config, as_of=_PASS_DATE)[1] == ["scotus/9525000002"]


def test_the_age_out_horizon_comes_from_config() -> None:
    # The same occupant holds its slot under a wider horizon, and under 0,
    # which disables the age-out.
    rows = [
        _application("scotus/9525000001", "25A1", selected=True, filed=_AGED_FILED),
        _application("scotus/9525000002", "25A2", requested=True, filed=_FRESH_FILED),
    ]
    for horizon, picks in ((180, ["scotus/9525000002"]), (400, []), (0, [])):
        config = SalienceConfig(interim_reserve_slots=1, interim_reserve_age_out_days=horizon)
        assert plan_cohorts(rows, config, as_of=_PASS_DATE)[1] == picks, horizon


def test_load_salience_config_reads_the_age_out_horizon(tmp_path: Path) -> None:
    (tmp_path / "tracking.yaml").write_text(
        yaml.safe_dump({"salience": {"interim_reserve_age_out_days": 90}})
    )
    assert load_salience_config(tmp_path).interim_reserve_age_out_days == 90


def test_reconcile_reports_an_aged_occupant_released_and_a_fresh_one_held(
    tmp_path: Path,
) -> None:
    db = _seed(
        tmp_path,
        [
            _application("scotus/9525000001", "25A1", selected=True, filed=_AGED_FILED),
            _application("scotus/9525000002", "25A2", selected=True, filed=_FRESH_FILED),
            _application("scotus/9525000003", "25A3", requested=True, filed=_FRESH_FILED),
        ],
    )
    config = SalienceConfig(interim_reserve_slots=2, interim_reserve_age_out_days=180)
    with corpus.connect(db) as conn:
        result = reconcile_salience_selection(
            conn, _data_root(tmp_path), config, apply=True, as_of=_PASS_DATE
        )
    assert result.newly_selected == 1
    assert _selected_ids(db) == {"scotus/9525000001", "scotus/9525000002", "scotus/9525000003"}
    assert sorted(
        (o.case_id, o.age_days, o.aged_out, o.holds_slot) for o in result.reserve_occupants
    ) == [
        ("scotus/9525000001", 338, True, False),
        ("scotus/9525000002", 85, False, True),
    ]


def test_snapshot_release_still_frees_an_occupant_inside_the_horizon(tmp_path: Path) -> None:
    # The two releases are independent: an occupant well inside the horizon is
    # still released when its stored docket reads disposed, and is not marked
    # aged.
    db = _seed(
        tmp_path,
        [
            _application("scotus/9525000001", "25A1", selected=True, filed=_FRESH_FILED),
            _application("scotus/9525000002", "25A2", requested=True, filed=_FRESH_FILED),
        ],
    )
    _store_proceedings(
        db,
        "scotus/9525000001",
        "Application (25A1) for a stay, submitted to Justice Kagan.",
        "Stay granted pending disposition of the petition for a writ of certiorari.",
    )
    config = SalienceConfig(interim_reserve_slots=1, interim_reserve_age_out_days=180)
    with corpus.connect(db) as conn:
        result = reconcile_salience_selection(
            conn, _data_root(tmp_path), config, apply=True, as_of=_PASS_DATE
        )
    assert result.newly_selected == 1
    assert [(o.aged_out, o.holds_slot) for o in result.reserve_occupants] == [(False, False)]


def test_reconcile_printout_shows_the_age_out_on_each_occupant_line(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    corpus_root = tmp_path / "corpus"
    _seed(
        tmp_path,
        [
            _application("scotus/9525000001", "25A1", selected=True, filed=_AGED_FILED),
            _application("scotus/9525000002", "25A2", selected=True, filed=_FRESH_FILED),
        ],
    )
    config_root = tmp_path / "config"
    config_root.mkdir()
    (config_root / "tracking.yaml").write_text(
        yaml.safe_dump(
            {"salience": {"interim_reserve_slots": 2, "interim_reserve_age_out_days": 180}}
        )
    )
    monkeypatch.setenv("FEDCOURTS_CORPUS_ROOT", str(corpus_root))
    monkeypatch.setenv("FEDCOURTS_CONFIG_ROOT", str(config_root))
    monkeypatch.setenv("FEDCOURTS_DATA_ROOT", str(_data_root(tmp_path)))
    result = CliRunner().invoke(
        app, ["reconcile-salience-selection", "--today", _PASS_DATE.isoformat()]
    )
    assert result.exit_code == 0, result.output
    assert (
        "interim reserve as of 2026-10-29: 1 of 2 slot(s) held, 1 occupant(s) released "
        "(1 aged out past 180 day(s))"
    ) in result.output
    assert (
        "scotus/9525000001 25A1 filed 2025-11-25 age 338 day(s) snapshot None "
        "released: aged out past 180 day(s)"
    ) in result.output
    assert (
        "scotus/9525000002 25A2 filed 2026-08-05 age 85 day(s) snapshot None holds a slot"
    ) in result.output


def test_reconcile_printout_reads_age_out_off_at_horizon_zero(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _seed(
        tmp_path,
        [_application("scotus/9525000001", "25A1", selected=True, filed=_AGED_FILED)],
    )
    config_root = tmp_path / "config"
    config_root.mkdir()
    (config_root / "tracking.yaml").write_text(
        yaml.safe_dump({"salience": {"interim_reserve_age_out_days": 0}})
    )
    monkeypatch.setenv("FEDCOURTS_CORPUS_ROOT", str(tmp_path / "corpus"))
    monkeypatch.setenv("FEDCOURTS_CONFIG_ROOT", str(config_root))
    monkeypatch.setenv("FEDCOURTS_DATA_ROOT", str(_data_root(tmp_path)))
    result = CliRunner().invoke(
        app, ["reconcile-salience-selection", "--today", _PASS_DATE.isoformat()]
    )
    assert result.exit_code == 0, result.output
    assert "1 of 5 slot(s) held, 0 occupant(s) released (age-out off)" in result.output


def test_reconcile_refuses_a_malformed_today(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _seed(tmp_path, [_application("scotus/9525000001", "25A1")])
    monkeypatch.setenv("FEDCOURTS_CORPUS_ROOT", str(tmp_path / "corpus"))
    result = CliRunner().invoke(app, ["reconcile-salience-selection", "--today", "10/29/2026"])
    assert result.exit_code == 2
    assert "--today must be a date (YYYY-MM-DD)" in result.stderr


def test_reserve_leaves_every_conference_fill_intact(tmp_path: Path) -> None:
    # A pending application takes its reserve slot and no cohort's pick,
    # neither the latest conference's nor an earlier one's.
    earlier, later = date(2026, 1, 9), date(2026, 2, 20)
    rows = [
        _petition("scotus/e1", distribution_count=1, conference=earlier),
        _petition("scotus/e2", distribution_count=1, conference=earlier),
        _petition("scotus/l1", distribution_count=1, conference=later),
        _petition("scotus/l2", distribution_count=1, conference=later),
        _application("scotus/9525000001", "25A1"),
    ]
    db = _seed(tmp_path, rows)
    config = SalienceConfig(per_conference_capacity=2, floor=0.28, interim_reserve_slots=1)
    with corpus.connect(db) as conn:
        reconcile_salience_selection(
            conn, _data_root(tmp_path), config, apply=True, as_of=_PASS_DATE
        )
    assert _selected_ids(db) == {
        "scotus/9525000001",
        "scotus/e1",
        "scotus/e2",
        "scotus/l1",
        "scotus/l2",
    }


def test_reserve_zero_keeps_applications_deferred_and_reserve_gates_predict_scope(
    tmp_path: Path,
) -> None:
    # The quota is the whole gate: with slots 0 a substantive application is
    # scored-and-deferred, and the shared predict-scope predicate drops it —
    # while a selected one passes. Fail-open before any pass has scored it.
    db = _seed(tmp_path, [_application("scotus/9525000001", "25A1")])
    assert _in_predict_scope(db, "scotus/9525000001") is True  # unscored: fail-open
    with corpus.connect(db) as conn:
        reconcile_salience_selection(
            conn,
            _data_root(tmp_path),
            SalienceConfig(interim_reserve_slots=0),
            apply=True,
            as_of=_PASS_DATE,
        )
    assert _selected_ids(db) == set()
    assert _in_predict_scope(db, "scotus/9525000001") is False  # scored, deferred
    with corpus.connect(db) as conn:
        reconcile_salience_selection(
            conn,
            _data_root(tmp_path),
            SalienceConfig(interim_reserve_slots=1),
            apply=True,
            as_of=_PASS_DATE,
        )
    assert _in_predict_scope(db, "scotus/9525000001") is True  # reserve-selected


def test_reserve_pass_is_idempotent(tmp_path: Path) -> None:
    # Convergence under the sticky latch: a second pass with no corpus change
    # latches nothing new and keeps the same selection.
    rows = [_petition(f"scotus/{c}", distribution_count=1) for c in "abc"]
    rows.append(_application("scotus/9525000001", "25A1"))
    db = _seed(tmp_path, rows)
    config = SalienceConfig(per_conference_capacity=2, floor=0.28, interim_reserve_slots=1)
    with corpus.connect(db) as conn:
        first = reconcile_salience_selection(
            conn, _data_root(tmp_path), config, apply=True, as_of=_PASS_DATE
        )
        again = reconcile_salience_selection(
            conn, _data_root(tmp_path), config, apply=True, as_of=_PASS_DATE
        )
    assert first.newly_selected == 3  # the application + the cohort's two fills
    assert again.newly_selected == 0
    assert _selected_ids(db) == {"scotus/9525000001", "scotus/a", "scotus/b"}


# --- the registry under a second version ---------------------------------------
#
# Every claim the registry makes is about what happens when a SECOND scorer
# exists, so the single shipped version cannot exercise any of it: a loop over
# one entry passes with the loop deleted. These tests register a toy scorer with
# a deliberately DIFFERENT band vocabulary — so a band name leaking across
# versions shows up as a KeyError rather than as a plausible number — and are
# the only place the multi-version paths run at all.


def test_a_second_version_is_reachable_and_the_active_one_is_unchanged(
    two_versions: SalienceScorer,
) -> None:
    # active first, then the rest sorted
    assert registered_versions() == (
        SALIENCE_VERSION,
        "sal-toy",
        "sal-v1",
        "sal-v2",
        "sal-v3",
        "sal-v4",
        "sal-v5",
        "sal-v6",
        "sal-v7",
        "sal-v8",
        "sal-v9",
    )
    row = _petition("scotus/1", distribution_count=3, cvsg=True)
    assert scorer("sal-toy").band(row) == "hot"
    assert salience_band(row) == "high"  # the bare helpers still mean the ACTIVE scorer
    assert salience_bands() == ("federal", "high", "state", "elevated", "baseline")


def test_each_version_selects_under_its_own_scorer(two_versions: SalienceScorer) -> None:
    """The same rows, two scorers, two different picks — which is the whole point.

    sal-v1 carves in the CVSG petition and rank-fills the rest to `N`; the toy
    carves in the CVSG petition and, having no rank order worth the name, still
    fills to `N`. What must differ is the *scoring*, and what must not differ is
    the population either one sees."""
    rows = [_petition(f"scotus/{i}", distribution_count=3) for i in range(4)]
    rows.append(_petition("scotus/cvsg", distribution_count=1, cvsg=True))
    config = SalienceConfig(per_conference_capacity=2, floor=0.28)

    v1_scores, v1_pick, v1_eligible, _ = plan_cohorts(rows, config)
    toy_scores, toy_pick, toy_eligible, _ = plan_cohorts(rows, config, version=two_versions)

    assert v1_eligible == toy_eligible == len(rows)  # same population, both times
    assert v1_scores != toy_scores  # different scale
    assert set(v1_pick) != set(toy_pick) or v1_scores["scotus/0"] != toy_scores["scotus/0"]
    # sal-v1 puts every relist-2 row in `high` and above the floor, so all four
    # carve in; the toy scores them 0.1 and carves in only the CVSG row.
    assert set(v1_pick) == {f"scotus/{i}" for i in range(4)} | {"scotus/cvsg"}
    assert "scotus/cvsg" in toy_pick


def test_a_scorers_band_function_only_ever_returns_a_declared_band(
    two_versions: SalienceScorer,
) -> None:
    """The registry's core consistency invariant, and the one the statpack relies on.

    `analytics._TermAcc` indexes `segments[version][band]` and calls
    `bands.index(band)`, so a scorer whose band function returns a label outside
    its own `bands` raises rather than mis-slicing — but it raises deep inside a
    streaming corpus pass, which is a poor place to learn it."""
    for version in registered_versions():
        banding = scorer(version)
        for distribution_count in (1, 2, 3, None):
            for cvsg in (False, True):
                row = _petition("scotus/x", distribution_count=distribution_count, cvsg=cvsg)
                assert banding.band(row) in banding.bands, (
                    f"{version} banded a row {banding.band(row)!r}, "
                    f"which is not among {banding.bands}"
                )


def test_arrival_draw_is_deterministic_and_rate_honest() -> None:
    """The random slice's whole contract: the same id always draws the same
    answer under the committed key, the endpoints are exact, and the realized
    fraction over a large id population sits at the rate — an auditable
    property, not a trusted one."""
    # Golden vectors pin the exact mapping — key, separator, truncation, and
    # endianness together: any change to the wire format re-draws the whole
    # pre-registered slice and must fail here first.
    assert not arrival_draw("scotus/26000001", 0.05)  # digest head 1265526251733217086
    assert arrival_draw("scotus/26000058", 0.05)  # digest head 69070351232753145
    assert not arrival_draw("scotus/26000001", 0.0)
    # The two vectors the slice's filing-window test places either side of
    # the bound, and the federal petition it places past it.
    assert arrival_draw("scotus/26000086", 0.05)
    assert arrival_draw("scotus/26000088", 0.05)
    assert not arrival_draw("scotus/26000006", 0.05)
    # Registration-fixed: moving either bound changes the slice's population.
    assert date(2026, 7, 1) == salience_module.ARRIVAL_COHORT_SINCE
    assert date(2026, 12, 31) == ARRIVAL_SLICE_UNTIL
    assert arrival_draw("scotus/26000001", 1.0)
    ids = [f"scotus/26{n:06d}" for n in range(20_000)]
    realized = sum(arrival_draw(cid, 0.05) for cid in ids) / len(ids)
    assert abs(realized - 0.05) < 0.005, realized
    # Rate monotonicity: structural for this implementation (fixed hash,
    # monotone threshold) — pinned as the guard against a future bucketing
    # rewrite (e.g. digest % 100), where nesting genuinely can fail.
    lower = {cid for cid in ids[:2000] if arrival_draw(cid, 0.02)}
    higher = {cid for cid in ids[:2000] if arrival_draw(cid, 0.10)}
    assert lower <= higher


def test_sal_v2_selects_the_arrival_cohort_by_predicate() -> None:
    """The arrival cohort under sal-v2: an undistributed pending petition is
    selected by the deterministic draw or the federal carve-in — no rank, no
    capacity — while sal-v1 (docket-acquired features only) selects none of
    them, and a distributed petition never enters the arrival pass."""
    config = SalienceConfig(per_conference_capacity=2, floor=0.28, arrival_sample_rate=0.05)
    filed = {"date_filed": date(2026, 7, 20)}  # past the cohort-start bound
    rows = [
        # In the 1-in-20 slice at 0.05 (golden vector from the draw tests).
        _petition(
            "scotus/26000058", distribution_count=None, conference=None, docket="26-58"
        ).model_copy(update=filed),
        # Out of the slice, private petitioner: not selected.
        _petition(
            "scotus/26000001", distribution_count=None, conference=None, docket="26-1"
        ).model_copy(update=filed),
        # Out of the slice, federal petitioner: the carve-in takes it.
        _petition(
            "scotus/26000002",
            distribution_count=None,
            conference=None,
            docket="26-2",
            petitioner_title="United States",
        ).model_copy(update=filed),
        # Distributed: the escalation cohort's business, never the arrival pass.
        _petition("scotus/26000003", distribution_count=1, docket="26-3"),
        # Filed before the cohort-start bound: the standing backlog, out even
        # though federal — the backlog earns escalation selection, never an
        # arrival cell (the fixture default date_filed is pre-boundary).
        _petition(
            "scotus/26000004",
            distribution_count=None,
            conference=None,
            docket="25-4",
            petitioner_title="United States",
        ),
        # No filing date at all: no arrival moment to select at.
        _petition(
            "scotus/26000005",
            distribution_count=None,
            conference=None,
            docket="26-5",
            petitioner_title="United States",
        ).model_copy(update={"date_filed": None}),
    ]
    after = {"date_filed": ARRIVAL_SLICE_UNTIL + timedelta(days=1)}
    rows += [
        # In the slice by its hash (a second golden vector), filed on the
        # window's last day: drawn.
        _petition(
            "scotus/26000086", distribution_count=None, conference=None, docket="26-86"
        ).model_copy(update={"date_filed": ARRIVAL_SLICE_UNTIL}),
        # In the slice by its hash, filed the day after the window: not drawn.
        _petition(
            "scotus/26000088", distribution_count=None, conference=None, docket="26-88"
        ).model_copy(update=after),
        # Filed after the window, federal petitioner: the carve-in is not
        # bounded by the slice's window.
        _petition(
            "scotus/26000006",
            distribution_count=None,
            conference=None,
            docket="26-6",
            petitioner_title="United States",
        ).model_copy(update=after),
    ]
    _, v2_select, _, _ = plan_cohorts(rows, config, version=SCORERS["sal-v2"])
    assert "scotus/26000058" in v2_select  # the draw
    assert "scotus/26000086" in v2_select  # the draw, on the window's last day
    assert "scotus/26000088" not in v2_select  # past the slice's filing window
    assert "scotus/26000006" in v2_select  # the carve-in, past the window
    assert "scotus/26000002" in v2_select  # the federal carve-in
    assert "scotus/26000001" not in v2_select
    assert "scotus/26000004" not in v2_select  # pre-boundary backlog
    assert "scotus/26000005" not in v2_select  # dateless
    _, v1_select, _, _ = plan_cohorts(rows, config, version=SCORERS["sal-v1"])
    assert not {"scotus/26000058", "scotus/26000001", "scotus/26000002"} & set(v1_select)


_ARRIVAL_CASE_ID = "scotus/26000002"  # enters the sal-v2 cohort by the federal carve-in


def _arrival_case(tmp_path: Path) -> Path:
    """A corpus holding one arrival-eligible pick: undistributed, in-cohort, baseline open."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    row = _petition(
        _ARRIVAL_CASE_ID,
        distribution_count=None,
        conference=None,
        docket="26-2",
        petitioner_title="United States",
    ).model_copy(update={"date_filed": date(2026, 7, 20)})
    with corpus.connect(db) as conn:
        corpus.upsert_rows(conn, [row])
        corpus.upsert_events(
            conn,
            [
                corpus.CorpusEvent(
                    event_id="evt-petition-disposition",
                    case_id=row.case_id,
                    court="scotus",
                    kind=EventKind.petition,
                    stage=Stage.cert,
                )
            ],
        )
    return db


def _arrival_ledger_file(tmp_path: Path) -> Path:
    court, _, docket = _ARRIVAL_CASE_ID.partition("/")
    return CasePaths(_data_root(tmp_path), court, int(docket)).event(_ARRIVAL_EVENT_ID).event_file


def _arrival_pass(db: Path, tmp_path: Path) -> set[str]:
    """One selection pass over ``db``; returns the case's corpus event ids."""
    with corpus.connect(db) as conn:
        apply_salience_selection(
            conn,
            _data_root(tmp_path),
            SalienceConfig(per_conference_capacity=2, floor=0.28),
            as_of=_PASS_DATE,
        )
        return {e.event_id for e in corpus.events_for_case(conn, _ARRIVAL_CASE_ID)}


def test_an_arrival_pick_mints_both_halves_of_its_event_in_the_same_pass(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Latch and event arrive together, and the event arrives whole: an
    arrival-selected undistributed petition leaves the pass with
    evt-petition-arrival-disposition open beside its baseline *and* its ledger
    `event.yaml` written, because a declared moment's two halves are one mint.
    Git is the pre-registration record, so the day a case became forecastable
    is committed at the mint rather than at whatever later touch occurs."""
    monkeypatch.setattr(salience_module, "SALIENCE_VERSION", "sal-v2")
    db = _arrival_case(tmp_path)
    events = _arrival_pass(db, tmp_path)
    assert _ARRIVAL_EVENT_ID in events
    ledger = _arrival_ledger_file(tmp_path)
    assert ledger.is_file()
    defined = yaml.safe_load(ledger.read_text())
    assert defined["event_id"] == _ARRIVAL_EVENT_ID
    assert defined["case_id"] == _ARRIVAL_CASE_ID
    assert defined["resolved"] is False


def test_a_missing_ledger_half_is_rewritten_on_the_next_pass(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The mint is level-triggered on the pair, not on the corpus row: an
    arrival event whose `event.yaml` is gone (a pass interrupted between the
    two writes) heals on the next cycle rather than staying half-minted
    forever."""
    monkeypatch.setattr(salience_module, "SALIENCE_VERSION", "sal-v2")
    db = _arrival_case(tmp_path)
    _arrival_pass(db, tmp_path)
    ledger = _arrival_ledger_file(tmp_path)
    ledger.unlink()
    events = _arrival_pass(db, tmp_path)
    assert _ARRIVAL_EVENT_ID in events
    assert ledger.is_file()


def test_a_complete_arrival_pair_is_left_alone(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Idempotence: with both halves present the pass skips the case entirely,
    so a committed definition is never rewritten under a later run."""
    monkeypatch.setattr(salience_module, "SALIENCE_VERSION", "sal-v2")
    db = _arrival_case(tmp_path)
    _arrival_pass(db, tmp_path)
    ledger = _arrival_ledger_file(tmp_path)
    ledger.write_text("sentinel: the committed definition\n")
    _arrival_pass(db, tmp_path)
    assert ledger.read_text() == "sentinel: the committed definition\n"


def test_every_owed_arrival_in_one_scan_gets_both_halves(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The pass buffers its mints and writes after the scan, because the scan
    streams an open cursor over `cases` while the mint seam commits. With more
    than one case owed, a pass that wrote mid-scan would be reading through its
    own writes — so mint every one of them and check all the pairs."""
    monkeypatch.setattr(salience_module, "SALIENCE_VERSION", "sal-v2")
    db = corpus.corpus_db_path(tmp_path / "corpus")
    case_ids = ["scotus/26000002", "scotus/26000003", "scotus/26000004"]
    with corpus.connect(db) as conn:
        for n, case_id in enumerate(case_ids, start=2):
            row = _petition(
                case_id,
                distribution_count=None,
                conference=None,
                docket=f"26-{n}",
                petitioner_title="United States",  # the federal carve-in, so every one is picked
            ).model_copy(update={"date_filed": date(2026, 7, 20)})
            corpus.upsert_rows(conn, [row])
            corpus.upsert_events(
                conn,
                [
                    corpus.CorpusEvent(
                        event_id="evt-petition-disposition",
                        case_id=case_id,
                        court="scotus",
                        kind=EventKind.petition,
                        stage=Stage.cert,
                    )
                ],
            )
        apply_salience_selection(
            conn,
            _data_root(tmp_path),
            SalienceConfig(per_conference_capacity=2, floor=0.28),
            as_of=_PASS_DATE,
        )
        minted = {
            case_id
            for case_id in case_ids
            if _ARRIVAL_EVENT_ID in {e.event_id for e in corpus.events_for_case(conn, case_id)}
        }
    assert minted == set(case_ids)
    for case_id in case_ids:
        court, _, docket = case_id.partition("/")
        ledger = (
            CasePaths(_data_root(tmp_path), court, int(docket)).event(_ARRIVAL_EVENT_ID).event_file
        )
        assert ledger.is_file(), f"{case_id} minted its corpus row without its ledger half"


def test_a_resolved_arrival_event_heals_its_ledger_without_reopening(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Writing the missing half can never undo a resolution: the write path's
    `resolved` latch holds, so a closed arrival event gains its definition
    carrying `resolved: true` rather than being minted open again."""
    monkeypatch.setattr(salience_module, "SALIENCE_VERSION", "sal-v2")
    db = _arrival_case(tmp_path)
    with corpus.connect(db) as conn:
        corpus.upsert_events(
            conn,
            [
                corpus.CorpusEvent(
                    event_id=_ARRIVAL_EVENT_ID,
                    case_id=_ARRIVAL_CASE_ID,
                    court="scotus",
                    kind=EventKind.petition,
                    stage=Stage.cert,
                    resolved=True,
                )
            ],
        )
    _arrival_pass(db, tmp_path)
    with corpus.connect(db) as conn:
        stored = {e.event_id: e for e in corpus.events_for_case(conn, _ARRIVAL_CASE_ID)}
    assert stored[_ARRIVAL_EVENT_ID].resolved is True
    defined = yaml.safe_load(_arrival_ledger_file(tmp_path).read_text())
    assert defined["resolved"] is True


# --- the versioned distribution parse ---------------------------------------------


@pytest.mark.parametrize("version", registered_versions())
def test_every_registered_scorer_pins_a_registered_distribution_parse(version: str) -> None:
    """A version's parse is part of what its band labels mean, so it must resolve.

    The pin is per version and stated here rather than derived, so neither a
    registration nor an activation can quietly move a frozen version's reading:
    sal-v1 through sal-v3 pin ``dist-v1`` and sal-v4 pins ``dist-v2``.
    Those three keep ``dist-v1`` **after** the flip, which is the whole point of
    the registry — a prediction frozen at sal-v3 replays against the reading its
    band was derived from, whatever the corpus column now holds. The separate
    alignment the *active* version must keep with that column is pinned by
    `test_the_active_scorers_parse_is_the_one_the_corpus_column_holds`.
    """
    expected = {
        "sal-v1": "dist-v1",
        "sal-v2": "dist-v1",
        "sal-v3": "dist-v1",
        "sal-v4": "dist-v2",
        "sal-v5": "dist-v2",
        "sal-v6": "dist-v2",
        "sal-v7": "dist-v2",
        "sal-v8": "dist-v2",
        "sal-v9": "dist-v2",
        "sal-v10": "dist-v3",
    }
    assert SCORERS[version].distribution_parse in DISTRIBUTION_PARSES
    assert SCORERS[version].distribution_parse == expected[version]


def _census_row(case_id: str, docket: str) -> corpus.CorpusRow:
    """A live-slice, paid, modern-cert petition whose caption bands ``private``."""
    return corpus.CorpusRow(
        case_id=case_id,
        court="scotus",
        docket_number=docket,
        case_name="John Doe v. Roe",
        last_live_polled=date(2026, 8, 1),
    )


def _census_payload(*texts: str) -> dict[str, object]:
    """A **live-shaped** snapshot — the only channel the census counts."""
    return {"ProceedingsandOrder": [{"Text": text, "Date": "08/01/2026"} for text in texts]}


def _rest_payload(*descriptions: str) -> dict[str, object]:
    """A REST-shaped snapshot, which the census must skip past rather than count."""
    return {"docket_entries": [{"description": text} for text in descriptions]}


def test_the_distribution_census_counts_both_parses_over_one_frame(tmp_path: Path) -> None:
    """One frame, two readings, banded by one scorer — so the delta is the parse.

    The frame is the gate's scored segment with pending rows kept, because the
    count is a banding input the gate reads before a petition resolves. A case
    whose only extra distribution belongs to an ancillary motion loses that
    count under ``dist-v2`` and falls a band with it; a case distributed only
    for itself moves neither.
    """
    db = tmp_path / "corpus.db"
    with corpus.connect(db) as conn:
        corpus.upsert_rows(
            conn,
            [
                _census_row("scotus/1", "24-100"),  # band moves: one count is a motion's
                _census_row("scotus/2", "24-101"),  # unmoved: distributed only for itself
                _census_row("scotus/3", "24-102"),  # unobservable: no snapshot stored
                corpus.CorpusRow(  # IFP: outside the scored segment
                    case_id="scotus/4",
                    court="scotus",
                    docket_number="24-5001",
                    case_name="John Doe v. Roe",
                    last_live_polled=date(2026, 8, 1),
                ),
            ],
        )
        corpus.upsert_snapshot(
            conn,
            "scotus/1",
            date(2026, 8, 1),
            _census_payload(
                "DISTRIBUTED for Conference of 3/24/2023.",
                "Motion (25M82) DISTRIBUTED for Conference of 5/19/2026.",
            ),
        )
        corpus.upsert_snapshot(
            conn,
            "scotus/2",
            date(2026, 8, 1),
            _census_payload("DISTRIBUTED for Conference of 3/24/2023."),
        )
        census = distribution_census(conn, baseline_parse="dist-v1", candidate_parse="dist-v2")
    assert (census.baseline_parse, census.candidate_parse) == ("dist-v1", "dist-v2")
    assert census.salience_version == SALIENCE_VERSION
    # Two cases carry a readable proceedings list; the third is unobservable
    # rather than agreeing, and the IFP row never enters the frame at all.
    assert (census.cases, census.unobservable) == (2, 1)
    assert (census.count_changed, census.band_changed) == (1, 1)
    assert census.count_changed_case_ids == ["scotus/1"]
    assert census.band_changed_case_ids == ["scotus/1"]
    # One relist under dist-v1 (two conferences), none under dist-v2. The matrix
    # is the whole square, so the two occupied cells sit among zeros rather than
    # alone: a reader can tell "measured, none" from "cell never emitted".
    vocabulary = SCORERS[census.salience_version].bands
    assert [(t.from_band, t.to_band) for t in census.transitions] == [
        (from_band, to_band) for from_band in vocabulary for to_band in vocabulary
    ]
    assert [(t.from_band, t.to_band, t.n) for t in census.transitions if t.n] == [
        ("elevated", "baseline", 1),
        ("baseline", "baseline", 1),
    ]
    # Maturity and the unobservable denominator ride per Term, not just in the
    # totals: both observable rows are undecided, the snapshot-less row is the
    # Term's own unobservable rather than a repo-wide footnote, and it is pending
    # too — so the frame's pending count exceeds the observable one.
    assert [
        (t.term, t.cases, t.pending, t.frame_pending, t.unobservable, t.count_changed)
        for t in census.terms
    ] == [(2024, 2, 2, 3, 1, 1)]
    assert [
        (t.band_changed, t.pending_count_changed, t.pending_band_changed) for t in census.terms
    ] == [(1, 1, 1)]
    # The frame's pending count is the unobservable row's too; the direction
    # split says the one moved count fell, which is what makes the square's empty
    # band-strengthening half an observation rather than an assertion.
    assert (census.frame_pending, census.count_increased, census.count_decreased) == (3, 0, 1)
    # The top-level observable pending is the per-Term tallies' own sum.
    assert census.pending == sum(t.pending for t in census.terms)
    # The per-band cut: the moving case is banded `elevated` by the incumbent
    # parse, so that is the band a reader sees the movement under, and every band
    # of the version is emitted whether or not the frame reached it.
    assert [b.band for b in census.bands] == list(vocabulary)
    assert [
        (b.band, b.cases, b.pending, b.count_changed, b.band_changed)
        for b in census.bands
        if b.cases
    ] == [("elevated", 1, 1, 1, 1), ("baseline", 1, 1, 0, 0)]


def test_the_distribution_census_is_a_no_op_when_both_parses_agree(tmp_path: Path) -> None:
    """Asked for one parse twice, the census reports a frame and no movement.

    The property that makes the artifact readable: a nonzero ``count_changed``
    is always the readings differing, never the census's own bookkeeping.
    """
    db = tmp_path / "corpus.db"
    with corpus.connect(db) as conn:
        corpus.upsert_rows(conn, [_census_row("scotus/1", "24-100")])
        corpus.upsert_snapshot(
            conn,
            "scotus/1",
            date(2026, 8, 1),
            _census_payload(
                "DISTRIBUTED for Conference of 3/24/2023.",
                "Motion (25M82) DISTRIBUTED for Conference of 5/19/2026.",
            ),
        )
        census = distribution_census(conn, baseline_parse="dist-v1", candidate_parse="dist-v1")
    assert census.cases == 1
    assert (census.count_changed, census.band_changed) == (0, 0)
    assert census.count_changed_case_ids == []
    # The square is emitted whole, so the single unmoved case sits on its own
    # diagonal cell and every other cell reads as a measured zero.
    assert [(t.from_band, t.to_band, t.n) for t in census.transitions if t.n] == [
        ("elevated", "elevated", 1)
    ]
    assert len(census.transitions) == len(SCORERS[census.salience_version].bands) ** 2


def test_the_distribution_census_refuses_an_unregistered_parse_or_version(tmp_path: Path) -> None:
    """Both labels resolve up front, so an empty frame fails as loudly as a full one."""
    db = tmp_path / "corpus.db"
    with corpus.connect(db) as conn:
        with pytest.raises(KeyError):
            distribution_census(conn, baseline_parse="dist-v1", candidate_parse="dist-v0")
        with pytest.raises(KeyError):
            distribution_census(conn, baseline_parse="dist-v0", candidate_parse="dist-v2")
        with pytest.raises(KeyError):
            distribution_census(
                conn, baseline_parse="dist-v1", candidate_parse="dist-v2", version="sal-v0"
            )


def test_the_distribution_census_cli_requires_a_candidate_parse() -> None:
    """The challenger has no registry default, and defaulting it fails silently.

    The incumbent defaults because the registry names it, but a defaulted
    challenger becomes a parse-against-itself census on the very commit that
    activates that label — reporting no movement on every row, which reads as
    convergence rather than as a misuse. This is the guard against a later
    convenience edit putting the default back.
    """
    result = CliRunner().invoke(app, ["distribution-census"])
    assert result.exit_code == 2  # a required option is absent — typer's usage error
    # The refusal must name the flag, however the console renders it: strip the
    # ANSI styling and the error box's wrapping before looking for the token.
    plain = re.sub(r"\x1b\[[0-9;]*m", "", result.output)
    assert "candidate-parse" in re.sub(r"[^a-z0-9-]", "", plain.lower())


def test_the_distribution_census_counts_the_live_channel_only(tmp_path: Path) -> None:
    """A newer REST snapshot must not become the thing the parses are compared on.

    The two channels docket the same facts in different prose and the
    entry-initial rule is a claim about the live channel's conventions, so
    counting REST text under it would report a channel artifact as a parse
    delta. A case whose only snapshot is REST-shaped is unobservable.
    """
    db = tmp_path / "corpus.db"
    with corpus.connect(db) as conn:
        corpus.upsert_rows(conn, [_census_row("scotus/1", "24-100")])
        # The live snapshot carries the ancillary entry; a LATER REST snapshot
        # does not. Reading the newest row of either shape would find no
        # disagreement at all and report the parses as identical.
        corpus.upsert_snapshot(
            conn,
            "scotus/1",
            date(2026, 8, 1),
            _census_payload(
                "DISTRIBUTED for Conference of 3/24/2023.",
                "Motion (25M82) DISTRIBUTED for Conference of 5/19/2026.",
            ),
        )
        corpus.upsert_snapshot(
            conn,
            "scotus/1",
            date(2026, 8, 2),
            _rest_payload("DISTRIBUTED for Conference of 3/24/2023."),
        )
        census = distribution_census(conn, baseline_parse="dist-v1", candidate_parse="dist-v2")
    assert (census.cases, census.unobservable) == (1, 0)
    assert census.count_changed_case_ids == ["scotus/1"]

    db2 = tmp_path / "rest-only.db"
    with corpus.connect(db2) as conn:
        corpus.upsert_rows(conn, [_census_row("scotus/1", "24-100")])
        corpus.upsert_snapshot(
            conn,
            "scotus/1",
            date(2026, 8, 1),
            _rest_payload("DISTRIBUTED for Conference of 3/24/2023."),
        )
        rest_only = distribution_census(conn, baseline_parse="dist-v1", candidate_parse="dist-v2")
    assert (rest_only.cases, rest_only.unobservable) == (0, 1)


def test_the_distribution_census_counts_a_row_stored_with_a_weight_once(tmp_path: Path) -> None:
    """Every figure is a raw count: a row with a `sample_weight` above 1 is one case."""
    db = tmp_path / "corpus.db"
    row = _census_row("scotus/1", "24-100").model_copy(update={"sample_weight": 10})
    with corpus.connect(db) as conn:
        corpus.upsert_rows(conn, [row])
        corpus.upsert_snapshot(
            conn,
            "scotus/1",
            date(2026, 8, 1),
            _census_payload("DISTRIBUTED for Conference of 3/24/2023."),
        )
        census = distribution_census(conn, baseline_parse="dist-v1", candidate_parse="dist-v2")
    assert (census.cases, census.unobservable) == (1, 0)
    assert sum(band.cases for band in census.bands) == 1


def test_the_distribution_census_per_band_cut_adds_up_to_the_totals(tmp_path: Path) -> None:
    """The per-band cut is a partition of the observable frame, keyed on the incumbent band.

    Every band of the version is emitted whether the frame reached it or not, so
    an empty band reads as measured-empty; and the per-band counters sum to the
    census totals, which is what makes "which band would move" answerable from
    the artifact rather than only by joining the changed ids back to the corpus.
    """
    db = tmp_path / "corpus.db"
    ancillary = "Motion (25M82) DISTRIBUTED for Conference of 5/19/2026."
    with corpus.connect(db) as conn:
        corpus.upsert_rows(
            conn,
            [_census_row(f"scotus/{n}", f"24-10{n}") for n in (1, 2, 3)],
        )
        # Two relists under dist-v1 and one under dist-v2: `high` -> `elevated`.
        corpus.upsert_snapshot(
            conn,
            "scotus/1",
            date(2026, 8, 1),
            _census_payload(
                "DISTRIBUTED for Conference of 3/24/2023.",
                "DISTRIBUTED for Conference of 4/14/2023.",
                ancillary,
            ),
        )
        # One relist under dist-v1 and none under dist-v2: `elevated` -> `baseline`.
        corpus.upsert_snapshot(
            conn,
            "scotus/2",
            date(2026, 8, 1),
            _census_payload("DISTRIBUTED for Conference of 3/24/2023.", ancillary),
        )
        # Unmoved, and the band the other two land in.
        corpus.upsert_snapshot(
            conn,
            "scotus/3",
            date(2026, 8, 1),
            _census_payload("DISTRIBUTED for Conference of 3/24/2023."),
        )
        census = distribution_census(conn, baseline_parse="dist-v1", candidate_parse="dist-v2")
    assert [b.band for b in census.bands] == list(SCORERS[census.salience_version].bands)
    assert sum(b.cases for b in census.bands) == census.cases == 3
    # The per-band pending is the OBSERVABLE one, so it matches the per-Term
    # observable count and sits at or under the frame's — never chained to it.
    assert sum(b.pending for b in census.bands) == sum(t.pending for t in census.terms) == 3
    assert sum(b.pending for b in census.bands) <= census.frame_pending
    assert sum(b.count_changed for b in census.bands) == census.count_changed == 2
    assert sum(b.band_changed for b in census.bands) == census.band_changed == 2
    # Keyed on the BASELINE band: both movers are counted under the band the
    # baseline parse implies, not under the one they would move to.
    assert [(b.band, b.cases, b.count_changed) for b in census.bands if b.cases] == [
        ("high", 1, 1),
        ("elevated", 1, 1),
        ("baseline", 1, 0),
    ]


def test_the_distribution_census_square_separates_a_zero_from_an_unreachable_cell(
    tmp_path: Path,
) -> None:
    """The matrix is the whole square, so an unoccupied cell is a measured zero.

    A subset candidate can only lower the count and every band function is
    monotone in it, so no case can move to a stronger band — the census reports
    that as zero-filled cells plus ``count_increased == 0``, an observation,
    rather than by omitting the cells and leaving a reader to infer it.
    """
    db = tmp_path / "corpus.db"
    with corpus.connect(db) as conn:
        corpus.upsert_rows(conn, [_census_row("scotus/1", "24-100")])
        corpus.upsert_snapshot(
            conn,
            "scotus/1",
            date(2026, 8, 1),
            _census_payload(
                "DISTRIBUTED for Conference of 3/24/2023.",
                "Motion (25M82) DISTRIBUTED for Conference of 5/19/2026.",
            ),
        )
        census = distribution_census(conn, baseline_parse="dist-v1", candidate_parse="dist-v2")
    vocabulary = SCORERS[census.salience_version].bands
    cells = {(t.from_band, t.to_band): t.n for t in census.transitions}
    assert len(census.transitions) == len(cells) == len(vocabulary) ** 2
    assert cells[("elevated", "baseline")] == 1
    # The band-strengthening cells are present and zero rather than absent.
    assert cells[("baseline", "elevated")] == 0
    assert (census.count_increased, census.count_decreased) == (0, 1)
    assert census.count_increased + census.count_decreased == census.count_changed


def test_the_distribution_census_counts_pending_over_the_whole_frame(tmp_path: Path) -> None:
    """Two pending denominators, because they are two populations.

    The per-Term ``pending`` rides the observable rows; the frame holds the
    unreadable ones too. Maturity is a property of the docket and readability a
    property of the pull, so publishing one number would leave a reader to guess
    which denominator it sat over.
    """
    db = tmp_path / "corpus.db"
    resolved = _census_row("scotus/1", "24-100").model_copy(
        update={"disposition": Disposition.denied}
    )
    with corpus.connect(db) as conn:
        corpus.upsert_rows(conn, [resolved, _census_row("scotus/2", "24-101")])
        corpus.upsert_snapshot(
            conn,
            "scotus/1",
            date(2026, 8, 1),
            _census_payload("DISTRIBUTED for Conference of 3/24/2023."),
        )  # scotus/2 is pending and stores no snapshot: unobservable, and pending
        census = distribution_census(conn, baseline_parse="dist-v1", candidate_parse="dist-v2")
    assert (census.cases, census.unobservable) == (1, 1)
    assert census.frame_pending == 1
    assert [(t.cases, t.pending, t.frame_pending, t.unobservable) for t in census.terms] == [
        (1, 0, 1, 1)
    ]
    # The relation the two counters exist to make visible, over every Term.
    assert all(t.frame_pending >= t.pending for t in census.terms)
    assert census.frame_pending >= sum(t.pending for t in census.terms)


def test_the_distribution_census_banner_states_its_coverage(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """``cases`` is printed against the frame it is a share of, not on its own.

    A census that could read a tenth of its frame and one that read all of it
    otherwise announce themselves identically, and the difference is exactly
    what a reviewer weighing the artifact needs first.
    """
    corpus_root = tmp_path / "corpus"
    with corpus.connect(corpus.corpus_db_path(corpus_root)) as conn:
        corpus.upsert_rows(
            conn, [_census_row("scotus/1", "24-100"), _census_row("scotus/2", "24-101")]
        )
        corpus.upsert_snapshot(
            conn,
            "scotus/1",
            date(2026, 8, 1),
            _census_payload(
                "DISTRIBUTED for Conference of 3/24/2023.",
                "Motion (25M82) DISTRIBUTED for Conference of 5/19/2026.",
            ),
        )  # scotus/2 stores no snapshot, so half the frame is unreadable
    monkeypatch.setenv("FEDCOURTS_CORPUS_ROOT", str(corpus_root))
    result = CliRunner().invoke(
        app, ["distribution-census", "--baseline-parse", "dist-v1", "--candidate-parse", "dist-v2"]
    )
    assert result.exit_code == 0, result.output
    assert "cases=1 (50.0% of the 2-row frame)" in result.stderr
    assert "pending=2 of the frame" in result.stderr
    assert "and 1 of the 1 observable" in result.stderr
    # The occupied cells as a count, never as a share of the square: how many
    # cells a parse pair can reach is a property of the pair, so a density would
    # read as sparsity where the unreached cells are an identity.
    assert "elevated -> baseline: 1" in result.stderr
    bands = len(SCORERS[SALIENCE_VERSION].bands)
    assert (
        f"occupied off-diagonal transition cells: 1 (the square carries all {bands**2} zero-filled"
        in result.stderr
    )
    assert "count moved up in 0 case(s), down in 1" in result.stderr


def test_every_registered_band_function_is_monotone_in_the_distribution_count() -> None:
    """The premise the census's empty transition half rests on, pinned over the registry.

    A subset candidate parse can only lower the count, so "no case moves to a
    stronger band" holds only while every registered band function is monotone
    in the count. ``count_increased`` observes the nesting on a frame; nothing
    else observes this, and the headroom is thin — the never-parsed sentinel
    scores above relist-0, and only the band cutpoints keep that from crossing a
    boundary. A version that read the count non-monotonically would falsify the
    census's own docstring while every other test stayed green.
    """
    for version in registered_versions():
        entry = SCORERS[version]
        rank = {band: index for index, band in enumerate(entry.bands)}
        for cvsg in (None, date(2026, 3, 1)):
            for court in ("ca9", "cadc", None):
                for name in ("John Doe v. Roe", "United States v. Roe", "California v. Roe"):
                    row = corpus.CorpusRow(
                        case_id="scotus/1",
                        court="scotus",
                        docket_number="24-100",
                        case_name=name,
                        originating_court=court,
                        cvsg_date=cvsg,
                    )
                    banded = [
                        entry.band(row.model_copy(update={"distribution_count": n}))
                        for n in (None, 0, 1, 2, 3, 4, 5)
                    ]
                    ranks = [rank[band] for band in banded]
                    # Strongest band first in the vocabulary, so a rising count
                    # must never raise the rank index (never weaken the band).
                    assert ranks == sorted(ranks, reverse=True), (version, name, banded)


def test_every_registered_reachable_ladder_is_exactly_what_its_band_function_attains() -> None:
    """The risk set is pooled over the ladder, so the ladder must be the truth.

    Two claims, over the whole registry. The ladder is a **subsequence of the
    vocabulary**, so the statpack can walk it strongest-first exactly as it walks
    `bands`. And it is exactly the set of bands the version's own band function
    attains as the row's trajectory features sweep — no band the row could never
    sit in (which would pool one class into another's risk set) and none missing
    (which would drop a row out of a denominator it belongs in).

    The sweep also pins the fixed-at-filing half: the ladder is read off the same
    row the band is, so a ladder that moved with the distribution count would be
    a class that was not fixed at filing, and the monotone-band premise the risk
    set rests on would not hold.
    """
    trajectories = [
        {"distribution_count": count, "cvsg_date": cvsg}
        for count in (None, 0, 1, 2, 3, 4, 5)
        for cvsg in (None, date(2026, 3, 1))
    ]
    captions = ("John Doe v. Roe", "United States v. Roe", "California v. Roe")
    # A caption `caption-v1` reads `private` and `caption-v2` reads `federal` —
    # the widened officer tail. It is not one of the three above because it is
    # not testing the partition: it is what separates the two caption versions,
    # so a ladder bound to the wrong one is caught rather than passing on three
    # captions the two rules happen to agree about.
    split = corpus.CorpusRow(
        case_id="scotus/1",
        court="scotus",
        docket_number="24-100",
        case_name="Kendall, Secretary of the Air Force v. Doe",
    )
    assert SCORERS["sal-v2"].reachable_bands(split) == ("high", "elevated", "baseline")
    assert SCORERS["sal-v3"].reachable_bands(split) == ("federal",)
    for version in registered_versions():
        entry = SCORERS[version]
        by_caption = {}
        for name in captions:
            base = corpus.CorpusRow(
                case_id="scotus/1", court="scotus", docket_number="24-100", case_name=name
            )
            rows = [base.model_copy(update=update) for update in trajectories]
            ladders = {entry.reachable_bands(row) for row in rows}
            assert len(ladders) == 1, (version, name, ladders)
            ladder = ladders.pop()
            declared = [band for band in entry.bands if band in ladder]
            assert list(ladder) == declared, (version, name, ladder)
            assert set(ladder) == {entry.band(row) for row in rows}, (version, name, ladder)
            by_caption[name] = ladder
        # A version that registers a ladder is banding on a class the caption
        # fixes, so the three captions must exercise three DIFFERENT ladders
        # whose union is the whole vocabulary — the ladders overlap (state and
        # private both end at `high`); it is the rows they partition. Without
        # this the sweep above would pass on one ladder read
        # three times — a caption rule that stopped separating the classes would
        # move band and ladder together and leave every assertion true.
        if entry.reachable is None:
            assert set(by_caption.values()) == {entry.bands}, version
        else:
            assert len(set(by_caption.values())) == len(captions), (version, by_caption)
            assert set().union(*by_caption.values()) == set(entry.bands), (version, by_caption)


def test_the_census_refuses_a_band_outside_the_versions_declared_vocabulary(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The per-band cut and the square are emitted from the declared bands.

    A band function returning a label outside that tuple would drop cases out of
    both while the totals still counted them — an artifact that silently does
    not add up, which is worse than a failed run.
    """
    stray = SalienceScorer(
        version="sal-test",
        score=SCORERS[SALIENCE_VERSION].score,
        band=lambda row: "invented",
        bands=SCORERS[SALIENCE_VERSION].bands,
        carve_out=SCORERS[SALIENCE_VERSION].carve_out,
    )
    # The registry is a read-only mapping by design, so the stand-in is one too.
    monkeypatch.setattr(
        salience_module, "SCORERS", MappingProxyType({**SCORERS, "sal-test": stray})
    )
    db = tmp_path / "corpus.db"
    with corpus.connect(db) as conn:
        corpus.upsert_rows(conn, [_census_row("scotus/1", "24-100")])
        corpus.upsert_snapshot(
            conn,
            "scotus/1",
            date(2026, 8, 1),
            _census_payload("DISTRIBUTED for Conference of 3/24/2023."),
        )
        with pytest.raises(ValueError, match="outside sal-test's declared bands"):
            distribution_census(
                conn, baseline_parse="dist-v1", candidate_parse="dist-v2", version="sal-test"
            )


def test_the_active_scorers_parse_is_the_one_the_corpus_column_holds() -> None:
    """The alignment the relist-increment claim's monotonicity rests on.

    The claim reads its prediction-time count from the frozen context (the
    active scorer's parse) and its resolution-time count from the corpus column
    (written at the default). "The count never falls" holds across that pair
    only while the two labels agree.
    """
    assert SCORERS[SALIENCE_VERSION].distribution_parse == DEFAULT_DISTRIBUTION_PARSE


def test_a_cells_frozen_count_follows_the_active_scorers_parse(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The active scorer's parse — not the parse registry's default — is the hand-off.

    Under the live registry the two agree by construction, which is exactly what
    makes the hand-off in `cell_context` look delete-safe: read the default
    instead and every committed cell would be unchanged. What distinguishes them
    is an active scorer pinning the *other* registered reading, which is what the
    stand-in below supplies. It pins `dist-v1` while the default is `dist-v3`, so
    the widened count can only have come from the scorer's pin.
    """
    wide = SalienceScorer(
        version="sal-test",
        score=SCORERS[SALIENCE_VERSION].score,
        band=SCORERS[SALIENCE_VERSION].band,
        bands=SCORERS[SALIENCE_VERSION].bands,
        carve_out=SCORERS[SALIENCE_VERSION].carve_out,
        distribution_parse="dist-v1",
    )
    assert wide.distribution_parse != DEFAULT_DISTRIBUTION_PARSE
    payload = {
        "CaseNumber": "24-100",
        "PetitionerTitle": "John Doe",
        "ProceedingsandOrder": [
            {"Text": "DISTRIBUTED for Conference of 3/24/2023.", "Date": "03/10/2023"},
            {
                "Text": "Motion (25M82) DISTRIBUTED for Conference of 5/19/2026.",
                "Date": "05/01/2026",
            },
        ],
    }
    built = cell_context.build("scotus/1", date(2026, 8, 1), payload, "forward")
    assert built.distribution_count == 1  # the default parse: only the petition's own trip counts

    monkeypatch.setattr(salience_module, "SCORERS", {**SCORERS, "sal-test": wide})
    monkeypatch.setattr(salience_module, "SALIENCE_VERSION", "sal-test")
    widened = cell_context.build("scotus/1", date(2026, 8, 1), payload, "forward")
    assert widened.distribution_count == 2  # dist-v1: the motion's trip counts too


# --- the frozen cell band under a version's segment -------------------------------


def _warden_payload(
    *, opening: str = "Petition for a writ of certiorari filed.", sg: bool = True
) -> dict[str, object]:
    """A live-shaped Warden's petition the Solicitor General's office files for, relist 0."""
    payload: dict[str, object] = {
        "CaseNumber": "25-100",
        "DocketedDate": "September 16, 2025",
        "PetitionerTitle": "Michael Smith, Warden, Petitioner",
        "ProceedingsandOrder": [
            {"Date": "Sep 12 2025", "Text": opening},
            {"Date": "Oct 01 2025", "Text": "DISTRIBUTED for Conference of 10/17/2025."},
        ],
        "Respondent": [{"PartyName": "John Doe", "Attorney": "Jane Roe"}],
        "Other": [{"PartyName": "Amicus Curiae", "Attorney": "D. John Sauer"}],
    }
    if sg:
        payload["Petitioner"] = [
            {"PartyName": "Michael Smith", "Attorney": "D. John Sauer", "IsCounselofRecord": True}
        ]
    return payload


def _activate(monkeypatch: pytest.MonkeyPatch, version: str) -> None:
    monkeypatch.setattr(salience_module, "SALIENCE_VERSION", version)


@pytest.mark.parametrize("version", ["sal-v5", "sal-v6", "sal-v7"])
def test_the_band_freeze_refuses_a_rule_20_writ_only_under_a_version_that_excludes_it(
    monkeypatch: pytest.MonkeyPatch, version: str
) -> None:
    """The segment is read off the payload's opening petition entry: a writ of
    mandamus freezes no band under sal-v5, sal-v6 or sal-v7, a sealed certiorari petition captioned
    "In re" still does, and under sal-v4, whose segment narrows nothing, the writ is banded."""
    writ = _warden_payload(opening="Petition for a writ of mandamus filed.", sg=False)
    sealed = {
        **_warden_payload(sg=False),
        "PetitionerTitle": "In re Grand Jury Subpoena, Petitioner",
    }
    _activate(monkeypatch, "sal-v4")
    as_v4 = cell_context.build("scotus/100", date(2025, 10, 2), writ, "forward")
    assert as_v4.band == "state" and as_v4.salience_version == "sal-v4"
    assert as_v4.band_refused is None

    _activate(monkeypatch, version)
    refused = cell_context.build("scotus/100", date(2025, 10, 2), writ, "forward")
    assert refused.signals_observable is True
    assert refused.band is None
    assert refused.salience_version is None
    assert refused.distribution_count == 1  # the signals still freeze; only the band is refused
    assert refused.band_refused == "outside-segment"  # and the refusal says why
    kept = cell_context.build("scotus/101", date(2025, 10, 2), sealed, "forward")
    assert kept.band is not None
    assert kept.band_refused is None


def test_band_refused_marks_only_a_segment_refusal(monkeypatch: pytest.MonkeyPatch) -> None:
    """`band_refused` names the segment refusal and nothing else: an unobservable
    writ and an application docket freeze a null band with no refusal stamped,
    since neither is a row the active version left out of its segment."""
    _activate(monkeypatch, "sal-v6")
    writ = _warden_payload(opening="Petition for a writ of mandamus filed.", sg=False)
    unobservable = {key: value for key, value in writ.items() if key != "ProceedingsandOrder"}
    blind = cell_context.build("scotus/100", date(2025, 10, 2), unobservable, "forward")
    assert blind.signals_observable is False
    assert blind.band is None and blind.band_refused is None
    application = {**writ, "CaseNumber": "25A100"}
    interim = cell_context.build("scotus/102", date(2025, 10, 2), application, "forward")
    assert interim.band is None and interim.band_refused is None


# --- caption-v4's one counsel fact in the frozen cell band ------------------------

_CUT = date(2025, 10, 2)


def _replay_context(
    payload: dict[str, object], *, provenance: Literal["dated", "truncated"] = "dated"
) -> PredictionContext:
    """A replay cell as the back-test provisioners build it: the fact read off the
    served payload, then the payload redacted before the context sees it."""
    fact = cell_context.counsel_fact(
        "scotus/100", payload, snapshot_date=_CUT, provenance=provenance, cutoff=_CUT
    )
    return cell_context.build(
        "scotus/100",
        _CUT,
        redact_snapshot(dict(payload)),
        "replay",
        provenance=provenance,
        cutoff=_CUT,
        sg_counsel_of_record_for_petitioner=fact,
    )


def test_a_forward_sg_cell_bands_federal_under_sal_v7(monkeypatch: pytest.MonkeyPatch) -> None:
    """The office as counsel of record for the captioned Warden, read off the
    forward payload, freezes `federal` under sal-v7, where sal-v6 freezes the
    sub-national officer fallback's `state`."""
    _activate(monkeypatch, "sal-v6")
    assert cell_context.build("scotus/100", _CUT, _warden_payload(), "forward").band == "state"
    _activate(monkeypatch, "sal-v7")
    built = cell_context.build("scotus/100", _CUT, _warden_payload(), "forward")
    assert built.band == "federal" and built.salience_version == "sal-v7"


def test_a_redacted_replay_cell_bands_as_the_forward_cell_does(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A replay snapshot's counsel blocks are redacted, so the fact is read off the
    served payload first: the replay cell then bands `federal` exactly as the
    forward cell on the same snapshot does. Without the pre-redaction read the
    redacted payload carries no block to read it from, and a truncated payload
    (a later pull, so not the record at the cut) never supplies it."""
    _activate(monkeypatch, "sal-v7")
    forward = cell_context.build("scotus/100", _CUT, _warden_payload(), "forward")
    replay = _replay_context(_warden_payload())
    assert "Petitioner" not in redact_snapshot(_warden_payload())
    assert replay.band == forward.band == "federal"
    blind_to_it = cell_context.build(
        "scotus/100",
        _CUT,
        redact_snapshot(_warden_payload()),
        "replay",
        provenance="dated",
        cutoff=_CUT,
    )
    assert blind_to_it.band == "state"
    assert _replay_context(_warden_payload(), provenance="truncated").band == "state"


@pytest.mark.parametrize("mode", ["forward", "replay"])
def test_a_non_sg_cell_is_unchanged_under_sal_v7(
    monkeypatch: pytest.MonkeyPatch, mode: str
) -> None:
    """Without the office as counsel of record for the captioned petitioner — no
    office entry, a supporting United States amicus listed under "Petitioner", the
    office not of record, or the office named only in the Respondent and Other
    blocks — sal-v7 freezes the band sal-v6 does, forward and replay alike."""
    not_of_record = _warden_payload()
    not_of_record["Petitioner"] = [{"PartyName": "Michael Smith", "Attorney": "D. John Sauer"}]
    amicus = {
        **_warden_payload(),
        "PetitionerTitle": "Acme Corp., Petitioner",
        "Petitioner": [
            {"PartyName": "Acme Corp.", "Attorney": "Jane Private", "IsCounselofRecord": True},
            {"PartyName": "United States", "Attorney": "D. John Sauer", "IsCounselofRecord": True},
        ],
    }
    respondent_side = {
        **_warden_payload(sg=False),
        "Respondent": [
            {"PartyName": "Michael Smith", "Attorney": "D. John Sauer", "IsCounselofRecord": True}
        ],
    }
    for payload in (_warden_payload(sg=False), not_of_record, amicus, respondent_side):
        bands = {}
        for version in ("sal-v6", "sal-v7"):
            _activate(monkeypatch, version)
            built = (
                cell_context.build("scotus/100", _CUT, payload, "forward")
                if mode == "forward"
                else _replay_context(payload)
            )
            bands[version] = built.band
        assert bands["sal-v7"] == bands["sal-v6"] != "federal", payload


def test_no_other_counsel_field_reaches_the_base_row_or_the_cell(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The base row carries the one boolean and nothing else about counsel: the
    projected row holds no entry, party or attorney, a cut row refuses one, and
    two payloads that differ in every counsel field but agree on the fact freeze
    the same context."""
    _activate(monkeypatch, "sal-v7")
    projected = asof.project_row(
        corpus.CorpusRow(case_id="scotus/100", court="scotus", docket_number="25-100"),
        _warden_payload(),
        cutoff=_CUT,
        provenance="dated",
        sg_counsel_of_record_for_petitioner=True,
    )
    assert isinstance(projected.row, caption.CutRow)
    assert projected.row.counsel == [] and projected.row.parties == []
    assert projected.row.attorneys == []
    dumped = projected.row.model_dump_json()
    assert "Sauer" not in dumped and "Jane Roe" not in dumped and "John Doe" not in dumped
    with pytest.raises(ValueError, match="no counsel entry"):
        caption.CutRow(
            case_id="scotus/100",
            court="scotus",
            counsel=[corpus.CounselEntry(party="Michael Smith", attorney="D. John Sauer")],
        )

    other = {
        **_warden_payload(),
        "Petitioner": [
            {
                "PartyName": "Smith, Warden",
                "Attorney": "Sarah M. Harris",
                "IsCounselofRecord": True,
            },
            {"PartyName": "Michael Smith", "Attorney": "Someone Else"},
        ],
        "Respondent": [{"PartyName": "Richard Roe", "Attorney": "Elizabeth B. Prelogar"}],
        "Other": [],
    }
    for build in (
        lambda p: cell_context.build("scotus/100", _CUT, p, "forward"),
        _replay_context,
    ):
        first, second = build(_warden_payload()), build(other)
        assert first.band == "federal"
        assert first.model_dump() == second.model_dump()
    assert set(PredictionContext.model_fields) == set(
        cell_context.build("scotus/100", _CUT, _warden_payload(), "forward").model_dump()
    )


def test_sal_v6_cells_never_read_the_counsel_fact(monkeypatch: pytest.MonkeyPatch) -> None:
    """Under sal-v6 the fact moves nothing a cell freezes: an SG cell
    with the fact forced either way, forward and replay, freezes one context."""
    _activate(monkeypatch, "sal-v6")
    for mode in ("forward", "replay"):
        contexts = [
            cell_context.build(
                "scotus/100",
                _CUT,
                _warden_payload() if mode == "forward" else redact_snapshot(_warden_payload()),
                mode,
                provenance="dated",
                cutoff=_CUT,
                sg_counsel_of_record_for_petitioner=fact,
            ).model_dump()
            for fact in (True, False, None)
        ]
        assert contexts[0] == contexts[1] == contexts[2]
        assert contexts[0]["band"] == "state"


def test_the_fact_admits_no_one_who_was_not_in_office_at_filing() -> None:
    """The roster test is at the docket's filing date: a member whose span opens
    after the filing was named there in private practice, so the entry is not
    the office at any cut — on a federal party too, where `sg-office-v1`'s
    late-write reading would admit it — and an undated docket reads no entry."""
    payload = {
        **_warden_payload(),
        "DocketedDate": "September 16, 2024",
    }
    args = {"caption_text": "Michael Smith, Warden", "provenance": "dated"}
    for cut in (date(2025, 1, 1), date(2025, 4, 4), _CUT):
        assert caption.sg_counsel_of_record_at_cut(payload, cut=cut, **args) is False
    assert caption.sg_counsel_of_record_at_cut(_warden_payload(), cut=_CUT, **args) is True
    sovereign = {
        **payload,
        "PetitionerTitle": "United States, Petitioner",
        "Petitioner": [
            {"PartyName": "United States", "Attorney": "D. John Sauer", "IsCounselofRecord": True}
        ],
    }
    assert (
        caption.sg_counsel_of_record_at_cut(
            sovereign, caption_text="United States", cut=_CUT, provenance="dated"
        )
        is False
    )
    stored = corpus.CorpusRow(
        case_id="scotus/100",
        court="scotus",
        date_filed=date(2024, 9, 16),
        petitioner_title="Michael Smith, Warden",
        counsel=[_sg_for_petitioner("Michael Smith")],
    )
    assert not caption.sg_counsel_of_record_for_petitioner(stored)
    assert not counsel_module.office_entries_at_filing(stored.counsel, filed=stored.date_filed)
    undated = {key: value for key, value in payload.items() if key != "DocketedDate"}
    assert caption.sg_counsel_of_record_at_cut(undated, cut=_CUT, **args) is False
    for provenance in ("truncated", "blind"):
        assert (
            caption.sg_counsel_of_record_at_cut(
                _warden_payload(),
                caption_text="Michael Smith, Warden",
                cut=_CUT,
                provenance=provenance,
            )
            is False
        )


def test_a_private_petition_filed_before_its_counsel_took_office_never_reads_federal() -> None:
    """A private petition filed in 2024 with D. John Sauer, then in private
    practice, as counsel of record reads its caption class at every cut, on or
    after the 2025-04-04 he took office included: the roster span must cover
    the filing date, not merely overlap the docket's life. The stored-row
    reading the census and statpack use agrees with the cell's."""
    payload: dict[str, object] = {
        "CaseNumber": "24-300",
        "DocketedDate": "September 16, 2024",
        "PetitionerTitle": "Acme Corp., Petitioner",
        "Petitioner": [
            {"PartyName": "Acme Corp.", "Attorney": "D. John Sauer", "IsCounselofRecord": True}
        ],
    }
    for cut in (date(2025, 4, 4), date(2025, 4, 5), date(2025, 10, 2)):
        assert (
            caption.sg_counsel_of_record_at_cut(
                payload, caption_text="Acme Corp.", cut=cut, provenance="dated"
            )
            is False
        )
    stored = corpus.CorpusRow(
        case_id="scotus/2024300",
        court="scotus",
        docket_number="24-300",
        petitioner_title="Acme Corp.",
        date_filed=date(2024, 9, 16),
        counsel=[_sg_for_petitioner("Acme Corp.")],
    )
    assert caption.petitioner_class_v4(stored) == "private"
    filed_in_office = stored.model_copy(update={"date_filed": date(2025, 4, 4)})
    assert caption.petitioner_class_v4(filed_in_office) == "federal"


# --- caption-v5: the counsel fact on a forward cell's reconstructed payload -------


def _forward_context(
    payload: dict[str, object], *, provenance: Literal["as-stored", "dated", "truncated"]
) -> PredictionContext:
    """A forward cell as `provision` builds it: the served payload, no redaction."""
    return cell_context.build(
        "scotus/100", _CUT, payload, "forward", provenance=provenance, cutoff=_CUT
    )


def test_a_forward_truncated_sg_cell_bands_federal_under_sal_v8_only(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A forward arrival cell rebuilt by truncation keeps its counsel blocks in the
    record, so the engine reads the office's entry: sal-v8 bands it `federal`,
    where sal-v7 refuses the truncated payload and freezes the sub-national
    officer fallback's `state`. On a payload the docket served by the cut the two
    versions freeze the same band."""
    _activate(monkeypatch, "sal-v7")
    assert _forward_context(_warden_payload(), provenance="truncated").band == "state"
    _activate(monkeypatch, "sal-v8")
    built = _forward_context(_warden_payload(), provenance="truncated")
    assert built.band == "federal" and built.salience_version == "sal-v8"
    assert "Petitioner" in _warden_payload()  # the record the cell reads carries the entry
    for provenance in ("as-stored", "dated"):
        bands = set()
        for version in ("sal-v7", "sal-v8"):
            _activate(monkeypatch, version)
            bands.add(_forward_context(_warden_payload(), provenance=provenance).band)
        assert bands == {"federal"}, provenance


@pytest.mark.parametrize("provenance", ["dated", "truncated"])
def test_a_replay_cell_bands_under_sal_v8_as_under_sal_v7(
    monkeypatch: pytest.MonkeyPatch, provenance: Literal["dated", "truncated"]
) -> None:
    """caption-v5 widens the admission on a forward cell only: a replay cell, whose
    redacting provisioner passes the caption-v4 fact in, freezes the same band
    under both versions on either provenance, so a truncated replay cell still
    reads the caption class."""
    bands = {}
    for version in ("sal-v7", "sal-v8"):
        _activate(monkeypatch, version)
        bands[version] = _replay_context(_warden_payload(), provenance=provenance).band
    assert bands["sal-v8"] == bands["sal-v7"]
    assert bands["sal-v8"] == ("federal" if provenance == "dated" else "state")


def test_a_replay_cell_reading_its_own_truncated_payload_bands_as_under_sal_v7(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A replay cell whose caller passes no fact reads it off the payload itself,
    with its own mode: on an unredacted truncated payload sal-v8 still refuses the
    blocks, so the replay never widens, end to end."""
    bands = {}
    for version in ("sal-v7", "sal-v8"):
        _activate(monkeypatch, version)
        bands[version] = cell_context.build(
            "scotus/100", _CUT, _warden_payload(), "replay", provenance="truncated", cutoff=_CUT
        ).band
    assert bands["sal-v8"] == bands["sal-v7"] == "state"


def test_a_forward_truncated_cell_without_the_office_is_unchanged_under_sal_v8(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The wider admission reads the same three tests and roster test: no office
    entry, the office not of record, a supporting United States amicus, or a
    petition filed before its counsel took office freeze the band sal-v7 does."""
    not_of_record = _warden_payload()
    not_of_record["Petitioner"] = [{"PartyName": "Michael Smith", "Attorney": "D. John Sauer"}]
    amicus = {
        **_warden_payload(),
        "PetitionerTitle": "Acme Corp., Petitioner",
        "Petitioner": [
            {"PartyName": "Acme Corp.", "Attorney": "Jane Private", "IsCounselofRecord": True},
            {"PartyName": "United States", "Attorney": "D. John Sauer", "IsCounselofRecord": True},
        ],
    }
    before_office = {**_warden_payload(), "DocketedDate": "September 16, 2024"}
    for payload in (_warden_payload(sg=False), not_of_record, amicus, before_office):
        bands = {}
        for version in ("sal-v7", "sal-v8"):
            _activate(monkeypatch, version)
            bands[version] = _forward_context(payload, provenance="truncated").band
        assert bands["sal-v8"] == bands["sal-v7"] != "federal", payload


def test_the_forward_reading_admits_a_truncated_payload_on_a_forward_cell_only() -> None:
    """`sg_counsel_of_record_on_forward_cut` reads a `truncated` payload on a
    forward cell and is caption-v4's fact on every other mode; a `blind` payload,
    a replay provenance, is never read."""
    title = "Michael Smith, Warden"

    def forward_cut(payload: dict[str, object], provenance: str, mode: str) -> bool:
        return caption.sg_counsel_of_record_on_forward_cut(
            payload, caption_text=title, cut=_CUT, provenance=provenance, mode=mode
        )

    for provenance in ("as-stored", "dated", "truncated"):
        assert forward_cut(_warden_payload(), provenance, "forward"), provenance
    assert not forward_cut(_warden_payload(), "blind", "forward")
    for provenance in ("as-stored", "dated", "truncated", "blind"):
        at_cut = caption.sg_counsel_of_record_at_cut(
            _warden_payload(), caption_text=title, cut=_CUT, provenance=provenance
        )
        assert forward_cut(_warden_payload(), provenance, "replay") is at_cut, provenance
    undated = {key: value for key, value in _warden_payload().items() if key != "DocketedDate"}
    assert not forward_cut(undated, "truncated", "forward")


def test_sal_v8_reads_every_stored_row_as_sal_v7() -> None:
    """caption-v5 is caption-v4 on a stored row, so the live pass, the statpack's
    bands and every census read sal-v8 exactly as sal-v7: the band, the ladder
    and the carve-in agree with the office for the captioned petitioner and
    without it."""
    v7, v8 = scorer("sal-v7"), scorer("sal-v8")
    floor = load_salience_config(Path("config")).floor
    for counsel in (
        [],
        [_sg_for_petitioner("Baltazar, Warden, et al.")],
        [_sg_for_petitioner("Baltazar, Warden, et al.", of_record=False)],
        [_sg_for_petitioner("United States")],
    ):
        for distribution_count in (None, 1, 3):
            row = _v5_row(
                distribution_count=distribution_count,
                petitioner_title="Juan Baltazar, Warden, et al.",
                counsel=counsel,
            )
            assert caption.petitioner_class_v5(row) == caption.petitioner_class_v4(row)
            assert v8.band(row) == v7.band(row)
            assert v8.reachable_bands(row) == v7.reachable_bands(row)
            assert v8.carve_out(row, v8.score(row), floor) == v7.carve_out(
                row, v7.score(row), floor
            )


def test_the_projection_carries_both_readings_and_refuses_the_forward_one_alone() -> None:
    """A cut row carries the caption-v5 reading beside caption-v4's: it takes the
    caption-v4 value when not given, the reading every replay cell makes, and the
    forward reading without the caption-v4 fact is refused."""
    base = corpus.CorpusRow(case_id="scotus/100", court="scotus", docket_number="25-100")
    defaulted = asof.project_row(
        base,
        _warden_payload(),
        cutoff=_CUT,
        provenance="truncated",
        sg_counsel_of_record_for_petitioner=False,
    )
    assert isinstance(defaulted.row, caption.CutRow)
    assert defaulted.row.sg_counsel_of_record_forward is False
    forward = asof.project_row(
        base,
        _warden_payload(),
        cutoff=_CUT,
        provenance="truncated",
        sg_counsel_of_record_for_petitioner=False,
        sg_counsel_of_record_forward=True,
    )
    assert isinstance(forward.row, caption.CutRow)
    assert caption.petitioner_class_v4(forward.row) != "federal"
    assert caption.petitioner_class_v5(forward.row) == "federal"
    with pytest.raises(ValueError, match="caption-v4 fact"):
        asof.project_row(
            base,
            _warden_payload(),
            cutoff=_CUT,
            provenance="truncated",
            sg_counsel_of_record_forward=True,
        )
    with pytest.raises(ValueError, match="must include the caption-v4 fact"):
        asof.project_row(
            base,
            _warden_payload(),
            cutoff=_CUT,
            provenance="dated",
            sg_counsel_of_record_for_petitioner=True,
            sg_counsel_of_record_forward=False,
        )


# --- caption-v6: the office as the petitioner side's only counsel of record -------


def _moniz_payload(**overrides: object) -> dict[str, object]:
    """A live-shaped petition the office files for officers captioned under personal
    names, its counsel entry listed under the parties' role below."""
    return {
        **_warden_payload(sg=False),
        "PetitionerTitle": "Antone Moniz, et al., Petitioners",
        "Petitioner": [
            {
                "PartyName": "Federal Respondents",
                "Attorney": "D. John Sauer",
                "IsCounselofRecord": True,
            }
        ],
        **overrides,
    }


def _office_entry(party: str, *, of_record: bool = True) -> dict[str, object]:
    return {"PartyName": party, "Attorney": "D. John Sauer", "IsCounselofRecord": of_record}


_PRIVATE_OF_RECORD: dict[str, object] = {
    "PartyName": "Antone Moniz",
    "Attorney": "Jane Private",
    "IsCounselofRecord": True,
}


def test_sal_v9_bands_and_carves_an_office_petition_under_a_generic_party_label() -> None:
    """The office as the petitioner side's only counsel of record, its entry under
    a party label the caption does not carry, moves the band, the carve-in and the
    ladder to `federal` under sal-v9, where sal-v8 reads the caption's `private`."""
    v8, v9 = scorer("sal-v8"), scorer("sal-v9")
    floor = load_salience_config(Path("config")).floor
    row = _v5_row(
        distribution_count=None,
        petitioner_title="Antone Moniz, et al.",
        counsel=[_sg_for_petitioner("Federal Respondents")],
    )
    assert caption.petitioner_class_v5(row) == "private"
    assert caption.petitioner_class_v6(row) == "federal"
    assert v8.band(row) != "federal"
    assert v9.band(row) == "federal"
    assert v9.reachable_bands(row) == ("federal",)
    assert v9.carve_out(row, v9.score(row), floor)
    assert not v8.carve_out(row, v8.score(row), floor)
    assert v9.score(row) == v8.score(row)
    # The check precedes the sub-national officer fallback, as caption-v4's does.
    warden = _v5_row(
        distribution_count=1,
        petitioner_title="Juan Baltazar, Warden, et al.",
        counsel=[_sg_for_petitioner("Federal Parties")],
    )
    assert v8.band(warden) == "state"
    assert v9.band(warden) == "federal"


def test_sal_v9_reads_every_other_stored_row_as_sal_v8() -> None:
    """caption-v6 adds one shape. A private petitioner's own counsel of record
    beside the office (the supporting amicus and the consolidation), the office not
    of record, a block whose only entry is the bare sovereign's, an entry with no
    party, the office on the respondent side, and an undated docket all read as
    under caption-v5; so does every row caption-v5 already reads federal."""
    v8, v9 = scorer("sal-v8"), scorer("sal-v9")
    floor = load_salience_config(Path("config")).floor
    private = corpus.CounselEntry(
        party="Antone Moniz",
        attorney="Jane Private",
        role=corpus.CounselRole.petitioner,
        counsel_of_record=True,
    )
    respondent = corpus.CounselEntry(
        party="Federal Respondents",
        attorney="D. John Sauer",
        role=corpus.CounselRole.respondent,
        counsel_of_record=True,
    )
    for counsel in (
        [],
        [private],
        [private, _sg_for_petitioner("United States")],
        [private, _sg_for_petitioner("Department of Homeland Security, et al.")],
        [_sg_for_petitioner("Federal Respondents", of_record=False)],
        [_sg_for_petitioner("United States")],
        [_sg_for_petitioner("United States of America")],
        [_sg_for_petitioner("The United States")],
        [_sg_for_petitioner("United States as amicus curiae")],
        [_sg_for_petitioner("United States (amicus curiae)")],
        [_sg_for_petitioner("")],
        [respondent],
        [_sg_for_petitioner("Moniz, et al.")],  # caption-v4's own match
    ):
        row = _v5_row(
            distribution_count=1, petitioner_title="Antone Moniz, et al.", counsel=counsel
        )
        assert caption.petitioner_class_v6(row) == caption.petitioner_class_v5(row), counsel
        assert v9.band(row) == v8.band(row)
        assert v9.reachable_bands(row) == v8.reachable_bands(row)
        assert v9.carve_out(row, v9.score(row), floor) == v8.carve_out(row, v8.score(row), floor)
    undated = _v5_row(counsel=[_sg_for_petitioner("Federal Respondents")]).model_copy(
        update={"date_filed": None}
    )
    assert caption.petitioner_class_v6(undated) == "private"
    before_office = _v5_row(counsel=[_sg_for_petitioner("Federal Respondents")]).model_copy(
        update={"date_filed": date(2024, 9, 16)}
    )
    assert caption.petitioner_class_v6(before_office) == "private"


@pytest.mark.parametrize("provenance", ["as-stored", "dated", "truncated"])
def test_a_forward_office_petition_cell_bands_federal_under_sal_v9_only(
    monkeypatch: pytest.MonkeyPatch, provenance: Literal["as-stored", "dated", "truncated"]
) -> None:
    """A forward cell reads the office as its `Petitioner` block's only counsel of
    record on every provenance it is placed on: sal-v9 freezes `federal`, where
    sal-v8 freezes the caption's band."""
    _activate(monkeypatch, "sal-v8")
    assert _forward_context(_moniz_payload(), provenance=provenance).band != "federal"
    _activate(monkeypatch, "sal-v9")
    built = _forward_context(_moniz_payload(), provenance=provenance)
    assert built.band == "federal" and built.salience_version == "sal-v9"


def test_a_forward_cell_without_a_sole_office_block_is_unchanged_under_sal_v9(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The sole-counsel test fails, and the band is sal-v8's, where a private
    petitioner's counsel of record shares the block, the office is not of record,
    the only entry is the bare sovereign's, the docket predates the attorney's
    time in the office, or it carries no docketing date."""
    undated = {key: value for key, value in _moniz_payload().items() if key != "DocketedDate"}
    for payload in (
        _moniz_payload(Petitioner=[_PRIVATE_OF_RECORD, _office_entry("United States")]),
        _moniz_payload(Petitioner=[_PRIVATE_OF_RECORD, _office_entry("Federal Respondents")]),
        _moniz_payload(Petitioner=[_office_entry("Federal Respondents", of_record=False)]),
        _moniz_payload(Petitioner=[_office_entry("United States")]),
        _moniz_payload(DocketedDate="September 16, 2024"),
        undated,
    ):
        bands = {}
        for version in ("sal-v8", "sal-v9"):
            _activate(monkeypatch, version)
            bands[version] = _forward_context(payload, provenance="truncated").band
        assert bands["sal-v9"] == bands["sal-v8"] != "federal", payload


@pytest.mark.parametrize("provenance", ["dated", "truncated"])
def test_a_replay_cell_bands_under_sal_v9_as_under_sal_v8(
    monkeypatch: pytest.MonkeyPatch, provenance: Literal["dated", "truncated"]
) -> None:
    """The sole-counsel reading is a forward cell's: a replay cell freezes the
    same band under both versions, whether its provisioner passes the caption-v4
    fact in or it reads its own unredacted payload."""
    for payload in (_moniz_payload(), _warden_payload()):
        bands = {}
        own = {}
        for version in ("sal-v8", "sal-v9"):
            _activate(monkeypatch, version)
            bands[version] = _replay_context(payload, provenance=provenance).band
            own[version] = cell_context.build(
                "scotus/100", _CUT, payload, "replay", provenance=provenance, cutoff=_CUT
            ).band
        assert bands["sal-v9"] == bands["sal-v8"]
        assert own["sal-v9"] == own["sal-v8"]


def test_the_office_petition_reading_is_the_forward_fact_or_the_sole_office_block() -> None:
    """`sg_office_petition_on_forward_cut` is true wherever caption-v5's fact is,
    reads the sole-counsel block on a forward cell only, never reads a `blind`
    payload, and off a forward cell is caption-v4's fact."""

    def office_petition(payload: dict[str, object], provenance: str, mode: str) -> bool:
        return caption.sg_office_petition_on_forward_cut(
            payload,
            caption_text=str(payload["PetitionerTitle"]),
            cut=_CUT,
            provenance=provenance,
            mode=mode,
        )

    for provenance in ("as-stored", "dated", "truncated"):
        assert office_petition(_moniz_payload(), provenance, "forward"), provenance
        assert office_petition(_warden_payload(), provenance, "forward"), provenance
    assert not office_petition(_moniz_payload(), "blind", "forward")
    for payload in (_moniz_payload(), _warden_payload()):
        for provenance in ("as-stored", "dated", "truncated", "blind"):
            at_cut = caption.sg_counsel_of_record_at_cut(
                payload,
                caption_text=str(payload["PetitionerTitle"]),
                cut=_CUT,
                provenance=provenance,
            )
            assert office_petition(payload, provenance, "replay") is at_cut, provenance
    assert not office_petition(_moniz_payload(), "dated", "replay")
    late = _moniz_payload(DocketedDate="October 3, 2025")
    assert not office_petition(late, "truncated", "forward")


def test_the_projection_carries_the_caption_v6_reading_and_refuses_a_narrower_one() -> None:
    """A cut row carries caption-v6's reading beside the other two: it takes the
    forward reading's value when not given, and is refused without the caption-v4
    fact or narrower than the forward reading."""
    base = corpus.CorpusRow(case_id="scotus/100", court="scotus", docket_number="25-100")

    def project(
        *,
        sg_counsel_of_record_for_petitioner: bool | None = None,
        sg_counsel_of_record_forward: bool | None = None,
        sg_office_petition: bool | None = None,
    ) -> corpus.CorpusRow:
        return asof.project_row(
            base,
            _moniz_payload(),
            cutoff=_CUT,
            provenance="truncated",
            sg_counsel_of_record_for_petitioner=sg_counsel_of_record_for_petitioner,
            sg_counsel_of_record_forward=sg_counsel_of_record_forward,
            sg_office_petition=sg_office_petition,
        ).row

    defaulted = project(sg_counsel_of_record_for_petitioner=False)
    assert isinstance(defaulted, caption.CutRow) and defaulted.sg_office_petition is False
    follows_forward = project(
        sg_counsel_of_record_for_petitioner=False, sg_counsel_of_record_forward=True
    )
    assert isinstance(follows_forward, caption.CutRow) and follows_forward.sg_office_petition
    sole = project(sg_counsel_of_record_for_petitioner=False, sg_office_petition=True)
    assert caption.petitioner_class_v5(sole) != "federal"
    assert caption.petitioner_class_v6(sole) == "federal"
    with pytest.raises(ValueError, match="must include the forward counsel fact"):
        caption.CutRow(case_id="scotus/100", court="scotus", sg_counsel_of_record_forward=True)
    with pytest.raises(ValueError, match="caption-v6 reading needs the caption-v4 fact"):
        project(sg_office_petition=True)
    with pytest.raises(ValueError, match="must include the forward counsel fact"):
        project(
            sg_counsel_of_record_for_petitioner=True,
            sg_counsel_of_record_forward=True,
            sg_office_petition=False,
        )
