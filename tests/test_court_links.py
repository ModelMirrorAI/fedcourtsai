"""Document links lent to the Supreme Court dockets whose own JSON names none.

Nothing reaches the Court or CourtListener here: both clients are the real
ones over an ``httpx.MockTransport``. The properties that matter are that a
loan only ever fills an absence, that no lent link leaves the Court's host,
that the back-fill's link-source mode walks its own class and drains it, and
that a link source that did not answer costs a case nothing.
"""

from __future__ import annotations

import json
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from datetime import date
from pathlib import Path
from typing import Any

import httpx
import pytest
from typer.testing import CliRunner

from fedcourtsai import corpus, supremecourt
from fedcourtsai.cli import app
from fedcourtsai.config import HistoricalConfig
from fedcourtsai.courtlistener.client import CourtListenerClient
from fedcourtsai.courtlistener.ratelimit import RateBudgetExceeded, default_rate_limiter
from fedcourtsai.handoff import HandoffRefused, read_handoff, write_handoff
from fedcourtsai.pipeline.court_links import (
    MAX_LINK_LABEL,
    UNSETTLED_KEY,
    BookDocument,
    BookLinks,
    CourtListenerLinks,
    LinkBook,
    LinkLendingClient,
    LinkSource,
    LinkSourceUnavailable,
    RecordingLinks,
    court_document_url,
    filed_under,
    lend_links,
    unsettled,
)
from fedcourtsai.pipeline.document_backfill import (
    LinkSourceClass,
    backfill_documents,
    document_gaps,
)
from fedcourtsai.pipeline.document_backfill_split import (
    apply_backfill_plan,
    backfill_worklist,
    plan_backfill_worklist,
)
from fedcourtsai.pipeline.documents import KIND_PETITION
from tests.test_document_backfill import (
    _CHAR_CAP,
    _PETITION_TEXT,
    _pdf,
    _Requests,
    _row,
    _seeded,
)

runner = CliRunner()

_TODAY = date(2026, 12, 20)
_CUTOFF = date(2026, 12, 19)
_CLASS = LinkSourceClass(terms=frozenset({18}), readmit_before=_CUTOFF)
_PDF_HTTP = "http://www.supremecourt.gov/DocketPDF/18/18-820/1/pet.pdf"
_PDF = "https://www.supremecourt.gov/DocketPDF/18/18-820/1/pet.pdf"
_API = "https://www.courtlistener.com/api/rest/v4/"


def _court_petition(**extra: Any) -> dict[str, Any]:
    """The Court's own entry for a petition below the link window: no ``Links``."""
    return {
        "Date": "Dec 20 2018",
        "Text": "Petition for a writ of certiorari filed. (Response due January 28, 2019)",
        **extra,
    }


def _upstream_petition(url: str = _PDF_HTTP, **extra: Any) -> dict[str, Any]:
    """CourtListener's entry for the same filing, with its documents."""
    return {
        "id": 10,
        "date_filed": "2018-12-20",
        "sequence_number": "2018-12-20.001",
        "description": "Petition for a writ of certiorari filed. (Response due January 28, 2019)",
        "scotus_documents": [
            {"description": "Proof of Service", "attachment_number": 3, "url": url + ".pos"},
            {"description": "Petition", "attachment_number": 1, "url": url},
        ],
        **extra,
    }


# --- The loan -----------------------------------------------------------------


def test_a_loan_writes_the_courts_own_link_shape_onto_the_matching_entry() -> None:
    payload = {"CaseNumber": "18-820", "ProceedingsandOrder": [_court_petition()]}

    lent = lend_links(payload, [_upstream_petition()])

    assert lent.entries_lent == 1 and lent.unmatched == 0
    assert lent.payload["ProceedingsandOrder"][0]["Links"] == [
        {"Description": "Petition", "DocumentUrl": _PDF},
        {"Description": "Proof of Service", "DocumentUrl": _PDF + ".pos"},
    ]
    # The input is the Court's payload as served, and stays that way.
    assert "Links" not in payload["ProceedingsandOrder"][0]
    assert lent.payload["CaseNumber"] == "18-820"


def test_an_entry_the_court_links_is_left_as_served() -> None:
    own = [{"Description": "Petition", "DocumentUrl": "https://www.supremecourt.gov/own.pdf"}]
    payload = {"ProceedingsandOrder": [_court_petition(Links=own)]}

    lent = lend_links(payload, [_upstream_petition()])

    assert lent.entries_lent == 0
    assert lent.payload["ProceedingsandOrder"][0]["Links"] == own
    # The upstream entry had a document and nowhere to lend it.
    assert lent.unmatched == 1


def test_entries_pair_on_date_and_text_with_spacing_and_entities_folded() -> None:
    court = {"Date": "Mar 30 2018", "Text": "Brief of Smith & Jones filed.  (Distributed)"}
    upstream = {
        "id": 1,
        "date_filed": "2018-03-30",
        "description": "Brief of Smith &amp; Jones filed. (Distributed)",
        "scotus_documents": [{"description": "Main Document", "url": _PDF}],
    }
    other_day = {**upstream, "id": 2, "date_filed": "2018-03-31"}

    lent = lend_links({"ProceedingsandOrder": [court]}, [other_day, upstream])

    assert lent.entries_lent == 1 and lent.unmatched == 1
    assert lent.payload["ProceedingsandOrder"][0]["Links"][0]["DocumentUrl"] == _PDF


def test_an_entry_repeated_on_one_day_pairs_in_docket_order() -> None:
    court = {"Date": "Mar 30 2018", "Text": "Brief amicus curiae filed."}
    first = {
        "id": 5,
        "sequence_number": "2018-03-30.001",
        "date_filed": "2018-03-30",
        "description": "Brief amicus curiae filed.",
        "scotus_documents": [{"description": "Main Document", "url": _PDF + ".a"}],
    }
    second = {**first, "id": 6, "sequence_number": "2018-03-30.002"}
    second["scotus_documents"] = [{"description": "Main Document", "url": _PDF + ".b"}]

    lent = lend_links({"ProceedingsandOrder": [court, dict(court)]}, [second, first])

    urls = [e["Links"][0]["DocumentUrl"] for e in lent.payload["ProceedingsandOrder"]]
    assert urls == [_PDF + ".a", _PDF + ".b"]


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (_PDF_HTTP, _PDF),
        (_PDF, _PDF),
        ("http://www.supremecourt.gov:8080/x.pdf", None),
        ("https://storage.courtlistener.com/recap/x.pdf", None),
        ("http://supremecourt.gov.example/x.pdf", None),
        ("ftp://www.supremecourt.gov/x.pdf", None),
        ("http://[bad/x.pdf", None),
        ("http://www.supremecourt.gov:abc/x.pdf", None),
        ("", None),
        (None, None),
    ],
)
def test_only_an_address_on_the_courts_host_is_lendable(raw: object, expected: str | None) -> None:
    assert court_document_url(raw) == expected


def test_a_document_off_the_courts_host_lends_nothing() -> None:
    upstream = _upstream_petition()
    upstream["scotus_documents"] = [
        {"description": "Petition", "url": "https://storage.courtlistener.com/recap/pet.pdf"}
    ]

    lent = lend_links({"ProceedingsandOrder": [_court_petition()]}, [upstream])

    assert lent.entries_lent == 0 and lent.unmatched == 0
    assert "Links" not in lent.payload["ProceedingsandOrder"][0]


def test_a_link_is_lent_only_from_the_dockets_own_folder() -> None:
    """The link source may say where a filing is, never which docket's filing it is."""
    assert filed_under(_PDF, "18-820")
    assert not filed_under(_PDF, "18-82")
    assert not filed_under(_PDF, "18-8200")
    assert not filed_under("https://www.supremecourt.gov/opinions/18-820.pdf", "18-820")
    assert filed_under("https://www.supremecourt.gov/DocketPDF/26/26A758/9/a.pdf", "26A758")
    assert not filed_under(_PDF, "18-820/../18-821")
    upstream = _upstream_petition("http://www.supremecourt.gov/DocketPDF/18/18-999/1/pet.pdf")
    payload = {"ProceedingsandOrder": [_court_petition()]}

    assert lend_links(payload, [upstream], docket="18-820").entries_lent == 0
    assert lend_links(payload, [upstream], docket="18-999").entries_lent == 1


@pytest.mark.parametrize(
    "url",
    [
        "https://www.supremecourt.gov/DocketPDF/18/18-820/../18-821/1/pet.pdf",
        "https://www.supremecourt.gov/DocketPDF/18/18-820/../../../opinions/x.pdf",
        "https://www.supremecourt.gov/DocketPDF/18/18-820/./1/pet.pdf",
        "https://www.supremecourt.gov/DocketPDF/18/18-820/%2e%2e/18-821/1/pet.pdf",
        "https://www.supremecourt.gov/DocketPDF/18/18-820/..%2F18-821/1/pet.pdf",
        "https://www.supremecourt.gov/DocketPDF/18/18-820/..%5c18-821/1/pet.pdf",
        "https://www.supremecourt.gov/DocketPDF/18/18-820/1\\..\\pet.pdf",
        "https://www.supremecourt.gov/DocketPDF/18/18-820/1/pet.pdf?next=/opinions/x.pdf",
        "https://www.supremecourt.gov/DocketPDF/18/18-820/1/pet.pdf#frag",
    ],
)
def test_an_address_that_could_resolve_outside_its_folder_is_not_an_address(url: str) -> None:
    """A client normalizes dot segments, so the folder check reads a plain path or nothing."""
    assert court_document_url(url) is None
    assert not filed_under(url, "18-820")
    upstream = _upstream_petition(url)
    lent = lend_links({"ProceedingsandOrder": [_court_petition()]}, [upstream], docket="18-820")
    assert lent.entries_lent == 0 and lent.withheld >= 1 and lent.unsettled
    with pytest.raises(ValueError):
        BookDocument(description="Petition", url=url)


def test_an_encoded_space_in_a_file_name_is_still_a_plain_path() -> None:
    url = "https://www.supremecourt.gov/DocketPDF/18/18-820/1/Petition%20for%20Writ.pdf"
    assert court_document_url(url) == url and filed_under(url, "18-820")


def test_a_loan_that_places_every_upstream_document_leaves_the_payload_unmarked() -> None:
    lent = lend_links(
        {"ProceedingsandOrder": [_court_petition()]}, [_upstream_petition(_PDF)], docket="18-820"
    )
    assert lent.entries_lent == 1 and not lent.unsettled
    assert UNSETTLED_KEY not in lent.payload and not unsettled(lent.payload)


def test_an_upstream_document_the_loan_could_not_place_marks_the_payload() -> None:
    """Unpaired or withheld, the document exists upstream: the docket is no floor."""
    unpaired = {**_upstream_petition(_PDF), "description": "Petition for a writ, as CL words it"}
    lent = lend_links({"ProceedingsandOrder": [_court_petition()]}, [unpaired], docket="18-820")
    assert lent.unmatched == 1 and unsettled(lent.payload)
    assert not unsettled(None) and not unsettled({"ProceedingsandOrder": []})


def test_documents_in_a_shape_the_reader_does_not_know_lend_nothing() -> None:
    odd = {**_upstream_petition(_PDF), "scotus_documents": {"description": "Petition"}}
    lent = lend_links({"ProceedingsandOrder": [_court_petition()]}, [odd], docket="18-820")
    assert lent.entries_lent == 0 and not lent.unsettled


def test_a_label_longer_than_any_the_clerk_writes_lends_nothing() -> None:
    upstream = _upstream_petition()
    upstream["scotus_documents"] = [{"description": "P" * (MAX_LINK_LABEL + 1), "url": _PDF}]

    assert lend_links({"ProceedingsandOrder": [_court_petition()]}, [upstream]).entries_lent == 0


# --- The CourtListener source ---------------------------------------------------


def _upstream_client(
    rows: list[dict[str, Any]],
    entries: Mapping[int, list[list[dict[str, Any]]]],
    seen: list[str] | None = None,
    *,
    limiter: Any = None,
) -> CourtListenerClient:
    """The real client over a mock API: docket rows by number, entry pages by docket id."""

    def handle(request: httpx.Request) -> httpx.Response:
        if seen is not None:
            seen.append(str(request.url))
        params = dict(request.url.params)
        if request.url.path.endswith("/dockets/"):
            assert params["court"] == "scotus"
            return httpx.Response(200, json={"next": None, "results": rows})
        assert request.url.path.endswith("/scotus-docket-entries/")
        docket = int(params["docket"])
        pages = entries.get(docket, [[]])
        index = int(params.get("cursor", "0"))
        nxt = (
            f"{_API}scotus-docket-entries/?cursor={index + 1}&docket={docket}"
            if index + 1 < len(pages)
            else None
        )
        return httpx.Response(200, json={"next": nxt, "results": pages[index]})

    client = CourtListenerClient(
        rate_limiter=limiter or default_rate_limiter(10_000, 10_000, 10_000)
    )
    client._client = httpx.Client(base_url=_API, transport=httpx.MockTransport(handle))
    return client


def test_the_source_pools_the_entries_of_every_row_filed_under_the_number() -> None:
    rows = [
        {"id": 1, "docket_number": "18-820"},
        {"id": 2, "docket_number": "18-820"},
        # Not this docket: an exact filter upstream, checked here all the same.
        {"id": 3, "docket_number": "18-8200"},
    ]
    seen: list[str] = []
    source = CourtListenerLinks(
        _upstream_client(rows, {2: [[{"id": 10}], [{"id": 11}]]}, seen), max_entry_pages=5
    )

    found = source.entries("18-820")

    assert [entry["id"] for entry in found] == [10, 11]
    # One read of the rows, one page for the empty row, two for the other.
    assert source.requests == 4 == len(seen)
    assert not any("docket=3" in url for url in seen)


def test_a_docket_longer_than_the_page_cap_is_unavailable_not_part_lent() -> None:
    rows = [{"id": 2, "docket_number": "18-820"}]
    source = CourtListenerLinks(
        _upstream_client(rows, {2: [[{"id": 1}], [{"id": 2}], [{"id": 3}]]}), max_entry_pages=2
    )

    with pytest.raises(LinkSourceUnavailable, match="more than 2 pages"):
        source.entries("18-820")


def test_a_spent_request_budget_fails_every_later_docket_without_a_request() -> None:
    class _Spent:
        def acquire(self) -> None:
            raise RateBudgetExceeded("the day's share is spent")

    seen: list[str] = []
    source = CourtListenerLinks(_upstream_client([], {}, seen, limiter=_Spent()), max_entry_pages=2)

    with pytest.raises(LinkSourceUnavailable, match="budget"):
        source.entries("18-820")
    with pytest.raises(LinkSourceUnavailable, match="budget"):
        source.entries("18-821")
    assert source.exhausted and not seen


@pytest.mark.parametrize(
    "rows",
    [
        [],
        [{"id": 3, "docket_number": "No. 18-820"}],
        [{"id": 1, "docket_number": "18-820"}],
    ],
    ids=["no row", "no row under this number", "a row holding no entry"],
)
def test_an_answer_holding_no_entry_is_not_one_a_floor_may_rest_on(
    rows: list[dict[str, Any]],
) -> None:
    """An upstream gap or a changed number format must read as silence, not as a floor."""
    source = CourtListenerLinks(_upstream_client(rows, {}), max_entry_pages=2)

    with pytest.raises(LinkSourceUnavailable, match="holds no entry"):
        source.entries("18-820")


@pytest.mark.parametrize("body", [[], {"results": None}, {"results": "x"}])
def test_a_listing_in_an_unknown_shape_is_unavailable(body: object) -> None:
    client = CourtListenerClient(rate_limiter=default_rate_limiter(10_000, 10_000, 10_000))
    client._client = httpx.Client(
        base_url=_API, transport=httpx.MockTransport(lambda _r: httpx.Response(200, json=body))
    )

    with pytest.raises(LinkSourceUnavailable):
        CourtListenerLinks(client, max_entry_pages=2).entries("18-820")


def test_an_entries_page_without_a_results_list_is_refused() -> None:
    client = CourtListenerClient(rate_limiter=default_rate_limiter(10_000, 10_000, 10_000))
    client._client = httpx.Client(
        base_url=_API,
        transport=httpx.MockTransport(lambda _r: httpx.Response(200, json={"results": None})),
    )

    with pytest.raises(ValueError, match="no results list"):
        client.scotus_docket_entries(7, max_pages=3)


def test_the_scotus_entries_read_refuses_a_next_link_for_another_docket() -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={"next": f"{_API}scotus-docket-entries/?cursor=1&docket=8", "results": []},
        )

    client = CourtListenerClient(rate_limiter=default_rate_limiter(10_000, 10_000, 10_000))
    client._client = httpx.Client(base_url=_API, transport=httpx.MockTransport(handle))

    with pytest.raises(ValueError, match="asks another question"):
        client.scotus_docket_entries(7, max_pages=3)


# --- The lending client and the back-fill's link-source mode -------------------------


class _Source:
    """A link source answering from a dict, counting what it was asked."""

    def __init__(self, by_number: Mapping[str, list[dict[str, Any]]], *, fail: bool = False):
        self._by_number = by_number
        self._fail = fail
        self.asked: list[str] = []

    def entries(self, docket_number: str) -> list[Mapping[str, Any]]:
        self.asked.append(docket_number)
        if self._fail:
            raise LinkSourceUnavailable("upstream did not answer")
        return list(self._by_number.get(docket_number, []))


def _lending(
    source: LinkSource,
    dockets: dict[str, dict[str, Any]],
    *,
    pdfs: dict[str, bytes] | None = None,
    log: _Requests | None = None,
    terms: tuple[int, ...] = (18,),
) -> LinkLendingClient:
    served = pdfs or {}

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if log is not None:
            log.urls.append(url)
        if url.endswith(".json"):
            slug = request.url.path.rsplit("/", 1)[-1].removesuffix(".json")
            return (
                httpx.Response(200, json=dockets[slug]) if slug in dockets else httpx.Response(404)
            )
        return httpx.Response(200, content=served[url]) if url in served else httpx.Response(404)

    inner = httpx.Client(
        transport=httpx.MockTransport(handler),
        headers={"User-Agent": supremecourt.BROWSER_USER_AGENT},
    )
    return LinkLendingClient(
        source, terms=terms, throttle_seconds=1.0, client=inner, sleep=lambda _s: None
    )


def _floored_row(case_id: str, number: str, *, probed: date) -> corpus.CorpusRow:
    """A selected row the plain back-fill already read at a floor."""
    return _row(
        case_id,
        number,
        last_live_polled=date(2026, 9, 1),
        document_floor_probed_at=probed,
    )


def test_the_client_asks_the_source_only_for_its_terms_and_only_where_a_link_is_missing() -> None:
    linked = {"ProceedingsandOrder": [_court_petition(Links=[{"DocumentUrl": _PDF}])]}
    bare = {"ProceedingsandOrder": [_court_petition()]}
    source = _Source({"18-820": [_upstream_petition()]})
    with _lending(source, {"18-820": bare, "18-821": linked, "25-100": bare}) as client:
        lent = client.get_docket(18, 820)
        assert client.get_docket(18, 821) == linked
        assert client.get_docket(25, 100) == bare
        assert client.get_docket(18, 999) is None

    assert lent is not None and lent["ProceedingsandOrder"][0]["Links"][0]["DocumentUrl"] == _PDF
    assert source.asked == ["18-820"]
    assert (client.tally.dockets_asked, client.tally.dockets_lent, client.tally.entries_lent) == (
        1,
        1,
        1,
    )


def test_the_mode_takes_back_an_old_floor_and_recovers_it_from_the_courts_host(
    tmp_path: Path,
) -> None:
    """The whole route: a row floored on the Court's JSON, recovered through a loan.

    The PDF is requested at the Court's HTTPS address and nowhere else, which is
    the property the loan must not weaken.
    """
    rows = [_floored_row("scotus/1", "18-820", probed=date(2026, 9, 18))]
    log = _Requests()
    source = _Source({"18-820": [_upstream_petition()]})
    with (
        _seeded(tmp_path / "corpus", rows) as conn,
        _lending(
            source,
            {"18-820": {"ProceedingsandOrder": [_court_petition()]}},
            pdfs={_PDF: _pdf(_PETITION_TEXT)},
            log=log,
        ) as client,
    ):
        # The plain mode holds the row out: its floor stands.
        assert document_gaps(conn).standing_floors == 1
        result = backfill_documents(
            conn,
            client=client,
            apply=True,
            char_cap=_CHAR_CAP,
            today=_TODAY,
            max_cases=5,
            link_class=_CLASS,
        )
        stored = {d.kind: d.url for d in corpus.documents_for_case(conn, "scotus/1")}

    assert result.recovered == 1 and result.candidates == 1
    assert stored[KIND_PETITION] == _PDF
    assert log.pdfs() == [_PDF]
    assert all(url.startswith("https://www.supremecourt.gov/") for url in log.urls)


def test_the_modes_class_is_its_terms_alone(tmp_path: Path) -> None:
    rows = [
        _floored_row("scotus/1", "18-820", probed=date(2026, 9, 18)),
        # Another Term's gap is the plain mode's, floored or fresh.
        _floored_row("scotus/2", "25-100", probed=date(2026, 9, 18)),
        _row("scotus/3", "25-101"),
    ]
    with _seeded(tmp_path / "corpus", rows) as conn:
        scan = document_gaps(conn, link_class=_CLASS)

    assert [gap.case_id for gap in scan.gaps] == ["scotus/1"]
    assert scan.standing_floors == 0


def test_a_floor_the_mode_reads_is_stamped_and_not_taken_back_again(tmp_path: Path) -> None:
    """What makes the class drain: the mode's own floors stand against it."""
    rows = [_floored_row("scotus/1", "18-820", probed=date(2026, 9, 18))]
    source = _Source({})
    with (
        _seeded(tmp_path / "corpus", rows) as conn,
        _lending(source, {"18-820": {"ProceedingsandOrder": [_court_petition()]}}) as client,
    ):
        first = backfill_documents(
            conn,
            client=client,
            apply=True,
            char_cap=_CHAR_CAP,
            today=_TODAY,
            max_cases=5,
            link_class=_CLASS,
        )
        again = document_gaps(conn, link_class=_CLASS)
        stamped = corpus.get_row(conn, "scotus/1")

    assert first.no_link == 1 and first.floors_stamped == 1
    assert stamped is not None and stamped.document_floor_probed_at == _TODAY
    assert not again.gaps and again.standing_floors == 1
    assert source.asked == ["18-820"]


def test_a_source_that_did_not_answer_is_a_docket_loss_and_stamps_nothing(
    tmp_path: Path,
) -> None:
    rows = [_floored_row("scotus/1", "18-820", probed=date(2026, 9, 18))]
    with (
        _seeded(tmp_path / "corpus", rows) as conn,
        _lending(
            _Source({}, fail=True), {"18-820": {"ProceedingsandOrder": [_court_petition()]}}
        ) as client,
    ):
        result = backfill_documents(
            conn,
            client=client,
            apply=True,
            char_cap=_CHAR_CAP,
            today=_TODAY,
            max_cases=5,
            link_class=_CLASS,
        )
        row = corpus.get_row(conn, "scotus/1")
        still = document_gaps(conn, link_class=_CLASS)

    assert result.docket_errors == 1 and result.floors_stamped == 0
    assert row is not None and row.document_floor_probed_at == date(2026, 9, 18)
    assert [gap.case_id for gap in still.gaps] == ["scotus/1"]
    assert client.tally.unavailable == 1


def test_a_document_the_two_sources_disagree_on_is_a_loss_and_stamps_nothing(
    tmp_path: Path,
) -> None:
    """Upstream holds the petition under another wording: unplaced is not absent."""
    rows = [_floored_row("scotus/1", "18-820", probed=date(2026, 9, 18))]
    unpaired = _upstream_petition(description="Petition for a writ of certiorari filed.")
    with (
        _seeded(tmp_path / "corpus", rows) as conn,
        _lending(
            _Source({"18-820": [unpaired]}),
            {"18-820": {"ProceedingsandOrder": [_court_petition()]}},
        ) as client,
    ):
        result = backfill_documents(
            conn,
            client=client,
            apply=True,
            char_cap=_CHAR_CAP,
            today=_TODAY,
            max_cases=5,
            link_class=_CLASS,
        )
        still = document_gaps(conn, link_class=_CLASS)

    assert client.tally.unmatched == 1
    assert result.docket_errors == 1 and result.floors_stamped == 0 and result.no_link == 0
    assert [gap.case_id for gap in still.gaps] == ["scotus/1"]


def test_a_withheld_document_crosses_the_book_as_a_count(tmp_path: Path) -> None:
    """The parse learns a document was withheld without being handed its address."""
    elsewhere = "https://www.supremecourt.gov/DocketPDF/18/18-999/1/pet.pdf"
    upstream = {
        **_upstream_petition(),
        "scotus_documents": [{"description": "Petition", "attachment_number": 1, "url": elsewhere}],
    }
    recorder = RecordingLinks(_Source({"18-820": [upstream]}))
    recorder.entries("18-820")
    book = LinkBook.model_validate_json(recorder.book().model_dump_json())

    (entry,) = book.dockets["18-820"]
    assert entry.scotus_documents == [] and entry.withheld == 1
    lent = lend_links(
        {"ProceedingsandOrder": [_court_petition()]},
        BookLinks(book).entries("18-820"),
        docket="18-820",
    )
    assert lent.entries_lent == 0 and lent.withheld == 1 and unsettled(lent.payload)


def test_entries_the_book_cannot_record_cost_one_docket_not_the_run() -> None:
    crowded = {
        **_upstream_petition(),
        "scotus_documents": [
            {"description": "Petition", "attachment_number": n, "url": f"{_PDF}.{n}"}
            for n in range(501)
        ],
    }
    recorder = RecordingLinks(_Source({"18-820": [crowded], "18-821": [_upstream_petition()]}))

    with pytest.raises(LinkSourceUnavailable, match="unrecordable"):
        recorder.entries("18-820")
    book = recorder.book(unasked=["18-822"])

    assert book.unavailable == ["18-820", "18-822"] and "18-820" not in book.dockets


def test_a_link_source_apply_outside_the_split_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """One process would hold the token, parse the filings and write the corpus."""
    _mode_config(tmp_path, monkeypatch, cutoff="2000-01-01")

    result = runner.invoke(
        app, ["backfill-documents", "--link-source", "courtlistener", "--apply", "--max-cases", "1"]
    )

    assert result.exit_code == 2 and "runs through the split" in result.output


def test_the_split_carries_the_mode_from_the_projection_to_the_writer(tmp_path: Path) -> None:
    """The writer re-walks the class the worklist names, so a taken-back row is written."""
    rows = [_floored_row("scotus/1", "18-820", probed=date(2026, 9, 18))]
    with _seeded(tmp_path / "corpus", rows) as conn:
        worklist, _ = backfill_worklist(conn, bound=5, link_class=_CLASS)
        assert (worklist.link_source, worklist.link_terms) == ("courtlistener", [18])
        assert worklist.readmit_floors_probed_before == _CUTOFF
        assert worklist.link_class() == _CLASS
        with _lending(
            _Source({"18-820": [_upstream_petition()]}),
            {"18-820": {"ProceedingsandOrder": [_court_petition()]}},
            pdfs={_PDF: _pdf(_PETITION_TEXT)},
        ) as client:
            plan = plan_backfill_worklist(client, worklist, char_cap=_CHAR_CAP, today=_TODAY)
        result = apply_backfill_plan(conn, plan, worklist, char_cap=_CHAR_CAP, today=_TODAY)

    assert result.recovered == 1 and result.left_class == 0


def test_a_plain_worklist_names_no_link_class(tmp_path: Path) -> None:
    with _seeded(tmp_path / "corpus", [_row("scotus/3", "25-101")]) as conn:
        worklist, _ = backfill_worklist(conn, bound=5)

    assert worklist.link_source is None and worklist.link_class() is None
    with pytest.raises(ValueError, match="link-source worklist"):
        type(worklist).model_validate({**worklist.model_dump(), "link_terms": [18]})


# --- Configuration and the command's refusals ------------------------------------------


def test_link_terms_must_sit_below_the_document_floor() -> None:
    HistoricalConfig.model_validate({"link_source": {"terms": [20, 17]}})
    with pytest.raises(ValueError, match="below document_floor_term"):
        HistoricalConfig.model_validate({"link_source": {"terms": [21]}})
    with pytest.raises(ValueError, match="distinct"):
        HistoricalConfig.model_validate({"link_source": {"terms": [18, 18]}})


def test_the_command_refuses_a_link_source_it_does_not_know(tmp_path: Path) -> None:
    result = runner.invoke(app, ["backfill-documents", "--link-source", "elsewhere"])

    assert result.exit_code != 0
    assert "--link-source takes `courtlistener`" in result.output


def test_the_parse_and_the_writer_take_the_mode_from_the_worklist(tmp_path: Path) -> None:
    parse = runner.invoke(
        app,
        [
            "backfill-documents",
            "--worklist",
            str(tmp_path / "w.json"),
            "--link-source",
            "courtlistener",
        ],
    )
    writer = runner.invoke(
        app,
        [
            "backfill-documents",
            "--from-plan",
            str(tmp_path / "p.json"),
            "--bind-worklist",
            str(tmp_path / "w.json"),
            "--apply",
            "--max-cases",
            "5",
            "--link-source",
            "courtlistener",
        ],
    )

    assert parse.exit_code == 2 and "off the worklist" in parse.output
    assert writer.exit_code == 2 and "off the worklist" in writer.output


def test_a_spent_budget_ends_the_loans_without_asking_the_court_again(tmp_path: Path) -> None:
    """Mid-slice: the first docket is lent, the rest are losses, and nothing is stamped."""

    class _Once(_Source):
        exhausted = False

        def entries(self, docket_number: str) -> list[Mapping[str, Any]]:
            if self.asked:
                self.exhausted = True
                raise LinkSourceUnavailable("request budget spent")
            return super().entries(docket_number)

    rows = [
        _floored_row("scotus/1", "18-820", probed=date(2026, 9, 18)),
        _floored_row("scotus/2", "18-821", probed=date(2026, 9, 18)),
        _floored_row("scotus/3", "18-822", probed=date(2026, 9, 18)),
    ]
    bare = {"ProceedingsandOrder": [_court_petition()]}
    log = _Requests()
    source = _Once({"18-820": [_upstream_petition()]})
    with (
        _seeded(tmp_path / "corpus", rows) as conn,
        _lending(source, {"18-820": bare, "18-821": bare, "18-822": bare}, log=log) as client,
    ):
        result = backfill_documents(
            conn,
            client=client,
            apply=False,
            char_cap=_CHAR_CAP,
            today=_TODAY,
            link_class=_CLASS,
        )

    assert list(result.selected) == ["scotus/1"]
    assert result.docket_errors == 2 and result.floors_stamped == 0
    # The third docket was never asked of the Court: the source was known spent.
    assert [url.rsplit("/", 1)[-1] for url in log.urls] == ["18-820.json", "18-821.json"]
    assert client.tally.unavailable == 2


# --- The link book: the read and the use in separate jobs -------------------------------


def _recorded(tmp_path: Path) -> LinkBook:
    """A book as the lend step writes it, read back as the parse reads it."""
    recorder = RecordingLinks(_Source({"18-820": [_upstream_petition()], "18-821": [{"id": 4}]}))
    recorder.entries("18-820")
    recorder.entries("18-821")
    failing = RecordingLinks(_Source({}, fail=True))
    with pytest.raises(LinkSourceUnavailable):
        failing.entries("18-822")
    assert failing.book().unavailable == ["18-822"]
    write_handoff(tmp_path / "book.json", recorder.book())
    return read_handoff(tmp_path / "book.json", LinkBook)


def test_the_book_carries_labels_and_court_addresses_and_nothing_else(tmp_path: Path) -> None:
    book = _recorded(tmp_path)

    # An answered docket with no lendable document is recorded as answered.
    assert book.dockets["18-821"] == []
    (entry,) = book.dockets["18-820"]
    assert [(d.description, d.url) for d in entry.scotus_documents] == [
        ("Petition", _PDF),
        ("Proof of Service", _PDF + ".pos"),
    ]
    assert set(entry.model_dump()) == {
        "id",
        "date_filed",
        "sequence_number",
        "description",
        "scotus_documents",
        "withheld",
    }


def test_the_parse_lends_from_the_book_with_no_link_source(tmp_path: Path) -> None:
    source = BookLinks(_recorded(tmp_path))
    bare = {"ProceedingsandOrder": [_court_petition()]}
    with _lending(source, {"18-820": bare, "18-821": bare, "18-823": bare}) as client:
        lent = client.get_docket(18, 820)
        # Answered, nothing to lend: the docket reads as served, at its floor.
        assert client.get_docket(18, 821) == bare
        # Never asked about: a loss, not a floor.
        with pytest.raises(LinkSourceUnavailable, match="not in the link book"):
            client.get_docket(18, 823)

    assert lent is not None and lent["ProceedingsandOrder"][0]["Links"][0] == {
        "Description": "Petition",
        "DocumentUrl": _PDF,
    }


@pytest.mark.parametrize(
    "url",
    [
        "https://storage.courtlistener.com/recap/pet.pdf",
        _PDF_HTTP,
        "https://supremecourt.gov.example/x",
    ],
)
def test_a_book_naming_an_address_off_the_courts_host_is_refused_on_read(
    tmp_path: Path, url: str
) -> None:
    book = _recorded(tmp_path).model_dump(mode="json")
    book["dockets"]["18-820"][0]["scotus_documents"][0]["url"] = url
    (tmp_path / "bad.json").write_text(json.dumps(book))

    with pytest.raises(HandoffRefused):
        read_handoff(tmp_path / "bad.json", LinkBook)


# --- The command, as a workflow would run the split -----------------------------------------


def _mode_config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, *, cutoff: str) -> None:
    config = tmp_path / "config"
    config.mkdir()
    (config / "tracking.yaml").write_text(
        "historical:\n"
        "  link_source:\n"
        "    terms: [18]\n"
        f"    readmit_floors_probed_before: {cutoff}\n"
    )
    monkeypatch.setenv("FEDCOURTS_CONFIG_ROOT", str(config))


def _patch_upstreams(monkeypatch: pytest.MonkeyPatch, asked: list[str]) -> None:
    """The Court and the link source behind the command, both mocked."""
    bare = {"ProceedingsandOrder": [_court_petition()]}

    def lending(source: Any, *, terms: Any, throttle_seconds: float) -> LinkLendingClient:
        return _lending(source, {"18-820": bare}, pdfs={_PDF: _pdf(_PETITION_TEXT)}, terms=terms)

    @contextmanager
    def upstream(_cfg: object) -> Iterator[_Source]:
        asked.append("built")
        yield _Source({"18-820": [_upstream_petition()]})

    monkeypatch.setattr("fedcourtsai.cli.LinkLendingClient", lending)
    monkeypatch.setattr("fedcourtsai.cli._courtlistener_links", upstream)


def test_the_cli_split_lends_in_its_own_step_and_parses_with_no_link_source(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _mode_config(tmp_path, monkeypatch, cutoff="2026-01-01")
    with _seeded(
        tmp_path / "corpus", [_floored_row("scotus/1", "18-820", probed=date(2025, 12, 1))]
    ):
        pass
    built: list[str] = []
    _patch_upstreams(monkeypatch, built)
    monkeypatch.setenv("FEDCOURTS_CORPUS_ROOT", str(tmp_path / "corpus"))
    worklist, book, plan = (tmp_path / name for name in ("w.json", "book.json", "plan.json"))
    command = ["backfill-documents"]

    emitted = runner.invoke(
        app,
        [
            *command,
            "--emit-worklist",
            str(worklist),
            "--max-cases",
            "3",
            "--link-source",
            "courtlistener",
        ],
    )
    assert emitted.exit_code == 0, emitted.output
    assert "worklist: 1 item(s)" in emitted.output and not built

    monkeypatch.setenv("FEDCOURTS_CORPUS_ROOT", str(tmp_path / "absent"))
    lent = runner.invoke(app, [*command, "--worklist", str(worklist), "--lend-out", str(book)])
    assert lent.exit_code == 0, lent.output
    assert "book holds 1 docket(s) answered, 0 unanswered" in lent.output
    assert built == ["built"]

    # The parse needs the book, and builds no link source of its own.
    bookless = runner.invoke(app, [*command, "--worklist", str(worklist)])
    assert bookless.exit_code == 2 and "--links goes with a link-source worklist" in bookless.output
    parsed = runner.invoke(
        app, [*command, "--worklist", str(worklist), "--links", str(book), "--plan-out", str(plan)]
    )
    assert parsed.exit_code == 0, parsed.output
    assert "fetched for 1; floors 0; docket losses 0" in parsed.output
    assert "link source: asked for 1 docket(s)" in parsed.output
    assert built == ["built"]

    monkeypatch.setenv("FEDCOURTS_CORPUS_ROOT", str(tmp_path / "corpus"))
    applied = runner.invoke(
        app,
        [
            *command,
            "--from-plan",
            str(plan),
            "--bind-worklist",
            str(worklist),
            "--apply",
            "--max-cases",
            "3",
        ],
    )
    assert applied.exit_code == 0, applied.output
    ledger = json.loads(applied.output.strip().splitlines()[-1])
    assert ledger["recovered"] == 1 and ledger["left_class"] == 0
    witness = runner.invoke(app, [*command, "--link-source", "courtlistener", "--max-cases", "0"])
    assert json.loads(witness.output.strip().splitlines()[-1])["candidates"] == ledger["remaining"]
    # The walk-only re-read lends from an empty book: the writer holds no token.
    assert witness.exit_code == 0 and built == ["built"]


def test_a_worklist_naming_another_class_than_the_configs_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _mode_config(tmp_path, monkeypatch, cutoff="2026-01-01")
    with _seeded(
        tmp_path / "corpus", [_floored_row("scotus/1", "18-820", probed=date(2025, 12, 1))]
    ) as conn:
        handed, _ = backfill_worklist(
            conn, bound=3, link_class=LinkSourceClass(frozenset({18}), date(2027, 1, 1))
        )
    write_handoff(tmp_path / "w.json", handed)
    _patch_upstreams(monkeypatch, [])

    result = runner.invoke(
        app,
        [
            "backfill-documents",
            "--worklist",
            str(tmp_path / "w.json"),
            "--lend-out",
            str(tmp_path / "b.json"),
        ],
    )

    assert result.exit_code == 1
    assert "are not `historical.link_source`'s" in result.output


def test_an_apply_before_the_cut_off_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A floor stamped before the cut-off would be taken back on the next walk."""
    _mode_config(tmp_path, monkeypatch, cutoff="2999-01-01")

    result = runner.invoke(
        app, ["backfill-documents", "--link-source", "courtlistener", "--apply", "--max-cases", "1"]
    )

    assert result.exit_code == 2 and "runs on or after 2999-01-01" in result.output


def test_a_worklist_written_without_the_mode_still_loads(tmp_path: Path) -> None:
    with _seeded(tmp_path / "corpus", [_row("scotus/3", "25-101")]) as conn:
        worklist, _ = backfill_worklist(conn, bound=5)
    plain = worklist.model_dump(mode="json")
    for key in ("link_source", "link_terms", "readmit_floors_probed_before"):
        del plain[key]

    assert type(worklist).model_validate(plain) == worklist
