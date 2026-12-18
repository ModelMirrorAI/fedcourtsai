"""The missed-forecast monitor — classify resolved events no forecast covered.

:func:`fedcourtsai.pipeline.missed.scan_predictionless_resolutions` reads each
SCOTUS event resolved in a window and, where an enabled predictor's forecast is
missing, files it as **declined** by design (with the reason) or **missed**.
"""

from __future__ import annotations

import dataclasses
import json
import re
import shutil
from datetime import date, datetime, time, timedelta
from pathlib import Path

import pytest
from typer.testing import CliRunner

from fedcourtsai import cli, corpus
from fedcourtsai.cli import app
from fedcourtsai.paths import CasePaths
from fedcourtsai.pipeline import moments
from fedcourtsai.pipeline.missed import (
    MOMENT_FIRST_FORECAST_UTC,
    PREDICT_ROUND_TIMES_UTC,
    PredictionlessReport,
    had_a_scheduled_round,
    scan_predictionless_resolutions,
)
from fedcourtsai.prediction_slices import SCOTUS_POPULATION_KEY
from fedcourtsai.registry import predictors_for
from fedcourtsai.schemas import CellFailure, Disposition, EventKind, Moment, Outcome, Stage
from fedcourtsai.serialize import write_json
from tests.conftest import seed_prediction

runner = CliRunner()

_ROOT = Path(__file__).resolve().parents[1]
PREDICTORS = _ROOT / "config" / "predictors.yaml"

CERT_EVENT = "evt-petition-disposition"
INTERIM_EVENT = "evt-motion-disposition"
OPENED = date(2026, 9, 1)
RESOLVED = date(2026, 9, 10)
SINCE = date(2026, 9, 1)
UNTIL = date(2026, 9, 27)


def _resolved_case(  # noqa: PLR0913 - one fixture knob per classification rule
    db: Path,
    data_root: Path,
    docket: int,
    *,
    event_id: str = CERT_EVENT,
    kind: EventKind = EventKind.petition,
    stage: Stage | None = Stage.cert,
    docket_number: str = "",
    selected: bool = True,
    scored: bool = True,
    excluded: bool = False,
    opened_at: date | None = OPENED,
    resolved_at: date = RESOLVED,
    outcome: bool = True,
    date_decided: date | None = None,
    polled_on: date | None = None,
    date_filed: date | None = None,
) -> str:
    """Seed one resolved SCOTUS event: a corpus row and event, and its ledger outcome.

    Every enabled predictor is also given one early committed prediction on an
    unrelated docket, so each is owed any event resolved after it — the monitor
    declines a gap only a not-yet-enabled predictor leaves.
    """
    _enable_all(data_root)
    case_id = f"scotus/{docket}"
    with corpus.connect(db) as conn:
        corpus.upsert_rows(
            conn,
            [
                corpus.CorpusRow(
                    case_id=case_id,
                    court="scotus",
                    docket_number=docket_number,
                    distribution_count=1,
                    salience_score=0.9 if scored else None,
                    salience_version="sal-v1" if scored else None,
                    salience_selected=selected,
                    date_decided=date_decided,
                    last_live_polled=polled_on,
                    date_filed=date_filed,
                    # Read only on an application-form docket, where a
                    # substantive ask is what keeps it in interim scope.
                    application_kind="substantive" if docket_number else None,
                )
            ],
        )
        if excluded:
            corpus.set_predict_excluded(conn, case_id, True)
        corpus.upsert_events(
            conn,
            [
                corpus.CorpusEvent(
                    event_id=event_id,
                    case_id=case_id,
                    court="scotus",
                    kind=kind,
                    stage=stage,
                    title="The event",
                    opened_at=opened_at,
                    resolved=True,
                )
            ],
        )
    if not outcome:
        return case_id
    write_json(
        CasePaths(data_root, "scotus", docket).event(event_id).outcome,
        Outcome(
            case_id=case_id,
            event_id=event_id,
            resolved_at=resolved_at,
            actual_disposition=Disposition.denied,
            actual_granted=0,
        ),
    )
    return case_id


#: An unrelated docket every predictor's enabling prediction is committed on.
_ENABLING_DOCKET = 999_999


def _enable_all(data_root: Path, *, run_id: str = "20260101T000000Z") -> None:
    for predictor in predictors_for(PREDICTORS, SCOTUS_POPULATION_KEY):
        seed_prediction(
            data_root,
            "scotus",
            _ENABLING_DOCKET,
            CERT_EVENT,
            predictor_id=predictor.id,
            run_id=run_id,
        )


def _scan(
    db: Path, data_root: Path, *, since: date = SINCE, until: date = UNTIL
) -> PredictionlessReport:
    with corpus.connect_readonly(db) as conn:
        return scan_predictionless_resolutions(
            conn, data_root, PREDICTORS, since=since, until=until
        )


def _by_case(report: PredictionlessReport) -> dict[str, tuple[str, str]]:
    return {e.case_id: (e.verdict.value, e.reason) for e in report.events}


def test_a_selected_in_scope_event_resolved_unforecast_is_missed(tmp_path: Path) -> None:
    """The class the monitor exists for: funded, in scope, a forecastable moment,
    open across scheduled rounds — and no prediction. Missed, not declined."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _resolved_case(db, data, 1)

    report = _scan(db, data)

    assert _by_case(report) == {"scotus/1": ("missed", "owed_and_unforecast")}
    (event,) = report.missed
    assert event.detail == "no committed prediction"
    assert not event.partial
    assert event.missing_predictors == tuple(
        p.id for p in predictors_for(PREDICTORS, SCOTUS_POPULATION_KEY)
    )


def test_an_unselected_event_is_declined_as_not_funded(tmp_path: Path) -> None:
    """The salience gate's decision is by design: the same event on a case the
    selection pass did not fund is declined, with that reason."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _resolved_case(db, data, 1, selected=False)

    report = _scan(db, data)

    assert _by_case(report) == {"scotus/1": ("declined", "not_funded")}
    assert report.missed == ()


def test_each_decline_reason_is_named(tmp_path: Path) -> None:
    """Out of scope, a moment the fan-out never forecasts, and an event that
    resolved before a scheduled round could certainly have run are each declined
    with their own reason."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _resolved_case(db, data, 1, excluded=True)
    # A motion on a cert docket: tracked for its ground truth, never forecast.
    _resolved_case(db, data, 2, event_id="evt-motion-stay", kind=EventKind.motion, stage=None)
    _resolved_case(db, data, 3, opened_at=RESOLVED - timedelta(days=1))

    assert _by_case(_scan(db, data)) == {
        "scotus/1": ("declined", "out_of_scope"),
        "scotus/2": ("declined", "non_forecastable_moment"),
        "scotus/3": ("declined", "resolved_before_a_round"),
    }


def test_an_interim_application_event_is_classified_on_its_own_form(tmp_path: Path) -> None:
    """An application's arrival moment is forecastable on an application docket, so
    a selected one resolved unforecast is missed — the class every one of the
    audit's misses belonged to."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _resolved_case(
        db,
        data,
        1,
        event_id=INTERIM_EVENT,
        kind=EventKind.motion,
        stage=Stage.interim,
        docket_number="26A308",
    )

    assert _by_case(_scan(db, data)) == {"scotus/1": ("missed", "owed_and_unforecast")}


def test_a_partial_gap_names_the_missing_predictor(tmp_path: Path) -> None:
    """Some engines forecast the event, one did not: a partial gap, missed, with the
    absent predictor and its recorded failures named."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _resolved_case(db, data, 1)
    predictors = [p.id for p in predictors_for(PREDICTORS, SCOTUS_POPULATION_KEY)]
    for pid in predictors[1:]:
        seed_prediction(data, "scotus", 1, CERT_EVENT, predictor_id=pid, frozen=True)

    (event,) = _scan(db, data).events

    assert event.verdict.value == "missed"
    assert event.partial
    assert event.missing_predictors == (predictors[0],)
    assert event.detail == f"missing {predictors[0]}"


def test_a_partial_gap_is_not_excused_by_the_round_rule(tmp_path: Path) -> None:
    """An event open a single day would be declined as a full gap, but a partial
    gap proves a round reached it — its sibling engines' cells landed — so the
    missing engine is a miss. The shape of a cell that failed on a fast docket."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _resolved_case(db, data, 1, opened_at=RESOLVED - timedelta(days=1))
    _resolved_case(db, data, 2, opened_at=RESOLVED - timedelta(days=1))
    predictors = [p.id for p in predictors_for(PREDICTORS, SCOTUS_POPULATION_KEY)]
    for pid in predictors[1:]:
        seed_prediction(data, "scotus", 1, CERT_EVENT, predictor_id=pid, frozen=True)

    assert _by_case(_scan(db, data)) == {
        "scotus/1": ("missed", "owed_and_unforecast"),
        "scotus/2": ("declined", "resolved_before_a_round"),
    }


def test_a_fully_covered_or_out_of_window_event_is_not_listed(tmp_path: Path) -> None:
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _resolved_case(db, data, 1)
    for predictor in predictors_for(PREDICTORS, SCOTUS_POPULATION_KEY):
        seed_prediction(data, "scotus", 1, CERT_EVENT, predictor_id=predictor.id)
    _resolved_case(db, data, 2, opened_at=date(2026, 6, 1), resolved_at=date(2026, 6, 20))

    report = _scan(db, data)

    assert report.events == ()
    assert _scan(db, data, since=date(2026, 6, 1)).events[0].case_id == "scotus/2"


@pytest.mark.parametrize(
    ("opened", "resolved", "had"),
    [
        (date(2026, 9, 10), date(2026, 9, 10), False),  # same day
        (date(2026, 9, 9), date(2026, 9, 10), False),  # next day: no round certainly between
        (date(2026, 9, 8), date(2026, 9, 10), True),  # a whole day's rounds between
    ],
)
def test_the_round_rule_reads_the_open_span_at_its_narrowest(
    opened: date, resolved: date, had: bool
) -> None:
    assert had_a_scheduled_round(opened, resolved) is had


def test_the_round_rule_counts_no_round_before_the_moment_was_first_forecast() -> None:
    opened, resolved = date(2026, 9, 8), date(2026, 9, 12)
    assert had_a_scheduled_round(opened, resolved)
    # After the last round of the last whole day: nothing left inside the span.
    assert not had_a_scheduled_round(opened, resolved, not_before=datetime(2026, 9, 11, 17, 33))
    # An instant before the span opens changes nothing.
    assert had_a_scheduled_round(opened, resolved, not_before=datetime(2026, 9, 1, 0, 0))


RELIST_EVENT = "evt-order-relist-disposition"
CALL_EVENT = "evt-order-call-for-response-disposition"
_LATE = {"since": date(2026, 10, 20), "until": date(2026, 12, 20)}


def _later_cert_moment(
    db: Path,
    data_root: Path,
    docket: int,
    *,
    event_id: str = RELIST_EVENT,
    opened_at: date,
    resolved_at: date,
    entries: list[dict[str, str]] | None,
    stored_on: date = date(2026, 12, 10),
) -> None:
    """One resolved later cert moment, with the docket stored for it where ``entries`` is given."""
    case_id = _resolved_case(
        db,
        data_root,
        docket,
        event_id=event_id,
        kind=EventKind.order,
        opened_at=opened_at,
        resolved_at=resolved_at,
    )
    if entries is not None:
        with corpus.connect(db) as conn:
            corpus.upsert_snapshot(conn, case_id, stored_on, {"ProceedingsandOrder": entries})


def _relisted(on: str, conference: str) -> list[dict[str, str]]:
    return [
        {"Date": "Oct 20 2026", "Text": "DISTRIBUTED for Conference of 11/6/2026."},
        {"Date": on, "Text": f"DISTRIBUTED for Conference of {conference}."},
    ]


@pytest.fixture
def relist_switched_on(monkeypatch: pytest.MonkeyPatch) -> None:
    """The relist moment read as switched on.

    The moment is declared and switched off, and the conference bound it keeps
    for the day it is switched on again is only reachable through an admitted
    cell, so the tests of that bound read the table with the switch set.
    """
    spec = moments.spec_for("evt-order-relist-disposition")
    assert spec is not None and not spec.forecastable
    monkeypatch.setattr(
        moments,
        "_BY_EVENT_ID",
        {**moments._BY_EVENT_ID, spec.event_id: dataclasses.replace(spec, forecastable=True)},
    )


@pytest.mark.usefixtures("relist_switched_on")
def test_a_relist_is_judged_on_the_conference_it_was_relisted_for(tmp_path: Path) -> None:
    """The relist cell forecasts the next conference, so the weeks a petition stays
    pending after it are not time a round could have used. Read with the moment
    switched on."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    resolved = date(2026, 12, 7)
    # Relisted Monday for Friday: three days of rounds inside the window.
    _later_cert_moment(
        db,
        data,
        1,
        opened_at=date(2026, 11, 9),
        resolved_at=resolved,
        entries=_relisted("Nov 09 2026", "11/13/2026"),
    )
    # Relisted the day before the conference: no round certainly inside.
    _later_cert_moment(
        db,
        data,
        2,
        opened_at=date(2026, 11, 12),
        resolved_at=resolved,
        entries=_relisted("Nov 12 2026", "11/13/2026"),
    )
    # The same docket with nothing stored: no bound is read, so it stays a miss.
    _later_cert_moment(
        db, data, 3, opened_at=date(2026, 11, 12), resolved_at=resolved, entries=None
    )
    # Stored before the conference sat: the docket cannot show it, so no bound.
    _later_cert_moment(
        db,
        data,
        4,
        opened_at=date(2026, 11, 12),
        resolved_at=resolved,
        entries=_relisted("Nov 12 2026", "11/13/2026"),
        stored_on=date(2026, 11, 12),
    )
    # Taken off the conference before it sat: it never considered the petition.
    _later_cert_moment(
        db,
        data,
        5,
        opened_at=date(2026, 11, 12),
        resolved_at=resolved,
        entries=[
            *_relisted("Nov 12 2026", "11/13/2026"),
            {"Date": "Nov 12 2026", "Text": "Rescheduled."},
        ],
    )

    # The relist's own distribution entry is not on the stored docket: no bound.
    _later_cert_moment(
        db,
        data,
        6,
        opened_at=date(2026, 11, 12),
        resolved_at=resolved,
        entries=_relisted("Nov 12 2026", "11/13/2026")[:1],
    )
    # A call for a response: the moment is declared and switched off, so its
    # events are declined whatever their conference did.
    _later_cert_moment(
        db,
        data,
        7,
        event_id=CALL_EVENT,
        opened_at=date(2026, 11, 10),
        resolved_at=resolved,
        entries=[
            {"Date": "Nov 10 2026", "Text": "Response Requested. (Due November 10, 2026)"},
            {"Date": "Nov 11 2026", "Text": "DISTRIBUTED for Conference of 11/11/2026."},
        ],
    )
    called = [
        {"Date": "Nov 02 2026", "Text": "Response Requested. (Due November 10, 2026)"},
        {"Date": "Nov 12 2026", "Text": "DISTRIBUTED for Conference of 11/13/2026."},
    ]
    # The same call a week earlier, declined the same way.
    _later_cert_moment(
        db,
        data,
        8,
        event_id=CALL_EVENT,
        opened_at=date(2026, 11, 2),
        resolved_at=resolved,
        entries=called,
    )

    report = _scan(db, data, **_LATE)

    assert _by_case(report) == {
        "scotus/1": ("missed", "owed_and_unforecast"),
        "scotus/2": ("declined", "moment_window_closed"),
        "scotus/3": ("missed", "owed_and_unforecast"),
        "scotus/4": ("missed", "owed_and_unforecast"),
        "scotus/5": ("missed", "owed_and_unforecast"),
        "scotus/6": ("missed", "owed_and_unforecast"),
        "scotus/7": ("declined", "non_forecastable_moment"),
        "scotus/8": ("declined", "non_forecastable_moment"),
    }
    (closed,) = (e for e in report.events if e.case_id == "scotus/2")
    assert "the conference of 2026-11-13 closed it" in closed.detail


def test_a_relist_event_is_declined_while_the_moment_is_switched_off(tmp_path: Path) -> None:
    """A relist that resolved with no forecast is declined as a moment no cell is
    minted at, however long rounds ran inside its window."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _later_cert_moment(
        db,
        data,
        1,
        opened_at=date(2026, 11, 9),
        resolved_at=date(2026, 12, 7),
        entries=_relisted("Nov 09 2026", "11/13/2026"),
    )

    report = _scan(db, data, **_LATE)

    assert _by_case(report) == {"scotus/1": ("declined", "non_forecastable_moment")}


@pytest.mark.usefixtures("relist_switched_on")
def test_an_event_older_than_its_moments_first_forecast_is_declined(tmp_path: Path) -> None:
    """Events were minted for petitions relisted before any cell could be
    placed on the moment; no round could have forecast them. Read with the
    relist moment switched on; a call for a response is declined first as a
    moment no cell is minted at."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    # Relisted, and its conference sat, before the relist moment was forecast.
    _later_cert_moment(
        db,
        data,
        1,
        opened_at=date(2026, 10, 5),
        resolved_at=date(2026, 11, 6),
        entries=[
            {"Date": "Sep 09 2026", "Text": "DISTRIBUTED for Conference of 9/28/2026."},
            {"Date": "Oct 05 2026", "Text": "DISTRIBUTED for Conference of 10/9/2026."},
        ],
    )
    # Called for a response: declined as a switched-off moment.
    _later_cert_moment(
        db,
        data,
        2,
        event_id=CALL_EVENT,
        opened_at=date(2026, 7, 28),
        resolved_at=date(2026, 10, 26),
        entries=[{"Date": "Jul 28 2026", "Text": "Response Requested. (Due August 27, 2026)"}],
    )
    # The same, resolved later: declined the same way.
    _later_cert_moment(
        db,
        data,
        3,
        event_id=CALL_EVENT,
        opened_at=date(2026, 7, 28),
        resolved_at=date(2026, 11, 9),
        entries=[{"Date": "Jul 28 2026", "Text": "Response Requested. (Due August 27, 2026)"}],
    )

    report = _scan(db, data, **_LATE)

    assert _by_case(report) == {
        "scotus/1": ("declined", "moment_window_closed"),
        "scotus/2": ("declined", "non_forecastable_moment"),
        "scotus/3": ("declined", "non_forecastable_moment"),
    }
    details = {e.case_id: e.detail for e in report.events}
    assert "first forecast 2026-10-23 02:37Z" in details["scotus/1"]
    assert "the conference of 2026-10-09 closed it" in details["scotus/1"]


def test_an_application_is_reachable_from_its_docketing_not_its_papers(tmp_path: Path) -> None:
    """An application's first entry is dated when the papers were submitted; the
    docket a round could read exists only from the day the Court files it."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"

    def application(docket: int, *, opened_at: date, date_filed: date | None) -> None:
        _resolved_case(
            db,
            data,
            docket,
            event_id=INTERIM_EVENT,
            kind=EventKind.motion,
            stage=Stage.interim,
            docket_number=f"26A{docket}",
            opened_at=opened_at,
            resolved_at=date(2026, 9, 5),
            date_filed=date_filed,
        )

    application(1, opened_at=date(2026, 9, 2), date_filed=date(2026, 9, 4))
    application(2, opened_at=date(2026, 9, 2), date_filed=None)
    # A filing date earlier than the opening never widens the span.
    application(3, opened_at=date(2026, 9, 4), date_filed=date(2026, 8, 1))
    # Only an application docket is floored: a petition's later filing date is
    # not evidence the docket was unreadable.
    _resolved_case(
        db,
        data,
        4,
        opened_at=date(2026, 9, 2),
        resolved_at=date(2026, 9, 5),
        date_filed=date(2026, 9, 4),
    )

    report = _scan(db, data)

    assert _by_case(report) == {
        "scotus/1": ("declined", "resolved_before_a_round"),
        "scotus/2": ("missed", "owed_and_unforecast"),
        "scotus/3": ("declined", "resolved_before_a_round"),
        "scotus/4": ("missed", "owed_and_unforecast"),
    }
    (docketed,) = (e for e in report.events if e.case_id == "scotus/1")
    assert "on a docket filed 2026-09-04" in docketed.detail


@pytest.mark.reads_docs
def test_each_first_forecast_instant_is_a_merge_the_freeze_record_names() -> None:
    """Each instant is the carrying merge of the label that released the moment."""
    record = (_ROOT / "docs" / "freeze-record.md").read_text(encoding="utf-8")
    released_by = {
        (Stage.cert, Moment.sg_brief): "proc-v11",
        (Stage.cert, Moment.relist): "proc-v11",
        (Stage.merits, Moment.argued): "proc-v11",
        (Stage.cert, Moment.response_requested): "proc-v14",
    }
    assert set(MOMENT_FIRST_FORECAST_UTC) == set(released_by)
    for key, label in released_by.items():
        header = record.split(f"- **`{label}`: ", 1)[1][:600]
        assert f"`{MOMENT_FIRST_FORECAST_UTC[key]:%Y-%m-%dT%H:%M:%SZ}`" in header


def test_the_round_times_mirror_the_predict_workflow_schedule() -> None:
    """The rule's round times are a copy of run-predict's crons; a cron change not
    mirrored here would skew which events count as open across a round. Only
    daily crons (``M H * * *``) are read — a weekday-only or otherwise restricted
    schedule would not match the pattern and would fail the non-empty check, and
    the rule itself assumes the rounds run every day."""
    workflow = (_ROOT / ".github" / "workflows" / "run-predict.yml").read_text()
    crons = re.findall(r'-\s*cron:\s*"(\d+) (\d+) \* \* \*"', workflow)
    assert crons, "run-predict.yml carries no daily cron this test can read"
    assert sorted(time(int(h), int(m)) for m, h in crons) == sorted(PREDICT_ROUND_TIMES_UTC)


def _cli_env(tmp_path: Path) -> dict[str, str]:
    config_root = tmp_path / "config"
    config_root.mkdir(exist_ok=True)
    for name in ("predictors.yaml", "evaluators.yaml"):
        (config_root / name).write_text((_ROOT / "config" / name).read_text())
    (config_root / "tracking.yaml").write_text("predict:\n  scope: scotus_docket\n")
    return {
        "FEDCOURTS_CONFIG_ROOT": str(config_root),
        "FEDCOURTS_CORPUS_ROOT": str(tmp_path / "corpus"),
        "FEDCOURTS_DATA_ROOT": str(tmp_path / "data"),
    }


def _flat(output: str) -> str:
    return " ".join(re.sub(r"\x1b\[[0-9;]*m", "", output).split())


def test_the_evaluate_plan_splits_declined_from_missed_and_warns_on_misses(
    tmp_path: Path,
) -> None:
    """Both evaluate commands run the monitor in the backlog mode: each missed event
    is a `::warning::` naming it, and the plan carries the split at event grain."""
    env = _cli_env(tmp_path)
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    today = date.today()
    _resolved_case(db, data, 1, opened_at=today - timedelta(days=5), resolved_at=today)
    _resolved_case(
        db, data, 2, selected=False, opened_at=today - timedelta(days=5), resolved_at=today
    )

    matrix = runner.invoke(app, ["evaluate-matrix", "--run-id", "RID"], env=env)
    assert matrix.exit_code == 0, matrix.output
    stderr = _flat(matrix.stderr)
    assert f"::warning::missed forecast: scotus/1 {CERT_EVENT} resolved" in stderr
    assert "scotus/2" not in stderr.split("::warning::", 1)[1]

    plan = runner.invoke(app, ["evaluate-plan", "--run-id", "RID"], env=env)
    assert plan.exit_code == 0, plan.output
    document = json.loads(plan.stdout)
    counts = document["counts"]["predictionless_resolutions"]
    assert counts["missed_events"] == 1
    assert counts["declined_events"] == 1
    assert counts["declined_not_funded_events"] == 1
    assert [e["case_id"] for e in document["predictionless_resolutions"]["missed"]] == ["scotus/1"]
    assert [e["reason"] for e in document["predictionless_resolutions"]["declined"]] == [
        "not_funded"
    ]


def test_missed_since_backfills_the_window(tmp_path: Path) -> None:
    env = _cli_env(tmp_path)
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _resolved_case(db, data, 1)  # resolved 2026-09-10, outside the default lookback

    backfill = runner.invoke(
        app, ["evaluate-plan", "--run-id", "RID", "--missed-since", "2026-07-01"], env=env
    )

    assert backfill.exit_code == 0, backfill.output
    counts = json.loads(backfill.stdout)["counts"]["predictionless_resolutions"]
    assert counts["since"] == "2026-07-01"
    assert counts["missed_events"] == 1


def test_missed_since_is_refused_with_named_cases(tmp_path: Path) -> None:
    env = _cli_env(tmp_path)
    db = corpus.corpus_db_path(tmp_path / "corpus")
    _resolved_case(db, tmp_path / "data", 1)

    refused = runner.invoke(
        app,
        [
            "evaluate-plan",
            "--run-id",
            "RID",
            "--court",
            "scotus",
            "--docket",
            "1",
            "--missed-since",
            "2026-07-01",
        ],
        env=env,
    )

    assert refused.exit_code != 0
    assert "backlog mode only" in _flat(refused.output)


def test_a_resolved_event_with_no_ledger_directory_is_seen_and_named(tmp_path: Path) -> None:
    """The monitor is driven from the corpus, not the ledger: an event the corpus
    records resolved whose case never reached the ledger at all — no outcome, no
    prediction — is dated from the corpus row, classified, and named as having no
    outcome record, not passed over."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _resolved_case(
        db,
        data,
        209,
        event_id=INTERIM_EVENT,
        kind=EventKind.motion,
        stage=Stage.interim,
        docket_number="26A209",
        outcome=False,
        date_decided=RESOLVED,
    )

    report = _scan(db, data)

    (event,) = report.missed
    assert event.case_id == "scotus/209"
    assert event.date_source.value == "corpus_decision_date"
    assert event.resolved_at == RESOLVED
    assert "no outcome.json" in event.detail
    assert [u.case_id for u in report.no_outcome_record] == ["scotus/209"]
    assert report.counts_json()["no_outcome_record_on_selected_row_events"] == 1


def test_an_open_moment_on_a_decided_row_is_seen_like_a_resolved_one(tmp_path: Path) -> None:
    """Re-extraction never closes a stored event, so a moment detection declined
    stays open on a row that records its stage decided. The monitor reads it as
    decided with no outcome record — never as pending — while an open moment on
    an undecided row stays out of the scan."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    for docket, decided in ((209, RESOLVED), (210, None)):
        _resolved_case(
            db,
            data,
            docket,
            event_id=INTERIM_EVENT,
            kind=EventKind.motion,
            stage=Stage.interim,
            docket_number=f"26A{docket}",
            outcome=False,
            date_decided=decided,
        )
    with corpus.connect(db) as conn:
        conn.execute("UPDATE events SET resolved = 0")
        conn.commit()

    report = _scan(db, data)

    assert [e.case_id for e in report.events] == ["scotus/209"]
    assert [u.case_id for u in report.no_outcome_record] == ["scotus/209"]


def test_an_event_dated_only_by_observation_is_placed_and_one_undatable_is_named(
    tmp_path: Path,
) -> None:
    """No outcome and no decision date: the row's newest observation dates it (an
    upper bound). No date at all: counted all-time, and named where selected."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _resolved_case(db, data, 1, outcome=False, polled_on=RESOLVED)
    _resolved_case(db, data, 2, outcome=False)

    report = _scan(db, data)

    assert [(e.case_id, e.date_source.value) for e in report.events] == [
        ("scotus/1", "last_observed")
    ]
    assert report.undated_all_time == 1
    assert [u.case_id for u in report.undated_selected] == ["scotus/2"]
    detail = report.detail_json()
    assert [u["case_id"] for u in detail["undated_on_selected_row"]] == ["scotus/2"]


def test_a_merits_event_closed_by_its_termination_is_out_of_the_scan(tmp_path: Path) -> None:
    """A proceeding that ended with nothing decided was never decided: its
    closed merits event is neither a miss nor a missing outcome record."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _resolved_case(db, data, 1, outcome=False, polled_on=RESOLVED)
    with corpus.connect(db) as conn:
        corpus.mark_resolved_without_outcome(
            conn, "scotus/1", CERT_EVENT, corpus.NO_OUTCOME_MERITS_TERMINATED
        )

    report = _scan(db, data)

    assert report.events == ()
    assert report.no_outcome_record == ()


def test_a_never_scored_in_scope_event_is_a_miss_not_a_decline(tmp_path: Path) -> None:
    """A case the salience pass never scored had no funding decision at all — a
    pipeline failure, reported as a miss with its own reason and count."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _resolved_case(db, data, 1, selected=False, scored=False)

    report = _scan(db, data)

    assert _by_case(report) == {"scotus/1": ("missed", "not_scored")}
    assert report.counts_json()["missed_not_scored_events"] == 1


def test_a_predictor_enabled_after_the_resolution_is_not_owed_it(tmp_path: Path) -> None:
    """Enabling an engine must not turn every event resolved before it into a miss:
    a predictor is owed an event only if it had forecast something by then."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    predictors = [p.id for p in predictors_for(PREDICTORS, SCOTUS_POPULATION_KEY)]
    # Two events: one every engine covered except a newcomer, one nobody covered.
    _resolved_case(db, data, 1)
    _resolved_case(db, data, 2)
    newcomer = predictors[0]
    # Replace the fixture's early enabling prediction for the newcomer with a late one.
    shutil.rmtree(
        CasePaths(data, "scotus", _ENABLING_DOCKET).event(CERT_EVENT).predictions_dir / newcomer
    )
    seed_prediction(
        data,
        "scotus",
        _ENABLING_DOCKET,
        CERT_EVENT,
        predictor_id=newcomer,
        run_id="20260920T000000Z",
    )
    for pid in predictors[1:]:
        seed_prediction(data, "scotus", 1, CERT_EVENT, predictor_id=pid, frozen=True)

    report = _scan(db, data)

    assert _by_case(report) == {
        "scotus/1": ("declined", "predictor_not_enabled"),
        "scotus/2": ("missed", "owed_and_unforecast"),
    }
    (missed,) = report.missed
    assert newcomer not in missed.missing_predictors


def test_an_out_of_scope_decline_on_a_selected_row_is_named_a_contradiction(
    tmp_path: Path,
) -> None:
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _resolved_case(db, data, 1, excluded=True)
    _resolved_case(db, data, 2, excluded=True, selected=False)

    report = _scan(db, data)

    assert [e.case_id for e in report.scope_contradictions] == ["scotus/1"]
    assert report.counts_json()["declined_out_of_scope_on_selected_row_events"] == 1


def test_an_open_merits_proceeding_funds_every_event_of_the_case(tmp_path: Path) -> None:
    """The walk funds a case with an open merits event whatever its salience, and so
    does the monitor: an unselected case's cert-stage event resolved while its merits
    event was open is owed."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _resolved_case(db, data, 1, selected=False)
    with corpus.connect(db) as conn:
        corpus.upsert_events(
            conn,
            [
                corpus.CorpusEvent(
                    event_id="evt-order-judgment",
                    case_id="scotus/1",
                    court="scotus",
                    kind=EventKind.order,
                    stage=Stage.merits,
                    title="Judgment",
                    opened_at=OPENED,
                    resolved=False,
                )
            ],
        )

    assert _by_case(_scan(db, data))["scotus/1"] == ("missed", "owed_and_unforecast")


def test_a_granted_ifp_petitions_cert_event_stays_declined_out_of_scope(
    tmp_path: Path,
) -> None:
    """A merits grant readmits an IFP docket to predict scope for its merits
    events only, so its open merits event must not turn the petition's own
    resolved cert event into a miss."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _resolved_case(db, data, 1, selected=False, docket_number="25-5001")
    with corpus.connect(db) as conn:
        conn.execute(
            "UPDATE cases SET disposition = 'granted', date_cert_granted = ? "
            + "WHERE case_id = 'scotus/1'",
            (RESOLVED.isoformat(),),
        )
        conn.commit()
        corpus.upsert_events(
            conn,
            [
                corpus.CorpusEvent(
                    event_id="evt-order-judgment",
                    case_id="scotus/1",
                    court="scotus",
                    kind=EventKind.order,
                    stage=Stage.merits,
                    title="Judgment",
                    opened_at=OPENED,
                    resolved=False,
                )
            ],
        )

    assert _by_case(_scan(db, data))["scotus/1"] == ("declined", "out_of_scope")


def test_the_merits_event_a_grant_mints_does_not_fund_the_granted_petition(
    tmp_path: Path,
) -> None:
    """An unselected petition granted at conference: the cert grant resolves its
    distribution event and mints the merits event the same day. That merits event
    was never open while the petition was, so it funds nothing — the gap is the
    salience gate's decline, not a pipeline miss."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _resolved_case(db, data, 1, selected=False)
    with corpus.connect(db) as conn:
        corpus.upsert_events(
            conn,
            [
                corpus.CorpusEvent(
                    event_id="evt-order-judgment",
                    case_id="scotus/1",
                    court="scotus",
                    kind=EventKind.order,
                    stage=Stage.merits,
                    title="Judgment",
                    opened_at=RESOLVED,
                    resolved=False,
                )
            ],
        )

    report = _scan(db, data)

    assert _by_case(report)["scotus/1"] == ("declined", "not_funded")
    assert report.missed == ()


def test_an_undated_merits_event_still_funds_the_case(tmp_path: Path) -> None:
    """A merits event with no ``opened_at`` cannot be placed after the resolution,
    so it keeps funding the case — the over-report direction."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _resolved_case(db, data, 1, selected=False)
    with corpus.connect(db) as conn:
        corpus.upsert_events(
            conn,
            [
                corpus.CorpusEvent(
                    event_id="evt-order-judgment",
                    case_id="scotus/1",
                    court="scotus",
                    kind=EventKind.order,
                    stage=Stage.merits,
                    title="Judgment",
                    opened_at=None,
                    resolved=False,
                )
            ],
        )

    assert _by_case(_scan(db, data))["scotus/1"] == ("missed", "owed_and_unforecast")


def test_a_monitor_that_raises_degrades_to_a_warning_and_the_matrix_still_emits(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def boom(*args: object, **kwargs: object) -> PredictionlessReport:
        raise RuntimeError("scan exploded")

    monkeypatch.setattr(cli, "scan_predictionless_resolutions", boom)
    env = _cli_env(tmp_path)
    db = corpus.corpus_db_path(tmp_path / "corpus")
    _resolved_case(db, tmp_path / "data", 1)

    matrix = runner.invoke(app, ["evaluate-matrix", "--run-id", "RID"], env=env)
    assert matrix.exit_code == 0, matrix.output
    assert "include" in json.loads(matrix.stdout)
    assert "::warning::missed-forecast monitor failed: RuntimeError: scan exploded" in _flat(
        matrix.stderr
    )

    plan = runner.invoke(app, ["evaluate-plan", "--run-id", "RID"], env=env)
    assert plan.exit_code == 0, plan.output
    document = json.loads(plan.stdout)
    assert document["counts"]["predictionless_resolutions"] == {
        "error": "RuntimeError: scan exploded"
    }
    assert document["predictionless_resolutions"] == {"error": "RuntimeError: scan exploded"}
    assert "::warning::" not in plan.stderr
    assert "warning: missed-forecast monitor failed" in _flat(plan.stderr)


def _drop_enabling_prediction(data_root: Path, predictor_id: str) -> None:
    shutil.rmtree(
        CasePaths(data_root, "scotus", _ENABLING_DOCKET).event(CERT_EVENT).predictions_dir
        / predictor_id
    )


def _record_failure(data_root: Path, docket: int, predictor_id: str) -> None:
    write_json(
        CasePaths(data_root, "scotus", docket)
        .event(CERT_EVENT)
        .prediction_attempt(predictor_id, "20260905T000000Z"),
        CellFailure(
            seam="predict",
            actor=predictor_id,
            court="scotus",
            docket=docket,
            event_id=CERT_EVENT,
            run_id="20260905T000000Z",
            error_class="no_output",
        ),
    )


def test_an_engine_that_never_produced_a_prediction_is_owed_not_excused(
    tmp_path: Path,
) -> None:
    """An enabled engine whose every cell fails has no committed prediction anywhere.
    Reading that as "not yet enabled" would hide a total engine failure, so it is
    owed: its gaps are misses, named with a reason of their own."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    predictors = [p.id for p in predictors_for(PREDICTORS, SCOTUS_POPULATION_KEY)]
    failing = predictors[0]
    _resolved_case(db, data, 1)
    _drop_enabling_prediction(data, failing)
    _record_failure(data, 1, failing)
    for pid in predictors[1:]:
        seed_prediction(data, "scotus", 1, CERT_EVENT, predictor_id=pid, frozen=True)

    (event,) = _scan(db, data).events

    assert (event.verdict.value, event.reason) == ("missed", "predictor_never_produced")
    assert event.missing_predictors == (failing,)
    assert f"{failing} x1" in event.detail
    assert "never produced a committed prediction" in event.detail


def test_a_recorded_failure_on_the_event_makes_a_late_predictor_owed(tmp_path: Path) -> None:
    """A predictor whose first landed prediction postdates the resolution is not owed
    the event — unless it tried this very event and failed, which proves it was
    running while the event was open."""
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    predictors = [p.id for p in predictors_for(PREDICTORS, SCOTUS_POPULATION_KEY)]
    late = predictors[0]
    _resolved_case(db, data, 1)
    _drop_enabling_prediction(data, late)
    seed_prediction(
        data,
        "scotus",
        _ENABLING_DOCKET,
        CERT_EVENT,
        predictor_id=late,
        run_id="20260920T000000Z",
    )
    _record_failure(data, 1, late)
    for pid in predictors[1:]:
        seed_prediction(data, "scotus", 1, CERT_EVENT, predictor_id=pid, frozen=True)

    (event,) = _scan(db, data).events

    assert (event.verdict.value, event.reason) == ("missed", "owed_and_unforecast")
    assert event.missing_predictors == (late,)


def test_the_counts_say_which_source_dated_each_event(tmp_path: Path) -> None:
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _resolved_case(db, data, 1)
    _resolved_case(db, data, 2, outcome=False, date_decided=RESOLVED)
    _resolved_case(db, data, 3, outcome=False, polled_on=RESOLVED)

    counts = _scan(db, data).counts_json()

    assert counts["dated_from_outcome_events"] == 1
    assert counts["dated_from_corpus_decision_date_events"] == 1
    assert counts["dated_from_last_observed_events"] == 1


def test_an_unparseable_outcome_record_is_named_as_unreadable(tmp_path: Path) -> None:
    db = corpus.corpus_db_path(tmp_path / "corpus")
    data = tmp_path / "data"
    _resolved_case(db, data, 1, date_decided=RESOLVED)
    CasePaths(data, "scotus", 1).event(CERT_EVENT).outcome.write_text("{not json")

    (event,) = _scan(db, data).events

    assert "no readable outcome.json" in event.detail
    assert [u.case_id for u in _scan(db, data).no_outcome_record] == ["scotus/1"]
