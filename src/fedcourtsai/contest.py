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

Ledger-only and offline: a rebuild over an unchanged ledger and mapping
reproduces the artifact byte for byte, so the commit that lands it is the
record of when each number existed.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from enum import StrEnum
from pathlib import Path
from typing import Final, Literal, Self

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

from .integrity import cell_clock
from .paths import CasePaths
from .pipeline import moments as moment_registry
from .schemas import (
    AgentFlags,
    ContestForecast,
    ContestInput,
    ContestQuestionForecast,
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
#: the latest-opened merits moment it forecast; the contest number is the unweighted mean of
#: those probabilities across the predictors that hold one, taken on the
#: question's Yes side; no number where fewer than :data:`MIN_PREDICTORS` hold
#: one. A change to any part of that is a new name, never an edit.
CONTEST_RULE: Final = "contest-mean-v1"

#: The fewest predictors a number is combined from. One predictor's forecast is
#: that predictor's number, not an aggregate.
MIN_PREDICTORS: Final = 2

#: The share of a contest's launched questions an eligible entrant forecasts.
#: Every question the contest has launched is a row of the mapping, matched or
#: not, so the mapping's length is the denominator.
PARTICIPATION_FLOOR: Final = Decimal("0.8")

CONTEST_FILENAME: Final = "contest.yaml"
FORECAST_FILENAME: Final = "contest-forecast.json"


class YesWhen(StrEnum):
    """Which side of the ledger's merits binary a question's Yes is."""

    DISTURBED = "disturbed"
    UNDISTURBED = "undisturbed"


class MatchQuality(StrEnum):
    """How a question's resolution lines up with the ledger's merits binary.

    ``clean``: Yes resolves exactly when the judgment is (un)disturbed.
    ``approximate``: the two can come apart (a reversal on another ground, a
    narrow remand) and the reviewer accepted the binary as the forecast anyway.
    ``none``: no ledger forecast answers the question; it is listed unmapped.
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


class Contest(BaseModel):
    """One contest: its questions and where its forecast is written."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]*$")
    # One short line of plain words: it heads the refresh note, which becomes
    # a pull request body, where a mention or a closing keyword would fire.
    title: str = Field(pattern=r"^[A-Za-z0-9 .,'()-]{1,100}$")
    url: str | None = None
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


def _question_forecast(
    question: ContestQuestion, *, data_root: Path, predictors: set[str]
) -> ContestQuestionForecast:
    def row(
        status: Literal["forecast", "unreviewed", "unmapped", "too-few-forecasts", "resolved"],
        inputs: list[ContestInput],
        probability: float | None = None,
    ) -> ContestQuestionForecast:
        return ContestQuestionForecast(
            question_id=question.id,
            title=question.title,
            case_id=question.case_id,
            status=status,
            yes_when=question.yes_when,
            match=question.match,
            note=question.note,
            probability_yes=round(probability, 6) if probability is not None else None,
            percent_yes=percent_to_enter(probability) if probability is not None else None,
            inputs=inputs,
            mixed_moments=len({item.event_id for item in inputs}) > 1,
        )

    if not question.reviewed:
        return row("unreviewed", [])
    if question.case_id is None or question.yes_when is None:
        return row("unmapped", [])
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
        return row("resolved", inputs)
    if len(inputs) < MIN_PREDICTORS:
        return row("too-few-forecasts", inputs)
    disturbed = sum(item.probability_disturbed for item in inputs) / len(inputs)
    yes = disturbed if question.yes_when == YesWhen.DISTURBED else 1 - disturbed
    return row("forecast", inputs, yes)


def build_contest_forecast(
    contest: Contest, *, data_root: Path, predictors: list[str]
) -> ContestForecast:
    """The contest's forecast over the committed ledger, one row per question in mapping order."""
    return ContestForecast(
        contest_id=contest.id,
        rule=CONTEST_RULE,
        predictors=sorted(predictors),
        questions=[
            _question_forecast(question, data_root=data_root, predictors=set(predictors))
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


def refresh_note(
    contest: Contest, previous: ContestForecast | None, current: ContestForecast
) -> str:
    """The Markdown note a refresh carries: what moved, what to enter, and participation."""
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
    standing = "meets" if entered >= needed else "is below"
    lines.append(
        f"**Participation**: {entered} of {launched} launched question(s) hold an entry, "
        f"which {standing} the {needed} that {PARTICIPATION_FLOOR:.0%} needs. "
        f"{waiting} mapping(s) await review."
    )
    return "\n".join(lines) + "\n"
