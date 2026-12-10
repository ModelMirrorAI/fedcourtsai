"""The contest reconciliation: what is owed, what a response may write, and the rule over it."""

from __future__ import annotations

import json
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

import httpx
import pytest
from typer.testing import CliRunner

from fedcourtsai import contest, contest_reconcile
from fedcourtsai.claude_auth import ApiKey
from fedcourtsai.cli import app
from fedcourtsai.paths import CasePaths
from fedcourtsai.pricing import TokenCounts
from fedcourtsai.schemas import ContestForecast, ContestReconciliations
from fedcourtsai.serialize import read_model, write_json
from fedcourtsai.summaries import CallResult
from fedcourtsai.validate import validate_ledger
from tests.test_contest import ARGUED, PREDICTORS, _config, _predict, _question, ledger

__all__ = ["ledger"]

PROMPT = b"the prompt"
FAKE_KEY = "test-contest-key-0123456789abcdef"
GOOD = json.dumps(
    {
        "rationale": "A remand without a ruling on the issue is disturbed but not a Yes.",
        "yes_given_disturbed": 0.5,
        "yes_given_undisturbed": 0.0,
    }
)


def _contest(*questions: contest.ContestQuestion, **reconciler: int) -> contest.Contest:
    return contest.Contest.model_validate(
        {
            "id": "c",
            "title": "C",
            "reconciler": reconciler,
            "questions": [question.model_dump(mode="json") for question in questions],
        }
    )


def _response(text: str, stop: str = "end_turn") -> httpx.Response:
    return httpx.Response(
        200,
        json={
            "content": [{"type": "text", "text": text}],
            "stop_reason": stop,
            "usage": {"input_tokens": 4_000, "output_tokens": 200},
        },
    )


def _reconcile(
    data_root: Path,
    which: contest.Contest,
    handler: Callable[[httpx.Request], httpx.Response],
    committed: ContestReconciliations | None = None,
) -> contest_reconcile.ReconcileOutcome:
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        return contest_reconcile.reconcile(
            which,
            data_root=data_root,
            predictors=PREDICTORS,
            prompt=PROMPT,
            committed=committed,
            client=client,
            credential=ApiKey(FAKE_KEY),
        )


def _build(
    data_root: Path, which: contest.Contest, readings: ContestReconciliations | None
) -> ContestForecast:
    return contest.build_contest_forecast(
        which, data_root=data_root, predictors=PREDICTORS, reconciliations=readings, prompt=PROMPT
    )


APPROXIMATE = _question(match="approximate", note="a remand is a No")


def test_an_approximate_number_carries_each_forecast_through_its_reading(ledger: Path) -> None:
    which = _contest(APPROXIMATE)
    outcome = _reconcile(ledger, which, lambda request: _response(GOOD))
    assert outcome.written == [f"a-v-b / {predictor}" for predictor in PREDICTORS]
    assert (outcome.kept, outcome.rejected, outcome.deferred) == (0, [], 0)
    assert outcome.cost_usd > 0

    (row,) = _build(ledger, which, outcome.reconciliations).questions
    # The argued forecasts are 0.9, 0.8 and 0.7, each halved by the reading.
    assert row.status == "forecast"
    assert row.probability_yes == pytest.approx(0.4)
    assert (row.percent_yes, row.percent_yes_on_the_binary) == (40, 80)
    assert [item.probability_yes for item in row.inputs] == [0.45, 0.4, 0.35]
    assert {item.event_id for item in row.inputs} == {ARGUED}


def test_a_clean_match_needs_no_reading_and_is_the_binary(ledger: Path) -> None:
    which = _contest(_question())
    outcome = _reconcile(ledger, which, lambda request: pytest.fail("called"))
    assert outcome.reconciliations.reconciliations == []
    (row,) = _build(ledger, which, None).questions
    assert (row.percent_yes, row.percent_yes_on_the_binary) == (80, 80)
    assert [(i.yes_given_disturbed, i.yes_given_undisturbed) for i in row.inputs] == [(1, 0)] * 3


def test_each_request_carries_one_forecast_and_no_tools(ledger: Path) -> None:
    cell = (
        CasePaths(ledger, "scotus", 1)
        .event(ARGUED)
        .prediction_dir("codex-baseline", "20261001T000000Z")
    )
    (cell / "reasoning.md").write_text("The Court will vacate and remand.")
    bodies: list[dict[str, object]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.content))
        return _response(GOOD)

    _reconcile(ledger, _contest(APPROXIMATE), handler)
    assert len(bodies) == 3
    assert all("tools" not in body and body["system"] == "the prompt" for body in bodies)
    texts = [body["messages"][0]["content"] for body in bodies]  # type: ignore[index]
    assert [("vacate and remand" in text) for text in texts] == [False, True, False]
    assert all(
        "Will the Court rule for A?" in text and "a remand is a No" in text for text in texts
    )
    assert all("Yes if the Court reverses." in text for text in texts)


def test_a_current_reading_is_kept_and_a_new_run_owes_one(ledger: Path) -> None:
    which = _contest(APPROXIMATE)
    first = _reconcile(ledger, which, lambda request: _response(GOOD)).reconciliations
    again = _reconcile(ledger, which, lambda request: pytest.fail("called"), first)
    assert (again.kept, again.written) == (3, [])
    assert again.reconciliations == first

    _predict(
        ledger,
        1,
        ARGUED,
        "codex-baseline",
        0.6,
        run_id="20261201T000000Z",
        created=datetime(2026, 12, 1, tzinfo=UTC),
    )
    (row,) = _build(ledger, which, first).questions
    assert (row.status, row.percent_yes) == ("reconciliation-owed", None)
    later = _reconcile(ledger, which, lambda request: _response(GOOD), first)
    assert (later.kept, later.written) == (2, ["a-v-b / codex-baseline"])
    runs = {r.predictor_id: r.run_id for r in later.reconciliations.reconciliations}
    assert runs["codex-baseline"] == "20261201T000000Z"


def test_a_changed_prompt_wording_or_model_owes_every_reading(ledger: Path) -> None:
    which = _contest(APPROXIMATE)
    readings = _reconcile(ledger, which, lambda request: _response(GOOD)).reconciliations
    reworded = _contest(_question(match="approximate", note="a remand is a No", resolution="New."))
    assert _build(ledger, reworded, readings).questions[0].status == "reconciliation-owed"
    other_prompt = contest.build_contest_forecast(
        which, data_root=ledger, predictors=PREDICTORS, reconciliations=readings, prompt=b"other"
    )
    assert other_prompt.questions[0].status == "reconciliation-owed"
    other_model = which.model_copy(
        update={"reconciler": contest.ReconcilerConfig(model="claude-sonnet-5")}
    )
    assert _build(ledger, other_model, readings).questions[0].status == "reconciliation-owed"


def test_a_reading_of_a_dropped_question_is_dropped(ledger: Path) -> None:
    readings = _reconcile(
        ledger, _contest(APPROXIMATE), lambda request: _response(GOOD)
    ).reconciliations
    outcome = _reconcile(ledger, _contest(_question()), lambda r: pytest.fail("called"), readings)
    assert outcome.reconciliations.reconciliations == []


def test_the_cap_defers_the_rest_and_a_refusal_stays_owed(ledger: Path) -> None:
    capped = _reconcile(ledger, _contest(APPROXIMATE, max_calls=2), lambda r: _response(GOOD))
    assert (len(capped.written), capped.deferred) == (2, 1)

    answers = iter([_response(GOOD), _response("not json"), _response(GOOD, stop="max_tokens")])
    outcome = _reconcile(ledger, _contest(APPROXIMATE), lambda request: next(answers))
    assert outcome.written == ["a-v-b / claude-baseline"]
    assert outcome.rejected == [
        ("a-v-b / codex-baseline", "not a JSON object"),
        ("a-v-b / gemini-baseline", "stop_reason max_tokens"),
    ]
    (row,) = _build(ledger, _contest(APPROXIMATE), outcome.reconciliations).questions
    assert row.status == "reconciliation-owed"


def _reading(**fields: object) -> str:
    return json.dumps(json.loads(GOOD) | fields)


@pytest.mark.parametrize(
    ("text", "yes_when", "reason"),
    [
        ("Here you go: {}", "disturbed", "not a JSON object"),
        (json.dumps({"yes_given_disturbed": 0.5}), "disturbed", "not the three keys"),
        (_reading(extra=1), "disturbed", "not the three keys"),
        (_reading(yes_given_disturbed="0.5"), "disturbed", "is not a number"),
        (_reading(yes_given_disturbed=True), "disturbed", "is not a number"),
        (_reading(yes_given_undisturbed=1.2), "disturbed", "outside 0-1"),
        (_reading(rationale="  "), "disturbed", "rationale is empty"),
        (_reading(rationale="a\nb"), "disturbed", "one short paragraph"),
        (_reading(rationale="x" * 701), "disturbed", "one short paragraph"),
        (_reading(rationale="see https://example.com"), "disturbed", "a URL"),
        (_reading(rationale="<img src=x>"), "disturbed", "an HTML tag"),
        (_reading(rationale="see [the note]"), "disturbed", "a bracket or a backtick"),
        (_reading(), "undisturbed", "against the reviewed side"),
        (
            _reading(yes_given_disturbed=0.1, yes_given_undisturbed=0.6),
            "disturbed",
            "against the reviewed side",
        ),
    ],
)
def test_a_response_off_the_contract_is_refused(text: str, yes_when: str, reason: str) -> None:
    with pytest.raises(contest_reconcile.ReadingRejected, match=reason):
        contest_reconcile.parse_reading(text, yes_when)


def test_a_fenced_response_parses_and_the_numbers_are_rounded() -> None:
    text = "```json\n" + _reading(yes_given_disturbed=0.123456) + "\n```"
    assert contest_reconcile.parse_reading(text, "disturbed")[1:] == (0.1235, 0.0)


def test_a_response_echoing_the_credential_is_not_written(ledger: Path) -> None:
    leaked = _reading(rationale=f"the key is {FAKE_KEY}")
    outcome = _reconcile(ledger, _contest(APPROXIMATE, max_calls=1), lambda r: _response(leaked))
    assert outcome.rejected == [("a-v-b / claude-baseline", "secret-scan finding")]
    assert outcome.reconciliations.reconciliations == []


def test_a_committed_reading_that_reverses_the_side_is_not_current(ledger: Path) -> None:
    which = _contest(APPROXIMATE)
    readings = _reconcile(ledger, which, lambda request: _response(GOOD)).reconciliations
    flipped = _contest(_question(match="approximate", note="a remand is a No"))
    row = readings.reconciliations[0].model_copy(
        update={"yes_given_disturbed": 0.0, "yes_given_undisturbed": 0.5}
    )
    tampered = readings.model_copy(update={"reconciliations": [row, *readings.reconciliations[1:]]})
    assert _build(ledger, flipped, tampered).questions[0].status == "reconciliation-owed"


def test_the_commands_plan_write_and_build_from_the_committed_file(
    ledger: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    config_root = tmp_path / "config"
    _config(config_root, APPROXIMATE)
    monkeypatch.setenv("FEDCOURTS_DATA_ROOT", str(ledger))
    monkeypatch.setenv("FEDCOURTS_CONFIG_ROOT", str(config_root))
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_FEDERATION_RULE_ID", raising=False)
    dest = contest.reconciliations_path(ledger, "c")

    plan = CliRunner().invoke(app, ["contest-reconcile", "--contest", "c", "--dry-run"])
    assert plan.exit_code == 0, plan.output
    assert "0 current, 3 owed" in plan.output
    assert not dest.exists()

    bare = CliRunner().invoke(app, ["contest-reconcile", "--contest", "c"])
    assert bare.exit_code == 2
    owed = CliRunner().invoke(app, ["contest-forecast", "--contest", "c", "--dry-run"])
    assert "a-v-b: reconciliation-owed, no entry" in owed.output

    monkeypatch.setenv("ANTHROPIC_API_KEY", FAKE_KEY)
    monkeypatch.setattr(
        contest_reconcile,
        "call_messages_api",
        lambda *args, **kwargs: CallResult(GOOD, "end_turn", TokenCounts(4_000, 200)),
    )
    run = CliRunner().invoke(app, ["contest-reconcile", "--contest", "c"])
    assert run.exit_code == 0, run.output
    assert "0 kept, 3 written, 0 not written" in run.output
    assert len(read_model(dest, ContestReconciliations).reconciliations) == 3
    assert validate_ledger(ledger).ok

    built = CliRunner().invoke(app, ["contest-forecast", "--contest", "c"])
    assert "a-v-b: forecast, 40% yes, 3 predictor(s), match approximate" in built.output
    assert "80% on the mapped side alone" in built.output

    monkeypatch.setattr(
        contest_reconcile, "call_messages_api", lambda *a, **k: pytest.fail("called")
    )
    quiet = CliRunner().invoke(app, ["contest-reconcile", "--contest", "c"])
    assert quiet.exit_code == 0 and "3 kept, 0 written" in quiet.output


def test_the_committed_prompt_asks_for_the_keys_the_harness_parses() -> None:
    prompt = contest.RECONCILE_PROMPT_PATH.read_text()
    assert all(key in prompt for key in contest_reconcile._KEYS)
    example = '{"rationale": "...", "yes_given_disturbed": 0.0, "yes_given_undisturbed": 0.0}'
    assert example in prompt
    assert tuple(json.loads(example)) == contest_reconcile._KEYS


def test_the_reconciliations_file_holds_one_sorted_row_per_pair(ledger: Path) -> None:
    readings = _reconcile(
        ledger, _contest(APPROXIMATE), lambda request: _response(GOOD)
    ).reconciliations
    rows = readings.reconciliations
    with pytest.raises(ValueError, match="one per pair"):
        ContestReconciliations(contest_id="c", reconciliations=[rows[1], rows[0]])
    with pytest.raises(ValueError, match="one per pair"):
        ContestReconciliations(contest_id="c", reconciliations=[rows[0], rows[0]])
    path = contest.reconciliations_path(ledger, "c")
    write_json(path, readings)
    assert read_model(path, ContestReconciliations) == readings
