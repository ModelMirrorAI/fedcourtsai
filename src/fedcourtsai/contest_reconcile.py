"""The contest reconciliation: one forecast read against one contest question.

The model half of the contest forecast (:mod:`fedcourtsai.contest`). For each
reading the contest's numbers rest on and no committed row answers, one
Messages API request carries the prompt, the hand-reviewed question and one
predictor's committed forecast, and nothing else: no tools, no retrieval. The
response is two conditionals and a short rationale, and the harness writes it
as a reconciliation only when it parses, makes Yes strictly likelier on the
reviewed side, and carries no markup or credential shape. A response that
fails one of those is written as a refusal instead, so the same request is not
sent again until one of its inputs changes. The one exception is a response
refused for its shape alone (not the object asked for, or a rationale off the
contract), which is asked for a second time before its refusal stands. A call
that failed outright is recorded nowhere and is made again next run.

The two conditionals are themselves forecasts of how the question resolves:
drawn from the predictor's documents where they speak to a path, and from the
model's own reading of the question's wording where they do not. The
predictor's probability is not the model's to change; it sets the weight
between the two, so its pull on the number is their difference. Of the request
shape (:func:`build_request`), the model, the effort and the output cap are
part of a reading's digest.
"""

from __future__ import annotations

import json
import math
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import httpx
from tenacity.wait import wait_base

from . import secretscan
from .claude_auth import ClaudeCredential
from .contest import (
    Contest,
    ReconcileRequest,
    current_reconciliations,
    current_refusals,
    final_refusals,
    reading_problem,
    reconcile_requests,
    refusal_is_final,
)
from .pricing import estimate_cost_usd
from .schemas import (
    CaseSummaryUsage,
    ContestReconciliation,
    ContestReconciliations,
    ContestRefusal,
)
from .summaries import SummaryCallError, call_messages_api, markup_problems

#: The longest rationale written, in characters; the prompt asks for 90 words.
RATIONALE_MAX_CHARS = 700

_KEYS = ("rationale", "yes_given_disturbed", "yes_given_undisturbed")


class ReadingRejected(ValueError):
    """A response the harness will not write: a refusal reason, then the detail."""

    def __init__(self, reason: str, detail: str) -> None:
        super().__init__(f"{reason}: {detail}")
        self.reason = reason


def build_request(contest: Contest, system: str, text: str) -> dict[str, Any]:
    """The request body: the prompt and one request text, with no ``tools`` key.

    No ``thinking`` key either: the configured model thinks on every request
    and answers a request that turns thinking off with a 400, so the depth is
    the reconciler's ``effort`` and the output cap covers the thinking too.
    """
    return {
        "model": contest.reconciler.model,
        "max_tokens": contest.reconciler.max_output_tokens,
        "system": system,
        "messages": [{"role": "user", "content": text}],
        "output_config": {"effort": contest.reconciler.effort},
    }


def _probability(value: object, key: str) -> float:
    if isinstance(value, bool) or not isinstance(value, int | float) or not math.isfinite(value):
        raise ReadingRejected("not-the-object-asked-for", f"{key} is not a number")
    if not 0 <= value <= 1:
        raise ReadingRejected("not-the-object-asked-for", f"{key} is outside 0-1")
    # `+ 0.0` so a negative zero is stored as zero.
    return round(float(value), 4) + 0.0


def parse_reading(text: str, yes_when: str) -> tuple[str, float, float]:
    """The rationale and two conditionals a response carries, or why it is refused.

    The response is one JSON object with exactly the three keys, optionally
    inside one code fence. The rationale is one paragraph of plain prose; the
    conditionals are probabilities that make Yes strictly likelier on the
    reviewed side (:func:`fedcourtsai.contest.reading_problem`), checked on
    the rounded values that are stored, and before the rationale: where both
    are wrong the refusal names the values.
    """
    body = text.strip()
    if body.startswith("```"):
        body = body.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    try:
        data = json.loads(body)
    except ValueError as exc:
        raise ReadingRejected("not-the-object-asked-for", "not a JSON object") from exc
    if not isinstance(data, dict) or tuple(data) != _KEYS:
        raise ReadingRejected("not-the-object-asked-for", "not the three keys, in order")
    # The values are judged first: a refusal on them is final, and a rationale
    # off the contract must not buy a reading against the reviewed side a second ask.
    disturbed = _probability(data["yes_given_disturbed"], "yes_given_disturbed")
    undisturbed = _probability(data["yes_given_undisturbed"], "yes_given_undisturbed")
    if problem := reading_problem(yes_when, disturbed, undisturbed):
        raise ReadingRejected(problem, f"{disturbed} disturbed, {undisturbed} undisturbed")
    rationale = data["rationale"]
    if not isinstance(rationale, str) or not rationale.strip():
        raise ReadingRejected("rationale-off-contract", "rationale is empty")
    rationale = rationale.strip()
    if len(rationale) > RATIONALE_MAX_CHARS or "\n" in rationale:
        raise ReadingRejected("rationale-off-contract", "not one short paragraph")
    if problems := markup_problems(rationale):
        raise ReadingRejected("rationale-off-contract", "; ".join(problems))
    if any(mark in rationale for mark in "<>`[]"):
        raise ReadingRejected("rationale-off-contract", "carries a bracket or a backtick")
    return rationale, disturbed, undisturbed


@dataclass
class ReconcileOutcome:
    """What one reconcile run did."""

    reconciliations: ContestReconciliations
    kept: int = 0
    written: list[str] = field(default_factory=list)
    refused: list[tuple[str, str]] = field(default_factory=list)
    failed: list[tuple[str, str]] = field(default_factory=list)
    deferred: int = 0
    #: Refused for its shape once in this run, with the second ask left for a later one.
    asked_once: list[tuple[str, str]] = field(default_factory=list)
    #: Written on the second ask, after a first response refused for its shape.
    second_asks: list[str] = field(default_factory=list)
    cost_usd: float = 0.0


def _api_error_type(exc: SummaryCallError) -> str:
    """The API's own error type for a refused request, to tell one 4xx from another.

    The type alone, a short identifier such as ``invalid_request_error``: the
    message beside it can quote the request, and this lands in a run summary.
    """
    cause = exc.__cause__
    if not isinstance(cause, httpx.HTTPStatusError):
        return ""
    try:
        kind = cause.response.json()["error"]["type"]
    except (ValueError, KeyError, TypeError):
        return ""
    return f" {kind}" if isinstance(kind, str) and re.fullmatch(r"[a-z_]{1,40}", kind) else ""


def _summed(first: CaseSummaryUsage, second: CaseSummaryUsage) -> CaseSummaryUsage:
    return CaseSummaryUsage(
        input_tokens=first.input_tokens + second.input_tokens,
        output_tokens=first.output_tokens + second.output_tokens,
        estimated_cost_usd=round(first.estimated_cost_usd + second.estimated_cost_usd, 6),
    )


def _label(request: ReconcileRequest) -> str:
    return f"{request.question_id} / {request.item.predictor_id}"


def reconcile_one(
    contest: Contest,
    request: ReconcileRequest,
    *,
    system: str,
    client: httpx.Client,
    credential: ClaudeCredential,
    wait: wait_base | None = None,
) -> tuple[ContestReconciliation | ContestRefusal | None, str, float]:
    """One call: the row to write, the reason it is not a reconciliation, and the cost.

    No row and a reason is a call that failed outright, which is recorded
    nowhere. A refusal and a reason is a response the harness would not write.
    """
    try:
        result = call_messages_api(
            client, credential, build_request(contest, system, request.text), wait=wait
        )
    except SummaryCallError as exc:
        return None, str(exc) + _api_error_type(exc), 0.0
    cost = estimate_cost_usd(contest.reconciler.model, result.usage)
    usage = CaseSummaryUsage(
        input_tokens=result.usage.input_tokens,
        output_tokens=result.usage.output_tokens,
        estimated_cost_usd=round(cost, 6),
    )
    identity = {
        "question_id": request.question_id,
        "predictor_id": request.item.predictor_id,
        "event_id": request.item.event_id,
        "run_id": request.item.run_id,
        "input_digest": request.digest,
        "model": contest.reconciler.model,
        "usage": usage,
    }
    reason = ""
    if result.stop_reason != "end_turn":
        reason = "did-not-end-normally"
    elif secretscan.scan_lines(_label(request), result.text.split("\n"), credential.secrets()):
        reason = "secret-scan-finding"
    else:
        try:
            rationale, disturbed, undisturbed = parse_reading(result.text, request.yes_when)
        except ReadingRejected as exc:
            reason = exc.reason
    if reason:
        return ContestRefusal.model_validate({**identity, "reason": reason}), reason, cost
    row = ContestReconciliation.model_validate(
        {
            **identity,
            "yes_given_disturbed": disturbed,
            "yes_given_undisturbed": undisturbed,
            "rationale": rationale,
        }
    )
    return row, "", cost


def owed_requests(
    contest: Contest,
    *,
    data_root: Path,
    predictors: list[str],
    prompt: bytes,
    committed: ContestReconciliations | None,
) -> tuple[
    dict[tuple[str, str], ContestReconciliation],
    dict[tuple[str, str], ContestRefusal],
    list[ReconcileRequest],
]:
    """The committed readings and final refusals still current, and the requests neither answers.

    A request whose committed refusal is owed its second ask is among the owed.
    """
    requests = reconcile_requests(
        contest, data_root=data_root, predictors=predictors, prompt=prompt
    )
    current = current_reconciliations(committed, requests)
    refused = final_refusals(committed, requests)
    owed = [
        request
        for request in requests
        if (request.question_id, request.item.predictor_id) not in current
        and (request.question_id, request.item.predictor_id) not in refused
    ]
    return current, refused, owed


def reconcile(  # noqa: PLR0913 - the run's inputs, each load-bearing
    contest: Contest,
    *,
    data_root: Path,
    predictors: list[str],
    prompt: bytes,
    committed: ContestReconciliations | None,
    client: httpx.Client,
    credential: ClaudeCredential,
    wait: wait_base | None = None,
    may_continue: Callable[[], bool] = lambda: True,
) -> ReconcileOutcome:
    """Make every owed reading up to the run's cap and budget; return the file to commit.

    The returned file holds the current committed rows and the new ones; a row
    that answers no forecast the numbers rest on today is dropped, so the file
    never carries a reading or a refusal of a superseded run. ``may_continue``
    is the run's time budget: once it says no, the rest is deferred, so a slow
    run returns what it paid for rather than losing it to the job clock.

    A response refused for its shape is asked for once more, at once where the
    cap and the clock allow and at the next run otherwise, and every ask is a
    call the cap counts. A row's usage sums the asks behind it.
    """
    current, refused, owed = owed_requests(
        contest, data_root=data_root, predictors=predictors, prompt=prompt, committed=committed
    )
    outcome = ReconcileOutcome(
        reconciliations=ContestReconciliations(contest_id=contest.id, reconciliations=[]),
        kept=len(current) + len(refused),
    )
    system = prompt.decode("utf-8")
    rows = dict(current)
    asked = {
        key: row for key, row in current_refusals(committed, owed).items() if key not in refused
    }
    # Every current refusal is carried, reached this run or not, so a request's
    # asks are counted across runs.
    refusals = {**refused, **asked}
    calls = 0
    for index, request in enumerate(owed):
        key = (request.question_id, request.item.predictor_id)
        before = asked.get(key)
        refused_now = stopped = False
        while True:
            if calls >= contest.reconciler.max_calls or not may_continue():
                # A request refused once in this run is counted there, not here.
                outcome.deferred = len(owed) - index - (1 if refused_now else 0)
                stopped = True
                break
            calls += 1
            row, reason, cost = reconcile_one(
                contest, request, system=system, client=client, credential=credential, wait=wait
            )
            outcome.cost_usd += cost
            if row is None:
                outcome.failed.append((_label(request), reason))
                break
            asks = (before.asks if before is not None else 0) + 1
            usage = _summed(before.usage, row.usage) if before is not None else row.usage
            row = row.model_copy(update={"asks": asks, "usage": usage})
            if isinstance(row, ContestReconciliation):
                rows[key] = row
                refusals.pop(key, None)
                refused_now = False
                outcome.written.append(_label(request))
                if asks > 1:
                    outcome.second_asks.append(_label(request))
                break
            before = refusals[key] = row
            refused_now = True
            if refusal_is_final(row):
                outcome.refused.append((_label(request), reason))
                refused_now = False
                break
        if refused_now:
            outcome.asked_once.append((_label(request), reason))
        if stopped:
            break
    outcome.reconciliations = ContestReconciliations(
        contest_id=contest.id,
        reconciliations=[rows[key] for key in sorted(rows)],
        refusals=[refusals[key] for key in sorted(refusals)],
    )
    return outcome


def render_plan(contest: Contest, kept: int, owed: list[ReconcileRequest]) -> str:
    """What a run would call for, as Markdown: no request is made to print it."""
    summary = (
        f"{kept} current, {len(owed)} owed, at most {contest.reconciler.max_calls} call(s) "
        + f"a run on `{contest.reconciler.model}`."
    )
    lines = [f"### Contest reconciliation plan: {contest.id}", "", summary]
    lines.extend(f"- {_label(request)} ({len(request.text)} characters)" for request in owed)
    return "\n".join(lines) + "\n"


def render_outcome(contest: Contest, outcome: ReconcileOutcome) -> str:
    """The run's result as Markdown: ids, counts and reason codes, never model prose."""
    summary = (
        f"{outcome.kept} kept, {len(outcome.written)} written, {len(outcome.refused)} "
        + f"refused, {len(outcome.failed)} failed, {outcome.deferred} deferred, "
        + f"{len(outcome.asked_once)} refused once and owed a second ask. "
        + f"Estimated cost ${outcome.cost_usd:.2f} on `{contest.reconciler.model}`."
    )
    lines = [f"### Contest reconciliation: {contest.id}", "", summary]
    lines.extend(
        f"- written: {label}" + (" (on the second ask)" if label in outcome.second_asks else "")
        for label in outcome.written
    )
    lines.extend(
        f"- refused, waits for a person: {label} ({why})" for label, why in outcome.refused
    )
    lines.extend(
        f"- refused once, asked again next run: {label} ({why})"
        for label, why in outcome.asked_once
    )
    lines.extend(f"- failed, owed next run: {label} ({why})" for label, why in outcome.failed)
    return "\n".join(lines) + "\n"
