"""What the committed merits forecasts say before any of them is graded.

Read-only and offline: it reads the merits events and their cells under
``data/`` and the committed statpack; the caller supplies the flag themes and
the base rate's lookback. A merits forecast waits months for its
judgment, so the properties that can be read off the forecasts alone are read
here: where each predictor's ``P(disturbed)`` sits against the base rate its
event is scored against, whether a cell's own fields agree with each other,
how far a predictor moves between the moments of one case, where the
predictors disagree, what each cell's retrieval log shows it opened and
fetched, and what the cells flagged.

The population is every **forward** prediction on a declared merits moment,
one run of each (case, event, predictor): the run the ledger's
latest-resolution rule picks. By default every process version is read, since
this describes what is on the ledger, and the report says how many of the
cells the counting rule counts; ``counted_only`` narrows it to those, the
forecasts a board will score.

Reading rules, since nothing here is a score:

- The base rate is the one a grading of the event would be stamped with today,
  :func:`fedcourtsai.pipeline.base_rates.merits_base_rate` over the committed
  statpack. A cell read the statpack of its own day, whose pooled rate may
  have differed by a few decided cases.
- A retrieval log records what a cell *called*, with each call's query cut to
  a fixed length. An input is counted as **named** where a call's query names
  its file, which is a floor on what was read: a directory-wide read names no
  file, and a query cut short may have lost the name. The per-Justice votes
  section is part of ``metrics/statpack.md``, so a cell that read the whole
  file saw it without naming it; the section's row counts only the calls that
  name it or its ``justice_votes`` key.
- A URL is counted where any call other than a file write names it, whether
  or not that call could fetch it. Whether anything came back is the call's
  ``result_status``. A ``fedcourts`` command is counted the same way, where a
  query names it: a mention, not proof that the command ran. One engine's
  fetch tool logs its prompt and a search logs its phrase, so most web calls
  name no address; the engine table counts those beside the web calls, and
  the outside-documents table is a floor that differs by engine and cannot
  compare engines. A hosted search's ``unobserved`` status says the harness
  captured no result for it, not that the search failed.
- A forecast is filed under the moment its event names, whenever its snapshot
  was cut. Where a cell was run long after its moment opened on a snapshot not
  cut back to it, the forecast read a later record, so the timing table says
  how late each moment's forecasts were cut and the movement block is read a
  second time over the pairs whose earlier forecast was cut and run before
  the later moment opened. A truncated snapshot is cut at its moment by
  construction, so the table carries each forecast's placement lag as well.
- The vote vocabulary is relative to the judgment the cell names, so a vote
  block cannot name the other judgment. What it can do is fail to hold a
  majority for its own, and that is the vote-block check made here; the
  probability is checked against the judgment label.

Everything is a count over a small population that shares cases across
moments and predictors. Nothing here is a rank key or a claimable figure.
"""

from __future__ import annotations

import re
import statistics
from collections import Counter, defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import asdict, dataclass, field
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import unquote

import yaml
from pydantic import ValidationError

from .agent_flags import FlagTheme, theme_of
from .integrity import cell_clock, context_lag_days
from .paths import EventPaths
from .pipeline import moments
from .pipeline.alignment_baseline import CONSERVATIVE_BLOC, OTHER_BLOC
from .pipeline.base_rates import merits_base_rate
from .schemas import (
    SEATS,
    AgentFlags,
    AgentToolingFeedback,
    Judgment,
    PredictableEvent,
    Prediction,
    RetrievalCall,
    RetrievalLog,
    Stage,
    StatPack,
    VoteValue,
    normalize_call,
    self_provisioned_fetches,
)
from .serialize import read_model
from .store import latest_resolvable, prediction_counts
from .supremecourt import october_term_year
from .tool_usage import is_web_tool

#: How close to its base rate a forecast sits to count as resting on it.
NEAR_BASE_RATE = 0.05

#: A move smaller than this between two moments is read as no move. Forecasts
#: are stated to two decimals, so this only absorbs float noise.
FLAT_MOVE = 0.005

#: The judgments that disturb the judgment below, the merits binary's 1.
DISTURBING = frozenset({Judgment.reversed, Judgment.vacated, Judgment.affirmed_in_part})

_WITH_JUDGMENT = frozenset({VoteValue.majority, VoteValue.concur_in_judgment})
_NOT_SITTING = frozenset({VoteValue.recused, VoteValue.did_not_participate})
_CERT_VOCABULARY = frozenset({VoteValue.grant, VoteValue.deny})

#: The inputs a merits cell is handed or pointed to, each with the pattern a
#: call's query must match to count as naming it.
INPUTS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("statpack", re.compile(r"statpack\.(?:md|json)")),
    ("per-justice-votes", re.compile(r"justice_votes|per-justice", re.IGNORECASE)),
    ("argument-transcript", re.compile(r"argument-transcript")),
    ("argument-features", re.compile(r"argument-features")),
    ("decision-below", re.compile(r"decision-below")),
    ("lower-court-docket", re.compile(r"lower-court-docket")),
    ("same-question", re.compile(r"same-question")),
    ("related-dockets", re.compile(r"record/related")),
    ("documents-manifest", re.compile(r"documents\.json")),
)

# Tools that write a file: their query is the cell's own output, so a path or
# URL in one is the cell's prose, never something it opened.
_WRITING_TOOLS = frozenset({"write", "edit", "write_file", "replace", "apply_patch"})

_COMMAND = re.compile(r"\bfedcourts\s+([a-z][a-z0-9-]+)")
_URL = re.compile(r"https?://([A-Za-z0-9.-]+)(/[^\s'\"\\)>]*)?")
_PRIORS_COMMANDS = frozenset({"query", "open-events"})

# The Court's own site, by the path a document kind sits under.
_COURT_PATHS: tuple[tuple[str, str], ...] = (
    ("/docketpdf/", "filing"),
    ("/docket/", "docket sheet"),
    ("/opinions/", "opinion"),
    ("/qp/", "questions presented"),
    ("/oral_arguments/", "argument transcript or audio"),
    ("/orders/", "order list"),
)

# Every other host, by what a cell goes to it for.
_HOST_KINDS: tuple[tuple[tuple[str, ...], str], ...] = (
    (("courtlistener.com",), "courtlistener"),
    (("uscourts.gov",), "lower-court site"),
    (
        (
            "uscode.house.gov",
            "law.cornell.edu",
            "govinfo.gov",
            "congress.gov",
            "ecfr.gov",
            "federalregister.gov",
        ),
        "statute or regulation text",
    ),
    (("justia.com", "oyez.org", "casetext.com", "loc.gov", "findlaw.com"), "case-law mirror"),
    (("google.com", "bing.com", "duckduckgo.com"), "search engine"),
    (("scotusblog.com",), "commentary"),
)


@dataclass(frozen=True)
class AuditCell:
    """One audited forecast: the latest run of a (case, event, predictor)."""

    case_id: str
    event_id: str
    moment: str
    title: str
    predictor_id: str
    engine: str
    run_id: str
    process_label: str | None
    probability: float
    judgment: str | None
    granted: int | None
    base_rate: float | None
    votes_with: int
    votes_against: int
    votes_in_part: int
    votes_not_sitting: int
    votes_cert_vocabulary: int
    bloc_coalition: bool
    opened_at: date | None
    snapshot_date: date | None
    snapshot_provenance: str | None
    ran_on: date
    placement_lag_days: int | None
    counted: bool
    cell_dir: Path = field(compare=False, repr=False)

    @property
    def lag_days(self) -> int | None:
        """Days from the moment opening to the snapshot the forecast was cut at."""
        if self.opened_at is None or self.snapshot_date is None:
            return None
        return (self.snapshot_date - self.opened_at).days

    @property
    def participating(self) -> int:
        return self.votes_with + self.votes_against + self.votes_in_part

    @property
    def unanimous(self) -> bool:
        return self.votes_with > 0 and self.votes_with == self.participating

    @property
    def split(self) -> str:
        """The predicted lineup, ``with-against`` and ``+n`` votes in part."""
        tail = f"+{self.votes_in_part}" if self.votes_in_part else ""
        return f"{self.votes_with}-{self.votes_against}{tail}"

    @property
    def label_disturbs(self) -> bool | None:
        return None if self.judgment is None else self.judgment in DISTURBING


@dataclass(frozen=True)
class RepeatRef:
    """One predictor's runs on one event, where it ran more than once."""

    case_id: str
    event_id: str
    predictor_id: str
    runs: dict[str, tuple[str | None, float]]
    spread: float


@dataclass(frozen=True)
class TimingRow:
    """How long after a moment opened its forecasts' snapshots were cut."""

    moment: str
    snapshot_provenance: str
    cells: int
    counted: int
    events: int
    median_lag_days: float | None
    longest_lag_days: int | None
    median_placement_lag_days: float | None
    longest_placement_lag_days: int | None


@dataclass(frozen=True)
class LevelRow:
    """One predictor's forecasts at one moment, against the base rate."""

    predictor_id: str
    moment: str
    cells: int
    mean: float
    low: float
    q1: float
    median: float
    q3: float
    high: float
    commonest: float
    commonest_cells: int
    below_even: int
    with_base_rate: int
    mean_base_rate: float | None
    mean_gap: float | None
    near_base_rate: int
    above_base_rate: int
    below_base_rate: int


@dataclass(frozen=True)
class CoherenceRow:
    """One predictor's internally inconsistent cells at one moment."""

    predictor_id: str
    moment: str
    cells: int
    probability_against_label: int
    granted_against_label: int
    no_majority: int
    bench_not_full: int
    cert_vocabulary: int
    unanimous: int
    bloc_coalition: int
    mean_confidence_unanimous: float | None
    mean_confidence_divided: float | None
    splits: dict[str, int]


@dataclass(frozen=True)
class ProcessCoherenceRow:
    """One predictor's cells under one process label, every moment pooled.

    A row groups by the stamp's label, so it holds counted and uncounted cells
    alike unless the audit ran counted-only; ``counted`` says how many count.
    The labels differ in the cases and moments they hold, which ``cases`` and
    ``moments`` state: a difference between two rows describes those cells and
    tests nothing.
    """

    predictor_id: str
    process_label: str
    cells: int
    counted: int
    cases: int
    moments: dict[str, int]
    probability_against_label: int
    granted_against_label: int
    no_majority: int
    bench_not_full: int
    cert_vocabulary: int
    unanimous: int
    bloc_coalition: int


@dataclass(frozen=True)
class CellRef:
    """A cell named in a list: identifiers and the fields the list is about."""

    case_id: str
    event_id: str
    predictor_id: str
    run_id: str
    probability: float
    judgment: str | None
    split: str
    finding: str


@dataclass(frozen=True)
class MovementRow:
    """How one predictor moved between two moments, over its cases with both."""

    scope: str
    predictor_id: str
    transition: str
    cases: int
    mean_move: float
    mean_absolute_move: float
    largest_move: float
    crossed_even: int
    label_changed: int
    unmoved: int


@dataclass(frozen=True)
class DirectionRow:
    """Whether the predictors moved the same way, over one transition."""

    scope: str
    transition: str
    cases: int
    all_up: int
    all_down: int
    opposed: int
    some_unmoved: int


@dataclass(frozen=True)
class MoveRef:
    """One predictor's move on one case, for the largest-moves list."""

    case_id: str
    title: str
    predictor_id: str
    transition: str
    before: float
    after: float
    earlier_saw_later: bool


@dataclass(frozen=True)
class DisagreementRow:
    """The spread between predictors over one moment's events."""

    moment: str
    events: int
    mean_spread: float
    spread_at_least_20: int
    opposite_sides: int
    label_split: int


@dataclass(frozen=True)
class WatchEvent:
    """One event the predictors are far apart on."""

    case_id: str
    event_id: str
    moment: str
    title: str
    spread: float
    opposite_sides: bool
    forecasts: dict[str, float]
    judgments: dict[str, str | None]


@dataclass(frozen=True)
class ToolRow:
    """One engine's calls to one tool across its merits cells."""

    engine: str
    kind: str
    tool: str
    calls: int
    cells: int


@dataclass(frozen=True)
class EngineCallsRow:
    """One engine's retrieval logs: volume, legible results, errors, web reach."""

    engine: str
    cells: int
    logs: int
    calls: int
    mcp_calls: int
    mcp_legible: int
    mcp_errors: int
    mcp_throttled: int
    cells_with_mcp_error: int
    other_legible: int
    other_errors: int
    cells_with_web_call: int
    web_calls: int
    web_calls_without_address: int
    cells_self_provisioned: int
    self_provisioned_fetches: int
    tooling_reports: int
    reported_corpus_query: int
    reported_base_rates: int
    logged_priors_command: int
    reported_without_logged: int
    logged_without_reported: int
    reported_gaps: int


@dataclass(frozen=True)
class InputRow:
    """How many of a group's cells name each input in a call."""

    group: str
    cells: int
    named: dict[str, int]


@dataclass(frozen=True)
class UrlRow:
    """One engine's fetches of one kind of outside document."""

    engine: str
    kind: str
    urls: int
    cells: int


@dataclass(frozen=True)
class FlagRow:
    """One flag a merits cell wrote."""

    case_id: str
    event_id: str
    predictor_id: str
    run_id: str
    process_label: str | None
    category: str
    severity: str
    source: str
    theme: str | None
    issue: int | None
    message: str


@dataclass(frozen=True)
class GapRow:
    """One missing input a merits cell named in its tooling report."""

    case_id: str
    event_id: str
    predictor_id: str
    process_label: str | None
    text: str


@dataclass(frozen=True)
class MeritsForecastAudit:
    """The whole audit: population, then one block per question."""

    cells: int
    events: int
    cases: int
    counted_only: bool
    counted_cells: int
    superseded_runs: int
    repeats: list[RepeatRef]
    replay_predictions: int
    uncounted_left_out: int
    unreadable: int
    process_labels: dict[str, dict[str, int]]
    timing: list[TimingRow]
    levels: list[LevelRow]
    coherence: list[CoherenceRow]
    coherence_by_process: list[ProcessCoherenceRow]
    incoherent_cells: list[CellRef]
    movement: list[MovementRow]
    directions: list[DirectionRow]
    largest_moves: list[MoveRef]
    disagreement: list[DisagreementRow]
    watch_list: list[WatchEvent]
    engines: list[EngineCallsRow]
    tools: list[ToolRow]
    commands: list[ToolRow]
    inputs_by_cell: list[InputRow]
    inputs_by_process: list[InputRow]
    urls: list[UrlRow]
    flags: list[FlagRow]
    gaps: list[GapRow]

    def as_json(self) -> dict[str, Any]:
        """The audit as plain JSON types."""
        plain: dict[str, Any] = _plain(asdict(self))
        return plain


def _plain(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(key): _plain(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(item) for item in value]
    if isinstance(value, Path):
        return value.as_posix()
    return value


# --- reading the ledger ---------------------------------------------------------


def _merits_moments() -> tuple[moments.MomentSpec, ...]:
    return moments.moments_for(Stage.merits)


def _read_event(event_paths: EventPaths) -> PredictableEvent | None:
    try:
        return read_model(event_paths.event_file, PredictableEvent)
    except (OSError, ValueError, ValidationError, yaml.YAMLError):
        return None


def _grant_term(
    event_paths: EventPaths, event: PredictableEvent | None, ordinal: int
) -> int | None:
    """The October Term of the grant: the first merits moment's opening day."""
    if ordinal > 0:
        event = _read_event(event_paths.sibling(_merits_moments()[0].event_id))
    if event is None or event.opened_at is None:
        return None
    return october_term_year(event.opened_at)


def _vote_counts(prediction: Prediction) -> tuple[int, int, int, int, int]:
    tally = Counter(str(vote.vote) for vote in prediction.votes or [])
    return (
        sum(tally[value] for value in _WITH_JUDGMENT),
        tally[VoteValue.dissent],
        tally[VoteValue.concur_in_part],
        sum(tally[value] for value in _NOT_SITTING),
        sum(tally[value] for value in _CERT_VOCABULARY),
    )


def _bloc_coalition(prediction: Prediction) -> bool:
    """Whether the block is the conservative bloc against everyone else sitting.

    The lineup :mod:`fedcourtsai.pipeline.alignment_baseline` calls majority
    alignment: every Justice with the judgment in the bloc, every dissenter
    outside it, at least one of each, and nobody voting in part.
    """
    votes = prediction.votes or []
    sides = {vote.justice: str(vote.vote) for vote in votes if vote.vote not in _NOT_SITTING}
    with_judgment = {justice for justice, vote in sides.items() if vote in _WITH_JUDGMENT}
    against = {justice for justice, vote in sides.items() if vote == VoteValue.dissent}
    return (
        bool(with_judgment)
        and bool(against)
        and len(with_judgment) + len(against) == len(sides)
        and with_judgment <= CONSERVATIVE_BLOC
        and against <= OTHER_BLOC
    )


@dataclass
class _Read:
    cells: list[AuditCell] = field(default_factory=list)
    repeats: list[RepeatRef] = field(default_factory=list)
    uncounted: int = 0
    superseded: int = 0
    replay: int = 0
    unreadable: int = 0


def read_cells(
    data_root: Path,
    statpack: StatPack | None,
    *,
    lookback_terms: int = 0,
    counted_only: bool = False,
) -> _Read:
    """Every forward merits forecast on the ledger, one run per predictor and event.

    The run is the one the ledger's latest-resolution rule picks
    (:func:`fedcourtsai.store.latest_resolvable`). ``counted_only`` keeps the
    cells the counting rule counts, which are the ones a board will score.
    """
    read = _Read()
    cases_dir = data_root / "cases"
    for spec in _merits_moments():
        runs: dict[tuple[Path, str], list[Prediction]] = defaultdict(list)
        pattern = f"*/*/events/{spec.event_id}/predictions/*/*/prediction.json"
        for path in sorted(cases_dir.glob(pattern)):
            try:
                prediction = read_model(path, Prediction)
            except (OSError, ValueError, ValidationError):
                read.unreadable += 1
                continue
            context = prediction.context
            if context is not None and context.mode == "replay":
                read.replay += 1
                continue
            runs[(path.parents[3], path.parents[1].name)].append(prediction)
        base_rates: dict[Path, float | None] = {}
        events: dict[Path, PredictableEvent | None] = {}
        for (event_dir, predictor_id), held in sorted(runs.items()):
            prediction = latest_resolvable(held)
            counted = prediction_counts(event_dir, predictor_id, prediction)
            read.superseded += len(held) - 1
            if len(held) > 1:
                read.repeats.append(
                    RepeatRef(
                        case_id=prediction.case_id,
                        event_id=spec.event_id,
                        predictor_id=predictor_id,
                        runs={
                            run.run_id: (
                                run.process_version.label if run.process_version else None,
                                run.probability,
                            )
                            for run in sorted(held, key=lambda run: run.run_id)
                        },
                        spread=max(run.probability for run in held)
                        - min(run.probability for run in held),
                    )
                )
            if counted_only and not counted:
                read.uncounted += 1
                continue
            context = prediction.context
            cell_dir = event_dir / "predictions" / predictor_id / prediction.run_id
            event_paths = EventPaths(event_dir)
            if event_dir not in events:
                events[event_dir] = _read_event(event_paths)
                term = _grant_term(event_paths, events[event_dir], spec.ordinal)
                base_rates[event_dir] = (
                    merits_base_rate(term, statpack, lookback_terms=lookback_terms)
                    if term is not None and statpack is not None
                    else None
                )
            event = events[event_dir]
            with_, against, in_part, out, cert = _vote_counts(prediction)
            stamp = prediction.process_version
            read.cells.append(
                AuditCell(
                    case_id=prediction.case_id,
                    event_id=spec.event_id,
                    moment=str(spec.moment),
                    title=event.title if event is not None else prediction.case_id,
                    predictor_id=predictor_id,
                    engine=str(prediction.engine),
                    run_id=cell_dir.name,
                    process_label=stamp.label if stamp is not None else None,
                    probability=prediction.probability,
                    judgment=None if prediction.judgment is None else str(prediction.judgment),
                    granted=prediction.granted,
                    base_rate=base_rates[event_dir],
                    votes_with=with_,
                    votes_against=against,
                    votes_in_part=in_part,
                    votes_not_sitting=out,
                    votes_cert_vocabulary=cert,
                    bloc_coalition=_bloc_coalition(prediction),
                    opened_at=event.opened_at if event is not None else None,
                    snapshot_date=context.snapshot_date if context is not None else None,
                    snapshot_provenance=(
                        context.snapshot_provenance if context is not None else None
                    ),
                    ran_on=cell_clock(prediction).date(),
                    placement_lag_days=context_lag_days(prediction),
                    counted=counted,
                    cell_dir=cell_dir,
                )
            )
    return read


# --- level, coherence, movement, disagreement -----------------------------------


def _by_predictor_moment(cells: Sequence[AuditCell]) -> dict[tuple[str, str], list[AuditCell]]:
    order = {str(spec.moment): spec.ordinal for spec in _merits_moments()}
    grouped: dict[tuple[str, str], list[AuditCell]] = defaultdict(list)
    for cell in cells:
        grouped[(cell.predictor_id, cell.moment)].append(cell)
    return dict(sorted(grouped.items(), key=lambda item: (item[0][0], order[item[0][1]])))


def _quartiles(values: Sequence[float]) -> tuple[float, float, float]:
    if len(values) < 2:
        return (values[0], values[0], values[0])
    q1, median, q3 = statistics.quantiles(values, n=4, method="inclusive")
    return (q1, median, q3)


def _mean(values: Sequence[float]) -> float | None:
    return statistics.fmean(values) if values else None


def timing(cells: Sequence[AuditCell]) -> list[TimingRow]:
    """Per moment and snapshot provenance, how late the forecasts were cut."""
    order = {str(spec.moment): spec.ordinal for spec in _merits_moments()}
    grouped: dict[tuple[str, str], list[AuditCell]] = defaultdict(list)
    for cell in cells:
        grouped[(cell.moment, cell.snapshot_provenance or "unrecorded")].append(cell)
    rows: list[TimingRow] = []
    for (moment, provenance), group in sorted(
        grouped.items(), key=lambda item: (order[item[0][0]], item[0][1])
    ):
        lags = [lag for cell in group if (lag := cell.lag_days) is not None]
        placed = [lag for cell in group if (lag := cell.placement_lag_days) is not None]
        rows.append(
            TimingRow(
                moment=moment,
                snapshot_provenance=provenance,
                cells=len(group),
                counted=sum(1 for cell in group if cell.counted),
                events=len({(cell.case_id, cell.event_id) for cell in group}),
                median_lag_days=statistics.median(lags) if lags else None,
                longest_lag_days=max(lags) if lags else None,
                median_placement_lag_days=statistics.median(placed) if placed else None,
                longest_placement_lag_days=max(placed) if placed else None,
            )
        )
    return rows


def levels(cells: Sequence[AuditCell]) -> list[LevelRow]:
    """Where each predictor's P(disturbed) sits, per moment, against its base rate."""
    rows: list[LevelRow] = []
    for (predictor_id, moment), group in _by_predictor_moment(cells).items():
        probabilities = sorted(cell.probability for cell in group)
        q1, median, q3 = _quartiles(probabilities)
        commonest, commonest_cells = max(
            Counter(probabilities).items(), key=lambda item: (item[1], -item[0])
        )
        gaps = [cell.probability - cell.base_rate for cell in group if cell.base_rate is not None]
        rows.append(
            LevelRow(
                predictor_id=predictor_id,
                moment=moment,
                cells=len(group),
                mean=statistics.fmean(probabilities),
                low=probabilities[0],
                q1=q1,
                median=median,
                q3=q3,
                high=probabilities[-1],
                commonest=commonest,
                commonest_cells=commonest_cells,
                below_even=sum(1 for p in probabilities if p < 0.5),
                with_base_rate=len(gaps),
                mean_base_rate=_mean([c.base_rate for c in group if c.base_rate is not None]),
                mean_gap=_mean(gaps),
                near_base_rate=sum(1 for gap in gaps if abs(gap) <= NEAR_BASE_RATE),
                above_base_rate=sum(1 for gap in gaps if gap > NEAR_BASE_RATE),
                below_base_rate=sum(1 for gap in gaps if gap < -NEAR_BASE_RATE),
            )
        )
    return rows


def _findings(cell: AuditCell) -> list[str]:
    """The ways one cell's own fields disagree with each other."""
    found: list[str] = []
    disturbs = cell.label_disturbs
    if disturbs is not None:
        if (disturbs and cell.probability < 0.5) or (not disturbs and cell.probability > 0.5):
            found.append("probability against label")
        if cell.granted is not None and bool(cell.granted) != disturbs:
            found.append("granted against label")
    if cell.participating:
        if cell.judgment == Judgment.equally_divided:
            if cell.votes_with != cell.votes_against:
                found.append("no majority")
        elif cell.votes_with < cell.participating // 2 + 1:
            found.append("no majority")
    if cell.participating + cell.votes_not_sitting != SEATS:
        found.append("bench not full")
    if cell.votes_cert_vocabulary:
        found.append("cert vocabulary")
    return found


def coherence(cells: Sequence[AuditCell]) -> tuple[list[CoherenceRow], list[CellRef]]:
    """Cells whose fields contradict each other, and the predicted lineups."""
    rows: list[CoherenceRow] = []
    listed: list[CellRef] = []
    for (predictor_id, moment), group in _by_predictor_moment(cells).items():
        counts: Counter[str] = Counter()
        for cell in group:
            found = _findings(cell)
            counts.update(found)
            if found:
                listed.append(
                    CellRef(
                        case_id=cell.case_id,
                        event_id=cell.event_id,
                        predictor_id=cell.predictor_id,
                        run_id=cell.run_id,
                        probability=cell.probability,
                        judgment=cell.judgment,
                        split=cell.split,
                        finding="; ".join(found),
                    )
                )
        unanimous = [cell for cell in group if cell.unanimous]
        divided = [cell for cell in group if cell.participating and not cell.unanimous]
        splits = Counter(cell.split for cell in group)
        rows.append(
            CoherenceRow(
                predictor_id=predictor_id,
                moment=moment,
                cells=len(group),
                probability_against_label=counts["probability against label"],
                granted_against_label=counts["granted against label"],
                no_majority=counts["no majority"],
                bench_not_full=counts["bench not full"],
                cert_vocabulary=counts["cert vocabulary"],
                unanimous=len(unanimous),
                bloc_coalition=sum(1 for cell in group if cell.bloc_coalition),
                mean_confidence_unanimous=_mean([_confidence(cell) for cell in unanimous]),
                mean_confidence_divided=_mean([_confidence(cell) for cell in divided]),
                splits=dict(sorted(splits.items(), key=lambda item: (-item[1], item[0]))),
            )
        )
    return rows, listed


def coherence_by_process(cells: Sequence[AuditCell]) -> list[ProcessCoherenceRow]:
    """The coherence counts per predictor and process label, moments pooled."""
    order = {str(spec.moment): spec.ordinal for spec in _merits_moments()}
    grouped: dict[tuple[str, str], list[AuditCell]] = defaultdict(list)
    for cell in cells:
        grouped[(cell.predictor_id, cell.process_label or "unstamped")].append(cell)
    rows: list[ProcessCoherenceRow] = []
    for (predictor_id, label), group in sorted(
        grouped.items(), key=lambda item: (item[0][0], _process_order(item[0][1]))
    ):
        counts: Counter[str] = Counter()
        for cell in group:
            counts.update(_findings(cell))
        by_moment = Counter(cell.moment for cell in group)
        rows.append(
            ProcessCoherenceRow(
                predictor_id=predictor_id,
                process_label=label,
                cells=len(group),
                counted=sum(1 for cell in group if cell.counted),
                cases=len({cell.case_id for cell in group}),
                moments=dict(sorted(by_moment.items(), key=lambda item: order[item[0]])),
                probability_against_label=counts["probability against label"],
                granted_against_label=counts["granted against label"],
                no_majority=counts["no majority"],
                bench_not_full=counts["bench not full"],
                cert_vocabulary=counts["cert vocabulary"],
                unanimous=sum(1 for cell in group if cell.unanimous),
                bloc_coalition=sum(1 for cell in group if cell.bloc_coalition),
            )
        )
    return rows


def _confidence(cell: AuditCell) -> float:
    return max(cell.probability, 1 - cell.probability)


def _transitions(
    cells: Sequence[AuditCell],
) -> dict[tuple[str, str, str], tuple[AuditCell, AuditCell]]:
    """Every (transition, case, predictor) with a forecast at both of its moments."""
    order = [str(spec.moment) for spec in _merits_moments()]
    by_case: dict[tuple[str, str], dict[str, AuditCell]] = defaultdict(dict)
    for cell in cells:
        by_case[(cell.case_id, cell.predictor_id)][cell.moment] = cell
    pairs: dict[tuple[str, str, str], tuple[AuditCell, AuditCell]] = {}
    for (case_id, predictor_id), held in by_case.items():
        for index, earlier in enumerate(order):
            for later in order[index + 1 :]:
                if earlier in held and later in held:
                    pairs[(f"{earlier} to {later}", case_id, predictor_id)] = (
                        held[earlier],
                        held[later],
                    )
    return pairs


#: The two readings of a move between moments. The second keeps only the pairs
#: whose earlier forecast was both cut and run before the later moment opened: a
#: forward cell retrieves freely, so one run after the later moment opened could
#: read that moment's record whatever its snapshot held. A pair missing a date
#: is left out of the second reading. Neither reading isolates what the later
#: moment's evidence added: the two forecasts of a pair usually ran under
#: different process versions, so a move confounds the process with the record.
ALL_PAIRS = "all pairs"
IN_ORDER = "earlier forecast cut and run before the later moment opened"

type _Pair = tuple[AuditCell, AuditCell]


def _earlier_saw_later(before: AuditCell, after: AuditCell) -> bool:
    """Whether the earlier forecast was cut or run on or after the later moment opened."""
    if after.opened_at is None:
        return False
    if before.ran_on >= after.opened_at:
        return True
    return before.snapshot_date is not None and before.snapshot_date >= after.opened_at


def _in_order(before: AuditCell, after: AuditCell) -> bool:
    """Whether the earlier forecast is known to predate the later moment's opening."""
    if before.snapshot_date is None or after.opened_at is None:
        return False
    return before.snapshot_date < after.opened_at and before.ran_on < after.opened_at


def _movement_rows(
    scope: str,
    pairs: dict[tuple[str, str, str], _Pair],
    predictors: Sequence[str],
    names: Sequence[str],
) -> tuple[list[MovementRow], list[DirectionRow]]:
    per_predictor: dict[tuple[str, str], list[_Pair]] = defaultdict(list)
    per_case: dict[tuple[str, str], dict[str, float]] = defaultdict(dict)
    for (transition, case_id, predictor_id), (before, after) in pairs.items():
        per_predictor[(predictor_id, transition)].append((before, after))
        per_case[(transition, case_id)][predictor_id] = after.probability - before.probability
    rows: list[MovementRow] = []
    for predictor_id, transition in sorted(
        per_predictor, key=lambda key: (key[0], names.index(key[1]))
    ):
        group = per_predictor[(predictor_id, transition)]
        moves = [after.probability - before.probability for before, after in group]
        rows.append(
            MovementRow(
                scope=scope,
                predictor_id=predictor_id,
                transition=transition,
                cases=len(group),
                mean_move=statistics.fmean(moves),
                mean_absolute_move=statistics.fmean(abs(move) for move in moves),
                largest_move=max(moves, key=abs),
                crossed_even=sum(
                    1
                    for before, after in group
                    if (before.probability - 0.5) * (after.probability - 0.5) < 0
                ),
                label_changed=sum(
                    1 for before, after in group if before.judgment != after.judgment
                ),
                unmoved=sum(1 for move in moves if abs(move) < FLAT_MOVE),
            )
        )
    directions: list[DirectionRow] = []
    for transition in names:
        tally: Counter[str] = Counter()
        for (name, _case), moves_by in per_case.items():
            if name != transition or len(predictors) < 2 or set(moves_by) != set(predictors):
                continue
            signs = {
                0 if abs(move) < FLAT_MOVE else (1 if move > 0 else -1)
                for move in moves_by.values()
            }
            if signs == {1}:
                tally["all_up"] += 1
            elif signs == {-1}:
                tally["all_down"] += 1
            elif {1, -1} <= signs:
                tally["opposed"] += 1
            else:
                tally["some_unmoved"] += 1
        if tally:
            directions.append(
                DirectionRow(
                    scope=scope,
                    transition=transition,
                    cases=sum(tally.values()),
                    all_up=tally["all_up"],
                    all_down=tally["all_down"],
                    opposed=tally["opposed"],
                    some_unmoved=tally["some_unmoved"],
                )
            )
    return rows, directions


def movement(
    cells: Sequence[AuditCell], *, top: int
) -> tuple[list[MovementRow], list[DirectionRow], list[MoveRef]]:
    """How far each predictor moved between moments, and whether they agreed.

    Read twice: over every pair, and over the pairs whose earlier forecast was
    cut and run before the later moment opened. A forecast taken late for its
    moment could already read the later moment's record, so its move says
    little about what that record added.
    """
    pairs = _transitions(cells)
    order = [str(spec.moment) for spec in _merits_moments()]
    names = [f"{a} to {b}" for i, a in enumerate(order) for b in order[i + 1 :]]
    predictors = sorted({cell.predictor_id for cell in cells})
    in_order = {key: pair for key, pair in pairs.items() if _in_order(*pair)}
    rows: list[MovementRow] = []
    directions: list[DirectionRow] = []
    for scope, held in ((ALL_PAIRS, pairs), (IN_ORDER, in_order)):
        scoped_rows, scoped_directions = _movement_rows(scope, held, predictors, names)
        rows += scoped_rows
        directions += scoped_directions
    largest = sorted(
        pairs.items(),
        key=lambda item: (
            -abs(item[1][1].probability - item[1][0].probability),
            item[0][1],
            item[0][2],
            names.index(item[0][0]),
        ),
    )[:top]
    refs = [
        MoveRef(
            case_id=case_id,
            title=after.title,
            predictor_id=predictor_id,
            transition=transition,
            before=before.probability,
            after=after.probability,
            earlier_saw_later=_earlier_saw_later(before, after),
        )
        for (transition, case_id, predictor_id), (before, after) in largest
    ]
    return rows, directions, refs


def disagreement(
    cells: Sequence[AuditCell], *, top: int
) -> tuple[list[DisagreementRow], list[WatchEvent]]:
    """How far apart the predictors are per event, and the events furthest apart."""
    by_event: dict[tuple[str, str], list[AuditCell]] = defaultdict(list)
    for cell in cells:
        by_event[(cell.case_id, cell.event_id)].append(cell)
    events: list[WatchEvent] = []
    for (case_id, event_id), group in sorted(by_event.items()):
        if len(group) < 2:
            continue
        probabilities = [cell.probability for cell in group]
        events.append(
            WatchEvent(
                case_id=case_id,
                event_id=event_id,
                moment=group[0].moment,
                title=group[0].title,
                spread=max(probabilities) - min(probabilities),
                opposite_sides=min(probabilities) < 0.5 < max(probabilities),
                forecasts={cell.predictor_id: cell.probability for cell in group},
                judgments={cell.predictor_id: cell.judgment for cell in group},
            )
        )
    rows: list[DisagreementRow] = []
    for spec in _merits_moments():
        held = [event for event in events if event.moment == str(spec.moment)]
        if not held:
            continue
        rows.append(
            DisagreementRow(
                moment=str(spec.moment),
                events=len(held),
                mean_spread=statistics.fmean(event.spread for event in held),
                spread_at_least_20=sum(1 for event in held if event.spread >= 0.2 - 1e-9),
                opposite_sides=sum(1 for event in held if event.opposite_sides),
                label_split=sum(
                    1
                    for event in held
                    if len(
                        {
                            None if label is None else label in DISTURBING
                            for label in event.judgments.values()
                        }
                    )
                    > 1
                ),
            )
        )
    watch = sorted(events, key=lambda event: (-event.spread, event.case_id, event.event_id))[:top]
    return rows, watch


# --- tool use ---------------------------------------------------------------------


def _tool_of(call: RetrievalCall, offered: Sequence[str]) -> tuple[str, str]:
    """A call's kind (``mcp`` or ``builtin``) and the name it is counted under.

    An engine that logs a manifest tool by its bare name is resolved against
    the log's own offered set where exactly one offered tool carries the name.
    """
    normalized = normalize_call(call.tool)
    if normalized is not None:
        return ("mcp", normalized)
    matches = [tool for tool in offered if tool.split(".", 1)[-1] == call.tool]
    if len(matches) == 1:
        return ("mcp", matches[0])
    return ("builtin", call.tool)


def url_kind(host: str, path: str) -> str:
    """The kind of outside document a URL names."""
    host = host.lower().removeprefix("www.")
    if _on_site(host, "supremecourt.gov"):
        path = unquote(path).lower()
        kind = next((kind for marker, kind in _COURT_PATHS if marker in path), "other")
        return f"supremecourt.gov {kind}"
    return next(
        (kind for hosts, kind in _HOST_KINDS if any(_on_site(host, site) for site in hosts)),
        "other site",
    )


def _on_site(host: str, site: str) -> bool:
    """Whether ``host`` is ``site`` or one of its subdomains, never a lookalike."""
    return host == site or host.endswith("." + site)


def _read_optional[T: (RetrievalLog, AgentFlags, AgentToolingFeedback)](
    path: Path, model: type[T]
) -> T | None:
    if not path.is_file():
        return None
    try:
        return read_model(path, model)
    except (OSError, ValueError, ValidationError):
        return None


@dataclass
class _EngineTally:
    cells: int = 0
    logs: int = 0
    counts: Counter[str] = field(default_factory=Counter)
    tools: Counter[tuple[str, str]] = field(default_factory=Counter)
    tool_cells: Counter[tuple[str, str]] = field(default_factory=Counter)
    commands: Counter[str] = field(default_factory=Counter)
    command_cells: Counter[str] = field(default_factory=Counter)
    urls: Counter[str] = field(default_factory=Counter)
    url_cells: Counter[str] = field(default_factory=Counter)


def _opened(call: RetrievalCall) -> str | None:
    """The call's query, unless the call wrote a file rather than read one."""
    if call.tool.lower() in _WRITING_TOOLS:
        return None
    return call.query


def _absorb_log(tally: _EngineTally, log: RetrievalLog) -> tuple[set[str], bool]:
    """Count one cell's calls; return the inputs it named and whether it asked for priors."""
    tally.logs += 1
    counts = tally.counts
    seen_tools: set[tuple[str, str]] = set()
    seen_commands: set[str] = set()
    seen_urls: dict[str, str] = {}
    named: set[str] = set()
    mcp_error = False
    web = 0
    for call in log.calls:
        kind, tool = _tool_of(call, log.mcp_tools)
        tally.tools[(kind, tool)] += 1
        seen_tools.add((kind, tool))
        counts["calls"] += 1
        legible = call.result_status in ("ok", "error", "throttled")
        if kind == "mcp":
            counts["mcp_calls"] += 1
            counts["mcp_legible"] += legible
            counts["mcp_errors"] += call.result_status == "error"
            counts["mcp_throttled"] += call.result_status == "throttled"
            mcp_error = mcp_error or call.result_status in ("error", "throttled")
        else:
            counts["other_legible"] += legible
            counts["other_errors"] += call.result_status == "error"
        web += is_web_tool(call.tool)
        counts["web_calls_without_address"] += is_web_tool(call.tool) and (
            call.query is None or _URL.search(call.query) is None
        )
        query = _opened(call)
        if query is None:
            continue
        for name, pattern in INPUTS:
            if pattern.search(query):
                named.add(name)
        for match in _COMMAND.finditer(query):
            if match.end() == len(query):
                continue  # the query was cut inside the subcommand's name
            tally.commands[match[1]] += 1
            seen_commands.add(match[1])
        for match in _URL.finditer(query):
            seen_urls[match[0].rstrip(".,;")] = url_kind(match[1], match[2] or "")
    fetches = len(self_provisioned_fetches(log.calls))
    counts["web_calls"] += web
    counts["cells_with_web_call"] += web > 0
    counts["cells_with_mcp_error"] += mcp_error
    counts["self_provisioned_fetches"] += fetches
    counts["cells_self_provisioned"] += fetches > 0
    tally.tool_cells.update(seen_tools)
    tally.command_cells.update(seen_commands)
    tally.urls.update(seen_urls.values())
    tally.url_cells.update(set(seen_urls.values()))
    return named, bool(seen_commands & _PRIORS_COMMANDS)


def _input_rows(groups: dict[str, list[set[str]]]) -> list[InputRow]:
    return [
        InputRow(
            group=group,
            cells=len(named_sets),
            named={
                name: sum(1 for named in named_sets if name in named) for name, _pattern in INPUTS
            },
        )
        for group, named_sets in groups.items()
    ]


def _process_order(label: str) -> tuple[int, str]:
    match = re.fullmatch(r"proc-v(\d+)", label)
    return (int(match[1]), label) if match else (-1, label)


def tool_use(
    cells: Sequence[AuditCell],
) -> tuple[
    list[EngineCallsRow],
    list[ToolRow],
    list[ToolRow],
    list[InputRow],
    list[InputRow],
    list[UrlRow],
    list[GapRow],
]:
    """What the retrieval logs and tooling reports show each engine did."""
    tallies: dict[str, _EngineTally] = defaultdict(_EngineTally)
    by_cell: dict[str, list[set[str]]] = defaultdict(list)
    by_process: dict[str, list[set[str]]] = defaultdict(list)
    gaps: list[GapRow] = []
    for cell in cells:
        tally = tallies[cell.engine]
        tally.cells += 1
        logged_priors: bool | None = None
        log = _read_optional(cell.cell_dir / "retrieval_log.json", RetrievalLog)
        if log is not None:
            named, logged_priors = _absorb_log(tally, log)
            by_cell[f"{cell.predictor_id} {cell.moment}"].append(named)
            by_process[cell.process_label or "unstamped"].append(named)
            tally.counts["logged_priors_command"] += logged_priors
        report = _read_optional(cell.cell_dir / "tooling.json", AgentToolingFeedback)
        if report is not None:
            tally.counts["tooling_reports"] += 1
            tally.counts["reported_corpus_query"] += report.used_corpus_query
            tally.counts["reported_base_rates"] += report.used_base_rates
            tally.counts["reported_gaps"] += len(report.gaps)
            if logged_priors is not None:
                tally.counts["reported_without_logged"] += (
                    report.used_corpus_query and not logged_priors
                )
                tally.counts["logged_without_reported"] += (
                    logged_priors and not report.used_corpus_query
                )
            gaps.extend(
                GapRow(
                    case_id=cell.case_id,
                    event_id=cell.event_id,
                    predictor_id=cell.predictor_id,
                    process_label=cell.process_label,
                    text=text,
                )
                for text in report.gaps
            )
    engines: list[EngineCallsRow] = []
    tools: list[ToolRow] = []
    commands: list[ToolRow] = []
    urls: list[UrlRow] = []
    for engine in sorted(tallies):
        tally = tallies[engine]
        counts = tally.counts
        engines.append(
            EngineCallsRow(
                engine=engine,
                cells=tally.cells,
                logs=tally.logs,
                **{
                    name: counts[name]
                    for name in EngineCallsRow.__dataclass_fields__
                    if name not in ("engine", "cells", "logs")
                },
            )
        )
        tools.extend(
            ToolRow(
                engine=engine,
                kind=kind,
                tool=tool,
                calls=calls,
                cells=tally.tool_cells[(kind, tool)],
            )
            for (kind, tool), calls in sorted(
                tally.tools.items(), key=lambda item: (item[0][0] != "mcp", -item[1], item[0][1])
            )
        )
        commands.extend(
            ToolRow(
                engine=engine,
                kind="fedcourts",
                tool=name,
                calls=calls,
                cells=tally.command_cells[name],
            )
            for name, calls in sorted(tally.commands.items(), key=lambda item: (-item[1], item[0]))
        )
        urls.extend(
            UrlRow(engine=engine, kind=kind, urls=count, cells=tally.url_cells[kind])
            for kind, count in sorted(tally.urls.items(), key=lambda item: (-item[1], item[0]))
        )
    ordered = dict(sorted(by_process.items(), key=lambda item: _process_order(item[0])))
    return (
        engines,
        tools,
        commands,
        _input_rows(dict(by_cell)),
        _input_rows(ordered),
        urls,
        gaps,
    )


def flags(cells: Sequence[AuditCell], themes: Sequence[FlagTheme]) -> list[FlagRow]:
    """Every flag the audited cells wrote, with the tracked theme it falls under."""
    rows: list[FlagRow] = []
    for cell in cells:
        record = _read_optional(cell.cell_dir / "flags.json", AgentFlags)
        if record is None:
            continue
        for flag in record.flags:
            theme = theme_of(flag, themes)
            rows.append(
                FlagRow(
                    case_id=cell.case_id,
                    event_id=cell.event_id,
                    predictor_id=cell.predictor_id,
                    run_id=cell.run_id,
                    process_label=cell.process_label,
                    category=str(flag.category),
                    severity=str(flag.severity),
                    source=str(flag.source),
                    theme=theme.id if theme is not None else None,
                    issue=flag.issue
                    if flag.issue is not None
                    else (theme.issue if theme else None),
                    message=flag.message,
                )
            )
    return rows


def build_merits_forecast_audit(
    data_root: Path,
    statpack: StatPack | None,
    *,
    themes: Sequence[FlagTheme] = (),
    lookback_terms: int = 0,
    top: int = 15,
    counted_only: bool = False,
) -> MeritsForecastAudit:
    """Audit every forward merits forecast under ``data_root``."""
    read = read_cells(data_root, statpack, lookback_terms=lookback_terms, counted_only=counted_only)
    cells = read.cells
    labels: dict[str, Counter[str]] = defaultdict(Counter)
    for cell in cells:
        labels[cell.predictor_id][cell.process_label or "unstamped"] += 1
    coherence_rows, incoherent = coherence(cells)
    movement_rows, directions, largest = movement(cells, top=top)
    disagreement_rows, watch = disagreement(cells, top=top)
    engines, tools, commands, inputs_by_cell, inputs_by_process, urls, gaps = tool_use(cells)
    return MeritsForecastAudit(
        cells=len(cells),
        events=len({(cell.case_id, cell.event_id) for cell in cells}),
        cases=len({cell.case_id for cell in cells}),
        counted_only=counted_only,
        counted_cells=sum(1 for cell in cells if cell.counted),
        superseded_runs=read.superseded,
        repeats=sorted(
            read.repeats, key=lambda ref: (-ref.spread, ref.case_id, ref.event_id, ref.predictor_id)
        ),
        replay_predictions=read.replay,
        uncounted_left_out=read.uncounted,
        unreadable=read.unreadable,
        process_labels={
            predictor: dict(sorted(counts.items(), key=lambda item: _process_order(item[0])))
            for predictor, counts in sorted(labels.items())
        },
        timing=timing(cells),
        levels=levels(cells),
        coherence=coherence_rows,
        coherence_by_process=coherence_by_process(cells),
        incoherent_cells=incoherent,
        movement=movement_rows,
        directions=directions,
        largest_moves=largest,
        disagreement=disagreement_rows,
        watch_list=watch,
        engines=engines,
        tools=tools,
        commands=commands,
        inputs_by_cell=inputs_by_cell,
        inputs_by_process=inputs_by_process,
        urls=urls,
        flags=flags(cells, themes),
        gaps=gaps,
    )


# --- rendering --------------------------------------------------------------------

_MESSAGE_MAX = 280


def _p(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.2f}"


def _signed(value: float | None) -> str:
    return "n/a" if value is None else f"{value:+.2f}"


def _share(part: int, whole: int) -> str:
    return f"{part} of {whole}" if whole else "0 of 0"


def _table(header: Sequence[str], rows: Iterable[Sequence[object]]) -> list[str]:
    lines = [
        "| " + " | ".join(header) + " |",
        "|" + "|".join("---" for _ in header) + "|",
    ]
    lines.extend("| " + " | ".join(str(item) for item in row) + " |" for row in rows)
    return [*lines, ""]


def _cell_text(text: str) -> str:
    flat = " ".join(text.split()).replace("|", "\\|")
    return flat if len(flat) <= _MESSAGE_MAX else flat[: _MESSAGE_MAX - 1] + "…"


def _forecasts(event: WatchEvent) -> str:
    return ", ".join(
        f"{predictor} {probability:.2f} ({event.judgments[predictor] or 'no label'})"
        for predictor, probability in sorted(event.forecasts.items())
    )


def render_merits_forecast_audit_markdown(audit: MeritsForecastAudit) -> str:
    """The audit as Markdown: identifiers and counts, one section per question."""
    lines = [
        "# Merits forecast audit",
        "",
        f"{audit.cells} forward merits forecasts on {audit.events} events of {audit.cases} "
        + f"cases: one run of each predictor on each event ({audit.superseded_runs} "
        + f"other runs set aside, {audit.replay_predictions} replay forecasts and "
        + f"{audit.unreadable} unreadable files left out). "
        + (
            "Only the forecasts the counting rule counts are read: "
            f"{audit.uncounted_left_out} uncounted ones are left out, while the runs set "
            "aside and the repeat-runs table are over every forward run. "
            if audit.counted_only
            else f"{audit.counted_cells} of them are counted by the counting rule, the ones a "
            "board will score; `--counted-only` reads those alone. "
        )
        + "No outcome is read. Counts over a small population that shares cases; not a score.",
        "",
        "Process labels: "
        + "; ".join(
            f"{predictor} " + ", ".join(f"{label} x{count}" for label, count in labels.items())
            for predictor, labels in audit.process_labels.items()
        )
        + ".",
        "",
        "When each forecast was taken: days from the moment opening to the snapshot the "
        + "forecast was cut at. A forecast cut long after its moment opened read a record "
        + "later than its moment's opening. Placement lag is the days from the instant a "
        + "forecast was placed at to the day it ran: a truncated snapshot is cut at its "
        + "moment by construction, so only its placement lag says how late it ran.",
        "",
        *_table(
            (
                "moment",
                "snapshot",
                "cells",
                "counted",
                "events",
                "median lag, days",
                "longest lag, days",
                "median placement lag, days",
                "longest placement lag, days",
            ),
            (
                (
                    row.moment,
                    row.snapshot_provenance,
                    row.cells,
                    row.counted,
                    row.events,
                    "n/a" if row.median_lag_days is None else f"{row.median_lag_days:g}",
                    "n/a" if row.longest_lag_days is None else row.longest_lag_days,
                    "n/a"
                    if row.median_placement_lag_days is None
                    else f"{row.median_placement_lag_days:g}",
                    "n/a"
                    if row.longest_placement_lag_days is None
                    else row.longest_placement_lag_days,
                )
                for row in audit.timing
            ),
        ),
        "## 1. Level and spread",
        "",
        "`P(disturbed)` per predictor and moment, against the base rate a grading of the "
        + f"event is stamped with today. Near means within {NEAR_BASE_RATE:.2f} of it.",
        "",
    ]
    lines += _table(
        (
            "predictor",
            "moment",
            "cells",
            "mean",
            "min",
            "q1",
            "median",
            "q3",
            "max",
            "commonest value",
            "below 0.5",
            "base rate",
            "mean gap",
            "near",
            "above",
            "below",
        ),
        (
            (
                row.predictor_id,
                row.moment,
                row.cells,
                _p(row.mean),
                _p(row.low),
                _p(row.q1),
                _p(row.median),
                _p(row.q3),
                _p(row.high),
                f"{row.commonest:.2f} x{row.commonest_cells}",
                row.below_even,
                _p(row.mean_base_rate),
                _signed(row.mean_gap),
                _share(row.near_base_rate, row.with_base_rate),
                row.above_base_rate,
                row.below_base_rate,
            )
            for row in audit.levels
        ),
    )
    lines += [
        "## 2. Internal coherence",
        "",
        "A probability on the other side of even odds from the cell's own judgment label, a "
        + "`granted` bit that disagrees with the label, a vote block with no majority for the "
        + "judgment it names, a block that does not seat nine, and cert vocabulary in a merits "
        + "block. A bloc coalition is the conservative bloc with the judgment and everyone "
        + "else sitting in dissent; `merits-alignment-baseline` prints the historical share of "
        + "that lineup and of unanimity. Confidence is the larger of P and 1 - P.",
        "",
    ]
    lines += _table(
        (
            "predictor",
            "moment",
            "cells",
            "P against label",
            "granted against label",
            "no majority",
            "bench not full",
            "cert vocabulary",
            "unanimous",
            "bloc coalition",
            "confidence, unanimous",
            "confidence, divided",
            "lineups",
        ),
        (
            (
                row.predictor_id,
                row.moment,
                row.cells,
                row.probability_against_label,
                row.granted_against_label,
                row.no_majority,
                row.bench_not_full,
                row.cert_vocabulary,
                _share(row.unanimous, row.cells),
                _share(row.bloc_coalition, row.cells),
                _p(row.mean_confidence_unanimous),
                _p(row.mean_confidence_divided),
                ", ".join(f"{split} x{count}" for split, count in row.splits.items()),
            )
            for row in audit.coherence
        ),
    )
    lines += [
        "The same counts per predictor and process label, every moment pooled. A label's row "
        + "holds every audited cell stamped with it, and the counted column says how many of "
        + "them the counting rule counts: a reading by counting window is this table from a "
        + "`--counted-only` run. The labels hold different cases and moments, and one case "
        + "forecast at two moments can sit under two labels, so a difference between two rows "
        + "describes those cells and tests nothing.",
        "",
    ]
    lines += _table(
        (
            "predictor",
            "process",
            "cells",
            "counted",
            "cases",
            "moments",
            "P against label",
            "granted against label",
            "no majority",
            "bench not full",
            "cert vocabulary",
            "unanimous",
            "bloc coalition",
        ),
        (
            (
                row.predictor_id,
                row.process_label,
                row.cells,
                row.counted,
                row.cases,
                ", ".join(f"{moment} x{count}" for moment, count in row.moments.items()),
                row.probability_against_label,
                row.granted_against_label,
                row.no_majority,
                row.bench_not_full,
                row.cert_vocabulary,
                _share(row.unanimous, row.cells),
                _share(row.bloc_coalition, row.cells),
            )
            for row in audit.coherence_by_process
        ),
    )
    if audit.incoherent_cells:
        lines += _table(
            ("case", "event", "predictor", "run", "P", "label", "lineup", "finding"),
            (
                (
                    ref.case_id,
                    ref.event_id,
                    ref.predictor_id,
                    ref.run_id,
                    _p(ref.probability),
                    ref.judgment or "none",
                    ref.split,
                    ref.finding,
                )
                for ref in audit.incoherent_cells
            ),
        )
    lines += [
        "## 3. Movement between moments",
        "",
        "Each predictor's later forecast minus its earlier one, over the cases it forecast at "
        + "both moments, read over every pair and then over the pairs whose earlier forecast "
        + "was cut before the later moment opened.",
        "",
    ]
    for scope in (ALL_PAIRS, IN_ORDER):
        lines += [f"Scope: {scope}.", ""]
        lines += _table(
            (
                "predictor",
                "transition",
                "cases",
                "mean move",
                "mean absolute move",
                "largest move",
                "crossed 0.5",
                "label changed",
                "unmoved",
            ),
            (
                (
                    row.predictor_id,
                    row.transition,
                    row.cases,
                    _signed(row.mean_move),
                    _p(row.mean_absolute_move),
                    _signed(row.largest_move),
                    row.crossed_even,
                    row.label_changed,
                    row.unmoved,
                )
                for row in audit.movement
                if row.scope == scope
            ),
        )
        lines += [
            "Direction, over the cases every predictor forecast at both moments. Three "
            + "predictors moving independently, each up or down with equal chance, would be "
            + "opposed in three cases of four. The two forecasts of a pair usually ran under "
            + "different process versions, so a move is not what the later record added:",
            "",
        ]
        lines += _table(
            ("transition", "cases", "all up", "all down", "opposed", "some unmoved"),
            (
                (row.transition, row.cases, row.all_up, row.all_down, row.opposed, row.some_unmoved)
                for row in audit.directions
                if row.scope == scope
            ),
        )
    lines += ["Largest moves:", ""]
    lines += _table(
        ("case", "caption", "predictor", "transition", "before", "after", "earlier saw later"),
        (
            (
                ref.case_id,
                _cell_text(ref.title),
                ref.predictor_id,
                ref.transition,
                _p(ref.before),
                _p(ref.after),
                "yes" if ref.earlier_saw_later else "no",
            )
            for ref in audit.largest_moves
        ),
    )
    if audit.repeats:
        lines += [
            "Repeat runs: where a predictor ran more than once on an event, every run's "
            + "forecast: what a second run on the same event returned. Retrieval can differ "
            + "between runs, so a spread is not sampling variation alone.",
            "",
        ]
        lines += _table(
            ("case", "event", "predictor", "runs", "spread"),
            (
                (
                    ref.case_id,
                    ref.event_id,
                    ref.predictor_id,
                    ", ".join(
                        f"{run_id} {label or 'unstamped'} {probability:.2f}"
                        for run_id, (label, probability) in ref.runs.items()
                    ),
                    _p(ref.spread),
                )
                for ref in audit.repeats
            ),
        )
    lines += ["## 4. Disagreement", "", "Spread is the highest forecast minus the lowest.", ""]
    lines += _table(
        (
            "moment",
            "events",
            "mean spread",
            "spread ≥ 0.20",
            "opposite sides of 0.5",
            "labels split on disturbed",
        ),
        (
            (
                row.moment,
                row.events,
                _p(row.mean_spread),
                row.spread_at_least_20,
                row.opposite_sides,
                row.label_split,
            )
            for row in audit.disagreement
        ),
    )
    lines += ["Watch list, furthest apart first:", ""]
    lines += _table(
        ("case", "event", "caption", "spread", "forecasts"),
        (
            (
                event.case_id,
                event.event_id,
                _cell_text(event.title),
                _p(event.spread),
                _forecasts(event),
            )
            for event in audit.watch_list
        ),
    )
    lines += [
        "## 5. Tool use",
        "",
        "From each cell's `retrieval_log.json` and `tooling.json`. A result is legible where "
        + "the log carries how the call ended; the error counts are over legible calls only.",
        "",
    ]
    lines += _table(
        (
            "engine",
            "cells",
            "calls",
            "MCP calls",
            "MCP errors",
            "MCP throttled",
            "cells with a failed MCP call",
            "other errors",
            "cells with a web call",
            "web calls",
            "web calls naming no address",
            "cells fetching a filing",
            "filing fetches",
        ),
        (
            (
                row.engine,
                row.cells,
                row.calls,
                row.mcp_calls,
                _share(row.mcp_errors, row.mcp_legible),
                _share(row.mcp_throttled, row.mcp_legible),
                row.cells_with_mcp_error,
                _share(row.other_errors, row.other_legible),
                row.cells_with_web_call,
                row.web_calls,
                row.web_calls_without_address,
                row.cells_self_provisioned,
                row.self_provisioned_fetches,
            )
            for row in audit.engines
        ),
    )
    lines += [
        "Self-report against the log. A cell reports `used_corpus_query`; the log shows "
        + "whether any call's query names `fedcourts query` or `fedcourts open-events` (a "
        + "mention, not proof the command ran).",
        "",
    ]
    lines += _table(
        (
            "engine",
            "tooling reports",
            "reported corpus query",
            "logged a priors command",
            "reported, none logged",
            "logged, not reported",
            "reported base rates",
            "gaps named",
        ),
        (
            (
                row.engine,
                row.tooling_reports,
                row.reported_corpus_query,
                row.logged_priors_command,
                row.reported_without_logged,
                row.logged_without_reported,
                row.reported_base_rates,
                row.reported_gaps,
            )
            for row in audit.engines
        ),
    )
    lines += ["Words following `fedcourts` in a call's query (not all are subcommands):", ""]
    lines += _table(
        ("engine", "command", "calls", "cells"),
        ((row.engine, row.tool, row.calls, row.cells) for row in audit.commands),
    )
    lines += ["Tools called:", ""]
    lines += _table(
        ("engine", "kind", "tool", "calls", "cells"),
        ((row.engine, row.kind, row.tool, row.calls, row.cells) for row in audit.tools),
    )
    names = [name for name, _pattern in INPUTS]
    for title, rows in (
        ("Inputs named in a call, per predictor and moment (a floor):", audit.inputs_by_cell),
        ("The same, per process label:", audit.inputs_by_process),
    ):
        lines += [title, ""]
        lines += _table(
            ("group", "cells", *names),
            ((row.group, row.cells, *(row.named[name] for name in names)) for row in rows),
        )
    lines += [
        "Outside documents named in a call (file writes excepted), distinct per cell. An "
        + "engine whose web tool logs a prompt or a search phrase has no address to count: "
        + "read this beside the web calls naming no address, above.",
        "",
    ]
    lines += _table(
        ("engine", "kind", "URLs", "cells"),
        ((row.engine, row.kind, row.urls, row.cells) for row in audit.urls),
    )
    lines += ["## 6. Flags", ""]
    tally = Counter((row.predictor_id, row.category, row.severity) for row in audit.flags)
    lines += _table(
        ("predictor", "category", "severity", "flags"),
        ((*key, count) for key, count in sorted(tally.items())),
    )
    lines += _table(
        ("case", "event", "predictor", "process", "category", "severity", "tracked", "message"),
        (
            (
                row.case_id,
                row.event_id,
                row.predictor_id,
                row.process_label or "unstamped",
                row.category,
                row.severity,
                f"#{row.issue}" if row.issue is not None else "",
                _cell_text(row.message),
            )
            for row in sorted(
                audit.flags,
                key=lambda row: (row.category, row.case_id, row.event_id, row.predictor_id),
            )
        ),
    )
    return "\n".join(lines).rstrip() + "\n"
