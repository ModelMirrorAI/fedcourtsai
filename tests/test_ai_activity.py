from datetime import date, timedelta
from pathlib import Path
from typing import Any, get_args

import pytest
from typer.testing import CliRunner

from fedcourtsai.ai_activity import (
    ACTIVITY_RULE,
    AVAILABILITY_RULE,
    PRINCIPAL_MOTIONS,
    STATE_MAX_AGE_DAYS,
    STATE_RULE,
    AvailableKind,
    EntryKind,
    activity_entries,
    activity_path,
    available_entries,
    became_available,
    classify,
    classify_available,
    entry_url,
    is_placeholder,
    new_significant,
    numbered_twin,
    principal_motion,
    record_activity,
    record_state_entries,
    state_entries,
)
from fedcourtsai.ai_cases_update import (
    AVAILABLE_PER_CASE,
    COURT_NAMES,
    MOTION_LABELS,
    SECTIONS,
    ai_cases_subject,
    build_ai_cases_update,
    render_ai_cases_update,
    tally,
)
from fedcourtsai.ai_rulings import owed_rulings
from fedcourtsai.ai_watchlist import AI_WATCHLIST_FILENAME, AiWatchlist, load_ai_watchlist
from fedcourtsai.cli import app
from fedcourtsai.schemas import (
    AiActivityKind,
    AiActivityMotion,
    AiCaseActivity,
    AiCaseActivityEntry,
    AiCaseAvailableEntry,
)
from fedcourtsai.serialize import read_model
from fedcourtsai.validate import validate_ledger

TODAY = date(2026, 10, 30)
DOCKET: dict[str, Any] = {
    "id": 72379655,
    "court_id": "cand",
    "docket_number": "3:26-cv-01996",
    "absolute_url": "/docket/72379655/anthropic-pbc-v-us-department-of-war/",
}


def _entry(
    entry_id: int, description: str, short: str = "", *, filed: str = "2026-10-26", number: int = 1
) -> dict[str, Any]:
    documents = [{"description": short, "attachment_number": None}] if short else []
    return {
        "id": entry_id,
        "entry_number": number,
        "date_filed": filed,
        "description": description,
        "recap_documents": documents,
    }


@pytest.mark.parametrize(
    ("description", "short", "kind"),
    [
        (
            "NOTICE OF APPEAL to the 9th Circuit Court of Appeals filed by Paul S. Atkins. "
            + "Appeal of Order on Motion for Summary Judgment, Judgment 252",
            "Notice of Appeal to the Ninth Circuit",
            EntryKind.appeal,
        ),
        (
            "JUDGMENT. Signed by Judge Rita F. Lin on August 27, 2026.",
            "Judgment",
            EntryKind.judgment,
        ),
        (
            "ORDER ON 166 215 CROSS MOTIONS FOR SUMMARY JUDGMENT; GRANTING 169 MOTION TO "
            + "SUPPLEMENT THE ADMINISTRATIVE RECORD.",
            "Order on Motion for Summary Judgment",
            EntryKind.ruling,
        ),
        ("ORDER OF FINAL RELIEF. Signed by Judge Rita F. Lin.", "Order", EntryKind.judgment),
        (
            "OPINION AND ORDER re: 112 MOTION to Dismiss. The motion is GRANTED in part.",
            "",
            EntryKind.opinion,
        ),
        ("MEMORANDUM OPINION. Signed by Judge Stephanos Bibas.", "", EntryKind.opinion),
        ("COMPLAINT against OpenAI, Inc. (Filing fee $405.)", "Complaint", EntryKind.complaint),
        ("FIRST AMENDED COMPLAINT against Meta Platforms, Inc.", "", EntryKind.complaint),
        (
            "CONSOLIDATED CLASS ACTION COMPLAINT against all defendants.",
            "",
            EntryKind.complaint,
        ),
        ("MOTION to Dismiss filed by Anthropic PBC.", "Motion to Dismiss", EntryKind.motion),
        (
            "MOTION for Preliminary Injunction filed by Anthropic PBC.",
            "",
            EntryKind.motion,
        ),
        (
            "MOTION to Dismiss filed by OpenAI, Inc. (Attachments: # 1 Proposed Order, "
            + "# 2 Certificate of Service)",
            "",
            EntryKind.motion,
        ),
        (
            "OPINION AND ORDER re: 75 MOTION to Dismiss. An initial pretrial conference is "
            + "scheduled for 11/20/2026. Discovery is stayed.",
            "",
            EntryKind.opinion,
        ),
        (
            "MEMORANDUM OPINION AND ORDER re 30 motion to dismiss; consent to magistrate judge",
            "",
            EntryKind.opinion,
        ),
        ("ORDER GRANTING Dkt. No. 45 MOTION TO DISMISS.", "", EntryKind.ruling),
        ("ORDER granting Motion to Stay pending appeal.", "", EntryKind.ruling),
        ("NOTICE OF INTERLOCUTORY APPEAL by OpenAI, Inc.", "", EntryKind.appeal),
        (
            "ORDER GRANTING PRELIMINARY APPROVAL OF CLASS ACTION SETTLEMENT.",
            "",
            EntryKind.resolution,
        ),
        (
            "STIPULATION OF VOLUNTARY DISMISSAL with prejudice by all parties.",
            "",
            EntryKind.resolution,
        ),
        ("NOTICE of Settlement by Getty Images.", "", EntryKind.resolution),
    ],
)
def test_significant_entries_get_their_kind(description: str, short: str, kind: EntryKind) -> None:
    assert classify(_entry(1, description, short)) is kind


@pytest.mark.parametrize(
    ("description", "short"),
    [
        ("TRANSCRIPT ORDER for proceedings held on 7/30/2026 before Judge Rita F. Lin", ""),
        (
            "CLERK'S NOTICE RE: ZOOM ACCESS RE: MOTION HEARING RE: 166 MOTION for Summary Judgment",
            "",
        ),
        ("Proposed Order re 166 MOTION for Summary Judgment by Anthropic PBC.", ""),
        ("ORDER. By July 24, 2026, Anthropic shall file a proposed order.", "Order"),
        ("MOTION for Leave to Appear Pro Hac Vice by Jane Doe.", ""),
        ("ORDER granting 40 Motion for Extension of Time to File Answer.", ""),
        ("LETTER MOTION to Compel discovery addressed to Judge Stein.", ""),
        ("Minute Entry for proceedings held before Judge Rita F. Lin: Motion Hearing", ""),
        ("NOTICE of Appearance by John Roe on behalf of OpenAI, Inc.", ""),
        ("ORDER granting motion to file under seal.", ""),
        ("MEMORANDUM OF LAW in Support re: 87 MOTION to Dismiss the Amended Complaint.", ""),
        ("MEMORANDUM in Opposition re 45 MOTION to Dismiss filed by Authors Guild.", ""),
        ("NOTICE of Supplemental Authority re: Bartz v. Anthropic opinion", ""),
        ("STATEMENT OF RECENT DECISION re opinion in Kadrey v. Meta", ""),
        ("ORDER granting Motion for Leave to File Opinion of Expert.", ""),
        ("", ""),
    ],
)
def test_routine_entries_are_dropped(description: str, short: str) -> None:
    assert classify(_entry(1, description, short)) is None


def test_the_short_description_alone_can_carry_the_kind() -> None:
    assert classify(_entry(1, "", "Order on Motion to Dismiss")) is EntryKind.ruling


def test_new_significant_keeps_recent_unseen_entries_oldest_first() -> None:
    stored = [_entry(1, "COMPLAINT against X.")]
    fresh = [
        _entry(4, "JUDGMENT.", filed="2026-10-29"),
        _entry(3, "MOTION to Dismiss filed by X.", filed="2026-10-20"),
        _entry(2, "NOTICE of Appearance by Y.", filed="2026-10-28"),
        _entry(1, "COMPLAINT against X."),
        _entry(5, "MEMORANDUM OPINION.", filed="2026-09-01"),  # old history surfacing late
        _entry(6, "JUDGMENT.", filed=""),
    ]
    found = new_significant(stored, fresh, today=TODAY)
    assert [(entry["id"], kind) for entry, kind in found] == [
        (3, EntryKind.motion),
        (4, EntryKind.judgment),
    ]


def test_a_malformed_entry_costs_only_itself() -> None:
    added = [
        _entry(21, "JUDGMENT.", filed="2026-10-27", number=252),
        {**_entry(22, "MOTION to Dismiss filed by X.", filed="2026-10-28"), "entry_number": "x"},
    ]
    entries = activity_entries("Case", "government", DOCKET, added, today=TODAY)
    assert [e.entry_id for e in entries] == [21]


def test_entry_url_prefers_the_document_page_then_the_docket_entry() -> None:
    with_document = _entry(1, "JUDGMENT.", number=252)
    with_document["recap_documents"] = [{"absolute_url": "/docket/72379655/252/x/"}]
    assert (
        entry_url(with_document, DOCKET) == "https://www.courtlistener.com/docket/72379655/252/x/"
    )
    assert entry_url(_entry(2, "JUDGMENT.", number=252), DOCKET) == (
        "https://www.courtlistener.com/docket/72379655/anthropic-pbc-v-us-department-of-war/#entry-252"
    )


def _recorded(tmp_path: Path) -> Path:
    added = [
        _entry(11, "JUDGMENT.", "Judgment", filed="2026-10-27", number=252),
        _entry(12, "NOTICE of Appearance by Y.", filed="2026-10-28", number=253),
    ]
    entries = activity_entries(
        "Anthropic v. Department of War", "government", DOCKET, added, today=TODAY
    )
    path = record_activity(tmp_path, TODAY, entries)
    assert path == activity_path(tmp_path, TODAY)
    return path


def test_a_day_records_identifiers_kinds_and_links_and_no_docket_text(tmp_path: Path) -> None:
    path = _recorded(tmp_path)
    record = read_model(path, AiCaseActivity)
    assert [(e.entry_id, e.kind, e.court, e.docket_number) for e in record.entries] == [
        (11, "judgment", "cand", "3:26-cv-01996")
    ]
    assert "JUDGMENT." not in path.read_text()
    assert validate_ledger(tmp_path).ok


def test_a_second_refresh_the_same_day_adds_to_the_record(tmp_path: Path) -> None:
    _recorded(tmp_path)
    later = activity_entries(
        "Anthropic v. Department of War",
        "government",
        DOCKET,
        [_entry(13, "NOTICE OF APPEAL to the 9th Circuit.", filed="2026-10-29", number=254)],
        today=TODAY,
    )
    path = record_activity(tmp_path, TODAY, later)
    assert path is not None
    assert [e.entry_id for e in read_model(path, AiCaseActivity).entries] == [11, 13]
    assert record_activity(tmp_path, date(2026, 10, 31), []) is None


def test_a_misnamed_record_fails_validation(tmp_path: Path) -> None:
    path = _recorded(tmp_path)
    path.rename(path.with_name("2026-10-29.json"))
    report = validate_ledger(tmp_path)
    assert not report.ok and "records day 2026-10-30" in report.problems[0]


def test_the_update_groups_a_span_by_case_and_quotes_no_docket_text(tmp_path: Path) -> None:
    _recorded(tmp_path)
    update = build_ai_cases_update(tmp_path, date(2026, 10, 26), date(2026, 11, 1))
    assert update.items == 1
    assert (
        ai_cases_subject(update)
        == "AI cases in federal court: October 26 \N{EN DASH} November 1, 2026"
    )
    text = render_ai_cases_update(update)
    assert "## Rulings" in text
    assert "### Anthropic v. Department of War" in text
    assert "*Government*" in text
    assert "**This update:** 1 ruling" in text
    assert "- Oct 27: Judgment (N.D. Cal. 3:26-cv-01996, entry 252)." in text
    assert "CourtListener" in text.split("---")[-1]
    empty = build_ai_cases_update(tmp_path, date(2026, 11, 2), date(2026, 11, 8))
    assert empty.empty
    one_day = build_ai_cases_update(tmp_path, TODAY, TODAY)
    assert ai_cases_subject(one_day) == "AI cases in federal court: October 30, 2026"


def test_post_dry_run_prints_the_draft_and_a_quiet_span_posts_the_quiet_note(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _recorded(tmp_path)
    monkeypatch.setenv("FEDCOURTS_DATA_ROOT", str(tmp_path))
    runner = CliRunner()

    posted = runner.invoke(
        app, ["post-ai-cases-update", "--tag", "ai-cases", "--week", "2026-W44", "--dry-run"]
    )
    assert posted.exit_code == 0, posted.output
    assert posted.output.startswith("Subject: AI cases in federal court: October 26")
    assert "Tag: ai-cases" in posted.output

    quiet = runner.invoke(
        app, ["post-ai-cases-update", "--tag", "ai-cases", "--week", "2026-W45", "--dry-run"]
    )
    assert quiet.exit_code == 0, quiet.output
    assert "No new rulings or major filings this week in the " in quiet.output
    assert "This update:" not in quiet.output
    one_day = runner.invoke(app, ["ai-cases-update", "--day", "2026-11-03"])
    assert one_day.exit_code == 0
    assert "No new rulings or major filings in this span" in one_day.output
    both = runner.invoke(
        app,
        ["post-ai-cases-update", "--tag", "ai-cases", "--day", "2026-11-03", "--week", "2026-W44"],
    )
    assert both.exit_code == 2


@pytest.mark.parametrize(
    ("description", "motion"),
    [
        ("MOTION to Dismiss filed by Anthropic PBC.", "dismiss"),
        ("ORDER GRANTING Dkt. No. 45 MOTION TO DISMISS.", "dismiss"),
        (
            "ORDER ON 166 215 CROSS MOTIONS FOR SUMMARY JUDGMENT; GRANTING 169 MOTION TO "
            + "SUPPLEMENT THE ADMINISTRATIVE RECORD.",
            "summary-judgment",
        ),
        ("MOTION for Partial Summary Judgment filed by Meta.", "partial-summary-judgment"),
        ("MOTION for Preliminary Injunction filed by Anthropic PBC.", "preliminary-injunction"),
        ("ORDER granting Motion to Stay pending appeal.", "stay-pending-appeal"),
        ("ORDER denying Motion for Class Certification.", "class-certification"),
        ("OPINION AND ORDER re: 112 MOTION to Dismiss. The motion is GRANTED in part.", "dismiss"),
        ("MEMORANDUM OPINION. Signed by Judge Stephanos Bibas.", None),
        ("JUDGMENT.", None),
        (
            "ORDER certifying question for interlocutory appeal; GRANTING motion to dismiss.",
            "dismiss",
        ),
        ("ORDER granting the Certified motion to dismiss.", "dismiss"),
        ("MOTION for Leave to File Motion to Dismiss filed by OpenAI.", None),
        ("COMPLAINT against OpenAI, Inc.", None),
        ("NOTICE OF APPEAL to the 9th Circuit.", None),
    ],
)
def test_the_record_names_the_principal_motion(description: str, motion: str | None) -> None:
    assert principal_motion(_entry(1, description)) == motion


def test_every_motion_label_is_in_the_schema_and_in_the_readers_words() -> None:
    labels = {label for label, _ in PRINCIPAL_MOTIONS}
    assert labels == set(get_args(AiActivityMotion)) == set(MOTION_LABELS)


def test_every_watchlist_court_has_a_readers_name() -> None:
    watchlist = load_ai_watchlist(Path("config") / AI_WATCHLIST_FILENAME)
    courts = {court for case in watchlist.cases for court, _ in case.dockets()}
    courts |= {r.court for case in watchlist.cases for r in case.related}
    assert courts <= set(COURT_NAMES)


def _activity(
    case: str, category: str, entry_id: int, kind: str, filed: date, motion: str | None = None
) -> AiCaseActivityEntry:
    return AiCaseActivityEntry.model_validate(
        {
            "case": case,
            "category": category,
            "court": "nysd",
            "docket_id": 1,
            "docket_number": "1:25-cv-01234",
            "entry_id": entry_id,
            "entry_number": entry_id,
            "date_filed": filed,
            "kind": kind,
            "motion": motion,
            "url": f"https://www.courtlistener.com/docket/1/#entry-{entry_id}",
        }
    )


def test_the_update_orders_cases_by_their_weightiest_item_and_introduces_them(
    tmp_path: Path,
) -> None:
    filings = [
        _activity("Filer v. Lab", "copyright", 1, "complaint", date(2026, 11, 2)),
        _activity("Appellant v. Lab", "employment", 2, "appeal", date(2026, 11, 3)),
        _activity("Authors v. Lab", "copyright", 3, "motion", date(2026, 11, 3), "dismiss"),
        _activity("Authors v. Lab", "copyright", 4, "ruling", date(2026, 11, 6), "dismiss"),
    ]
    record_activity(tmp_path, date(2026, 11, 7), filings)
    watchlist = AiWatchlist.model_validate(
        {
            "categories": {"copyright": "Copying.", "employment": "Hiring."},
            "cases": [
                {
                    "name": "Authors v. Lab",
                    "court": "nysd",
                    "docket_id": 1,
                    "docket_number": "1:25-cv-01234",
                    "category": "copyright",
                    "why": "Training a model on the authors' books.",
                    "developers": ["Lab"],
                    "added": "2026-10-30",
                }
            ],
        }
    )
    update = build_ai_cases_update(tmp_path, date(2026, 11, 2), date(2026, 11, 8), watchlist)
    text = render_ai_cases_update(update, title=False)
    assert "in the 1 federal AI case FedCourtsAI follows" in text
    assert "**This update:** 1 ruling \N{MIDDLE DOT} 1 appeal \N{MIDDLE DOT} 2 new filings" in text
    order = [
        text.index(h)
        for h in (
            "## Rulings",
            "### Authors v. Lab",
            "## Appeals and settlements",
            "### Appellant v. Lab",
            "## New filings",
            "### Filer v. Lab",
        )
    ]
    assert order == sorted(order)
    # A case keeps all its items under its weightiest section.
    authors = text.split("### Authors v. Lab")[1].split("##")[0]
    assert "Motion to dismiss filed (S.D.N.Y. 1:25-cv-01234, entry 3)" in authors
    assert "Ruling on a motion to dismiss (S.D.N.Y. 1:25-cv-01234, entry 4)" in authors
    assert "*Copyright · S.D.N.Y. · Training a model on the authors' books.*" in authors
    assert "[fedcourts.ai](https://fedcourts.ai/)" in text.split("---")[-1]


def test_every_kind_has_a_section() -> None:
    assert set().union(*(kinds for _, kinds in SECTIONS)) == set(get_args(AiActivityKind))


def _docs(*docs: tuple[int, int | None, bool, str]) -> list[dict[str, Any]]:
    return [
        {"id": i, "attachment_number": a, "is_available": readable, "description": d}
        for i, a, readable, d in docs
    ]


def _with_docs(entry_id: int, description: str, docs: list[dict[str, Any]]) -> dict[str, Any]:
    entry = _entry(entry_id, description, filed="2026-10-10", number=entry_id)
    entry["recap_documents"] = docs
    return entry


def test_became_available_lists_held_entries_that_gained_readable_documents() -> None:
    before = _with_docs(1, "ORDER GRANTING MOTION TO DISMISS.", _docs((10, None, False, "")))
    after = _with_docs(1, "ORDER GRANTING MOTION TO DISMISS.", _docs((10, None, True, "")))
    new = _with_docs(2, "COMPLAINT against OpenAI.", _docs((20, None, True, "")))
    gained = became_available([before], [after, new])
    assert [(e["id"], ids) for e, ids in gained] == [(1, frozenset({10}))]
    # Readable already: nothing gained.
    assert became_available([after], [after]) == []


@pytest.mark.parametrize(
    ("description", "docs", "gained", "expected"),
    [
        (
            "ORDER GRANTING Dkt. No. 45 MOTION TO DISMISS.",
            _docs((10, None, True, "")),
            {10},
            (AvailableKind.ruling, 1, "dismiss"),
        ),
        (
            "COMPLAINT against OpenAI.",
            _docs((10, None, True, "")),
            {10},
            (AvailableKind.complaint, 1, None),
        ),
        (
            "MOTION for Summary Judgment filed by Meta. "
            + "(Attachments: # 1 Exhibit A, # 2 Exhibit B)",
            _docs((10, None, True, ""), (11, 1, True, ""), (12, 2, True, "")),
            {11, 12},
            (AvailableKind.exhibits, 2, "summary-judgment"),
        ),
        (
            "OPPOSITION/RESPONSE (re 35 MOTION for Class Certification) filed by Workday.",
            _docs((10, None, False, ""), (11, 1, True, "")),
            {11},
            (AvailableKind.exhibits, 1, "class-certification"),
        ),
        (
            "EXHIBITS re 806 Joint Administrative Motion to File Under Seal re Parties' "
            + "Summary Judgment Briefing",
            _docs((10, None, False, ""), (11, 1, True, "")),
            {11},
            (AvailableKind.exhibits, 1, "summary-judgment"),
        ),
        (
            "REDACTED VERSION of Opposition to Motion to Dismiss filed by Anthropic.",
            _docs((10, None, True, ""), (11, 1, True, "")),
            {10, 11},
            (AvailableKind.unsealed, 2, "dismiss"),
        ),
        (
            "TRANSCRIPT of Proceedings held on 10/1/2026 before Judge X.",
            _docs((10, None, True, "")),
            {10},
            (AvailableKind.transcript, 1, None),
        ),
        (
            "TRANSCRIPT of Status Conference held on 10/1/2026.",
            _docs((10, None, True, "")),
            {10},
            None,
        ),
        (
            "Statement - Issue Statement Regarding Discovery by Anthropic.",
            _docs((10, None, True, "")),
            {10},
            None,
        ),
        (
            "MOTION to Compel Discovery filed by Amazon. (Attachments: # 1 Exhibit)",
            _docs((10, None, True, ""), (11, 1, True, "")),
            {11},
            None,
        ),
        ("NOTICE of Appearance by Y.", _docs((10, None, True, "")), {10}, None),
        (
            "MOTION to Unseal Document 45 filed by Intervenor.",
            _docs((10, None, True, "")),
            {10},
            None,
        ),
        ("ORDER granting 50 Motion to Unseal.", _docs((10, None, True, "")), {10}, None),
        (
            "MEMORANDUM OPINION AND ORDER re 30 MOTION to Dismiss (public redacted version).",
            _docs((10, None, True, "")),
            {10},
            (AvailableKind.opinion, 1, "dismiss"),
        ),
        (
            "MOTION for Leave to File Excess Pages for Opposition to Motion for Summary "
            + "Judgment. (Attachments: # 1 Exhibit)",
            _docs((10, None, True, ""), (11, 1, True, "")),
            {11},
            None,
        ),
        (
            "MOTION for Extension of Time to File Response as to 20 MOTION to Dismiss. "
            + "(Attachments: # 1 Exhibit)",
            _docs((10, None, True, ""), (11, 1, True, "")),
            {11},
            None,
        ),
        (
            "MOTION to Seal exhibits to motion for summary judgment. (Attachments: # 1 Exhibit)",
            _docs((10, None, True, ""), (11, 1, True, "")),
            {11},
            None,
        ),
        (
            "MOTION to Dismiss filed by OpenAI. (Attachments: # 1 Proposed Order)",
            _docs((10, None, True, ""), (11, 1, True, "Proposed Order")),
            {11},
            None,
        ),
        (
            "Defendant's Notice of Motion and Motion to Exclude Expert Testimony of Dr. X.",
            _docs((10, None, False, ""), (11, 1, True, "Exhibit 1")),
            {11},
            (AvailableKind.exhibits, 1, None),
        ),
        (
            "TRANSCRIPT REQUEST by Plaintiff for proceedings held on 10/1/2026.",
            _docs((10, None, True, "")),
            {10},
            None,
        ),
        (
            "TRANSCRIPT of Discovery Conference held on 10/1/2026.",
            _docs((10, None, True, "")),
            {10},
            None,
        ),
        (
            "DECLARATION of X in Opposition to Motion. (Attachments: # 1 Exhibit A)",
            _docs((10, None, False, ""), (11, 1, True, "Redacted Exhibit A")),
            {11},
            (AvailableKind.unsealed, 1, None),
        ),
    ],
)
def test_the_availability_rule_keeps_significant_documents(
    description: str,
    docs: list[dict[str, Any]],
    gained: set[int],
    expected: tuple[AvailableKind, int, str | None] | None,
) -> None:
    assert classify_available(_with_docs(1, description, docs), frozenset(gained)) == expected


def test_available_entries_skip_old_history_and_render_last_by_case(tmp_path: Path) -> None:
    ruling = _with_docs(
        30, "ORDER GRANTING Dkt. No. 45 MOTION TO DISMISS.", _docs((300, None, True, ""))
    )
    old = _entry(31, "COMPLAINT against OpenAI.", filed="2026-07-01", number=1)
    old["recap_documents"] = _docs((310, None, True, ""))
    exhibits = [
        _with_docs(
            40 + i,
            "MOTION for Summary Judgment. (Attachments: # 1 Exhibit A)",
            _docs((400 + i, 1, True, "")),
        )
        for i in range(6)
    ]
    gained = [(ruling, frozenset({300})), (old, frozenset({310}))]
    gained += [(e, frozenset({400 + i})) for i, e in enumerate(exhibits)]
    found = available_entries(
        "Anthropic v. Department of War", "government", DOCKET, gained, today=TODAY
    )
    assert [e.entry_id for e in found] == [30, 40, 41, 42, 43, 44, 45]
    path = record_activity(tmp_path, TODAY, [], found)
    assert path is not None
    record = read_model(path, AiCaseActivity)
    assert record.entries == [] and record.available_rule == AVAILABILITY_RULE
    assert validate_ledger(tmp_path).ok
    update = build_ai_cases_update(tmp_path, date(2026, 10, 26), date(2026, 11, 1))
    text = render_ai_cases_update(update, title=False)
    assert "**This update:** 7 newly readable" in text
    assert "## Newly available" in text
    assert "- Ruling on a motion to dismiss of Oct 10 is now readable (N.D. Cal." in text
    assert "1 exhibit filed Oct 10 with a motion for summary judgment is now readable" in text
    assert text.count("exhibit filed") == AVAILABLE_PER_CASE - 1
    assert "- And 2 more in this case. [View the docket]" in text
    assert "MOTION for Summary" not in text


def test_a_ruling_that_became_readable_is_owed_a_summary(tmp_path: Path) -> None:
    ruling = _with_docs(
        30, "ORDER GRANTING Dkt. No. 45 MOTION TO DISMISS.", _docs((300, None, True, ""))
    )
    found = available_entries(
        "Anthropic v. Department of War",
        "government",
        DOCKET,
        [(ruling, frozenset({300}))],
        today=TODAY,
    )
    record_activity(tmp_path, TODAY, [], found)
    assert [e.entry_id for e in owed_rulings(tmp_path, TODAY)] == [30]


def test_a_record_needs_an_entry_and_the_availability_label_with_its_list() -> None:
    with pytest.raises(ValueError, match="at least one entry"):
        AiCaseActivity(day=TODAY, rule=ACTIVITY_RULE)
    entry = _activity("A v. B", "copyright", 1, "complaint", TODAY)
    with pytest.raises(ValueError, match="available_rule"):
        AiCaseActivity(day=TODAY, rule=ACTIVITY_RULE, entries=[entry], available_rule="x")


def test_one_entry_recorded_twice_keeps_the_weightier_kind(tmp_path: Path) -> None:
    def readable(kind: str, documents: int) -> AiCaseAvailableEntry:
        return AiCaseAvailableEntry.model_validate(
            {
                "case": "A v. B",
                "category": "copyright",
                "court": "cand",
                "docket_id": 1,
                "docket_number": "3:26-cv-00001",
                "entry_id": 9,
                "date_filed": "2026-10-20",
                "kind": kind,
                "documents": documents,
                "url": "https://www.courtlistener.com/docket/1/#entry-9",
            }
        )

    record_activity(tmp_path, TODAY, [], [readable("ruling", 1)])
    record_activity(tmp_path, TODAY, [], [readable("exhibits", 3)])
    path = record_activity(tmp_path, TODAY, [], [readable("exhibits", 2)])
    assert path is not None
    [kept] = read_model(path, AiCaseActivity).available
    assert (kept.kind, kept.documents) == ("ruling", 1)
    assert [e.entry_id for e in owed_rulings(tmp_path, TODAY)] == [9]


# One docket event upstream lists twice (Concord Music Group v. Anthropic,
# N.D. Cal. 5:26-cv-00880): the feed's unnumbered placeholder, and the court's
# numbered minute entry that arrived an hour later.
CONCORD: dict[str, Any] = {
    "id": 72199828,
    "court_id": "cand",
    "docket_number": "5:26-cv-00880",
    "absolute_url": "/docket/72199828/concord-music-group-inc-v-anthropic-pbc/",
}
PLACEHOLDER: dict[str, Any] = {
    "id": 484417254,
    "entry_number": None,
    "date_filed": "2026-11-04",
    "description": "",
    "recap_documents": [
        {
            "description": "Motion Hearing AND Order on Motion to Dismiss AND "
            + "~Util - Set Deadlines AND ~Util - Terminate Motions",
            "attachment_number": None,
            "is_available": False,
            "absolute_url": "",
        }
    ],
}
MINUTE_ENTRY: dict[str, Any] = {
    "id": 484431736,
    "entry_number": 137,
    "date_filed": "2026-11-04",
    "description": "Minute Entry for proceedings held before Judge X: Motion Hearing held on "
    + "11/4/2026 re 103 Motion to Dismiss (Partial) and 104 Motion to Dismiss (Partial). "
    + "The Court granted 104 motion to dismiss with leave to amend.",
    "recap_documents": [
        {
            "description": "Motion Hearing",
            "attachment_number": None,
            "is_available": False,
            "absolute_url": "/docket/72199828/137/concord-music-group-inc-v-anthropic-pbc/",
        }
    ],
}
TRANSCRIPT_ORDER: dict[str, Any] = {
    "id": 484431739,
    "entry_number": 138,
    "date_filed": "2026-11-04",
    "description": "TRANSCRIPT ORDER for proceedings held on 11/04/2026.",
    "recap_documents": [{"description": "Transcript Order", "attachment_number": None}],
}
CONCORD_DAY = date(2026, 11, 5)


def _concord(
    added: list[dict[str, Any]], listed: list[dict[str, Any]] | None = None
) -> list[AiCaseActivityEntry]:
    return activity_entries(
        "Concord Music Group v. Anthropic",
        "copyright",
        CONCORD,
        added,
        today=CONCORD_DAY,
        docket_entries=listed or added,
    )


def test_a_placeholder_is_paired_with_the_one_numbered_entry_of_its_day() -> None:
    day = [PLACEHOLDER, MINUTE_ENTRY, TRANSCRIPT_ORDER]
    assert is_placeholder(PLACEHOLDER) and not is_placeholder(MINUTE_ENTRY)
    assert numbered_twin(PLACEHOLDER, day) is MINUTE_ENTRY
    assert numbered_twin(MINUTE_ENTRY, day) is None
    # Another day's entry, or two candidates, pairs nothing.
    assert numbered_twin(PLACEHOLDER, [{**MINUTE_ENTRY, "date_filed": "2026-11-05"}]) is None
    assert numbered_twin(PLACEHOLDER, [MINUTE_ENTRY, {**MINUTE_ENTRY, "id": 1}]) is None
    assert numbered_twin(PLACEHOLDER, [TRANSCRIPT_ORDER]) is None
    # The court system's utility labels pair nothing.
    deadlines = {
        **TRANSCRIPT_ORDER,
        "recap_documents": [{"description": "~Util - Set Deadlines", "attachment_number": None}],
    }
    assert numbered_twin(PLACEHOLDER, [deadlines]) is None


def test_of_several_candidates_the_one_the_rule_keeps_is_the_twin() -> None:
    order = {
        "id": 484440000,
        "entry_number": 139,
        "date_filed": "2026-11-04",
        "description": "ORDER granting 104 Motion to Dismiss.",
        "recap_documents": [
            {"description": "Order on Motion to Dismiss", "attachment_number": None}
        ],
    }
    assert numbered_twin(PLACEHOLDER, [MINUTE_ENTRY, order]) is order
    assert [e.entry_number for e in _concord([PLACEHOLDER, MINUTE_ENTRY, order])] == [139]


def test_a_malformed_held_entry_does_not_cost_the_new_entries() -> None:
    for broken in (
        {"id": {}, "entry_number": 1, "date_filed": "2026-11-04", "recap_documents": 7},
        {"id": 5, "entry_number": 1, "date_filed": "2026-11-04", "recap_documents": [7]},
        "not an entry",
    ):
        (item,) = _concord([PLACEHOLDER, MINUTE_ENTRY], [broken, MINUTE_ENTRY, PLACEHOLDER])  # type: ignore[list-item]
        assert item.entry_number == 137


def test_a_placeholder_and_its_numbered_entry_are_one_item_with_number_motion_and_link() -> None:
    # On its own text the minute entry is routine, and the placeholder a
    # ruling with no number and a docket-level link.
    assert classify(MINUTE_ENTRY) is None
    assert classify(PLACEHOLDER) is EntryKind.ruling
    for added in ([PLACEHOLDER, MINUTE_ENTRY, TRANSCRIPT_ORDER], [MINUTE_ENTRY, PLACEHOLDER]):
        (item,) = _concord(added)
        assert (item.entry_id, item.entry_number, item.kind, item.motion) == (
            484431736,
            137,
            "ruling",
            "dismiss",
        )
        assert item.supersedes is None
        assert item.url == (
            "https://www.courtlistener.com/docket/72199828/137/concord-music-group-inc-v-anthropic-pbc/"
        )


def test_an_unpaired_placeholder_is_recorded_and_its_later_twin_supersedes_it(
    tmp_path: Path,
) -> None:
    (first,) = _concord([PLACEHOLDER])
    assert (first.entry_id, first.entry_number, first.kind) == (484417254, None, "ruling")
    record_activity(tmp_path, CONCORD_DAY, [first])
    (second,) = _concord([MINUTE_ENTRY], [PLACEHOLDER, MINUTE_ENTRY])
    assert (second.entry_number, second.motion, second.supersedes) == (137, "dismiss", 484417254)
    record_activity(tmp_path, date(2026, 11, 6), [second])
    assert validate_ledger(tmp_path).ok
    assert [e.entry_id for e in owed_rulings(tmp_path, date(2026, 11, 6))] == [484431736]

    # One span holding both shows the numbered entry alone, counted once.
    week = build_ai_cases_update(tmp_path, date(2026, 11, 2), date(2026, 11, 8))
    assert [e.entry_id for _, _, entries in week.cases for e in entries] == [484431736]
    body = render_ai_cases_update(week)
    assert "**This update:** 1 ruling\n" in body
    assert "Ruling on a motion to dismiss (N.D. Cal. 5:26-cv-00880, entry 137)" in body

    # A span after the one that carried the placeholder does not repeat the event.
    assert build_ai_cases_update(tmp_path, date(2026, 11, 6), date(2026, 11, 6)).empty
    only = build_ai_cases_update(tmp_path, CONCORD_DAY, CONCORD_DAY)
    assert [e.entry_id for _, _, entries in only.cases for e in entries] == [484417254]


def test_a_placeholder_arriving_after_its_twin_records_the_twin_once() -> None:
    # The twin was routine on its own, so nothing recorded it when it arrived.
    (item,) = _concord([PLACEHOLDER], [MINUTE_ENTRY, PLACEHOLDER])
    assert (item.entry_id, item.kind, item.motion, item.supersedes) == (
        484431736,
        "ruling",
        "dismiss",
        None,
    )
    # A twin the rule keeps on its own was recorded when it arrived.
    order = {**MINUTE_ENTRY, "description": "ORDER granting 104 Motion to Dismiss."}
    assert _concord([PLACEHOLDER], [order, PLACEHOLDER]) == []
    # So was a twin an earlier placeholder already paired with.
    again = {**PLACEHOLDER, "id": 484417999}
    assert _concord([again], [PLACEHOLDER, MINUTE_ENTRY, again]) == []


def _state_watchlist(entries: list[dict[str, str]]) -> AiWatchlist:
    listed: dict[str, Any] = {
        "categories": {"government": "Suits over AI."},
        "cases": [
            {
                "name": "Doe v. Model Co.",
                "court": "cand",
                "docket_id": 101,
                "docket_number": "3:26-cv-00001",
                "category": "government",
                "why": "A federal case.",
                "developers": ["Model Co."],
                "added": "2026-10-30",
            }
        ],
        "state_courts": {
            "ca-super-sf": {
                "name": "Superior Court of California, County of San Francisco",
                "short": "S.F. Super. Ct.",
                "case_information": "https://court.example/case-information",
            }
        },
        "state_cases": [
            {
                "name": "Fund v. Model Co.",
                "court": "ca-super-sf",
                "case_number": "CGC-26-000001",
                "category": "government",
                "why": "An order sought against model development.",
                "developers": ["Model Co."],
                "added": "2026-11-01",
                "entries": [
                    {"date": "2026-10-28", "kind": "complaint"},
                    {"date": "2026-11-04", "kind": "motion", "motion": "dismiss"},
                ],
            }
        ],
    }
    listed["state_cases"][0]["entries"] = entries
    return AiWatchlist.model_validate(listed)


_COMPLAINT = {"date": "2026-10-28", "kind": "complaint"}
_DEMURRER = {"date": "2026-11-04", "kind": "motion", "motion": "dismiss"}


def test_a_state_entry_is_recorded_the_day_a_refresh_first_sees_it(tmp_path: Path) -> None:
    watchlist = _state_watchlist([_COMPLAINT, _DEMURRER])

    # Both entries are inside the age limit on the first day and are recorded once.
    assert record_state_entries(tmp_path, watchlist, date(2026, 11, 5)) == 2
    record = read_model(activity_path(tmp_path, date(2026, 11, 5)), AiCaseActivity)
    assert record.state_rule == STATE_RULE and not record.entries
    assert [(e.register_date, e.kind, e.motion) for e in record.state] == [
        (date(2026, 10, 28), "complaint", None),
        (date(2026, 11, 4), "motion", "dismiss"),
    ]
    assert record_state_entries(tmp_path, watchlist, date(2026, 11, 5)) == 0
    assert record_state_entries(tmp_path, watchlist, date(2026, 11, 6)) == 0
    assert not activity_path(tmp_path, date(2026, 11, 6)).exists()

    # An entry the watchlist gains later is recorded then, under its register date.
    ruling = {"date": "2026-11-10", "kind": "ruling", "motion": "dismiss"}
    later = _state_watchlist([_COMPLAINT, _DEMURRER, ruling])
    assert record_state_entries(tmp_path, later, date(2026, 11, 20)) == 1

    # One filled in long after its date is history, not news.
    old = _state_watchlist([{"date": "2026-09-01", "kind": "complaint"}, _COMPLAINT])
    assert [
        e.register_date for e in state_entries(tmp_path / "x", old, today=date(2026, 11, 5))
    ] == [date(2026, 10, 28)]
    limit = date(2026, 10, 28) + timedelta(days=STATE_MAX_AGE_DAYS)
    assert state_entries(tmp_path / "x", old, today=limit)
    assert not state_entries(tmp_path / "x", old, today=limit + timedelta(days=1))


def test_a_days_record_keeps_its_state_entries_beside_later_docket_entries(
    tmp_path: Path,
) -> None:
    day = date(2026, 11, 5)
    record_state_entries(tmp_path, _state_watchlist([_DEMURRER]), day)
    ruling = _activity("Doe v. Model Co.", "government", 7, "ruling", day)

    path = record_activity(tmp_path, day, [ruling])

    assert path is not None
    record = read_model(path, AiCaseActivity)
    assert [e.entry_id for e in record.entries] == [7]
    assert record.state_rule == STATE_RULE and len(record.state) == 1

    stored = record.model_dump(mode="json")
    with pytest.raises(ValueError, match="state_rule is present exactly when"):
        AiCaseActivity.model_validate({**stored, "state_rule": None})
    with pytest.raises(ValueError, match="twice in state"):
        AiCaseActivity.model_validate({**stored, "state": stored["state"] * 2})
    with pytest.raises(ValueError, match="entries must be distinct"):
        _state_watchlist([_DEMURRER, _DEMURRER])


def test_the_update_lists_a_state_entry_in_the_span_it_was_first_seen(tmp_path: Path) -> None:
    watchlist = _state_watchlist([_COMPLAINT, _DEMURRER])
    # The demurrer is dated in the week of Nov 2 and reaches the checkout the week after.
    record_state_entries(tmp_path, _state_watchlist([_COMPLAINT]), date(2026, 10, 30))
    record_state_entries(tmp_path, watchlist, date(2026, 11, 12))

    dated = build_ai_cases_update(tmp_path, date(2026, 11, 2), date(2026, 11, 8), watchlist)
    assert dated.empty and "## State courts" not in render_ai_cases_update(dated)

    update = build_ai_cases_update(tmp_path, date(2026, 11, 9), date(2026, 11, 15), watchlist)
    text = render_ai_cases_update(update)

    assert not update.empty and update.items == 1
    assert tally(update) == "1 new filing"
    assert "## State courts" in text
    assert (
        "- Nov 4: Motion to dismiss filed (S.F. Super. Ct. CGC-26-000001). "
        + "[Court's case information page](https://court.example/case-information)"
    ) in text
    assert "Oct 28" not in text
    assert "state court cases it follows by hand" in text
    assert "Each item links to the record on CourtListener" not in text

    after = build_ai_cases_update(tmp_path, date(2026, 11, 16), date(2026, 11, 22), watchlist)
    assert after.empty and "Nov 4" not in render_ai_cases_update(after)

    # A case the watchlist no longer lists is left out of a span that saw its entry.
    dropped = watchlist.model_copy(update={"state_cases": []})
    gone = build_ai_cases_update(tmp_path, date(2026, 11, 9), date(2026, 11, 15), dropped)
    assert gone.empty


def test_a_week_with_federal_items_and_no_state_entry_says_so(tmp_path: Path) -> None:
    watchlist = _state_watchlist([_COMPLAINT])
    record_activity(
        tmp_path,
        date(2026, 11, 10),
        [_activity("Doe v. Model Co.", "government", 7, "ruling", date(2026, 11, 10))],
    )

    text = render_ai_cases_update(
        build_ai_cases_update(tmp_path, date(2026, 11, 9), date(2026, 11, 15), watchlist)
    )

    assert text.count("## State courts") == 1
    assert "No new entries this week in the 1 state court case FedCourtsAI follows by hand." in text
    assert "state court cases it follows by hand. Each federal" not in text
    # With no watchlist, or one listing no state case, the section is absent.
    bare = render_ai_cases_update(
        build_ai_cases_update(tmp_path, date(2026, 11, 9), date(2026, 11, 15))
    )
    assert "## State courts" not in bare
