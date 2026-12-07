"""Fixture-pinned tests for the docket-only extract a labeler reads for a petition.

The extract's hard promise is the application extract's: nothing in a row
postdates the Court's answer. The fixtures pin the cutoff from each side (the
order, a filing docketed beside it, the stored dates, the Court's other acts)
and pin the frame: a petition whose questions are stored is never a row here.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest

from fedcourtsai import corpus
from fedcourtsai.pipeline.application_topics import ENTRY_BUDGET
from fedcourtsai.pipeline.documents import questions_presented_extract
from fedcourtsai.pipeline.petition_docket_topics import (
    has_stored_questions,
    petition_docket_extract,
    petition_docket_row,
    petition_frame,
    pre_disposition_entries,
    stored_cutoff,
)
from fedcourtsai.schemas import Disposition

CAPTION = "Acme Pharmaceuticals, Inc. v. Jane Doe, et al."


def _row(case_id: str, docket: str, **kwargs: object) -> corpus.CorpusRow:
    """One live-slice SCOTUS petition row."""
    fields: dict[str, object] = {
        "case_name": CAPTION,
        "last_live_polled": date(2026, 12, 1),
        **kwargs,
    }
    return corpus.CorpusRow(case_id=case_id, court="scotus", docket_number=docket, **fields)


def _payload(*entries: tuple[str, str]) -> dict[str, object]:
    return {
        "LowerCourt": "United States Court of Appeals for the Federal Circuit",
        "ProceedingsandOrder": [{"Date": dated, "Text": text} for dated, text in entries],
    }


def _document(case_id: str, kind: str, url: str, text: str) -> corpus.CaseDocument:
    return corpus.CaseDocument(
        case_id=case_id,
        kind=kind,
        url=url,
        entry_date=None,
        fetched_at=date(2026, 1, 1),
        text=text,
    )


FILED = "Petition for a writ of certiorari filed. (Response due November 12, 2026)"
WAIVER = "Waiver of right of respondent Jane Doe to respond filed."
AMICUS = "Brief amicus curiae of Pharmaceutical Research and Manufacturers of America filed."

DOCKET = _payload(
    ("Oct 09 2026", FILED),
    ("Oct 20 2026", WAIVER),
    ("Oct 28 2026", "DISTRIBUTED for Conference of 11/13/2026."),
    ("Nov 02 2026", "Response Requested. (Due December 2, 2026)"),
    ("Nov 10 2026", "Motion to extend the time to file a response is granted."),
    ("Dec 02 2026", AMICUS),
    ("Jan 11 2027", "Reply of petitioner Acme Pharmaceuticals, Inc. filed."),
    ("Jan 11 2027", "Petition DENIED."),
    ("Jan 20 2027", "Petition for Rehearing filed."),
    ("", "Undated note."),
)


def test_only_filings_before_the_courts_answer_reach_the_labeler() -> None:
    read, cutoff, entries = pre_disposition_entries(DOCKET, None)
    assert (read, cutoff) == (True, date(2027, 1, 11))
    assert [entry.text for entry in entries] == [
        FILED,
        WAIVER,
        "DISTRIBUTED for Conference of 11/13/2026.",
        "Response Requested. (Due December 2, 2026)",
        AMICUS,
    ]
    # The reply docketed the same day as the order goes with it.
    assert all(entry.date < "2027-01-11" for entry in entries)


def test_the_earliest_stored_date_cuts_where_it_precedes_the_order() -> None:
    row = _row(
        "scotus/1",
        "26-401",
        date_cert_denied=date(2026, 11, 1),
        date_decided=date(2027, 1, 11),
    )
    assert stored_cutoff(row) == date(2026, 11, 1)
    _, cutoff, entries = pre_disposition_entries(DOCKET, stored_cutoff(row))
    assert cutoff == date(2026, 11, 1)
    assert [entry.date for entry in entries] == ["2026-10-09", "2026-10-20", "2026-10-28"]
    assert stored_cutoff(_row("scotus/2", "26-402")) is None


def test_an_undated_order_still_cuts_by_position() -> None:
    payload = _payload(
        ("Oct 09 2026", FILED),
        ("not a date", "Petition DENIED."),
        ("Jan 20 2027", "Petition for Rehearing filed."),
    )
    read, cutoff, entries = pre_disposition_entries(payload, None)
    assert (read, cutoff) == (True, None)
    assert [entry.date for entry in entries] == ["2026-10-09"]


@pytest.mark.parametrize(
    "order",
    [
        "Petition GRANTED.",
        "Petition GRANTED limited to Question 1 presented by the petition.",
        "Petition GRANTED. Judgment VACATED and case REMANDED for further consideration "
        + "in light of Smith v. Jones, 600 U. S. 1 (2026).",
        "Petition Dismissed - Rule 46.",
        "Petition DENIED. Justice Alito took no part in the consideration or decision "
        + "of this petition.",
    ],
)
def test_every_answer_the_court_gives_cuts_the_docket(order: str) -> None:
    payload = _payload(
        ("Oct 09 2026", FILED),
        ("not a date", order),
        ("Jan 20 2027", "Brief of respondent Jane Doe filed."),
    )
    read, _, entries = pre_disposition_entries(payload, None)
    assert read
    assert [entry.text for entry in entries] == [FILED]


def test_a_direct_appeals_exit_cuts_by_position() -> None:
    payload = _payload(
        ("Oct 09 2026", "Statement as to jurisdiction filed. (Response due November 12, 2026)"),
        ("Nov 10 2026", "Motion to dismiss or affirm filed."),
        ("not a date", "Judgment AFFIRMED."),
        ("Jan 20 2027", "Letter of appellant filed."),
    )
    read, _, entries = pre_disposition_entries(payload, None)
    assert read
    assert [entry.date for entry in entries] == ["2026-10-09", "2026-11-10"]


def test_the_earliest_entries_fill_the_budget() -> None:
    filings = [
        (f"Oct {day:02d} 2026", f"Brief amicus curiae number {day} filed.") for day in (1, 2)
    ]
    _, _, entries = pre_disposition_entries(_payload(*(filings * 30)), None)
    assert len(entries) == ENTRY_BUDGET
    assert entries[0].text == "Brief amicus curiae number 1 filed."


@pytest.mark.parametrize(
    "text",
    [
        "Response Requested. (Due December 2, 2026)",
        "DISTRIBUTED for Conference of 11/13/2026.",
        "Rescheduled.",
        "Record Requested.",
    ],
)
def test_the_courts_clerical_acts_are_kept(text: str) -> None:
    payload = _payload(("Oct 09 2026", FILED), ("Oct 10 2026", text))
    _, _, entries = pre_disposition_entries(payload, None)
    assert [entry.text for entry in entries] == [FILED, text]


@pytest.mark.parametrize(
    "text",
    [
        "Motion for leave to proceed in forma pauperis denied.",
        "Application (26A77) to extend the time to file a petition granted by Justice Alito.",
        "SET FOR ARGUMENT on Monday, April 19, 2027.",
        "The Solicitor General is invited to file a brief in this case expressing the "
        + "views of the United States.",
        "Judgment REVERSED and case REMANDED.",
        "Adjudged to be AFFIRMED.",
        "Opinion per curiam.",
        "Statement of Justice Sotomayor respecting the denial of certiorari.",
        "Justice Thomas, dissenting from the denial of certiorari.",
        "Case removed from Docket.",
    ],
)
def test_the_courts_other_acts_are_dropped(text: str) -> None:
    payload = _payload(("Oct 09 2026", FILED), ("Oct 10 2026", text))
    _, _, entries = pre_disposition_entries(payload, None)
    assert [entry.text for entry in entries] == [FILED]


def test_a_row_carries_the_caption_the_court_below_and_no_text() -> None:
    row = _row("scotus/1", "26-401 ")
    extracted = petition_docket_row(row, DOCKET)
    assert extracted.as_json() == {
        "case_id": "scotus/1",
        "docket_number": "26-401",
        "input_kind": "docket-only",
        "caption": CAPTION,
        "lower_court": "United States Court of Appeals for the Federal Circuit",
        "text": "",
        "entries": [
            {"date": entry.date, "text": entry.text}
            for entry in pre_disposition_entries(DOCKET, None)[2]
        ],
    }
    bare = petition_docket_row(row, None)
    assert (bare.entries, bare.lower_court) == ((), None)


def test_stored_questions_follow_the_questions_presented_extract() -> None:
    court = "https://www.supremecourt.gov/qp/26-00401qp.pdf"
    osg = "https://www.justice.gov/osg/media/1/dl"
    assert has_stored_questions([_document("scotus/1", "questions-presented", court, "Whether.")])
    assert not has_stored_questions([_document("scotus/1", "questions-presented", court, "  ")])
    assert not has_stored_questions([_document("scotus/1", "questions-presented", osg, "Whether.")])
    assert not has_stored_questions([_document("scotus/1", "petition", court, "Whether.")])


def test_the_frame_is_one_row_per_petition_docket_within_the_named_set() -> None:
    rows = [
        _row("scotus/1", "26-401"),
        _row("scotus/2", "26-401 "),
        _row("scotus/3", "26-5402"),
        _row("scotus/4", "26A77"),
        _row("scotus/5", "26-403", last_live_polled=None),
        _row("scotus/6", "26-404"),
    ]
    frame = petition_frame(rows)
    assert [[row.case_id for row in group] for group in frame] == [
        ["scotus/1", "scotus/2"],
        ["scotus/3"],
        ["scotus/6"],
    ]
    named = petition_frame(rows, {"scotus/2", "scotus/4"})
    assert [[row.case_id for row in group] for group in named] == [["scotus/1", "scotus/2"]]


QUESTIONS_URL = "https://www.supremecourt.gov/qp/26-00402qp.pdf"


def _seed(db: Path) -> None:
    with corpus.connect(db) as conn:
        corpus.upsert_rows(
            conn,
            [
                _row(
                    "scotus/1",
                    "26-401",
                    disposition=Disposition.denied,
                    date_cert_denied=date(2027, 1, 11),
                ),
                _row("scotus/2", "26-402"),
                _row("scotus/3", "25-5403", disposition=Disposition.denied),
                _row("scotus/4", "26-404"),
                # Two rows share one docket number; the second holds the questions.
                _row("scotus/5", "26-405"),
                _row("scotus/6", "26-405"),
                # Held as decided, with a docket no disposition is read on.
                _row("scotus/7", "26-407", date_decided=date(2027, 2, 1)),
            ],
        )
        corpus.upsert_snapshot(conn, "scotus/1", date(2027, 1, 12), DOCKET)
        corpus.upsert_snapshot(
            conn, "scotus/4", date(2026, 12, 1), _payload(("Nov 30 2026", FILED))
        )
        corpus.upsert_snapshot(conn, "scotus/7", date(2027, 2, 2), _payload(("Nov 30 2026", FILED)))
        corpus.upsert_documents(
            conn,
            [
                _document("scotus/2", "questions-presented", QUESTIONS_URL, "Whether it applies."),
                _document("scotus/6", "questions-presented", QUESTIONS_URL, "Whether it applies."),
            ],
        )
        conn.commit()


def test_the_extract_leaves_petitions_with_stored_questions_out(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    _seed(db)
    with corpus.connect(db) as conn:
        extract = petition_docket_extract(conn)
        named = petition_docket_extract(conn, case_ids={"scotus/4"})
    assert [row.case_id for row in extract.rows] == [
        "scotus/1",
        "scotus/3",
        "scotus/4",
        "scotus/7",
    ]
    assert (extract.with_questions, extract.duplicate_rows) == (2, 1)
    # scotus/3 has no snapshot at all; scotus/7 has one that names no answer.
    assert (extract.decided_unread, extract.caption_only) == (2, 1)
    assert dict(extract.coverage) == {2026: 3, 2025: 1}
    assert [row.case_id for row in named.rows] == ["scotus/4"]


def test_the_two_petition_extracts_split_the_frame_by_docket(tmp_path: Path) -> None:
    db = tmp_path / "corpus.db"
    _seed(db)
    with corpus.connect(db) as conn:
        from_docket = {row.docket_number for row in petition_docket_extract(conn).rows}
        from_questions = {row.docket_number for row in questions_presented_extract(conn).rows}
    assert not from_docket & from_questions
    assert from_docket | from_questions == {
        "26-401",
        "26-402",
        "25-5403",
        "26-404",
        "26-405",
        "26-407",
    }
