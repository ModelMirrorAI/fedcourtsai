"""Aggregate the evaluations ledger into a ranked per-predictor leaderboard.

Deterministic and offline: a pure function of the committed artifacts under
``data/`` and the committed ``metrics/statpack.json`` — no network, no clock, no
randomness — so the same inputs always yield byte-identical output.
``fedcourts leaderboard`` writes the result to ``metrics/leaderboard.json``.

Every scored cell is stratified by the **pre-registration standard** before any
aggregation: a prediction committed while its event was still open is a true
*forward* forecast; a prediction over an event that had already resolved is
*retrospective* by construction — the outcome is public knowledge inside every
modern model's training data, so such a cell measures recall plus calibration,
never ex-ante forecasting skill. A cell whose outcome was mootness practice
(the outcome's ``disposition_basis``) is *procedural* regardless of timing —
its label tracks the Court's vacatur wording, not cert-worthiness. The strata
are aggregated separately and never blended into one headline number, and only
the forward stratum enters the ranking. The board consumes that vocabulary
rather than defining it: the stratum names and
:func:`fedcourtsai.integrity.classify_stratum`, the single definition of the
timing split, live in :mod:`fedcourtsai.integrity` beside the harness clock the
split rests on (:func:`fedcourtsai.integrity.cell_clock`, vs the outcome's
``resolved_at`` — derivable offline from committed artifacts); the procedural
override lives with the join in ``store.stratify``.

**Pooled by default, compared over paired events.** Each predictor's entry
pools its counted cells across every non-revoked counting window — its forward
track record, still one counted forecast per event — and lists its composition,
each window with its ``n``. The per-(predictor, window) entries ride beside it
as the unranked ``by_protocol`` cut. Two pooled entries cover different events,
so they are never compared: the rank is read off the **paired** figure, the
events on which every ranked engine holds a qualifying forward cell from any
window (:func:`_paired`), and each entry carries its rank beside that paired
``n``. A retired predictor — every window closed or revoked — keeps its record
and its cut but leaves the paired set.

Orthogonal to the strata runs the **stage/moment axis**: the ranked board is
cert's *first* forecast moment, and every other population — a different
decision standard (interim, merits), or the same standard forecast later in the
case's life (cert after a CVSG, merits after briefing) — aggregates into its own
unranked ``<stage>@<moment>`` block. Never pooled: ``granted`` answers a
different question at each stage, and a later moment answers the same question
with strictly more evidence.

Every figure counts one grading per cell per judge. A re-graded cell commits a
second ``evaluation.json`` beside the first, so the ledger reads collapse on
``(case, event, predictor, evaluator)`` — newest by harness clock
(:func:`fedcourtsai.integrity.latest_evaluation_runs`) — before any count, mean,
or correlation: the stratified join does it for the score aggregates, and
:func:`_scoped_evaluations` for the two agreement views, which read the ledger
directly. Never across evaluators, whose multiplicity is the panel the
``evaluators`` count and both agreement views measure. The board then publishes
how many gradings that collapse dropped (``superseded_gradings``), because a
survivor looks exactly like a cell that was only ever graded once: without the
count, a maintainer-reachable re-grade could move a standing and leave no mark
on any artifact.

Two exclusions run before any of that, both applied at the join
(``store.stratify``) and both published beside the standings so neither can be
silent: the forward-claim rule, and the evaluators' leakage bit. A cell whose
grading carries ``leakage_suspected`` may have read its own outcome, so it
enters no rank key and no scored aggregate, where near-perfect leaked numbers
would otherwise move a standing or a mean. The bit changes membership and never
a value; ``leakage_exclusion`` carries the count and its
per-predictor split. Both exclusions reach exactly the cells the join yields,
which is **not** the two agreement views below: they read the ledger by their
own path (:func:`_scoped_evaluations`) and apply neither rule, deliberately —
they measure stakes reads and grader latitude rather than scored performance,
and ``metrics/README.md`` states the carve-out.

Coverage is published beside the ranking for the same reason. Grading is gated
at ``(evaluator, event)`` grain, so the scored set is selected rather than
sampled: a prediction committed after a judge graded its event is never scored
by that judge, and an engine whose cells backfill late is ranked over fewer
events than one that ran on time. Each entry carries its ``events_scored`` and
its population carries the union across entries, so unequal coverage is readable
off the artifact before any cross-engine comparison rests on it — nothing here
adjusts a pooled mean for it, which is why the rank reads the paired events
instead. Equality is necessary and not sufficient: it
certifies the same event *set*, never the same stratum mix or panel depth, so
the check refuses a comparison rather than blessing one.

Skill is reported twice, against two baselines that answer different questions
and are never combined. The cell's recorded ``brier_skill_score`` scores
against the **strictly-prior** pooled rate: leakage-safe, the primary
outcome measure, and the only one that may rank.
:func:`skill_components` adds the ex-post complement — the same band scored
against the rate the case's own Term realized — computed at render rather than
carried on the cell, because a Term's own rate keeps moving until the Term
closes. Both are aggregated as a **ratio of sums** rather than a mean of
per-cell ratios; :class:`CellSkill` says why. Beside the pair sits a post-hoc
descriptive benchmark, skill against each block's own in-sample grant rate
(:func:`_in_sample_fields`) — hindsight by construction, never a rank key.
"""

from __future__ import annotations

import math
from collections import defaultdict
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Final, Literal

from . import merits_cuts as merits_cut_rule
from .amicus_line import AMICUS_LINE_RULE
from .integrity import (
    FORWARD,
    PROCEDURAL,
    RETROSPECTIVE,
    StratifiedCell,
    cell_clock,
    latest_evaluations,
)
from .pipeline import alignment_board
from .pipeline.alignment_baseline import floor_vote_accuracy
from .pipeline.base_rates import (
    interim_moment_base_rate,
    prediction_base_rate,
    realized_band_rate,
    statpack_digest,
)
from .pipeline.evaluate import (
    bench_vote_accuracy,
    brier_score,
    is_correct,
    scored_granted,
    scores_finer_reading,
    stage_correct,
)
from .pipeline.justices import normalize_justice_name
from .pipeline.moments import first_moment, scores_votes
from .prediction_slices import SCOTUS_POPULATION
from .process_version import (
    HARNESS_BOUNDARIES,
    BoundaryHistoryError,
    BoundarySide,
    Rubric,
    Series,
    blessing_labels,
    boundary_admits,
    boundary_side,
    composition,
    composition_of,
    frozen_process_record,
    graded_in_window,
    harness_stamps_cert_anchor,
    is_retired,
    pins_cert_anchor,
    pooled_windows,
    refuse_shared_labels,
    rubric_listing,
    rubric_of,
    rubric_order,
    rubric_signature,
    series_sort_key,
    window_label,
    window_of,
)
from .schemas import (
    GRANT_FAMILY_DISPOSITIONS,
    LINKED_KEY,
    NO_BAND_KEY,
    NO_LINK_KEY,
    UNLINKED_KEY,
    AmicusLineReference,
    BigCaseLeaderboard,
    BoundaryCount,
    CertAnchor,
    CommonRecordEngine,
    CommonRecordReading,
    CountingWindow,
    Disposition,
    EngineMeanReference,
    Evaluation,
    EvaluatorAgreement,
    ForwardClaimRecord,
    JusticeVote,
    Leaderboard,
    LeaderboardEntry,
    LeaderboardSetAsideLine,
    LeaderboardSetAsideSensitivity,
    LeaderboardStage,
    LeaderboardStageEntry,
    LeaderboardStratum,
    LeakageExclusionRecord,
    MeritsCut,
    MeritsCutLine,
    MeritsCutsFit,
    MeritsCutsReference,
    Moment,
    Outcome,
    PairedEngine,
    PairedEvents,
    Prediction,
    PredictionContext,
    ReliabilityBin,
    RetrievalLog,
    RubricCount,
    RubricReading,
    SelfProvisioningCount,
    SetAsideRecord,
    SignatureReading,
    Stage,
    StatPack,
    Stratum,
    VoidedEventsRecord,
    VoteValue,
    self_provisioned_fetches,
    target_blind_fetches,
)
from .serialize import read_model
from .store import (
    EvaluationKey,
    SetAsideCell,
    evaluation_key,
    in_population,
    prediction_counts,
    scored_prediction,
    scored_prediction_cell,
)
from .supremecourt import october_term_year
from .voids import voided_reason

#: A big-case agreement's key: the predictor and the label of the counting
#: window its reads come from — ``None`` on the pooled default, which spans
#: every window, and on an all-versions build.
SeriesLabel = tuple[str, str | None]

# The `stages` key a stage-less cell shares (a null-stage event of a
# non-case-baseline kind — see `store.iter_stratified_evaluations`'s
# normalization): the GroupBy dimensions' `(none)` convention, so coverage is
# visible rather than silently dropped.
NO_STAGE_KEY = "(none)"


def stage_moment_key(stage: Stage | None, moment: Moment | None) -> str:
    """The unranked block a cell aggregates into: ``"<stage>@<moment>"``.

    Two moments of one stage are two populations — the later one answers the
    same question with strictly more evidence — so they must not share a mean.
    Keying the block on the pair is what keeps them apart, and it is the same
    rule the salience version and the claim-set version already carry.

    A cell with neither takes the ``(none)`` convention the GroupBy dimensions
    use, so coverage stays visible rather than silently dropped. A stage
    carrying no recorded moment is written bare (``"interim"``), which cannot
    collide with a keyed block and reads honestly as "stage known, moment not".
    """
    if stage is None:
        return NO_STAGE_KEY
    # str() yields the bare enum value — Stage/Moment are StrEnums, and a
    # validated model hands back the plain string.
    return f"{stage}@{moment}" if moment is not None else str(stage)


# Brier scores are bounded in [0, 1]; predictors that never reported one sort
# after every predictor that did, without colliding with a real worst score.
_NO_BRIER: float = 2.0
# Accuracies are bounded in [0, 1]; a predictor with no cells in a stratum — or
# none whose `correct` the stamp could compute — sorts after every predictor
# that has any, without colliding with a real worst score.
_NO_ACCURACY: float = -1.0


def _mean(values: Sequence[float]) -> float | None:
    """Mean of the present values, or ``None`` when none were reported."""
    return sum(values) / len(values) if values else None


def _reasoning_quality_rubrics(evals: Sequence[Evaluation]) -> list[RubricReading]:
    """``mean_reasoning_quality`` read per (evaluator, digest), in rubric order.

    Each rubric's reading is the mean over its own graded gradings alone, the
    claimable form of a per-judge figure, named by the evaluate label that
    blessed its digest; a rubric none of whose gradings carries a grade has
    nothing to read and is not listed.
    """
    graded: dict[Rubric, list[float]] = defaultdict(list)
    for ev in evals:
        if ev.reasoning_quality is not None:
            graded[rubric_of(ev)].append(ev.reasoning_quality)
    return [
        RubricReading(
            evaluator_id=rubric[0],
            digest=rubric[1],
            labels=blessing_labels([rubric]),
            n=len(grades),
            mean_reasoning_quality=_mean(grades),
        )
        for rubric, grades in sorted(graded.items(), key=lambda item: rubric_order(item[0]))
    ]


#: One panel point as the signature readings take it: its (x, y) pair, the
#: case it is the point of, and the rubric of every read behind it.
PanelPoint = tuple[tuple[float, float], str, Sequence[Rubric]]


def signature_readings(points: Sequence[PanelPoint]) -> tuple[list[SignatureReading], int]:
    """A panel figure's per-rubric-signature readings, and its mixed-signature point count.

    A point's own pairs are the (evaluator, digest) pairs its reads carry
    (:func:`fedcourtsai.process_version.rubric_signature`). The signatures read
    are the **maximal** such sets — those no other point's set strictly
    contains — so a point read by part of a panel is not split off from the
    panel it was read under. A point joins the reading of every signature
    holding all of its pairs, so a point read only under digests two signatures
    share sits in both: two readings may share points, and their ``cases``
    need not sum to the pooled count. Each reading is the tau-b over its own
    points, named by the evaluate labels that blessed its digests. A point
    whose reads hold one evaluator under two digests joins none and is counted
    instead, never re-formed from part of its reads; it stays in the pooled
    value the caller computes over every point. Readings list in signature
    order.
    """
    own: list[tuple[frozenset[Rubric], PanelPoint]] = []
    mixed = 0
    for point in points:
        pairs = rubric_signature(point[2])
        if pairs is None:
            mixed += 1
            continue
        own.append((frozenset(pairs), point))
    candidates = {pairs for pairs, _ in own}
    maximal = [pairs for pairs in candidates if not any(pairs < other for other in candidates)]
    readings = []
    for signature in sorted(maximal, key=lambda pairs: sorted(map(rubric_order, pairs))):
        members = [point for pairs, point in own if pairs <= signature]
        counts: dict[Rubric, int] = defaultdict(int)
        for _, _, reads in members:
            for rubric in reads:
                counts[rubric] += 1
        ordered = sorted(signature, key=rubric_order)
        readings.append(
            SignatureReading(
                signature=[
                    RubricCount(
                        evaluator_id=evaluator, digest=digest, n=counts[(evaluator, digest)]
                    )
                    for evaluator, digest in ordered
                ],
                labels=blessing_labels(ordered),
                rank_agreement=kendall_tau_b([pair for pair, _, _ in members]),
                cases=len({case_id for _, case_id, _ in members}),
            )
        )
    return readings, mixed


def _evaluation_key(evaluation: Evaluation) -> EvaluationKey:
    """This evaluation's :data:`fedcourtsai.store.EvaluationKey`."""
    return evaluation_key(evaluation)


def _series_of(
    evaluation: Evaluation, cell_windows: Mapping[EvaluationKey, CountingWindow]
) -> Series:
    """The (predictor, window) series a cell's figures are published under."""
    return (evaluation.predictor_id, cell_windows.get(_evaluation_key(evaluation)))


@dataclass(frozen=True)
class CellSkill:
    """One scored cell's Brier, the baseline Brier each skill column uses, and an
    interim cell's floor facts.

    The terms, not the ratios, because a stratum's skill is aggregated as a
    **ratio of sums** — ``1 - sum(brier) / sum(baseline_brier)`` — and a mean of
    per-cell ratios is a different, worse estimator. The per-cell ratio caps at
    +1 but is unbounded below, so under cert's class imbalance a mean of ratios
    is dominated by the many low-baseline denial cells and pays a predictor to
    under-forecast the rare event: on the `baseline` band, scored against the
    band's own reached rate, an always-deny forecaster means to about +0.96
    while a forecaster reporting that rate itself means to exactly 0 (the
    leave-one-out attainable null sits near +0.002 at that band's n — a
    different construction, see `metrics/README.md`). The ratio of sums
    prices the same always-deny forecaster at about -0.04, and its sign is
    invariant in the band rate, which a mean of ratios's is not — re-derive
    both from the committed pack rather than quoting them.

    A baseline is ``None`` where that column does not score the cell, so the
    columns keep independent populations and independent counts. An interim
    cell can carry the floor facts and no baseline at all, so presence in the
    map never implies a baseline: every reader tests the field it uses. The
    floor rides here because the map is built only for cells with a stamped
    Brier and a scored target, so one interim grading lacking either leaves
    its block's floor null.
    """

    brier: float
    prior_term_baseline: float | None = None
    realized_term_baseline: float | None = None
    #: Baseline 3's Brier on a merits cell's own binary, where the reading is
    #: pre-registered (:func:`fedcourtsai.pipeline.alignment_board.read_cell`).
    alignment_baseline: float | None = None
    #: The contamination-risk share of the fit that reading was made under.
    alignment_fit_replay_share: float | None = None
    #: The per-moment reference pool's Brier on an interim cell's own binary
    #: (:func:`fedcourtsai.pipeline.base_rates.interim_moment_base_rate`), on a
    #: cell the prior-Term column also scores. ``None`` on every other cell.
    moment_baseline: float | None = None
    #: An interim cell's constant-forecast floor: what a ``denied`` call scores
    #: against the committed outcome under the rule that stamped ``correct``
    #: (:func:`fedcourtsai.pipeline.evaluate.stage_correct`). ``None`` off the
    #: interim stage, where :class:`CellFacts` carries the floor, and where the
    #: cell is unscored.
    deny_correct: int | None = None
    #: The scored prediction re-scored under the same rule: what the grading's
    #: stamped ``correct`` should still read.
    recomputed_correct: int | None = None


#: How far a stamped cert ``brier_score`` may sit from the Brier recomputed off
#: the scored prediction and the committed outcome before
#: ``CellFacts.brier_reproduces`` reads false. Committed records carry three
#: decimals, so rounding stays well inside it; an outcome whose binary target
#: flipped moves the Brier by ``|1 - 2p|``, far beyond it except for a forecast
#: within a hair of one half.
BRIER_REPRODUCTION_TOLERANCE = 1e-3


@dataclass(frozen=True)
class CellFacts:
    """One cert cell's band key and the outcome facts its floor fields read.

    Resolved at render by :func:`cell_facts`, like :class:`CellSkill`, because
    neither the band the scored prediction froze nor the realized outcome rides
    on the ``Evaluation``. Only **cert** cells carry facts: the band is a
    salience product and ``denied`` is the null call only on the cert
    disposition axis, so a cell of any other stage is absent from the map and
    every figure built on it stays null.
    """

    band_key: str
    #: ``is_correct`` for a synthetic ``denied`` call against the committed outcome.
    always_deny_correct: int
    #: ``is_correct`` for the scored prediction against the committed outcome —
    #: what the grading's stamped ``correct`` should still read. A disagreement
    #: means the grading was paired with an outcome since superseded.
    recomputed_correct: int
    #: The outcome is in the grant family the band rates count.
    grant_family: bool
    #: The outcome's binary target, ``Outcome.actual_granted`` — the ``y`` every
    #: Brier score on the cell is taken against.
    granted: int
    #: The grading's stamped ``brier_score`` reproduces, within
    #: :data:`BRIER_REPRODUCTION_TOLERANCE`, from the scored prediction against
    #: the committed outcome (vacuously true where none is stamped). A
    #: disagreement means the Brier was taken against an outcome since
    #: superseded, so pairing it with a baseline read off the current one would
    #: be an unpaired ratio.
    brier_reproduces: bool
    #: The scored prediction's harness clock (:func:`fedcourtsai.integrity.cell_clock`)
    #: — what "earliest counted cell" means when a paired event is filed under a band.
    clock: datetime
    #: The scored prediction's own probability of the binary target ``granted``
    #: — what the calibration fields sum and bin.
    probability: float
    #: The ``by_link`` key: whether the scored prediction froze a ``Vide`` link.
    link_key: str = NO_LINK_KEY
    #: The arm of the amicus-adjusted reference forecast the scored prediction's
    #: context froze (``context.cert_amicus_line.arm``); ``None`` where it froze
    #: none, or one under another rule than the board's.
    amicus_arm: str | None = None
    #: That frozen forecast is the band rate, its arm's pool being under the
    #: rule's minimum (``basis == "band-fallback"``).
    amicus_fallback: bool = False
    #: The grading's stamped ``amicus_line_rate`` is the rate the committed
    #: scored prediction froze under that arm. A disagreement means the stamp
    #: verified a context other than the committed one, so the pair is not one
    #: forecast.
    amicus_rate_agrees: bool = False


def band_key(context: PredictionContext | None) -> str:
    """The ``by_band`` key for a scored prediction's frozen context.

    ``"<salience_version>/<band>"``: a band name means something only under the
    scorer version that assigned it, so a band without a version — or no frozen
    band at all — files under :data:`fedcourtsai.schemas.NO_BAND_KEY` rather
    than being guessed from the corpus's current band.
    """
    if context is None or context.band is None or context.salience_version is None:
        return NO_BAND_KEY
    return f"{context.salience_version}/{context.band}"


def link_key(context: PredictionContext | None) -> str:
    """The ``by_link`` key for a scored prediction's frozen context.

    Read off the frozen ``vide_links``, never the corpus's current links, which
    the Court can add after the forecast: a link the cell's payload did not
    carry is not one its forecast could have depended on. A prediction that
    froze no list files under :data:`fedcourtsai.schemas.NO_LINK_KEY`.
    """
    if context is None or context.vide_links is None:
        return NO_LINK_KEY
    return LINKED_KEY if context.vide_links else UNLINKED_KEY


def _skill_of_means(terms: Sequence[tuple[float, float]]) -> float | None:
    """Population Brier skill over ``(brier, baseline_brier)`` pairs, or ``None``.

    ``1 - sum(brier) / sum(baseline_brier)``. Every baseline term is strictly
    positive by construction (a zero baseline Brier is the undefined case its
    producer already dropped), so the denominator cannot vanish on a non-empty
    set. Bounded above by 1 like the per-cell score, and unbounded below.
    """
    if not terms:
        return None
    return 1.0 - sum(brier for brier, _ in terms) / sum(baseline for _, baseline in terms)


def _aggregate(
    evals: Sequence[Evaluation],
    skills: Mapping[EvaluationKey, CellSkill],
    facts: Mapping[EvaluationKey, CellFacts] | None = None,
    *,
    vote_scores: Mapping[EvaluationKey, VoteScore] | None = None,
) -> LeaderboardStratum | None:
    """One stratum's aggregates, or ``None`` when the stratum has no evaluations.

    ``skills`` is :func:`skill_components`' per-cell map. A cell absent from a
    column's population is left out of that column entirely rather than entered
    as a zero, and each column publishes its own ``*_scored`` denominator. The
    two are never combined — different baselines, different questions.

    ``accuracy`` takes the same rule as the rest: a cell whose ``correct`` the
    stamp could not compute — no readable prediction or no committed outcome —
    leaves the column's numerator *and* denominator, which is what
    ``accuracy_scored`` records. Entering it as a zero would score a missing
    artifact as a wrong call, and the board's first rank key is the last place
    that should happen.

    The unanimity and majority-alignment floors, ``vote_accuracy_lift`` and
    ``vote_events_scored`` come from the same scores (:func:`_vote_floor_fields`).

    ``mean_vote_accuracy`` averages ``vote_scores`` (:func:`vote_scores`), the
    participating-bench accuracy recomputed per cell from the scored prediction
    and the committed outcome, never the evaluator's ``vote_accuracy``, and
    publishes its own denominator, ``vote_cells_scored``. Only a cell whose
    outcome carries a complete vote record has a score. Unsupplied, no cell has
    one and the mean is null — never computed over records whose completeness
    nobody read. The stage gate is the one the per-cell figure takes
    (:func:`fedcourtsai.pipeline.moments.scores_votes`), applied here to the
    cell's own event rather than inherited from the block it landed in. The
    aggregate is what the prohibition on scoring a cert vote actually bites on —
    a ranked total is the thing an unscored quantity must not reach — and this
    board reads committed ``Evaluation`` records, including any written before
    the per-cell gate existed or by an evaluator that computed the field itself.
    So the ranked cert board cannot publish a vote mean whatever its cells
    carry, and the recomputation is not a duplicate of the per-cell check but
    the only one that holds over records this module did not produce.

    The realized floor fields (:func:`_floor_fields`) run over the accuracy
    population itself and are filled only where ``facts`` covers every cell of
    it, so the floor and the lift are always paired with ``accuracy``.
    """
    if not evals:
        return None
    # Each skill column's own denominator rides beside it: a cell scores a
    # column only where that column's baseline exists, so the gap between it and
    # `evaluations` must be visible rather than silent.
    correct = [ev.correct for ev in evals if ev.correct is not None]
    cells = [skills.get(_evaluation_key(ev)) for ev in evals]
    prior = [
        (cell.brier, cell.prior_term_baseline)
        for cell in cells
        if cell is not None and cell.prior_term_baseline is not None
    ]
    realized = [
        (cell.brier, cell.realized_term_baseline)
        for cell in cells
        if cell is not None and cell.realized_term_baseline is not None
    ]
    by_moment = [
        (ev, cell.brier, cell.moment_baseline)
        for ev, cell in zip(evals, cells, strict=True)
        if cell is not None and cell.moment_baseline is not None
    ]
    moment_events = len({(ev.case_id, ev.event_id) for ev, _, _ in by_moment})
    scored_votes = vote_scores or {}
    voted = [
        ev for ev in evals if scores_votes(ev.event_id) and _evaluation_key(ev) in scored_votes
    ]
    votes = [scored_votes[_evaluation_key(ev)] for ev in voted]
    return LeaderboardStratum(
        events_scored=len({(ev.case_id, ev.event_id) for ev in evals}),
        evaluations=len(evals),
        accuracy=_mean(correct),
        accuracy_scored=len(correct),
        mean_brier_score=_mean([ev.brier_score for ev in evals if ev.brier_score is not None]),
        population_brier_skill_score=_skill_of_means(prior),
        skill_scored=len(prior),
        population_realized_term_skill_score=_skill_of_means(realized),
        realized_term_skill_scored=len(realized),
        # Counts always; the figure only from the registered event floor up.
        population_moment_skill_score=(
            _skill_of_means([(brier, baseline) for _, brier, baseline in by_moment])
            if moment_events >= MIN_EVENTS_FOR_MOMENT_LINE
            else None
        ),
        moment_skill_scored=len(by_moment) or None,
        moment_skill_events_scored=moment_events or None,
        mean_vote_accuracy=_mean([v.model for v in votes]),
        vote_cells_scored=len(votes),
        vote_events_scored=len({(ev.case_id, ev.event_id) for ev in voted}) or None,
        **_vote_floor_fields(votes),
        **_alignment_fields(evals, cells, voted, votes),
        mean_reasoning_quality=_mean(
            [ev.reasoning_quality for ev in evals if ev.reasoning_quality is not None]
        ),
        reasoning_quality_rubrics=_reasoning_quality_rubrics(evals),
        **_floor_fields(evals, skills, facts),
        **_in_sample_fields(evals, facts),
        **_calibration_fields(evals, facts),
    )


def aggregate_stratum(
    evals: Sequence[Evaluation],
    skills: Mapping[EvaluationKey, CellSkill],
    facts: Mapping[EvaluationKey, CellFacts] | None = None,
    *,
    vote_scores: Mapping[EvaluationKey, VoteScore] | None = None,
) -> LeaderboardStratum | None:
    """One stratum's record by the board's own rule, for a reader that cuts the cells.

    The aggregate every board entry carries (:func:`_aggregate`), exposed so a
    descriptive cut — the per-topic forecast cut in
    :mod:`fedcourtsai.topic_cut` — reports a predictor's record under exactly
    the columns, denominators and null rules the board publishes, and never a
    re-derivation of them.
    """
    return _aggregate(evals, skills, facts, vote_scores=vote_scores)


def _in_sample_fields(
    evals: Sequence[Evaluation], facts: Mapping[EvaluationKey, CellFacts] | None
) -> dict[str, float | int | None]:
    """Brier skill against the block's own in-sample grant rate, and that rate.

    The **sample-climatology** baseline: ``c`` is the mean binary target
    (``Outcome.actual_granted``, the ``y`` each Brier is taken against) over the
    distinct events of the gradings scored here — one per event, so a panel of
    three judges enters an event's outcome once — and the case being scored is
    inside it. Each grading's reference Brier is ``(c - y)^2``, and the skill is
    the same ratio of sums as the other two columns (:func:`_skill_of_means`).

    Scored over every grading carrying a Brier score and :class:`CellFacts` —
    not the realized-Term column's narrower set, whose extra conditions (the
    ``risk_set`` basis, the Term's band under a matching salience version, the
    minimum resolved count) qualify a *band rate* this baseline never reads. On
    a cert block whose cells all carry facts that is ``mean_brier_score``'s own
    population.

    Hindsight by construction — the rate exists only once every scored event has
    resolved, and it contains the scored case's own outcome — so it is a
    post-hoc descriptive benchmark: never a rank key, never a headline. Where
    ``c`` is 0 or 1 every reference Brier is 0 and the ratio is undefined, so
    the skill is null and its count 0 rather than a signed infinity. The skill
    is null too wherever any scored grading's stamped Brier no longer
    reproduces against the committed outcome (``CellFacts.brier_reproduces``).
    """
    if facts is None:
        return {}
    scored: list[tuple[Evaluation, float, CellFacts]] = []
    for ev in evals:
        fact = facts.get(_evaluation_key(ev))
        if ev.brier_score is not None and fact is not None:
            scored.append((ev, ev.brier_score, fact))
    if not scored:
        return {}
    # One entry per event: the outcome is the event's, so every grading of it
    # carries the same target.
    outcomes = {(ev.case_id, ev.event_id): fact.granted for ev, _, fact in scored}
    rate = sum(outcomes.values()) / len(outcomes)
    fields: dict[str, float | int | None] = {
        "in_sample_grant_rate": rate,
        "in_sample_events_scored": len(outcomes),
    }
    # A rate of exactly 0 or 1 (an integer sum over an integer count) is the one
    # shape that makes a reference Brier zero, so past this guard every term
    # `_skill_of_means` sums is strictly positive.
    if rate in (0.0, 1.0):
        return fields
    # A stamped Brier taken against a superseded outcome cannot be paired with
    # a baseline (and a rate) read off the current one: the whole figure goes
    # null, as the realized floor does, rather than running over fewer gradings.
    if not all(fact.brier_reproduces for _, _, fact in scored):
        return fields
    terms = [(brier, (rate - fact.granted) ** 2) for _, brier, fact in scored]
    fields.update(
        population_in_sample_skill_score=_skill_of_means(terms),
        in_sample_skill_scored=len(terms),
    )
    return fields


#: The registered reliability bin edges on P(granted): half-open ``[lower,
#: upper)`` bins, the last closed at 1.0. Fixed in the freeze record before any
#: table was published, and finer at the low end because that is where cert
#: forecasts sit.
RELIABILITY_BIN_EDGES: tuple[float, ...] = (0.0, 0.05, 0.10, 0.25, 0.50, 0.75, 1.0)

#: The fewest events a reliability bin holds before it prints a mean forecast
#: and an observed rate, and the fewest a block holds before it prints the two
#: Murphy terms. Below it a bin carries its counts only.
MIN_EVENTS_FOR_RELIABILITY = 10

#: The fewest distinct events an interim block's per-moment reference line is
#: printed over. Below it the block carries the line's two counts and no
#: figure: a ratio of Brier sums over a handful of events is mostly those
#: events' outcomes, and a panel of judges multiplies gradings, not events. The
#: figure :data:`MIN_EVENTS_FOR_RELIABILITY` states, registered with the line
#: (``docs/freeze-record.md``), not a knob.
MIN_EVENTS_FOR_MOMENT_LINE = 10


def reliability_bin_index(probability: float) -> int:
    """The index of the registered bin ``probability`` falls in."""
    for index in range(len(RELIABILITY_BIN_EDGES) - 2):
        if probability < RELIABILITY_BIN_EDGES[index + 1]:
            return index
    return len(RELIABILITY_BIN_EDGES) - 2


def _calibration_fields(
    evals: Sequence[Evaluation], facts: Mapping[EvaluationKey, CellFacts] | None
) -> dict[str, float | int | list[ReliabilityBin] | None]:
    """The predictor's own forecast grant count, its reliability table, and the Murphy terms.

    Over the events of the gradings ``in_sample_grant_rate`` reads — every
    grading carrying a Brier score and :class:`CellFacts` — each event entering
    **once**: its forecast is the mean, over those gradings, of the scored
    prediction's ``probability``, and its outcome is the binary target
    (``CellFacts.granted``) that probability is scored against. Gradings of one
    prediction run share a probability, so the mean matters only where a block
    holds gradings of two runs of one event.

    ``grants_forecast`` is the sum of those forecasts, the count the predictor's
    own probabilities expected, to read against ``grants_forecast_realized``
    over the same ``grants_forecast_scored`` events. Every registered bin is
    listed, empty ones included, so a table has one shape on every block; a bin
    under :data:`MIN_EVENTS_FOR_RELIABILITY` events carries its counts and no
    rate. ``forecast_reliability`` and ``forecast_resolution`` are the Murphy
    terms of that binning over every event (each bin's forecast taken at the
    bin's mean), null under the same minimum on the block.
    """
    if facts is None:
        return {}
    by_event: dict[tuple[str, str], list[CellFacts]] = defaultdict(list)
    for ev in evals:
        fact = facts.get(_evaluation_key(ev))
        if ev.brier_score is not None and fact is not None:
            by_event[(ev.case_id, ev.event_id)].append(fact)
    if not by_event:
        return {}
    pairs = [
        (sum(fact.probability for fact in group) / len(group), group[0].granted)
        for group in by_event.values()
    ]
    members: list[list[tuple[float, int]]] = [[] for _ in RELIABILITY_BIN_EDGES[:-1]]
    for probability, granted in pairs:
        members[reliability_bin_index(probability)].append((probability, granted))
    bins: list[ReliabilityBin] = []
    for index, bin_members in enumerate(members):
        printable = len(bin_members) >= MIN_EVENTS_FOR_RELIABILITY
        grants = sum(granted for _, granted in bin_members)
        bins.append(
            ReliabilityBin(
                lower=RELIABILITY_BIN_EDGES[index],
                upper=RELIABILITY_BIN_EDGES[index + 1],
                events=len(bin_members),
                grants=grants,
                mean_probability=(
                    sum(p for p, _ in bin_members) / len(bin_members) if printable else None
                ),
                observed_granted_rate=grants / len(bin_members) if printable else None,
            )
        )
    total = len(pairs)
    realized = sum(granted for _, granted in pairs)
    fields: dict[str, float | int | list[ReliabilityBin] | None] = {
        "grants_forecast": sum(probability for probability, _ in pairs),
        "grants_forecast_scored": total,
        "grants_forecast_realized": realized,
        "reliability_bins": bins,
    }
    if total >= MIN_EVENTS_FOR_RELIABILITY:
        base = realized / total
        reliability = 0.0
        resolution = 0.0
        for bin_members in members:
            if not bin_members:
                continue
            mean = sum(p for p, _ in bin_members) / len(bin_members)
            observed = sum(g for _, g in bin_members) / len(bin_members)
            reliability += len(bin_members) * (mean - observed) ** 2
            resolution += len(bin_members) * (observed - base) ** 2
        fields.update(
            forecast_reliability=reliability / total,
            forecast_resolution=resolution / total,
        )
    return fields


def _vote_floor_fields(votes: Sequence[VoteScore]) -> dict[str, float]:
    """The two vote floors over exactly ``mean_vote_accuracy``'s gradings, and the lift.

    Null unless **every** vote-scored grading carries both floors, so each
    floor is read over the identical gradings, with the identical panel
    weights, as the figure it is the floor of: a partial floor would be an
    unpaired difference, which is not a lift. ``vote_accuracy_lift`` is the
    figure minus the stronger of the two floors on these gradings, chosen
    afresh in every stratum rather than carried over from another population;
    taking the larger after the fact can only raise the floor, so it biases
    the lift toward zero, against a claim of skill.
    """
    if not votes:
        return {}
    unanimity = [v.unanimity for v in votes if v.unanimity is not None]
    alignment = [v.majority_alignment for v in votes if v.majority_alignment is not None]
    if len(unanimity) != len(votes) or len(alignment) != len(votes):
        return {}
    model = sum(v.model for v in votes) / len(votes)
    floors = (sum(unanimity) / len(votes), sum(alignment) / len(votes))
    return {
        "unanimity_vote_accuracy": floors[0],
        "majority_alignment_vote_accuracy": floors[1],
        "vote_accuracy_lift": model - max(floors),
    }


def _alignment_fields(
    evals: Sequence[Evaluation],
    cells: Sequence[CellSkill | None],
    voted: Sequence[Evaluation],
    votes: Sequence[VoteScore],
) -> dict[str, float | int]:
    """Baselines 3 and 4 over the gradings each reads, each paired with the forecasts' own figure.

    Each baseline runs over its own population — the gradings with a
    pre-registered reading (:func:`fedcourtsai.pipeline.alignment_board.read_cell`)
    — and the forecasts' figure beside it is taken over exactly those gradings,
    so the pair is a paired comparison wherever the population is a subset of
    the stratum's. A decision graded at several moments or by several panels
    carries one baseline reading per grading, so each population's sample size
    is its distinct decisions, published beside it. Nothing while no grading
    has a reading.
    """
    fields: dict[str, float | int] = {}
    read = [
        (ev, c)
        for ev, c in zip(evals, cells, strict=True)
        if c is not None and c.alignment_baseline is not None
    ]
    if read:
        n = len(read)
        fields.update(
            alignment_score_cells=n,
            alignment_score_events=len({(ev.case_id, ev.event_id) for ev, _ in read}),
            alignment_score_brier=sum(c.alignment_baseline or 0.0 for _, c in read) / n,
            alignment_score_model_brier=sum(c.brier for _, c in read) / n,
            alignment_fit_replay_share=sum(c.alignment_fit_replay_share or 0.0 for _, c in read)
            / n,
        )
    with_baseline = [(ev, v) for ev, v in zip(voted, votes, strict=True) if v.alignment is not None]
    if with_baseline:
        n = len(with_baseline)
        fields.update(
            alignment_vote_cells=n,
            alignment_vote_events=len({(ev.case_id, ev.event_id) for ev, _ in with_baseline}),
            alignment_vote_accuracy=sum(v.alignment or 0.0 for _, v in with_baseline) / n,
            alignment_vote_model_accuracy=sum(v.model for _, v in with_baseline) / n,
        )
    return fields


def _floor_fields(
    evals: Sequence[Evaluation],
    skills: Mapping[EvaluationKey, CellSkill],
    facts: Mapping[EvaluationKey, CellFacts] | None,
) -> dict[str, float | int | None]:
    """The per-event accuracy, realized always-deny floor, lifts, and grant counts.

    All over the **accuracy population** — the cells with a non-null
    ``correct``. Three gates, each leaving fields null rather than computing
    them on a different population:

    - ``accuracy_events_scored`` and ``event_accuracy`` need no facts. Each
      event enters once, and ``event_accuracy`` (with every ``event_*`` field)
      is null where a block's gradings of one event disagree on ``correct``.
    - An **interim** block takes its floor and lifts from
      :func:`_interim_floor_fields`, which reads :attr:`CellSkill.deny_correct`
      under the same two gates as the cert floor below, and nothing else here.
    - Everything else needs :class:`CellFacts` on **every** accuracy cell:
      partial coverage would run the floor over fewer cells than ``accuracy``.
      In practice coverage fails only on a non-cert stage, which carries none.
    - The floor and both lifts further need every accuracy cell's stamped
      ``correct`` to reproduce against the committed outcome
      (``CellFacts.recomputed_correct``). A grading stamped against an outcome
      since corrected would otherwise sit beside a floor read off the current
      one — an unpaired difference, which is not a lift.

    ``grants_expected`` sums one strictly-prior band rate per event: the
    ``segment_base_rate`` of the event's gradings the prior-Term skill column
    admits (a :class:`CellSkill` with a prior baseline), averaged over them, so
    a panel of three enters an event once. ``grants_realized_expected_scored``
    counts the grant-family events among exactly those events, so the expected
    and realized counts are quoted over one event set.
    """
    scored = [ev for ev in evals if ev.correct is not None]
    if not scored:
        return {}
    per_event: dict[tuple[str, str], set[int]] = defaultdict(set)
    for ev in scored:
        per_event[(ev.case_id, ev.event_id)].add(ev.correct or 0)
    event_consistent = all(len(values) == 1 for values in per_event.values())
    event_accuracy = (
        sum(next(iter(values)) for values in per_event.values()) / len(per_event)
        if event_consistent
        else None
    )
    fields: dict[str, float | int | None] = {
        "accuracy_events_scored": len(per_event),
        "event_accuracy": event_accuracy,
    }
    fields.update(_interim_floor_fields(scored, skills, per_event, event_accuracy))
    if facts is None:
        return fields
    present = [facts.get(_evaluation_key(ev)) for ev in scored]
    paired = [(ev, fact) for ev, fact in zip(scored, present, strict=True) if fact is not None]
    if len(paired) != len(scored):
        return fields

    event_facts = {(ev.case_id, ev.event_id): fact for ev, fact in paired}
    granted_events = {key for key, fact in event_facts.items() if fact.grant_family}
    rates: dict[tuple[str, str], list[float]] = defaultdict(list)
    for ev in scored:
        skill = skills.get(_evaluation_key(ev))
        if (
            skill is not None
            and skill.prior_term_baseline is not None
            and ev.segment_base_rate is not None
        ):
            rates[(ev.case_id, ev.event_id)].append(ev.segment_base_rate)
    fields.update(
        grants_realized=len(granted_events),
        grants_expected=(
            sum(sum(event_rates) / len(event_rates) for event_rates in rates.values())
            if rates
            else None
        ),
        grants_expected_scored=len(rates),
        grants_realized_expected_scored=len(granted_events & rates.keys()),
    )

    if any(fact.recomputed_correct != ev.correct for ev, fact in paired):
        return fields
    accuracy = sum(ev.correct or 0 for ev in scored) / len(scored)
    always_deny = sum(fact.always_deny_correct for _, fact in paired) / len(paired)
    fields.update(always_deny_accuracy=always_deny, accuracy_lift=accuracy - always_deny)
    if event_accuracy is not None:
        # The outcome is the event's, so every grading of it shares this bit.
        event_always_deny = sum(fact.always_deny_correct for fact in event_facts.values()) / len(
            event_facts
        )
        fields.update(
            event_always_deny_accuracy=event_always_deny,
            event_accuracy_lift=event_accuracy - event_always_deny,
        )
    return fields


def _interim_floor_fields(
    scored: Sequence[Evaluation],
    skills: Mapping[EvaluationKey, CellSkill],
    per_event: Mapping[tuple[str, str], set[int]],
    event_accuracy: float | None,
) -> dict[str, float | int | None]:
    """The constant-``denied`` floor and lifts of an interim block, or nothing.

    The interim reading of the cert floor, under its two gates: every
    accuracy-scored cell must carry the floor fact (:attr:`CellSkill.deny_correct`,
    which only an interim cell does, so a cert block yields nothing here and
    takes its floor from :class:`CellFacts`), and every stamped ``correct``
    must reproduce against the committed outcome. Either failing leaves the
    fields null rather than computing a floor over fewer cells than
    ``accuracy`` or beside a superseded outcome.
    """
    cells = [skills.get(_evaluation_key(ev)) for ev in scored]
    if any(cell is None or cell.deny_correct is None for cell in cells):
        return {}
    paired = [(ev, cell) for ev, cell in zip(scored, cells, strict=True) if cell is not None]
    if any(cell.recomputed_correct != ev.correct for ev, cell in paired):
        return {}
    accuracy = sum(ev.correct or 0 for ev in scored) / len(scored)
    always_deny = sum(cell.deny_correct or 0 for _, cell in paired) / len(paired)
    fields: dict[str, float | int | None] = {
        "always_deny_accuracy": always_deny,
        "accuracy_lift": accuracy - always_deny,
    }
    if event_accuracy is not None:
        # The outcome is the event's, but the reading a cell is scored on is its
        # prediction's label, so the per-event floor needs the gradings to agree.
        by_event: dict[tuple[str, str], set[int]] = defaultdict(set)
        for ev, cell in paired:
            by_event[(ev.case_id, ev.event_id)].add(cell.deny_correct or 0)
        if all(len(values) == 1 for values in by_event.values()):
            event_always_deny = sum(next(iter(v)) for v in by_event.values()) / len(per_event)
            fields.update(
                event_always_deny_accuracy=event_always_deny,
                event_accuracy_lift=event_accuracy - event_always_deny,
            )
    return fields


def _qualifies(evaluation: Evaluation) -> bool:
    """Whether a forward grading carries both an accuracy and a Brier score.

    The paired figure's unit: a counted forward cell qualifies through a
    grading that scores both rank keys, so every engine's paired aggregate
    takes its accuracy and its mean Brier over one set of gradings.
    """
    return evaluation.correct is not None and evaluation.brier_score is not None


def _paired_rank_key(
    predictor_id: str, forward: LeaderboardStratum | None
) -> tuple[float, float, str]:
    """Forward accuracy (highest first), forward mean Brier (lowest first), then id.

    Read over the paired events, where every ranked engine is scored on the
    same events, so neither key compares two event sets. There is no
    retrospective tie-break: retrospective cells are not paired. No skill
    column is a key — the realized-Term one scores against a rate no predictor
    could have known in-season, and the in-sample one contains the scored
    case's own outcome.
    """
    accuracy = (
        forward.accuracy if forward is not None and forward.accuracy is not None else _NO_ACCURACY
    )
    brier = (
        forward.mean_brier_score
        if forward is not None and forward.mean_brier_score is not None
        else _NO_BRIER
    )
    return (-accuracy, brier, predictor_id)


def _paired(  # noqa: PLR0913 - one keyword per per-cell reading the figure lists
    cells: Sequence[tuple[Evaluation, Stratum]],
    skills: Mapping[EvaluationKey, CellSkill],
    facts: Mapping[EvaluationKey, CellFacts] | None,
    cell_windows: Mapping[EvaluationKey, CountingWindow],
    *,
    frozen: bool,
    ranked: bool,
    vote_scores: Mapping[EvaluationKey, VoteScore] | None = None,
    sides: Mapping[EvaluationKey, CellSides] | None = None,
    provisioning: Mapping[EvaluationKey, Provisioning] | None = None,
    merits: Mapping[EvaluationKey, MeritsForecast] | None = None,
    merits_cuts: MeritsCutsInput | None = None,
) -> PairedEvents | None:
    """A population's paired-event figure, or ``None`` while no engine qualifies.

    **The engines.** Every predictor holding at least one qualifying cell — a
    counted forward cell graded with both an accuracy and a Brier score
    (:func:`_qualifies`) — and, on a frozen build, a counting window neither
    closed nor revoked (:func:`fedcourtsai.process_version.is_retired`). A
    retired predictor keeps its pooled entry and its cut, unranked.

    **The paired events.** The events on which every engine holds a qualifying
    cell, from any window. Pairing never reads the salience band: no rank key
    uses a band anchor, so a band condition would only shrink and select the
    set. Each engine's figure is :func:`_aggregate` over its qualifying
    gradings on those events, and its ``unpaired_events`` are its qualifying
    events outside them.

    **Bands.** Where ``facts`` covers any paired cell (cert populations), each
    paired event is filed under the band key of its earliest qualifying cell by
    harness clock, across the engines — under
    :data:`fedcourtsai.schemas.NO_BAND_KEY` where none of its cells carries
    facts, so the filing sums to the paired events — and an event whose
    engines' cells carry different band keys counts in ``band_mismatches``.
    Each engine's ``by_band`` aggregates its paired gradings under that one
    filing, so every engine's per-band figure is over the same events: the
    per-band reading.

    **Ranks** (``ranked`` only, and only while the paired set is non-empty):
    :func:`_paired_rank_key` over each engine's paired aggregate. One engine
    pairs with itself — its paired events are its own qualifying events — and
    ranks 1.
    """
    qualifying: dict[str, dict[tuple[str, str], list[Evaluation]]] = defaultdict(
        lambda: defaultdict(list)
    )
    for ev, stratum in cells:
        if stratum == FORWARD and _qualifies(ev):
            qualifying[ev.predictor_id][(ev.case_id, ev.event_id)].append(ev)
    engines = sorted(pid for pid in qualifying if not (frozen and is_retired(pid)))
    if not engines:
        return None
    paired = set.intersection(*(set(qualifying[pid]) for pid in engines))
    filing, mismatches = _band_filing(
        {event: [ev for pid in engines for ev in qualifying[pid][event]] for event in paired},
        facts,
    )
    entries: list[PairedEngine] = []
    for pid in engines:
        gradings = [ev for event in sorted(paired) for ev in qualifying[pid][event]]
        windows: dict[CountingWindow, int] = defaultdict(int)
        banded: dict[str, list[Evaluation]] = defaultdict(list)
        for ev in gradings:
            if (window := cell_windows.get(_evaluation_key(ev))) is not None:
                windows[window] += 1
            if filing:
                banded[filing[(ev.case_id, ev.event_id)]].append(ev)
        entries.append(
            PairedEngine(
                predictor_id=pid,
                forward=_aggregate(gradings, skills, facts, vote_scores=vote_scores),
                windows=composition(windows),
                by_band={
                    band: figure
                    for band in sorted(banded)
                    if (figure := _aggregate(banded[band], skills, facts, vote_scores=vote_scores))
                    is not None
                },
                boundaries=_boundary_counts(gradings, sides),
                unpaired_events=len(set(qualifying[pid]) - paired),
                self_provisioning=_provisioning_count(gradings, provisioning),
            )
        )
    if ranked and paired:
        entries.sort(key=lambda entry: _paired_rank_key(entry.predictor_id, entry.forward))
        for position, entry in enumerate(entries, start=1):
            entry.rank = position
    by_band: dict[str, int] = defaultdict(int)
    for band in filing.values():
        by_band[band] += 1
    return PairedEvents(
        predictors=engines,
        events=len(paired),
        by_band=dict(sorted(by_band.items())),
        band_mismatches=mismatches,
        entries=entries,
        common_record=_common_record(
            qualifying, paired, entries, skills, facts, vote_scores, provisioning
        ),
        engine_mean=_engine_mean(qualifying, engines, paired, facts, merits),
        amicus_line=_amicus_line(qualifying, engines, paired, facts),
        merits_cuts=_merits_cuts_line(qualifying, engines, paired, merits, merits_cuts),
    )


@dataclass(frozen=True)
class MeritsCutsInput:
    """The committed merits-cuts fit and the lookback window its lines pool under."""

    fit: MeritsCutsFit
    lookback_terms: int = 0


def _merits_cuts_line(
    qualifying: Mapping[str, Mapping[tuple[str, str], Sequence[Evaluation]]],
    engines: Sequence[str],
    paired: Collection[tuple[str, str]],
    merits: Mapping[EvaluationKey, MeritsForecast] | None,
    cuts: MeritsCutsInput | None,
) -> MeritsCutsReference | None:
    """The merits-cuts reference lines over the paired events, or ``None``.

    The registered rule (``fedcourtsai.merits_cuts``, dated in
    ``docs/freeze-record.md``). An event enters where every engine's every
    qualifying grading carries a scored merits prediction and outcome, the fit
    classes its case, and the unsplit pool meets the rule's minimum; a fit
    written under another rule name draws no line. Its grant
    Term is the fit's for the case, and its forecast Term the October Term of
    the earliest of those predictions by harness clock, so every engine's
    forecast was made no earlier than the judgments the lines pool.
    """
    if merits is None or cuts is None or cuts.fit.rule != merits_cut_rule.MERITS_CUTS_RULE:
        return None
    classed = {case.case_id: case for case in cuts.fit.cases}
    rows: list[
        tuple[dict[str, float], int, float, dict[MeritsCut, merits_cut_rule.MeritsCutForecast]]
    ] = []
    for event in sorted(paired):
        case = classed.get(event[0])
        gradings = [ev for pid in engines for ev in qualifying[pid][event]]
        read = [merits.get(_evaluation_key(ev)) for ev in gradings]
        if case is None or not read or any(forecast is None for forecast in read):
            continue
        forecasts = [forecast for forecast in read if forecast is not None]
        made = min(forecast.prediction.created_at for forecast in forecasts)
        lines: dict[MeritsCut, merits_cut_rule.MeritsCutForecast] = {}
        for cut in merits_cut_rule.MERITS_CUTS:
            line = merits_cut_rule.forecast(
                cuts.fit,
                cut=cut,
                key=case.court_below if cut == "court_below" else case.united_states,
                grant_term=case.term,
                forecast_term=october_term_year(made.date()),
                lookback_terms=cuts.lookback_terms,
            )
            if line is not None:
                lines[cut] = line
        if len(lines) != len(merits_cut_rule.MERITS_CUTS):
            continue
        by_engine: dict[str, float] = {}
        for pid in engines:
            own = [
                merits[_evaluation_key(ev)].prediction.probability for ev in qualifying[pid][event]
            ]
            by_engine[pid] = sum(own) / len(own)
        rows.append(
            (
                by_engine,
                forecasts[0].outcome.actual_granted,
                lines["court_below"].unsplit_rate,
                lines,
            )
        )
    if not rows:
        return None

    def cut_line(cut: MeritsCut) -> MeritsCutLine:
        return MeritsCutLine(
            brier=sum((lines[cut].rate - target) ** 2 for _, target, _, lines in rows) / len(rows),
            disturbed_forecast=sum(lines[cut].rate for _, _, _, lines in rows),
            fallback_events=sum(
                1 for _, _, _, lines in rows if lines[cut].basis == "unsplit-fallback"
            ),
        )

    return MeritsCutsReference(
        rule=cuts.fit.rule,
        events=len(rows),
        left_out=len(paired) - len(rows),
        disturbed=sum(target for _, target, _, _ in rows),
        unsplit_brier=sum((unsplit - target) ** 2 for _, target, unsplit, _ in rows) / len(rows),
        court_below=cut_line("court_below"),
        united_states=cut_line("united_states"),
        engine_brier={
            pid: sum((by_engine[pid] - target) ** 2 for by_engine, target, _, _ in rows) / len(rows)
            for pid in engines
        },
    )


def _amicus_line(
    qualifying: Mapping[str, Mapping[tuple[str, str], Sequence[Evaluation]]],
    engines: Sequence[str],
    paired: Collection[tuple[str, str]],
    facts: Mapping[EvaluationKey, CellFacts] | None,
) -> AmicusLineReference | None:
    """The amicus-adjusted reference line over the paired events, or ``None``.

    The registered rule (``fedcourtsai.amicus_line``, dated in
    ``docs/freeze-record.md``). An event's forecast is the stamped
    ``amicus_line_rate`` of its earliest qualifying grading by harness clock,
    the cell :func:`_band_filing` files its band under, and the band rate
    beside it is that grading's risk-set ``segment_base_rate``. An event enters
    only where every paired engine's every qualifying grading carries facts
    and a stamped line rate equal to the one its committed scored prediction
    froze, and that earliest grading a risk-set band rate;
    the rest are counted in ``left_out``. Each engine's forecast on an event is
    the mean of its qualifying gradings' probabilities, as on the
    mean-of-engines line. ``None`` with no facts or no such event.
    """
    if facts is None:
        return None
    rows: list[tuple[float, float, dict[str, float], int]] = []
    fallbacks = mismatches = 0
    by_arm: dict[str, int] = defaultdict(int)
    for event in sorted(paired):
        gradings = [ev for pid in engines for ev in qualifying[pid][event]]
        found = [(ev, facts.get(_evaluation_key(ev))) for ev in gradings]
        cells = [(ev, fact) for ev, fact in found if fact is not None]
        if len(cells) != len(found) or any(
            ev.amicus_line_rate is None or fact.amicus_arm is None or not fact.amicus_rate_agrees
            for ev, fact in cells
        ):
            continue
        first, first_fact = min(cells, key=lambda cell: (cell[1].clock, cell[1].band_key))
        line_rate, arm = first.amicus_line_rate, first_fact.amicus_arm
        if (
            line_rate is None
            or arm is None
            or first.segment_base_rate is None
            or first.base_rate_basis != "risk_set"
        ):
            continue
        forecasts = {
            pid: sum(facts[_evaluation_key(ev)].probability for ev in qualifying[pid][event])
            / len(qualifying[pid][event])
            for pid in engines
        }
        rows.append((line_rate, first.segment_base_rate, forecasts, first_fact.granted))
        by_arm[arm] += 1
        fallbacks += first_fact.amicus_fallback
        mismatches += len({fact.amicus_arm for _, fact in cells}) > 1
    if not rows:
        return None
    return AmicusLineReference(
        rule=AMICUS_LINE_RULE,
        events=len(rows),
        left_out=len(paired) - len(rows),
        grants=sum(target for *_, target in rows),
        grants_forecast=sum(line for line, *_ in rows),
        brier=sum((line - target) ** 2 for line, _, _, target in rows) / len(rows),
        band_brier=sum((band - target) ** 2 for _, band, _, target in rows) / len(rows),
        engine_brier={
            pid: sum((forecasts[pid] - target) ** 2 for _, _, forecasts, target in rows) / len(rows)
            for pid in engines
        },
        by_arm=dict(sorted(by_arm.items())),
        fallback_events=fallbacks,
        arm_mismatches=mismatches,
    )


def _engine_mean(
    qualifying: Mapping[str, Mapping[tuple[str, str], Sequence[Evaluation]]],
    engines: Sequence[str],
    paired: Collection[tuple[str, str]],
    facts: Mapping[EvaluationKey, CellFacts] | None,
    merits: Mapping[EvaluationKey, MeritsForecast] | None = None,
) -> EngineMeanReference | None:
    """The mean-of-engines reference line over the paired events, or ``None``.

    Each engine's forecast on an event is the mean of its qualifying gradings'
    scored-prediction probability; the reference is the unweighted mean of
    those across ``engines``, scored per event against the binary target
    beside each engine's own per-event Brier. A cert cell's probability and
    target are its :class:`CellFacts`; a merits cell's are its
    :class:`MeritsForecast`. An event enters only where every one of those
    gradings carries one or the other, so every figure is over one event set.
    ``None`` with fewer than two engines (one engine's mean is itself), with
    neither mapping, or with no such event.

    The vote line (:func:`_majority_vote_line`) is over the merits events
    among them on which every engine's qualifying gradings name **one** scored
    run: an engine graded on two runs of one event has two vote blocks and no
    single ballot, so the event stays in the Brier figures, where its
    probabilities average, and out of the vote line.
    """
    if (facts is None and merits is None) or len(engines) < 2:
        return None
    rows: list[tuple[dict[str, float], int]] = []
    ballots: list[tuple[dict[str, Prediction], Outcome]] = []
    for event in sorted(paired):
        forecasts: dict[str, float] = {}
        target: int | None = None
        scored: dict[str, Prediction] = {}
        runs: dict[str, set[str]] = defaultdict(set)
        outcome: Outcome | None = None
        for pid in engines:
            points: list[tuple[float, int]] = []
            for ev in qualifying[pid][event]:
                key = _evaluation_key(ev)
                fact = facts.get(key) if facts is not None else None
                forecast = merits.get(key) if merits is not None else None
                if fact is not None:
                    points.append((fact.probability, fact.granted))
                elif forecast is not None:
                    points.append(
                        (forecast.prediction.probability, forecast.outcome.actual_granted)
                    )
                    scored.setdefault(pid, forecast.prediction)
                    runs[pid].add(forecast.prediction.run_id)
                    outcome = forecast.outcome
            if len(points) != len(qualifying[pid][event]):
                break
            forecasts[pid] = sum(probability for probability, _ in points) / len(points)
            target = points[0][1]
        else:
            if target is not None:
                rows.append((forecasts, target))
                one_run_each = all(len(runs[pid]) == 1 for pid in engines)
                if outcome is not None and one_run_each:
                    ballots.append((scored, outcome))
    if not rows:
        return None
    means = [sum(forecasts.values()) / len(forecasts) for forecasts, _ in rows]
    vote_events, vote_accuracy, engine_vote_accuracy = _majority_vote_line(engines, ballots)
    return EngineMeanReference(
        events=len(rows),
        grants=sum(target for _, target in rows),
        grants_forecast=sum(means),
        brier=sum((mean - target) ** 2 for mean, (_, target) in zip(means, rows, strict=True))
        / len(rows),
        engine_brier={
            pid: sum((forecasts[pid] - target) ** 2 for forecasts, target in rows) / len(rows)
            for pid in engines
        },
        vote_events=vote_events,
        vote_accuracy=vote_accuracy,
        engine_vote_accuracy=engine_vote_accuracy,
    )


#: The fewest paired engines the majority vote call is built over. With two a
#: majority is unanimity, whose hits are a subset of each engine's own.
MAJORITY_CALL_MIN_ENGINES: Final = 3


def majority_votes(predictions: Sequence[Prediction]) -> list[JusticeVote]:
    """For each Justice, the vote value more than half of ``predictions`` called.

    A prediction's call for a Justice is the one
    :func:`fedcourtsai.pipeline.evaluate.bench_vote_accuracy` reads: names go
    through :func:`fedcourtsai.pipeline.justices.normalize_justice_name`, and a
    Justice named twice with different votes has no call. A Justice no value
    carries a majority for is left out, which the bench rule scores as a miss.
    """
    calls: list[dict[str, VoteValue | None]] = []
    for prediction in predictions:
        own: dict[str, VoteValue | None] = {}
        for vote in prediction.votes:
            name = normalize_justice_name(vote.justice)
            if name is None:
                continue
            own[name] = vote.vote if own.get(name, vote.vote) == vote.vote else None
        calls.append(own)
    majority: list[JusticeVote] = []
    for justice in sorted({name for own in calls for name in own}):
        counts: dict[VoteValue, int] = defaultdict(int)
        for own in calls:
            value = own.get(justice)
            if value is not None:
                counts[value] += 1
        for value, count in counts.items():
            if 2 * count > len(predictions):
                majority.append(JusticeVote(justice=justice, vote=value))
    return majority


def _majority_vote_line(
    engines: Sequence[str], ballots: Sequence[tuple[Mapping[str, Prediction], Outcome]]
) -> tuple[int | None, float | None, dict[str, float] | None]:
    """The reference's vote line: its event count, its accuracy, and each engine's.

    Over the ballots whose outcome the bench rule scores (a declared merits
    moment with a complete vote record), the majority call
    (:func:`majority_votes`) is scored exactly as each engine's own vote block
    is, on the same events. All ``None`` while no ballot is scorable, and with
    fewer than three engines: with two the call needs both, so it can never
    score above the weaker of them and the comparison would be decided by
    arithmetic.

    Each figure is a mean **per event**, one ballot an engine; a stratum's
    ``mean_vote_accuracy`` is grading-weighted and is a different average.
    """
    if len(engines) < MAJORITY_CALL_MIN_ENGINES:
        return None, None, None
    scores: list[tuple[float, dict[str, float]]] = []
    for scored, outcome in ballots:
        own = {pid: bench_vote_accuracy(scored[pid], outcome) for pid in engines}
        first = scored[engines[0]]
        reference = bench_vote_accuracy(
            first.model_copy(update={"votes": majority_votes([scored[pid] for pid in engines])}),
            outcome,
        )
        if reference is None or any(score is None for score in own.values()):
            continue
        scores.append((reference, {pid: score for pid, score in own.items() if score is not None}))
    if not scores:
        return None, None, None
    return (
        len(scores),
        sum(reference for reference, _ in scores) / len(scores),
        {pid: sum(own[pid] for _, own in scores) / len(scores) for pid in engines},
    )


def _common_record(
    qualifying: Mapping[str, Mapping[tuple[str, str], Sequence[Evaluation]]],
    paired: set[tuple[str, str]],
    entries: Sequence[PairedEngine],
    skills: Mapping[EvaluationKey, CellSkill],
    facts: Mapping[EvaluationKey, CellFacts] | None,
    vote_scores: Mapping[EvaluationKey, VoteScore] | None,
    provisioning: Mapping[EvaluationKey, Provisioning] | None,
) -> CommonRecordReading | None:
    """The paired figure over the events no engine's log shows a filing fetch on.

    An event enters only where every engine's every paired grading on it reads
    ``none`` (:func:`cell_provisioning`): a reach, a target-blind fetch, an
    unread log or a cell missing from the reading all keep the event out, so
    the set errs toward excluding an event rather than admitting one whose
    information set the logs cannot vouch for. Each engine's figure is
    :func:`_aggregate` over its paired gradings on those events, in the paired
    figure's order. ``None`` when no reading was supplied.
    """
    if provisioning is None:
        return None
    common = {
        event
        for event in paired
        if all(
            provisioning.get(_evaluation_key(ev)) == "none"
            for entry in entries
            for ev in qualifying[entry.predictor_id][event]
        )
    }
    return CommonRecordReading(
        events=len(common),
        entries=[
            CommonRecordEngine(
                predictor_id=entry.predictor_id,
                forward=_aggregate(
                    [
                        ev
                        for event in sorted(common)
                        for ev in qualifying[entry.predictor_id][event]
                    ],
                    skills,
                    facts,
                    vote_scores=vote_scores,
                ),
            )
            for entry in entries
        ],
    )


def _band_filing(
    paired: Mapping[tuple[str, str], Sequence[Evaluation]],
    facts: Mapping[EvaluationKey, CellFacts] | None,
) -> tuple[dict[tuple[str, str], str], int]:
    """Each paired event's band key, and how many events' cells disagree on it.

    The band of the event's earliest qualifying cell by harness clock;
    :data:`fedcourtsai.schemas.NO_BAND_KEY` where none of its cells carries
    facts. Empty — no filing at all — where no paired cell carries facts: a
    non-cert population has no band.
    """
    if facts is None or not any(
        _evaluation_key(ev) in facts for gradings in paired.values() for ev in gradings
    ):
        return {}, 0
    filing: dict[tuple[str, str], str] = {}
    mismatches = 0
    for event, gradings in paired.items():
        filed = [fact for ev in gradings if (fact := facts.get(_evaluation_key(ev))) is not None]
        if not filed:
            filing[event] = NO_BAND_KEY
            continue
        filing[event] = min(filed, key=lambda fact: (fact.clock, fact.band_key)).band_key
        if len({fact.band_key for fact in filed}) > 1:
            mismatches += 1
    return filing, mismatches


def _by_band(
    evals: Sequence[Evaluation],
    skills: Mapping[EvaluationKey, CellSkill],
    facts: Mapping[EvaluationKey, CellFacts] | None,
    *,
    vote_scores: Mapping[EvaluationKey, VoteScore] | None = None,
) -> dict[str, LeaderboardStratum] | None:
    """The forward stratum cut by frozen salience band, or ``None``.

    Built from the same cells and skill terms as the ``forward`` block it
    partitions, so each band is an ordinary :func:`_aggregate`. A cell with no
    facts files under :data:`fedcourtsai.schemas.NO_BAND_KEY` rather than
    dropping out, so the blocks' ``evaluations`` always sum to the stratum's.
    ``None`` without cells, or where none of them carries facts — a non-cert
    stage, which has no band, or a board built without facts at all.
    """
    if facts is None or not any(_evaluation_key(ev) in facts for ev in evals):
        return None
    groups: dict[str, list[Evaluation]] = defaultdict(list)
    for ev in evals:
        fact = facts.get(_evaluation_key(ev))
        groups[fact.band_key if fact is not None else NO_BAND_KEY].append(ev)
    return {
        key: stratum
        for key in sorted(groups)
        if (stratum := _aggregate(groups[key], skills, facts, vote_scores=vote_scores)) is not None
    }


def _by_link(
    evals: Sequence[Evaluation],
    skills: Mapping[EvaluationKey, CellSkill],
    facts: Mapping[EvaluationKey, CellFacts] | None,
    *,
    vote_scores: Mapping[EvaluationKey, VoteScore] | None = None,
) -> dict[str, LeaderboardStratum] | None:
    """The forward stratum cut by frozen ``Vide`` link, or ``None``.

    The :func:`_by_band` construction over :attr:`CellFacts.link_key`: the same
    cells and skill terms as the ``forward`` block, a cell with no facts filed
    under :data:`fedcourtsai.schemas.NO_LINK_KEY` so the blocks' ``evaluations``
    sum to the stratum's, and ``None`` where no cell carries facts.
    """
    if facts is None or not any(_evaluation_key(ev) in facts for ev in evals):
        return None
    groups: dict[str, list[Evaluation]] = defaultdict(list)
    for ev in evals:
        fact = facts.get(_evaluation_key(ev))
        groups[fact.link_key if fact is not None else NO_LINK_KEY].append(ev)
    return {
        key: stratum
        for key in sorted(groups)
        if (stratum := _aggregate(groups[key], skills, facts, vote_scores=vote_scores)) is not None
    }


def coverage_shortfalls(
    covered: int, entries: Sequence[LeaderboardEntry | LeaderboardStageEntry]
) -> list[tuple[LeaderboardEntry | LeaderboardStageEntry, int]]:
    """Each entry scored on fewer events than its population's union, with that figure.

    ``covered`` is the population's own ``events_scored`` union, as the board
    publishes it. A pooled entry spans every window of its predictor, so one
    union denominates every entry; a shortfall is unequal coverage, which the
    paired figure — not the entries — is there to compare across.
    """
    return [(entry, covered) for entry in entries if entry.events_scored < covered]


def entry_name(
    entry: LeaderboardEntry | LeaderboardStageEntry,
    entries: Sequence[LeaderboardEntry | LeaderboardStageEntry],
) -> str:
    """How a log line names an entry: its ``predictor_id``, plus its window on a cut entry.

    A pooled entry is one per predictor and reads as the id; a ``by_protocol``
    cut entry carries its window, so two windows of one predictor are never
    named alike. ``entries`` is kept for the callers that name an entry
    against its population.
    """
    del entries
    if entry.process_window is not None:
        return f"{entry.predictor_id}@{entry.process_window}"
    return entry.predictor_id


def kendall_tau_b(points: Sequence[tuple[float, float]]) -> float | None:
    """Kendall's tau-b rank correlation of the (x, y) points, or ``None``.

    Tau-b handles ties (big-case scores can repeat): the denominator excludes
    pairs tied on each axis, so a perfectly monotone relationship reads +1 even
    with ties. Returns ``None`` with fewer than two points or when every pair
    ties on one axis (the correlation is undefined). O(n^2), which is ample for a
    cohort-sized set.
    """
    n = len(points)
    if n < 2:
        return None
    n0 = n * (n - 1) // 2
    concordant = discordant = tie_x = tie_y = 0
    for i in range(n):
        xi, yi = points[i]
        for j in range(i + 1, n):
            dx = xi - points[j][0]
            dy = yi - points[j][1]
            if dx == 0:
                tie_x += 1
            if dy == 0:
                tie_y += 1
            if dx != 0 and dy != 0:
                if (dx > 0) == (dy > 0):
                    concordant += 1
                else:
                    discordant += 1
    denominator = math.sqrt((n0 - tie_x) * (n0 - tie_y))
    if denominator == 0:
        return None
    return (concordant - discordant) / denominator


def _scoped_evaluations(
    cases_dir: Path, *, in_scope: Callable[[Evaluation], bool]
) -> list[Evaluation]:
    """The committed evaluations a scope admits, one run per cell per judge.

    The agreement views read the ledger directly rather than through the
    stratified join (they need every big-case read, scored cell or not), so the
    run collapse the join applies is applied here too: a re-graded cell commits
    a second ``evaluation.json`` describing one observation, and counting both
    would enter one judge's read of a case twice into a panel mean and a
    leave-one-out comparison.

    ``in_scope`` runs **first**, so the survivor of the collapse is the newest
    grading the scope admits rather than the newest grading that exists — the
    same ordering ``store.stratify`` uses, which is what keeps the frozen board
    and the frozen agreement views over one set of cells.

    The caller's big-case filter runs **after**, which is the deliberate
    reading of what a re-grade means: a judge that re-graded a cell without
    recording a stakes read has no current read of it, so the cell leaves the
    panel rather than falling back to the read the re-grade superseded.

    Reading the ledger here rather than through ``store.stratify`` means the
    join's two exclusions — the forward-claim rule and the leakage bit — do not
    apply, which is deliberate rather than an omission: both drop a cell from
    *scored performance*, and a stakes read is neither scored nor ranked, so
    excluding on them would shrink a panel to protect a figure they do not
    reach. ``metrics/README.md`` registers the carve-out, and a count here that
    differs from a board count is two populations rather than an error in
    either.

    A **voided** event (``voids.VOIDED_EVENTS``) is the exception, and it is
    dropped here as well: its outcome describes another petition, so a judge's
    stakes read of it was taken across two cases filed under one id, and pooling
    it into the case's panel would mix their reads rather than shrink the panel.
    """
    scoped: list[Evaluation] = []
    for path in sorted(cases_dir.glob("*/*/events/*/evaluations/*/*/*/evaluation.json")):
        # The SCOTUS population only (`store.in_population`), as `store.stratify` reads.
        if not in_population(path.parents[4], SCOTUS_POPULATION):
            continue
        evaluation = read_model(path, Evaluation)
        if voided_reason(evaluation) is None and in_scope(evaluation):
            scoped.append(evaluation)
    return latest_evaluations(scoped)


def big_case_agreement(
    data_root: Path, *, frozen_only: bool = True, by_window: bool = True
) -> dict[SeriesLabel, BigCaseLeaderboard]:
    """Each predictor's big-case rank-agreement with the evaluator panel.

    Deterministic and offline over the committed ledger. For every
    ``(predictor, case, event)`` an evaluator gave a big-case read on, pairs the
    predictor's latest ``big_case_score`` with the **mean** of the panel's
    own reads for that event, then correlates the predictor's ordering
    against the panel's with Kendall's tau-b (:func:`kendall_tau_b`) across the
    scored **cases**. A case carrying several forecast moments contributes one
    point, both sides averaged over its moments: big-caseness is a property of
    the case, so several points from one case would be non-independent
    observations in a correlation that assumes independence, and the count would
    be events wearing the name of cases. Predictors with no comparable case are
    absent from the map (their ``big_case`` stays null).

    Keyed on ``(predictor_id, window label)`` under ``by_window`` — the
    by-protocol cut's key: under ``frozen_only`` each read is filed under the
    counting window of the prediction it read, so a predictor whose counted
    cells span two windows gets a correlation per window, and a case whose
    moments fall in two windows contributes a point to each, from that
    window's moments alone. Without ``by_window`` — the pooled default the
    leaderboard's entries carry — every read of a predictor pools into one
    correlation keyed ``(predictor_id, None)``, one point per case over all its
    moments; an all-versions build is keyed the same way.

    ``frozen_only`` (the default) keeps only cells whose **scored** prediction —
    the run each evaluation's harness stamp names, latest as the legacy
    fallback — is its predictor's counted forecast of the event, and only
    reads whose evaluation carries a harness stamp at or after the instant that
    opened that prediction's counting window, so this
    section defaults to the frozen headline exactly like the score aggregates —
    a shakedown big-case read never rides alongside a frozen-only board, even
    where its event was later re-run frozen. Within
    that scope each judge contributes one read per cell
    (:func:`_scoped_evaluations`), so a re-graded cell cannot weight its own
    judge twice inside the panel mean.
    """
    cases_dir = data_root / "cases"
    if not cases_dir.exists():
        return {}
    # Panel reads keyed per graded prediction run, not per event alone:
    # gradings that straddle a re-prediction judged different artifacts, so
    # each named run pairs with its own panel rather than folding two
    # questions into one mean. On an un-straddled ledger the grouping is
    # identical to a per-event one.
    reads: dict[tuple[Series, str, str, str], tuple[float, list[float]]] = {}
    # Each correlation's composition: the windows a pooled one spans, and the
    # judge rubrics every one draws its panel means from — read counts both.
    pooled_from: dict[Series, dict[CountingWindow, int]] = defaultdict(lambda: defaultdict(int))
    rubrics: dict[Series, dict[tuple[str, str | None], int]] = defaultdict(lambda: defaultdict(int))
    # Every read behind each case's point, for the point's rubric signature.
    point_reads: dict[tuple[Series, str], list[Rubric]] = defaultdict(list)
    for evaluation in _scoped_evaluations(
        cases_dir,
        in_scope=lambda evaluation: not frozen_only or _graded_in_window(cases_dir, evaluation),
    ):
        if evaluation.big_case is None:
            continue
        scored = _scored_prediction(cases_dir, evaluation)
        if scored is None or scored.big_case_score is None:
            continue
        if frozen_only and not _prediction_counts(cases_dir, evaluation, scored):
            continue
        window = window_of(scored.process_version) if frozen_only and by_window else None
        series: Series = (evaluation.predictor_id, window)
        key = (series, evaluation.case_id, evaluation.event_id, scored.run_id)
        _, scores = reads.setdefault(key, (scored.big_case_score, []))
        scores.append(evaluation.big_case.evaluator_score)
        if frozen_only and not by_window:
            read_window = window_of(scored.process_version)
            if read_window is not None:
                pooled_from[series][read_window] += 1
        rubrics[series][rubric_of(evaluation)] += 1
        point_reads[(series, evaluation.case_id)].append(rubric_of(evaluation))

    # Under `by_window` one predictor's reads from two counting windows are two
    # cuts, keyed on the series; two windows sharing a label could not be
    # named apart.
    refuse_shared_labels((series for series, *_ in reads), surface="big-case agreement")

    # Collapsed to the CASE, not the event. Big-caseness is a property of the
    # case — the same dispute is the same size at cert and at merits — so a
    # case carrying several forecast moments would otherwise contribute several
    # *non-independent* points to a rank correlation that treats its inputs as
    # independent, and `cases` would count events while calling them cases.
    per_case: dict[tuple[Series, str], list[tuple[float, float]]] = defaultdict(list)
    for (series, case_id, _event_id, _run_id), (own_score, evaluator_scores) in reads.items():
        engine_mean = sum(evaluator_scores) / len(evaluator_scores)
        per_case[(series, case_id)].append((own_score, engine_mean))

    points: dict[Series, list[PanelPoint]] = defaultdict(list)
    for (series, case_id), moments_read in sorted(
        per_case.items(), key=lambda item: (series_sort_key(item[0][0]), item[0][1])
    ):
        predictor_mean = sum(own for own, _ in moments_read) / len(moments_read)
        engine_mean = sum(panel for _, panel in moments_read) / len(moments_read)
        points[series].append(
            ((predictor_mean, engine_mean), case_id, point_reads[(series, case_id)])
        )

    boards: dict[SeriesLabel, BigCaseLeaderboard] = {}
    for (predictor_id, window), series_points in points.items():
        readings, mixed = signature_readings(series_points)
        pairs = [pair for pair, _, _ in series_points]
        boards[(predictor_id, window_label(window))] = BigCaseLeaderboard(
            rank_agreement=kendall_tau_b(pairs),
            cases=len(pairs),
            windows=composition(pooled_from[(predictor_id, window)]),
            rubrics=rubric_listing(rubrics[(predictor_id, window)]),
            by_signature=readings,
            mixed_signature_points=mixed,
        )
    return boards


def _scored_prediction(cases_dir: Path, evaluation: Evaluation) -> Prediction | None:
    """The prediction this evaluation graded, or ``None``.

    :func:`fedcourtsai.store.scored_prediction` over the record's own fields —
    the same named-run-first join the stratified boards and the stamp use
    (latest by harness clock only as the legacy fallback), so the agreement
    views and the score aggregates read one graded artifact per cell.
    """
    return scored_prediction(
        cases_dir / evaluation.case_id / "events" / evaluation.event_id,
        evaluation.predictor_id,
        evaluation.prediction_run_id,
    )


def _scored_prediction_is_frozen(cases_dir: Path, evaluation: Evaluation) -> bool:
    """Whether the graded prediction is its predictor's counted forecast of the event.

    One definition, shared by both agreement views, so a frozen-only big-case
    board and a frozen-only evaluator board always cover the same cells — the
    partition keys on the *scored prediction's* stamp because the predictor is
    the competitor being ranked, and on the scored run rather than the latest
    so a shakedown grading cannot enter a frozen view when its predictor
    later re-runs the event frozen.
    """
    scored = _scored_prediction(cases_dir, evaluation)
    return scored is not None and _prediction_counts(cases_dir, evaluation, scored)


def _prediction_counts(cases_dir: Path, evaluation: Evaluation, scored: Prediction) -> bool:
    """Whether ``scored`` is its predictor's counted forecast of the graded event."""
    return prediction_counts(
        cases_dir / evaluation.case_id / "events" / evaluation.event_id,
        evaluation.predictor_id,
        scored,
    )


def _graded_in_window(cases_dir: Path, evaluation: Evaluation) -> bool:
    """Whether the grading passes its scored prediction's window timing gate.

    :func:`fedcourtsai.process_version.graded_in_window` over the prediction
    the record graded; a record whose prediction cannot be resolved fails it.
    """
    scored = _scored_prediction(cases_dir, evaluation)
    return scored is not None and graded_in_window(
        evaluation.process_version, scored.process_version
    )


def evaluator_agreement(
    data_root: Path, *, frozen_only: bool = True
) -> dict[str, EvaluatorAgreement]:
    """Each evaluator's big-case rank-agreement with the rest of the panel.

    The grader-side counterpart to :func:`big_case_agreement`, and the check that
    function cannot make: it pairs each *predictor* against the panel mean, which
    is blind to a grader that is uniformly generous or strict, because such a bias
    lands on every predictor that grader scored and cancels out of the ordering.
    Comparing graders to each other is what surfaces it.

    **Leave-one-out.** An evaluator is scored against the mean of the *other*
    evaluators' reads on the events they share — never a panel mean including
    itself, which would correlate it partly with its own read and, on a
    three-judge panel, by a third.

    Shares :func:`big_case_agreement`'s ``frozen_only`` semantics, keyed on the
    *prediction's* stamp, **and its collapse to the case**, so both agreement
    views cover the same cells and can be read side by side. Collapsing only one
    of them would silently break that. It shares the run collapse for the same
    reason and one of its own: a re-graded cell would otherwise enter one
    judge's read twice into its own mean *and* into every peer's leave-one-out
    comparison.
    """
    cases_dir = data_root / "cases"
    if not cases_dir.exists():
        return {}
    # case -> evaluator_id -> every read that evaluator gave on it. One
    # evaluator scores every predictor for an event, and a case may carry
    # several forecast moments, so its read of the *case's* stakes is the mean
    # over both — the quantity a peer's read is comparable to. Keyed on the case
    # rather than the (case, event) pair for the same reason
    # `big_case_agreement` collapses: stakes are a property of the case, so two
    # moments would put two non-independent points into one correlation.
    reads: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    # Each read's (predictor, window) series and judge rubric, per case and
    # evaluator, so the composition and the rubric listing count only the reads
    # that enter a point. The view pools the predictors' windows by design — it
    # compares graders — so it states the series it pools rather than splitting
    # on them.
    origins: dict[str, dict[str, list[tuple[Series, Rubric]]]] = defaultdict(
        lambda: defaultdict(list)
    )
    for evaluation in _scoped_evaluations(
        cases_dir,
        in_scope=lambda evaluation: (
            not frozen_only
            or (
                _graded_in_window(cases_dir, evaluation)
                and _scored_prediction_is_frozen(cases_dir, evaluation)
            )
        ),
    ):
        if evaluation.big_case is None:
            continue
        reads[evaluation.case_id][evaluation.evaluator_id].append(
            evaluation.big_case.evaluator_score
        )
        window: CountingWindow | None = None
        if frozen_only:
            scored = _scored_prediction(cases_dir, evaluation)
            window = window_of(scored.process_version) if scored is not None else None
        origins[evaluation.case_id][evaluation.evaluator_id].append(
            ((evaluation.predictor_id, window), rubric_of(evaluation))
        )

    points: dict[str, list[PanelPoint]] = defaultdict(list)
    spans: dict[str, dict[Series, int]] = defaultdict(lambda: defaultdict(int))
    rubrics: dict[str, dict[Rubric, int]] = defaultdict(lambda: defaultdict(int))
    for case_id, panel in sorted(reads.items()):
        per_evaluator = {
            evaluator: sum(scores) / len(scores) for evaluator, scores in panel.items()
        }
        if len(per_evaluator) < 2:
            continue  # nothing to agree with on this case
        # A leave-one-out point compares the evaluator's read with its peers',
        # so every read on the case is behind each judge's point: each names
        # its rubric, and the point's signature is the set of them all.
        case_reads = [
            rubric for reader in per_evaluator for _series, rubric in origins[case_id][reader]
        ]
        for evaluator, own in per_evaluator.items():
            peers = [v for other, v in per_evaluator.items() if other != evaluator]
            for series, _rubric in origins[case_id][evaluator]:
                if series[1] is not None:
                    spans[evaluator][series] += 1
            for rubric in case_reads:
                rubrics[evaluator][rubric] += 1
            points[evaluator].append(((own, sum(peers) / len(peers)), case_id, case_reads))

    agreement: dict[str, EvaluatorAgreement] = {}
    for evaluator, evaluator_points in points.items():
        readings, mixed = signature_readings(evaluator_points)
        pairs = [pair for pair, _, _ in evaluator_points]
        agreement[evaluator] = EvaluatorAgreement(
            rank_agreement=kendall_tau_b(pairs),
            events=len(pairs),
            windows=pooled_windows(spans[evaluator]),
            rubrics=rubric_listing(rubrics[evaluator]),
            by_signature=readings,
            mixed_signature_points=mixed,
        )
    return agreement


def skill_components(
    cells: Iterable[StratifiedCell],
    data_root: Path,
    statpack: StatPack | None,
    *,
    interim_lookback_terms: int | None = None,
) -> dict[EvaluationKey, CellSkill]:
    """Each scored cell's Brier and the baseline Brier of each skill column.

    The terms both columns aggregate from, resolved in one pass because both
    need the cell's realized outcome: a baseline Brier is
    ``(base_rate - actual_granted) ** 2``, and neither ``Evaluation`` carries
    ``actual_granted`` nor can the ratio recover it. See :class:`CellSkill` for
    why the terms travel rather than the ratios.

    **The prior-Term column** takes the baseline the cell records
    (``segment_base_rate``) over the population it already had: cells whose
    ``brier_skill_score`` is non-null, which the schema ties to a recorded rate
    and Brier. Only where its aggregation happens changes — plus the one drop
    :func:`_prior_baseline` adds: a cell whose recorded skill and recorded
    inputs disagree. An omission from ``skill_scored``, never a substituted
    value. And the drop :func:`_anchor_reproduces` adds: a harness-stamped cert
    anchor the board's own re-pool, over the build and window the grading
    records, does not reproduce.

    **The realized-Term column** re-reads the same band from the case's own Term
    (:func:`fedcourtsai.pipeline.base_rates.realized_band_rate`, leave-one-out)
    instead of the strictly-prior pool. Holding the level at what obtained nets
    out level-knowledge and leaves **discrimination** — a predictor with the
    Term's level right but no ability to separate its cases scores positive on
    the prior-Term column and ~0 here — which is why the two are published side
    by side and never combined.

    **A per-cell decomposition, not a difference of the two columns.** The
    realized column's qualifying rules are narrower in practice and never the
    same set (``base_rate_basis`` is the evaluator's own field, so inclusion is
    a convention rather than a construction), so the two published figures run
    over different cells with different denominators and must not be subtracted
    from one another.

    **An interim cell** also carries the terms of its two interim-only figures
    (:func:`_interim_cell`): the constant-``denied`` floor facts, and, given
    ``interim_lookback_terms``, the per-moment reference pool's baseline on a
    cell the prior-Term column scores. Such a cell enters the map even with no
    baseline at all, for the floor.

    **Computed here rather than carried on the cell.** A Term's own rate is
    term-to-date and keeps moving until the Term closes, so a value frozen onto
    an ``evaluation.json`` would record when the cell was graded, not what the
    Term did. Built from the ``statpack`` handed in, every cell on a board
    therefore shares one vintage, and the figure converges as the Term closes. A
    missing pack drops the realized column wholesale — the prior-Term column,
    which needs no pack, is unaffected.

    A cell qualifies for the realized column on four counts, each of which is an
    omission rather than a substitute where it fails. It must be **cert stage**:
    no other stage has a salience band, so none has a band rate to realize. It
    must carry a ``brier_score`` to score. Its recorded ``base_rate_basis`` must
    be ``risk_set``, so this number and the prior-Term number beside it describe
    the same band population — the ``terminal`` basis re-derives the band from
    the corpus row, which the committed ledger does not carry, so those cells
    are omitted rather than scored on a mismatched pairing. And the scored
    prediction — the run the evaluation's stamped ``prediction_run_id`` names,
    the join every scoring surface uses (latest as the legacy fallback) — must
    carry the frozen band, version, and Term the pairing is keyed on, so the
    realized rate and the ``brier_score`` it sits beside describe one
    prediction.
    """
    cases_dir = data_root / "cases"
    outcomes: dict[tuple[str, str], Outcome] = {}
    components: dict[EvaluationKey, CellSkill] = {}
    pack_digest = statpack_digest(statpack) if statpack is not None else None
    inputs = alignment_board.load_inputs(data_root)
    for evaluation, _stratum, stage, moment in cells:
        if evaluation.brier_score is None:
            continue
        outcome = _read_outcome(cases_dir, evaluation, outcomes)
        target = _skill_target(cases_dir, evaluation, stage, outcome)
        if target is None:
            continue
        prior = (
            _prior_baseline(evaluation, target)
            if _anchor_reproduces(cases_dir, evaluation, stage, statpack, pack_digest)
            else None
        )
        realized = _baseline_brier(
            _realized_rate(cases_dir, evaluation, stage, outcome, statpack), target
        )
        reading = (
            alignment_board.read_cell(inputs, outcome, votes_complete=False)
            if inputs is not None
            and stage == Stage.merits
            and scores_votes(evaluation.event_id)
            and _brier_reproduces(cases_dir, evaluation, outcome)
            else None
        )
        interim = _interim_cell(
            cases_dir, evaluation, stage, moment, outcome, statpack, target, interim_lookback_terms
        )
        if prior is None and realized is None and reading is None and interim.deny is None:
            continue
        components[_evaluation_key(evaluation)] = CellSkill(
            brier=evaluation.brier_score,
            prior_term_baseline=prior,
            realized_term_baseline=realized,
            alignment_baseline=None if reading is None else reading.brier,
            alignment_fit_replay_share=None if reading is None else reading.fit_replay_share,
            # Beside the registered column and over a subset of its cells: the
            # two figures share cells only where the subset is the whole.
            moment_baseline=None if prior is None else interim.moment_baseline,
            deny_correct=interim.deny,
            recomputed_correct=interim.recomputed,
        )
    return components


@dataclass(frozen=True)
class _InterimCell:
    """An interim cell's per-moment baseline Brier and constant-forecast floor facts."""

    moment_baseline: float | None = None
    deny: int | None = None
    recomputed: int | None = None


def _interim_cell(
    cases_dir: Path,
    evaluation: Evaluation,
    stage: Stage | None,
    moment: Moment | None,
    outcome: Outcome,
    statpack: StatPack | None,
    target: int,
    lookback_terms: int | None,
) -> _InterimCell:
    """The interim-only terms of one cell: the moment line's baseline and the floor.

    Empty off the interim stage and where the scored prediction cannot be read.

    **The floor** applies :func:`fedcourtsai.pipeline.evaluate.stage_correct`,
    the rule that stamped ``correct`` on the cell, to the scored prediction
    with its call replaced by ``denied``, and re-scores the prediction itself
    so a grading paired with a superseded outcome is detectable.

    **The moment baseline** is the per-moment reference pool's rate
    (:func:`fedcourtsai.pipeline.base_rates.interim_moment_base_rate`) against
    ``target``, for a cell scored on the finer reading at a moment that has a
    pool. It is pooled from the ``statpack`` handed in over ``lookback_terms``,
    the configured ``salience.base_rate_lookback_terms`` at render. An interim
    grading records no window of its own, so the two lines pool the same Terms
    only while that setting is the one the grading was stamped under, which a
    change to it before OT2027 would break. Every cell on a board shares one
    pack vintage: the registered baseline
    beside it is frozen at grading, this one is re-read at render. A caller
    that passes no window, as the rebuilders that project the registered
    figures alone do, gets no moment line.
    """
    if stage != Stage.interim:
        return _InterimCell()
    scored = _scored_prediction(cases_dir, evaluation)
    if scored is None:
        return _InterimCell()
    always_deny = scored.model_copy(update={"predicted_disposition": Disposition.denied})
    deny = stage_correct(always_deny, outcome, interim=True)
    recomputed = stage_correct(scored, outcome, interim=True)
    term = scored.context.term if scored.context is not None else None
    rate = (
        interim_moment_base_rate(term, moment, statpack, lookback_terms=lookback_terms)
        if statpack is not None
        and term is not None
        and lookback_terms is not None
        and scores_finer_reading(scored)
        else None
    )
    return _InterimCell(
        moment_baseline=_baseline_brier(rate, target), deny=deny, recomputed=recomputed
    )


def _brier_reproduces(cases_dir: Path, evaluation: Evaluation, outcome: Outcome) -> bool:
    """Whether the grading's stamped Brier reproduces from its scored prediction on ``outcome``.

    Within :data:`BRIER_REPRODUCTION_TOLERANCE`, as :attr:`CellFacts.brier_reproduces`
    reads it: a baseline recomputed off the current outcome is paired with the
    stamped Brier only where both were taken against the same binary.
    """
    scored = _scored_prediction(cases_dir, evaluation)
    return (
        scored is not None
        and evaluation.brier_score is not None
        and math.isclose(
            brier_score(scored, outcome),
            evaluation.brier_score,
            rel_tol=0.0,
            abs_tol=BRIER_REPRODUCTION_TOLERANCE,
        )
    )


def _skill_target(
    cases_dir: Path, evaluation: Evaluation, stage: Stage | None, outcome: Outcome
) -> int | None:
    """The binary this cell's Brier was taken against, which its baselines must share.

    :func:`fedcourtsai.pipeline.evaluate.scored_granted` over the scored
    prediction, so an interim cell scored on the finer reading pairs its Brier
    with a baseline taken against ``interim_granted`` rather than the registered
    ``actual_granted``. ``None`` — the cell joins no skill column — where that
    reading leaves the cell unscored. A cell whose scored prediction cannot be
    read keeps ``actual_granted``, the target every earlier label scored on.
    """
    if stage != Stage.interim:
        return outcome.actual_granted
    scored = _scored_prediction(cases_dir, evaluation)
    if scored is None:
        return outcome.actual_granted
    return scored_granted(scored, outcome, interim=True)


def _read_outcome(
    cases_dir: Path, evaluation: Evaluation, cache: dict[tuple[str, str], Outcome]
) -> Outcome:
    """The committed ``outcome.json`` a cell resolves against, read once per event."""
    event_key = (evaluation.case_id, evaluation.event_id)
    if event_key not in cache:
        event_dir = cases_dir / evaluation.case_id / "events" / evaluation.event_id
        cache[event_key] = read_model(event_dir / "outcome.json", Outcome)
    return cache[event_key]


def cell_facts(cells: Iterable[StratifiedCell], data_root: Path) -> dict[EvaluationKey, CellFacts]:
    """Each cert cell's frozen band key and realized-outcome facts.

    The inputs of ``by_band`` and of the realized floor fields on every stratum
    (:class:`CellFacts`). The band is read off the **scored** prediction — the
    run the evaluation's stamped ``prediction_run_id`` names, the join every
    scoring surface uses — so a cell sorts by the band its forecast was made
    under, never the corpus's current one. The always-deny figure is
    :func:`fedcourtsai.pipeline.evaluate.is_correct` itself, applied to the
    scored prediction with its call replaced by ``denied``, so the floor and
    ``Evaluation.correct`` answer to one label-match rule; the scored
    prediction is re-scored too, so a grading whose stamped ``correct`` no
    longer reproduces against the committed outcome is detectable. A cell with no
    readable scored prediction is left out, which leaves its stratum's floor
    fields null rather than computing them over fewer cells than accuracy.
    """
    cases_dir = data_root / "cases"
    outcomes: dict[tuple[str, str], Outcome] = {}
    facts: dict[EvaluationKey, CellFacts] = {}
    for evaluation, _stratum, stage, _moment in cells:
        if stage != Stage.cert:
            continue
        scored = _scored_prediction(cases_dir, evaluation)
        if scored is None:
            continue
        outcome = _read_outcome(cases_dir, evaluation, outcomes)
        always_deny = scored.model_copy(
            update={"predicted_disposition": Disposition.denied, "judgment": None}
        )
        line = scored.context.cert_amicus_line if scored.context is not None else None
        facts[_evaluation_key(evaluation)] = CellFacts(
            band_key=band_key(scored.context),
            link_key=link_key(scored.context),
            always_deny_correct=is_correct(always_deny, outcome),
            recomputed_correct=is_correct(scored, outcome),
            grant_family=outcome.actual_disposition in GRANT_FAMILY_DISPOSITIONS,
            granted=outcome.actual_granted,
            brier_reproduces=(
                evaluation.brier_score is None
                or math.isclose(
                    brier_score(scored, outcome),
                    evaluation.brier_score,
                    rel_tol=0.0,
                    abs_tol=BRIER_REPRODUCTION_TOLERANCE,
                )
            ),
            clock=cell_clock(scored),
            probability=scored.probability,
            amicus_arm=line.arm if line is not None and line.rule == AMICUS_LINE_RULE else None,
            amicus_fallback=line is not None and line.basis == "band-fallback",
            amicus_rate_agrees=(
                line is not None
                and line.rate is not None
                and evaluation.amicus_line_rate is not None
                and math.isclose(
                    line.rate,
                    evaluation.amicus_line_rate,
                    rel_tol=0.0,
                    abs_tol=BRIER_REPRODUCTION_TOLERANCE,
                )
            ),
        )
    return facts


@dataclass(frozen=True)
class CellSides:
    """One graded cell's harness clock and its side of each boundary that admits it."""

    #: The scored prediction's harness clock (:func:`fedcourtsai.integrity.cell_clock`)
    #: — what bounds the span a boundary must fall inside to be listed.
    clock: datetime
    #: Each admitting boundary's side, keyed by name; ``None`` where the scored
    #: prediction carries no ``pipeline_sha``.
    sides: Mapping[str, BoundarySide | None]


def boundary_sides(
    cells: Iterable[StratifiedCell], data_root: Path, *, repo: Path
) -> dict[EvaluationKey, CellSides]:
    """Each cell's side of every registered harness boundary that admits it.

    Read off the **scored** prediction — its ``context.mode`` for the
    boundary's mode and its ``process_version.pipeline_sha`` for the ancestry
    side test (:func:`fedcourtsai.process_version.boundary_side`, answered in
    ``repo``, which must hold full history). A boundary whose predictors or mode
    do not admit the cell is absent from its map; its docket-scoped reach is
    printed as scope, never applied. Raises
    :class:`fedcourtsai.process_version.BoundaryHistoryError` rather than file a
    cell on a side ``repo`` cannot prove.
    """
    cases_dir = data_root / "cases"
    sides: dict[EvaluationKey, CellSides] = {}
    for evaluation, _stratum, _stage, _moment in cells:
        scored = _scored_prediction(cases_dir, evaluation)
        if scored is None:
            continue
        mode = scored.context.mode if scored.context is not None else None
        sha = scored.process_version.pipeline_sha if scored.process_version is not None else None
        try:
            sides[_evaluation_key(evaluation)] = CellSides(
                clock=cell_clock(scored),
                sides={
                    boundary.name: boundary_side(boundary, sha, repo=repo)
                    for boundary in HARNESS_BOUNDARIES
                    if boundary_admits(boundary, evaluation.predictor_id, mode)
                },
            )
        except BoundaryHistoryError as error:
            raise BoundaryHistoryError(
                f"{evaluation.case_id} {evaluation.event_id} {evaluation.predictor_id} "
                f"(prediction run {scored.run_id}, pipeline_sha {sha}): {error}"
            ) from error
    return sides


def _boundary_counts(
    evals: Iterable[Evaluation], sides: Mapping[EvaluationKey, CellSides] | None
) -> list[BoundaryCount]:
    """The harness boundaries inside ``evals``' cells, with the cells on each side.

    Counted in cells — one per (case, event, predictor), whatever its panel
    depth — over every cell each boundary admits. A boundary is listed only
    where it falls inside those cells' span — its carrying commit's time
    between the earliest and latest admitted cell's harness clock — since one
    outside it cuts nothing; within the span, where cells sit on both sides of
    it, or where an admitted cell carries no ``pipeline_sha`` and so sits on
    neither side.
    """
    if not sides:
        return []
    per_cell: dict[tuple[str, str, str], CellSides] = {}
    for ev in evals:
        if (cell := sides.get(_evaluation_key(ev))) is not None:
            per_cell.setdefault((ev.case_id, ev.event_id, ev.predictor_id), cell)
    counts: list[BoundaryCount] = []
    for boundary in HARNESS_BOUNDARIES:
        cells = [cell for cell in per_cell.values() if boundary.name in cell.sides]
        if not cells or not (
            min(cell.clock for cell in cells) <= boundary.at <= max(cell.clock for cell in cells)
        ):
            continue
        admitted = [cell.sides[boundary.name] for cell in cells]
        before = sum(1 for side in admitted if side == "before")
        after = sum(1 for side in admitted if side == "after")
        unstamped = sum(1 for side in admitted if side is None)
        if (before and after) or unstamped:
            counts.append(
                BoundaryCount(
                    boundary=boundary.name,
                    at=boundary.at,
                    scope=boundary.reach,
                    gradual=boundary.gradual,
                    before=before,
                    after=after,
                    unstamped=unstamped,
                )
            )
    return counts


#: A scored cell's reading off its own retrieval log: it fetched a court filing
#: (``reached``); it fetched none legibly (``none``); it fetched none legibly but
#: holds a fetch whose target the log cannot show (``target_blind``); or its log
#: is missing or unreadable (``unlogged``).
Provisioning = Literal["reached", "none", "target_blind", "unlogged"]


def cell_provisioning(
    cells: Iterable[StratifiedCell], data_root: Path
) -> dict[EvaluationKey, Provisioning]:
    """Each scored cell's self-provisioning reading, off its scored prediction's log.

    Read off the ``retrieval_log.json`` in the **scored** run's own directory —
    the run :func:`fedcourtsai.store.scored_prediction_cell` resolves the
    grading to, the join every board uses, never the prediction document's own
    ``run_id`` — and recomputed from its calls with
    :func:`fedcourtsai.schemas.self_provisioned_fetches` and
    :func:`fedcourtsai.schemas.target_blind_fetches` rather than read off the
    log's baked count, so a log captured before the count existed reads by the
    same rule. A cell whose scored prediction cannot be resolved, or whose log
    is missing or unreadable, is ``unlogged``: nothing is known about what it
    fetched.
    """
    cases_dir = data_root / "cases"
    readings: dict[EvaluationKey, Provisioning] = {}
    for evaluation, _stratum, _stage, _moment in cells:
        key = _evaluation_key(evaluation)
        graded = scored_prediction_cell(
            cases_dir / evaluation.case_id / "events" / evaluation.event_id,
            evaluation.predictor_id,
            evaluation.prediction_run_id,
        )
        if graded is None:
            readings[key] = "unlogged"
            continue
        try:
            log = read_model(graded[0] / "retrieval_log.json", RetrievalLog)
        except (OSError, ValueError):
            readings[key] = "unlogged"
            continue
        if self_provisioned_fetches(log.calls):
            reading: Provisioning = "reached"
        elif target_blind_fetches(log.calls):
            reading = "target_blind"
        else:
            reading = "none"
        readings[key] = reading
    return readings


#: Which reading a cell takes where its gradings resolve to logs that disagree
#: — two judges grading different runs of one predictor's event. The least
#: vouched-for wins, so a cell never reads ``none`` while any
#: of its gradings says otherwise.
_PROVISIONING_PRECEDENCE: Final[dict[Provisioning, int]] = {
    "reached": 3,
    "target_blind": 2,
    "unlogged": 1,
    "none": 0,
}


def _provisioning_count(
    evals: Iterable[Evaluation], provisioning: Mapping[EvaluationKey, Provisioning] | None
) -> SelfProvisioningCount | None:
    """A figure's cells by self-provisioning reading, or ``None`` when none was supplied.

    Counted in cells — one per (case, event, predictor), whatever its panel
    depth — so a three-judge cell counts once, as a boundary count does. A
    grading missing from the reading counts its cell ``unlogged``, and where a
    cell's gradings read differently it takes the least vouched-for
    (:data:`_PROVISIONING_PRECEDENCE`).
    """
    if provisioning is None:
        return None
    per_cell: dict[tuple[str, str, str], Provisioning] = {}
    for ev in evals:
        reading = provisioning.get(_evaluation_key(ev), "unlogged")
        cell = (ev.case_id, ev.event_id, ev.predictor_id)
        held = per_cell.get(cell)
        if held is None or _PROVISIONING_PRECEDENCE[reading] > _PROVISIONING_PRECEDENCE[held]:
            per_cell[cell] = reading
    if not per_cell:
        return None
    readings = list(per_cell.values())
    return SelfProvisioningCount(
        cells=len(readings),
        reached=readings.count("reached"),
        target_blind=readings.count("target_blind"),
        unlogged=readings.count("unlogged"),
    )


@dataclass(frozen=True)
class VoteScore:
    """One vote-scored cell's participating-bench accuracy, and the two floors' on its outcome.

    ``unanimity`` and ``majority_alignment`` are the coding-free merits
    alignment baselines read under the same exact-vote rule on the same
    outcome (:func:`fedcourtsai.pipeline.alignment_baseline.floor_vote_accuracy`);
    either is None where the outcome seats a Justice neither bloc holds.
    """

    model: float
    unanimity: float | None
    majority_alignment: float | None
    #: Baseline 4 on the same outcome, where the reading is pre-registered.
    alignment: float | None = None


def vote_scores(cells: Iterable[StratifiedCell], data_root: Path) -> dict[EvaluationKey, VoteScore]:
    """Each vote-scored cell's participating-bench accuracy, and both vote floors' on its outcome.

    :func:`fedcourtsai.pipeline.evaluate.bench_vote_accuracy` over the scored
    prediction (the run the evaluation names, as every board reads it) and the
    committed outcome, for every cell on a declared merits moment whose outcome
    carries a complete vote record. Recomputed rather than read off the
    ``Evaluation``: on a real cell ``vote_accuracy`` is the evaluator's own
    arithmetic over a denominator the predictor partly chose, and a record
    re-read after its grading would leave that number stale. A cell with no
    readable scored prediction has no score.
    """
    cases_dir = data_root / "cases"
    inputs = alignment_board.load_inputs(data_root)
    outcomes: dict[tuple[str, str], Outcome] = {}
    scores: dict[EvaluationKey, VoteScore] = {}
    for evaluation, _stratum, _stage, _moment in cells:
        if not scores_votes(evaluation.event_id):
            continue
        outcome = _read_outcome(cases_dir, evaluation, outcomes)
        if outcome.vote_provenance is None or not outcome.vote_provenance.complete:
            continue
        scored = _scored_prediction(cases_dir, evaluation)
        if scored is None:
            continue
        score = bench_vote_accuracy(scored, outcome)
        if score is not None:
            reading = (
                alignment_board.read_cell(inputs, outcome, votes_complete=True)
                if inputs is not None
                else None
            )
            scores[_evaluation_key(evaluation)] = VoteScore(
                model=score,
                unanimity=floor_vote_accuracy("unanimity", outcome),
                majority_alignment=floor_vote_accuracy("majority-alignment", outcome),
                alignment=None if reading is None else reading.vote_accuracy,
            )
    return scores


@dataclass(frozen=True)
class MeritsForecast:
    """One merits cell's scored prediction beside the outcome it resolves against.

    What the mean-of-engines reference reads on a merits stage block
    (:func:`_engine_mean`): the prediction's ``probability`` is P(disturbed),
    the outcome's ``actual_granted`` is the disturbed binary, and the two vote
    lists are what the majority call is built from and scored against.
    """

    prediction: Prediction
    outcome: Outcome


def merits_forecasts(
    cells: Iterable[StratifiedCell], data_root: Path
) -> dict[EvaluationKey, MeritsForecast]:
    """Each merits cell's scored prediction and committed outcome.

    The scored prediction is the run the evaluation names, as every board reads
    it. A cell of any other stage, and a merits cell with no readable scored
    prediction, is absent, which leaves its event out of the reference line
    rather than averaging fewer engines than the paired figure names.
    """
    cases_dir = data_root / "cases"
    outcomes: dict[tuple[str, str], Outcome] = {}
    forecasts: dict[EvaluationKey, MeritsForecast] = {}
    for evaluation, _stratum, stage, _moment in cells:
        if stage != Stage.merits:
            continue
        scored = _scored_prediction(cases_dir, evaluation)
        if scored is None:
            continue
        forecasts[_evaluation_key(evaluation)] = MeritsForecast(
            prediction=scored, outcome=_read_outcome(cases_dir, evaluation, outcomes)
        )
    return forecasts


def _baseline_brier(base_rate: float | None, actual_granted: int) -> float | None:
    """The Brier a constant ``base_rate`` forecaster scored on this outcome.

    ``None`` without a rate, and ``None`` when the baseline is already exact —
    the skill ratio's undefined case, dropped here exactly as
    :func:`fedcourtsai.pipeline.evaluate.brier_skill` drops it per cell, so a
    zero can never reach the aggregate's denominator. That exclusion is not
    neutral and is worth knowing when reading the column: an exact baseline is
    the baseline's *best* cell, one the forecast could only lose against, so
    dropping it nudges the published figure up. Both floors make it near
    unreachable — a band rate of exactly 0.0 or 1.0 has to survive the minimum
    resolved count — but the direction is fixed rather than random.
    """
    if base_rate is None:
        return None
    baseline = (base_rate - actual_granted) ** 2
    return baseline if baseline > 0 else None


#: How far a recorded ``brier_skill_score`` may sit from the value its own
#: recorded inputs imply before :func:`_prior_baseline` drops the cell. Loose
#: enough for an evaluator that rounded its own arithmetic (committed records
#: carry three decimals), tight enough that a skill taken against a different
#: band cannot pass — band rates differ several-fold, so a mismatch moves the
#: score far further than this.
#:
#: On the stages where ``stamp-cell`` writes the whole skill record (merits and
#: interim: the Brier, the base rate, and the ratio over them) the check passes
#: by construction — all three come from one set of inputs — and likewise on a
#: cert cell whose record the stamp owns (proc-v9 on, frozen band), so what it
#: guards in practice is every other **cert** cell, whose three are the
#: evaluator's own arithmetic.
SKILL_COHERENCE_TOLERANCE = 1e-2


#: How far a harness-stamped cert anchor may sit from the board's re-pool of it
#: over the same statpack build before :func:`_anchor_reproduces` drops the cell.
#: Float noise only: both sides run one pooler over one build and one window, so
#: any real difference is a record that was not the stamp's.
ANCHOR_REPRODUCTION_TOLERANCE = 1e-9


def _anchor_reproduces(
    cases_dir: Path,
    evaluation: Evaluation,
    stage: Stage | None,
    statpack: StatPack | None,
    pack_digest: str | None,
) -> bool:
    """Whether a harness-stamped cert anchor re-pools to the rate it records.

    Applies to a **cert** grading stamped under a label
    :func:`fedcourtsai.process_version.harness_stamps_cert_anchor` admits that
    records the ``risk_set`` basis — a ``risk_set`` record naming no build or
    window is dropped, since the stamp writes both beside every rate it pools
    — and only where the board can re-pool against the build the stamp read: its
    ``base_rate_statpack_digest`` equals the board's statpack digest. There the
    board runs the stamp's own pooler
    (:func:`fedcourtsai.pipeline.base_rates.prediction_base_rate`) over the
    scored prediction's frozen context and the lookback window the grading
    records (``base_rate_lookback_terms``), and refuses a recorded rate that
    differs beyond :data:`ANCHOR_REPRODUCTION_TOLERANCE`, or a ``risk_set``
    record that names no build or no window, which the stamp never writes.
    Where the builds differ — a statpack refresh since the grading — the
    stamped rate stands: it was the exact pool of the build it names, and
    re-pooling against another would move the anchor after the fact.

    **A pinned anchor is checked against its pin, whatever the board's build.**
    A grading stamped from :data:`fedcourtsai.process_version.PINNED_CERT_ANCHOR_FROM`
    on whose scored prediction's context froze an anchor at provisioning
    (``context.cert_anchor``) must record that anchor: the same build, the same
    window, and the same rate within :data:`ANCHOR_REPRODUCTION_TOLERANCE`. A
    record that names the pinned build is accepted even after a refresh has
    moved the board's own statpack; one that disagrees with its pin is dropped,
    as a non-reproducing re-pool is. A grading whose build is also the board's
    is then re-pooled besides. The stamp has already verified the pin itself —
    it copies a frozen anchor only where it names the newest statpack build
    committed by the predict cell's run id, under the window configured at that
    commit, and re-pools to its rate
    (:func:`fedcourtsai.statpack_history.verify_cert_anchor`) — so this check
    holds the grading to the pin rather than the pin to a build.

    A grading that pools the statpack checked out at grading has no pin, and
    the committed board is built straight after a statpack refresh, so for it
    the re-pool stands down for nearly every cell and verifies an off-cycle
    build.

    Every other cell passes: an earlier label's cert grading keeps the
    registered reading (the coherence check alone), and a cert cell on the
    terminal fallback is not re-pooled — its band is the evaluate cell's
    provisioned terminal band, which no committed record carries — so the
    coherence check is what holds it, whether the evaluator recorded it (before
    :data:`fedcourtsai.process_version.HARNESS_TERMINAL_ANCHOR_FROM`) or the
    stamp did.
    """
    if stage != Stage.cert:
        return True
    label = evaluation.process_version.label if evaluation.process_version is not None else None
    if not harness_stamps_cert_anchor(label) or evaluation.base_rate_basis != "risk_set":
        return True
    if pins_cert_anchor(label):
        scored = _scored_prediction(cases_dir, evaluation)
        frozen = scored.context.cert_anchor if scored and scored.context else None
        if frozen is not None and not _records_pinned_anchor(evaluation, frozen):
            return False
    if statpack is None:
        return True
    return _re_pool_reproduces(cases_dir, evaluation, statpack, pack_digest)


def _re_pool_reproduces(
    cases_dir: Path, evaluation: Evaluation, statpack: StatPack, pack_digest: str | None
) -> bool:
    """The re-pool half of :func:`_anchor_reproduces`, for a ``risk_set`` cert anchor.

    False for a record naming no build or no window; True where its build is
    not the board's; otherwise whether the stamp's pooler over the scored
    prediction's frozen context and the recorded window yields the recorded rate.
    """
    recorded_build = evaluation.base_rate_statpack_digest
    lookback_terms = evaluation.base_rate_lookback_terms
    if recorded_build is None or lookback_terms is None:
        return False
    if recorded_build != pack_digest:
        return True
    scored = _scored_prediction(cases_dir, evaluation)
    expected = prediction_base_rate(
        scored.context if scored is not None else None, statpack, lookback_terms=lookback_terms
    )
    recorded = evaluation.segment_base_rate
    if expected is None or recorded is None:
        return expected is None and recorded is None
    return math.isclose(expected, recorded, rel_tol=0.0, abs_tol=ANCHOR_REPRODUCTION_TOLERANCE)


def _records_pinned_anchor(evaluation: Evaluation, frozen: CertAnchor) -> bool:
    """Whether a grading records exactly the anchor its prediction froze.

    The build and the window by equality and the rate within
    :data:`ANCHOR_REPRODUCTION_TOLERANCE`. A pin whose rate is null stamps no
    rate, build or window at all, so a ``risk_set`` record beside one is not
    the stamp's.
    """
    recorded = evaluation.segment_base_rate
    if frozen.rate is None or recorded is None:
        return False
    return (
        evaluation.base_rate_statpack_digest == frozen.statpack_digest
        and evaluation.base_rate_lookback_terms == frozen.lookback_terms
        and math.isclose(frozen.rate, recorded, rel_tol=0.0, abs_tol=ANCHOR_REPRODUCTION_TOLERANCE)
    )


def _prior_baseline(evaluation: Evaluation, actual_granted: int) -> float | None:
    """The prior-Term baseline Brier this cell aggregates on, or ``None``.

    ``actual_granted`` is the cell's scored target (:func:`_skill_target`):
    ``Outcome.actual_granted``, or ``Outcome.interim_granted`` on an interim
    cell scored on the finer reading.

    The column's **population** stays the recorded ``brier_skill_score``'s, so
    ``skill_scored`` keeps its documented meaning. Its **value** is derived from
    the cell's own recorded inputs — ``segment_base_rate`` against the realized
    outcome — because the aggregate needs the baseline term rather than the
    ratio, and a ratio cannot yield the term back on a cell whose Brier is zero.

    The two are one quantity computed two ways, and ``Evaluation`` enforces no
    relation between its fields, so the derivation is **checked against the
    record**: a cell whose recorded skill does not reproduce from its own
    recorded base rate and Brier is omitted — visibly, in ``skill_scored`` —
    rather than published on a baseline it was never graded against. The
    harness does not always *agree* — it declines to emit a disagreeing record:
    on the stages it pools itself the three come off one set of committed
    inputs, and on the stages where the trio stays the evaluator's,
    ``stamp-cell --regrade`` refuses a cell whose recorded Brier no longer
    reproduces against a corrected outcome rather than moving ``correct`` out
    from under it. A stale or hand-written record still need not agree.

    That check is the only one, and it is enough because the numbers are the
    evaluator's word only where a judgment had to be made: on merits and interim
    cells ``stamp-cell`` writes all three together — the Brier from the scored
    prediction and the outcome, the rate from the statpack
    (:func:`fedcourtsai.cli._skill_record_for`) — so no hand-computed number can
    reach the board to be caught, and the check passes trivially. The same
    holds on a **cert** grading stamped under
    :data:`fedcourtsai.process_version.HARNESS_CERT_ANCHOR_FROM` or later whose
    prediction froze a band, where :func:`_anchor_reproduces` re-pools the
    anchor besides. On every other cert cell all three are the evaluator's
    arithmetic against its own frozen band, and this is what stands between
    that arithmetic and the published column.
    """
    recorded_rate = evaluation.segment_base_rate
    if (
        recorded_rate is None
        or evaluation.brier_skill_score is None
        or evaluation.brier_score is None
    ):
        return None
    baseline = _baseline_brier(recorded_rate, actual_granted)
    if baseline is None:
        return None
    implied = 1.0 - evaluation.brier_score / baseline
    if not math.isclose(
        implied,
        evaluation.brier_skill_score,
        rel_tol=SKILL_COHERENCE_TOLERANCE,
        abs_tol=SKILL_COHERENCE_TOLERANCE,
    ):
        return None
    return baseline


def _realized_rate(
    cases_dir: Path,
    evaluation: Evaluation,
    stage: Stage | None,
    outcome: Outcome,
    statpack: StatPack | None,
) -> float | None:
    """This cell's realized-Term band rate, or ``None`` where it does not qualify."""
    if statpack is None or stage != Stage.cert or evaluation.base_rate_basis != "risk_set":
        return None
    scored = _scored_prediction(cases_dir, evaluation)
    context = scored.context if scored is not None else None
    if context is None or context.band is None:
        return None
    if context.salience_version is None or context.term is None:
        return None
    return realized_band_rate(
        context.band,
        context.salience_version,
        context.term,
        statpack,
        risk_set=True,
        # The pack's numerator, not the binary target: `granted-in-part` is a
        # granted outcome that keeps its own statpack bucket, so subtracting
        # `actual_granted` would remove a grant the published rate never counted.
        own_grant_family=int(outcome.actual_disposition in GRANT_FAMILY_DISPOSITIONS),
    )


def _group_by_series(
    cells: Sequence[tuple[Evaluation, Stratum]],
    cell_windows: Mapping[EvaluationKey, CountingWindow],
) -> dict[Series, dict[Stratum, list[Evaluation]]]:
    """Group one stage's cells by (predictor, window), keeping the strata apart.

    In series order (:func:`fedcourtsai.process_version.series_sort_key`), so a
    predictor's windows list in the order they opened. Two of one predictor's
    windows sharing a label would publish two entries under one name, so that
    is refused here as well as at the stratify pass.
    """
    by_series: dict[Series, dict[Stratum, list[Evaluation]]] = defaultdict(
        lambda: {FORWARD: [], RETROSPECTIVE: [], PROCEDURAL: []}
    )
    for ev, stratum in cells:
        by_series[_series_of(ev, cell_windows)][stratum].append(ev)
    refuse_shared_labels(by_series, surface="leaderboard")
    return {series: by_series[series] for series in sorted(by_series, key=series_sort_key)}


def _stratum_total(
    by_series: Mapping[Series, Mapping[Stratum, list[Evaluation]]], stratum: Stratum
) -> int:
    return sum(len(strata[stratum]) for strata in by_series.values())


def _events_scored(evals: Iterable[Evaluation]) -> int:
    """Distinct ``(case, event)`` pairs a set of evaluations covers.

    A **union**, which is why a board-level coverage figure can never be summed
    out of its entries: two predictors scored on one event are one event. That
    union is exactly the denominator the per-predictor count has to be read
    against — the grading gate works at ``(evaluator, event)`` grain, so a
    predictor whose cells landed after its events were graded is ranked over a
    subset of the board's scored set, and nothing else on the board shows it.
    """
    return len({(ev.case_id, ev.event_id) for ev in evals})


def _group_by_predictor(
    cells: Sequence[tuple[Evaluation, Stratum]],
) -> dict[str, dict[Stratum, list[Evaluation]]]:
    """Group one stage's cells by predictor, keeping the strata apart, in id order.

    The pooled default's grouping: every counted cell of a predictor, in every
    non-revoked window, under one key.
    """
    by_predictor: dict[str, dict[Stratum, list[Evaluation]]] = defaultdict(
        lambda: {FORWARD: [], RETROSPECTIVE: [], PROCEDURAL: []}
    )
    for ev, stratum in cells:
        by_predictor[ev.predictor_id][stratum].append(ev)
    return {pid: by_predictor[pid] for pid in sorted(by_predictor)}


def _stage_entry(  # noqa: PLR0913 - one argument per per-cell reading the entry lists
    predictor_id: str,
    window: CountingWindow | None,
    strata: Mapping[Stratum, list[Evaluation]],
    skills: Mapping[EvaluationKey, CellSkill],
    facts: Mapping[EvaluationKey, CellFacts] | None,
    cell_windows: Mapping[EvaluationKey, CountingWindow],
    vote_scores: Mapping[EvaluationKey, VoteScore] | None,
    sides: Mapping[EvaluationKey, CellSides] | None,
    *,
    provisioning: Mapping[EvaluationKey, Provisioning] | None = None,
) -> LeaderboardStageEntry:
    """One unranked entry: pooled where ``window`` is ``None``, else that window's cut."""
    evals = strata[FORWARD] + strata[RETROSPECTIVE] + strata[PROCEDURAL]
    return LeaderboardStageEntry(
        predictor_id=predictor_id,
        process_window=window_label(window),
        windows=(
            composition_of((_evaluation_key(ev) for ev in evals), cell_windows)
            if window is None
            else []
        ),
        boundaries=_boundary_counts(evals, sides) if window is None else [],
        self_provisioning=(
            _provisioning_count(strata[FORWARD], provisioning) if window is None else None
        ),
        evaluators=len({ev.evaluator_id for ev in evals}),
        events_scored=_events_scored(evals),
        forward=_aggregate(strata[FORWARD], skills, facts, vote_scores=vote_scores),
        retrospective=_aggregate(strata[RETROSPECTIVE], skills, facts, vote_scores=vote_scores),
        procedural=_aggregate(strata[PROCEDURAL], skills, facts, vote_scores=vote_scores),
        by_band=_by_band(strata[FORWARD], skills, facts, vote_scores=vote_scores),
        by_link=_by_link(strata[FORWARD], skills, facts, vote_scores=vote_scores),
    )


def _cut_series(
    by_series: Mapping[Series, dict[Stratum, list[Evaluation]]],
) -> list[tuple[str, CountingWindow, dict[Stratum, list[Evaluation]]]]:
    """The by-protocol cut's series: every (predictor, window) with a window, in series order."""
    return [
        (predictor_id, window, strata)
        for (predictor_id, window), strata in by_series.items()
        if window is not None
    ]


def _stage_board(  # noqa: PLR0913 - one keyword per per-cell reading the block lists
    cells: Sequence[tuple[Evaluation, Stratum]],
    skills: Mapping[EvaluationKey, CellSkill],
    facts: Mapping[EvaluationKey, CellFacts] | None,
    cell_windows: Mapping[EvaluationKey, CountingWindow],
    *,
    frozen: bool,
    vote_scores: Mapping[EvaluationKey, VoteScore] | None = None,
    sides: Mapping[EvaluationKey, CellSides] | None = None,
    provisioning: Mapping[EvaluationKey, Provisioning] | None = None,
    merits: Mapping[EvaluationKey, MeritsForecast] | None = None,
    merits_cuts: MeritsCutsInput | None = None,
) -> LeaderboardStage:
    """One non-cert stage's unranked block: pooled entries, the cut, and the paired figure.

    The same per-stratum aggregation as the cert entries — one pooled entry per
    predictor with its composition, the per-(predictor, window) entries as the
    by-protocol cut, and the paired figure over the block's own events — but
    never ranked: a stage resolves on its own decision standard, so nothing
    here is comparable to the cert board or another stage.
    Only cert cells ever carry a realized-Term baseline, so a stage block's
    realized-Term figure is null and its count zero: the realized-Term rate is a
    *band* rate, and no other stage is a salience-band product. Their
    prior-Term skill is a separate question — the interim and merits stages both
    have a registered strictly-prior baseline of their own, each with its own
    floor.

    A later cert moment (``cert@cvsg``) is still a salience-band product, so
    its forward stratum carries ``by_band`` and the realized floor fields like
    the ranked board's; every other stage's cells carry no :class:`CellFacts`,
    so the band cut and the grant counts stay null there. An interim block
    still fills the floor and the lifts, from :attr:`CellSkill.deny_correct`.
    """
    by_series = _group_by_series(cells, cell_windows)
    entries = [
        _stage_entry(
            pid,
            None,
            strata,
            skills,
            facts,
            cell_windows,
            vote_scores,
            sides,
            provisioning=provisioning,
        )
        for pid, strata in _group_by_predictor(cells).items()
    ]
    cut = [
        _stage_entry(pid, window, strata, skills, facts, cell_windows, vote_scores, sides)
        for pid, window, strata in _cut_series(by_series)
    ]
    return LeaderboardStage(
        evaluations_total=sum(
            _stratum_total(by_series, stratum) for stratum in (FORWARD, RETROSPECTIVE, PROCEDURAL)
        ),
        events_scored=_events_scored(ev for ev, _ in cells),
        forward_evaluations=_stratum_total(by_series, FORWARD),
        retrospective_evaluations=_stratum_total(by_series, RETROSPECTIVE),
        procedural_evaluations=_stratum_total(by_series, PROCEDURAL),
        entries=entries,
        by_protocol=cut,
        paired=_paired(
            cells,
            skills,
            facts,
            cell_windows,
            frozen=frozen,
            ranked=False,
            vote_scores=vote_scores,
            sides=sides,
            provisioning=provisioning,
            merits=merits,
            merits_cuts=merits_cuts,
        ),
    )


def build_leaderboard(  # noqa: PLR0913 - one keyword per stratify-pass input the board publishes
    cells: Iterable[StratifiedCell],
    big_case: Mapping[SeriesLabel, BigCaseLeaderboard] | None = None,
    *,
    evaluators: Mapping[str, EvaluatorAgreement] | None = None,
    process_scope: Literal["frozen", "all"] = "frozen",
    skills: Mapping[EvaluationKey, CellSkill] | None = None,
    forward_claim: ForwardClaimRecord | None = None,
    leakage_exclusion: LeakageExclusionRecord | None = None,
    voided_events: VoidedEventsRecord | None = None,
    superseded_gradings: int = 0,
    facts: Mapping[EvaluationKey, CellFacts] | None = None,
    vote_scores: Mapping[EvaluationKey, VoteScore] | None = None,
    cell_windows: Mapping[EvaluationKey, CountingWindow] | None = None,
    boundaries: Mapping[EvaluationKey, CellSides] | None = None,
    provisioning: Mapping[EvaluationKey, Provisioning] | None = None,
    merits: Mapping[EvaluationKey, MeritsForecast] | None = None,
    merits_cuts: MeritsCutsInput | None = None,
) -> Leaderboard:
    """Roll stratified evaluations up into a best-first leaderboard.

        The ranked board is the **cert stage**: only cells whose event's stage is
        cert (as the join normalizes it — see
        :func:`fedcourtsai.store.iter_stratified_evaluations`) enter the top-level
        entries and counts. Any other stage aggregates alone into an unranked
        ``stages`` block keyed by the stage value (:data:`NO_STAGE_KEY` for a
        stage-less cell), because ``granted`` answers a different question at each
        stage — no skill or count figure is ever pooled across stages. (The
        ``big_case`` and ``evaluators`` maps the caller supplies are stage-blind by
        contract: they describe stakes reads, not stage-scoped skill.)

        One pooled entry per predictor — every counted cell in every non-revoked
        window, its composition listed — each carrying its **forward** and
        **retrospective** aggregates separately (a stratum with no cells is null,
        never zero-filled into a blend). A pooled entry is the predictor's track
        record over its own events, so two entries are never ranked against each
        other: the rank is read off the **paired** figure (:func:`_paired`), the
        events every ranked engine holds a qualifying forward cell on, from any
        window, and copied onto the entry beside its paired ``n``. ``big_case``
        (from :func:`big_case_agreement`) attaches each predictor's big-case
        rank-agreement as a second, orthogonal dimension that never affects the
        rank — a pooled entry reads the key ``(predictor_id, None)``, a cut entry
        ``(predictor_id, label)``; absent from the map leaves it null.

    ``skills`` (from :func:`skill_components` over the same cells) supplies both
        skill columns' terms — the cell's Brier and each baseline's — which are
        aggregated as a ratio of sums, never a mean of per-cell ratios
        (:class:`CellSkill`). The two columns keep separate populations and separate
        ``*_scored`` counts, are never combined, and neither reaches
        :func:`_paired_rank_key`. Unsupplied, both columns are null everywhere with zero
        counts — the board still carries accuracy, Brier, and every count.

        ``process_scope`` only labels the board — the caller has already filtered
        ``cells`` and ``big_case`` to that scope (both via the shared ``frozen_only``
        seam). Recording it makes the empty frozen headline self-explaining rather
        than reading as a regression.

    ``forward_claim`` and ``leakage_exclusion`` are the caller's stratify pass's
        two exclusion records, carried verbatim. They are independent rules over
        one population — a cell both caught appears in both counts — so they are
        published side by side and never summed into an exclusion total.

    ``voided_events`` is the same pass's voided-event record (``None`` where it
        dropped nothing): gradings of an event whose outcome records another
        petition, dropped before any stratum (:mod:`fedcourtsai.voids`).

    ``superseded_gradings`` is likewise the caller's to supply
        (``store.StratifiedRun.superseded``): ``cells`` holds only survivors of the
        run collapse, so by the time the board sees them a re-graded cell is
        indistinguishable from a once-graded one. Publishing the count beside the
        standings is what keeps a maintainer-reachable re-grade from moving a rank
        with nothing on any artifact recording that it happened. It must be the
        count from the same scoped pass that produced ``cells``; the default
        states "no collapse information supplied", which is also the truth for a
        board built from hand-made cells.

    ``facts`` (from :func:`cell_facts` over the same cells) supplies each cert
        cell's frozen band key and realized outcome: the forward stratum's
        ``by_band`` cut, every cert stratum's realized always-deny floor,
        lifts, and grant counts (an interim stratum's floor and lifts come from
        ``skills`` instead), and each paired figure's band filing (by its
        cells' harness ``clock``). None of them reaches :func:`_paired_rank_key`.
        Unsupplied, no entry carries ``by_band`` and those fields are null.

    ``vote_scores`` (from :func:`vote_scores` over the same cells) is each
        vote-scored cell's participating-bench accuracy and its two floors' —
        only cells whose outcome carries a complete vote record have one — and
        is what ``mean_vote_accuracy`` and the floor fields average
        (``vote_cells_scored`` counts the cells).
        Unsupplied, every vote mean is null and every count zero.

    ``merits`` (from :func:`merits_forecasts` over the same cells) is each
        merits cell's scored prediction and outcome: what the mean-of-engines
        reference on a merits stage block's paired figure is taken over
        (:func:`_engine_mean`). Unsupplied, a merits block carries no reference.

    ``cell_windows`` (``store.StratifiedRun.cell_windows`` from the same pass)
        names the counting window each cell's scored prediction sits in: what each
        pooled entry's ``windows`` composition counts, and the key of the
        ``by_protocol`` cut — one unranked entry per (predictor, window), a
        comparison over different events whenever one predictor's windows are
        read against each other. Unsupplied or empty — an all-versions build —
        no entry lists a composition and there is no cut.

    ``boundaries`` (from :func:`boundary_sides` over the same cells) is each
        cell's side of every registered harness boundary that admits it: what
        each pooled entry and each paired engine lists as ``boundaries`` — the
        cells before and after every boundary inside its span. Unsupplied, no
        figure lists one.

    ``provisioning`` (from :func:`cell_provisioning` over the same cells) is each
        cell's self-provisioning reading off its own retrieval log: what each
        pooled entry and each paired engine lists as ``self_provisioning``, and
        what each paired figure's ``common_record`` reading restricts its events
        by. Descriptive only — no rank key, headline figure or exclusion reads
        it. Unsupplied, no figure lists either.
    """
    cell_skills = skills or {}
    cert_cells: list[tuple[Evaluation, Stratum]] = []
    stage_cells: dict[str, list[tuple[Evaluation, Stratum]]] = defaultdict(list)
    ranked = (Stage.cert, first_moment(Stage.cert))
    for ev, stratum, stage, moment in cells:
        if (stage, moment) == ranked:
            cert_cells.append((ev, stratum))
        else:
            stage_cells[stage_moment_key(stage, moment)].append((ev, stratum))

    windows = cell_windows or {}
    frozen = process_scope == "frozen"
    by_series = _group_by_series(cert_cells, windows)
    paired = _paired(
        cert_cells,
        cell_skills,
        facts,
        windows,
        frozen=frozen,
        ranked=True,
        vote_scores=vote_scores,
        sides=boundaries,
        provisioning=provisioning,
    )
    standing = {
        engine.predictor_id: engine.rank
        for engine in (paired.entries if paired is not None else [])
        if engine.rank is not None
    }

    def entry(
        predictor_id: str, window: CountingWindow | None, strata: dict[Stratum, list[Evaluation]]
    ) -> LeaderboardEntry:
        evals = strata[FORWARD] + strata[RETROSPECTIVE] + strata[PROCEDURAL]
        rank = standing.get(predictor_id) if window is None else None
        return LeaderboardEntry(
            predictor_id=predictor_id,
            process_window=window_label(window),
            windows=(
                composition_of((_evaluation_key(ev) for ev in evals), windows)
                if window is None
                else []
            ),
            boundaries=_boundary_counts(evals, boundaries) if window is None else [],
            self_provisioning=(
                _provisioning_count(strata[FORWARD], provisioning) if window is None else None
            ),
            rank=rank,
            paired_events=paired.events if rank is not None and paired is not None else None,
            evaluators=len({ev.evaluator_id for ev in evals}),
            events_scored=_events_scored(evals),
            forward=_aggregate(strata[FORWARD], cell_skills, facts, vote_scores=vote_scores),
            retrospective=_aggregate(
                strata[RETROSPECTIVE], cell_skills, facts, vote_scores=vote_scores
            ),
            procedural=_aggregate(strata[PROCEDURAL], cell_skills, facts, vote_scores=vote_scores),
            by_band=_by_band(strata[FORWARD], cell_skills, facts, vote_scores=vote_scores),
            by_link=_by_link(strata[FORWARD], cell_skills, facts, vote_scores=vote_scores),
            big_case=(big_case or {}).get((predictor_id, window_label(window))),
        )

    entries = sorted(
        (entry(pid, None, strata) for pid, strata in _group_by_predictor(cert_cells).items()),
        key=lambda e: (e.rank is None, e.rank or 0, e.predictor_id),
    )
    cut = [entry(pid, window, strata) for pid, window, strata in _cut_series(by_series)]

    return Leaderboard(
        process_scope=process_scope,
        # Recorded on every build, `all` scope included: it states what the
        # freeze constants were, not that the partition was applied.
        frozen_process=frozen_process_record(),
        # The forward-claim rule and count the caller's stratify pass applied
        # (null only on a board constructed without the ledger in hand).
        forward_claim=forward_claim,
        # The same pass's leakage exclusion. An independent rule, so it rides
        # as its own block rather than folding into the count above.
        leakage_exclusion=leakage_exclusion,
        # The same pass's voided events: gradings of an event whose outcome
        # describes another petition, dropped before any stratum.
        voided_events=voided_events,
        # The same pass's run-collapse count. The cells below are survivors, so
        # this is the only surface on which a re-grade is visible at all.
        superseded_gradings=superseded_gradings,
        # The gate versions the ranked cells' baselines were read under. Taken
        # from the harness-stamped `base_rate_salience_version` rather than
        # re-derived, so the board reports the version each cell was actually
        # scored against — including a cell frozen at a version the live pass
        # has since moved off.
        salience_versions=sorted(
            {ev.base_rate_salience_version for ev, _ in cert_cells if ev.base_rate_salience_version}
        ),
        predictors_ranked=len(standing),
        events_scored=_events_scored(ev for ev, _ in cert_cells),
        evaluations_total=sum(
            _stratum_total(by_series, stratum) for stratum in (FORWARD, RETROSPECTIVE, PROCEDURAL)
        ),
        forward_evaluations=_stratum_total(by_series, FORWARD),
        retrospective_evaluations=_stratum_total(by_series, RETROSPECTIVE),
        procedural_evaluations=_stratum_total(by_series, PROCEDURAL),
        evaluator_agreement=dict(evaluators or {}),
        entries=entries,
        by_protocol=cut,
        paired=paired,
        stages={
            key: _stage_board(
                stage_cells[key],
                cell_skills,
                facts,
                windows,
                frozen=frozen,
                vote_scores=vote_scores,
                sides=boundaries,
                provisioning=provisioning,
                merits=merits,
                merits_cuts=merits_cuts,
            )
            for key in sorted(stage_cells)
        },
    )


# ---------------------------------------------------------------------------
# The set-aside: its record, and the sensitivity figures beside the default
# ---------------------------------------------------------------------------


def set_aside_record(set_aside: Sequence[SetAsideCell]) -> SetAsideRecord | None:
    """The same pass's set-aside record, or ``None`` where it set nothing aside.

    Shared by the leaderboard and the claim-score surface, so the two publish
    one count over one pass.
    """
    if not set_aside:
        return None
    by_reason: dict[str, int] = defaultdict(int)
    by_predictor: dict[str, int] = defaultdict(int)
    events: set[str] = set()
    for cell, reason in set_aside:
        evaluation = cell[0]
        by_reason[reason] += 1
        by_predictor[evaluation.predictor_id] += 1
        events.add(f"{evaluation.case_id} {evaluation.event_id} {reason}")
    return SetAsideRecord(
        excluded=len(set_aside),
        by_reason=dict(sorted(by_reason.items())),
        by_predictor=dict(sorted(by_predictor.items())),
        events=sorted(events),
    )


def set_aside_moved(set_aside: Sequence[SetAsideCell]) -> dict[tuple[str, str, Stratum], int]:
    """Set-aside gradings per moved (population, predictor, stratum) figure.

    The population is the board block the cell aggregates into: the ranked
    board's key for a cert first-moment cell, else its ``stages`` key.
    """
    moved: dict[tuple[str, str, Stratum], int] = defaultdict(int)
    for (evaluation, stratum, stage, moment), _reason in set_aside:
        moved[(stage_moment_key(stage, moment), evaluation.predictor_id, stratum)] += 1
    return dict(moved)


def leaderboard_set_aside_sensitivity(
    set_aside: Sequence[SetAsideCell], including: Leaderboard
) -> LeaderboardSetAsideSensitivity | None:
    """Each figure the set-aside moved, read off a board built with the set-aside cells counted.

    ``including`` is :func:`build_leaderboard` over the same pass's
    :meth:`~fedcourtsai.store.StratifiedRun.sensitivity_cells`, with every other
    input the default board took, so a line differs from its default figure by
    the set-aside cells and nothing else. ``None`` where nothing was set aside.
    """
    if not set_aside:
        return None
    ranked_key = stage_moment_key(Stage.cert, first_moment(Stage.cert))
    lines: list[LeaderboardSetAsideLine] = []
    for (population, predictor_id, stratum), count in sorted(set_aside_moved(set_aside).items()):
        entries: Sequence[LeaderboardEntry | LeaderboardStageEntry]
        if population == ranked_key:
            entries = including.entries
        else:
            block = including.stages.get(population)
            entries = block.entries if block is not None else []
        entry = next((e for e in entries if e.predictor_id == predictor_id), None)
        figure = getattr(entry, stratum) if entry is not None else None
        if figure is None:
            raise ValueError(
                f"the sensitivity board holds no {stratum} figure for {predictor_id} "
                f"in {population}, though {count} set-aside grading(s) sit there"
            )
        lines.append(
            LeaderboardSetAsideLine(
                population=population,
                predictor_id=predictor_id,
                stratum=stratum,
                set_aside=count,
                including=figure,
            )
        )
    ranked_moved = any(
        population == ranked_key for population, _p, _s in set_aside_moved(set_aside)
    )
    return LeaderboardSetAsideSensitivity(
        lines=lines, paired=including.paired if ranked_moved else None
    )
