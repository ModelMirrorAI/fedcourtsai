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
    assert (row.match, row.note, row.status) == ("approximate", "a remand is a No", "forecast")


def test_a_reviewed_mapping_to_a_case_the_ledger_lacks_is_refused(ledger: Path) -> None:
    with pytest.raises(contest.ContestMappingError, match="scotus/999"):
        _build(ledger, _question(case_id="scotus/999"))


def test_nothing_but_the_command_reads_the_contest_module() -> None:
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
    assert importers == ["cli.py"]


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
                    {"id": "c", "title": "C", "questions": [question.model_dump(mode="json")]}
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
