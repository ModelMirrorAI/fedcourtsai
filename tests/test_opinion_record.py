"""The per-opinion record: the word-count rule, the two splitters, the writer.

Every fixture is text shaped like what pypdf extracts from the Court's slip
opinions (layout mode) and preliminary prints (plain-mode lines with type
sizes), written out here; nothing in this file touches the network.
"""

from __future__ import annotations

import ast
import dataclasses
import io
import json
import re
import sqlite3
from datetime import date
from pathlib import Path
from typing import Any

import httpx
import pytest
from pypdf import PdfReader, PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject
from typer.testing import CliRunner

from fedcourtsai import casestore, corpus
from fedcourtsai.cli import app
from fedcourtsai.handoff import HandoffRefused, read_handoff, write_handoff
from fedcourtsai.pipeline import opinion_record
from fedcourtsai.pipeline.lineup import Join, Writing, WritingKind, lineup_from_writings
from fedcourtsai.pipeline.opinion_lineups import OpinionFetcher, OpinionListing
from fedcourtsai.pipeline.opinion_record import (
    OpinionDocumentReading,
    OpinionEntry,
    OpinionJoin,
    PrintLine,
    Section,
    build_opinion_record,
    count_words,
    insert_opinions,
    lines_from_runs,
    read_header,
    recorded_documents,
    split_print,
    split_slip,
)

BENCH = (
    "Roberts",
    "Thomas",
    "Alito",
    "Sotomayor",
    "Kagan",
    "Gorsuch",
    "Kavanaugh",
    "Barrett",
    "Jackson",
)

# --- the counting rule --------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "words"),
    [
        ("The Court holds that the order is valid.", 8),
        # A hyphen ending a line closes up: one word, not two.
        ("the juris-\ndiction of the Court", 5),
        # A hyphenated compound and a number range are one word each.
        ("a well-settled rule, Id., at 404\u2013405", 6),
        # The em dash separates words; the en dash does not.
        ("the States—and the Nation", 5),
        # A citation counts token by token; a bare section sign is not a word.
        ("Dred Scott v. Sandford, 19 How. 393 (1857)", 8),
        ("42 U. S. C. §1983 and § 1983", 7),
        # Ellipsis dots and stray punctuation are not words.
        ("born . . . in the United States ” ,", 5),
    ],
)
def test_the_counting_rule(text: str, words: int) -> None:
    assert count_words(text) == words


def test_a_spaced_off_reference_mark_is_not_a_word() -> None:
    section = Section(
        read_header("JUSTICE ALITO, dissenting.", bench=BENCH)  # type: ignore[arg-type]
    )
    section.body = [
        "JUSTICE ALITO, dissenting.",
        "as high as 75. 1 Smith also introduced 2 records.",
    ]
    # "1" follows a period and is the next expected mark; "2" follows a word.
    assert section.words == 3 + 9


# --- headers -----------------------------------------------------------------------


def test_headers_read_lead_per_curiam_and_separate_writings() -> None:
    lead = read_header(
        "CHIEF            JUSTICE   ROBERTS delivered the opinion of the\nCourt.", bench=BENCH
    )
    assert lead is not None and lead.lead and lead.authors == ("Roberts",)
    assert lead.kind is WritingKind.opinion_of_the_court
    plurality = read_header(
        "JUSTICE ALITO announced the judgment of the Court and delivered an opinion.",
        bench=BENCH,
    )
    assert plurality is not None and plurality.kind is WritingKind.plurality
    per_curiam = read_header("Per Curiam.\nThe writ is dismissed.", bench=BENCH)
    assert per_curiam is not None and per_curiam.kind is WritingKind.per_curiam
    separate = read_header(
        "JUSTICE JACKSON, with whom JUSTICE SOTOMAYOR joins\nas to the introduction and "
        "Part I, concurring.\n I join the Court\u2019s opinion in full.",
        bench=BENCH,
    )
    assert separate is not None and not separate.lead
    assert separate.kind is WritingKind.concurrence
    assert separate.authors == ("Jackson",)
    assert separate.joins == (Join("Sotomayor", "as to the introduction and Part I"),)
    mixed = read_header(
        "JUSTICE KAVANAUGH, concurring in the judgment and\ndissenting in part.", bench=BENCH
    )
    assert mixed is not None and mixed.kind is WritingKind.concurrence_in_part_dissent_in_part
    joint = read_header(
        "JUSTICE SOTOMAYOR, JUSTICE KAGAN, and JUSTICE JACKSON, dissenting.", bench=BENCH
    )
    assert joint is not None and joint.authors == ("Sotomayor", "Kagan", "Jackson")
    chief = read_header(
        "THE CHIEF JUSTICE, with whom JUSTICE KAGAN joins, dissenting.", bench=BENCH
    )
    assert chief is not None and chief.authors == ("Roberts",)
    assert chief.joins == (Join("Kagan", None),)
    two = read_header(
        "Justice Alito, with whom Justice Thomas joins as to Part I and with whom Justice "
        "Barrett joins as to Parts II and III, dissenting.",
        bench=BENCH,
    )
    assert two is not None
    assert two.joins == (Join("Thomas", "as to Part I"), Join("Barrett", "as to Parts II and III"))
    parts = read_header(
        "Justice Alito, with whom Justice Gorsuch joins, con-\ncurring in Parts I, II\u2013A, "
        "II\u2013B\u20132, and III, and concurring in\nthe judgment.",
        bench=BENCH,
    )
    assert parts is not None and parts.kind is WritingKind.concurrence_in_part
    assert parts.joins == (Join("Gorsuch", None),)
    listed = read_header(
        "Justice Jackson, concurring in part, concurring in the\njudgment, and dissenting in part.",
        bench=BENCH,
    )
    assert listed is not None and listed.kind is WritingKind.concurrence_in_part_dissent_in_part
    unstopped = read_header("Justice Kagan, dissenting\nThe Court holds that", bench=BENCH)
    assert unstopped is not None and unstopped.kind is WritingKind.dissent
    # Without its period, a header must be the whole of its line.
    assert read_header("Justice Kagan, dissenting from the view that", bench=BENCH) is None
    # Nor may its role run on to the next line, or end on a word that wants one.
    for wrapped in (
        "JUSTICE GORSUCH, concurring in part\nand dissenting in part\nI agree",
        "JUSTICE GORSUCH, concurring in part and\ndissenting in part\nI agree",
    ):
        assert read_header(wrapped, bench=BENCH) is None, wrapped
    dissent_parts = read_header("Justice Kagan, dissenting in Parts I and II.", bench=BENCH)
    assert dissent_parts is not None
    assert dissent_parts.kind is WritingKind.concurrence_in_part_dissent_in_part


@pytest.mark.parametrize(
    "prose",
    [
        "Justice Kagan's dissent says otherwise.",
        "Justice Kagan, dissenting, contends that the Court errs.",
        "JUSTICE BRENNAN, dissenting.",  # not on this bench
        "The Court holds that the order is valid.",
    ],
)
def test_prose_is_not_a_header(prose: str) -> None:
    assert read_header(prose, bench=BENCH) is None


# --- the slip opinion ------------------------------------------------------------------

_SYLLABUS = """ 1 (Slip Opinion) OCTOBER TERM, 2025
Syllabus
SUPREME COURT OF THE UNITED STATES
Syllabus
DOE v. ROE
No. 25-1. Argued April 1, 2026—Decided June 30, 2026
KAGAN, J., delivered the opinion of the Court."""


def _caption(head: str, header: str) -> str:
    return f""" Cite as: 609 U. S. ____ (2026)        1

                   {head}
SUPREME COURT OF THE UNITED STATES
                   _________________
                   No. 25\u20131
                   _________________
  JOHN DOE, PETITIONER v. RICHARD ROE
ON WRIT OF CERTIORARI TO THE UNITED STATES COURT OF
       APPEALS FOR THE NINTH CIRCUIT
                   [June 30, 2026]

{header}"""


def test_the_slip_splits_at_each_caption_and_counts_footnotes() -> None:
    pages = [
        _SYLLABUS,
        _caption("Opinion of the Court", "  JUSTICE KAGAN delivered the opinion of the Court.*")
        + "\n  The question is simple.1 We answer it.\n\n——————\n"
        + "  *Together with No. 25\u20132, Roe v. Doe, also on certiorari.\n"
        + "  1 A footnote of six words.",
        " 2 DOE v. ROE\n\n          Opinion of the Court\n  It is so ordered.",
        _caption(
            "ALITO, J., dissenting",
            "  JUSTICE ALITO, with whom JUSTICE THOMAS joins,\n"
            + "dissenting.\n  I would reverse.",
        ),
    ]
    sections, problems = split_slip(pages, bench=BENCH)
    assert problems == []
    assert [s.header.kind for s in sections] == [
        WritingKind.opinion_of_the_court,
        WritingKind.dissent,
    ]
    lead, dissent = sections
    # Header (7) + body (8) + "It is so ordered." (4); the caption, running
    # heads and the "Together with" note are not the opinion's.
    assert lead.footnote_words == 5
    assert lead.words == 7 + 8 + 4 + 5
    assert dissent.words == count_words(
        "JUSTICE ALITO, with whom JUSTICE THOMAS joins, dissenting. I would reverse."
    )
    # The text is the lines counted, spacing collapsed; the note's mark is gone.
    assert lead.text == (
        "JUSTICE KAGAN delivered the opinion of the Court.*\n"
        + "The question is simple.1 We answer it.\nIt is so ordered."
    )
    assert lead.footnotes == "A footnote of six words."
    assert (
        dissent.text
        == "JUSTICE ALITO, with whom JUSTICE THOMAS joins,\ndissenting.\nI would reverse."
    )
    for section in sections:
        assert _recounts(section)


def _recounts(section: Section) -> bool:
    """Whether a section's text and footnotes count to its own words, as the plan check asks."""
    entry = OpinionEntry(
        position=1,
        kind=WritingKind.dissent,
        author="Alito",
        header=section.header.text,
        words=section.words,
        footnote_words=section.footnote_words,
        text=section.text,
        footnotes=section.footnotes,
    )
    return opinion_record._text_problem(entry) is None


def test_an_unread_slip_header_is_a_problem() -> None:
    pages = [
        _SYLLABUS,
        _caption("Opinion", "  JUSTICE BRENNAN delivered the opinion of the Court."),
    ]
    sections, problems = split_slip(pages, bench=BENCH)
    assert len(sections) == 1 and sections[0].header.kind is None
    assert problems


# --- the preliminary print ---------------------------------------------------------------

BODY, SMALL, MARK = 11.0, 9.0, 5.4
# A page of body type, so the print's body size is the body's, as in a real print.
_FILLER = PrintLine("x " * 400, BODY)


def _page(*lines: tuple[str, float]) -> list[PrintLine]:
    return [PrintLine(text, size) for text, size in lines]


def test_the_print_splits_mid_page_and_drops_the_amicus_note() -> None:
    pages = [
        _page(
            ("278 OCTOBER TERM, 2025", SMALL),
            ("Syllabus", SMALL),
            ("Kagan, J., delivered the opinion of the Court.", SMALL),
            ("Jane Roe argued the cause for petitioner.*", BODY),
            ("*Briefs of amici curiae urging reversal were fled for the", SMALL),
            ("State of Idaho et al. by Raul Labrador;", SMALL),
        ),
        _page(
            ("Cite as: 608 U. S. 278 (2026) 279", SMALL),
            ("Opinion of the Court", SMALL),
            ("Justice Kagan delivered the opinion of the Court.", BODY),
            ("The question is simple. 1 We answer it.", BODY),
            ("It is so ordered.", BODY),
            ("Justice Alito, with whom Justice Thomas joins,", BODY),
            ("dissenting.", BODY),
            ("I would reverse. 1 Respectfully.", BODY),
            ("and for the Cato Institute by Ilya Shapiro.", SMALL),
            ("1 A footnote of six words.", MARK),
            ("1 The dissent's footnote here.", MARK),
        ),
    ]
    sections, problems = split_print([[_FILLER], *pages], bench=BENCH)
    assert problems == []
    lead, dissent = sections
    assert lead.header.kind is WritingKind.opinion_of_the_court
    assert dissent.header.kind is WritingKind.dissent
    assert dissent.header.joins == (Join("Thomas", None),)
    # The amicus note's continuation is dropped; each "1" goes to its opinion.
    assert lead.footnote_words == 5
    assert dissent.footnote_words == 4
    assert lead.words == 7 + 8 + 4 + 5
    assert dissent.words == 9 + 3 + 4
    assert dissent.text.endswith("I would reverse. 1 Respectfully.")
    assert dissent.footnotes == "The dissent's footnote here."
    assert all(_recounts(section) for section in sections)


def test_a_note_s_mark_run_into_its_first_word_is_still_its_mark() -> None:
    """The layout-mode layer closes most superscript marks up to the note's first
    word; the mark is dropped either way, and an ordinal opening a continuation
    line is not one, nor a volume letter before an initial, nor a number out of turn."""
    pages = [
        _SYLLABUS,
        _caption("Opinion of the Court", "  JUSTICE KAGAN delivered the opinion of the Court.")
        + "\n  The question is simple.1 We answer it.2 So ordered.3\n\n——————\n"
        + "  1A fused note.\n"
        + "  2 A spaced note, citing 5 F.\n"
        + "  3d 12; see\n"
        + "  3A C. Wright and\n"
        + "  3E. Espey, a note led by an initial.\n"
        + "  4\u201cQuoted,\u201d a fused note.\n"
        + "  5[T]he bracketed one.\n"
        + "  7Not the next number.",
    ]
    sections, problems = split_slip(pages, bench=BENCH)
    assert problems == []
    (lead,) = sections
    assert lead.footnotes == (
        "A fused note.\nA spaced note, citing 5 F.\n3d 12; see\n3A C. Wright and\n"
        + "E. Espey, a note led by an initial.\n\u201cQuoted,\u201d a fused note.\n"
        + "[T]he bracketed one.\n7Not the next number."
    )
    assert lead.next_note == 6


def test_footnote_1_on_an_opening_page_is_assigned_by_count() -> None:
    """Numbering restarts per opinion, so a page's 1s go to the opinions by count."""
    pages = [
        _page(
            ("Justice Kagan delivered the opinion of the Court.", BODY),
            ("It is so ordered.", BODY),
            ("Justice Alito, concurring.", BODY),
            ("I agree. 1 Mostly.", BODY),
            ("1 The concurrence's note.", MARK),
        ),
    ]
    # A footnote-free lead and a concurrence opening with footnote 1: the concurrence's.
    sections, problems = split_print([[_FILLER], *pages], bench=BENCH)
    assert problems == []
    lead, concurrence = sections
    assert lead.footnote_words == 0
    assert concurrence.footnote_words == 3

    # Two 1s and one opening: the first is the lead's own first note.
    pages[0].append(PrintLine("1 The second note here.", MARK))
    sections, _ = split_print([[_FILLER], *pages], bench=BENCH)
    assert sections[0].footnote_words == 3 and sections[1].footnote_words == 4


def test_a_print_note_continues_across_pages() -> None:
    pages = [
        _page(
            ("Justice Kagan delivered the opinion of the Court.", BODY),
            ("Text. 1 More text.", BODY),
            ("1 A note that runs", SMALL),
        ),
        _page(
            ("Cite as: 608 U. S. 278 (2026) 279", SMALL),
            ("Opinion of the Court", SMALL),
            ("Closing text.", BODY),
            ("onto the next page.", SMALL),
        ),
    ]
    sections, _ = split_print([[_FILLER], *pages], bench=BENCH)
    assert sections[0].footnote_words == 8


def test_the_reporter_s_note_ends_the_print() -> None:
    pages = [
        _page(
            ("Justice Kagan delivered the opinion of the Court.", BODY),
            ("It is so ordered.", BODY),
        ),
        _page(
            ("Reporter\u2019s Note", SMALL),
            ("The attached opinion has been revised to reflect the usual", SMALL),
            ("publication style. The following additional edits were made:", SMALL),
        ),
    ]
    sections, _ = split_print([[_FILLER], *pages], bench=BENCH)
    assert sections[0].words == 8 + 4
    assert sections[0].footnote_words == 0


def test_runs_join_into_sized_lines_without_the_watermark() -> None:
    lines = lines_from_runs(
        [
            ("Page Proof Pending PublicationPage Proof Pending Publication\n", 24.0),
            ("Cite as: 608 U. S. 278 (2026) 279 \n", SMALL),
            ("The writ is dismissed as improvi", BODY),
            ("dently granted. \n", BODY),
            ("1 ", MARK),
            ("A note set in small type, long enough to outweigh its mark.\n", SMALL),
        ]
    )
    assert [line.text for line in lines] == [
        "Cite as: 608 U. S. 278 (2026) 279 ",
        "The writ is dismissed as improvidently granted. ",
        "1 A note set in small type, long enough to outweigh its mark.",
    ]
    assert [line.size for line in lines] == [SMALL, BODY, SMALL]


# --- the cross-check --------------------------------------------------------------------


def _section(text: str) -> Section:
    header = read_header(text, bench=BENCH)
    assert header is not None
    return Section(header, body=[text])


def test_the_cross_check_needs_count_authors_and_kinds_to_agree() -> None:
    lead = Writing(WritingKind.opinion_of_the_court, "Kagan")
    dissent = Writing(WritingKind.dissent, "Alito", (Join("Thomas"),))
    sections = [
        _section("JUSTICE KAGAN delivered the opinion of the Court."),
        _section("JUSTICE ALITO, with whom JUSTICE THOMAS joins, dissenting."),
    ]
    assert opinion_record._cross_check([lead, dissent], sections) == []
    assert opinion_record._cross_check([lead], sections)
    other = Writing(WritingKind.dissent, "Gorsuch")
    assert opinion_record._cross_check([lead, other], sections)
    concurrence = Writing(WritingKind.concurrence, "Alito")
    assert opinion_record._cross_check([lead, concurrence], sections)
    # A separate writing's joiners must agree too; the lead's header prints none.
    unjoined = Writing(WritingKind.dissent, "Alito")
    assert opinion_record._cross_check([lead, unjoined], sections)
    lead_joined = Writing(WritingKind.opinion_of_the_court, "Kagan", (Join("Roberts"),))
    assert opinion_record._cross_check([lead_joined, dissent], sections) == []


# --- the writer ----------------------------------------------------------------------------


def _listing(number: str, docket: str) -> OpinionListing:
    return OpinionListing(
        term=25,
        number=number,
        decided=date(2026, 6, 30),
        docket=docket,
        name=f"Case {number}",
        url=f"https://www.supremecourt.gov/opinions/25pdf/{docket}_x.pdf",
        author_code="EK",
    )


class _Fetcher:
    def __init__(self, rows: list[OpinionListing]) -> None:
        self.rows = rows
        self.fetched: list[str] = []

    def listing(self, term: int) -> list[OpinionListing]:
        assert term == 25
        return self.rows

    def opinion(self, url: str) -> bytes | None:
        self.fetched.append(url)
        return b"%PDF"


def _texted(words: int, footnote_words: int) -> dict[str, Any]:
    """An entry's counts with a text and footnotes the word rule counts to them."""
    return {
        "words": words,
        "footnote_words": footnote_words,
        "text": " ".join(["word"] * (words - footnote_words)),
        "footnotes": " ".join(["note"] * footnote_words),
    }


def _reading(entry: OpinionListing, data: bytes) -> OpinionDocumentReading:
    del data
    opinions = [
        OpinionEntry(
            position=1,
            kind=WritingKind.opinion_of_the_court,
            author="Kagan",
            header="JUSTICE KAGAN delivered the opinion of the Court.",
            **_texted(100, 10),
        ),
        OpinionEntry(
            position=2,
            kind=WritingKind.dissent,
            author="Alito",
            joins=[OpinionJoin(justice="Thomas", qualifier="as to Part I")],
            header="JUSTICE ALITO, with whom JUSTICE THOMAS joins as to Part I, dissenting.",
            **_texted(50, 0),
        ),
    ]
    return opinion_record._base(
        entry, status="read", source_format="slip", lineup="scotus-syllabus/2", opinions=opinions
    )


@pytest.fixture(autouse=True)
def _store() -> casestore.InMemoryObjectTransport:
    """An injected content store, which every write in this file may store texts in."""
    store = casestore.InMemoryObjectTransport()
    casestore.set_active_transport(store)
    return store


def _writer(conn: sqlite3.Connection) -> opinion_record.RecordWriter:
    return lambda pairs, benches, texts: insert_opinions(
        conn, pairs, benches, texts, store=casestore.write_transport(conn)
    )


@pytest.fixture
def _corpus(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(opinion_record, "read_document", _reading)
    path = corpus.corpus_db_path(tmp_path / "corpus")
    with corpus.connect(path) as conn:
        conn.execute(
            "INSERT INTO cases (case_id, court, docket_number) "
            + "VALUES ('scotus/1', 'scotus', '25-1')"
        )
        conn.commit()
    return path


def test_a_blob_without_the_table_reads_as_an_empty_record(tmp_path: Path) -> None:
    path = tmp_path / "legacy.db"
    raw = sqlite3.connect(path)
    raw.execute("CREATE TABLE cases (case_id TEXT, court TEXT, docket_number TEXT)")
    raw.commit()
    raw.close()
    ro = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        assert recorded_documents(ro) == set()
    finally:
        ro.close()


def test_apply_inserts_fill_only_and_a_rerun_fetches_nothing(_corpus: Path) -> None:
    fetcher = _Fetcher([_listing("1", "25-1"), _listing("2", "25-2")])
    with corpus.connect(_corpus) as conn:
        dry = build_opinion_record(conn, fetcher, terms=[2025])
        assert not dry.applied and (dry.rows, dry.benches, dry.texts) == (4, 2, 2)
        assert conn.execute("SELECT COUNT(*) FROM opinions").fetchone()[0] == 0
        assert [r.case_id for r in dry.readings] == ["scotus/1", None]

        refused = build_opinion_record(
            conn,
            fetcher,
            terms=[2025],
            apply=True,
            max_rows=3,
            write=_writer(conn),
        )
        assert refused.refused and not refused.applied
        assert conn.execute("SELECT COUNT(*) FROM opinions").fetchone()[0] == 0

        done = build_opinion_record(
            conn,
            fetcher,
            terms=[2025],
            apply=True,
            max_rows=8,
            write=_writer(conn),
        )
        assert done.applied and done.rows == 4 and done.benches_inserted == 2
        assert done.texts_inserted == 2
        row = conn.execute(
            "SELECT * FROM opinions WHERE listing_number = '1' AND position = 2"
        ).fetchone()
        assert row["author"] == "Alito" and row["kind"] == "dissent"
        assert json.loads(row["joins"]) == [{"justice": "Thomas", "qualifier": "as to Part I"}]
        assert row["word_rule"] == "scotus-opinion-words/3"
        assert row["case_id"] == "scotus/1"

        fetcher.fetched.clear()
        again = build_opinion_record(
            conn,
            fetcher,
            terms=[2025],
            apply=True,
            max_rows=0,
            write=_writer(conn),
        )
        assert again.rows == 0 and again.already_recorded == 2 and fetcher.fetched == []
        assert conn.execute("SELECT COUNT(*) FROM opinions").fetchone()[0] == 4


def test_a_volume_linked_row_is_skipped_unfetched(_corpus: Path) -> None:
    entry = OpinionListing(
        term=19,
        number="1",
        decided=date(2019, 11, 1),
        docket="18-1",
        name="Old",
        url="https://www.supremecourt.gov/opinions/preliminaryprint/589US1PP_final.pdf#page=5",
        author_code="EK",
    )
    fetcher = _Fetcher([entry])
    reading = opinion_record.read_listing_entry(entry, fetcher)
    assert reading.status == "skipped" and fetcher.fetched == []


def test_a_decree_row_is_skipped_unfetched(_corpus: Path) -> None:
    entry = OpinionListing(
        term=25,
        number="D1",
        decided=date(2026, 3, 2),
        docket="141, Orig.",
        name="Texas v. New Mexico",
        url="https://www.supremecourt.gov/opinions/25pdf/608us1r36d_x.pdf",
        author_code="D",
    )
    fetcher = _Fetcher([entry])
    reading = opinion_record.read_listing_entry(entry, fetcher)
    assert reading.status == "skipped" and fetcher.fetched == []
    assert reading.reason is not None and "decree" in reading.reason


def test_a_listing_failure_is_reported(_corpus: Path) -> None:
    class Down(_Fetcher):
        def listing(self, term: int) -> list[OpinionListing]:
            raise httpx.ConnectError("down")

    with corpus.connect(_corpus) as conn:
        result = build_opinion_record(conn, Down([]), terms=[2025])
    assert result.failures and result.readings == []


# --- withheld from what a cell sees ------------------------------------------------------


def test_the_table_is_created_from_its_ddl_map(tmp_path: Path) -> None:
    with corpus.connect(corpus.corpus_db_path(tmp_path / "corpus")) as conn:
        cols = [r["name"] for r in conn.execute("PRAGMA table_info(opinions)")]
    assert cols == list(corpus.OPINIONS_COLUMN_DDL)


def test_no_retrieval_row_carries_the_opinion_record() -> None:
    """A ``query`` row is a case row: no field of the per-opinion record is on it."""
    record_only = set(corpus.OPINIONS_COLUMN_DDL) - {"case_id", "docket", "case_name"}
    assert not record_only & set(corpus.CorpusRow.model_fields)


def test_only_the_record_s_own_modules_touch_the_table() -> None:
    """No module but the writer, the schema and the lineup reader names the record's tables in SQL.

    The ``opinions``, ``opinion_benches`` and ``opinion_texts`` tables. So no retrieval,
    provisioning or outcome path can read them without this test changing:
    provisioning reaches them only through ``pipeline/authorship.py``'s tally,
    held back from every cell until a re-bless, and scoring only through the
    statpack's authorship section, the baseline feed
    ``pipeline/authorship_rates.py`` rolls up.
    """
    root = Path(__file__).resolve().parents[1] / "src" / "fedcourtsai"
    allowed = {
        "corpus.py",
        "pipeline/opinion_record.py",
        "pipeline/merits_lineups.py",
        "pipeline/authorship.py",
        "pipeline/authorship_rates.py",
    }
    naming = re.compile(r"\b(?:from|into|table|update|exists) opinion(?:s|_benches|_texts)\b")
    touching: set[str] = set()
    for path in root.rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Constant)
                and isinstance(node.value, str)
                and naming.search(" ".join(node.value.split()).lower())
            ):
                touching.add(str(path.relative_to(root)))
    assert touching <= allowed, touching - allowed


def test_an_apply_without_a_writer_is_a_caller_error(_corpus: Path) -> None:
    with corpus.connect(_corpus) as conn, pytest.raises(ValueError, match="writer"):
        build_opinion_record(conn, _Fetcher([]), terms=[2025], apply=True, max_rows=1)


def test_the_docket_filter_reads_an_original_action(_corpus: Path) -> None:
    fetcher = _Fetcher([_listing("D1", "141, Orig."), _listing("1", "25-1")])
    with corpus.connect(_corpus) as conn:
        result = build_opinion_record(conn, fetcher, terms=[2025], dockets=["141, Orig."])
    assert [r.listing_number for r in result.readings] == ["D1"]


# --- the command ---------------------------------------------------------------------

runner = CliRunner()


def _cli(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, *args: str) -> Any:
    monkeypatch.setenv("FEDCOURTS_CORPUS_ROOT", str(tmp_path / "corpus"))
    monkeypatch.setenv("FEDCOURTS_DATA_ROOT", str(tmp_path / "data"))
    return runner.invoke(app, ["backfill-opinion-record", *args])


@pytest.mark.parametrize(
    ("args", "message"),
    [
        (("--apply",), "requires an explicit --max-rows"),
        (("--apply", "--max-rows", "5", "--cache-dir", "x"), "dev cache"),
        (("--first-term", "2025", "--last-term", "2024"), "must not exceed"),
    ],
)
def test_the_command_refuses_misuse(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, args: tuple[str, ...], message: str
) -> None:
    result = _cli(tmp_path, monkeypatch, *args)
    assert result.exit_code == 2
    assert message in " ".join(result.output.split())


def test_the_command_fails_loud_when_the_corpus_is_absent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    result = _cli(tmp_path, monkeypatch)
    assert result.exit_code == 1
    assert "corpus database is missing" in " ".join(result.output.split())


def test_the_dry_run_leaves_the_blob_byte_identical(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A blob written before the table existed is read, not migrated."""
    path = corpus.corpus_db_path(tmp_path / "corpus")
    path.parent.mkdir(parents=True)
    raw = sqlite3.connect(path)
    raw.execute("CREATE TABLE cases (case_id TEXT, court TEXT, docket_number TEXT)")
    raw.execute("INSERT INTO cases VALUES ('scotus/1', 'scotus', '25-1')")
    raw.commit()
    raw.close()
    before = path.read_bytes()
    monkeypatch.setattr(OpinionFetcher, "listing", lambda self, term: [_listing("1", "25-1")])
    monkeypatch.setattr(OpinionFetcher, "opinion", lambda self, url: b"%PDF")
    monkeypatch.setattr(opinion_record, "read_document", _reading)
    result = _cli(tmp_path, monkeypatch)
    assert result.exit_code == 0, result.output
    assert path.read_bytes() == before
    readings = json.loads(result.stdout)
    assert readings[0]["case_id"] == "scotus/1"
    assert "2 opinion row(s), 1 bench row(s)" in result.output


# --- the credential split: projection, plan, apply ------------------------------------


def _split_plan(db: Path, fetcher: _Fetcher, tmp_path: Path) -> Path:
    """The read-only projection and the corpus-free read, through files as the jobs pass them."""
    projection_file = tmp_path / "handoff" / "projection.json"
    with corpus.connect_local_unmigrated(db) as ro:
        write_handoff(projection_file, opinion_record.opinion_record_projection(ro, terms=[2025]))
    projection = read_handoff(projection_file, opinion_record.OpinionRecordProjection)
    recorded = opinion_record.projected_recorded(projection, terms=[2025])
    dry = opinion_record.read_opinion_record(
        fetcher,
        terms=[2025],
        recorded=recorded,
        rebench=opinion_record.projected_rebench(projection),
        retext=opinion_record.projected_retext(projection),
    )
    plan_file = tmp_path / "handoff" / "plan.json"
    write_handoff(plan_file, opinion_record.opinion_record_plan(dry))
    return plan_file


def _apply(db: Path, plan_file: Path, *, max_rows: int) -> opinion_record.OpinionRecordResult:
    plan = read_handoff(plan_file, opinion_record.OpinionRecordPlan)
    with corpus.connect(db) as conn:
        return opinion_record.apply_opinion_record_plan(
            conn,
            plan,
            terms=[2025],
            apply=True,
            max_rows=max_rows,
            write=_writer(conn),
        )


def _rows(db: Path) -> list[dict[str, Any]]:
    with corpus.connect(db) as conn:
        return [
            {k: v for k, v in dict(row).items() if k != "read_at"}
            for row in conn.execute("SELECT * FROM opinions ORDER BY listing_number, position")
        ]


def test_the_split_inserts_what_the_one_process_apply_inserts(
    _corpus: Path, tmp_path: Path
) -> None:
    listing = [_listing("1", "25-1"), _listing("2", "25-2")]
    plan_file = _split_plan(_corpus, _Fetcher(listing), tmp_path)
    plan = read_handoff(plan_file, opinion_record.OpinionRecordPlan)
    assert [r.case_id for r in plan.readings] == [None, None]

    refused = _apply(_corpus, plan_file, max_rows=3)
    assert refused.refused and _rows(_corpus) == []
    done = _apply(_corpus, plan_file, max_rows=8)
    assert done.applied and done.inserted == 4 and done.benches_inserted == 2
    # The writer resolved the case id from its own corpus.
    assert {r["case_id"] for r in _rows(_corpus)} == {"scotus/1", None}

    one = corpus.corpus_db_path(tmp_path / "one" / "corpus")
    with corpus.connect(one) as conn:
        conn.execute(
            "INSERT INTO cases (case_id, court, docket_number) "
            + "VALUES ('scotus/1', 'scotus', '25-1')"
        )
        conn.commit()
        build_opinion_record(
            conn,
            _Fetcher(listing),
            terms=[2025],
            apply=True,
            max_rows=8,
            write=_writer(conn),
        )
    assert _rows(_corpus) == _rows(one)

    # Re-applying the same plan is fill-only: every document is now recorded.
    again = _apply(_corpus, plan_file, max_rows=0)
    assert again.rows == 0 and again.already_recorded == 2 and not again.refused


def test_the_projection_spares_the_parse_every_recorded_document(
    _corpus: Path, tmp_path: Path
) -> None:
    listing = [_listing("1", "25-1"), _listing("2", "25-2")]
    _apply(_corpus, _split_plan(_corpus, _Fetcher(listing[:1]), tmp_path / "a"), max_rows=4)
    fetcher = _Fetcher(listing)
    plan_file = _split_plan(_corpus, fetcher, tmp_path / "b")
    assert fetcher.fetched == [listing[1].url]
    plan = read_handoff(plan_file, opinion_record.OpinionRecordPlan)
    assert plan.already_recorded == 1 and [r.listing_number for r in plan.readings] == ["2"]


def _mutate(plan: dict[str, Any], change: str) -> None:  # noqa: PLR0912 - one branch per tamper
    reading = plan["readings"][0]
    opinion = reading["opinions"][0]
    if change == "case-id":
        reading["case_id"] = "scotus/999"
    elif change == "off-host":
        reading["url"] = "https://example.com/opinions/25pdf/25-1_x.pdf"
    elif change == "dockets":
        reading["dockets"] = ["25-999"]
    elif change == "unknown-justice":
        opinion["author"] = "Mallory"
    elif change == "positions":
        opinion["position"] = 3
    elif change == "footnotes":
        opinion["footnote_words"] = opinion["words"] + 1
    elif change == "duplicate":
        plan["readings"].append(dict(reading))
    elif change == "term":
        reading["term"] = 2019
    elif change == "plan-terms":
        plan["terms"] = [2024]
    elif change == "refused-with-rows":
        reading["status"] = "refused"
    elif change == "listing-number":
        reading["listing_number"] = "1; DROP TABLE"
    elif change == "per-curiam-author":
        opinion["kind"] = "per_curiam"
    elif change == "extra-field":
        opinion["note"] = "x"
    elif change == "format":
        plan["format"] = "fedcourts/vote-stamp-plan"


@pytest.mark.parametrize(
    "change",
    [
        "case-id",
        "off-host",
        "dockets",
        "unknown-justice",
        "positions",
        "footnotes",
        "duplicate",
        "term",
        "plan-terms",
        "refused-with-rows",
        "listing-number",
        "per-curiam-author",
        "extra-field",
        "format",
    ],
)
def test_a_tampered_or_malformed_plan_is_refused_whole(
    _corpus: Path, tmp_path: Path, change: str
) -> None:
    plan_file = _split_plan(_corpus, _Fetcher([_listing("1", "25-1")]), tmp_path)
    raw = json.loads(plan_file.read_text())
    _mutate(raw, change)
    plan_file.write_text(json.dumps(raw))
    with pytest.raises(HandoffRefused):
        _apply(_corpus, plan_file, max_rows=10)
    assert _rows(_corpus) == []


def test_an_oversized_or_missing_handoff_is_refused(tmp_path: Path) -> None:
    big = tmp_path / "big.json"
    big.write_text("{}")
    with pytest.raises(HandoffRefused, match="cap"):
        read_handoff(big, opinion_record.OpinionRecordPlan, max_bytes=1)
    with pytest.raises(HandoffRefused, match="cannot be read"):
        read_handoff(tmp_path / "absent.json", opinion_record.OpinionRecordPlan)


def test_the_command_runs_the_split_end_to_end(
    _corpus: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(OpinionFetcher, "listing", lambda self, term: [_listing("1", "25-1")])
    monkeypatch.setattr(OpinionFetcher, "opinion", lambda self, url: b"%PDF")
    projection, plan = tmp_path / "p.json", tmp_path / "plan.json"
    emitted = _cli(tmp_path, monkeypatch, "--emit-corpus-projection", str(projection))
    assert emitted.exit_code == 0, emitted.output
    # The parse job has no corpus at all.
    monkeypatch.setenv("FEDCOURTS_CORPUS_ROOT", str(tmp_path / "nowhere"))
    monkeypatch.setenv("FEDCOURTS_DATA_ROOT", str(tmp_path / "data"))
    planned = runner.invoke(
        app,
        ["backfill-opinion-record", "--projection", str(projection), "--plan-out", str(plan)],
    )
    assert planned.exit_code == 0, planned.output
    assert (
        "would insert 4 row(s) — 2 opinion row(s), 1 bench row(s), 1 text row(s)" in planned.output
    )
    applied = _cli(tmp_path, monkeypatch, "--from-plan", str(plan), "--apply", "--max-rows", "4")
    assert applied.exit_code == 0, applied.output
    assert "inserted 4 of 4" in applied.output
    for args in (
        ("--projection", str(projection), "--apply", "--max-rows", "2"),
        ("--from-plan", str(plan), "--projection", str(projection)),
        ("--emit-corpus-projection", str(projection), "--apply", "--max-rows", "2"),
    ):
        assert _cli(tmp_path, monkeypatch, *args).exit_code == 2, args


# --- who sat: the bench row ---------------------------------------------------------


def _seated(entry: OpinionListing, data: bytes) -> OpinionDocumentReading:
    """The fixture reading, seated on the full bench with Jackson taking no part."""
    return _reading(entry, data).model_copy(
        update={"bench": list(BENCH), "took_no_part": ["Jackson"]}
    )


def _benches(db: Path) -> dict[str, tuple[Any, Any]]:
    with corpus.connect(db) as conn:
        return {
            row["listing_number"]: (
                None if row["bench"] is None else json.loads(row["bench"]),
                None if row["took_no_part"] is None else json.loads(row["took_no_part"]),
            )
            for row in conn.execute("SELECT * FROM opinion_benches")
        }


def _build(db: Path, fetcher: _Fetcher, *, max_rows: int = 100) -> Any:
    with corpus.connect(db) as conn:
        return build_opinion_record(
            conn,
            fetcher,
            terms=[2025],
            apply=True,
            max_rows=max_rows,
            write=_writer(conn),
        )


def test_participation_is_read_off_a_complete_lineup() -> None:
    lineup = lineup_from_writings(
        court="scotus",
        grammar="test",
        grammar_version=1,
        bench=BENCH,
        writings=[
            Writing(
                WritingKind.opinion_of_the_court,
                "Kagan",
                tuple(Join(j) for j in BENCH if j not in {"Kagan", "Jackson"}),
            )
        ],
        took_no_part=["Jackson"],
        quorum=6,
    )
    assert lineup.complete
    assert opinion_record.participation(lineup) == {
        "bench": list(BENCH),
        "took_no_part": ["Jackson"],
    }


def test_a_signed_decision_records_who_sat(_corpus: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(opinion_record, "read_document", _seated)
    done = _build(_corpus, _Fetcher([_listing("1", "25-1")]), max_rows=4)
    assert done.applied and (done.inserted, done.benches_inserted) == (2, 1)
    assert _benches(_corpus) == {"1": (list(BENCH), ["Jackson"])}


def test_an_unobserved_bench_is_a_null_row_and_still_completes_the_document(
    _corpus: Path,
) -> None:
    fetcher = _Fetcher([_listing("1", "25-1")])
    _build(_corpus, fetcher)
    assert _benches(_corpus) == {"1": (None, None)}
    fetcher.fetched.clear()
    again = _build(_corpus, fetcher, max_rows=0)
    assert again.already_recorded == 1 and fetcher.fetched == []


def test_a_recorded_signed_decision_is_read_once_more_for_its_bench(
    _corpus: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(opinion_record, "read_document", _seated)
    fetcher = _Fetcher([_listing("1", "25-1")])
    _build(_corpus, fetcher)
    before = _rows(_corpus)
    with corpus.connect(_corpus) as conn:  # a record written before the bench table
        conn.execute("DELETE FROM opinion_benches")
        conn.commit()
    fetcher.fetched.clear()
    refill = _build(_corpus, fetcher, max_rows=1)
    assert fetcher.fetched == [_listing("1", "25-1").url]
    assert (refill.rows, refill.benches, refill.benches_inserted) == (0, 1, 1)
    assert _rows(_corpus) == before
    assert _benches(_corpus) == {"1": (list(BENCH), ["Jackson"])}
    fetcher.fetched.clear()
    _build(_corpus, fetcher, max_rows=0)
    assert fetcher.fetched == []


def test_a_re_read_that_reads_other_writings_records_no_bench(
    _corpus: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fetcher = _Fetcher([_listing("1", "25-1")])
    _build(_corpus, fetcher)
    with corpus.connect(_corpus) as conn:
        conn.execute("DELETE FROM opinion_benches")
        conn.commit()

    def other(entry: OpinionListing, data: bytes) -> OpinionDocumentReading:
        reading = _seated(entry, data)
        dissent = reading.opinions[1].model_copy(update={"joins": []})
        return reading.model_copy(update={"opinions": [reading.opinions[0], dissent]})

    monkeypatch.setattr(opinion_record, "read_document", other)
    result = _build(_corpus, fetcher)
    assert (result.rows, result.benches, result.texts) == (0, 1, 0)
    assert len(result.reread_conflicts) == 1
    # A null row: read, and participation not observed for the stored writings.
    assert _benches(_corpus) == {"1": (None, None)}
    fetcher.fetched.clear()
    _build(_corpus, fetcher, max_rows=0)
    assert fetcher.fetched == []  # so it is not read again


def test_a_per_curiam_takes_no_bench_row_and_is_not_read_again(
    _corpus: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def per_curiam(entry: OpinionListing, data: bytes) -> OpinionDocumentReading:
        lead = OpinionEntry(
            position=1,
            kind=WritingKind.per_curiam,
            author=None,
            header="PER CURIAM.",
            **_texted(10, 0),
        )
        return opinion_record._base(
            entry,
            status="read",
            source_format="slip",
            lineup="scotus-opinion-headers/1",
            opinions=[lead],
        )

    monkeypatch.setattr(opinion_record, "read_document", per_curiam)
    fetcher = _Fetcher([_listing("1", "25-1")])
    first = _build(_corpus, fetcher, max_rows=2)
    assert (first.inserted, first.benches_inserted, first.texts_inserted) == (1, 0, 1)
    fetcher.fetched.clear()
    _build(_corpus, fetcher, max_rows=0)
    assert fetcher.fetched == [] and _benches(_corpus) == {}


def test_the_projection_leaves_a_signed_decision_without_a_bench_row_off(
    _corpus: Path, tmp_path: Path
) -> None:
    _build(_corpus, _Fetcher([_listing("1", "25-1")]))
    with corpus.connect(_corpus) as conn:
        assert opinion_record.complete_documents(conn) == {(2025, "1")}
        conn.execute("DELETE FROM opinion_benches")
        conn.commit()
        assert recorded_documents(conn) == {(2025, "1")}
        assert opinion_record.complete_documents(conn) == set()
        assert opinion_record.opinion_record_projection(conn, terms=[2025]).recorded == []


@pytest.mark.parametrize(
    ("bench", "absent"),
    [
        (list(BENCH), None),  # half a bench
        ([*BENCH, "Mallory"], []),  # off the roster
        (list(BENCH), ["Alito"]),  # took no part, yet signs the dissent
        ([*BENCH, "Kagan"], []),  # a Justice twice
        (list(BENCH[:8]), ["Jackson"]),  # absent from a bench they are not on
    ],
)
def test_a_planned_bench_the_reader_cannot_produce_is_refused(
    _corpus: Path, tmp_path: Path, bench: list[str], absent: list[str] | None
) -> None:
    plan_file = _split_plan(_corpus, _Fetcher([_listing("1", "25-1")]), tmp_path)
    raw = json.loads(plan_file.read_text())
    raw["readings"][0]["bench"] = bench
    raw["readings"][0]["took_no_part"] = absent
    plan_file.write_text(json.dumps(raw))
    with pytest.raises(HandoffRefused, match=r"bench|sign"):
        _apply(_corpus, plan_file, max_rows=10)
    assert _rows(_corpus) == []


def test_the_split_dry_run_counts_only_the_bench_rows_of_a_re_read(
    _corpus: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(opinion_record, "read_document", _seated)
    listing = [_listing("1", "25-1"), _listing("2", "25-2")]
    _build(_corpus, _Fetcher(listing[:1]))
    with corpus.connect(_corpus) as conn:
        conn.execute("DELETE FROM opinion_benches")
        conn.commit()
        assert opinion_record.rebench_documents(conn) == {(2025, "1")}
    plan_file = _split_plan(_corpus, _Fetcher(listing), tmp_path)
    projection = read_handoff(
        tmp_path / "handoff" / "projection.json", opinion_record.OpinionRecordProjection
    )
    rebench = opinion_record.projected_rebench(projection)
    plan = read_handoff(plan_file, opinion_record.OpinionRecordPlan)
    dry = opinion_record.read_opinion_record(
        _Fetcher(listing), terms=[2025], recorded=set(), rebench=rebench
    )
    # Document 1's two opinion rows and its text are stored: only its bench row is new.
    assert (dry.rows, dry.benches, dry.texts) == (2, 2, 1)
    done = _apply(_corpus, plan_file, max_rows=5)
    assert done.applied and (done.inserted, done.benches_inserted, done.texts_inserted) == (2, 2, 1)
    assert len(plan.readings) == 2


def test_a_planned_bench_off_the_seat_roster_is_refused(_corpus: Path, tmp_path: Path) -> None:
    plan_file = _split_plan(_corpus, _Fetcher([_listing("1", "25-1")]), tmp_path)
    raw = json.loads(plan_file.read_text())
    raw["readings"][0]["bench"] = [j for j in BENCH if j != "Jackson"] + ["Breyer"]
    raw["readings"][0]["took_no_part"] = ["Breyer"]
    plan_file.write_text(json.dumps(raw))
    with pytest.raises(HandoffRefused, match="seat roster"):
        _apply(_corpus, plan_file, max_rows=10)


def test_an_honest_planned_bench_is_applied(_corpus: Path, tmp_path: Path) -> None:
    plan_file = _split_plan(_corpus, _Fetcher([_listing("1", "25-1")]), tmp_path)
    raw = json.loads(plan_file.read_text())
    raw["readings"][0]["bench"] = list(BENCH)
    raw["readings"][0]["took_no_part"] = ["Jackson"]
    plan_file.write_text(json.dumps(raw))
    done = _apply(_corpus, plan_file, max_rows=4)
    assert done.applied and _benches(_corpus) == {"1": (list(BENCH), ["Jackson"])}


# --- the standing sweep -------------------------------------------------------------


def _decided(number: str, docket: str, day: date) -> OpinionListing:
    return OpinionListing(
        term=25,
        number=number,
        decided=day,
        docket=docket,
        name=f"Case {number}",
        url=f"https://www.supremecourt.gov/opinions/25pdf/{docket}_x.pdf",
        author_code="EK",
    )


def test_a_sweep_slice_reads_the_newest_decisions_and_defers_the_rest(_corpus: Path) -> None:
    rows = [
        _decided("1", "25-1", date(2026, 3, 4)),
        _decided("2", "25-2", date(2026, 6, 30)),
        _decided("3", "25-3", date(2026, 5, 1)),
    ]
    fetcher = _Fetcher(rows)
    result = opinion_record.read_opinion_record(
        fetcher, terms=[2025], recorded={(2025, "3")}, max_documents=1
    )
    assert [r.listing_number for r in result.readings] == ["2"]
    assert result.deferred == 1 and result.already_recorded == 1 and result.listed == 3
    assert fetcher.fetched == [rows[1].url]
    whole = opinion_record.read_opinion_record(_Fetcher(rows), terms=[2025], recorded=set())
    assert whole.deferred == 0 and len(whole.readings) == 3


def test_a_sweep_plan_above_its_slice_is_refused_and_its_class_counts_the_deferred() -> None:
    plan = opinion_record.OpinionRecordPlan(
        terms=[2025], listed=40, already_recorded=10, failures=[], readings=[]
    )
    assert opinion_record.sweep_class(plan, cap=5) == 30
    refused = opinion_record._base(_listing("1", "25-1"), status="refused", reason="no text")
    skipped = opinion_record._base(_listing("2", "25-2"), status="skipped", reason="volume")
    # A skip is not a fetch, so it takes no slot of the slice.
    assert opinion_record.sweep_class(
        plan.model_copy(update={"readings": [refused, skipped]}), cap=1
    )
    two = plan.model_copy(update={"readings": [refused, refused]})
    with pytest.raises(HandoffRefused, match="above the sweep's slice of 1"):
        opinion_record.sweep_class(two, cap=1)


@pytest.mark.parametrize(
    ("args", "message"),
    [
        (("--sweep", "--first-term", "2025", "--projection", "p"), "takes no --first-term"),
        (("--sweep", "--docket", "25-1", "--projection", "p"), "takes no --first-term"),
        (("--sweep", "--from-plan", "p", "--apply", "--max-rows", "5"), "takes no --max-rows"),
        (("--sweep",), "--sweep runs split"),
        (("--sweep", "--apply"), "--sweep runs split"),
    ],
)
def test_the_sweep_refuses_what_it_does_not_combine_with(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, args: tuple[str, ...], message: str
) -> None:
    result = _cli(tmp_path, monkeypatch, *args)
    assert result.exit_code == 2
    assert message in " ".join(result.output.split())


def test_the_sweep_runs_the_split_over_the_current_and_previous_term(
    _corpus: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("fedcourtsai.cli.october_term_year", lambda day: 2026)
    seen: list[int] = []

    def listing(self: object, term: int) -> list[OpinionListing]:
        seen.append(term)
        return [_listing("1", "25-1")] if term == 25 else []

    monkeypatch.setattr(OpinionFetcher, "listing", listing)
    monkeypatch.setattr(OpinionFetcher, "opinion", lambda self, url: b"%PDF")
    projection, plan = tmp_path / "p.json", tmp_path / "plan.json"
    emitted = _cli(tmp_path, monkeypatch, "--sweep", "--emit-corpus-projection", str(projection))
    assert emitted.exit_code == 0, emitted.output
    assert "OT2025-OT2026" in emitted.output
    planned = _cli(
        tmp_path, monkeypatch, "--sweep", "--projection", str(projection), "--plan-out", str(plan)
    )
    assert planned.exit_code == 0, planned.output
    assert seen == [25, 26]
    applied = _cli(tmp_path, monkeypatch, "--sweep", "--from-plan", str(plan), "--apply")
    assert applied.exit_code == 0, applied.output
    assert "inserted 4 of 4" in applied.output
    assert "would fill 1; filled 1; remaining 0 (cap 15)" in applied.output
    # A plan read for other Terms is not this sweep's.
    monkeypatch.setattr("fedcourtsai.cli.october_term_year", lambda day: 2027)
    stale = _cli(tmp_path, monkeypatch, "--sweep", "--from-plan", str(plan), "--apply")
    assert stale.exit_code == 1 and "refusing the handoff whole" in stale.output


def test_the_sweep_writes_nothing_for_a_class_above_its_ceiling(
    _corpus: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("fedcourtsai.cli.october_term_year", lambda day: 2026)
    plan = tmp_path / "plan.json"
    write_handoff(
        plan,
        opinion_record.OpinionRecordPlan(
            terms=[2025, 2026], listed=500, already_recorded=0, failures=[], readings=[]
        ),
    )
    result = _cli(tmp_path, monkeypatch, "--sweep", "--from-plan", str(plan), "--apply")
    assert result.exit_code == 1
    text = " ".join(result.output.split())
    assert "would fill 500; filled 0; remaining 500" in text
    assert "above its ceiling of 200" in text
    assert _rows(_corpus) == []


def test_the_sweep_apply_refuses_rows_beyond_its_per_document_bound(
    _corpus: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("fedcourtsai.cli.october_term_year", lambda day: 2026)
    monkeypatch.setattr(
        OpinionFetcher, "listing", lambda self, term: [_listing("1", "25-1")] if term == 25 else []
    )
    monkeypatch.setattr(OpinionFetcher, "opinion", lambda self, url: b"%PDF")
    projection, plan = tmp_path / "p.json", tmp_path / "plan.json"
    emitted = _cli(tmp_path, monkeypatch, "--sweep", "--emit-corpus-projection", str(projection))
    assert emitted.exit_code == 0, emitted.output
    planned = _cli(
        tmp_path, monkeypatch, "--sweep", "--projection", str(projection), "--plan-out", str(plan)
    )
    assert planned.exit_code == 0, planned.output
    monkeypatch.setattr(opinion_record, "SWEEP_ROWS_PER_DOCUMENT", 0)
    refused = _cli(tmp_path, monkeypatch, "--sweep", "--from-plan", str(plan), "--apply")
    assert refused.exit_code == 1
    assert "refusing to insert 4 rows (the sweep's 0" in " ".join(refused.output.split())
    assert _rows(_corpus) == []


def test_a_sweep_slice_rotates_its_last_third_and_spends_no_slot_on_a_skip() -> None:
    rows = [_decided(str(n), f"25-{n}", date(2026, 6, n)) for n in range(1, 7)]
    volume = OpinionListing(
        term=25,
        number="V",
        decided=date(2026, 6, 30),
        docket="25-99",
        name="Volume",
        url="https://www.supremecourt.gov/opinions/preliminaryprint/25-01.pdf",
        author_code="",
    )
    assert volume.volume_linked

    def numbers(rotation: int) -> list[str]:
        result = opinion_record.read_opinion_record(
            _Fetcher([volume, *rows]),
            terms=[2025],
            recorded=set(),
            max_documents=3,
            rotation=rotation,
        )
        assert result.deferred == 3
        return [r.listing_number for r in result.readings]

    # The skip, the two newest decisions, then one older row turned per window.
    assert numbers(0) == ["V", "6", "5", "4"]
    assert numbers(1) == ["V", "6", "5", "3"]
    assert numbers(4) == ["V", "6", "5", "4"]


def test_the_sweep_ledger_goes_to_stderr_beside_the_counts(
    _corpus: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The workflow swaps the streams and keeps stderr's ledger lines for the run summary."""
    monkeypatch.setattr("fedcourtsai.cli.october_term_year", lambda day: 2026)
    plan = tmp_path / "plan.json"
    write_handoff(
        plan,
        opinion_record.OpinionRecordPlan(
            terms=[2025, 2026], listed=4, already_recorded=4, failures=[], readings=[]
        ),
    )
    result = _cli(tmp_path, monkeypatch, "--sweep", "--from-plan", str(plan), "--apply")
    assert result.exit_code == 0, result.output
    assert "sweep ledger" in result.stderr and "sweep ledger" not in result.stdout
    assert json.loads(result.stdout) == []


# --- the text: each writing's words, in the content store -------------------------------


def _texts(db: Path) -> dict[str, dict[str, Any]]:
    with corpus.connect(db) as conn:
        return {
            row["listing_number"]: dict(row) for row in conn.execute("SELECT * FROM opinion_texts")
        }


def test_each_read_document_s_writings_are_stored_and_pointed_at(
    _corpus: Path, _store: casestore.InMemoryObjectTransport
) -> None:
    done = _build(_corpus, _Fetcher([_listing("1", "25-1")]))
    assert (done.texts, done.texts_inserted) == (1, 1)
    row = _texts(_corpus)["1"]
    assert row["text_rule"] == "scotus-opinion-text/3"
    assert row["object_key"].startswith("scotus/opinions/OT2025/1-")
    body = casestore.read_pinned(_store, row["object_key"], row["digest"])
    assert body is not None and len(body) == row["bytes"]
    stored = opinion_record.OpinionText.model_validate_json(body)
    assert [w.author for w in stored.writings] == ["Kagan", "Alito"]
    assert stored.writings[0].text == " ".join(["word"] * 90)
    assert stored.writings[0].footnotes == " ".join(["note"] * 10)
    assert stored.document_url == _listing("1", "25-1").url


def test_a_recorded_document_is_read_once_more_for_its_text(
    _corpus: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(opinion_record, "read_document", _seated)
    fetcher = _Fetcher([_listing("1", "25-1")])
    _build(_corpus, fetcher)
    before, benches = _rows(_corpus), _benches(_corpus)
    with corpus.connect(_corpus) as conn:  # a record written before the text table
        conn.execute("DELETE FROM opinion_texts")
        conn.commit()
        assert opinion_record.retext_documents(conn) == {(2025, "1")}
        assert opinion_record.rebench_documents(conn) == set()
        projection = opinion_record.opinion_record_projection(conn, terms=[2025])
    assert projection.recorded == [] and projection.rebench == []
    assert [d.listing_number for d in projection.retext] == ["1"]
    fetcher.fetched.clear()
    refill = _build(_corpus, fetcher, max_rows=1)
    assert fetcher.fetched == [_listing("1", "25-1").url]
    assert (refill.rows, refill.benches, refill.texts, refill.texts_inserted) == (0, 0, 1, 1)
    assert _rows(_corpus) == before and _benches(_corpus) == benches
    assert _texts(_corpus)["1"]["object_key"] is not None
    fetcher.fetched.clear()
    _build(_corpus, fetcher, max_rows=0)
    assert fetcher.fetched == []


def test_the_split_dry_run_counts_only_the_text_row_of_a_re_read(
    _corpus: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(opinion_record, "read_document", _seated)
    listing = [_listing("1", "25-1"), _listing("2", "25-2")]
    _build(_corpus, _Fetcher(listing[:1]))
    with corpus.connect(_corpus) as conn:
        conn.execute("DELETE FROM opinion_texts")
        conn.commit()
    plan_file = _split_plan(_corpus, _Fetcher(listing), tmp_path)
    projection = read_handoff(
        tmp_path / "handoff" / "projection.json", opinion_record.OpinionRecordProjection
    )
    dry = opinion_record.read_opinion_record(
        _Fetcher(listing),
        terms=[2025],
        recorded=set(),
        rebench=opinion_record.projected_rebench(projection),
        retext=opinion_record.projected_retext(projection),
    )
    # Document 1's opinion rows and bench are stored: only its text row is new.
    assert (dry.rows, dry.benches, dry.texts) == (2, 1, 2)
    done = _apply(_corpus, plan_file, max_rows=5)
    assert (done.inserted, done.benches_inserted, done.texts_inserted) == (2, 1, 2)


def test_a_re_read_that_reads_other_writings_stores_no_text(
    _corpus: Path, _store: casestore.InMemoryObjectTransport, monkeypatch: pytest.MonkeyPatch
) -> None:
    fetcher = _Fetcher([_listing("1", "25-1")])
    _build(_corpus, fetcher)
    with corpus.connect(_corpus) as conn:
        conn.execute("DELETE FROM opinion_texts")
        conn.commit()
    _store.objects.clear()

    def other(entry: OpinionListing, data: bytes) -> OpinionDocumentReading:
        reading = _reading(entry, data)
        dissent = reading.opinions[1].model_copy(update={"joins": []})
        return reading.model_copy(update={"opinions": [reading.opinions[0], dissent]})

    monkeypatch.setattr(opinion_record, "read_document", other)
    result = _build(_corpus, fetcher)
    assert (result.rows, result.benches, result.texts) == (0, 0, 1)
    assert len(result.reread_conflicts) == 1
    # A null row: read, and no text stored for writings other than the stored ones.
    row = _texts(_corpus)["1"]
    assert (row["object_key"], row["digest"], row["bytes"]) == (None, None, None)
    assert _store.objects == {}
    fetcher.fetched.clear()
    _build(_corpus, fetcher, max_rows=0)
    assert fetcher.fetched == []


def test_with_no_store_a_text_is_kept_nowhere_and_stays_owed(_corpus: Path) -> None:
    casestore.set_active_transport(None)
    fetcher = _Fetcher([_listing("1", "25-1")])
    done = _build(_corpus, fetcher)
    assert (done.inserted, done.texts, done.texts_inserted) == (2, 1, 0)
    assert _texts(_corpus) == {}
    with corpus.connect(_corpus) as conn:
        assert opinion_record.retext_documents(conn) == {(2025, "1")}


def test_a_store_failure_inserts_no_row(_corpus: Path) -> None:
    class Down(casestore.InMemoryObjectTransport):
        def put(self, key: str, body: bytes, *, if_absent: bool = False) -> None:
            raise OSError("store down")

    casestore.set_active_transport(Down())
    with pytest.raises(OSError, match="store down"):
        _build(_corpus, _Fetcher([_listing("1", "25-1")]))
    assert _rows(_corpus) == [] and _texts(_corpus) == {}


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("text", None, "carries no text"),
        ("footnotes", None, "carries no text"),
        ("text", "word word", "does not count to its words"),
        ("footnotes", "note", "does not count to its footnote words"),
        ("text", "word\u0000", "NUL"),
    ],
)
def test_a_planned_text_its_counts_do_not_recount_is_refused(
    _corpus: Path, tmp_path: Path, field: str, value: str | None, message: str
) -> None:
    plan_file = _split_plan(_corpus, _Fetcher([_listing("1", "25-1")]), tmp_path)
    raw = json.loads(plan_file.read_text())
    raw["readings"][0]["opinions"][0][field] = value
    plan_file.write_text(json.dumps(raw))
    with pytest.raises(HandoffRefused, match=message):
        _apply(_corpus, plan_file, max_rows=10)
    assert _rows(_corpus) == []


def test_a_document_whose_text_does_not_recount_is_refused(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(opinion_record, "_text_problem", lambda opinion: "is off by one")
    pages = [
        _SYLLABUS,
        _caption("Opinion", "  PER CURIAM.\n  The judgment is reversed."),
    ]
    monkeypatch.setattr(
        opinion_record,
        "extract_pdf_text",
        lambda data, char_cap: type("T", (), {"text": "x", "truncated": False})(),
    )
    monkeypatch.setattr(opinion_record, "is_preliminary_print", lambda data: False)

    class Page:
        def __init__(self, text: str) -> None:
            self.text = text

        def extract_text(self, **kwargs: object) -> str:
            return self.text

    class Reader:
        def __init__(self, stream: object) -> None:
            self.pages = [Page(page) for page in pages]

    monkeypatch.setattr(opinion_record, "PdfReader", Reader)
    entry = dataclasses.replace(_listing("1", "25-1"), author_code="PC")
    reading = opinion_record.read_document(entry, b"%PDF")
    assert reading.status == "refused" and reading.reason == "opinion 1 is off by one"


def test_the_printed_readings_leave_the_texts_to_the_plan(
    _corpus: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(OpinionFetcher, "listing", lambda self, term: [_listing("1", "25-1")])
    monkeypatch.setattr(OpinionFetcher, "opinion", lambda self, url: b"%PDF")
    plan = tmp_path / "plan.json"
    projection = tmp_path / "p.json"
    assert _cli(tmp_path, monkeypatch, "--emit-corpus-projection", str(projection)).exit_code == 0
    planned = _cli(tmp_path, monkeypatch, "--projection", str(projection), "--plan-out", str(plan))
    assert planned.exit_code == 0, planned.output
    printed = json.loads(planned.stdout)
    assert printed[0]["opinions"][0]["words"] == 100
    assert "text" not in printed[0]["opinions"][0]
    assert "footnotes" not in printed[0]["opinions"][0]
    written = read_handoff(plan, opinion_record.OpinionRecordPlan)
    assert written.readings[0].opinions[0].text == " ".join(["word"] * 90)


def test_a_planned_listing_number_with_a_trailing_newline_is_refused(
    _corpus: Path, tmp_path: Path
) -> None:
    plan_file = _split_plan(_corpus, _Fetcher([_listing("1", "25-1")]), tmp_path)
    raw = json.loads(plan_file.read_text())
    raw["readings"][0]["listing_number"] = "1\n"
    plan_file.write_text(json.dumps(raw))
    with pytest.raises(HandoffRefused, match="malformed listing number"):
        _apply(_corpus, plan_file, max_rows=10)


def test_a_re_read_that_counts_other_words_stores_no_text(
    _corpus: Path, _store: casestore.InMemoryObjectTransport, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Same writings, other counts: the text is not the one the stored rows were counted over."""
    fetcher = _Fetcher([_listing("1", "25-1")])
    _build(_corpus, fetcher)
    with corpus.connect(_corpus) as conn:
        conn.execute("DELETE FROM opinion_texts")
        conn.commit()
    _store.objects.clear()

    def recounted(entry: OpinionListing, data: bytes) -> OpinionDocumentReading:
        reading = _reading(entry, data)
        dissent = reading.opinions[1].model_copy(update=_texted(51, 0))
        return reading.model_copy(update={"opinions": [reading.opinions[0], dissent]})

    monkeypatch.setattr(opinion_record, "read_document", recounted)
    result = _build(_corpus, fetcher)
    assert (result.rows, result.benches, result.texts) == (0, 0, 1)
    assert result.reread_conflicts == [
        "backfill-opinion-record: OT2025 listing row 1: the re-read word counts differ "
        + "from the stored rows, so its text row(s) record none"
    ]
    assert _texts(_corpus)["1"]["object_key"] is None and _store.objects == {}


def test_a_document_owing_both_rows_is_read_once_for_both(
    _corpus: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(opinion_record, "read_document", _seated)
    _build(_corpus, _Fetcher([_listing("1", "25-1")]))
    with corpus.connect(_corpus) as conn:
        conn.execute("DELETE FROM opinion_texts")
        conn.execute("DELETE FROM opinion_benches")
        conn.commit()
    plan_file = _split_plan(_corpus, _Fetcher([_listing("1", "25-1")]), tmp_path)
    plan = read_handoff(plan_file, opinion_record.OpinionRecordPlan)
    assert [r.listing_number for r in plan.readings] == ["1"]
    done = _apply(_corpus, plan_file, max_rows=2)
    assert (done.rows, done.benches, done.texts) == (0, 1, 1)
    assert (done.benches_inserted, done.texts_inserted) == (1, 1)


def test_a_per_curiam_re_read_as_other_writings_gets_a_null_text_row(
    _corpus: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def per_curiam(entry: OpinionListing, data: bytes) -> OpinionDocumentReading:
        lead = OpinionEntry(
            position=1,
            kind=WritingKind.per_curiam,
            author=None,
            header="PER CURIAM.",
            **_texted(10, 0),
        )
        return opinion_record._base(
            entry,
            status="read",
            source_format="slip",
            lineup="scotus-opinion-headers/1",
            opinions=[lead],
        )

    monkeypatch.setattr(opinion_record, "read_document", per_curiam)
    fetcher = _Fetcher([_listing("1", "25-1")])
    _build(_corpus, fetcher)
    with corpus.connect(_corpus) as conn:
        conn.execute("DELETE FROM opinion_texts")
        conn.commit()

    def joined(entry: OpinionListing, data: bytes) -> OpinionDocumentReading:
        reading = per_curiam(entry, data)
        extra = reading.opinions[0].model_copy(
            update={"position": 2, "kind": WritingKind.dissent, "author": "Alito"}
        )
        return reading.model_copy(update={"opinions": [reading.opinions[0], extra]})

    monkeypatch.setattr(opinion_record, "read_document", joined)
    result = _build(_corpus, fetcher)
    assert (result.rows, result.benches, result.texts) == (0, 0, 1)
    assert len(result.reread_conflicts) == 1
    assert _texts(_corpus)["1"]["object_key"] is None and _benches(_corpus) == {}


def test_a_blob_without_the_text_table_reads_every_record_as_owing_its_text(
    tmp_path: Path,
) -> None:
    path = tmp_path / "legacy.db"
    raw = sqlite3.connect(path)
    raw.execute(
        "CREATE TABLE opinions (term INTEGER, listing_number TEXT, position INTEGER, kind TEXT)"
    )
    raw.execute("INSERT INTO opinions VALUES (2025, '1', 1, 'per-curiam')")
    raw.commit()
    raw.close()
    ro = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        assert opinion_record.texted_documents(ro) == set()
        assert opinion_record.retext_documents(ro) == {(2025, "1")}
        assert opinion_record.complete_documents(ro) == set()
    finally:
        ro.close()


def test_a_planned_text_padded_past_its_words_is_refused(_corpus: Path, tmp_path: Path) -> None:
    plan_file = _split_plan(_corpus, _Fetcher([_listing("1", "25-1")]), tmp_path)
    raw = json.loads(plan_file.read_text())
    opinion = raw["readings"][0]["opinions"][1]
    opinion["text"] = opinion["text"] + " " + "." * 5000
    plan_file.write_text(json.dumps(raw))
    with pytest.raises(HandoffRefused, match="more characters than its words"):
        _apply(_corpus, plan_file, max_rows=10)


# --- volumes -------------------------------------------------------------------------


def _volume_pdf(texts: list[str]) -> bytes:
    """A minimal PDF whose i-th page draws ``texts[i]`` (no parens) at its top."""
    writer = PdfWriter()
    font = DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        }
    )
    font_ref = writer._add_object(font)
    for text in texts:
        page = writer.add_blank_page(width=612, height=792)
        stream = DecodedStreamObject()
        stream.set_data(f"BT /F1 12 Tf 50 700 Td ({text}) Tj ET".encode())
        page[NameObject("/Contents")] = writer._add_object(stream)
        page[NameObject("/Resources")] = DictionaryObject(
            {NameObject("/Font"): DictionaryObject({NameObject("/F1"): font_ref})}
        )
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


_VOLUME = "https://www.supremecourt.gov/opinions/preliminaryprint/588US2PP_final.pdf"


def _volume_row(number: str, page: int | None, *, url: str = _VOLUME) -> OpinionListing:
    return OpinionListing(
        term=18,
        number=number,
        decided=date(2019, 6, 27),
        docket=f"18-{number}",
        name=f"Case {number}",
        url=url if page is None else f"{url}#page={page}",
        author_code="R",
    )


class _VolumeFetcher:
    def __init__(self, rows: list[OpinionListing], data: bytes | None) -> None:
        self.rows = rows
        self.data = data
        self.fetched: list[str] = []

    def listing(self, term: int) -> list[OpinionListing]:
        assert term == 18
        return self.rows

    def opinion(self, url: str) -> bytes | None:
        self.fetched.append(url)
        return self.data


# Pages 1 and 3 open a case each; page 5 opens the orders that follow the
# last case, which no listing row links to.
_PAGES = [
    "OCTOBER TERM, 2018 Syllabus FIRST v. CASE",
    "Opinion of the Court",
    "OCTOBER TERM, 2018 Syllabus SECOND v. CASE",
    "Opinion of the Court",
    "OCTOBER TERM, 2018 ORDERS FOR JUNE 28, 2019",
    "ORDERS",
]


def test_case_start_pages_find_the_term_head() -> None:
    reader = PdfReader(io.BytesIO(_volume_pdf(_PAGES)))
    assert opinion_record.case_start_pages(reader) == [1, 3, 5]


def test_a_volume_is_fetched_once_and_each_case_sliced_to_its_own_pages(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: dict[str, tuple[int, str | None]] = {}

    def read(
        entry: OpinionListing, data: bytes, *, volume_format: str | None = None
    ) -> OpinionDocumentReading:
        seen[entry.number] = (len(PdfReader(io.BytesIO(data)).pages), volume_format)
        return opinion_record._base(entry, status="refused", reason="stub")

    monkeypatch.setattr(opinion_record, "read_document", read)
    rows = [_volume_row("1", 1), _volume_row("2", 3)]
    fetcher = _VolumeFetcher(rows, _volume_pdf(_PAGES))
    result = opinion_record.read_opinion_record(fetcher, terms=[2018], recorded=set())
    assert fetcher.fetched == [_VOLUME]
    # The second case stops before the orders' Term head, not at the volume's end.
    assert seen == {
        "1": (2, opinion_record.PRELIMINARY_PRINT_VOLUME),
        "2": (2, opinion_record.PRELIMINARY_PRINT_VOLUME),
    }
    assert [r.status for r in result.readings] == ["refused", "refused"]


def test_a_recorded_neighbour_still_bounds_a_case(monkeypatch: pytest.MonkeyPatch) -> None:
    pages: dict[str, int] = {}

    def read(
        entry: OpinionListing, data: bytes, *, volume_format: str | None = None
    ) -> OpinionDocumentReading:
        del volume_format
        pages[entry.number] = len(PdfReader(io.BytesIO(data)).pages)
        return opinion_record._base(entry, status="refused", reason="stub")

    monkeypatch.setattr(opinion_record, "read_document", read)
    # No Term head on page 2: only row 2's link (recorded already) ends row 1.
    texts = ["OCTOBER TERM, 2018 FIRST", "PER CURIAM SECOND", "more", "OCTOBER TERM, 2018 X"]
    rows = [_volume_row("1", 1), _volume_row("2", 2)]
    opinion_record.read_opinion_record(
        _VolumeFetcher(rows, _volume_pdf(texts)), terms=[2018], recorded={(2018, "2")}
    )
    assert pages == {"1": 1}


def test_volume_refusals_name_their_reason() -> None:
    rows = [_volume_row("1", None), _volume_row("2", 9), _volume_row("3", 1)]
    served = opinion_record.read_opinion_record(
        _VolumeFetcher(rows[:2], _volume_pdf(_PAGES)), terms=[2018], recorded=set()
    )
    assert [r.reason for r in served.readings] == [
        "the volume link names no page",
        "the link's page is past the volume",
    ]
    unserved = opinion_record.read_opinion_record(
        _VolumeFetcher(rows[2:], None), terms=[2018], recorded=set()
    )
    assert unserved.readings[0].reason == "the volume is not served"


def test_a_bound_volume_slice_is_stamped_as_such(monkeypatch: pytest.MonkeyPatch) -> None:
    formats: list[str | None] = []

    def read(
        entry: OpinionListing, data: bytes, *, volume_format: str | None = None
    ) -> OpinionDocumentReading:
        del data
        formats.append(volume_format)
        return opinion_record._base(entry, status="refused", reason="stub")

    monkeypatch.setattr(opinion_record, "read_document", read)
    bound = "https://www.supremecourt.gov/opinions/boundvolumes/586BV.pdf"
    rows = [_volume_row("1", 1, url=bound)]
    opinion_record.read_opinion_record(
        _VolumeFetcher(rows, _volume_pdf(_PAGES)), terms=[2018], recorded=set()
    )
    assert formats == [opinion_record.BOUND_VOLUME]


def test_a_sweep_still_skips_volume_rows_unfetched() -> None:
    fetcher = _VolumeFetcher([_volume_row("1", 1)], _volume_pdf(_PAGES))
    result = opinion_record.read_opinion_record(
        fetcher, terms=[2018], recorded=set(), max_documents=5
    )
    assert fetcher.fetched == []
    assert [r.status for r in result.readings] == ["skipped"]


def test_a_failed_volume_is_fetched_once_and_refuses_each_of_its_rows() -> None:
    class _Failing(_VolumeFetcher):
        def opinion(self, url: str) -> bytes | None:
            self.fetched.append(url)
            raise httpx.ConnectError("refused")

    fetcher = _Failing([_volume_row("1", 1), _volume_row("2", 3)], None)
    result = opinion_record.read_opinion_record(fetcher, terms=[2018], recorded=set())
    assert fetcher.fetched == [_VOLUME]
    assert [r.reason for r in result.readings] == ["fetch failed: refused"] * 2
    garbled = opinion_record.read_opinion_record(
        _VolumeFetcher([_volume_row("1", 1)], b"not a pdf"), terms=[2018], recorded=set()
    )
    assert (garbled.readings[0].reason or "").startswith("the volume could not be read")


def test_a_page_zero_link_names_no_page() -> None:
    result = opinion_record.read_opinion_record(
        _VolumeFetcher([_volume_row("1", 0)], _volume_pdf(_PAGES)), terms=[2018], recorded=set()
    )
    assert result.readings[0].reason == "the volume link names no page"


@pytest.mark.parametrize(
    ("url", "fmt", "ok"),
    [
        (f"{_VOLUME}#page=3", "preliminary-print-volume", True),
        (f"{_VOLUME}#page=3", "slip", False),
        (f"{_VOLUME}#page=3", "bound-volume", False),
        (
            "https://www.supremecourt.gov/opinions/boundvolumes/586BV.pdf#page=3",
            "bound-volume",
            True,
        ),
        ("https://www.supremecourt.gov/opinions/25pdf/25-1_x.pdf", "bound-volume", False),
        ("https://www.supremecourt.gov/opinions/25pdf/25-1_x.pdf", "slip", True),
    ],
)
def test_a_planned_source_format_must_fit_its_link(url: str, fmt: str, ok: bool) -> None:
    entry = dataclasses.replace(_listing("1", "25-1"), url=url)
    reading = _reading(entry, b"").model_copy(update={"source_format": fmt})
    problem = opinion_record.reading_problems(reading, terms=[2025])
    assert (problem is None) is ok, problem
