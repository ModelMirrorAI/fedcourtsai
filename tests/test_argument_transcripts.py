"""The post-argument moment: the Court's transcript list, the pass that stores it, the mint."""

from __future__ import annotations

import json
import sqlite3
from datetime import date, timedelta
from pathlib import Path
from typing import Any, cast

import httpx

from fedcourtsai import corpus, supremecourt
from fedcourtsai.config import LiveConfig
from fedcourtsai.paths import CasePaths
from fedcourtsai.pipeline import live as live_module
from fedcourtsai.pipeline import moments
from fedcourtsai.pipeline.documents import (
    KIND_ARGUMENT_TRANSCRIPT,
    KIND_MERITS_BRIEF_PETITIONER,
    KIND_PETITION,
    clean_transcript_text,
    extract_transcript_text,
    text_cap_for_kind,
)
from fedcourtsai.pipeline.ingest import CorpusRow
from fedcourtsai.pipeline.outcome import (
    MERITS_EVENT_ID,
    Resolution,
    argued_merits_event_for,
    mint_moment_events,
)
from fedcourtsai.provision import CellRead, documents_for_moment, place_at_moment
from fedcourtsai.schemas import Disposition, Moment, PredictableEvent, Stage
from fedcourtsai.serialize import read_model
from fedcourtsai.store import forecastable_event_ids
from fedcourtsai.supremecourt import (
    TRANSCRIPT_LISTING_URL,
    ArgumentSitting,
    ArgumentTranscript,
    SupremeCourtClient,
    TranscriptListing,
    parse_argument_sittings,
    parse_transcript_listing,
)
from tests.test_documents import _pdf

_PAGE = TRANSCRIPT_LISTING_URL.format(term=2025)
_HOST = "https://www.supremecourt.gov/oral_arguments/argument_transcripts"


def _listing_row(docket: str, href: str, argued: str) -> str:
    return (
        "<tr><td><span><a href='"
        + href
        + "' Target='_blank'>"
        + docket
        + "</a></span>"
        + " <span>Doe v. Roe</span></td><td style='text-align: center;'>"
        + argued
        + "</td></tr>"
    )


def _listing(*rows: str, session: str = "April 20, 2026 - April 29, 2026") -> str:
    return (
        "<h4><a href='#cell'>Argument Session: "
        + session
        + "</a></h4>"
        + "<table><tr><th>Oral Argument</th><th>Date Argued</th></tr>"
        + "".join(rows)
        + "</table>"
    )


# --- the list ------------------------------------------------------------------


def test_the_listing_parse_keeps_term_form_dockets_on_the_courts_host() -> None:
    html = _listing(
        _listing_row("25-466", "../argument_transcripts/2025/25-466_ec8f.pdf", "04/20/26"),
        # An application argued on the interim docket has no merits stage.
        _listing_row("25A312", "../argument_transcripts/2025/25A312_a1b2.pdf", "01/21/26"),
        # A link off the Court's host is not this channel.
        _listing_row("25-197", "https://example.com/argument_transcripts/25-197.pdf", "04/20/26"),
        # A row whose date cannot be read is left out rather than guessed.
        _listing_row("25-406", "../argument_transcripts/2025/25-406_9ok0.pdf", "April 21"),
        # Reargued the same Term: the later row is the one the decision follows.
        _listing_row("24-109", "../argument_transcripts/2025/24-109_first.pdf", "10/15/25"),
        _listing_row("24-109", "../argument_transcripts/2025/24-109_again.pdf", "03/02/26"),
    )
    rows = parse_transcript_listing(html, page_url=_PAGE)
    assert rows == [
        ArgumentTranscript("25-466", f"{_HOST}/2025/25-466_ec8f.pdf", date(2026, 4, 20)),
        ArgumentTranscript("24-109", f"{_HOST}/2025/24-109_again.pdf", date(2026, 3, 2)),
    ]


def _client(served: dict[str, Any]) -> tuple[SupremeCourtClient, list[str]]:
    asked: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        asked.append(url)
        body = served.get(url)
        if body is None:
            return httpx.Response(404)
        if isinstance(body, Exception):
            raise body
        if isinstance(body, str):
            return httpx.Response(200, text=body)
        return httpx.Response(200, content=body)

    inner = httpx.Client(
        transport=httpx.MockTransport(handler),
        headers={"User-Agent": supremecourt.BROWSER_USER_AGENT},
    )
    return SupremeCourtClient(throttle_seconds=1.0, client=inner, sleep=lambda _s: None), asked


def test_the_client_reads_one_terms_list_or_none() -> None:
    html = _listing(_listing_row("25-466", "../argument_transcripts/2025/25-466.pdf", "04/20/26"))
    client, asked = _client({_PAGE: html})
    with client:
        assert client.get_transcript_listing(2025) == TranscriptListing(
            transcripts=[
                ArgumentTranscript("25-466", f"{_HOST}/2025/25-466.pdf", date(2026, 4, 20))
            ],
            sittings=[ArgumentSitting(2025, date(2026, 4, 20), date(2026, 4, 29))],
        )
        assert client.get_transcript_listing(2026) is None
    assert asked == [_PAGE, TRANSCRIPT_LISTING_URL.format(term=2026)]


def test_the_sittings_are_the_courts_own_headings() -> None:
    html = (
        _listing(session="February 08, 2024 - February 28, 2024")
        + _listing(session="October 02, 2023 - October 11, 2023")
        + _listing(session="October 02, 2023 - October 11, 2023")
        # Unreadable, or ending before it starts: left out.
        + _listing(session="Sometime, 2024 - April 25, 2024")
        + _listing(session="April 25, 2024 - April 15, 2024")
    )
    assert parse_argument_sittings(html, term=2023) == [
        ArgumentSitting(2023, date(2023, 10, 2), date(2023, 10, 11)),
        ArgumentSitting(2023, date(2024, 2, 8), date(2024, 2, 28)),
    ]
    sitting = ArgumentSitting(2023, date(2024, 2, 8), date(2024, 2, 28))
    assert sitting.holds(date(2024, 2, 8)) and sitting.holds(date(2024, 2, 28))
    assert not sitting.holds(date(2024, 3, 1))


# --- the text --------------------------------------------------------------------


def test_the_transcript_text_drops_its_furniture_and_word_index() -> None:
    raw = "\n".join(
        [
            "Official - Subject to Final Review",
            "1   ",
            "  CHIEF JUSTICE ROBERTS:   We will hear",
            "2",
            "argument first this morning.",
            "Heritage Reporting Corporation",
            "- - - - - - - - - -",
            "",
            "(Whereupon, at 11:16 a.m., the case",
            "was submitted.)",
            "84",
            "$4 [1] 30:9 abuse [1] 5:9",
        ]
    )
    assert clean_transcript_text(raw) == "\n".join(
        [
            "CHIEF JUSTICE ROBERTS: We will hear",
            "argument first this morning.",
            "(Whereupon, at 11:16 a.m., the case",
            "was submitted.)",
        ]
    )
    # Without the reporter's closing line nothing past it can be told from index.
    assert clean_transcript_text("JUSTICE KAGAN: Why?\n12\nabuse [1] 5:9") == (
        "JUSTICE KAGAN: Why?\nabuse [1] 5:9"
    )


def test_the_transcript_cut_is_made_after_the_clean() -> None:
    extracted = extract_transcript_text(_pdf("JUSTICE THOMAS: A question."), char_cap=1_000)
    assert (extracted.text, extracted.truncated) == ("JUSTICE THOMAS: A question.", False)
    cut = extract_transcript_text(_pdf("JUSTICE THOMAS: A question."), char_cap=10)
    assert (cut.text, cut.truncated) == ("JUSTICE THOMAS: A qu", True)


def test_a_transcript_keeps_twice_the_document_cap() -> None:
    # The rebuttal closes a transcript, so the head cut every other plain-cut
    # kind takes at the document cap would drop it from a long argument.
    assert text_cap_for_kind(KIND_ARGUMENT_TRANSCRIPT, 150_000) == 300_000
    assert text_cap_for_kind(KIND_PETITION, 150_000) == 150_000
    turn = "JUSTICE THOMAS: A question."
    assert len(turn) < 2 * 20 < 2 * len(turn)
    whole = extract_transcript_text(_pdf(turn), char_cap=20)
    assert (whole.text, whole.truncated) == (turn, False)


# --- the pass --------------------------------------------------------------------

_TODAY = date(2026, 10, 22)
_LIST_2026 = TRANSCRIPT_LISTING_URL.format(term=2026)
_LIST_2025 = TRANSCRIPT_LISTING_URL.format(term=2025)
# The older Terms the sittings back-fill asks for, newest first, while none is
# served: every one down to the floor, each counted unserved.
_OLDER_LISTS = [TRANSCRIPT_LISTING_URL.format(term=term) for term in range(2024, 2019, -1)]
_LIST_2024 = _OLDER_LISTS[0]


def _seed(db: Path, *numbers: str) -> dict[str, str]:
    rows = [
        corpus.CorpusRow(
            case_id=f"scotus/{9_000_000_000 + index}", court="scotus", docket_number=number
        )
        for index, number in enumerate(numbers, start=1)
    ]
    with corpus.connect(db) as conn:
        corpus.upsert_rows(conn, rows)
    return {row.docket_number or "": row.case_id for row in rows}


def _served() -> dict[str, Any]:
    return {
        _LIST_2026: _listing(
            _listing_row("25-170", "../argument_transcripts/2026/25-170.pdf", "10/05/26"),
            _listing_row("25-999", "../argument_transcripts/2026/25-999.pdf", "10/06/26"),
            session="October 05, 2026 - October 14, 2026",
        ),
        _LIST_2025: _listing(
            _listing_row("25-466", "../argument_transcripts/2025/25-466.pdf", "04/20/26"),
            _listing_row("24-624", "../argument_transcripts/2025/24-624.pdf", "10/15/25"),
        ),
        f"{_HOST}/2026/25-170.pdf": _pdf("JUSTICE ALITO: Counsel."),
        f"{_HOST}/2025/25-466.pdf": _pdf("JUSTICE KAGAN: Why?"),
        f"{_HOST}/2025/24-624.pdf": _pdf(""),
    }


def test_the_pass_stores_each_listed_transcript_once_and_latches_its_day(
    tmp_path: Path,
) -> None:
    db = corpus.corpus_db_path(tmp_path / "corpus")
    cases = _seed(db, "25-170", "25-466", "24-624")
    client, asked = _client(_served())
    with client:
        ledger = live_module.fetch_argument_transcripts(
            client, db, cap=2, char_cap=10_000, today=_TODAY
        )
    # Newest argument first, two under the cap, the third deferred; the docket
    # the corpus does not hold is counted and left.
    assert ledger == {
        "listed": 4,
        "sittings": 2,
        "unmatched": 1,
        "held": 0,
        "owed": 3,
        "stored": 2,
        "empty": 0,
        "unavailable": 0,
        "failed": 0,
        "deferred": 1,
        "sittings_backfilled": 0,
        "sittings_unserved": 5,
    }
    assert asked == [
        _LIST_2026,
        _LIST_2025,
        f"{_HOST}/2026/25-170.pdf",
        f"{_HOST}/2025/25-466.pdf",
        *_OLDER_LISTS,
    ]
    with corpus.connect(db) as conn:
        stored = {d.kind: d for d in corpus.documents_for_case(conn, cases["25-170"])}
        row = corpus.get_row(conn, cases["25-170"])
        assert corpus.argument_sittings(conn) == [
            ArgumentSitting(2025, date(2026, 4, 20), date(2026, 4, 29)),
            ArgumentSitting(2026, date(2026, 10, 5), date(2026, 10, 14)),
        ]
    document = stored[KIND_ARGUMENT_TRANSCRIPT]
    assert (document.entry_date, document.text) == ("2026-10-05", "JUSTICE ALITO: Counsel.")
    assert row is not None and row.argument_transcript_at == date(2026, 10, 5)

    client, asked = _client(_served())
    with client:
        again = live_module.fetch_argument_transcripts(
            client, db, cap=5, char_cap=10_000, today=_TODAY
        )
    # The two held are not fetched again; the one owed stores no text, so it
    # opens no moment.
    assert (again["held"], again["stored"], again["empty"]) == (2, 1, 1)
    assert f"{_HOST}/2026/25-170.pdf" not in asked
    with corpus.connect(db) as conn:
        blank = corpus.get_row(conn, cases["24-624"])
    assert blank is not None and blank.argument_transcript_at is None


def _cut_and_reposted(tmp_path: Path, *, kept: str) -> tuple[Path, str, dict[str, Any]]:
    """A latched case whose stored transcript is cut to ``kept``, re-posted at a new link."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    case_id = _seed(db, "25-170")["25-170"]
    client, _ = _client(_served())
    with client:
        live_module.fetch_argument_transcripts(client, db, cap=5, char_cap=100, today=_TODAY)
    with corpus.connect(db) as conn:
        (whole,) = corpus.documents_for_case(conn, case_id)
        assert (whole.text, whole.truncated) == ("JUSTICE ALITO: Counsel.", False)
        corpus.upsert_documents(conn, [whole.model_copy(update={"text": kept, "truncated": True})])
    served = _served()
    served[_LIST_2026] = _listing(
        _listing_row("25-170", "../argument_transcripts/2026/25-170_new.pdf", "10/05/26"),
        session="October 05, 2026 - October 14, 2026",
    )
    served[f"{_HOST}/2026/25-170_new.pdf"] = served.pop(f"{_HOST}/2026/25-170.pdf")
    return db, case_id, served


def test_a_latched_transcript_cut_under_its_cap_is_fetched_again(tmp_path: Path) -> None:
    # It kept 10 characters, where a transcript now keeps 40.
    db, case_id, served = _cut_and_reposted(tmp_path, kept="JUSTICE AL")
    client, asked = _client(served)
    with client:
        ledger = live_module.fetch_argument_transcripts(
            client, db, cap=5, char_cap=20, today=_TODAY
        )
    assert (ledger["owed"], ledger["stored"], ledger["held"]) == (1, 1, 0)
    # From the link the list names today, not the stored one.
    assert f"{_HOST}/2026/25-170_new.pdf" in asked
    with corpus.connect(db) as conn:
        (document,) = corpus.documents_for_case(conn, case_id)
        row = corpus.get_row(conn, case_id)
    assert (document.text, document.truncated) == ("JUSTICE ALITO: Counsel.", False)
    assert document.url == f"{_HOST}/2026/25-170_new.pdf"
    assert (document.entry_date, document.fetched_at) == ("2026-10-05", _TODAY)
    assert row is not None and row.argument_transcript_at == date(2026, 10, 5)
    # Whole now: held, and never asked for again.
    client, asked = _client(served)
    with client:
        again = live_module.fetch_argument_transcripts(client, db, cap=5, char_cap=20, today=_TODAY)
    assert (again["owed"], again["held"]) == (0, 1)
    assert f"{_HOST}/2026/25-170_new.pdf" not in asked


def test_a_refetch_that_keeps_no_more_leaves_the_stored_transcript(tmp_path: Path) -> None:
    db, case_id, served = _cut_and_reposted(tmp_path, kept="JUSTICE AL")
    link = f"{_HOST}/2026/25-170_new.pdf"
    with corpus.connect(db) as conn:
        (stored,) = corpus.documents_for_case(conn, case_id)
    # An error page served as the transcript, a reading no longer than the
    # stored one, and a link not served: none replaces the stored text, and
    # each leaves the case owed for the next cycle.
    for body in (b"<html>challenge</html>", _pdf("JUSTICE AL"), None):
        attempt = dict(served)
        if body is None:
            del attempt[link]
        else:
            attempt[link] = body
        client, asked = _client(attempt)
        with client:
            ledger = live_module.fetch_argument_transcripts(
                client, db, cap=5, char_cap=20, today=_TODAY
            )
        assert link in asked
        assert (ledger["owed"], ledger["stored"], ledger["unavailable"]) == (1, 0, 1)
        with corpus.connect(db) as conn:
            assert corpus.documents_for_case(conn, case_id) == [stored]


def _recheck(db: Path, served: dict[str, Any], *, char_cap: int, today: date) -> tuple[int, int]:
    client, asked = _client(served)
    with client:
        ledger = live_module.fetch_argument_transcripts(
            client, db, cap=5, char_cap=char_cap, today=today
        )
    assert f"{_HOST}/2026/25-170_new.pdf" not in asked
    return cast(int, ledger["owed"]), cast(int, ledger["held"])


def test_a_latched_transcript_is_otherwise_kept_as_stored(tmp_path: Path) -> None:
    db, case_id, served = _cut_and_reposted(tmp_path, kept="JUSTICE AL")
    # Cut at the transcript's own cap: another fetch would keep no more.
    assert _recheck(db, served, char_cap=5, today=_TODAY) == (0, 1)
    # Past the window after the argument, the row is not read at all.
    late = date(2026, 10, 5) + timedelta(days=live_module.TRANSCRIPT_CUT_RECHECK_DAYS + 1)
    assert _recheck(db, served, char_cap=20, today=late) == (0, 1)
    # A reargument's row carries another day than the latched one.
    reargued = dict(served)
    reargued[_LIST_2026] = _listing(
        _listing_row("25-170", "../argument_transcripts/2026/25-170_new.pdf", "10/13/26"),
        session="October 05, 2026 - October 14, 2026",
    )
    assert _recheck(db, reargued, char_cap=20, today=_TODAY) == (0, 1)
    # A whole transcript re-posted at a new link is not taken.
    with corpus.connect(db) as conn:
        (cut,) = corpus.documents_for_case(conn, case_id)
        corpus.upsert_documents(conn, [cut.model_copy(update={"truncated": False})])
    assert _recheck(db, served, char_cap=20, today=_TODAY) == (0, 1)


def test_the_cut_read_names_truncated_rows_and_their_size(tmp_path: Path) -> None:
    db, case_id, _ = _cut_and_reposted(tmp_path, kept="JUSTICE § ")
    with corpus.connect(db) as conn:
        # Bytes, not characters: the section sign is two.
        assert corpus.truncated_document_bytes_for_case(conn, case_id) == {
            KIND_ARGUMENT_TRANSCRIPT: 11
        }
        assert corpus.truncated_document_bytes_for_case(conn, "scotus/1") == {}


def test_the_pass_backfills_one_older_terms_sittings_a_cycle(tmp_path: Path) -> None:
    db = corpus.corpus_db_path(tmp_path / "corpus")
    _seed(db, "25-170")
    served = _served()
    for term in (2024, 2023):
        served[TRANSCRIPT_LISTING_URL.format(term=term)] = _listing(
            _listing_row("23-100", f"../argument_transcripts/{term}/23-100.pdf", "10/07/24"),
            session=f"October 07, {term} - October 16, {term}",
        )
    with corpus.connect(db) as conn:
        # A Term already held is passed over for the next older one owed.
        corpus.upsert_argument_sittings(
            conn, [ArgumentSitting(2024, date(2024, 10, 7), date(2024, 10, 16))], read_at=_TODAY
        )
    client, asked = _client(served)
    with client:
        ledger = live_module.fetch_argument_transcripts(
            client, db, cap=5, char_cap=10_000, today=_TODAY
        )
    # One older list a cycle, its headings kept and its transcripts left alone.
    assert ledger["sittings_backfilled"] == 1
    assert _LIST_2024 not in asked
    assert asked[-1] == TRANSCRIPT_LISTING_URL.format(term=2023)
    assert f"{_HOST}/2023/23-100.pdf" not in asked
    with corpus.connect(db) as conn:
        assert ArgumentSitting(2023, date(2023, 10, 7), date(2023, 10, 16)) in (
            corpus.argument_sittings(conn, term=2023)
        )
        # Every Term down to the floor held: the step asks for nothing.
        corpus.upsert_argument_sittings(
            conn,
            [
                ArgumentSitting(term, date(term, 10, 7), date(term, 10, 16))
                for term in range(live_module.SITTINGS_BACKFILL_FLOOR, 2023)
            ],
            read_at=_TODAY,
        )
    client, asked = _client(served)
    with client:
        again = live_module.fetch_argument_transcripts(
            client, db, cap=5, char_cap=10_000, today=_TODAY
        )
    assert again["sittings_backfilled"] == 0
    older = {TRANSCRIPT_LISTING_URL.format(term=term) for term in range(2020, 2025)}
    assert not older & set(asked)


def test_an_unserved_term_is_passed_over_and_a_failed_list_ends_the_backfill(
    tmp_path: Path,
) -> None:
    db = corpus.corpus_db_path(tmp_path / "corpus")
    _seed(db, "25-170")
    served = _served()
    served[TRANSCRIPT_LISTING_URL.format(term=2023)] = _listing(
        session="October 02, 2023 - October 11, 2023"
    )
    client, asked = _client(served)
    with client:
        ledger = live_module.fetch_argument_transcripts(
            client, db, cap=5, char_cap=10_000, today=_TODAY
        )
    # OT2024 is not served: counted, and OT2023 is read in the same cycle.
    assert (ledger["sittings_unserved"], ledger["sittings_backfilled"]) == (1, 1)
    assert asked[-2:] == [_LIST_2024, TRANSCRIPT_LISTING_URL.format(term=2023)]

    served[TRANSCRIPT_LISTING_URL.format(term=2024)] = httpx.ConnectError("down")
    client, asked = _client(served)
    with client:
        again = live_module.fetch_argument_transcripts(
            client, db, cap=5, char_cap=10_000, today=_TODAY
        )
    assert (again["failed"], again["sittings_backfilled"], again["sittings_unserved"]) == (1, 0, 0)
    assert asked[-1] == _LIST_2024


def test_the_backfill_waits_when_the_deadline_is_near(tmp_path: Path) -> None:
    db = corpus.corpus_db_path(tmp_path / "corpus")
    _seed(db, "25-170")
    client, asked = _client(_served())
    clock = iter([0.0, 0.0] + [95.0] * 50)
    with client:
        ledger = live_module.fetch_argument_transcripts(
            client,
            db,
            cap=1,
            char_cap=10_000,
            today=_TODAY,
            deadline=100.0,
            time_fn=lambda: next(clock),
        )
    assert ledger["sittings_backfilled"] == 0
    assert _LIST_2024 not in asked


def test_the_pass_counts_a_failed_list_and_a_missing_transcript(tmp_path: Path) -> None:
    db = corpus.corpus_db_path(tmp_path / "corpus")
    _seed(db, "25-466")
    served = _served()
    served[_LIST_2026] = httpx.ConnectError("down")
    del served[f"{_HOST}/2025/25-466.pdf"]
    client, _ = _client(served)
    with client:
        ledger = live_module.fetch_argument_transcripts(
            client, db, cap=5, char_cap=10_000, today=_TODAY
        )
    assert (ledger["failed"], ledger["unavailable"], ledger["stored"]) == (1, 1, 0)
    assert live_module.fetch_argument_transcripts(
        client, db, cap=0, char_cap=10_000, today=_TODAY
    ) == dict.fromkeys(ledger, 0)


def test_the_latch_keeps_the_first_argument_day(tmp_path: Path) -> None:
    db = corpus.corpus_db_path(tmp_path / "corpus")
    cases = _seed(db, "24-109")
    with corpus.connect(db) as conn:
        corpus.latch_argument_transcript_at(conn, cases["24-109"], date(2025, 3, 3))
        corpus.latch_argument_transcript_at(conn, cases["24-109"], date(2025, 10, 15))
        # A later row upsert that does not carry the fact keeps it.
        corpus.upsert_rows(
            conn,
            [corpus.CorpusRow(case_id=cases["24-109"], court="scotus", docket_number="24-109")],
        )
        row = corpus.get_row(conn, cases["24-109"])
    assert row is not None and row.argument_transcript_at == date(2025, 3, 3)


# --- the moment ----------------------------------------------------------------


def _granted(**update: Any) -> CorpusRow:
    return CorpusRow(
        case_id="scotus/9525000466",
        court="scotus",
        docket_id=9525000466,
        source="live",
        docket_number="25-466",
        disposition=Disposition.granted,
        date_cert_granted=date(2026, 1, 9),
    ).model_copy(update=update)


def test_the_post_argument_moment_mints_only_on_an_open_merits_proceeding() -> None:
    argued = date(2026, 4, 20)
    minted = argued_merits_event_for(_granted(), [MERITS_EVENT_ID], argued)
    assert minted is not None
    assert (minted.event_id, minted.stage, minted.moment, minted.opened_at) == (
        "evt-argument-judgment",
        Stage.merits,
        Moment.argued,
        argued,
    )
    assert argued_merits_event_for(_granted(), [MERITS_EVENT_ID], None) is None
    assert argued_merits_event_for(_granted(), [], argued) is None
    decided = _granted(merits_judgment="reversed")
    assert argued_merits_event_for(decided, [MERITS_EVENT_ID], argued) is None
    gvr = _granted(disposition=Disposition.gvr)
    assert argued_merits_event_for(gvr, [MERITS_EVENT_ID], argued) is None
    spec = moments.spec_for("evt-argument-judgment")
    assert spec is not None and spec.forecastable


def test_the_post_argument_moment_mints_off_the_stored_row_and_is_forecast(
    tmp_path: Path,
) -> None:
    """The poll's own row carries no transcript; the stored one the pass latched does."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    row = _granted()
    with corpus.connect(db) as conn:
        corpus.upsert_rows(
            conn,
            [
                corpus.CorpusRow(
                    case_id=row.case_id,
                    court="scotus",
                    docket_number="25-466",
                    disposition=Disposition.granted,
                    date_cert_granted=date(2026, 1, 9),
                )
            ],
        )
    args = (db, tmp_path, "scotus", 9525000466, row, Resolution(), [MERITS_EVENT_ID])
    assert "evt-argument-judgment" not in mint_moment_events(*args)
    with corpus.connect(db) as conn:
        corpus.latch_argument_transcript_at(conn, row.case_id, date(2026, 4, 20))
    assert "evt-argument-judgment" in mint_moment_events(*args)
    event = read_model(
        CasePaths(tmp_path, "scotus", 9525000466).event("evt-argument-judgment").event_file,
        PredictableEvent,
    )
    assert (event.stage, event.moment, event.opened_at) == (
        Stage.merits,
        Moment.argued,
        date(2026, 4, 20),
    )
    with corpus.connect(db) as conn:
        offered = forecastable_event_ids(conn, "scotus", 9525000466, today=date(2026, 4, 27))
    assert "evt-argument-judgment" in offered


# --- provisioning ----------------------------------------------------------------


def _document(kind: str, entry_date: str) -> corpus.CaseDocument:
    return corpus.CaseDocument(
        case_id="scotus/9525000466",
        kind=kind,
        url=f"{_HOST}/{kind}.pdf",
        entry_date=entry_date,
        fetched_at=date(2026, 4, 21),
        pages=1,
        truncated=False,
        text="text",
    )


def test_only_a_post_argument_cell_is_handed_the_transcript() -> None:
    documents = [
        _document(KIND_MERITS_BRIEF_PETITIONER, "2026-02-20"),
        _document(KIND_ARGUMENT_TRANSCRIPT, "2026-04-20"),
    ]
    kinds = {d.kind for d in documents_for_moment(documents, "evt-argument-judgment")}
    assert kinds == {KIND_MERITS_BRIEF_PETITIONER, KIND_ARGUMENT_TRANSCRIPT}
    for event in ("evt-order-judgment", "evt-brief-judgment", "evt-petition-review"):
        kept = documents_for_moment(documents, event)
        assert {d.kind for d in kept} == {KIND_MERITS_BRIEF_PETITIONER}
    # An uncut cell reads every stored document but this one, and the count of
    # what it was not handed says so.
    read = CellRead(
        latest=(date(2026, 4, 21), {}),
        documents=documents,
        events=[],
        row=None,
        cutoff=None,
        dated=None,
    )
    placement = place_at_moment(
        "scotus/9525000466",
        "evt-petition-review",
        None,
        read,
        payload={},
        snapshot_date=date(2026, 4, 21),
        documents=documents,
    )
    assert [d.kind for d in placement.documents] == [KIND_MERITS_BRIEF_PETITIONER]
    assert placement.dropped_documents == 1


def test_a_latched_case_keeps_its_first_transcript(tmp_path: Path) -> None:
    """A reargument's transcript, or a re-posted link, never replaces the moment's own."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    cases = _seed(db, "25-466")
    with corpus.connect(db) as conn:
        corpus.latch_argument_transcript_at(conn, cases["25-466"], date(2025, 12, 1))
    served = _served()
    served[_LIST_2026] = _listing(
        _listing_row("25-466", "../argument_transcripts/2026/25-466_re.pdf", "10/06/26")
    )
    client, asked = _client(served)
    with client:
        ledger = live_module.fetch_argument_transcripts(
            client, db, cap=5, char_cap=10_000, today=_TODAY
        )
    assert (ledger["held"], ledger["owed"], ledger["stored"]) == (1, 0, 0)
    assert asked == [_LIST_2026, _LIST_2025, *_OLDER_LISTS]


def test_the_pass_spends_nothing_past_the_deadline_and_isolates_one_failure(
    tmp_path: Path, monkeypatch: Any
) -> None:
    db = corpus.corpus_db_path(tmp_path / "corpus")
    _seed(db, "25-170", "25-466")
    client, asked = _client(_served())
    with client:
        ledger = live_module.fetch_argument_transcripts(
            client, db, cap=5, char_cap=10_000, today=_TODAY, deadline=0.0, time_fn=lambda: 1.0
        )
    assert asked == [] and ledger["listed"] == 0

    def broken(data: bytes, *, char_cap: int) -> Any:
        if b"ALITO" in data:
            raise ValueError("unreadable")
        return extract_transcript_text(data, char_cap=char_cap)

    monkeypatch.setattr(live_module, "extract_transcript_text", broken)
    client, _ = _client(_served())
    with client:
        ledger = live_module.fetch_argument_transcripts(
            client, db, cap=5, char_cap=10_000, today=_TODAY
        )
    assert (ledger["failed"], ledger["stored"]) == (1, 1)


# --- the poll that opens the moment ------------------------------------------------


def _argued_row(
    docket_id: int, number: str, argued: date | None, **fields: Any
) -> corpus.CorpusRow:
    return corpus.CorpusRow(
        case_id=f"scotus/{docket_id}",
        court="scotus",
        docket_number=number,
        disposition=Disposition.granted,
        date_cert_granted=date(2026, 1, 9),
        argument_transcript_at=argued,
        last_live_polled=date(2026, 10, 19),
        **fields,
    )


def _events(case_id: str, *event_ids: str, resolved: bool = False) -> list[corpus.CorpusEvent]:
    return [
        corpus.CorpusEvent(
            event_id=event_id,
            case_id=case_id,
            court="scotus",
            kind="order",
            stage=Stage.merits,
            title=case_id,
            resolved=resolved,
        )
        for event_id in event_ids
    ]


def _owed(db: Path, since: date) -> list[str | None]:
    with corpus.connect(db) as conn:
        rows = corpus.transcript_owed_rows(
            conn,
            since=since,
            grant_event_id=MERITS_EVENT_ID,
            argued_event_id="evt-argument-judgment",
        )
    return [row.docket_number for row in rows]


def test_a_stored_transcript_owes_a_poll_until_the_moment_is_open(tmp_path: Path) -> None:
    db = corpus.corpus_db_path(tmp_path / "corpus")
    argued = date(2026, 10, 21)
    rows = [
        # Argued, transcript stored, the grant moment open: owed.
        _argued_row(9025000170, "25-170", argued),
        # Argued the day before: owed too, behind the newer argument.
        _argued_row(9025000171, "25-171", date(2026, 10, 20)),
        # Its post-argument moment is already open.
        _argued_row(9025000172, "25-172", argued),
        # No transcript stored yet.
        _argued_row(9025000173, "25-173", None),
        # Argued before the window: its ordinary turn.
        _argued_row(9025000174, "25-174", date(2026, 10, 5)),
        # Excluded from prediction: a poll would open nothing.
        _argued_row(9025000175, "25-175", argued, predict_excluded=True),
        # A grant with no merits proceeding behind it.
        _argued_row(9025000176, "25-176", argued).model_copy(
            update={"disposition": Disposition.gvr}
        ),
        # The grant moment is closed.
        _argued_row(9025000178, "25-178", argued),
        # The grant moment was never minted.
        _argued_row(9025000177, "25-177", argued),
    ]
    with corpus.connect(db) as conn:
        corpus.upsert_rows(conn, rows)
        for row in rows[:-2]:
            corpus.upsert_events(conn, _events(row.case_id, MERITS_EVENT_ID))
        corpus.upsert_events(conn, _events(rows[-2].case_id, MERITS_EVENT_ID, resolved=True))
        corpus.upsert_events(conn, _events(rows[-2].case_id, "evt-brief-judgment"))
        corpus.upsert_events(conn, _events(rows[2].case_id, "evt-argument-judgment"))
        corpus.upsert_events(conn, _events(rows[-1].case_id, "evt-brief-judgment"))

    assert _owed(db, date(2026, 10, 15)) == ["25-170", "25-171"]
    assert _owed(db, date(2026, 10, 21)) == ["25-170"]


def test_the_cycle_after_the_transcript_polls_the_case_first_and_opens_the_moment(
    tmp_path: Path,
) -> None:
    """A granted docket at the rotation's tail is polled ahead of it, once."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    argued = _argued_row(9025000170, "25-170", date(2026, 10, 21))
    # Distributed for a past conference and stale: the rotation's head.
    pending = corpus.CorpusRow(
        case_id="scotus/9026000001",
        court="scotus",
        docket_number="26-1",
        distributed_for_conference=date(2026, 10, 16),
        last_live_polled=date(2026, 10, 17),
    )
    with corpus.connect(db) as conn:
        corpus.upsert_rows(conn, [argued, pending])
        corpus.upsert_events(conn, _events(argued.case_id, MERITS_EVENT_ID))
        corpus.upsert_events(
            conn,
            [
                corpus.CorpusEvent(
                    event_id="evt-petition-disposition",
                    case_id=pending.case_id,
                    court="scotus",
                    kind="petition",
                    title=pending.case_id,
                )
            ],
        )
    granted: dict[str, Any] = {
        "CaseNumber": "25-170 ",
        "bCapitalCase": False,
        "sJsonCaseType": "Paid",
        "sJsonTerm": "2025",
        "DocketedDate": "August 11, 2025",
        "PetitionerTitle": "Doe, Petitioner",
        "RespondentTitle": "Roe, Respondent",
        "ProceedingsandOrder": [
            {"Date": "Aug 11 2025", "Text": "Petition for a writ of certiorari filed."},
            {"Date": "Jan 09 2026", "Text": "Petition GRANTED."},
            {"Date": "Oct 21 2026", "Text": "Argued. For petitioner: A. For respondent: B."},
        ],
    }
    client, requested = _client(
        {
            "https://www.supremecourt.gov/rss/cases/JSON/25-170.json": json.dumps(granted),
            "https://www.supremecourt.gov/rss/cases/JSON/26-1.json": json.dumps(
                granted
                | {
                    "CaseNumber": "26-1 ",
                    "ProceedingsandOrder": granted["ProceedingsandOrder"][:1],
                }
            ),
        }
    )
    config = LiveConfig(
        max_cases_per_run=1,
        max_applications_per_run=0,
        max_new_cases_per_run=0,
        argument_transcripts_per_run=0,
        transcript_lead_days=7,
    )

    def cycle() -> Any:
        queues, _discovery = live_module.live_poll_all(
            client, db, tmp_path / "data", term=26, config=config, today=_TODAY
        )
        return queues

    with client:
        queues = cycle()
        assert queues.transcript_owed == {"owed": 1, "led": 1}
        assert [url for url in requested if url.endswith(".json")] == [
            "https://www.supremecourt.gov/rss/cases/JSON/25-170.json"
        ]
        event_file = (
            CasePaths(tmp_path / "data", "scotus", 9025000170)
            .event("evt-argument-judgment")
            .event_file
        )
        event = read_model(event_file, PredictableEvent)
        assert (event.moment, event.opened_at) == (Moment.argued, date(2026, 10, 21))
        # The moment is open, so the next cycle's slot is the rotation's again.
        requested.clear()
        queues = cycle()
        assert queues.transcript_owed == {}
        assert [url for url in requested if url.endswith(".json")] == [
            "https://www.supremecourt.gov/rss/cases/JSON/26-1.json"
        ]


def _two_owed(db: Path) -> None:
    rows = [
        _argued_row(9025000170, "25-170", date(2026, 10, 21)),
        _argued_row(9025000171, "25-171", date(2026, 10, 20)),
    ]
    with corpus.connect(db) as conn:
        corpus.upsert_rows(conn, rows)
        for row in rows:
            corpus.upsert_events(conn, _events(row.case_id, MERITS_EVENT_ID))


_LEAD = LiveConfig(
    max_cases_per_run=1,
    max_applications_per_run=0,
    max_new_cases_per_run=0,
    argument_transcripts_per_run=0,
    transcript_lead_days=7,
)


def test_an_unserved_docket_leads_again_and_the_cap_holds_the_rest(tmp_path: Path) -> None:
    """A failed poll opens nothing, so the row is owed the next cycle too."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    _two_owed(db)
    client, requested = _client({})
    with client:
        for _cycle in range(2):
            requested.clear()
            queues, _discovery = live_module.live_poll_all(
                client, db, tmp_path / "data", term=26, config=_LEAD, today=_TODAY
            )
            assert queues.transcript_owed == {"owed": 2, "led": 1}
            # Newest argument first, inside the one slot.
            assert [url.rsplit("/", 1)[-1] for url in requested] == ["25-170.json"]


def test_a_read_that_raises_costs_the_cycle_only_the_ordering(
    tmp_path: Path, monkeypatch: Any
) -> None:
    db = corpus.corpus_db_path(tmp_path / "corpus")
    _two_owed(db)

    def refuse(*_args: Any, **_kwargs: Any) -> list[corpus.CorpusRow]:
        raise sqlite3.OperationalError("disk I/O error")

    monkeypatch.setattr(corpus, "transcript_owed_rows", refuse)
    client, requested = _client({})
    with client:
        queues, _discovery = live_module.live_poll_all(
            client, db, tmp_path / "data", term=26, config=_LEAD, today=_TODAY
        )
    assert queues.transcript_owed == {"error": "OperationalError"}
    # The rotation still polls its one slot.
    assert len(requested) == 1


def test_the_lead_is_off_by_default() -> None:
    assert LiveConfig().transcript_lead_days == 0
