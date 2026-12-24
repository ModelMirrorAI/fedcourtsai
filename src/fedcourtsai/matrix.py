"""Builds the GitHub Actions ``strategy.matrix`` for the agent fan-out.

``run-predict`` runs every enabled predictor against every open event; this is
the cartesian product the matrix needs. ``run-evaluate`` runs every enabled
evaluator against every resolved event **that holds a committed prediction and
that the evaluator has not already graded** (each evaluator scores all predictors
for that event internally, so predictors are not part of the matrix dimension; a
predictionless event mints no cells, and neither does an already-graded one —
that second gate is what keeps a re-queue from spending tokens on gradings the
ledger already holds).

A named case list can carry **many** cases: the body holds either one
``{court, docket, events}`` object or a JSON array of them. ``parse_cases``
normalizes both forms into ``CaseRequest`` entries, and the matrix is the product
of the registry x every requested case x that case's events (narrowed per case
by an optional ``predictors`` filter — the engine-backfill path). The
``strategy.max-parallel`` cap in the workflow then throttles the whole fan-out,
and resolved events are still skipped because the caller resolves each case's
default event list (open case-baseline events for predict, resolved events for
evaluate).

Both fan-outs are laid out **case-major**: a case's cells sit together, in the
order the cases were requested, and within each (case, event) the engines come
in a per-run keyed shuffle (:func:`fanout_order`). GitHub starts ``include``
entries in list order, so this is what spreads every engine across the run's
start window rather than queueing one engine's cells behind another's.

Keeping this in the library (rather than inline YAML/JS) makes the routing
testable and keeps the registry the single source of truth for which agents
exist — the same place the future hypothesis-generation harness will add new
predictors.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime, timedelta
from enum import StrEnum
from pathlib import Path
from typing import Any, Protocol

from .collect import parse_cell_artifact_name, parse_run_branch
from .finalize import FinalizeRole
from .ids import case_id, parse_run_id
from .paths import CasePaths
from .pipeline.moments import declares
from .prediction_slices import Population, routing_population
from .pricing import DEFAULT_MODELS
from .registry import enabled_evaluators, enabled_predictors
from .schemas import Judgment, Outcome, PredictorConfig, Stage
from .store import predictor_holds_no_counted_prediction
from .supremecourt import is_live_docket_id
from .voids import is_voided

_JSON_BLOCK = re.compile(r"```json\s*(.+?)\s*```", re.S)


@dataclass(frozen=True)
class CaseRequest:
    """One case to fan out over: a court/docket and the events to target.

    ``events`` may be empty, meaning "resolve the case's default events" — open
    case-baseline events for predict, resolved events for evaluate. The CLI does that
    data-directory lookup; the matrix builders take fully-resolved entries.

    ``predictors`` narrows the predict fan-out to the named registry ids —
    the backfill path when one engine's cells failed (quota, outage) while the
    others delivered: it keeps a backfill body targeted at just the affected
    engines. The ledger-based per-predictor already-predicted skip in
    :func:`predict_matrix` (its ``data_root`` gate) independently drops any
    healthy engine that already landed, so this filter is the explicit form of
    the same intent, not the thing that prevents a double-commit. Empty means
    every enabled predictor; evaluate ignores it (an evaluator scores every
    committed prediction for its event).

    ``reopen_events`` is, as the predict backlog deriver builds it, a subset of
    ``events``: those admitted on the pre-freeze re-predict ground — still-forward events at a
    still-open moment whose committed cohort is de-counted
    (:func:`fedcourtsai.pipeline.pull.derive_predict_backlog`). A later
    narrowing of ``events`` does not prune it, so the containment is the
    deriver's guarantee rather than a standing invariant of the class; nothing
    depends on it, because the field is only ever consulted for an event
    :func:`predict_matrix` is already iterating. Listing one
    lifts :func:`predict_matrix`'s already-predicted skip for it — and only for
    the predictors that hold no counted cell on it, which the matrix decides
    for itself from the ledger, so a partly-counted cohort re-mints only the
    de-counted half. Empty for evaluate and for a case list parsed from a trigger
    body: the corpus-side half of the rule (is the event still forward, is its
    moment still open) is not answerable from a body, so a hand-replayed case
    list re-derives nothing and a deliberate re-predict stays
    ``skip_predicted=False``.
    """

    court: str
    docket: int
    events: tuple[str, ...] = ()
    predictors: tuple[str, ...] = ()
    reopen_events: tuple[str, ...] = ()


def parse_cases(body: str) -> list[CaseRequest]:
    """Parse the ```json fenced block of a case-list body into case requests.

    Accepts either a single ``{court, docket, events}`` object (single-case,
    back-compat) or a JSON array of such objects (batch). ``events`` is optional
    per entry; an absent or empty list means "resolve this case's default
    events". ``predictors`` is optional per entry and narrows the predict
    fan-out to the named registry ids (see :class:`CaseRequest`). Raises
    ``ValueError`` if no block is present or an entry is missing
    ``court``/``docket``.
    """
    match = _JSON_BLOCK.search(body)
    if not match:
        raise ValueError("No ```json {court,docket,events} block found in the body.")
    data = json.loads(match.group(1))
    entries = data if isinstance(data, list) else [data]
    cases: list[CaseRequest] = []
    for entry in entries:
        if not isinstance(entry, dict) or "court" not in entry or "docket" not in entry:
            raise ValueError(f"Each case needs 'court' and 'docket'; got {entry!r}.")
        cases.append(
            CaseRequest(
                court=str(entry["court"]),
                docket=int(entry["docket"]),
                events=tuple(entry.get("events") or ()),
                predictors=tuple(str(p) for p in entry.get("predictors") or ()),
            )
        )
    return cases


def reopened_for(data_root: Path, case: CaseRequest, event_id: str, predictor_id: str) -> bool:
    """Whether this cell is a pre-freeze re-predict the already-predicted skip must let through.

    Both halves have to hold, and they come from different places on purpose.
    The **event** half is the deriver's: only an event it listed in
    ``reopen_events`` is reopenable at all, because whether the event is still
    forward and its moment still open are corpus questions the matrix cannot
    answer. The **predictor** half is the ledger's, and the matrix answers it
    itself (:func:`fedcourtsai.store.predictor_holds_no_counted_prediction`)
    rather than taking a per-engine list from the deriver — so a blessed cell
    committed between the derivation and the fan-out drops its engine from the
    re-predict rather than buying a second blessed forecast of the same moment.
    """
    return event_id in case.reopen_events and predictor_holds_no_counted_prediction(
        data_root, case.court, case.docket, event_id, predictor_id
    )


class _Actor(Protocol):
    """A registry entry the fan-out orders: anything carrying a stable ``id``."""

    @property
    def id(self) -> str: ...


#: Domain separation for the fan-out key. The blinding shuffle
#: (:func:`fedcourtsai.blinding.assign_aliases`) hashes the same run, case and
#: event joined with each predictor id, so without a distinct prefix a predict
#: fan-out's engine order would be byte-for-byte the alias order those
#: predictors get under the same arguments — two orders that must not be one.
_FANOUT_KEY_DOMAIN = "fanout-order"


def fanout_order[A: _Actor](
    actors: Sequence[A], *, run_id: str, case: str, event_id: str
) -> list[A]:
    """The engine order one ``(run, case, event)`` group of cells is dispatched in.

    GitHub dispatches a matrix's ``include`` entries in list order under the
    workflow's ``max-parallel`` throttle, so an engine's place in the list is
    when its cell starts — and with it how much of the shared retrieval quota is
    left and how fresh the docket is when it forecasts or grades. A fixed order
    would hand one engine the first slot and another the last in every case of
    every run. Instead each group's order is a keyed shuffle: actors sort by
    ``sha256(domain, run_id, case, event_id, actor_id)``, the same keyed-sort
    pattern as :func:`fedcourtsai.blinding.assign_aliases`, so every permutation
    is equally likely and no engine is systematically first, last, or ahead of
    another.

    Deterministic, so the same inputs give the same order: a re-plan under the
    same ``run_id`` (the run's report step, a dry-run plan given that id)
    reproduces the fan-out exactly. A different run reorders, which is the
    point. Order is all this decides — the set of cells is the caller's.
    """
    seed = "\x00".join((_FANOUT_KEY_DOMAIN, run_id, case, event_id))

    def key(actor: _Actor) -> tuple[str, str]:
        digest = hashlib.sha256(f"{seed}\x00{actor.id}".encode()).hexdigest()
        return (digest, actor.id)

    return sorted(actors, key=key)


def predict_matrix(
    predictors_path: Path,
    cases: list[CaseRequest],
    run_id: str,
    data_root: Path | None = None,
    *,
    skip_predicted: bool = True,
    slices: Mapping[str, Population] | None = None,
) -> dict[str, list[dict[str, Any]]]:
    """Build the predictor x case x event matrix, dropping cells already predicted.

    With ``data_root`` a deterministic per-predictor gate runs before any agent
    cell is minted, so it costs no model spend: a ``(predictor, event)`` cell
    whose predictor already committed a prediction for that event is skipped
    (:func:`event_has_predictions` with ``predictor_id``). This is the predict
    mirror of :func:`evaluate_matrix`'s already-evaluated gate — what makes a
    *sequential* re-queue idempotent at the cell grain: a run where two of three
    engines landed and one quota-failed re-mints only the missing engine, rather
    than the whole registry re-committing the healthy engines' predictions. It is
    a plan-time read of the checked-out ledger, not a lock — two runs planned
    before either's PR merges both see an unpredicted event and both mint.

    ``data_root=None`` skips the gate entirely (offline callers, and back-compat
    with a caller that assembles its own ledger). ``skip_predicted=False`` keeps
    the gate off for a deliberate re-predict — a prompt change where the point
    *is* to predict an already-predicted event again — so that never requires
    deleting committed artifacts to get a cell minted. The explicit
    ``CaseRequest.predictors`` narrowing is orthogonal: it names *which* engines a
    backfill body targets, while this gate independently drops any of them that
    already landed.

    ``CaseRequest.reopen_events`` is the gate's one standing exception, and it
    is narrower than ``skip_predicted=False`` in both directions: it lifts the
    skip for the named events only, and within them only for the predictors
    whose every committed cell is de-counted
    (:func:`reopened_for`). That is the fan-out half of the backlog deriver's
    pre-freeze re-predict rule — the deriver decides *which events* are still
    forward at a still-open moment, this decides *which engines* on them are
    owed a blessed cell. A predictor already holding one is skipped here as
    before.

    A case's cells go to the predictors of its own population and to no
    other's (:func:`.prediction_slices.routing_population` over ``slices``, the
    enabled prediction slices): a slice's docket to the slice's predictors,
    every other docket to the Court's.

    The list is case-major — case, then event, then the predictors in
    :func:`fanout_order` for that ``(run_id, case, event)`` — so the order cells
    start in favours no engine. The gates above decide which cells exist; the
    order decides nothing about that set.
    """
    fleet = enabled_predictors(predictors_path)

    def owed(case: CaseRequest) -> list[PredictorConfig]:
        population = routing_population(case_id(case.court, case.docket), slices)
        return [p for p in fleet if p.population == population]

    for case in cases:
        # Fail loud: a typo'd or disabled id, or one of another population,
        # silently skipping cells would make a backfill run look complete while
        # delivering nothing for that engine.
        enabled_ids = {p.id for p in owed(case)}
        unknown = [pid for pid in case.predictors if pid not in enabled_ids]
        if unknown:
            raise ValueError(
                f"{case.court}/{case.docket}: predictors {unknown} are not enabled "
                f"registry ids (enabled: {sorted(enabled_ids)})."
            )
    include: list[dict[str, Any]] = []
    for case in cases:
        cid = case_id(case.court, case.docket)
        predictors = owed(case)
        for event_id in case.events:
            for predictor in fanout_order(predictors, run_id=run_id, case=cid, event_id=event_id):
                if case.predictors and predictor.id not in case.predictors:
                    continue
                if (
                    data_root is not None
                    and skip_predicted
                    and event_has_predictions(
                        data_root, case.court, case.docket, event_id, predictor_id=predictor.id
                    )
                    and not reopened_for(data_root, case, event_id, predictor.id)
                ):
                    continue
                include.append(
                    {
                        "predictor_id": predictor.id,
                        "engine": predictor.engine,
                        # Resolved, never empty: the registry override wins, else the
                        # engine's predict/evaluate default. The workflow passes this
                        # to the engine step, so the recorded model is what ran.
                        "model": predictor.model or DEFAULT_MODELS[predictor.engine],
                        "prompt": predictor.prompt,
                        "court": case.court,
                        "docket": case.docket,
                        "event_id": event_id,
                        "run_id": run_id,
                    }
                )
    return {"include": include}


@dataclass(frozen=True)
class CappedMatrix:
    """A predict matrix after the salience-independent volume cap, and what it deferred.

    ``include`` is the kept fan-out (never more than the cap). ``dropped_cells``
    and ``dropped_cases`` name the overflow the cap held back — those cases stay
    in the corpus predict queue and re-queue on a later cycle, so the numbers
    report a **deferral, never a deletion**. Both are ``0`` / empty when the
    matrix fit under the cap and passed through unchanged.
    """

    include: list[dict[str, Any]]
    dropped_cells: int
    dropped_cases: tuple[str, ...]


def cap_predict_cells(matrix: dict[str, list[dict[str, Any]]], max_cells: int) -> CappedMatrix:
    """Hold the predict fan-out under ``max_cells`` by deferring whole overflow cases.

    The salience-INDEPENDENT volume backstop (see
    :class:`fedcourtsai.config.PredictConfig`). It runs on the fully-built,
    scope-filtered matrix, so it holds even when selection queued far more than a
    fundable run — the failure mode a past cost breach hit — bounding both
    GitHub's 256-job matrix ceiling (a wider matrix is rejected outright, losing
    the whole run) and the run's worst-case model spend. Cases are admitted
    **whole** (every predictor x event cell for a case, or none) in ascending
    ``case_id`` order, keeping the prefix that fits; the rest are deferred.

    Two properties drive the shape:

    * **Whole cases, never a split.** predict now *has* a per-predictor
      already-predicted skip (:func:`predict_matrix`'s ``data_root`` gate over
      :func:`event_has_predictions`), so a half-admitted case whose remaining
      engines re-queued next cycle would re-mint only the missing engines — not
      re-commit the ones that landed. Admitting cases whole is therefore a
      determinism / simplicity choice now, not a double-commit necessity: it
      keeps a deferred case a single clean re-queue unit rather than tracking
      partial admission per engine.
    * **Deterministic and salience-independent.** The trigger body carries only
      ``{court, docket, events}`` — no salience score, and its order is the live
      cycle's processing order, not a priority ranking. Ascending ``case_id`` is
      a stable order that yields the same kept subset for the same input however
      (or whether) selection ordered it — the point of a backstop that must hold
      when selection is exactly what failed. When a salience score reaches the
      trigger body it can key this order instead. ``case_id`` is
      ``court/docket`` and the sort is **lexical over that string** (docket is
      not zero-padded), so it is numeric-ascending only within a uniform docket
      digit width — fine and deterministic for one Term's SCOTUS dockets, but a
      future mixed-width caller must not read it as numeric order.

    Under the cap the matrix passes through unchanged (original cell order, no
    reordering). Over it, the kept cells keep their original order — only the
    deferred cases' cells are removed. A single case whose own cells exceed the
    whole cap is deferred like any other (it would overflow the matrix ceiling on
    its own); this is unreachable for cert petitions, which carry one or two open
    events, i.e. three or six cells.
    """
    include = matrix["include"]
    if len(include) <= max_cells:
        return CappedMatrix(include, 0, ())
    # Tally each case's cell count from the cells themselves rather than from
    # list adjacency, so admission depends only on the set of cells and never on
    # the fan-out order; then admit whole cases in a stable order.
    per_case: dict[str, int] = {}
    for cell in include:
        cid = case_id(str(cell["court"]), int(cell["docket"]))
        per_case[cid] = per_case.get(cid, 0) + 1
    kept_cases: set[str] = set()
    running = 0
    for cid in sorted(per_case):
        # Prefix semantics: stop at the first case that would cross the cap
        # rather than skipping ahead to pack a smaller later one, so the kept set
        # is the ascending-case_id prefix that fits (with the uniform per-case
        # cell counts of a cert fan-out, prefix and best-pack coincide anyway).
        if running + per_case[cid] > max_cells:
            break
        running += per_case[cid]
        kept_cases.add(cid)
    kept = [
        cell for cell in include if case_id(str(cell["court"]), int(cell["docket"])) in kept_cases
    ]
    dropped_cases = tuple(cid for cid in sorted(per_case) if cid not in kept_cases)
    return CappedMatrix(kept, len(include) - len(kept), dropped_cases)


_CellKey = tuple[str, str, int, str]


def _cell_key(predictor_id: str, court: str, docket: int, event_id: str) -> _CellKey:
    """The one spelling of the guard's match key.

    Both sides of the match — the census's stranded cells and the matrix's
    entries — build it here. Spelled twice, the two would type-check while
    transposed, and a transposed key silently disarms the guard rather than
    failing anything.
    """
    return (predictor_id, court, docket, event_id)


class StrandedReason(StrEnum):
    """Why one run's cell output is not in committed state yet.

    Four ways a run can spend its tokens and leave the ledger this round reads
    untouched, all of them invisible to the already-predicted gate, which reads
    the round's own checkout:

    * ``UNCOLLECTED`` — `collect` did not conclude success, so the output is
      still sitting in the cell artifacts. Rerunning `collect` recovers it.
    * ``UNMERGED_COLLECT_PR`` — `collect` succeeded and opened its PR, which has
      not merged (auto-merge waiting on checks, or a draft). The output exists,
      on a branch; merging it is what lands it.
    * ``WITHHELD_COLLECT`` — `collect` concluded success having pushed no branch
      at all, which is what the secret scan's withhold looks like from outside.
      The output exists only as cell artifacts, and only a hand salvage recovers
      it, so this one names a doctrine rather than a command.
    * ``MERGED_AFTER_CHECKOUT`` — `collect` succeeded and its PR merged, but the
      merge is not in the commit this round checked out. A run reads the commit
      it was **created** at, so one that queued behind another round starts
      after that round's PR merged and still cannot see its predictions. Nothing
      is left to land: the ledger on `main` has them, and the next round, created
      after the merge, reads them.

    The distinction is not cosmetic: the four carry different remedies, and the
    guard's whole value at the hold is telling a maintainer which one to reach
    for.
    """

    UNCOLLECTED = "uncollected"
    UNMERGED_COLLECT_PR = "unmerged_collect_pr"
    WITHHELD_COLLECT = "withheld_collect"
    MERGED_AFTER_CHECKOUT = "merged_after_checkout"


@dataclass(frozen=True)
class StrandedCell:
    """One predict cell whose output has not reached committed state.

    ``run_db_id`` is the GitHub run's database id — the handle
    ``gh run rerun <id> --failed`` takes, and the one the recovery note names.
    The cell's *pipeline* run id (the plan-time UTC stamp) is deliberately
    absent: the cell artifact name does not encode it
    (:func:`fedcourtsai.collect.cell_artifact_name`) and the runs API does not
    know it, so naming one would mean inventing it. ``collect_pr`` carries the
    unmerged PR's number where there is one, which is the whole remedy in that
    case — nothing to rerun, something to merge.
    """

    run_db_id: int
    predictor_id: str
    court: str
    docket: int
    event_id: str
    reason: StrandedReason = StrandedReason.UNCOLLECTED
    collect_pr: int | None = None

    @property
    def key(self) -> _CellKey:
        """The (predictor, case, event) grain the matrix is deduped at."""
        return _cell_key(self.predictor_id, self.court, self.docket, self.event_id)


@dataclass(frozen=True)
class CensusRun:
    """One candidate run in the census, as the runs API describes it.

    The window is the run's own — the pipeline run id is minted *inside* the
    run, by its `plan` job, so a collect branch's stamp necessarily falls
    between these two. That containment is what lets the guard join a run to
    its collect PR without downloading an artifact: nothing else the runs API
    or the artifacts API returns carries the pipeline run id.

    ``started_at`` is the run's **creation**, not the latest attempt's start.
    The distinction is the difference between working and misfiring on this
    guard's own remedy: a re-run resets the start, and rerunning `collect` is
    what recovers an uncollected run, so a window opening at the latest start
    would begin *after* the first attempt's `plan` job minted the run id — and
    the recovered run would read as having pushed no branch at all.

    ``updated_at`` is the run's last update where the listing shows the run as
    completed, and the time of the listing otherwise: a run that ended seconds
    before the census can still read as unfinished there, and its window must
    not close before its own stamp.

    Either bound may be ``None`` when the census could not supply it, which
    disarms the join for that run — fail open, the direction every degraded
    reading in this guard takes.
    """

    run_db_id: int
    collect_succeeded: bool
    started_at: datetime | None
    updated_at: datetime | None


@dataclass(frozen=True)
class StrandedCensus:
    """The parsed stranded-artifact census, plus the records it could not read.

    ``unparsed`` holds each unreadable record — a malformed one, or a name that
    does not split into (predictor, court, docket, event) — and is never
    silently discarded: the caller reports them and moves on, because a guessed
    reading would withhold the wrong cell, a worse failure than the re-spend the
    guard exists to prevent.

    ``cells`` is every cell artifact the census listed, *before* the collected/
    stranded verdict: a run whose `collect` succeeded is in here too, because
    whether its output actually landed is a question about its collect PR, which
    :func:`classify_stranded_cells` answers.
    """

    cells: tuple[StrandedCell, ...]
    unparsed: tuple[str, ...]
    runs: tuple[CensusRun, ...]


@dataclass(frozen=True)
class CollectPr:
    """One collect PR to `main`, as the pulls API describes it.

    ``minted_at`` is the pipeline run id parsed out of the head ref
    (:func:`fedcourtsai.collect.parse_run_branch`), which is the only handle a
    PR carries back to the run that opened it. ``head_repo`` is the repository
    the head branch lives in: the listing includes fork PRs, whose head ref is
    the fork's own branch name, so the ref is only this lane's word for a run
    when the head is this repository's.

    ``merged`` does not release a run on its own — :func:`_run_verdict` asks
    whether any match is still *open*, because a PR closed unmerged is an
    abandoned collect that should release its run rather than hold it — and
    with ``in_checkout`` it decides whether a settled run is visible to this
    round.

    ``in_checkout`` says whether a merged PR's merge commit is in the commit
    this round checked out: ``False`` when the census established that it is
    not, ``None`` when it did not ask or could not tell. Only an established
    ``False`` withholds, so an unreadable answer releases the run as every
    degraded reading here does.
    """

    number: int
    head_ref: str
    head_repo: str
    run_id: str
    minted_at: datetime
    is_open: bool
    merged: bool
    in_checkout: bool | None = None


@dataclass(frozen=True)
class CollectPrCensus:
    """The parsed collect-PR census, plus the records it could not read."""

    prs: tuple[CollectPr, ...]
    unparsed: tuple[str, ...]


@dataclass(frozen=True)
class GuardedMatrix:
    """A predict matrix after the stranded-run guard, and what it withheld.

    ``withheld`` names the stranded cell behind each drop (its run included),
    so every withheld cell can be reported with its own recovery command.
    Empty when the census was empty or nothing matched, in which case
    ``include`` is the input list unchanged.
    """

    include: list[dict[str, Any]]
    withheld: tuple[StrandedCell, ...]


def _census_timestamp(value: object) -> datetime | None:
    """One ISO-8601 instant off the runs API, or ``None`` if it does not read.

    The API spells UTC with a trailing ``Z``, which ``fromisoformat`` accepts
    from 3.11 on; anything else disarms this run's collect-PR join rather than
    failing the census, because a misread window would match the wrong PR.
    """
    if not isinstance(value, str) or not value:
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else None


def read_stranded_census(path: Path) -> StrandedCensus:
    """Read the census of cell artifacts left behind by runs not yet collected.

    The file is a JSON list of one record per cell artifact, written by the plan
    job's census step from the runs and artifacts APIs::

        {"run_db_id": <int>, "artifact_name": <str>, "collect_succeeded": <bool>,
         "run_started_at": <iso8601>, "run_updated_at": <iso8601>}

    The three run-level fields repeat across a run's records, which is what
    keeps the file one flat list a `jq -s` assembles; they are folded back into
    one :class:`CensusRun` per run here. A record without them reads as an
    uncollected run with no window, which is the conservative reading: the cell
    is withheld and no PR match can release it.

    An absent or empty file is an empty census — the guard is simply off, which
    is what a degraded census step writes.

    Raises ``ValueError`` if the file is not a JSON list, leaving the caller to
    decide the direction: the CLI fails **open** there, because this guard
    prevents an expensive failure, not a dangerous one, and must never be the
    reason a legitimate run does not start.
    """
    if not path.exists():
        return StrandedCensus((), (), ())
    raw = path.read_text().strip()
    if not raw:
        return StrandedCensus((), (), ())
    records = json.loads(raw)
    if not isinstance(records, list):
        raise ValueError(f"{path}: expected a JSON list of census records, got {type(records)}.")
    cells: list[StrandedCell] = []
    unparsed: list[str] = []
    runs: dict[int, CensusRun] = {}
    for record in records:
        name = record.get("artifact_name") if isinstance(record, dict) else None
        if not isinstance(name, str):
            unparsed.append(repr(record))
            continue
        parsed = parse_cell_artifact_name(FinalizeRole.predict, name)
        if parsed is None:
            unparsed.append(name)
            continue
        try:
            run_db_id = int(record["run_db_id"])
        except (KeyError, TypeError, ValueError):
            unparsed.append(name)
            continue
        # First record per run wins, so a run described inconsistently across
        # its own artifacts is read once rather than half each way.
        runs.setdefault(
            run_db_id,
            CensusRun(
                run_db_id=run_db_id,
                collect_succeeded=record.get("collect_succeeded") is True,
                started_at=_census_timestamp(record.get("run_started_at")),
                updated_at=_census_timestamp(record.get("run_updated_at")),
            ),
        )
        cells.append(
            StrandedCell(
                run_db_id=run_db_id,
                predictor_id=parsed.actor,
                court=parsed.court,
                docket=parsed.docket,
                event_id=parsed.event_id,
            )
        )
    return StrandedCensus(tuple(cells), tuple(unparsed), tuple(runs.values()))


def _in_checkout(compare_status: object) -> bool | None:
    """Whether the round's checkout holds a merge commit, from the compare API.

    The status describes the checkout relative to the merge commit: ``ahead``
    or ``identical`` means the checkout contains it, ``behind`` or ``diverged``
    means it does not. Anything else — a comparison the census did not make or
    could not read, or a status this does not know — is ``None``, which never
    withholds.
    """
    if compare_status in ("ahead", "identical"):
        return True
    if compare_status in ("behind", "diverged"):
        return False
    return None


def read_collect_prs(path: Path, *, repo: str | None = None) -> CollectPrCensus | None:
    """Read the census of this lane's collect PRs to `main`.

    The file is a JSON list of ``{"number": <int>, "head_ref": <str>,
    "head_repo": <str>, "is_open": <bool>, "merged": <bool>, "compare_status":
    <str or null>}`` records, written by the plan job's census step from the
    pulls API. ``compare_status`` is the compare API's status for this round's
    checkout relative to a merged PR's merge commit, as it came, and
    :func:`_in_checkout` reads it. ``None`` — a file that is
    **absent or empty** — is the arm switched off: the census step deletes it
    rather than writing an empty list when it could not fetch, because an empty
    list is a claim (this lane has no collect PR in the window) that would read
    every collected run as having pushed no branch and withhold every cell it
    ever produced. The two must not be spelled the same.

    ``repo`` is this repository's ``owner/name``, and a record whose head lives
    anywhere else is rejected. That matters because the pulls listing includes
    **fork** PRs, whose ``head_ref`` is the fork's own branch name with no owner
    in it: on a public repository a branch named ``predict/run-<stamp>`` on
    anyone's fork would otherwise read as a run's open collect PR and withhold a
    legitimate round, which is the fail-*closed* direction this guard must never
    take. Pushing a branch to this repository needs write access, so the
    same-repo test is what makes a head ref this lane's own word. ``None``
    disables the test, for a caller outside Actions with no repository to name.

    Raises ``ValueError`` if the file is not a JSON list, which the CLI turns
    into the same arm-off reading, with a warning.
    """
    if not path.exists():
        return None
    raw = path.read_text().strip()
    if not raw:
        return None
    records = json.loads(raw)
    if not isinstance(records, list):
        raise ValueError(
            f"{path}: expected a JSON list of collect-PR records, got {type(records)}."
        )
    prs: list[CollectPr] = []
    unparsed: list[str] = []
    for record in records:
        head = record.get("head_ref") if isinstance(record, dict) else None
        if not isinstance(head, str):
            unparsed.append(repr(record))
            continue
        head_repo = record.get("head_repo")
        if not isinstance(head_repo, str) or (repo is not None and head_repo != repo):
            unparsed.append(head)
            continue
        run_id = parse_run_branch(FinalizeRole.predict, head)
        if run_id is None:
            unparsed.append(head)
            continue
        try:
            number = int(record["number"])
            minted_at = parse_run_id(run_id)
        except (KeyError, TypeError, ValueError):
            unparsed.append(head)
            continue
        prs.append(
            CollectPr(
                number=number,
                head_ref=head,
                head_repo=head_repo,
                run_id=run_id,
                minted_at=minted_at,
                is_open=record.get("is_open") is True,
                merged=record.get("merged") is True,
                in_checkout=_in_checkout(record.get("compare_status")),
            )
        )
    return CollectPrCensus(tuple(prs), tuple(unparsed))


def _run_verdict(
    run: CensusRun, collect_prs: Sequence[CollectPr] | None
) -> tuple[StrandedReason, int | None] | None:
    """Whether one candidate run's cells are stranded, and why — ``None`` if not.

    A run whose `collect` did not succeed is stranded outright: that is the
    original guard, and it needs no PR census.

    A run whose `collect` *did* succeed is judged by its collect PR, found by
    containment — the pipeline run id in the PR's head ref was minted by this
    run's own `plan` job, so it falls inside the run's window. Containment is
    sound rather than exact: a run that was queued while another ran has a
    window wide enough to contain the other's stamp too. Both directions of
    that ambiguity are resolved the safe way — an extra match that merged into
    this checkout releases the run (fail open, as the guard does everywhere),
    one merged outside it withholds until a round reads a commit that holds it,
    an extra match still open withholds cells for at most the census window,
    and a run the census could not describe is released untouched.

    The four outcomes for a collected run:

    * **an open PR matches** — the output is on a branch; withhold and name it,
      so the plan reads as waiting on a merge rather than as drained.
    * **no PR matches at all** — `collect` succeeded having pushed nothing,
      which is what a secret-scan withhold looks like from outside. Withhold and
      let the report name the salvage doctrine.
    * **a match merged, and the merge is not in this round's checkout** — the
      predictions are on `main` and this round reads a commit from before they
      landed, which is what a round that queued behind that run does. Withhold
      and name the PR; the next round reads a newer commit and releases it.
    * **every match is settled and visible** — merged into this checkout (or
      merged with the comparison unanswered), or closed unmerged (abandoned, so
      re-minting *is* the recovery). Released.
    """
    if not run.collect_succeeded:
        return (StrandedReason.UNCOLLECTED, None)
    if collect_prs is None or run.started_at is None or run.updated_at is None:
        return None
    matches = [pr for pr in collect_prs if run.started_at <= pr.minted_at <= run.updated_at]
    open_matches = [pr for pr in matches if pr.is_open]
    if open_matches:
        return (StrandedReason.UNMERGED_COLLECT_PR, min(pr.number for pr in open_matches))
    if not matches:
        return (StrandedReason.WITHHELD_COLLECT, None)
    unseen = [pr for pr in matches if pr.merged and pr.in_checkout is False]
    if unseen:
        return (StrandedReason.MERGED_AFTER_CHECKOUT, min(pr.number for pr in unseen))
    return None


def classify_stranded_cells(
    census: StrandedCensus, collect_prs: Sequence[CollectPr] | None
) -> tuple[StrandedCell, ...]:
    """The census's cells narrowed to the ones whose run has not landed.

    The already-predicted gate reads committed state as the round checked it
    out, so every run between "cells spent their tokens" and "the collect PR's
    merge is in this checkout" is invisible to it — whether `collect` failed,
    whether its PR is still open, whether it pushed no branch at all, or whether
    its PR merged after the checkout. This is the one place those four are told
    apart, and each surviving cell carries the reason and the PR number its
    report will name.

    ``collect_prs`` of ``None`` disarms the collected-run arm entirely, leaving
    the uncollected one: a plan that could not read the PR census guards what it
    always guarded and re-mints what it cannot check, which is the expensive
    failure rather than the dangerous one.
    """
    verdicts = {run.run_db_id: _run_verdict(run, collect_prs) for run in census.runs}
    stranded: list[StrandedCell] = []
    for cell in census.cells:
        verdict = verdicts.get(cell.run_db_id)
        if verdict is None:
            continue
        reason, pr_number = verdict
        stranded.append(replace(cell, reason=reason, collect_pr=pr_number))
    return tuple(stranded)


def drop_stranded_cells(
    matrix: dict[str, list[dict[str, Any]]], stranded: Sequence[StrandedCell]
) -> GuardedMatrix:
    """Withhold cells whose output has not reached the ledger yet.

    A predict cell spends its tokens *before* the run's single durability step,
    so a `collect` that fails after a full-width fan-out leaves every cell's
    output in an artifact and nothing in the ledger — and the ledger is what the
    already-predicted gate in :func:`predict_matrix` reads. The same blindness
    covers a `collect` that succeeded into a PR still waiting to merge, and one
    that pushed no branch at all. The next live cycle therefore re-derives the
    same unpredicted events and re-spends the whole run. This guard closes that
    loop at the one place the spend can still be withheld: the plan.

    The grain is (predictor, case, event), matching the artifact name, so a cell
    the stranded run left no artifact for still runs — an engine whose cells
    died before upload while the others delivered is re-minted exactly as it is
    today.

    Two properties are deliberate:

    * **Existence, not success.** A cell uploads its artifact whether or not it
      produced a prediction, and the guard keys on the artifact alone. A cell
      that spent tokens and produced nothing is therefore withheld too, because
      collecting the run is how anyone learns which of the two it was; once
      collect lands, an event with no committed prediction re-queues normally.
    * **Until the merge is in this round's checkout, not until collect
      succeeds.** A run leaves the guard when its collect PR has merged *and*
      the commit this round checked out contains that merge, which is when the
      ledger the already-predicted gate reads actually holds the predictions —
      :func:`classify_stranded_cells` decides that, and a run it cannot judge is
      released. The second half matters because the workflow's concurrency
      group starts a queued round the moment the round ahead of it ends, on the
      commit the queued round was created at.
    """
    if not stranded:
        return GuardedMatrix(matrix["include"], ())
    # One cell can sit in two unlanded runs, and the report names one of them.
    # Order by how cheap that run's remedy is rather than by recency: either run
    # recovers the cell, but "merge PR #N" is a click where "salvage by hand"
    # is an afternoon, and a note that named the expensive one while a one-click
    # one existed would be honest and still send a maintainer the wrong way.
    # Recency breaks ties, the census being written newest run first.
    remedy_cost = {
        StrandedReason.MERGED_AFTER_CHECKOUT: 0,
        StrandedReason.UNMERGED_COLLECT_PR: 1,
        StrandedReason.UNCOLLECTED: 2,
        StrandedReason.WITHHELD_COLLECT: 3,
    }
    by_key: dict[_CellKey, StrandedCell] = {}
    for stranded_cell in stranded:
        held = by_key.get(stranded_cell.key)
        if held is None or remedy_cost[stranded_cell.reason] < remedy_cost[held.reason]:
            by_key[stranded_cell.key] = stranded_cell
    include: list[dict[str, Any]] = []
    withheld: list[StrandedCell] = []
    for cell in matrix["include"]:
        key = _cell_key(
            str(cell["predictor_id"]),
            str(cell["court"]),
            int(cell["docket"]),
            str(cell["event_id"]),
        )
        match = by_key.get(key)
        if match is None:
            include.append(cell)
        else:
            withheld.append(match)
    return GuardedMatrix(include, tuple(withheld))


def event_has_predictions(
    data_root: Path,
    court: str,
    docket: int,
    event_id: str,
    *,
    predictor_id: str | None = None,
) -> bool:
    """Whether the git ledger holds a prediction for this event.

    The evaluate cost gate: an evaluator cell scores predictions against the
    outcome, so an event with none — typical for a petition the pipeline
    resolved without ever predicting (a frontier catch-up, a rotation sweep of
    a decided historical case) — has nothing for an agent to do, and every
    cell minted for it is pure model spend. Predictions are committed files,
    so the check is offline and exact at plan time.

    With ``predictor_id`` it asks about one engine, the mirror of
    :func:`event_has_evaluations`'s ``evaluator_id`` — the actionable grain for
    the predict re-queue: a predict run where two of three engines landed and one
    quota-failed should re-mint only the third. Committed predictions live at
    ``predictions/<predictor>/<run>/prediction.json``, so the glob is
    depth-anchored by that filename and cannot match the shallower per-run
    siblings (``predictions/<predictor>/<run>/usage.json`` and friends), the same
    shape :func:`event_has_evaluations` relies on. ``None`` (the default) keeps
    the original any-predictor semantics for existing callers.
    """
    predictions_root = CasePaths(data_root, court, docket).event(event_id).predictions_dir
    return any(predictions_root.glob(f"{predictor_id or '*'}/*/prediction.json"))


def predicted_case_ids(data_root: Path) -> frozenset[str]:
    """Every case id the git ledger holds at least one committed prediction for.

    The **candidate-admission** read for the live predict sweep's
    cohort-completion carve-out: a salience-deferred case whose event already
    carries a partial predictor cohort is admitted back into the sweep so the
    missing engines can be minted. Answering that at the case grain is what
    makes it one glob for the whole ledger rather than a per-row probe of every
    SCOTUS case in the corpus.

    Membership says only that a cohort exists *somewhere* on the case — never
    that any particular cell is owed, and never that a specific event may be
    queued. The sweep re-checks both: the per-``(predictor, event)`` owed test
    decides what is missing, and
    :func:`fedcourtsai.store.event_has_claimable_prediction` narrows a
    carve-out case to the events whose cohort a board would count. Membership
    here is deliberately the weaker, cheaper question — one glob against a
    per-row probe of every SCOTUS case in the corpus — so it must never be read
    as the bound.

    Committed predictions live at
    ``cases/<court>/<docket>/events/<event>/predictions/<predictor>/<run>/prediction.json``,
    so the glob is depth-anchored by that filename exactly as
    :func:`event_has_predictions` is, and cannot match the shallower per-run
    siblings (``usage.json`` and friends). An absent ``data_root`` — a fresh
    checkout, an offline caller — yields the empty set, which admits nothing.
    """
    cases_root = data_root / "cases"
    return frozenset(
        # `<court>/<docket>/events/<event>/predictions/<predictor>/<run>/prediction.json`
        # counted back from the file: parents[5] is the docket, parents[6] the court.
        case_id(path.parents[6].name, int(path.parents[5].name))
        for path in cases_root.glob("*/*/events/*/predictions/*/*/prediction.json")
    )


def merits_event_case_ids(data_root: Path) -> frozenset[str]:
    """Every case id the git ledger holds a committed **merits** event for.

    The ledger's answer to "is this case one the pipeline forecasts on the
    merits" — the priority key the opinion-enrichment walk orders on, since the
    opinion body a merits grading needs is only ever needed for a case whose
    merits event is already committed. Answering it at the case grain is what
    makes it one glob for the whole tree rather than a per-row probe of every
    granted row in the corpus.

    A merits event is recognized by
    :func:`fedcourtsai.pipeline.moments.declares`, not by a listed id, so a
    moment added to that table is admitted here without an edit — the table is
    the vocabulary, this is a walk over it.

    Committed events live at ``cases/<court>/<docket>/events/<event>/``, and the
    glob is anchored on ``event.yaml``: the definition is what makes a directory
    an event, so a bare directory holding only cell output is not one. The file
    is written by the mint seam that opens the moment
    (:func:`fedcourtsai.pipeline.outcome.persist_moment_events`) and by
    ``materialize-event`` at a cell's first touch — so membership is "the ledger
    holds this forecast", not "the corpus knows of the event". An absent
    ``data_root`` — a fresh checkout, an offline caller — yields the empty set,
    which prioritizes nothing. A malformed *docket* segment is fatal, as it is
    in :func:`predicted_case_ids`: that layout is written only through
    :class:`~fedcourtsai.paths.CasePaths`, so a non-numeric docket directory is
    a corrupted ledger rather than a stray.
    """
    cases_root = data_root / "cases"
    return frozenset(
        # `<court>/<docket>/events/<event>/event.yaml` — counted back from the
        # file: parents[0] is the event, parents[2] the docket, parents[3] the court.
        case_id(path.parents[3].name, int(path.parents[2].name))
        for path in cases_root.glob("*/*/events/*/event.yaml")
        if declares(path.parents[0].name, Stage.merits)
    )


def last_predicted_dates(data_root: Path) -> dict[str, date]:
    """Per case, the UTC date of the newest run that committed a prediction for it.

    The **ledger's own answer to "when was this case last minted for
    prediction"**, for the callers that cannot get it from
    ``predict_queued_at``. That column is a corpus write, so only the writer
    jobs set it; a case minted by a schedule-driven backlog derivation carries
    no stamp however many predictions it lands, and anything keyed on the stamp
    alone reads such a case as never predicted. The committed run directory is
    the fact that survives both lanes: it exists exactly when a prediction was
    landed, whoever derived the cell.

    The date comes from the run-id directory name, which is a UTC timestamp
    (:func:`fedcourtsai.ids.run_id`), so a run whose id is not in that form is
    skipped rather than crashing the read — an unparseable directory is a
    stray, and a caller comparing dates must not be taken down by one.

    Same glob and same anchoring as :func:`predicted_case_ids`, one ledger walk
    for the whole tree, so a caller wanting both the membership and the date
    should take this and read its keys. An absent ``data_root`` yields an empty
    mapping, which dates nothing. A malformed *docket* segment is still fatal
    in both functions, deliberately: that layout is written only through
    :class:`~fedcourtsai.paths.CasePaths`, so a non-numeric docket directory is
    a corrupted ledger rather than a stray, and the two must fail together.
    """
    latest: dict[str, date] = {}
    cases_root = data_root / "cases"
    for path in cases_root.glob("*/*/events/*/predictions/*/*/prediction.json"):
        try:
            minted = parse_run_id(path.parents[0].name).date()
        except ValueError:
            continue
        case = case_id(path.parents[6].name, int(path.parents[5].name))
        current = latest.get(case)
        if current is None or minted > current:
            latest[case] = minted
    return latest


def event_has_evaluations(
    data_root: Path,
    court: str,
    docket: int,
    event_id: str,
    *,
    evaluator_id: str | None = None,
) -> bool:
    """Whether the git ledger already holds an evaluation for this event.

    The idempotency gate, and the mirror of :func:`event_has_predictions`. With
    ``evaluator_id`` it asks about one judge, which is the actionable grain: an
    evaluate cell scores *every* predictor for its event in one run, so a run
    where two of three judges landed should re-mint only the third.

    Committed evaluations live at
    ``evaluations/<evaluator>/<predictor>/<run>/evaluation.json``. The glob is
    depth-anchored by that filename, so it cannot match the per-run siblings one
    level shallower (``evaluations/<evaluator>/<run>/usage.json`` and friends) —
    the same shape :func:`fedcourtsai.finalize.agent_produced_output` relies on.

    **Accepted limitation: this asks "has this judge graded this event", not
    "has it graded every prediction for this event".** The ledger is keyed by
    (evaluator, predictor, event) but a cell is only (evaluator, event) — the
    prompt has it score *every* predictor in one pass, with no partial mode. So
    a prediction that lands *after* a judge graded the event (the engine-backfill
    path in :class:`CaseRequest`) is never scored by that judge.

    Gating per predictor instead would re-mint the cell to pick up the late
    prediction, re-grading every prediction the judge already scored. That
    costs tokens rather than accuracy: the scoring surfaces count one grading
    per (case, event, predictor, evaluator), newest by harness clock
    (:func:`fedcourtsai.integrity.latest_evaluation_runs`), so a re-grade
    supersedes rather than double-counts. What the coarse grain buys is the
    spend, and what it costs is a coverage gap that falls *differentially* — an
    engine whose cells backfill late accumulates fewer scored events than one
    that ran on time. The leaderboard publishes the relative half of that gap
    (each entry's ``events_scored`` against its population's union, warned on
    at build time), leaving the absolute half — a prediction with no evaluation
    at all — to a ledger scan. So moving to the per-predictor grain is a
    decision about run cost, taken on its own.
    """
    root = CasePaths(data_root, court, docket).event(event_id).base / "evaluations"
    return any(root.glob(f"{evaluator_id or '*'}/*/*/evaluation.json"))


#: An evaluate cell's identity: evaluator, court, docket, event.
EvaluateCellKey = tuple[str, str, int, str]

# A committed grading's path from the repository root, as `git diff
# --name-only` prints it. Depth-anchored by the filename, as
# :func:`event_has_evaluations`'s glob is, so a per-run sibling one level
# shallower cannot match.
_GRADING_PATH = re.compile(
    r"data/cases/(?P<court>[^/]+)/(?P<docket>[0-9]{1,18})/events/(?P<event>[^/]+)"
    r"/evaluations/(?P<evaluator>[^/]+)/[^/]+/[^/]+/evaluation\.json"
)


def read_gradings_on_main(path: Path) -> frozenset[EvaluateCellKey] | None:
    """The cells `main` holds a grading for that this round's checkout lacks.

    A run checks out the commit it was **created** at, and run-evaluate's
    serializing group starts a queued round the moment the round ahead of it
    ends — after that round's collect PR merged, on a checkout from before it
    did. :func:`event_has_evaluations` reads the checkout, so every grading that
    round landed is invisible to it. The plan job therefore lists the files
    `main` holds and the checkout does not, one repository-relative path a
    line, and this narrows that listing to the committed gradings and names
    each one's cell.

    Only paths are read, never a file's contents, so the listing answers
    whatever shape the newer ledger's records have. ``None`` — an absent or
    unreadable file — is the guard switched off: the plan job writes none when
    it could not compare the two commits, and a round nobody could check is
    planned exactly as an unchecked one is. A file that is present and
    lists no grading is the claim that `main` gained none, which withholds
    nothing. A line that is not a committed grading's path is skipped, since
    the listing carries every file `main` added.
    """
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    cells: set[EvaluateCellKey] = set()
    for line in text.splitlines():
        match = _GRADING_PATH.fullmatch(line.strip())
        if match is not None:
            cells.add((match["evaluator"], match["court"], int(match["docket"]), match["event"]))
    return frozenset(cells)


def cell_failure_count(
    data_root: Path,
    court: str,
    docket: int,
    event_id: str,
    actor: str,
    seam: str,
) -> int:
    """How many committed failure facts this ``(actor, event, seam)`` cell holds.

    The activation of the per-cell attempt cap. The corpus-blind ``collect`` job
    writes one run-scoped ``attempt.json`` per failed cell
    (:class:`fedcourtsai.schemas.CellFailure`); this counts them at the seam's
    directory grain — ``predictions/<predictor>/*/attempt.json`` for predict,
    ``evaluations/<evaluator>/*/attempt.json`` for evaluate — the same shape the
    ``event_has_*`` gates use, one level shallower because the failure fact is keyed
    by (actor, run) rather than (actor, predictor, run). The count is the poison
    pill the derivers read against ``max_attempts``: a cell recorded failed that
    many times is no longer owed. Inherently idempotent — a run-scoped path means a
    rerun overwrites rather than accumulating, so counting committed facts can
    never double-count. ``seam`` is ``predict`` / ``evaluate``, matching the
    ledger subtree the facts live under.
    """
    event = CasePaths(data_root, court, docket).event(event_id)
    root = event.predictions_dir if seam == "predict" else event.base / "evaluations"
    return sum(1 for _ in root.glob(f"{actor}/*/attempt.json"))


#: How long a decided merits event waits for its opinion body before it is
#: graded regardless, counted in days from the outcome's ``resolved_at``.
#:
#: The live poll writes a merits ``outcome.json`` the day the judgment latches,
#: and the evaluate lane derives that grading on its next daily tick — usually
#: before the opinion body reaches the corpus. Graded then, every semantic claim
#: masks on ``not-ingested``, a grade about the pipeline's coverage rather than
#: about the opinion, and the honest grade needs a re-grade once the body lands.
#: The hold trades that for a bounded delay. Two weeks is long enough for the
#: per-opinion record's read of the Court's opinions listing to store the
#: Court's own opinion, which is the body the slot takes first, or failing that
#: for the live job's enrichment step (which runs on four of the twelve live
#: windows a day) or an operator's enrich dispatch to land a body that exists
#: upstream, and short enough that a body which never arrives despite being
#: expected (a decision announced by a plurality, whose lead writing is not the
#: Court's opinion, on a docket whose clusters enrichment refuses as ambiguous)
#: costs a fortnight's delay on the event's grading rather than a grading that
#: never happens. A body known never to arrive is not waited for
#: at all (:data:`BODILESS_JUDGMENTS`, :func:`body_presence`).
OPINION_HOLD_DAYS = 14

#: Judgments that publish no majority opinion for a grader to read, so a merits
#: event resolved to one is never held: a dismissal as improvidently granted
#: dissolves the writ, usually by a one-line order, and an equally divided Court
#: affirms by operation of law without an opinion. Waiting for either would only
#: delay its grading by the whole window and then mask. Both are *undisturbed*
#: on the merits binary, so holding them would also delay exactly the outcomes
#: on one side of it.
BODILESS_JUDGMENTS: frozenset[Judgment] = frozenset({Judgment.dig, Judgment.equally_divided})


@dataclass(frozen=True)
class OpinionHold:
    """Why a decided merits event's grading is deferred, and until when.

    ``resolved_at`` is the committed outcome's date, the clock the window counts
    from; ``release_on`` is the first day the event is graded with or without a
    body. The two dates are the reason, so :attr:`reason` is the one sentence
    every surface prints.
    """

    resolved_at: date
    release_on: date

    @property
    def reason(self) -> str:
        """The plan's reason string: what is awaited, and when the wait ends."""
        return (
            "held: awaiting opinion — the merits event resolved "
            + f"{self.resolved_at.isoformat()} and the corpus holds no majority opinion "
            + "body for its case yet, so a grading now would mask every semantic claim on "
            + f"not-ingested; graded from {self.release_on.isoformat()} with or without one"
        )


def decided_merits_resolution(
    data_root: Path, court: str, docket: int, event_id: str
) -> date | None:
    """The ``resolved_at`` of this event's committed merits outcome, or ``None``.

    ``None`` unless all three hold: the event is a declared merits moment
    (:func:`fedcourtsai.pipeline.moments.declares`), the ledger holds its
    ``outcome.json``, and that outcome records a ``judgment`` outside
    :data:`BODILESS_JUDGMENTS` — the Court decided the case in a form that
    publishes an opinion, so a body is expected. A merits outcome with no
    judgment, or a DIG or an equally divided affirmance, has no opinion body to
    wait for.

    An unreadable or invalid outcome answers ``None``, which grades the event
    exactly as it would be graded without the hold: ``validate`` is where a
    malformed outcome fails, and a hold that raised here would take a whole
    plan down over one bad file.
    """
    if not declares(event_id, Stage.merits):
        return None
    path = CasePaths(data_root, court, docket).event(event_id).outcome
    try:
        outcome = Outcome.model_validate_json(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if outcome.judgment is None or outcome.judgment in BODILESS_JUDGMENTS:
        return None
    return outcome.resolved_at


def awaited_presence(docket: int, *, has_opinion: bool, cert_granted: bool) -> bool | None:
    """The presence bit the hold keys on, or ``None`` where no body can ever arrive.

    The enrichment pass is the only channel that lands an opinion body, and it
    walks only rows carrying ``date_cert_granted`` whose docket id names a
    CourtListener docket (a live-channel reserved-range mint addresses nothing
    upstream, so the pass counts it ``live_only`` and never walks it). A case
    outside that reach would sit the whole window and then mask, so it is
    answered ``None``, which :func:`opinion_hold` never holds on — exactly as
    it treats an unreadable row.
    """
    if not cert_granted or is_live_docket_id(docket):
        return None
    return has_opinion


def body_presence(
    court: str,
    docket: int,
    *,
    has_opinion: bool,
    cert_granted: bool,
    court_opinion_stored: bool,
) -> bool | None:
    """Whether a case has a majority body to stage, or ``None`` where none can ever arrive.

    The presence the hold keys on, over both channels that fill the slot
    ``provision-opinion`` stages. True where the per-opinion record stores the
    Court's own opinion deciding the case (``court_opinion_stored``) or the row
    carries an enriched body. Otherwise False for every Supreme Court case,
    since the Court's opinions listing reaches each decision the Court
    publishes whatever the case's docket id, and for a case of another court
    what enrichment's reach answers (:func:`awaited_presence`).
    """
    if court_opinion_stored:
        return True
    awaited = awaited_presence(docket, has_opinion=has_opinion, cert_granted=cert_granted)
    if awaited is None and court == "scotus":
        return False
    return awaited


def opinion_hold(
    data_root: Path,
    court: str,
    docket: int,
    event_id: str,
    *,
    has_opinion: bool | None,
    today: date,
) -> OpinionHold | None:
    """Whether this event's grading waits for its opinion body, and why.

    Held exactly when the event is a decided merits moment
    (:func:`decided_merits_resolution`), its case has no majority body to stage
    (``has_opinion`` false, as :func:`body_presence` answers), and ``today``
    falls fewer than :data:`OPINION_HOLD_DAYS` days after
    the outcome's ``resolved_at``. From the release day the event is graded with
    or without a body, masking on ``not-ingested`` if it is still absent; the
    moment a body is there it is graded at once, however early in the window.

    ``has_opinion=None`` means no body is awaitable — the caller could not read
    the row (no corpus row for the case, or a read that failed), or the case is
    one no channel can reach (:func:`body_presence`) — and is not held:
    such an event is graded exactly as an unheld one, so neither a read fault
    nor an unreachable case can delay anything.

    The hold moves *when* a decided merits event is first graded, never what it
    is graded against: the grader reads the same outcome and the same staged
    opinion slot either way, and the slot is simply more often full.
    """
    if has_opinion is None or has_opinion:
        return None
    resolved_at = decided_merits_resolution(data_root, court, docket, event_id)
    if resolved_at is None:
        return None
    release_on = resolved_at + timedelta(days=OPINION_HOLD_DAYS)
    if today >= release_on:
        return None
    return OpinionHold(resolved_at=resolved_at, release_on=release_on)


#: The mask a judge writes on a semantic claim when its cell's majority slot
#: was empty: the grading the opinion hold exists to avoid, and the one a body
#: that lands later makes worth a second grading.
BODY_ABSENT_MASK = "not-ingested"


def newest_run_graded_without_body(
    data_root: Path, court: str, docket: int, event_id: str
) -> str | None:
    """The newest run in which a grading of this event masked a semantic claim for want of a body.

    The run id of the latest committed ``evaluation.json`` for the event, by
    any judge and superseded or not, carrying a semantic grade whose
    ``mask_ground`` is :data:`BODY_ABSENT_MASK`; ``None`` where no grading
    carries one. Every run is read rather than each judge's newest, so the
    answer does not flip while a second grading of the event is still landing
    judge by judge. Run ids are UTC timestamps, so the greatest is the newest.
    A file that does not parse counts as carrying no such mask: ``validate`` is
    where a malformed evaluation fails.
    """
    root = CasePaths(data_root, court, docket).event(event_id).base / "evaluations"
    newest: str | None = None
    for path in sorted(root.glob("*/*/*/evaluation.json")):
        run_id = path.parent.name
        if newest is not None and run_id <= newest:
            continue
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        block = record.get("semantic_grades") if isinstance(record, dict) else None
        grades = block.get("grades") if isinstance(block, dict) else None
        if isinstance(grades, list) and any(
            isinstance(grade, dict) and grade.get("mask_ground") == BODY_ABSENT_MASK
            for grade in grades
        ):
            newest = run_id
    return newest


def graded_without_body(data_root: Path, court: str, docket: int, event_id: str) -> bool:
    """Whether any committed grading of this event masked a semantic claim for want of a body."""
    return newest_run_graded_without_body(data_root, court, docket, event_id) is not None


def grading_runs(
    data_root: Path, court: str, docket: int, event_id: str, *, evaluator_id: str
) -> frozenset[str]:
    """The run ids under which this judge committed a grading of this event."""
    root = CasePaths(data_root, court, docket).event(event_id).base / "evaluations"
    return frozenset(path.parent.name for path in root.glob(f"{evaluator_id}/*/*/evaluation.json"))


def owes_grading_with_body(
    data_root: Path,
    court: str,
    docket: int,
    event_id: str,
    *,
    evaluator_id: str,
    body_present: bool | None,
) -> bool:
    """Whether a judge that graded this event without its opinion owes it a second grading.

    The opinion hold releases a decided merits event after its window whether
    or not a body arrived, and a grading taken on an empty slot masks every
    semantic claim on :data:`BODY_ABSENT_MASK`. When the body lands afterwards
    the event is owed one more grading by each judge that graded it in or
    before the newest masked run, so that all of them read the same slot. True
    exactly when:

    * the event is a decided merits moment whose judgment publishes an opinion
      (:func:`decided_merits_resolution`);
    * its case now has a majority body to stage (``body_present`` true, as
      :func:`body_presence` answers; ``None`` and false both answer no);
    * some committed grading of the event carries the mask
      (:func:`newest_run_graded_without_body`), by this judge or another; and
    * this judge has graded the event under exactly one run, no newer than the
      newest run that carries the mask.

    The last condition is what bounds the spend and keeps the second grading
    to the judges it is for. Each judge grades the event a second time at most
    once, whatever that second grading says, so a judge that masks again with
    the body staged cannot re-queue the event forever. A judge whose only run
    came after every masked one (its first cell failed and landed later, or it
    was enabled later) graded after the gradings that found the slot empty,
    and is not asked again. A judge already holding two runs for another
    reason is settled too. A cell that fails leaves no grading behind, so it
    stays owed until it lands or meets the per-cell attempt cap, which counts
    every failure of the cell, a first grading's among them.

    The trigger is the judges' own word: an event graded on an empty slot
    where no judge wrote the mask is never owed a second grading.

    The second grading supersedes the first on every board
    (:func:`fedcourtsai.integrity.latest_evaluation_runs`); nothing is deleted.
    """
    if not body_present:
        return False
    runs = grading_runs(data_root, court, docket, event_id, evaluator_id=evaluator_id)
    if len(runs) != 1:
        return False
    if decided_merits_resolution(data_root, court, docket, event_id) is None:
        return False
    masked = newest_run_graded_without_body(data_root, court, docket, event_id)
    return masked is not None and next(iter(runs)) <= masked


def grading_stands(
    data_root: Path,
    court: str,
    docket: int,
    event_id: str,
    *,
    evaluator_id: str,
    body_present: bool | None,
) -> bool:
    """Whether this judge's committed grading of this event settles the cell.

    The idempotency gate of the evaluate fan-out and of the backlog that feeds
    it: the judge has graded the event (:func:`event_has_evaluations`) and does
    not owe it a second grading now that its opinion is there
    (:func:`owes_grading_with_body`).
    """
    return event_has_evaluations(
        data_root, court, docket, event_id, evaluator_id=evaluator_id
    ) and not owes_grading_with_body(
        data_root, court, docket, event_id, evaluator_id=evaluator_id, body_present=body_present
    )


def cases_awaiting_opinion(data_root: Path, *, today: date) -> frozenset[str]:
    """Every case holding a decided merits outcome still inside the opinion-hold window.

    The case-grain twin of :func:`opinion_hold`, without the presence bit: the
    scope the live window's enrichment step walks, so a body is fetched for
    exactly the cases the evaluate lane is holding or about to hold, and for no
    longer than the hold waits for it. The caller's own eligibility predicate
    supplies the presence half (a row already carrying a body is not walked).
    One glob over the ledger's committed outcomes; an absent ``data_root``
    yields the empty set.
    """
    found: set[str] = set()
    for path in (data_root / "cases").glob("*/*/events/*/outcome.json"):
        # `<court>/<docket>/events/<event>/outcome.json`: parents[0] is the
        # event, parents[2] the docket, parents[3] the court.
        court, docket = path.parents[3].name, int(path.parents[2].name)
        resolved_at = decided_merits_resolution(data_root, court, docket, path.parents[0].name)
        if resolved_at is not None and today < resolved_at + timedelta(days=OPINION_HOLD_DAYS):
            found.add(case_id(court, docket))
    return frozenset(found)


def run_day(run_id: str) -> date:
    """The UTC day a run id names, or today's UTC day where it names none.

    The opinion hold's clock. Keying it on the run id rather than the wall
    clock is what makes ``evaluate-matrix`` and the ``evaluate-plan`` report
    that re-derives it under the same id agree on every held cell, even when
    the two invocations straddle midnight.
    """
    try:
        return parse_run_id(run_id).date()
    except ValueError:
        return datetime.now(UTC).date()


def evaluate_matrix(
    evaluators_path: Path,
    cases: list[CaseRequest],
    run_id: str,
    data_root: Path | None = None,
    *,
    skip_evaluated: bool = True,
    opinion_present: Mapping[str, bool] | None = None,
    slices: Mapping[str, Population] | None = None,
    graded_on_main: Collection[EvaluateCellKey] = (),
) -> dict[str, list[dict[str, Any]]]:
    """Build the evaluator x case x event matrix, dropping cells with nothing to do.

    With ``data_root``, deterministic gates run before any agent cell is
    minted, so none costs model spend:

    * **predictionless** — an event with no committed prediction has nothing to
      score (:func:`event_has_predictions`).
    * **already evaluated** — a judge whose grading of this event stands is not
      re-minted (:func:`grading_stands`, per evaluator: the judge has graded the
      event, :func:`event_has_evaluations`, and does not owe it a second
      grading because its opinion body landed after a grading that masked for
      want of one, :func:`owes_grading_with_body`, read on ``opinion_present``). This is what
      makes a *sequential* re-queue idempotent: a later run, or a manual
      single-issue recovery, mints only the missing judges. It is a plan-time
      read of the checked-out ledger, not a lock — two runs planned before
      either's output reaches `main` both see an ungraded event and both mint, and
      ``gh run rerun --failed`` reuses the cached matrix without re-planning at
      all, so neither is protected by this.
      What it saves is model spend, not accuracy: the boards count one grading
      per (case, event, predictor, evaluator)
      (:func:`fedcourtsai.integrity.latest_evaluation_runs`), so a second
      grading supersedes rather than reweighting the standings. See
      :func:`event_has_evaluations` for the grain this gate works at, and the
      coverage gap that follows from it.
    * **graded on main after this checkout** — a cell in ``graded_on_main``
      (:func:`read_gradings_on_main`) is not re-minted either: `main` holds its
      grading and only this round's checkout, the commit the run was created
      at, lacks it. That is every round that queued behind another, and it is
      the half of the idempotency a read of the checkout cannot give. Off under
      ``skip_evaluated=False``, as the gate above is.
    * **held: awaiting opinion** — given ``opinion_present`` (each case id's
      presence, :func:`body_presence`; a case no channel can land a body
      for is left out), a decided merits event whose case carries no
      opinion body is deferred for up to :data:`OPINION_HOLD_DAYS` days after
      its ``resolved_at`` (:func:`opinion_hold`), so its first grading is not
      the ``not-ingested`` availability mask. A deferral rather than a drop:
      the event stays owed, and the backlog re-derives it every cycle until the
      body lands or the window closes. A case absent from the mapping is not
      held. The window is counted on :func:`run_day`, so a plan re-derived
      under the same run id holds the same cells. It applies under
      ``skip_evaluated=False`` too, since a deliberate re-grade inside the
      window would be graded against the same empty opinion slot. The hold is
      per event, but the idempotency gate is per judge, so the judges of one
      event can still read different slots: on the release day a judge whose
      cell lands grades against an empty slot, and one whose cell failed is
      re-minted later, after the body may have landed. A body that lands after
      a masked grading closes that split: each judge that graded in or before
      the newest masked run grades once more (:func:`owes_grading_with_body`).

    ``data_root=None`` skips every gate (callers that assemble their own ledger).
    ``skip_evaluated=False`` keeps the second gate off for a deliberate
    re-grade — a prompt or rubric change, where the point *is* to score an
    already-graded event again — so that never requires deleting committed
    artifacts to get a cell minted.

    The list is case-major with the judges in :func:`fanout_order` per
    ``(run_id, case, event)``, as in :func:`predict_matrix`, so no judge
    systematically grades first or last. A case's cells go to the judges of
    its own population, as its predict cells do.
    """
    fleet = enabled_evaluators(evaluators_path)
    include: list[dict[str, Any]] = []
    today = run_day(run_id)
    for case in cases:
        cid = case_id(case.court, case.docket)
        population = routing_population(cid, slices)
        evaluators = [e for e in fleet if e.population == population]
        for event_id in case.events:
            if data_root is not None and not event_has_predictions(
                data_root, case.court, case.docket, event_id
            ):
                continue
            # A voided event owes no grading, on any route here — an explicit
            # body, a manual dispatch whose events resolve to the case's, or the
            # backlog — since a grading could only score another petition's
            # outcome (`fedcourtsai.voids`).
            if is_voided(cid, event_id):
                continue
            if (
                data_root is not None
                and opinion_present is not None
                and opinion_hold(
                    data_root,
                    case.court,
                    case.docket,
                    event_id,
                    has_opinion=opinion_present.get(cid),
                    today=today,
                )
                is not None
            ):
                continue
            for evaluator in fanout_order(evaluators, run_id=run_id, case=cid, event_id=event_id):
                if (
                    data_root is not None
                    and skip_evaluated
                    and (
                        grading_stands(
                            data_root,
                            case.court,
                            case.docket,
                            event_id,
                            evaluator_id=evaluator.id,
                            body_present=(opinion_present or {}).get(cid),
                        )
                        or (evaluator.id, case.court, case.docket, event_id) in graded_on_main
                    )
                ):
                    continue
                include.append(
                    {
                        "evaluator_id": evaluator.id,
                        "engine": evaluator.engine,
                        # Resolved, never empty — see predict_matrix.
                        "model": evaluator.model or DEFAULT_MODELS[evaluator.engine],
                        "prompt": evaluator.prompt,
                        "court": case.court,
                        "docket": case.docket,
                        "event_id": event_id,
                        "run_id": run_id,
                    }
                )
    return {"include": include}
