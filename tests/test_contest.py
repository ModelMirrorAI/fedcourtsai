"""The contest forecast: mapping rules, the aggregation rule, and the command."""

from __future__ import annotations

import re
from datetime import UTC, date, datetime
from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError
from typer.testing import CliRunner

from fedcourtsai import contest
from fedcourtsai.cli import app
from fedcourtsai.collect import PathChange, PathJailError, assert_contest_within_jail
from fedcourtsai.paths import CasePaths
from fedcourtsai.schemas import (
    AgentFlag,
    AgentFlags,
    ContestForecast,
    Disposition,
    EventKind,
    Judgment,
    JusticeVote,
    PredictableEvent,
    Prediction,
    Stage,
)
from fedcourtsai.serialize import read_model, write_json, write_yaml
from tests.conftest import seed_merits_outcome

PREDICTORS = ["claude-baseline", "codex-baseline", "gemini-baseline"]
GRANT, ARGUED = "evt-order-judgment", "evt-argument-judgment"


def _event(data_root: Path, docket: int, event_id: str, opened: date, stage: Stage) -> None:
    write_yaml(
        CasePaths(data_root, "scotus", docket).event(event_id).event_file,
        PredictableEvent(
            event_id=event_id,
            case_id=f"scotus/{docket}",
            kind=EventKind.order,
            stage=stage,
            title="A v. B",
            opened_at=opened,
        ),
    )


def _predict(
    data_root: Path,
    docket: int,
    event_id: str,
    predictor_id: str,
    probability: float,
    *,
    run_id: str = "20261001T000000Z",
    created: datetime = datetime(2026, 10, 1, tzinfo=UTC),
) -> None:
    write_json(
        CasePaths(data_root, "scotus", docket).event(event_id).prediction(predictor_id, run_id),
        Prediction(
            case_id=f"scotus/{docket}",
            event_id=event_id,
            predictor_id=predictor_id,
            engine="claude-code",
            model="claude-fable-5",
            run_id=run_id,
            created_at=created,
            input_snapshot="record/snapshots/2026-10-01.json",
            granted=1,
            probability=probability,
            predicted_disposition=Disposition.other,
            judgment=Judgment.reversed,
            votes=[JusticeVote(justice="Roberts", vote="majority")],
        ),
    )


def _question(**fields: object) -> contest.ContestQuestion:
    base: dict[str, object] = {
        "id": "a-v-b",
        "title": "A v. B",
        "question": "Will the Court rule for A?",
        "resolution": "Yes if the Court reverses.",
        "case_id": "scotus/1",
        "yes_when": "disturbed",
        "match": "clean",
        "reviewed": True,
    }
    return contest.ContestQuestion.model_validate(base | fields)


def _build(data_root: Path, *questions: contest.ContestQuestion) -> ContestForecast:
    return contest.build_contest_forecast(
        contest.Contest(id="c", title="C", questions=list(questions)),
        data_root=data_root,
        predictors=PREDICTORS,
    )


@pytest.fixture
def ledger(tmp_path: Path) -> Path:
    """One case with a grant and an argued merits moment, forecast by all three."""
    _event(tmp_path, 1, GRANT, date(2026, 6, 1), Stage.merits)
    _event(tmp_path, 1, ARGUED, date(2026, 11, 3), Stage.merits)
    for predictor_id, early, late in zip(PREDICTORS, (0.5, 0.5, 0.5), (0.9, 0.8, 0.7), strict=True):
        _predict(tmp_path, 1, GRANT, predictor_id, early)
        _predict(tmp_path, 1, ARGUED, predictor_id, late)
    return tmp_path


def test_the_number_is_the_mean_of_each_predictors_latest_moment(ledger: Path) -> None:
    (row,) = _build(ledger, _question()).questions
    assert row.status == "forecast"
    assert row.probability_yes == pytest.approx(0.8)
    assert row.percent_yes == 80
    assert [(i.predictor_id, i.event_id) for i in row.inputs] == [(p, ARGUED) for p in PREDICTORS]
    assert {i.judgment for i in row.inputs} == {"reversed"}


def test_a_yes_on_the_undisturbed_side_is_the_complement(ledger: Path) -> None:
    (row,) = _build(ledger, _question(yes_when="undisturbed")).questions
    assert row.probability_yes == pytest.approx(0.2)
    assert row.percent_yes == 20


def test_a_late_rerun_of_an_earlier_moment_does_not_replace_the_later_moment(
    ledger: Path,
) -> None:
    _predict(
        ledger,
        1,
        GRANT,
        "claude-baseline",
        0.1,
        run_id="20261201T000000Z",
        created=datetime(2026, 12, 1, tzinfo=UTC),
    )
    (row,) = _build(ledger, _question()).questions
    assert row.inputs[0].event_id == ARGUED
    assert row.percent_yes == 80


def test_the_newest_run_on_the_latest_moment_is_the_one_read(ledger: Path) -> None:
    _predict(
        ledger,
        1,
        ARGUED,
        "claude-baseline",
        0.6,
        run_id="20261201T000000Z",
        created=datetime(2026, 12, 1, tzinfo=UTC),
    )
    (row,) = _build(ledger, _question()).questions
    assert row.inputs[0].run_id == "20261201T000000Z"
    assert row.probability_yes == pytest.approx(0.7)


def test_a_cert_stage_forecast_and_an_unlisted_predictor_are_not_read(ledger: Path) -> None:
    _event(ledger, 1, "evt-petition-disposition", date(2026, 12, 1), Stage.cert)
    _predict(ledger, 1, "evt-petition-disposition", "claude-baseline", 0.0)
    _predict(ledger, 1, ARGUED, "someone-else", 0.0)
    (row,) = _build(ledger, _question()).questions
    assert row.percent_yes == 80
    assert len(row.inputs) == 3


def test_two_moments_opened_on_one_day_keep_docket_order(tmp_path: Path) -> None:
    brief = "evt-brief-judgment"
    _event(tmp_path, 1, GRANT, date(2026, 6, 1), Stage.merits)
    _event(tmp_path, 1, brief, date(2026, 6, 1), Stage.merits)
    for predictor_id in PREDICTORS:
        _predict(tmp_path, 1, brief, predictor_id, 0.9)
        _predict(
            tmp_path,
            1,
            GRANT,
            predictor_id,
            0.1,
            run_id="20261201T000000Z",
            created=datetime(2026, 12, 1, tzinfo=UTC),
        )
    (row,) = _build(tmp_path, _question()).questions
    assert {i.event_id for i in row.inputs} == {brief}
    assert row.percent_yes == 90


def test_a_predictor_behind_a_moment_is_blended_and_the_row_says_so(tmp_path: Path) -> None:
    _event(tmp_path, 1, GRANT, date(2026, 6, 1), Stage.merits)
    _event(tmp_path, 1, ARGUED, date(2026, 11, 3), Stage.merits)
    _predict(tmp_path, 1, GRANT, "claude-baseline", 0.5)
    _predict(tmp_path, 1, ARGUED, "codex-baseline", 0.9)
    (row,) = _build(tmp_path, _question()).questions
    assert row.mixed_moments
    assert row.percent_yes == 70
    assert not _build(tmp_path, _question(reviewed=False)).questions[0].mixed_moments


def test_a_disclosed_forecast_exposure_rides_on_the_input(ledger: Path) -> None:
    flags = (
        CasePaths(ledger, "scotus", 1)
        .event(ARGUED)
        .prediction_flags("claude-baseline", "20261001T000000Z")
    )
    write_json(
        flags,
        AgentFlags(
            case_id="scotus/1",
            run_id="20261001T000000Z",
            role="predictor",
            actor_id="claude-baseline",
            flags=[
                AgentFlag(
                    category="forecast-exposure", severity="info", message="a market surfaced"
                )
            ],
        ),
    )
    (row,) = _build(ledger, _question()).questions
    assert [i.forecast_exposure for i in row.inputs] == [True, False, False]
    assert row.percent_yes == 80


def test_the_row_carries_the_mappings_match_and_note(ledger: Path) -> None:
    (row,) = _build(ledger, _question(match="approximate", note="a remand is a No")).questions
    assert (row.match, row.note) == ("approximate", "a remand is a No")
    assert (row.status, row.percent_yes) == ("reconciliation-owed", None)


def test_a_reviewed_mapping_to_a_case_the_ledger_lacks_is_refused(ledger: Path) -> None:
    with pytest.raises(contest.ContestMappingError, match="scotus/999"):
        _build(ledger, _question(case_id="scotus/999"))


def test_only_the_command_and_the_reconciliation_read_the_contest_module() -> None:
    package = Path(contest.__file__).parent
    importers = sorted(
        path.name
        for path in package.rglob("*.py")
        if path.name != "contest.py"
        and re.search(
            r"^from \.+ import \(?[^)]*\bcontest\b|^from \.+contest import",
            path.read_text(),
            re.M | re.S,
        )
    )
    assert importers == ["cli.py", "contest_reconcile.py"]


def test_an_unreviewed_mapping_gets_no_number(ledger: Path) -> None:
    (row,) = _build(ledger, _question(reviewed=False)).questions
    assert (row.status, row.percent_yes, row.inputs) == ("unreviewed", None, [])


def test_a_question_with_no_clean_match_is_listed_with_no_number(ledger: Path) -> None:
    (row,) = _build(ledger, _question(match="none", case_id=None, yes_when=None)).questions
    assert (row.status, row.percent_yes) == ("unmapped", None)


def test_one_predictor_is_not_an_aggregate(tmp_path: Path) -> None:
    _event(tmp_path, 1, GRANT, date(2026, 6, 1), Stage.merits)
    _predict(tmp_path, 1, GRANT, "claude-baseline", 0.9)
    (row,) = _build(tmp_path, _question()).questions
    assert (row.status, row.percent_yes, len(row.inputs)) == ("too-few-forecasts", None, 1)


def test_a_decided_case_gets_no_number(ledger: Path) -> None:
    seed_merits_outcome(ledger, "scotus", 1, resolved_at=date(2027, 1, 15))
    (row,) = _build(ledger, _question()).questions
    assert (row.status, row.percent_yes) == ("resolved", None)


@pytest.mark.parametrize(
    ("probability", "percent"),
    [(0.805, 81), (0.8049, 80), (0.999, 99), (0.001, 1), (1.0, 99), (0.0, 1), (0.5, 50)],
)
def test_the_entered_percent_rounds_half_up_inside_one_to_ninety_nine(
    probability: float, percent: int
) -> None:
    assert contest.percent_to_enter(probability) == percent


def test_a_reviewed_question_must_be_complete() -> None:
    with pytest.raises(ValidationError, match="wording"):
        _question(question=None)
    with pytest.raises(ValidationError, match="resolution"):
        _question(resolution=None)
    with pytest.raises(ValidationError):
        _question(case_id="scotus/25-123")
    with pytest.raises(ValidationError, match="names a case"):
        _question(yes_when=None)
    with pytest.raises(ValidationError, match="names a case"):
        _question(match="none")


def test_changes_name_new_moved_and_withdrawn_numbers(ledger: Path) -> None:
    before = _build(ledger, _question(), _question(id="gone"))
    assert contest.forecast_changes(None, before) == [
        "a-v-b: new entry 80% (3 predictor(s))",
        "gone: new entry 80% (3 predictor(s))",
    ]
    _predict(
        ledger,
        1,
        ARGUED,
        "claude-baseline",
        0.6,
        run_id="20261201T000000Z",
        created=datetime(2026, 12, 1, tzinfo=UTC),
    )
    after = _build(ledger, _question(), _question(id="gone", reviewed=False))
    assert contest.forecast_changes(before, after) == [
        "a-v-b: 80% -> 70% (-10 points, 3 predictor(s))",
        "gone: 80% -> no entry (unreviewed)",
    ]
    assert contest.forecast_changes(before, _build(ledger, _question())) == [
        "a-v-b: 80% -> 70% (-10 points, 3 predictor(s))",
        "gone: 80% -> no entry (dropped from the mapping)",
    ]
    assert contest.forecast_changes(after, after) == []


def _config(root: Path, question: contest.ContestQuestion) -> None:
    root.mkdir()
    (root / "contest.yaml").write_text(
        yaml.safe_dump(
            {
                "contests": [
                    {
                        "id": "c",
                        "title": "C",
                        "questions_read_on": "2026-12-12",
                        "questions": [question.model_dump(mode="json")],
                    }
                ]
            }
        )
    )
    (root / "predictors.yaml").write_text(
        yaml.safe_dump(
            {
                "predictors": [
                    {"id": pid, "engine": "claude-code", "prompt": "p.md"} for pid in PREDICTORS
                ]
            }
        )
    )


def test_the_command_writes_a_valid_artifact_and_reproduces_it(
    ledger: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    config_root = tmp_path / "config"
    _config(config_root, _question())
    monkeypatch.setenv("FEDCOURTS_DATA_ROOT", str(ledger))
    monkeypatch.setenv("FEDCOURTS_CONFIG_ROOT", str(config_root))
    dest = contest.forecast_path(ledger, "c")

    dry = CliRunner().invoke(app, ["contest-forecast", "--contest", "c", "--dry-run"])
    assert dry.exit_code == 0, dry.output
    assert not dest.exists()

    first = CliRunner().invoke(app, ["contest-forecast", "--contest", "c"])
    assert first.exit_code == 0, first.output
    assert "a-v-b: new entry 80% (3 predictor(s))" in first.output
    assert "match clean, judgments reversed/reversed/reversed" in first.output
    written = dest.read_bytes()
    assert read_model(dest, ContestForecast).rule == contest.CONTEST_RULE

    again = CliRunner().invoke(app, ["contest-forecast", "--contest", "c"])
    assert "0 number(s) changed" in again.output
    assert dest.read_bytes() == written

    missing = CliRunner().invoke(app, ["contest-forecast", "--contest", "nope"])
    assert missing.exit_code == 2


def test_the_committed_mapping_loads_and_names_ledger_shaped_cases() -> None:
    contests = contest.load_contests(Path("config"))
    assert [c.id for c in contests] == ["scotusblog-2026"]
    for question in contests[0].questions:
        assert question.case_id is None or question.case_id.startswith("scotus/")


def test_a_committed_number_not_yet_entered_is_owed(ledger: Path) -> None:
    never = _question()
    stale = _question(id="stale", entries=[{"entered_on": "2026-12-01", "percent_yes": 75}])
    current = _question(id="current", entries=[{"entered_on": "2026-12-01", "percent_yes": 80}])
    held = _question(id="held", reviewed=False)
    mapped = contest.Contest(id="c", title="C", questions=[never, stale, current, held])
    forecast = contest.build_contest_forecast(mapped, data_root=ledger, predictors=PREDICTORS)
    assert contest.entries_owed(mapped, forecast) == [
        "a-v-b: enter 80% (never entered)",
        "stale: enter 80% (75% entered 2026-12-01)",
    ]
    assert contest.participation(mapped) == (2, 4, 4)
    note = contest.refresh_note(mapped, None, forecast)
    assert "**To enter by hand (2)**" in note
    assert "2 of 4 launched question(s) hold an entry, which is below the 4 that 80% needs" in note
    assert "1 mapping(s) await review" in note


def test_the_note_lists_pending_merits_cases_no_question_asks_about(ledger: Path) -> None:
    _event(ledger, 2, GRANT, date(2026, 12, 14), Stage.merits)  # opened after the read
    _event(ledger, 3, GRANT, date(2026, 12, 12), Stage.merits)  # opened on the read day
    _event(ledger, 4, GRANT, date(2026, 12, 14), Stage.merits)  # asked through also_covers
    _event(ledger, 5, GRANT, date(2026, 12, 14), Stage.merits)  # decided
    seed_merits_outcome(ledger, "scotus", 5, resolved_at=date(2026, 12, 15), event_id=GRANT)
    _event(ledger, 6, "evt-petition-disposition", date(2026, 12, 14), Stage.cert)  # not merits
    _event(ledger, 7, GRANT, date(2026, 12, 14), Stage.merits)  # same day as case 2
    _event(ledger, 8, GRANT, date(2026, 10, 5), Stage.merits)  # briefed later; dated by its grant
    _event(ledger, 8, "evt-brief-judgment", date(2026, 12, 14), Stage.merits)
    mapped = contest.Contest(
        id="c",
        title="C",
        questions_read_on=date(2026, 12, 12),
        questions=[_question(also_covers=["scotus/4"])],
    )
    unasked = contest.unasked_merits_cases(mapped, data_root=ledger)
    assert unasked == [
        contest.UnaskedCase("scotus/2", date(2026, 12, 14)),
        contest.UnaskedCase("scotus/7", date(2026, 12, 14)),
        contest.UnaskedCase("scotus/3", date(2026, 12, 12)),
        contest.UnaskedCase("scotus/8", date(2026, 10, 5)),
    ]
    forecast = contest.build_contest_forecast(mapped, data_root=ledger, predictors=PREDICTORS)
    note = contest.refresh_note(mapped, None, forecast, unasked=unasked)
    assert "with no question (4), 2 opened since" in note
    assert (
        "- scotus/2, opened 2026-12-14 (since the last read)\n"
        "- scotus/7, opened 2026-12-14 (since the last read)\n"
        "- scotus/3, opened 2026-12-12\n"
        "- scotus/8, opened 2026-10-05\n"
    ) in note
    # A contest that records no read of its site lists nothing.
    unread = mapped.model_copy(update={"questions_read_on": None})
    assert "no question" not in contest.refresh_note(unread, None, forecast, unasked=unasked)


def test_participation_rounds_the_floor_up() -> None:
    questions = [
        _question(id=f"q{n}", entries=[{"entered_on": "2026-12-01", "percent_yes": 50}])
        for n in range(12)
    ] + [_question(id=f"u{n}") for n in range(3)]
    assert contest.participation(contest.Contest(id="c", title="C", questions=questions)) == (
        12,
        15,
        12,
    )


def test_entries_are_listed_oldest_first() -> None:
    with pytest.raises(ValidationError, match="oldest first"):
        _question(
            entries=[
                {"entered_on": "2026-12-02", "percent_yes": 80},
                {"entered_on": "2026-12-01", "percent_yes": 75},
            ]
        )


def test_the_command_writes_the_refresh_note(
    ledger: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    config_root = tmp_path / "config"
    _config(config_root, _question())
    monkeypatch.setenv("FEDCOURTS_DATA_ROOT", str(ledger))
    monkeypatch.setenv("FEDCOURTS_CONFIG_ROOT", str(config_root))
    note = tmp_path / "note.md"
    result = CliRunner().invoke(
        app, ["contest-forecast", "--contest", "c", "--dry-run", "--note-out", str(note)]
    )
    assert result.exit_code == 0, result.output
    assert "- a-v-b: new entry 80% (3 predictor(s))" in note.read_text()
    assert "- a-v-b: enter 80% (never entered)" in note.read_text()
    assert "**Pending merits cases with no question (0), 0 opened since" in note.read_text()


def test_the_contest_jail_admits_a_written_forecast_and_nothing_else() -> None:
    artifact = "data/contest/scotusblog-2026/contest-forecast.json"
    readings = "data/contest/scotusblog-2026/contest-reconciliations.json"
    assert_contest_within_jail(
        [PathChange("A", artifact), PathChange("M", artifact), PathChange("M", readings)]
    )
    for change in (
        PathChange("D", artifact),
        PathChange("D", readings),
        PathChange("M", "config/contest.yaml"),
        PathChange("A", "data/contest/scotusblog-2026/other.json"),
        PathChange("A", "data/contest/a/b/contest-forecast.json"),
        PathChange("M", "data/cases/scotus/1/events/evt-order-judgment/outcome.json"),
    ):
        with pytest.raises(PathJailError):
            assert_contest_within_jail([change])


def test_the_jail_command_exits_nonzero_on_a_violation(tmp_path: Path) -> None:
    changes = tmp_path / "changes.txt"
    changes.write_text("M\tdata/contest/scotusblog-2026/contest-forecast.json\n")
    assert (
        CliRunner()
        .invoke(app, ["assert-contest-paths", "--name-status-file", str(changes)])
        .exit_code
        == 0
    )
    changes.write_text("M\tsrc/fedcourtsai/contest.py\n")
    assert (
        CliRunner()
        .invoke(app, ["assert-contest-paths", "--name-status-file", str(changes)])
        .exit_code
        == 1
    )
