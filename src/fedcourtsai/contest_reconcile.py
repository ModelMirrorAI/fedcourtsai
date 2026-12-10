"""The contest reconciliation: one forecast read against one contest question.

The model half of the contest forecast (:mod:`fedcourtsai.contest`). For each
reading the contest's numbers rest on and no committed reconciliation answers,
one Messages API request carries the prompt, the hand-reviewed question and one
predictor's committed forecast, and nothing else: no tools, no retrieval. The
response is two conditionals and a short rationale, and the harness writes it
only when it parses, stays inside the reviewed side, and carries no markup or
credential shape. Anything else is reported and stays owed.

The model translates a forecast into the question's terms; it is never asked
for the case's probability, and a predictor's own number passes through
unchanged.
"""

from __future__ import annotations

import json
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
    reconcile_requests,
    side_problem,
)
from .pricing import estimate_cost_usd
from .schemas import CaseSummaryUsage, ContestReconciliation, ContestReconciliations
from .summaries import SummaryCallError, call_messages_api, markup_problems

#: The longest rationale written, in characters; the prompt asks for 90 words.
RATIONALE_MAX_CHARS = 700

_KEYS = ("rationale", "yes_given_disturbed", "yes_given_undisturbed")


class ReadingRejected(ValueError):
    """A response the harness will not write, with the reason."""


def build_request(contest: Contest, system: str, text: str) -> dict[str, Any]:
    """The request body: the prompt and one request text, with no ``tools`` key."""
    return {
        "model": contest.reconciler.model,
        "max_tokens": contest.reconciler.max_output_tokens,
        "system": system,
        "messages": [{"role": "user", "content": text}],
        "thinking": {"type": "disabled"},
    }


def _probability(value: object, key: str) -> float:
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise ReadingRejected(f"{key} is not a number")
    if not 0 <= value <= 1:
        raise ReadingRejected(f"{key} is outside 0-1")
    return round(float(value), 4)


def parse_reading(text: str, yes_when: str) -> tuple[str, float, float]:
    """The rationale and two conditionals a response carries, or why it is refused.

    The response is one JSON object with exactly the three keys, optionally
    inside one code fence. The rationale is one paragraph of plain prose; the
    conditionals are probabilities that do not reverse the reviewed side.
    """
    body = text.strip()
    if body.startswith("```"):
        body = body.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    try:
        data = json.loads(body)
    except ValueError as exc:
        raise ReadingRejected("not a JSON object") from exc
    if not isinstance(data, dict) or tuple(data) != _KEYS:
        raise ReadingRejected("not the three keys asked for, in order")
    rationale = data["rationale"]
    if not isinstance(rationale, str) or not rationale.strip():
        raise ReadingRejected("rationale is empty")
    rationale = rationale.strip()
    if len(rationale) > RATIONALE_MAX_CHARS or "\n" in rationale:
        raise ReadingRejected("rationale is not one short paragraph")
    if problems := markup_problems(rationale):
        raise ReadingRejected("rationale " + "; ".join(problems))
    if any(mark in rationale for mark in "<>`[]"):
        raise ReadingRejected("rationale carries a bracket or a backtick")
    disturbed = _probability(data["yes_given_disturbed"], "yes_given_disturbed")
    undisturbed = _probability(data["yes_given_undisturbed"], "yes_given_undisturbed")
    if problem := side_problem(yes_when, disturbed, undisturbed):
        raise ReadingRejected(problem)
    return rationale, disturbed, undisturbed


@dataclass
class ReconcileOutcome:
    """What one reconcile run did."""

    reconciliations: ContestReconciliations
    kept: int = 0
    written: list[str] = field(default_factory=list)
    rejected: list[tuple[str, str]] = field(default_factory=list)
    deferred: int = 0
    cost_usd: float = 0.0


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
) -> tuple[ContestReconciliation | None, str, float]:
    """One call: the reconciliation to write or the reason there is none, and the cost."""
    try:
        result = call_messages_api(
            client, credential, build_request(contest, system, request.text), wait=wait
        )
    except SummaryCallError as exc:
        return None, str(exc), 0.0
    cost = estimate_cost_usd(contest.reconciler.model, result.usage)
    if result.stop_reason != "end_turn":
        return None, f"stop_reason {result.stop_reason or '(none)'}", cost
    if secretscan.scan_lines(_label(request), result.text.split("\n"), credential.secrets()):
        return None, "secret-scan finding", cost
    try:
        rationale, disturbed, undisturbed = parse_reading(result.text, request.yes_when)
    except ReadingRejected as exc:
        return None, str(exc), cost
    row = ContestReconciliation(
        question_id=request.question_id,
        predictor_id=request.item.predictor_id,
        event_id=request.item.event_id,
        run_id=request.item.run_id,
        input_digest=request.digest,
        model=contest.reconciler.model,
        yes_given_disturbed=disturbed,
        yes_given_undisturbed=undisturbed,
        rationale=rationale,
        usage=CaseSummaryUsage(
            input_tokens=result.usage.input_tokens,
            output_tokens=result.usage.output_tokens,
            estimated_cost_usd=round(cost, 6),
        ),
    )
    return row, "", cost


def owed_requests(
    contest: Contest,
    *,
    data_root: Path,
    predictors: list[str],
    prompt: bytes,
    committed: ContestReconciliations | None,
) -> tuple[dict[tuple[str, str], ContestReconciliation], list[ReconcileRequest]]:
    """The committed reconciliations still current, and the requests none answers."""
    requests = reconcile_requests(
        contest, data_root=data_root, predictors=predictors, prompt=prompt
    )
    current = current_reconciliations(committed, requests)
    owed = [
        request
        for request in requests
        if (request.question_id, request.item.predictor_id) not in current
    ]
    return current, owed


def reconcile(
    contest: Contest,
    *,
    data_root: Path,
    predictors: list[str],
    prompt: bytes,
    committed: ContestReconciliations | None,
    client: httpx.Client,
    credential: ClaudeCredential,
    wait: wait_base | None = None,
) -> ReconcileOutcome:
    """Make every owed reading up to the run's cap and return the file to commit.

    The returned file holds the current committed rows and the new ones; a row
    that answers no forecast the numbers rest on today is dropped, so the file
    never carries a reading of a superseded run.
    """
    current, owed = owed_requests(
        contest, data_root=data_root, predictors=predictors, prompt=prompt, committed=committed
    )
    outcome = ReconcileOutcome(
        reconciliations=ContestReconciliations(contest_id=contest.id, reconciliations=[]),
        kept=len(current),
    )
    system = prompt.decode("utf-8")
    rows = dict(current)
    for index, request in enumerate(owed):
        if index >= contest.reconciler.max_calls:
            outcome.deferred = len(owed) - index
            break
        row, refusal, cost = reconcile_one(
            contest, request, system=system, client=client, credential=credential, wait=wait
        )
        outcome.cost_usd += cost
        if row is None:
            outcome.rejected.append((_label(request), refusal))
        else:
            rows[(request.question_id, request.item.predictor_id)] = row
            outcome.written.append(_label(request))
    outcome.reconciliations = ContestReconciliations(
        contest_id=contest.id, reconciliations=[rows[key] for key in sorted(rows)]
    )
    return outcome


def render_plan(contest: Contest, kept: int, owed: list[ReconcileRequest]) -> str:
    """What a run would call for, as Markdown: no request is made to print it."""
    cap = contest.reconciler.max_calls
    lines = [
        f"### Contest reconciliation plan: {contest.id}",
        "",
        f"{kept} current, {len(owed)} owed, at most {cap} call(s) a run "
        f"on `{contest.reconciler.model}`.",
    ]
    lines.extend(f"- {_label(request)} ({len(request.text)} characters)" for request in owed)
    return "\n".join(lines) + "\n"


def render_outcome(contest: Contest, outcome: ReconcileOutcome) -> str:
    """The run's result as Markdown: ids, counts and reasons, never model prose."""
    lines = [
        f"### Contest reconciliation: {contest.id}",
        "",
        f"{outcome.kept} kept, {len(outcome.written)} written, {len(outcome.rejected)} "
        f"not written, {outcome.deferred} deferred past the run's cap. "
        f"Estimated cost ${outcome.cost_usd:.2f} on `{contest.reconciler.model}`.",
    ]
    lines.extend(f"- written: {label}" for label in outcome.written)
    lines.extend(f"- not written: {label} ({reason})" for label, reason in outcome.rejected)
    return "\n".join(lines) + "\n"
