"""The contest forecast: one probability per question of an outside forecasting contest.

A separate product from the canonical ledger. A contest question is mapped by
hand to a ledger case (``config/contest.yaml``), and its number is combined
from the predictors' committed merits forecasts of that case under one fixed
rule (:data:`CONTEST_RULE`). Nothing here is a predictor: the output is never
scored, ranked or read by any board. The build reads nothing from the contest
site. Its inputs are forward cells, which are instructed not to seek another
forecast of their case and to disclose one that surfaces; that is a disclosure
rule rather than a barrier, so each input carries its cell's disclosure.

The ledger forecasts **P(the judgment below is disturbed)**; a contest question
asks about a holding. The mapping therefore says which side of that binary the
question's Yes is (:class:`YesWhen`) and how well the two line up
(:class:`MatchQuality`), and a question enters the forecast only once a person
has reviewed its mapping. A question reviewed as ``match: none`` is listed with
no number rather than forced onto the binary.

Where the two only approximately line up, each predictor's forecast is read
against the question's wording by one model call
(:mod:`fedcourtsai.contest_reconcile`), which returns how the question resolves
on each side of the binary as that forecast describes the case. The reading is
committed beside the forecast and keyed on a digest of everything it was made
from (:func:`request_digest`), so this module calls nothing: it uses a reading
only while that digest still matches, and lists the question as owed one
otherwise.

Committed-files-only and offline: a rebuild over an unchanged ledger, mapping
and readings reproduces the artifact byte for byte, so the commit that lands it
is the record of when each number existed.
"""

from __future__ import annotations

import hashlib
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from enum import StrEnum
from pathlib import Path
from typing import Annotated, Final, Literal, Self

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .integrity import cell_clock
from .paths import CasePaths
from .pipeline import moments as moment_registry
from .pricing import MODEL_RATES
from .schemas import (
    AgentFlags,
    ContestForecast,
    ContestInput,
    ContestQuestionForecast,
    ContestReconciliation,
    ContestReconciliations,
    ContestRefusal,
    FlagCategory,
    Moment,
    PredictableEvent,
    Prediction,
    Stage,
)
from .serialize import read_model
from .voids import is_voided

#: The aggregation rule's name, stamped on every artifact. The rule:
#: each predictor's forecast of a case is its newest run, by harness clock, on
#: the latest-opened merits moment it forecast. Each such probability p becomes
#: that predictor's P(Yes) = p * a + (1 - p) * b, where a and b are P(Yes) given
#: the judgment disturbed and given it undisturbed: 1 and 0 by the mapped side
#: on a `clean` match, that forecast's reconciliation on an `approximate` one.
#: The contest number is the unweighted mean of those P(Yes) across the
#: predictors that hold one; no number where fewer than :data:`MIN_PREDICTORS`
#: hold one, or where an `approximate` match lacks a current reconciliation for
#: any of them. A change to any part of that is a new name, never an edit.
CONTEST_RULE: Final = "contest-mean-v2"

#: The fewest predictors a number is combined from. One predictor's forecast is
#: that predictor's number, not an aggregate.
MIN_PREDICTORS: Final = 2

#: The share of a contest's launched questions an eligible entrant forecasts.
#: Every question the contest has launched is a row of the mapping, matched or
#: not, so the mapping's length is the denominator.
PARTICIPATION_FLOOR: Final = Decimal("0.8")

CONTEST_FILENAME: Final = "contest.yaml"
FORECAST_FILENAME: Final = "contest-forecast.json"
RECONCILIATIONS_FILENAME: Final = "contest-reconciliations.json"

#: The reconciliation's system prompt. Its bytes are part of every
#: reconciliation's digest, so an edit owes every reading again.
RECONCILE_PROMPT_PATH: Final = Path(".github/prompts/contest-reconcile.md")

TRUNCATION_MARKER: Final = "[truncated: {shown} of {total} characters shown]"


class YesWhen(StrEnum):
    """Which side of the ledger's merits binary a question's Yes is."""

    DISTURBED = "disturbed"
    UNDISTURBED = "undisturbed"


class MatchQuality(StrEnum):
    """How a question's resolution lines up with the ledger's merits binary.

    ``clean``: Yes resolves exactly when the judgment is (un)disturbed, so the
    binary is the answer. ``approximate``: the two can come apart (a reversal
    on another ground, a narrow remand), so each forecast is reconciled to the
    question's wording before it counts. ``none``: no ledger forecast answers
    the question; it is listed unmapped.
    """

    CLEAN = "clean"
    APPROXIMATE = "approximate"
    NONE = "none"


class ContestEntry(BaseModel):
    """One number entered by hand on the contest site."""

    model_config = ConfigDict(extra="forbid")

    entered_on: date
    percent_yes: int = Field(ge=0, le=100)


class ContestQuestion(BaseModel):
    """One contest question and its hand-kept mapping to the ledger."""

    model_config = ConfigDict(extra="forbid", use_enum_values=True)

    id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]*$")
    title: str
    # The question as the contest words it, and its resolution text. Both are
    # copied by hand from the contest page; null until that copy is made.
    question: str | None = None
    resolution: str | None = None
    source_url: str | None = None
    case_id: str | None = Field(default=None, pattern=r"^[a-z0-9]+/[0-9]+$")
    yes_when: YesWhen | None = None
    match: MatchQuality | None = None
    # Set by the person who read the question's wording and resolution text
    # against the case: until then the row carries a proposal and no number.
    reviewed: bool = False
    note: str | None = None
    # Other ledger cases the question also asks about (a consolidated case):
    # its number is read from `case_id` alone, and these count as asked.
    also_covers: list[Annotated[str, Field(pattern=r"^[a-z0-9]+/[0-9]+$")]] = Field(
        default_factory=list
    )
    # What was entered on the contest site and when, oldest first, recorded by
    # hand after each entry so a lag between a committed number and its entry
    # is visible.
    entries: list[ContestEntry] = Field(default_factory=list)

    @model_validator(mode="after")
    def _a_reviewed_row_is_complete(self) -> Self:
        days = [entry.entered_on for entry in self.entries]
        if days != sorted(days):
            raise ValueError(f"{self.id}: entries are listed oldest first")
        if not self.reviewed:
            return self
        if self.question is None or self.resolution is None or self.match is None:
            raise ValueError(
                f"{self.id}: a reviewed question carries its wording, its resolution "
                "text and a match"
            )
        mapped = self.case_id is not None and self.yes_when is not None
        if (self.match != MatchQuality.NONE) != mapped:
            raise ValueError(
                f"{self.id}: a reviewed question names a case and a Yes side exactly "
                "when its match is not `none`"
            )
        return self


class ReconcilerConfig(BaseModel):
    """How a contest's `approximate` questions are reconciled to their wording."""

    model_config = ConfigDict(extra="forbid")

    # The Messages API model id. Must have a row in `pricing.MODEL_RATES`, since
    # each call's cost is recorded from its usage.
    model: str = "claude-opus-5-5"
    # How much the model thinks before it answers. The configured model thinks
    # on every request and rejects one that turns thinking off, so depth is
    # set here; a model that does not take an effort fails every call.
    effort: Literal["low", "medium", "high"] = "low"
    # The cap on one response, thinking included. A reading is two numbers and
    # a few sentences, so the cap is room for the thinking before them; a
    # response that reaches it is rejected rather than parsed.
    max_output_tokens: int = Field(default=4000, ge=1024, le=16_000)
    # The most calls one run makes. A first run owes one call per predictor per
    # `approximate` question; anything past the cap stays owed for the next run.
    max_calls: int = Field(default=80, ge=1, le=500)
    # Per-document character cap on the two forecast documents sent, which
    # with `max_calls` bounds a run's input; the cut is marked in the text.
    max_document_chars: int = Field(default=30_000, ge=1_000, le=60_000)

    @field_validator("model")
    @classmethod
    def _model_is_priced(cls, value: str) -> str:
        if value not in MODEL_RATES:
            raise ValueError(f"{value!r} has no row in pricing.MODEL_RATES")
        return value


class Contest(BaseModel):
    """One contest: its questions and where its forecast is written."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]*$")
    # One short line of plain words: it heads the refresh note, which becomes
    # a pull request body, where a mention or a closing keyword would fire.
    title: str = Field(pattern=r"^[A-Za-z0-9 .,'()-]{1,100}$")
    url: str | None = None
    # The day a person last read the contest site for newly launched
    # questions. With it set, the refresh note lists the pending merits cases
    # no question asks about and marks those opened after it; null lists none.
    questions_read_on: date | None = None
    reconciler: ReconcilerConfig = Field(default_factory=ReconcilerConfig)
    questions: list[ContestQuestion] = Field(default_factory=list)

    @model_validator(mode="after")
    def _question_ids_are_unique(self) -> Self:
        ids = [question.id for question in self.questions]
        if len(ids) != len(set(ids)):
            raise ValueError(f"{self.id}: duplicate question id")
        return self


def load_contests(config_root: Path) -> list[Contest]:
    """Every contest in ``config_root/contest.yaml``; none where the file is absent."""
    path = config_root / CONTEST_FILENAME
    if not path.exists():
        return []
    data = yaml.safe_load(path.read_text()) or {}
    contests = [Contest.model_validate(row) for row in data.get("contests", [])]
    if len({contest.id for contest in contests}) != len(contests):
        raise ValueError(f"{path}: duplicate contest id")
    return contests


def forecast_path(data_root: Path, contest_id: str) -> Path:
    """Where a contest's forecast artifact is committed."""
    return data_root / "contest" / contest_id / FORECAST_FILENAME


def reconciliations_path(data_root: Path, contest_id: str) -> Path:
    """Where a contest's reconciliations are committed, beside its forecast."""
    return data_root / "contest" / contest_id / RECONCILIATIONS_FILENAME


def read_reconciliations(data_root: Path, contest_id: str) -> ContestReconciliations | None:
    """The contest's committed reconciliations; none where the file is absent."""
    path = reconciliations_path(data_root, contest_id)
    return read_model(path, ContestReconciliations) if path.is_file() else None


def _case_paths(data_root: Path, case_id: str) -> CasePaths:
    court_id, docket = case_id.split("/")
    return CasePaths(data_root, court_id, int(docket))


#: The merits moments in the order a docket walks them, for a same-day tie.
_MERITS_MOMENT_ORDER: Final = (Moment.grant, Moment.briefed, Moment.argued)

type _MomentKey = tuple[date, int, str]


class ContestMappingError(ValueError):
    """A reviewed mapping names a case the ledger does not hold."""


def _moment_rank(event_id: str) -> int:
    """Where a merits event sits in the stage progression; ``-1`` for an undeclared one."""
    spec = moment_registry.spec_for(event_id)
    if spec is None or spec.moment not in _MERITS_MOMENT_ORDER:
        return -1
    return _MERITS_MOMENT_ORDER.index(spec.moment)


def _merits_events(case: CasePaths) -> dict[str, _MomentKey]:
    """The case's committed merits-stage events, each with the key it is ordered on.

    The day the event opened, then the stage progression, then the event id, so
    the order is total and two moments opened on one day keep docket order. An
    event recording no opening day sorts before every dated one.
    """
    events: dict[str, _MomentKey] = {}
    for path in sorted(case.events_dir.glob("*/event.yaml")):
        event = read_model(path, PredictableEvent)
        if event.stage == Stage.merits:
            event_id = path.parent.name
            events[event_id] = (event.opened_at or date.min, _moment_rank(event_id), event_id)
    return events


def _discloses_exposure(flags_file: Path) -> bool:
    """Whether a cell's ``flags.json`` carries a ``forecast-exposure`` note."""
    if not flags_file.is_file():
        return False
    flags = read_model(flags_file, AgentFlags).flags
    return any(flag.category == FlagCategory.forecast_exposure for flag in flags)


def _newest_inputs(
    case: CasePaths, events: dict[str, _MomentKey], predictors: set[str]
) -> list[ContestInput]:
    """Each predictor's newest merits-stage prediction of the case, by predictor id.

    Newest is the latest moment the predictor forecast, then the newest run on
    it by :func:`fedcourtsai.integrity.cell_clock`: a late re-run of an earlier
    moment reads less of the case than the later moment's cell, so it never
    replaces one. A clock tie goes to the later run id, so the pick is total.
    """
    runs: dict[str, list[tuple[str, str, Prediction]]] = defaultdict(list)
    for event_id in events:
        predictions_dir = case.event(event_id).predictions_dir
        for path in sorted(predictions_dir.glob("*/*/prediction.json")):
            predictor_id = path.parents[1].name
            if predictor_id in predictors:
                runs[predictor_id].append(
                    (event_id, path.parent.name, read_model(path, Prediction))
                )
    inputs: list[ContestInput] = []
    for predictor_id in sorted(runs):
        event_id, run_id, prediction = max(
            runs[predictor_id],
            key=lambda run: (events[run[0]], cell_clock(run[2]), run[1]),
        )
        inputs.append(
            ContestInput(
                predictor_id=predictor_id,
                event_id=event_id,
                run_id=run_id,
                clock=cell_clock(prediction),
                probability_disturbed=prediction.probability,
                judgment=prediction.judgment,
                forecast_exposure=_discloses_exposure(
                    case.event(event_id).prediction_flags(predictor_id, run_id)
                ),
            )
        )
    return inputs


def percent_to_enter(probability: float) -> int:
    """A probability as the whole percentage to enter: half up, held inside 1-99.

    The bound caps an entry at 1 and 99 whatever the inputs, so it only ever
    moves a number inward and no entry claims certainty.
    """
    percent = int((Decimal(str(probability)) * 100).quantize(Decimal(1), rounding=ROUND_HALF_UP))
    return min(99, max(1, percent))


def _capped(text: str, cap: int) -> str:
    if len(text) <= cap:
        return text
    return text[:cap] + "\n" + TRUNCATION_MARKER.format(shown=cap, total=len(text))


def render_request(
    question: ContestQuestion, item: ContestInput, *, case: CasePaths, max_document_chars: int
) -> str:
    """The text one reconciliation call sends: the question, the mapping, one forecast.

    Committed files only. The question's wording and resolution text and the
    mapping's side and note are the hand-reviewed row; the forecast is the
    cell's own probability, labels, stated propositions and two documents. No
    other predictor's forecast is in it, so each reading is of one forecast.
    """
    event = case.event(item.event_id)
    prediction = read_model(event.prediction(item.predictor_id, item.run_id), Prediction)
    cell = event.prediction_dir(item.predictor_id, item.run_id)
    side = "disturbed" if question.yes_when == YesWhen.DISTURBED else "left undisturbed"
    lines = [
        "## The contest question",
        "",
        f"Case: {question.title}",
        f"Question: {question.question}",
        f"Resolution text: {question.resolution}",
        "",
        "## The reviewed mapping",
        "",
        f"A reviewer placed the question's Yes on the side where the judgment below is {side}.",
        f"Reviewer's note: {question.note or '(none)'}",
        "",
        "## The forecast",
        "",
        f"Moment: {item.event_id}",
        f"P(the judgment below is disturbed): {prediction.probability}",
        f"Judgment label: {prediction.judgment or '(none)'}",
        f"Disposition label: {prediction.predicted_disposition}",
    ]
    for claim in prediction.semantic_claims or []:
        lines.append(f"Stated proposition ({claim.claim_id}): {claim.proposition}")
    documents = [("What the Court will do", prediction.predicted_reasoning_doc)]
    documents.append(("Why the forecaster holds its number", prediction.reasoning_doc))
    for heading, name in documents:
        path = cell / name if name else None
        if path is not None and path.is_file():
            text = path.read_text(encoding="utf-8").strip()
            lines += ["", f"### {heading}", "", _capped(text, max_document_chars)]
    return "\n".join(lines) + "\n"


def request_digest(prompt: bytes, reconciler: ReconcilerConfig, text: str) -> str:
    """The digest a reconciliation is keyed on: everything that shapes one request.

    The prompt, the model, its effort and output cap, and the request text. The
    effort and the cap are in it because a refusal is kept and not asked
    again: a response cut off at the cap is a refusal, and raising the cap has
    to make that reading owed again.
    """
    settings = f"{reconciler.effort}/{reconciler.max_output_tokens}"
    digest = hashlib.sha256()
    for part in (prompt, reconciler.model.encode(), settings.encode(), text.encode()):
        digest.update(len(part).to_bytes(8, "big"))
        digest.update(part)
    return f"sha256:{digest.hexdigest()}"


def reading_problem(yes_when: str | None, disturbed: float, undisturbed: float) -> str:
    """Why two conditionals cannot stand under the reviewed side; empty when they can.

    The reviewer placed Yes on one side of the binary, so a reading must make
    Yes strictly likelier on that side. One that makes it likelier on the other
    side has reversed the mapping, and one that makes the two sides equal has
    taken the predictor's forecast out of the number altogether; either is the
    reviewer's call and never a model's. The check bounds a reading's direction
    and not its size. The value is a :class:`ContestRefusal` reason.
    """
    if yes_when == YesWhen.DISTURBED:
        gap = disturbed - undisturbed
    elif yes_when == YesWhen.UNDISTURBED:
        gap = undisturbed - disturbed
    else:
        return "against-the-reviewed-side"
    if gap < 0:
        return "against-the-reviewed-side"
    return "" if gap > 0 else "no-dependence-on-the-judgment"


@dataclass(frozen=True)
class ReconcileRequest:
    """One reading a contest forecast needs: which forecast, and what to send."""

    question_id: str
    yes_when: str
    item: ContestInput
    text: str
    digest: str


_Status = Literal[
    "forecast",
    "unreviewed",
    "unmapped",
    "too-few-forecasts",
    "reconciliation-owed",
    "reconciliation-refused",
    "resolved",
]


def _live_inputs(
    question: ContestQuestion, *, data_root: Path, predictors: set[str]
) -> tuple[_Status | None, list[ContestInput], CasePaths | None]:
    """The question's inputs, and the status that withholds its number if one does."""
    if not question.reviewed:
        return "unreviewed", [], None
    if question.case_id is None or question.yes_when is None:
        return "unmapped", [], None
    case = _case_paths(data_root, question.case_id)
    if not case.events_dir.is_dir():
        raise ContestMappingError(
            f"{question.id}: the ledger holds no case {question.case_id} under {data_root}"
        )
    events = _merits_events(case)
    inputs = _newest_inputs(case, events, predictors)
    if any(
        case.event(event_id).outcome.is_file() and not is_voided(question.case_id, event_id)
        for event_id in events
    ):
        return "resolved", inputs, case
    if len(inputs) < MIN_PREDICTORS:
        return "too-few-forecasts", inputs, case
    return None, inputs, case


def reconcile_requests(
    contest: Contest, *, data_root: Path, predictors: list[str], prompt: bytes
) -> list[ReconcileRequest]:
    """Every reading the contest's numbers rest on today, in mapping then predictor order.

    One per predictor per reviewed `approximate` question that would carry a
    number. A committed reconciliation is current exactly when it matches one
    of these on question, predictor, run and digest.
    """
    requests: list[ReconcileRequest] = []
    for question in contest.questions:
        if question.match != MatchQuality.APPROXIMATE:
            continue
        status, inputs, case = _live_inputs(
            question, data_root=data_root, predictors=set(predictors)
        )
        if status is not None or case is None or question.yes_when is None:
            continue
        for item in inputs:
            text = render_request(
                question,
                item,
                case=case,
                max_document_chars=contest.reconciler.max_document_chars,
            )
            requests.append(
                ReconcileRequest(
                    question_id=question.id,
                    yes_when=question.yes_when,
                    item=item,
                    text=text,
                    digest=request_digest(prompt, contest.reconciler, text),
                )
            )
    return requests


def is_current(row: ContestReconciliation, request: ReconcileRequest) -> bool:
    """Whether a committed reconciliation answers ``request`` as it stands today."""
    return (
        row.question_id == request.question_id
        and row.predictor_id == request.item.predictor_id
        and row.event_id == request.item.event_id
        and row.run_id == request.item.run_id
        and row.input_digest == request.digest
        and not reading_problem(
            request.yes_when, row.yes_given_disturbed, row.yes_given_undisturbed
        )
    )


def is_refused(row: ContestRefusal, request: ReconcileRequest) -> bool:
    """Whether a committed refusal is of ``request`` as it stands today."""
    return (
        row.question_id == request.question_id
        and row.predictor_id == request.item.predictor_id
        and row.event_id == request.item.event_id
        and row.run_id == request.item.run_id
        and row.input_digest == request.digest
    )


def _question_forecast(
    question: ContestQuestion,
    *,
    data_root: Path,
    predictors: set[str],
    current: dict[tuple[str, str], ContestReconciliation],
    refused: set[tuple[str, str]],
) -> ContestQuestionForecast:
    status, inputs, _ = _live_inputs(question, data_root=data_root, predictors=predictors)

    def row(
        status: _Status,
        inputs: list[ContestInput],
        probability: float | None = None,
        on_the_binary: float | None = None,
    ) -> ContestQuestionForecast:
        return ContestQuestionForecast(
            question_id=question.id,
            title=question.title,
            case_id=question.case_id,
            status=status,
            yes_when=question.yes_when,
            match=question.match,
            note=question.note,
            probability_yes=probability,
            percent_yes=percent_to_enter(probability) if probability is not None else None,
            percent_yes_on_the_binary=(
                percent_to_enter(on_the_binary) if on_the_binary is not None else None
            ),
            inputs=inputs,
            mixed_moments=len({item.event_id for item in inputs}) > 1,
        )

    if status is not None:
        return row(status, inputs)
    on_side = (1.0, 0.0) if question.yes_when == YesWhen.DISTURBED else (0.0, 1.0)
    read: list[ContestInput] = []
    yes = binary = 0.0
    for item in inputs:
        given = on_side
        if question.match == MatchQuality.APPROXIMATE:
            reading = current.get((question.id, item.predictor_id))
            if reading is None:
                waits = any((question.id, each.predictor_id) in refused for each in inputs)
                return row("reconciliation-refused" if waits else "reconciliation-owed", inputs)
            given = (reading.yes_given_disturbed, reading.yes_given_undisturbed)
        p = item.probability_disturbed
        own = p * given[0] + (1 - p) * given[1]
        yes += own
        binary += p * on_side[0] + (1 - p) * on_side[1]
        read.append(
            item.model_copy(
                update={
                    "yes_given_disturbed": given[0],
                    "yes_given_undisturbed": given[1],
                    "probability_yes": round(own, 6),
                }
            )
        )
    # Rounded once, so the percentage is read off the probability the row shows.
    return row("forecast", read, round(yes / len(read), 6), round(binary / len(read), 6))


def current_reconciliations(
    reconciliations: ContestReconciliations | None, requests: list[ReconcileRequest]
) -> dict[tuple[str, str], ContestReconciliation]:
    """The committed reconciliations that answer today's requests, by question and predictor."""
    rows = (
        {(row.question_id, row.predictor_id): row for row in reconciliations.reconciliations}
        if reconciliations is not None
        else {}
    )
    current: dict[tuple[str, str], ContestReconciliation] = {}
    for request in requests:
        key = (request.question_id, request.item.predictor_id)
        row = rows.get(key)
        if row is not None and is_current(row, request):
            current[key] = row
    return current


def current_refusals(
    reconciliations: ContestReconciliations | None, requests: list[ReconcileRequest]
) -> dict[tuple[str, str], ContestRefusal]:
    """The committed refusals of today's requests, by question and predictor."""
    rows = (
        {(row.question_id, row.predictor_id): row for row in reconciliations.refusals}
        if reconciliations is not None
        else {}
    )
    refused: dict[tuple[str, str], ContestRefusal] = {}
    for request in requests:
        key = (request.question_id, request.item.predictor_id)
        row = rows.get(key)
        if row is not None and is_refused(row, request):
            refused[key] = row
    return refused


#: The refusals of a response's shape, which say nothing of the question: such
#: a request is asked for once more before its refusal stands. A refusal on
#: the reading's own values is never asked again, since a second ask there
#: would be a search for the answer the harness accepts.
ASKED_AGAIN_REASONS = frozenset({"not-the-object-asked-for", "rationale-off-contract"})

#: The most times one request is sent and refused.
REFUSAL_ASKS = 2


def refusal_is_final(row: ContestRefusal) -> bool:
    """Whether a refusal stands until its request changes, or is owed one more ask."""
    return row.reason not in ASKED_AGAIN_REASONS or row.asks >= REFUSAL_ASKS


def final_refusals(
    reconciliations: ContestReconciliations | None, requests: list[ReconcileRequest]
) -> dict[tuple[str, str], ContestRefusal]:
    """The committed refusals of today's requests that wait for a person."""
    return {
        key: row
        for key, row in current_refusals(reconciliations, requests).items()
        if refusal_is_final(row)
    }


def prompt_digest(prompt: bytes) -> str:
    """sha256 of the reconciliation prompt, as a forecast names it."""
    return f"sha256:{hashlib.sha256(prompt).hexdigest()}"


def build_contest_forecast(
    contest: Contest,
    *,
    data_root: Path,
    predictors: list[str],
    reconciliations: ContestReconciliations | None = None,
    prompt: bytes = b"",
) -> ContestForecast:
    """The contest's forecast over the committed ledger, one row per question in mapping order.

    ``prompt`` is the reconciliation prompt's bytes, which decide with the
    ledger and the mapping whether each committed reconciliation is current.
    """
    requests = reconcile_requests(
        contest, data_root=data_root, predictors=predictors, prompt=prompt
    )
    current = current_reconciliations(reconciliations, requests)
    refused = set(final_refusals(reconciliations, requests))
    return ContestForecast(
        contest_id=contest.id,
        rule=CONTEST_RULE,
        predictors=sorted(predictors),
        reconciler_model=contest.reconciler.model,
        reconcile_prompt_digest=prompt_digest(prompt) if prompt else None,
        questions=[
            _question_forecast(
                question,
                data_root=data_root,
                predictors=set(predictors),
                current=current,
                refused=refused,
            )
            for question in contest.questions
        ],
    )


def forecast_changes(previous: ContestForecast | None, current: ContestForecast) -> list[str]:
    """One line per question whose number to enter differs from ``previous``'s.

    The note a refresh carries: a new number, a moved one with its change in
    percentage points and the predictors behind it, and a withdrawn one with
    the status that withdrew it.
    """
    before = {row.question_id: row for row in previous.questions} if previous is not None else {}
    lines: list[str] = []
    for row in current.questions:
        old = before.get(row.question_id)
        old_percent = old.percent_yes if old is not None else None
        if row.percent_yes == old_percent:
            continue
        n = f"{len(row.inputs)} predictor(s)"
        if row.percent_yes is None:
            lines.append(f"{row.question_id}: {old_percent}% -> no entry ({row.status})")
        elif old_percent is None:
            lines.append(f"{row.question_id}: new entry {row.percent_yes}% ({n})")
        else:
            lines.append(
                f"{row.question_id}: {old_percent}% -> {row.percent_yes}% "
                f"({row.percent_yes - old_percent:+d} points, {n})"
            )
    kept = {row.question_id for row in current.questions}
    lines.extend(
        f"{question_id}: {old.percent_yes}% -> no entry (dropped from the mapping)"
        for question_id, old in before.items()
        if question_id not in kept and old.percent_yes is not None
    )
    return lines


def entries_owed(contest: Contest, forecast: ContestForecast) -> list[str]:
    """One line per question whose committed number is not the one last entered."""
    rows = {row.question_id: row for row in forecast.questions}
    lines: list[str] = []
    for question in contest.questions:
        row = rows.get(question.id)
        if row is None or row.percent_yes is None:
            continue
        last = question.entries[-1] if question.entries else None
        if last is None:
            lines.append(f"{question.id}: enter {row.percent_yes}% (never entered)")
        elif last.percent_yes != row.percent_yes:
            lines.append(
                f"{question.id}: enter {row.percent_yes}% "
                f"({last.percent_yes}% entered {last.entered_on.isoformat()})"
            )
    return lines


def participation(contest: Contest) -> tuple[int, int, int]:
    """Questions holding an entry, questions launched, and the entries eligibility needs."""
    launched = len(contest.questions)
    entered = sum(1 for question in contest.questions if question.entries)
    needed = int((PARTICIPATION_FLOOR * launched).to_integral_value(rounding="ROUND_CEILING"))
    return entered, launched, needed


@dataclass(frozen=True)
class UnaskedCase:
    """A pending merits case no question of the contest asks about."""

    case_id: str
    opened_at: date | None


def unasked_merits_cases(contest: Contest, *, data_root: Path) -> list[UnaskedCase]:
    """The pending merits cases, in the courts the contest maps, that no question asks about.

    A case counts once it holds a committed merits-stage event and until one of
    them holds an outcome; it is dated by the earliest day one opened. Newest
    first, so the cases a contest is likeliest to have added since a person
    last read its site lead. Committed files only: which questions a contest
    has launched is known only from the hand-kept mapping.
    """
    asked: set[str] = set()
    for question in contest.questions:
        if question.case_id is not None:
            asked.add(question.case_id)
        asked.update(question.also_covers)
    found: list[UnaskedCase] = []
    for court_id in sorted({case_id.split("/")[0] for case_id in asked}):
        court_dir = data_root / "cases" / court_id
        # Event directories are picked by id, which costs no file read; the
        # stage is then read from each picked case's own events.
        dockets = {
            path.parent.parent.name
            for path in court_dir.glob("*/events/*")
            if _moment_rank(path.name) >= 0
        }
        for docket in sorted(dockets):
            case_id = f"{court_id}/{docket}"
            if case_id in asked:
                continue
            case = _case_paths(data_root, case_id)
            events = _merits_events(case)
            if not events or any(
                case.event(event_id).outcome.is_file() and not is_voided(case_id, event_id)
                for event_id in events
            ):
                continue
            opened = [key[0] for key in events.values() if key[0] != date.min]
            found.append(UnaskedCase(case_id, min(opened) if opened else None))
    return sorted(found, key=lambda row: (-(row.opened_at or date.min).toordinal(), row.case_id))


def refresh_note(
    contest: Contest,
    previous: ContestForecast | None,
    current: ContestForecast,
    *,
    unasked: Sequence[UnaskedCase] = (),
) -> str:
    """The Markdown note a refresh carries: what moved, what to enter, and participation.

    With the contest's ``questions_read_on`` set, it also lists the ``unasked``
    cases, marking those opened after that day: where to look for a newly
    launched question. Case ids and dates only, since the note becomes a pull
    request body.
    """
    changes = forecast_changes(previous, current)
    owed = entries_owed(contest, current)
    entered, launched, needed = participation(contest)
    waiting = sum(1 for row in current.questions if row.status == "unreviewed")
    lines = [f"### Contest forecast: {contest.title}", ""]
    lines.append(f"**Numbers changed ({len(changes)})**")
    lines.extend(f"- {line}" for line in changes or ["none"])
    lines.append("")
    lines.append(f"**To enter by hand ({len(owed)})**")
    lines.extend(f"- {line}" for line in owed or ["none"])
    lines.append("")
    moved = [
        f"{row.question_id}: {row.percent_yes}% "
        f"({row.percent_yes_on_the_binary}% on the mapped side alone)"
        for row in current.questions
        if row.percent_yes is not None and row.percent_yes != row.percent_yes_on_the_binary
    ]
    lines.append(f"**Moved a whole point or more by reconciliation ({len(moved)})**")
    lines.extend(f"- {line}" for line in moved or ["none"])
    for status, heading in (
        ("reconciliation-owed", "No number until reconciled"),
        ("reconciliation-refused", "No number: a reading was refused and waits for a person"),
    ):
        held = [row.question_id for row in current.questions if row.status == status]
        if held:
            lines.append("")
            lines.append(f"**{heading} ({len(held)})**")
            lines.extend(f"- {question_id}" for question_id in held)
    lines.append("")
    standing = "meets" if entered >= needed else "is below"
    lines.append(
        f"**Participation**: {entered} of {launched} launched question(s) hold an entry, "
        f"which {standing} the {needed} that {PARTICIPATION_FLOOR:.0%} needs. "
        f"{waiting} mapping(s) await review."
    )
    read_on = contest.questions_read_on
    if read_on is not None:
        since = sum(1 for row in unasked if row.opened_at is not None and row.opened_at > read_on)
        lines.append("")
        lines.append(
            f"**Pending merits cases with no question ({len(unasked)}), {since} opened since "
            f"the contest site was last read for new questions on {read_on.isoformat()}**"
        )
        lines.extend(
            f"- {row.case_id}, opened {row.opened_at.isoformat() if row.opened_at else 'undated'}"
            + (" (since the last read)" if row.opened_at and row.opened_at > read_on else "")
            for row in unasked
        )
        if not unasked:
            lines.append("- none")
        lines.append("")
        lines.append(
            "A contest can launch a question on any of them, so this is where to look on "
            "its site, newest first, and never a count of what it launched."
        )
    return "\n".join(lines) + "\n"
