"""The contest reconciliation: what is owed, what a response may write, and the rule over it."""

from __future__ import annotations

import json
from collections.abc import Callable, Iterator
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
from fedcourtsai.summaries import CallResult, SummaryCallError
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
            # The model thinks before it answers; only the text block is read.
            "content": [
                {"type": "thinking", "thinking": "", "signature": "sig"},
                {"type": "text", "text": text},
            ],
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
    assert (outcome.kept, outcome.refused, outcome.failed, outcome.deferred) == (0, [], [], 0)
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
    # The configured model answers a request that turns thinking off with a
    # 400, so depth is asked for as effort and no `thinking` key is sent.
    assert all(
        "thinking" not in body and body["output_config"] == {"effort": "low"} for body in bodies
    )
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


def test_the_cap_and_the_budget_defer_the_rest(ledger: Path) -> None:
    capped = _reconcile(ledger, _contest(APPROXIMATE, max_calls=2), lambda r: _response(GOOD))
    assert (len(capped.written), capped.deferred) == (2, 1)

    clock = iter([True, False])
    with httpx.Client(transport=httpx.MockTransport(lambda r: _response(GOOD))) as client:
        timed = contest_reconcile.reconcile(
            _contest(APPROXIMATE),
            data_root=ledger,
            predictors=PREDICTORS,
            prompt=PROMPT,
            committed=None,
            client=client,
            credential=ApiKey(FAKE_KEY),
            may_continue=lambda: next(clock),
        )
    assert (timed.written, timed.deferred) == (["a-v-b / claude-baseline"], 2)
    assert len(timed.reconciliations.reconciliations) == 1


def test_a_refused_response_is_recorded_and_not_asked_again(ledger: Path) -> None:
    which = _contest(APPROXIMATE)
    answers = iter(
        [
            _response(GOOD),
            _response("not json"),
            _response("still not json"),
            _response(GOOD, stop="max_tokens"),
        ]
    )
    outcome = _reconcile(ledger, which, lambda request: next(answers))
    assert outcome.written == ["a-v-b / claude-baseline"]
    assert outcome.refused == [
        ("a-v-b / codex-baseline", "not-the-object-asked-for"),
        ("a-v-b / gemini-baseline", "did-not-end-normally"),
    ]
    assert outcome.cost_usd > 0
    file = outcome.reconciliations
    assert [r.predictor_id for r in file.refusals] == ["codex-baseline", "gemini-baseline"]
    # The shape refusal was asked for twice and its usage sums both; the other stands at one.
    assert [(r.asks, r.usage.input_tokens) for r in file.refusals] == [(2, 8_000), (1, 4_000)]
    assert all(r.usage.estimated_cost_usd > 0 for r in file.refusals)
    (row,) = _build(ledger, which, file).questions
    assert (row.status, row.percent_yes) == ("reconciliation-refused", None)
    assert "waits for a person (1)" in contest.refresh_note(
        which, None, _build(ledger, which, file)
    )

    again = _reconcile(ledger, which, lambda request: pytest.fail("called"), file)
    assert (again.kept, again.written, again.refused) == (3, [], [])
    assert again.reconciliations == file

    # An edit to the row is a new request, which clears the refusals.
    edited = _contest(_question(match="approximate", note="a remand is a No; so is a DIG"))
    cleared = _reconcile(ledger, edited, lambda request: _response(GOOD), file)
    assert (len(cleared.written), cleared.reconciliations.refusals) == (3, [])


def test_a_response_refused_for_its_shape_is_asked_for_once_more(ledger: Path) -> None:
    which = _contest(APPROXIMATE)
    fenced_wrong = json.dumps({"rationale": "A [link](x).", "yes_given_disturbed": 0.5})
    answers = iter([_response(GOOD), _response(fenced_wrong), _response(GOOD), _response(GOOD)])
    outcome = _reconcile(ledger, which, lambda request: next(answers))
    assert (len(outcome.written), outcome.refused, outcome.asked_once) == (3, [], [])
    assert outcome.second_asks == ["a-v-b / codex-baseline"]
    assert "- written: a-v-b / codex-baseline (on the second ask)" in (
        contest_reconcile.render_outcome(which, outcome)
    )
    assert outcome.reconciliations.refusals == []
    by_predictor = {r.predictor_id: r for r in outcome.reconciliations.reconciliations}
    assert (by_predictor["codex-baseline"].asks, by_predictor["claude-baseline"].asks) == (2, 1)
    assert by_predictor["codex-baseline"].usage.input_tokens == 8_000
    assert by_predictor["claude-baseline"].usage.input_tokens == 4_000


def test_a_refusal_on_the_readings_own_values_is_never_asked_again(ledger: Path) -> None:
    reversed_side = json.dumps(
        {"rationale": "A plain reading.", "yes_given_disturbed": 0.1, "yes_given_undisturbed": 0.9}
    )
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return _response(reversed_side)

    outcome = _reconcile(ledger, _contest(APPROXIMATE), handler)
    assert len(calls) == 3
    # A rationale off the contract does not turn a refusal on the values into one of shape.
    marked = json.loads(reversed_side) | {"rationale": "A [bracketed] reading."}
    with pytest.raises(contest_reconcile.ReadingRejected) as caught:
        contest_reconcile.parse_reading(json.dumps(marked), "disturbed")
    assert caught.value.reason == "against-the-reviewed-side"
    assert [r.reason for r in outcome.reconciliations.refusals] == ["against-the-reviewed-side"] * 3
    assert [r.asks for r in outcome.reconciliations.refusals] == [1, 1, 1]


def test_a_second_ask_the_cap_defers_is_made_at_the_next_run(ledger: Path) -> None:
    which = _contest(APPROXIMATE, max_calls=1)
    first = _reconcile(ledger, which, lambda request: _response("not json"))
    assert (first.refused, first.deferred) == ([], 2)
    assert first.asked_once == [("a-v-b / claude-baseline", "not-the-object-asked-for")]
    (row,) = first.reconciliations.refusals
    assert (row.asks, contest.refusal_is_final(row)) == (1, False)
    # The question reads as owed, not as waiting for a person, and the plan lists the ask.
    (question,) = _build(ledger, which, first.reconciliations).questions
    assert question.status == "reconciliation-owed"
    _, refused, owed = contest_reconcile.owed_requests(
        which,
        data_root=ledger,
        predictors=PREDICTORS,
        prompt=PROMPT,
        committed=first.reconciliations,
    )
    assert (refused, len(owed)) == ({}, 3)

    # A refusal committed without the count is one ask, so it is asked once more.
    legacy = ContestReconciliations.model_validate(
        {
            **first.reconciliations.model_dump(mode="json"),
            "refusals": [{k: v for k, v in row.model_dump(mode="json").items() if k != "asks"}],
        }
    )
    again = _reconcile(ledger, which, lambda request: _response("not json"), legacy)
    assert again.refused == [("a-v-b / claude-baseline", "not-the-object-asked-for")]
    (final,) = again.reconciliations.refusals
    assert (final.asks, final.usage.input_tokens) == (2, 8_000)

    healed = _reconcile(ledger, which, lambda request: _response(GOOD), legacy)
    assert healed.written == ["a-v-b / claude-baseline"]
    assert healed.reconciliations.refusals == []
    assert healed.reconciliations.reconciliations[0].usage.input_tokens == 8_000

    # A failed call leaves the once-refused row as it was.
    failed = _reconcile(ledger, which, lambda request: httpx.Response(400), legacy)
    assert failed.reconciliations.refusals == legacy.refusals


def test_a_once_refused_row_a_run_never_reaches_keeps_its_count(ledger: Path) -> None:
    which = _contest(APPROXIMATE, max_calls=3)
    answers = iter([httpx.Response(400), httpx.Response(400), _response("not json")])
    first = _reconcile(ledger, which, lambda request: next(answers)).reconciliations
    assert [(r.predictor_id, r.asks) for r in first.refusals] == [("gemini-baseline", 1)]

    # The cap, then the clock, stops a run before it reaches the once-refused request.
    capped = _reconcile(
        ledger, _contest(APPROXIMATE, max_calls=1), lambda request: _response(GOOD), first
    )
    assert (capped.written, capped.asked_once) == (["a-v-b / claude-baseline"], [])
    assert capped.reconciliations.refusals == first.refusals
    with httpx.Client(transport=httpx.MockTransport(lambda r: pytest.fail("called"))) as client:
        timed = contest_reconcile.reconcile(
            which,
            data_root=ledger,
            predictors=PREDICTORS,
            prompt=PROMPT,
            committed=first,
            client=client,
            credential=ApiKey(FAKE_KEY),
            may_continue=lambda: False,
        )
    assert (timed.deferred, timed.asked_once) == (3, [])
    assert timed.reconciliations.refusals == first.refusals

    # So the request is sent exactly once more, however many runs passed between.
    calls: list[int] = []

    def malformed(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return _response("not json")

    last = _reconcile(ledger, which, malformed, capped.reconciliations)
    # codex-baseline, never answered before, is asked twice; gemini-baseline once more.
    by_predictor = {r.predictor_id: r for r in last.reconciliations.refusals}
    final = by_predictor["gemini-baseline"]
    assert (len(calls), final.asks, final.usage.input_tokens) == (3, 2, 8_000)
    assert by_predictor["codex-baseline"].asks == 2


def test_a_larger_output_cap_or_another_effort_asks_a_refused_reading_again(
    ledger: Path,
) -> None:
    which = _contest(APPROXIMATE)
    file = _reconcile(
        ledger, which, lambda request: _response(GOOD, stop="max_tokens")
    ).reconciliations
    assert [r.reason for r in file.refusals] == ["did-not-end-normally"] * 3
    for settings in ({"max_output_tokens": 8000}, {"effort": "medium"}):
        changed = contest.Contest.model_validate(
            {**which.model_dump(mode="json"), "reconciler": settings}
        )
        again = _reconcile(ledger, changed, lambda request: _response(GOOD), file)
        assert (len(again.written), again.reconciliations.refusals) == (3, [])


def test_a_failed_call_is_recorded_nowhere_and_stays_owed(ledger: Path) -> None:
    which = _contest(APPROXIMATE)
    answers = iter([_response(GOOD), httpx.Response(400), _response(GOOD)])
    outcome = _reconcile(ledger, which, lambda request: next(answers))
    assert outcome.failed == [("a-v-b / codex-baseline", "HTTP 400")]
    # The API's error type rides along, and its message, which can quote the request, does not.
    refusal = httpx.Response(
        400, json={"error": {"type": "invalid_request_error", "message": "thinking: no"}}
    )
    named = _reconcile(ledger, _contest(APPROXIMATE, max_calls=1), lambda request: refusal)
    assert named.failed == [("a-v-b / claude-baseline", "HTTP 400 invalid_request_error")]
    assert (len(outcome.written), outcome.reconciliations.refusals) == (2, [])
    assert _build(ledger, which, outcome.reconciliations).questions[0].status == (
        "reconciliation-owed"
    )
    later = _reconcile(ledger, which, lambda request: _response(GOOD), outcome.reconciliations)
    assert later.written == ["a-v-b / codex-baseline"]


def test_a_yes_on_the_undisturbed_side_is_carried_through_its_own_conditionals(
    ledger: Path,
) -> None:
    which = _contest(_question(match="approximate", yes_when="undisturbed"))
    reading = _reading(yes_given_disturbed=0.1, yes_given_undisturbed=0.9)
    outcome = _reconcile(ledger, which, lambda request: _response(reading))
    (row,) = _build(ledger, which, outcome.reconciliations).questions
    # P(disturbed) 0.9, 0.8, 0.7: each is p * 0.1 + (1 - p) * 0.9.
    assert [item.probability_yes for item in row.inputs] == [0.18, 0.26, 0.34]
    assert (row.percent_yes, row.percent_yes_on_the_binary) == (26, 20)


def test_a_rerun_with_the_same_text_still_owes_its_own_reading(ledger: Path) -> None:
    which = _contest(APPROXIMATE)
    readings = _reconcile(ledger, which, lambda request: _response(GOOD)).reconciliations
    _predict(
        ledger,
        1,
        ARGUED,
        "codex-baseline",
        0.8,
        run_id="20261201T000000Z",
        created=datetime(2026, 12, 1, tzinfo=UTC),
    )
    later = _reconcile(ledger, which, lambda request: _response(GOOD), readings)
    assert (later.kept, later.written) == (2, ["a-v-b / codex-baseline"])


def test_a_long_document_is_cut_and_marked(ledger: Path) -> None:
    cell = (
        CasePaths(ledger, "scotus", 1)
        .event(ARGUED)
        .prediction_dir("codex-baseline", "20261001T000000Z")
    )
    (cell / "reasoning.md").write_text("x" * 1_500)
    which = _contest(APPROXIMATE, max_document_chars=1_000)
    requests = contest.reconcile_requests(
        which, data_root=ledger, predictors=PREDICTORS, prompt=PROMPT
    )
    text = next(r.text for r in requests if r.item.predictor_id == "codex-baseline")
    assert "x" * 1_000 + "\n[truncated: 1000 of 1500 characters shown]" in text
    assert "x" * 1_001 not in text


def test_the_reconciler_names_a_priced_model_and_a_bounded_document_cap() -> None:
    with pytest.raises(ValueError, match="MODEL_RATES"):
        contest.ReconcilerConfig(model="nope")
    with pytest.raises(ValueError, match="max_document_chars"):
        contest.ReconcilerConfig(max_document_chars=60_001)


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
        (_reading(rationale="it is **likely**"), "disturbed", "emphasis markup"),
        (
            '{"rationale": "r", "yes_given_disturbed": NaN, "yes_given_undisturbed": 0}',
            "disturbed",
            "is not a number",
        ),
        (
            '{"rationale": "r", "yes_given_disturbed": 1e400, "yes_given_undisturbed": 0}',
            "disturbed",
            "is not a number",
        ),
        (_reading(), "undisturbed", "against-the-reviewed-side"),
        (
            _reading(yes_given_disturbed=0.1, yes_given_undisturbed=0.6),
            "disturbed",
            "against-the-reviewed-side",
        ),
        (_reading(), "Disturbed", "against-the-reviewed-side"),
        (_reading(yes_given_undisturbed=0.5), "disturbed", "no-dependence-on-the-judgment"),
        (
            _reading(yes_given_disturbed=0.50001, yes_given_undisturbed=0.50004),
            "disturbed",
            "no-dependence-on-the-judgment",
        ),
    ],
)
def test_a_response_off_the_contract_is_refused(text: str, yes_when: str, reason: str) -> None:
    with pytest.raises(contest_reconcile.ReadingRejected, match=reason):
        contest_reconcile.parse_reading(text, yes_when)


def test_a_fenced_response_parses_and_the_numbers_are_rounded() -> None:
    text = "```json\n" + _reading(yes_given_disturbed=0.123456) + "\n```"
    assert contest_reconcile.parse_reading(text, "disturbed")[1:] == (0.1235, 0.0)
    zero = contest_reconcile.parse_reading(_reading(yes_given_undisturbed=-0.0), "disturbed")[2]
    assert str(zero) == "0.0"


def test_a_response_echoing_the_credential_is_not_written(ledger: Path) -> None:
    leaked = _reading(rationale=f"the key is {FAKE_KEY}")
    outcome = _reconcile(ledger, _contest(APPROXIMATE, max_calls=1), lambda r: _response(leaked))
    assert outcome.refused == [("a-v-b / claude-baseline", "secret-scan-finding")]
    assert outcome.reconciliations.reconciliations == []
    assert FAKE_KEY not in outcome.reconciliations.model_dump_json()


def test_a_committed_reading_that_reverses_the_side_is_not_current(ledger: Path) -> None:
    which = _contest(APPROXIMATE)
    readings = _reconcile(ledger, which, lambda request: _response(GOOD)).reconciliations
    row = readings.reconciliations[0].model_copy(
        update={"yes_given_disturbed": 0.0, "yes_given_undisturbed": 0.5}
    )
    tampered = readings.model_copy(update={"reconciliations": [row, *readings.reconciliations[1:]]})
    assert _build(ledger, which, tampered).questions[0].status == "reconciliation-owed"
    level = row.model_copy(update={"yes_given_disturbed": 0.5, "yes_given_undisturbed": 0.5})
    tampered = readings.model_copy(
        update={"reconciliations": [level, *readings.reconciliations[1:]]}
    )
    assert _build(ledger, which, tampered).questions[0].status == "reconciliation-owed"


def test_the_schema_refuses_a_rationale_the_harness_would_not_write(ledger: Path) -> None:
    readings = _reconcile(
        ledger, _contest(APPROXIMATE), lambda request: _response(GOOD)
    ).reconciliations
    row = readings.reconciliations[0].model_dump()
    for rationale in (
        "see https://example.com",
        "visit www.example.com",
        "**bold**",
        "a\nb",
        "<b>",
    ):
        with pytest.raises(ValueError):
            type(readings.reconciliations[0]).model_validate(row | {"rationale": rationale})
    with pytest.raises(ValueError):
        type(readings.reconciliations[0]).model_validate(row | {"question_id": "A B"})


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
    assert "0 kept, 3 written, 0 refused, 0 failed" in run.output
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
    forecast = read_model(contest.forecast_path(ledger, "c"), ContestForecast)
    assert forecast.reconciler_model == "claude-opus-5-5"
    assert forecast.reconcile_prompt_digest == contest.prompt_digest(
        contest.RECONCILE_PROMPT_PATH.read_bytes()
    )


def test_the_command_exits_one_on_a_failed_call_after_writing_the_rest(
    ledger: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    config_root = tmp_path / "config"
    _config(config_root, APPROXIMATE)
    monkeypatch.setenv("FEDCOURTS_DATA_ROOT", str(ledger))
    monkeypatch.setenv("FEDCOURTS_CONFIG_ROOT", str(config_root))
    monkeypatch.setenv("ANTHROPIC_API_KEY", FAKE_KEY)
    monkeypatch.delenv("ANTHROPIC_FEDERATION_RULE_ID", raising=False)
    good = CallResult(GOOD, "end_turn", TokenCounts(4_000, 200))
    answers: Iterator[CallResult | None] = iter([good, None, good])

    def call(*args: object, **kwargs: object) -> CallResult:
        answer = next(answers)
        if answer is None:
            raise SummaryCallError("HTTP 400")
        return answer

    monkeypatch.setattr(contest_reconcile, "call_messages_api", call)
    run = CliRunner().invoke(app, ["contest-reconcile", "--contest", "c"])
    assert run.exit_code == 1, run.output
    assert "2 written, 0 refused, 1 failed" in run.output
    dest = contest.reconciliations_path(ledger, "c")
    assert len(read_model(dest, ContestReconciliations).reconciliations) == 2


def test_the_command_empties_a_stale_file_and_creates_none_for_nothing(
    ledger: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    config_root = tmp_path / "config"
    _config(config_root, _question())
    monkeypatch.setenv("FEDCOURTS_DATA_ROOT", str(ledger))
    monkeypatch.setenv("FEDCOURTS_CONFIG_ROOT", str(config_root))
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_FEDERATION_RULE_ID", raising=False)
    dest = contest.reconciliations_path(ledger, "c")

    # A clean question owes nothing: no credential is asked for, no file made.
    none = CliRunner().invoke(app, ["contest-reconcile", "--contest", "c"])
    assert none.exit_code == 0, none.output
    assert not dest.exists()

    stale = _reconcile(ledger, _contest(APPROXIMATE), lambda r: _response(GOOD)).reconciliations
    write_json(dest, stale)
    emptied = CliRunner().invoke(app, ["contest-reconcile", "--contest", "c"])
    assert emptied.exit_code == 0, emptied.output
    assert read_model(dest, ContestReconciliations).reconciliations == []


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
