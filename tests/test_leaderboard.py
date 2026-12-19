"""Leaderboard aggregation and stratification over a small fixture ledger."""

import itertools
import json
from collections.abc import Collection, Mapping, Sequence
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError
from typer.testing import CliRunner

from fedcourtsai import process_version, voids
from fedcourtsai.amicus_line import AMICUS_LINE_RULE
from fedcourtsai.cli import app
from fedcourtsai.integrity import (
    FORWARD,
    LEAKAGE_EXCLUSION_REASON,
    PROCEDURAL,
    RETROSPECTIVE,
    classify_stratum,
    forward_claim_record,
    leakage_record,
)
from fedcourtsai.leaderboard import (
    MIN_EVENTS_FOR_RELIABILITY,
    NO_STAGE_KEY,
    RELIABILITY_BIN_EDGES,
    CellFacts,
    CellSides,
    CellSkill,
    MeritsCutsInput,
    MeritsForecast,
    Provisioning,
    VoteScore,
    _evaluation_key,
    _scored_prediction,
    big_case_agreement,
    build_leaderboard,
    cell_facts,
    cell_provisioning,
    evaluator_agreement,
    kendall_tau_b,
    majority_votes,
    merits_forecasts,
    reliability_bin_index,
    signature_readings,
    skill_components,
    stage_moment_key,
    vote_scores,
)
from fedcourtsai.paths import CasePaths
from fedcourtsai.pipeline.evaluate import is_correct
from fedcourtsai.pipeline.moments import first_moment, moments_for
from fedcourtsai.process_version import (
    HARNESS_BOUNDARIES,
    BoundarySide,
    boundary_admits,
)
from fedcourtsai.schemas import (
    GRANTED_DISPOSITIONS,
    LINKED_KEY,
    NO_BAND_KEY,
    NO_LINK_KEY,
    UNLINKED_KEY,
    BaseRateBucket,
    BigCaseAssessment,
    BigCaseLeaderboard,
    ClaimScore,
    ClaimScoreBlock,
    ClaimScoreBoard,
    CountingWindow,
    Disposition,
    Engine,
    Evaluation,
    EventKind,
    Judgment,
    JusticeVote,
    Leaderboard,
    LeaderboardEntry,
    LeaderboardStratum,
    MeritsCutCase,
    MeritsCutCell,
    MeritsCutsFit,
    Moment,
    Outcome,
    PredictableEvent,
    Prediction,
    PredictionContext,
    ProcessVersion,
    RetrievalCall,
    RetrievalLog,
    SelfProvisioningCount,
    Stage,
    StatPack,
    StatPackTerm,
    StatPackTermSegment,
    Stratum,
    UsageRole,
    VoidedEvent,
    VoteProvenance,
    VoteValue,
)
from fedcourtsai.serialize import read_model, write_json, write_yaml
from fedcourtsai.store import iter_evaluations, iter_stratified_evaluations, stratify
from tests.conftest import bless_process

runner = CliRunner()

# The stage-annotated cell shape `iter_stratified_evaluations` yields and
# `build_leaderboard` consumes.
Cell = tuple[Evaluation, Stratum, Stage | None, Moment | None]

#: Sentinel: derive the stage's first moment rather than hard-coding one, so a
#: fixture that names a stage cannot accidentally pair it with another stage's
#: moment.
_DERIVE: Any = object()

#: The declared first moment of each stage that the vote gate turns on, read off
#: the register: `vote_accuracy` aggregates only where the *event* is a merits
#: moment, so a fixture asserting either side of that has to name a real id.
_MERITS_EVENT_ID = moments_for(Stage.merits)[0].event_id
_CERT_EVENT_ID = moments_for(Stage.cert)[0].event_id


def _moment_for(stage: Stage | None, moment: Moment | None) -> Moment | None:
    if moment is not _DERIVE:
        return moment
    return first_moment(stage) if stage is not None else None


def _evaluation(predictor_id: str, **kw: object) -> Evaluation:
    base: dict[str, object] = dict(
        case_id="scotus/123",
        event_id="evt-motion-stay",
        predictor_id=predictor_id,
        evaluator_id="eval-a",
        engine=Engine.claude_code,
        run_id="r1",
        created_at=datetime(2026, 6, 24, tzinfo=UTC),
        correct=1,
        brier_score=0.1,
        vote_accuracy=1.0,
        reasoning_quality=0.8,
    )
    base.update(kw)
    return Evaluation.model_validate(base)


def _forward(
    ev: Evaluation, stage: Stage | None = Stage.cert, moment: Moment | None = _DERIVE
) -> Cell:
    return (ev, FORWARD, stage, _moment_for(stage, moment))


def _retro(
    ev: Evaluation, stage: Stage | None = Stage.cert, moment: Moment | None = _DERIVE
) -> Cell:
    return (ev, RETROSPECTIVE, stage, _moment_for(stage, moment))


def _write(data_root: Path, ev: Evaluation) -> None:
    court, _, docket = ev.case_id.partition("/")
    path = (
        CasePaths(data_root, court, int(docket))
        .event(ev.event_id)
        .evaluation(ev.evaluator_id, ev.predictor_id, ev.run_id)
    )
    write_json(path, ev)


def _write_cell(  # noqa: PLR0913 - one keyword per artifact field a test varies
    data_root: Path,
    ev: Evaluation,
    *,
    predicted_at: datetime = datetime(2026, 6, 20, tzinfo=UTC),
    resolved_at: date = date(2026, 6, 23),
    disposition_basis: str = "standard",
    process_version: ProcessVersion | None = None,
    kind: EventKind = EventKind.petition,
    stage: Stage | None = None,
    context: PredictionContext | None = None,
    big_case_score: float | None = None,
    predicted_disposition: Disposition = Disposition.granted,
    actual_disposition: Disposition = Disposition.granted,
    prediction_run_id: str = "p1",
) -> None:
    """A full scored cell: evaluation plus the event, prediction, and outcome it targets.

    ``process_version`` stamps the prediction, which is what the frozen filter
    partitions on; ``None`` leaves it a shakedown cell. ``kind``/``stage`` land
    on the event.yaml the stratification join reads — the petition-kind default
    with a null stage is the committed-ledger shape, which stratifies as cert.
    ``context`` is the harness-frozen conditioning the realized-Term skill reads
    the band, version, and Term off. ``predicted_disposition`` and
    ``actual_disposition`` set the call and the outcome; each side's binary
    follows from its label. ``prediction_run_id`` names the prediction's run.
    """
    predicted_granted = int(predicted_disposition in GRANTED_DISPOSITIONS)
    _write(data_root, ev)
    court, _, docket = ev.case_id.partition("/")
    event = CasePaths(data_root, court, int(docket)).event(ev.event_id)
    write_yaml(
        event.event_file,
        PredictableEvent(
            event_id=ev.event_id,
            case_id=ev.case_id,
            kind=kind,
            stage=stage,
            title="Test event",
            resolved=True,
        ),
    )
    write_json(
        event.prediction(ev.predictor_id, prediction_run_id),
        Prediction(
            case_id=ev.case_id,
            event_id=ev.event_id,
            predictor_id=ev.predictor_id,
            engine=Engine.claude_code,
            run_id=prediction_run_id,
            created_at=predicted_at,
            input_snapshot="corpus",
            granted=predicted_granted,
            probability=0.7 if predicted_granted else 0.3,
            predicted_disposition=predicted_disposition,
            big_case_score=big_case_score,
            process_version=process_version,
            context=context,
        ),
    )
    write_json(
        event.outcome,
        Outcome.model_validate(
            dict(
                case_id=ev.case_id,
                event_id=ev.event_id,
                resolved_at=resolved_at,
                actual_disposition=actual_disposition,
                actual_granted=int(actual_disposition in GRANTED_DISPOSITIONS),
                disposition_basis=disposition_basis,
            )
        ),
    )


def test_classify_stratum_splits_on_resolution_vs_commit() -> None:
    predicted = datetime(2026, 6, 20, 12, 0, tzinfo=UTC)
    # Event resolved after the prediction -> a true forward forecast.
    assert classify_stratum(predicted, date(2026, 6, 23)) == FORWARD
    # Event resolved decades earlier -> retrospective by construction.
    assert classify_stratum(predicted, date(1950, 12, 11)) == RETROSPECTIVE
    # Same-day tie: the within-day ordering is unknowable, so the conservative
    # reading applies and the cell is never presented as forward.
    assert classify_stratum(predicted, date(2026, 6, 20)) == RETROSPECTIVE


def test_empty_ledger_is_empty_board() -> None:
    board = build_leaderboard([])
    assert board.predictors_ranked == 0
    assert board.evaluations_total == 0
    assert board.forward_evaluations == 0
    assert board.retrospective_evaluations == 0
    assert board.entries == []


def test_aggregates_per_predictor_per_stratum() -> None:
    cells = [
        _forward(_evaluation("alpha", correct=1, brier_score=0.1, event_id="evt-a")),
        _retro(
            _evaluation(
                "alpha", correct=0, brier_score=0.3, event_id="evt-b", evaluator_id="eval-b"
            )
        ),
        _forward(_evaluation("beta", correct=1, brier_score=0.2, event_id="evt-a")),
    ]
    board = build_leaderboard(cells)
    assert board.predictors_ranked == 2
    assert board.evaluations_total == 3
    assert board.forward_evaluations == 2
    assert board.retrospective_evaluations == 1
    alpha = next(e for e in board.entries if e.predictor_id == "alpha")
    # The strata never blend: one perfect forward cell, one missed retro cell.
    assert alpha.forward is not None and alpha.retrospective is not None
    assert alpha.forward.accuracy == 1.0
    assert alpha.forward.mean_brier_score == 0.1
    assert alpha.retrospective.accuracy == 0.0
    assert alpha.retrospective.mean_brier_score == 0.3
    assert alpha.evaluators == 2
    # A stratum with no cells is null, never zero-filled.
    beta = next(e for e in board.entries if e.predictor_id == "beta")
    assert beta.retrospective is None


def test_ranking_orders_by_forward_accuracy_then_brier_over_the_paired_events() -> None:
    cells = [
        # No forward cells at all: outside the paired set, so unranked and
        # listed after every ranked entry, however strong its retrospective
        # numbers — retrospective cells are not paired, so they break no tie.
        _retro(_evaluation("retro-only", correct=1, brier_score=0.05)),
        _forward(_evaluation("low", correct=0, brier_score=0.1)),
        _forward(_evaluation("high", correct=1, brier_score=0.4)),
        _forward(_evaluation("mid-a", correct=1, brier_score=0.5)),
        _forward(_evaluation("mid-b", correct=1, brier_score=0.2)),
    ]
    board = build_leaderboard(cells)
    order = [(e.rank, e.predictor_id) for e in board.entries]
    # Forward accuracy desc; perfect-but-tied predictors split on forward Brier
    # (lower wins); the rank is read over the one event all four share.
    assert order == [
        (1, "mid-b"),
        (2, "high"),
        (3, "mid-a"),
        (4, "low"),
        (None, "retro-only"),
    ]
    assert board.paired is not None
    assert board.paired.predictors == ["high", "low", "mid-a", "mid-b"]
    assert board.paired.events == 1
    assert [e.paired_events for e in board.entries] == [1, 1, 1, 1, None]
    assert board.predictors_ranked == 4


def test_accuracy_averages_only_over_the_cells_reporting_correct() -> None:
    """A null `correct` leaves both halves of the fraction, never a zero.

    The stamp clears `correct` where the committed prediction or outcome it
    compares was unreadable, so a null is a *missing* figure. Entering it as a
    wrong call would score a missing artifact against the predictor on the
    board's first rank key, so it drops out of the numerator and the
    denominator alike — which `accuracy_scored` publishes, as every other
    column publishes its own.
    """
    cells = [
        _forward(_evaluation("alpha", correct=1, event_id="evt-a")),
        _forward(_evaluation("alpha", correct=None, event_id="evt-b")),
        _forward(_evaluation("alpha", correct=0, event_id="evt-c")),
    ]
    stratum = build_leaderboard(cells).entries[0].forward
    assert stratum is not None
    assert stratum.evaluations == 3
    # 1/2, not 1/3 — the null cell is out of both halves.
    assert stratum.accuracy == 0.5
    assert stratum.accuracy_scored == 2


def test_a_stratum_with_no_reported_correct_has_no_accuracy_and_sorts_last() -> None:
    """All-null `correct` -> a null column, and the rank sentinel puts it last.

    A predictor whose cells the stamp could not score has no accuracy to
    publish, and publishing a 0.0 would both invent a figure and rank it as the
    worst possible forecaster. It sorts behind a predictor that genuinely
    scored 0 — a real zero is evidence, a missing figure is not — and ahead of
    nothing, since having no forward stratum at all takes the same sentinel.
    """
    cells = [
        _forward(_evaluation("unscored", correct=None, brier_score=None, event_id="evt-a")),
        _forward(_evaluation("wrong", correct=0, brier_score=0.9, event_id="evt-a")),
        _forward(_evaluation("right", correct=1, brier_score=0.1, event_id="evt-a")),
    ]
    board = build_leaderboard(cells)
    unscored = next(e for e in board.entries if e.predictor_id == "unscored")
    assert unscored.forward is not None
    assert unscored.forward.accuracy is None
    assert unscored.forward.accuracy_scored == 0
    assert unscored.forward.evaluations == 1
    assert [e.predictor_id for e in board.entries] == ["right", "wrong", "unscored"]


def test_missing_optionals_average_only_over_present() -> None:
    cells = [
        _forward(_evaluation("alpha", brier_score=0.2, reasoning_quality=None)),
        _forward(_evaluation("alpha", brier_score=None, reasoning_quality=0.6)),
    ]
    stratum = build_leaderboard(cells).entries[0].forward
    assert stratum is not None
    assert stratum.mean_brier_score == 0.2
    assert stratum.mean_reasoning_quality == 0.6


def test_the_vote_mean_averages_the_recomputed_scores_not_the_evaluators() -> None:
    """The board averages its own per-cell figure, over the cells that have one.

    `vote_accuracy` on a committed `Evaluation` is the evaluator's arithmetic
    over a denominator the predictor partly chose, so the board averages the
    participating-bench score `vote_scores` recomputes instead. The evaluator's
    0.5 below never enters; the cell without a recomputed score (its outcome's
    record incomplete) does not either, and `vote_cells_scored` says one.
    """
    scored = _evaluation("alpha", event_id=_MERITS_EVENT_ID, run_id="r1", vote_accuracy=0.5)
    unscored = _evaluation("alpha", event_id=_MERITS_EVENT_ID, run_id="r2", vote_accuracy=1.0)
    cells = [_forward(scored, Stage.merits), _forward(unscored, Stage.merits)]
    key = stage_moment_key(Stage.merits, first_moment(Stage.merits))
    board = build_leaderboard(cells, vote_scores={_evaluation_key(scored): _model_only(7 / 9)})
    stratum = board.stages[key].entries[0].forward
    assert stratum is not None
    assert stratum.evaluations == 2
    assert stratum.mean_vote_accuracy == pytest.approx(7 / 9)
    assert stratum.vote_cells_scored == 1


def _model_only(model: float) -> VoteScore:
    """A vote score with no floors, as on an outcome seating a Justice neither bloc holds."""
    return VoteScore(model=model, unanimity=None, majority_alignment=None)


def test_a_board_built_without_vote_scores_scores_no_votes() -> None:
    """Fail closed: a vote mean never averages records nobody read for completeness."""
    cells = [
        _forward(_evaluation("alpha", event_id=_MERITS_EVENT_ID, vote_accuracy=0.5), Stage.merits)
    ]
    key = stage_moment_key(Stage.merits, first_moment(Stage.merits))
    stratum = build_leaderboard(cells).stages[key].entries[0].forward
    assert stratum is not None
    assert stratum.mean_vote_accuracy is None
    assert stratum.vote_cells_scored == 0


_SITTING = ("Roberts", "Thomas", "Alito", "Sotomayor", "Kagan", "Gorsuch", "Kavanaugh", "Barrett")


def _write_voting_cell(
    data_root: Path,
    ev: Evaluation,
    *,
    predicted: list[JusticeVote],
    complete: bool | None,
) -> None:
    """A merits cell: the evaluation, the scored prediction, and an outcome whose
    record is complete, partial (``False``), or absent (``None``). The record is
    eight sitting Justices and one who took no part."""
    _write(data_root, ev)
    court, _, docket = ev.case_id.partition("/")
    event = CasePaths(data_root, court, int(docket)).event(ev.event_id)
    write_json(
        event.prediction(ev.predictor_id, "p1"),
        Prediction(
            case_id=ev.case_id,
            event_id=ev.event_id,
            predictor_id=ev.predictor_id,
            engine=Engine.claude_code,
            run_id="p1",
            created_at=datetime(2026, 6, 20, tzinfo=UTC),
            input_snapshot="corpus",
            granted=1,
            probability=0.7,
            predicted_disposition=Disposition.other,
            judgment=Judgment.reversed,
            votes=predicted,
        ),
    )
    actual = [JusticeVote(justice=name, vote=VoteValue.majority) for name in _SITTING]
    actual.append(JusticeVote(justice="Jackson", vote=VoteValue.did_not_participate))
    record: dict[str, Any] = {}
    if complete is not None:
        record = {
            "votes": actual if complete else actual[:2],
            "vote_provenance": VoteProvenance(
                source="supremecourt-opinions", participating=8, complete=complete
            ),
        }
    write_json(
        event.outcome,
        Outcome(
            case_id=ev.case_id,
            event_id=ev.event_id,
            resolved_at=date(2026, 6, 23),
            actual_disposition=Disposition.other,
            actual_granted=1,
            judgment=Judgment.reversed,
            **record,
        ),
    )


def test_vote_scores_recompute_over_the_participating_bench(tmp_path: Path) -> None:
    """The denominator is the sitting bench, whatever the predictor named.

    A prediction naming one Justice, right, against a complete record of eight
    sitting: 1/8, not the 1/1 an intersection would give — so trimming the list
    to the sure calls can only cost. A correct call on the Justice who took no
    part scores nothing, and full names read as the roster's surnames. A cell
    on an incomplete or unprovenanced record, or off the merits moment, has no
    score at all.
    """
    data_root = tmp_path / "data"
    full = [JusticeVote(justice=f"Justice {n}", vote=VoteValue.majority) for n in _SITTING]
    trimmed = [JusticeVote(justice="John G. Roberts, Jr.", vote=VoteValue.majority)]
    free = [*trimmed, JusticeVote(justice="Jackson", vote=VoteValue.did_not_participate)]
    cases = {
        "full": (full, True, _MERITS_EVENT_ID),
        "trimmed": (trimmed, True, _MERITS_EVENT_ID),
        "free": (free, True, _MERITS_EVENT_ID),
        "partial": (full, False, _MERITS_EVENT_ID),
        "unprovenanced": (full, None, _MERITS_EVENT_ID),
    }
    evs: dict[str, Evaluation] = {}
    for i, (name, (predicted, complete, event_id)) in enumerate(cases.items(), start=1):
        ev = _evaluation(
            "alpha",
            case_id=f"scotus/{i}",
            event_id=event_id,
            prediction_run_id="p1",
            vote_accuracy=None,
        )
        _write_voting_cell(data_root, ev, predicted=predicted, complete=complete)
        evs[name] = ev
    cert = _evaluation("alpha", case_id="scotus/9", event_id=_CERT_EVENT_ID, prediction_run_id="p1")
    cells = [_forward(ev, Stage.merits) for ev in evs.values()] + [_forward(cert)]
    scores = vote_scores(cells, data_root)
    assert {key: score.model for key, score in scores.items()} == {
        _evaluation_key(evs["full"]): 1.0,
        _evaluation_key(evs["trimmed"]): 1 / 8,
        _evaluation_key(evs["free"]): 1 / 8,
    }
    # The floors read the same outcome: eight sitting, all with the judgment,
    # six of them the conservative bloc.
    for score in scores.values():
        assert score.unanimity == 1.0
        assert score.majority_alignment == pytest.approx(6 / 8)


def test_the_vote_floors_pair_with_the_vote_mean_and_the_lift_takes_the_stronger() -> None:
    """Both floors average over exactly the vote mean's gradings, and the lift is
    the mean minus whichever floor is stronger on them."""
    a = _evaluation("alpha", case_id="scotus/1", event_id=_MERITS_EVENT_ID, run_id="r1")
    b = _evaluation("alpha", case_id="scotus/2", event_id=_MERITS_EVENT_ID, run_id="r2")
    off = _evaluation("alpha", case_id="scotus/3", event_id=_MERITS_EVENT_ID, run_id="r3")
    cells = [_forward(ev, Stage.merits) for ev in (a, b, off)]
    key = stage_moment_key(Stage.merits, first_moment(Stage.merits))
    scores = {
        _evaluation_key(a): VoteScore(model=0.9, unanimity=1.0, majority_alignment=0.8),
        _evaluation_key(b): VoteScore(model=0.7, unanimity=0.6, majority_alignment=0.4),
    }
    stratum = build_leaderboard(cells, vote_scores=scores).stages[key].entries[0].forward
    assert stratum is not None
    assert stratum.vote_cells_scored == 2
    assert stratum.vote_events_scored == 2
    assert stratum.mean_vote_accuracy == pytest.approx(0.8)
    assert stratum.unanimity_vote_accuracy == pytest.approx(0.8)
    assert stratum.majority_alignment_vote_accuracy == pytest.approx(0.6)
    # The stronger floor is unanimity's 0.8, so the lift is 0; the weaker
    # would give 0.2.
    assert stratum.vote_accuracy_lift == pytest.approx(0.0)


def test_a_vote_floor_missing_on_any_grading_leaves_every_floor_null_and_unserialized() -> None:
    """A floor over fewer gradings than the mean is an unpaired difference."""
    a = _evaluation("alpha", case_id="scotus/1", event_id=_MERITS_EVENT_ID, run_id="r1")
    b = _evaluation("alpha", case_id="scotus/2", event_id=_MERITS_EVENT_ID, run_id="r2")
    cells = [_forward(ev, Stage.merits) for ev in (a, b)]
    key = stage_moment_key(Stage.merits, first_moment(Stage.merits))
    scores = {
        _evaluation_key(a): VoteScore(model=0.9, unanimity=1.0, majority_alignment=0.6),
        _evaluation_key(b): _model_only(0.7),
    }
    stratum = build_leaderboard(cells, vote_scores=scores).stages[key].entries[0].forward
    assert stratum is not None
    assert stratum.mean_vote_accuracy == pytest.approx(0.8)
    assert stratum.unanimity_vote_accuracy is None
    assert stratum.majority_alignment_vote_accuracy is None
    assert stratum.vote_accuracy_lift is None
    payload = stratum.model_dump(mode="json")
    for name in (
        "unanimity_vote_accuracy",
        "majority_alignment_vote_accuracy",
        "vote_accuracy_lift",
    ):
        assert name not in payload
    assert payload["vote_events_scored"] == 2


def test_a_zero_vote_lift_is_still_serialized() -> None:
    """Only a null floor is omitted: a lift of exactly zero is a reading."""
    a = _evaluation("alpha", event_id=_MERITS_EVENT_ID, run_id="r1")
    key = stage_moment_key(Stage.merits, first_moment(Stage.merits))
    scores = {_evaluation_key(a): VoteScore(model=1.0, unanimity=1.0, majority_alignment=0.5)}
    stratum = (
        build_leaderboard([_forward(a, Stage.merits)], vote_scores=scores)
        .stages[key]
        .entries[0]
        .forward
    )
    assert stratum is not None
    assert stratum.model_dump(mode="json")["vote_accuracy_lift"] == 0.0


def test_cert_stage_vote_accuracy_never_enters_the_ranked_mean() -> None:
    """The stage gate at the aggregate, where the prohibition actually bites.

    An individual cert vote is never scored (`docs/decision-model.md`), and the
    board reads committed `Evaluation` records — so the per-cell gate cannot
    speak for a record written before it existed or by an evaluator that
    computed the field itself. A cert-moment evaluation carrying a populated
    `vote_accuracy` still leaves the ranked board's `mean_vote_accuracy` null,
    while the identical figure on the merits moment aggregates. Remove the gate
    in `pipeline.moments.scores_votes` and the first assertion reads 0.5.
    """
    cert = _evaluation("alpha", event_id=_CERT_EVENT_ID, vote_accuracy=0.5)
    ranked = (
        build_leaderboard([_forward(cert)], vote_scores={_evaluation_key(cert): _model_only(0.5)})
        .entries[0]
        .forward
    )
    assert ranked is not None
    assert ranked.evaluations == 1  # the cell still counts; only its votes do not
    assert ranked.mean_vote_accuracy is None

    merits = _evaluation("alpha", event_id=_MERITS_EVENT_ID, vote_accuracy=0.5)
    merits_cells = [_forward(merits, Stage.merits)]
    block = build_leaderboard(
        merits_cells, vote_scores={_evaluation_key(merits): _model_only(0.5)}
    ).stages[stage_moment_key(Stage.merits, first_moment(Stage.merits))]
    scored = block.entries[0].forward
    assert scored is not None
    assert scored.mean_vote_accuracy == 0.5


def test_the_vote_gate_reads_the_cell_not_the_block_it_landed_in() -> None:
    """The gate keys on the cell's own event, never on its block's stage.

    An undeclared event stratified into the merits block is still denied: the
    register is the authority on stage, and the join that placed the cell is
    not. Without this the aggregate could be rewritten to trust the block —
    cheaper, and wrong in exactly the direction the prohibition guards.
    """
    stray = _evaluation("alpha", event_id="evt-motion-stay", vote_accuracy=0.5)
    stray_cells = [_forward(stray, Stage.merits)]
    block = build_leaderboard(
        stray_cells, vote_scores={_evaluation_key(stray): _model_only(0.5)}
    ).stages[stage_moment_key(Stage.merits, first_moment(Stage.merits))]
    stratum = block.entries[0].forward
    assert stratum is not None
    assert stratum.evaluations == 1  # the cell aggregates; only its votes do not
    assert stratum.mean_vote_accuracy is None


def test_all_optionals_absent_stay_none() -> None:
    cells = [
        _forward(_evaluation("alpha", brier_score=None, vote_accuracy=None, reasoning_quality=None))
    ]
    stratum = build_leaderboard(cells).entries[0].forward
    assert stratum is not None
    assert stratum.mean_brier_score is None
    assert stratum.mean_vote_accuracy is None
    assert stratum.mean_reasoning_quality is None
    assert stratum.population_brier_skill_score is None


def test_brier_skill_score_aggregates_over_present_cells() -> None:
    # The skill column covers only cells carrying a baseline, and admits
    # negative skill (a forecast worse than the segment base rate).
    scored = [_evaluation("alpha", event_id="evt-a"), _evaluation("alpha", event_id="evt-b")]
    unscored = _evaluation("alpha", event_id="evt-c")
    cells = [_forward(ev) for ev in [*scored, unscored]]
    stratum = (
        build_leaderboard(
            cells,
            skills={
                _evaluation_key(scored[0]): CellSkill(brier=0.06, prior_term_baseline=0.1),
                _evaluation_key(scored[1]): CellSkill(brier=0.24, prior_term_baseline=0.2),
            },
        )
        .entries[0]
        .forward
    )
    assert stratum is not None
    # A ratio of sums (0.30 Brier over 0.30 baseline = 0.0), not the mean of the
    # per-cell ratios +0.4 and -0.2 that the same two cells would give (+0.1).
    assert stratum.population_brier_skill_score == pytest.approx(0.0)
    assert stratum.skill_scored == 2


def test_skill_aggregates_as_a_ratio_of_sums_not_a_mean_of_ratios() -> None:
    """The estimator, pinned on the case that separates them.

    Two cells: a low-baseline denial the forecast nearly nails, and a
    high-baseline grant it misses. Per-cell ratios are +0.99 and -1.0, which
    average to a near-zero saying the forecast was about as good as its
    baseline; the population skill divides total Brier by total baseline Brier
    and reports the -0.96 the cells actually add up to. Cert's class imbalance
    makes this the difference between paying a predictor to under-forecast
    grants and not.
    """
    cheap = _evaluation("alpha", event_id="evt-cheap")
    dear = _evaluation("alpha", event_id="evt-dear")
    stratum = (
        build_leaderboard(
            [_forward(cheap), _forward(dear)],
            skills={
                _evaluation_key(cheap): CellSkill(brier=0.0001, prior_term_baseline=0.01),
                _evaluation_key(dear): CellSkill(brier=0.9, prior_term_baseline=0.45),
            },
        )
        .entries[0]
        .forward
    )
    assert stratum is not None
    per_cell_mean = ((1 - 0.0001 / 0.01) + (1 - 0.9 / 0.45)) / 2
    assert per_cell_mean == pytest.approx(-0.00500, abs=1e-5)
    assert stratum.population_brier_skill_score == pytest.approx(1 - 0.9001 / 0.46)
    assert stratum.population_brier_skill_score == pytest.approx(-0.9567, abs=1e-4)


def test_iter_evaluations_missing_ledger_is_empty(tmp_path: Path) -> None:
    assert iter_evaluations(tmp_path) == []
    assert iter_stratified_evaluations(tmp_path) == []


def test_iter_evaluations_reads_ledger(tmp_path: Path) -> None:
    _write(tmp_path, _evaluation("alpha", event_id="evt-a"))
    _write(tmp_path, _evaluation("beta", event_id="evt-b"))
    found = iter_evaluations(tmp_path)
    assert {e.predictor_id for e in found} == {"alpha", "beta"}


def test_iter_stratified_evaluations_joins_prediction_and_outcome(tmp_path: Path) -> None:
    # A prediction committed before resolution is forward; one committed after
    # (a different event) is retrospective.
    _write_cell(
        tmp_path,
        _evaluation("alpha", event_id="evt-a"),
        predicted_at=datetime(2026, 6, 20, tzinfo=UTC),
        resolved_at=date(2026, 6, 23),
    )
    _write_cell(
        tmp_path,
        _evaluation("alpha", event_id="evt-b"),
        predicted_at=datetime(2026, 6, 20, tzinfo=UTC),
        resolved_at=date(1950, 12, 11),
    )
    strata = {
        ev.event_id: stratum
        for ev, stratum, _stage, _moment in iter_stratified_evaluations(tmp_path, frozen_only=False)
    }
    assert strata == {"evt-a": FORWARD, "evt-b": RETROSPECTIVE}


def test_iter_stratified_evaluations_normalizes_the_event_stage(tmp_path: Path) -> None:
    # The join reads each event's stage off its event.yaml, normalized for
    # stratification: an explicit stage passes through; a null stage on a
    # petition/appeal-kind event reads as cert (the case-baseline kinds resolve
    # on the cert standard by construction); a null stage on any other kind
    # stays no-stage, never guessed.
    _write_cell(tmp_path, _evaluation("p", event_id="evt-a"), kind=EventKind.petition, stage=None)
    _write_cell(tmp_path, _evaluation("p", event_id="evt-b"), kind=EventKind.appeal, stage=None)
    _write_cell(
        tmp_path,
        _evaluation("p", event_id="evt-c"),
        kind=EventKind.motion,
        stage=Stage.interim,
    )
    _write_cell(tmp_path, _evaluation("p", event_id="evt-d"), kind=EventKind.motion, stage=None)
    stages = {
        ev.event_id: stage
        for ev, _stratum, stage, _moment in iter_stratified_evaluations(tmp_path, frozen_only=False)
    }
    assert stages == {
        "evt-a": Stage.cert,
        "evt-b": Stage.cert,
        "evt-c": Stage.interim,
        "evt-d": None,
    }


def test_committed_interim_cell_lands_in_the_stages_block_not_the_cert_board(
    tmp_path: Path,
) -> None:
    # End to end over the committed ledger: an evaluated interim cell — the
    # shape the interim predict path produces (motion-kind event, interim
    # stage) — flows through the join into the leaderboard's `stages` block,
    # never the ranked cert board or its counts.
    _write_cell(tmp_path, _evaluation("cert-p", event_id="evt-a"))
    _write_cell(
        tmp_path,
        _evaluation("interim-p", event_id="evt-motion-disposition"),
        kind=EventKind.motion,
        stage=Stage.interim,
    )
    board = build_leaderboard(list(iter_stratified_evaluations(tmp_path, frozen_only=False)))
    assert [e.predictor_id for e in board.entries] == ["cert-p"]
    assert board.evaluations_total == 1  # cert only
    # The join normalizes the file's unrecorded moment to the stage's first,
    # so the cell aggregates into the keyed block, not the bare-stage one.
    interim = board.stages["interim@arrival"]
    assert [e.predictor_id for e in interim.entries] == ["interim-p"]
    assert interim.evaluations_total == 1


def test_cli_writes_valid_sorted_leaderboard(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    _write_cell(data_root, _evaluation("alpha", correct=0, brier_score=0.3, event_id="evt-a"))
    _write_cell(data_root, _evaluation("beta", correct=1, brier_score=0.2, event_id="evt-a"))
    out = tmp_path / "leaderboard.json"
    result = runner.invoke(
        app,
        ["leaderboard", "--out", str(out), "--all-versions"],
        env={"FEDCOURTS_DATA_ROOT": str(data_root)},
    )
    assert result.exit_code == 0, result.output
    assert "2 forward / 0 retrospective" in result.output
    board = read_model(out, Leaderboard)
    assert board.process_scope == "all"
    assert [(e.rank, e.predictor_id) for e in board.entries] == [(1, "beta"), (2, "alpha")]
    # Deterministic: a second run reproduces the file byte for byte.
    first = out.read_text()
    runner.invoke(
        app,
        ["leaderboard", "--out", str(out), "--all-versions"],
        env={"FEDCOURTS_DATA_ROOT": str(data_root)},
    )
    assert out.read_text() == first


def test_mootness_outcome_routes_to_the_procedural_stratum(tmp_path: Path) -> None:
    # A mootness-basis outcome (a Munsingwear vacatur, a dismissal as moot)
    # carries a label that tracks vacatur practice, not cert-worthiness — the
    # cell segments into the procedural stratum regardless of timing, even
    # when the prediction was a true forward forecast.
    ev = _evaluation("p-moot")
    _write_cell(
        tmp_path,
        ev,
        predicted_at=datetime(2026, 6, 20, tzinfo=UTC),
        resolved_at=date(2026, 6, 23),  # timing alone would read forward
        disposition_basis="mootness",
    )
    ((_, stratum, _stage, _moment),) = iter_stratified_evaluations(tmp_path, frozen_only=False)
    assert stratum == PROCEDURAL


def test_procedural_cells_aggregate_separately_and_never_rank(tmp_path: Path) -> None:
    # Predictor A: one real forward win. Predictor B: a perfect score that is
    # purely procedural. A must outrank B — procedural accuracy buys no rank —
    # and the totals must report the segmentation.
    board = build_leaderboard(
        [
            (
                _evaluation("a", correct=1, brier_score=0.1),
                FORWARD,
                Stage.cert,
                Moment.distribution,
            ),
            (
                _evaluation("b", correct=1, brier_score=0.0),
                PROCEDURAL,
                Stage.cert,
                Moment.distribution,
            ),
        ]
    )
    assert [e.predictor_id for e in board.entries] == ["a", "b"]
    a, b = board.entries
    assert a.forward is not None and a.procedural is None
    assert b.forward is None and b.retrospective is None
    assert b.procedural is not None and b.procedural.accuracy == 1.0
    assert board.procedural_evaluations == 1
    assert board.evaluations_total == 2
    assert board.forward_evaluations == 1


def test_non_cert_stages_report_separately_and_never_rank() -> None:
    # The ranked board is cert's FIRST moment. An interim cell and a stage-less
    # cell land in their own `stage@moment` blocks — out of the entries, out of
    # the top-level counts, never pooled with cert or with each other.
    board = build_leaderboard(
        [
            (
                _evaluation("a", correct=1, brier_score=0.1),
                FORWARD,
                Stage.cert,
                Moment.distribution,
            ),
            (_evaluation("b", correct=1, brier_score=0.0), FORWARD, Stage.interim, Moment.arrival),
            (_evaluation("c", correct=0, brier_score=0.5), RETROSPECTIVE, None, None),
        ]
    )
    assert [e.predictor_id for e in board.entries] == ["a"]
    assert board.predictors_ranked == 1
    assert board.evaluations_total == 1  # cert only; each stage carries its own
    assert set(board.stages) == {"interim@arrival", NO_STAGE_KEY}
    interim = board.stages["interim@arrival"]
    assert interim.evaluations_total == 1
    assert interim.forward_evaluations == 1
    (b_entry,) = interim.entries
    assert b_entry.predictor_id == "b"
    assert b_entry.forward is not None and b_entry.forward.accuracy == 1.0
    no_stage = board.stages[NO_STAGE_KEY]
    assert no_stage.retrospective_evaluations == 1


def test_the_empty_stage_axis_is_omitted_from_the_payload() -> None:
    # The StatPack omit-when-absent rule: an all-cert board serializes with no
    # `stages` key at all — which is also what keeps the committed
    # metrics/leaderboard.json byte-identical.
    all_cert = build_leaderboard([_forward(_evaluation("a"))])
    assert "stages" not in all_cert.model_dump(mode="json")
    with_stage = build_leaderboard([_forward(_evaluation("a"), stage=Stage.interim)])
    # Keyed on the pair, because two moments of one stage are two populations.
    assert "interim@arrival" in with_stage.model_dump(mode="json")["stages"]


def test_skill_scored_counts_the_skill_figures_denominator() -> None:
    # The silent gap between the skill column's denominator and `evaluations`
    # must be visible: three cells, two carrying a baseline to score against.
    scored = [_evaluation("alpha", event_id="evt-a"), _evaluation("alpha", event_id="evt-b")]
    cells = [_forward(ev) for ev in [*scored, _evaluation("alpha", event_id="evt-c")]]
    stratum = (
        build_leaderboard(
            cells,
            skills={
                _evaluation_key(ev): CellSkill(brier=0.1, prior_term_baseline=0.2) for ev in scored
            },
        )
        .entries[0]
        .forward
    )
    assert stratum is not None
    assert stratum.evaluations == 3
    assert stratum.skill_scored == 2
    assert stratum.population_brier_skill_score == pytest.approx(1 - 0.2 / 0.4)


# --- realized-Term skill: the ex-post complement to the prior-Term mean -----------


def _statpack(*, resolved: int = 72, grants: int = 32, version: str = "sal-v1") -> StatPack:
    """A pack whose OT2025 `high` band carries the published OT2025 counts."""
    return StatPack(
        corpus_rows=1,
        terms=[
            StatPackTerm(
                term=2025,
                base_rates=BaseRateBucket(),
                salience_version=version,
                segments=[
                    StatPackTermSegment(
                        band="high",
                        resolved=resolved,
                        weighted_resolved=resolved,
                        est_grant_rate=grants / resolved,
                        prefix_resolved=resolved,
                        prefix_weighted_resolved=resolved,
                        prefix_est_grant_rate=grants / resolved,
                    )
                ],
            )
        ],
    )


def _frozen_context() -> PredictionContext:
    return PredictionContext(
        mode="forward",
        snapshot_date=date(2026, 1, 5),
        signals_observable=True,
        distribution_count=3,
        band="high",
        salience_version="sal-v1",
        term=2025,
    )


def test_realized_term_skill_aggregates_with_its_own_denominator() -> None:
    # Its own `*_scored` count, separate from the prior-Term column's: the two
    # omit different cells, so one denominator cannot stand for both — and each
    # divides only its own sums.
    both = _evaluation("alpha", event_id="evt-a")
    prior_only = _evaluation("alpha", event_id="evt-b")
    stratum = (
        build_leaderboard(
            [_forward(both), _forward(prior_only)],
            skills={
                _evaluation_key(both): CellSkill(
                    brier=0.1, prior_term_baseline=0.2, realized_term_baseline=0.05
                ),
                _evaluation_key(prior_only): CellSkill(brier=0.1, prior_term_baseline=0.2),
            },
        )
        .entries[0]
        .forward
    )
    assert stratum is not None
    assert stratum.evaluations == 2
    assert stratum.skill_scored == 2
    assert stratum.population_brier_skill_score == pytest.approx(1 - 0.2 / 0.4)
    # The cell with no realized-Term baseline is left out, never a zero — and
    # the realized figure divides by 0.05 alone, not by the prior column's sum.
    assert stratum.realized_term_skill_scored == 1
    assert stratum.population_realized_term_skill_score == pytest.approx(1 - 0.1 / 0.05)


def test_realized_term_skill_is_absent_when_nothing_scored() -> None:
    stratum = build_leaderboard([_forward(_evaluation("alpha"))]).entries[0].forward
    assert stratum is not None
    assert stratum.population_realized_term_skill_score is None
    assert stratum.realized_term_skill_scored == 0


def test_realized_term_skill_never_moves_the_ranking() -> None:
    # It is ex post — no predictor could have known its Term's realized rate —
    # so it must not rank, in-season or ever. The two predictors are identical
    # on every key the ranking reads (accuracy, Brier, stratum), so the realized
    # column is the ONLY thing that could reorder them: the tie must still break
    # on `predictor_id`, not on the skill it is handed.
    alpha = _evaluation("alpha", correct=1, brier_score=0.2)
    beta = _evaluation("beta", correct=1, brier_score=0.2)
    cells = [_forward(alpha), _forward(beta)]
    assert [e.predictor_id for e in build_leaderboard(cells).entries] == ["alpha", "beta"]
    with_skill = build_leaderboard(
        cells,
        skills={
            _evaluation_key(alpha): CellSkill(brier=0.2, realized_term_baseline=0.1),
            _evaluation_key(beta): CellSkill(brier=0.2, realized_term_baseline=0.9),
        },
    )
    assert [e.predictor_id for e in with_skill.entries] == ["alpha", "beta"]
    # …and it did land in the aggregates, so the test is not passing vacuously.
    assert with_skill.entries[0].forward is not None
    assert with_skill.entries[0].forward.population_realized_term_skill_score == pytest.approx(
        1 - 2.0
    )


def test_skill_components_scores_the_frozen_band_against_its_own_term(
    tmp_path: Path,
) -> None:
    """End to end over a fixture ledger, hand-computed.

    OT2025's `high` band is 32 weighted grants over 72 resolved; the scored case
    was granted, so its leave-one-out baseline is 31/71 and the baseline Brier
    it contributes is `(31/71 - 1)**2`. The prior-Term baseline rides in the
    same record, from the evaluator's own `segment_base_rate`.
    """
    ev = _evaluation(
        "alpha",
        brier_score=0.25,
        base_rate_basis="risk_set",
        segment_base_rate=0.4,
        brier_skill_score=1 - 0.25 / 0.36,
    )
    _write_cell(tmp_path, ev, context=_frozen_context())
    cells = iter_stratified_evaluations(tmp_path, frozen_only=False)
    (cell,) = skill_components(cells, tmp_path, _statpack()).values()
    assert cell.brier == pytest.approx(0.25)
    assert cell.prior_term_baseline == pytest.approx((0.4 - 1) ** 2)
    assert cell.realized_term_baseline == pytest.approx((31 / 71 - 1) ** 2)


def test_skill_components_omits_a_realized_baseline_it_cannot_pair(tmp_path: Path) -> None:
    """Four omissions, each visible rather than substituted.

    A non-cert cell has no salience band, so nothing to realize; a
    `terminal`-basis cell would need the band re-derived from the corpus row,
    which the committed ledger does not carry, so scoring it here would pair
    this number with a different band population than the prior-Term one beside
    it; a cell whose prediction froze no context has no band at all; and a pack
    carrying the Term under another salience version offers nothing the band
    name means anything under.
    """
    cert = _evaluation("alpha", event_id="evt-cert", base_rate_basis="risk_set")
    interim = _evaluation("alpha", event_id="evt-interim", base_rate_basis="risk_set")
    terminal = _evaluation("alpha", event_id="evt-terminal", base_rate_basis="terminal")
    contextless = _evaluation("alpha", event_id="evt-bare", base_rate_basis="risk_set")
    _write_cell(tmp_path, cert, context=_frozen_context())
    _write_cell(tmp_path, interim, context=_frozen_context(), stage=Stage.interim)
    _write_cell(tmp_path, terminal, context=_frozen_context())
    _write_cell(tmp_path, contextless, context=None)
    cells = iter_stratified_evaluations(tmp_path, frozen_only=False)

    def realized(pack: StatPack | None) -> set[str]:
        return {
            key[1]
            for key, cell in skill_components(cells, tmp_path, pack).items()
            if cell.realized_term_baseline is not None
        }

    assert realized(_statpack()) == {"evt-cert"}
    # A version the pack does not carry is the contracted `None`, not a blend.
    assert realized(_statpack(version="sal-v2")) == set()
    # No pack at all drops the column wholesale rather than half-computing it.
    assert realized(None) == set()


def test_a_cell_whose_recorded_skill_contradicts_its_inputs_is_omitted(tmp_path: Path) -> None:
    """`Evaluation` constrains no relation between its own numbers.

    The column's figure is computed from `segment_base_rate` and the realized
    outcome, so a record whose recorded `brier_skill_score` does not reproduce
    from its own inputs is dropped — visibly, in `skill_scored` — rather than
    published on a baseline it was never graded against. An evaluator that
    rounded its arithmetic still counts; a skill taken against another band
    does not.
    """
    # Outcome is granted, so the baseline Brier is (0.4 - 1)**2 = 0.36 and the
    # implied skill is 1 - 0.25/0.36 = 0.3056 — which 0.306 rounds to.
    rounded = _evaluation(
        "alpha",
        event_id="evt-rounded",
        brier_score=0.25,
        segment_base_rate=0.4,
        brier_skill_score=0.306,
    )
    contradictory = _evaluation(
        "alpha",
        event_id="evt-contradictory",
        brier_score=0.25,
        segment_base_rate=0.4,
        brier_skill_score=0.9,
    )
    _write_cell(tmp_path, rounded)
    _write_cell(tmp_path, contradictory)
    cells = iter_stratified_evaluations(tmp_path, frozen_only=False)
    scored = {
        key[1]: cell.prior_term_baseline
        for key, cell in skill_components(cells, tmp_path, None).items()
        if cell.prior_term_baseline is not None
    }
    assert scored == {"evt-rounded": pytest.approx(0.36)}


def _disturbed_block(baseline: float | None) -> ClaimScoreBlock:
    """A merits-v1 claim block carrying the harness's own judgment-disturbed baseline."""
    return ClaimScoreBlock(
        declared_set_version="merits-v1",
        claims=[ClaimScore(claim_id="judgment-disturbed", probability=0.7, baseline=baseline)],
    )


def test_no_cell_is_cross_checked_against_its_claim_baseline(tmp_path: Path) -> None:
    """A claim baseline that disagrees with `segment_base_rate` drops no cell.

    On a **cert** cell the two are genuinely different pools — the disposition
    claim's against the terminal-basis rate the prompt sanctions — so checking
    one against the other would false-drop legitimately graded cells. On a
    **merits** cell they are one quantity that `stamp-cell` writes from one
    pooler, so a divergence between two committed records is a stale artifact
    rather than evidence about the rate. Internal coherence is the only gate
    either stage passes through, and both cells here reproduce their own
    recorded skill.
    """
    cert = _evaluation(
        "alpha",
        event_id="evt-cert",
        brier_score=0.25,
        segment_base_rate=0.4,
        brier_skill_score=1 - 0.25 / 0.36,
        # A cert-v1 block whose disposition baseline diverges widely from the
        # cell's segment_base_rate — which must not drop a cert cell.
        claim_scores=ClaimScoreBlock(
            declared_set_version="cert-v1",
            claims=[ClaimScore(claim_id="disposition", probability=0.7, baseline=0.9)],
        ),
    )
    # A merits cell whose judgment-disturbed baseline diverges by a wrong-pool
    # magnitude (~0.02, the size a different lookback window moves it). It stays
    # scored: the rate is the harness's own, not arithmetic to second-guess.
    merits = _evaluation(
        "alpha",
        event_id="evt-merits",
        brier_score=0.25,
        segment_base_rate=0.4,
        brier_skill_score=1 - 0.25 / 0.36,
        claim_scores=_disturbed_block(0.42),
    )
    _write_cell(tmp_path, cert, stage=Stage.cert)
    _write_cell(tmp_path, merits, stage=Stage.merits)
    cells = iter_stratified_evaluations(tmp_path, frozen_only=False)
    scored = {
        key[1]: cell.prior_term_baseline
        for key, cell in skill_components(cells, tmp_path, None).items()
        if cell.prior_term_baseline is not None
    }
    assert scored == {
        "evt-cert": pytest.approx(0.36),
        "evt-merits": pytest.approx(0.36),
    }


def test_skill_components_omits_a_band_under_the_minimum(tmp_path: Path) -> None:
    # The floor is on the leave-one-out denominator: 30 resolved leaves 29 and
    # publishes nothing, 31 leaves the stated minimum and publishes.
    ev = _evaluation("alpha", brier_score=0.25, base_rate_basis="risk_set")
    _write_cell(tmp_path, ev, context=_frozen_context())
    cells = iter_stratified_evaluations(tmp_path, frozen_only=False)

    def realized(pack: StatPack) -> float | None:
        # Absent from the map entirely when neither column scores the cell (the
        # fixture records no `segment_base_rate`, so there is no prior baseline).
        cell = skill_components(cells, tmp_path, pack).get(_evaluation_key(ev))
        return cell.realized_term_baseline if cell is not None else None

    assert realized(_statpack(resolved=30, grants=10)) is None
    assert realized(_statpack(resolved=31, grants=10)) is not None


def test_the_cli_scores_the_realized_column_from_the_committed_pack(tmp_path: Path) -> None:
    """The wiring the workflow actually runs, end to end.

    The command reads `<metrics_root>/statpack.json`, so the column is populated
    with a pack in place and absent without one — and a missing pack says so on
    stderr rather than rendering as a computed zero.
    """
    data_root, metrics_root = tmp_path / "data", tmp_path / "metrics"
    ev = _evaluation("alpha", brier_score=0.25, base_rate_basis="risk_set")
    _write_cell(data_root, ev, context=_frozen_context())
    env = {"FEDCOURTS_DATA_ROOT": str(data_root), "FEDCOURTS_METRICS_ROOT": str(metrics_root)}
    out = tmp_path / "leaderboard.json"
    argv = ["leaderboard", "--out", str(out), "--all-versions"]

    no_pack = runner.invoke(app, argv, env=env)
    assert no_pack.exit_code == 0, no_pack.output
    assert "no readable metrics/statpack.json" in no_pack.output
    forward = read_model(out, Leaderboard).entries[0].forward
    assert forward is not None
    assert forward.realized_term_skill_scored == 0
    assert forward.population_realized_term_skill_score is None

    write_json(metrics_root / "statpack.json", _statpack())
    with_pack = runner.invoke(app, argv, env=env)
    assert with_pack.exit_code == 0, with_pack.output
    assert "no readable metrics/statpack.json" not in with_pack.output
    forward = read_model(out, Leaderboard).entries[0].forward
    assert forward is not None
    assert forward.realized_term_skill_scored == 1
    assert forward.population_realized_term_skill_score == pytest.approx(
        1 - 0.25 / (1 - 31 / 71) ** 2
    )


def test_the_committed_leaderboard_round_trips_byte_for_byte(tmp_path: Path) -> None:
    """Byte-identity regression on the committed artifact: parsing
    `metrics/leaderboard.json` under the current schema and re-serializing it
    through `serialize.write_json` (how the metrics refresh writes it)
    reproduces the committed bytes exactly — so this change requires no
    regeneration of the committed board (the empty `stages` axis is omitted,
    and `skill_scored` appears only in strata the new code builds). The board
    carries no generated-at/timestamp field by contract (the `Leaderboard`
    docstring — the same ledger must always serialize identically), so no
    field needs normalizing before the comparison.

    Deliberately *not* a rebuild from the committed `data/` tree: evaluations
    land on `main` via collect PRs on a different cadence than the metrics
    refresh regenerates this file, so a rebuild comparison would redden the
    path-jailed collect PR that lands the first frozen evaluation. The
    round-trip binds only the artifact to its own schema, which travels in the
    same PR as any schema change — the drift this test exists to catch.
    """
    repo_root = Path(__file__).resolve().parents[1]
    committed = repo_root / "metrics" / "leaderboard.json"
    board = read_model(committed, Leaderboard)
    rewritten = tmp_path / "leaderboard.json"
    write_json(rewritten, board)
    assert rewritten.read_bytes() == committed.read_bytes()


# --- big-case rank-agreement (Kendall's tau-b) -------------------------------------


def testkendall_tau_b_perfect_and_reversed_and_ties() -> None:
    assert kendall_tau_b([(1.0, 1.0), (2.0, 2.0), (3.0, 3.0)]) == 1.0  # concordant
    assert kendall_tau_b([(1.0, 3.0), (2.0, 2.0), (3.0, 1.0)]) == -1.0  # reversed
    assert kendall_tau_b([(1.0, 1.0)]) is None  # need >= 2 points
    assert kendall_tau_b([(1.0, 1.0), (1.0, 1.0)]) is None  # every pair ties → undefined
    # A monotone set with one x-tie: tau-b's denominator drops the tied pair.
    tau = kendall_tau_b([(1.0, 1.0), (2.0, 2.0), (2.0, 3.0)])
    assert tau is not None and tau == pytest.approx(2 / (6**0.5))


def _write_big_case_cell(
    data_root: Path,
    predictor_id: str,
    case_id: str,
    *,
    pred_score: float | None,
    eval_scores: list[float],
    leakage_suspected: bool | None = None,
) -> None:
    court, _, docket = case_id.partition("/")
    event = CasePaths(data_root, court, int(docket)).event("evt-petition-disposition")
    write_json(
        event.prediction(predictor_id, "p1"),
        Prediction(
            case_id=case_id,
            event_id="evt-petition-disposition",
            predictor_id=predictor_id,
            engine=Engine.claude_code,
            run_id="p1",
            created_at=datetime(2026, 6, 20, tzinfo=UTC),
            input_snapshot="corpus",
            granted=1,
            probability=0.7,
            predicted_disposition=Disposition.granted,
            big_case_score=pred_score,
        ),
    )
    for i, score in enumerate(eval_scores):
        write_json(
            event.evaluation(f"eval-{i}", predictor_id, "r1"),
            Evaluation(
                case_id=case_id,
                event_id="evt-petition-disposition",
                predictor_id=predictor_id,
                evaluator_id=f"eval-{i}",
                engine=Engine.claude_code,
                run_id="r1",
                created_at=datetime(2026, 6, 24, tzinfo=UTC),
                correct=1,
                big_case=BigCaseAssessment(evaluator_score=score),
                leakage_suspected=leakage_suspected,
            ),
        )
    write_json(
        event.outcome,
        Outcome(
            case_id=case_id,
            event_id="evt-petition-disposition",
            resolved_at=date(2026, 6, 23),
            actual_disposition=Disposition.granted,
            actual_granted=1,
        ),
    )


def _by_predictor(
    result: dict[tuple[str, str | None], BigCaseLeaderboard],
) -> dict[str, BigCaseLeaderboard]:
    """The agreement map keyed on the predictor alone, for a single-window ledger."""
    keyed = {predictor_id: value for (predictor_id, _window), value in result.items()}
    assert len(keyed) == len(result), "a predictor spans two windows"
    return keyed


def test_big_case_agreement_correlates_predictor_and_panel_orderings(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    # A predictor whose stakes ordering matches the panel's → tau +1.
    _write_big_case_cell(data_root, "agree", "scotus/1", pred_score=0.9, eval_scores=[0.8])
    _write_big_case_cell(data_root, "agree", "scotus/2", pred_score=0.5, eval_scores=[0.55])
    _write_big_case_cell(data_root, "agree", "scotus/3", pred_score=0.1, eval_scores=[0.2])
    # A predictor whose ordering is reversed vs the panel → tau -1.
    _write_big_case_cell(data_root, "invert", "scotus/4", pred_score=0.9, eval_scores=[0.1])
    _write_big_case_cell(data_root, "invert", "scotus/5", pred_score=0.5, eval_scores=[0.5])
    _write_big_case_cell(data_root, "invert", "scotus/6", pred_score=0.1, eval_scores=[0.9])

    result = _by_predictor(big_case_agreement(data_root, frozen_only=False))

    assert result["agree"].rank_agreement == 1.0
    assert result["agree"].cases == 3
    assert result["invert"].rank_agreement == -1.0


def test_the_agreement_views_keep_a_leakage_suspected_cell(tmp_path: Path) -> None:
    # The carve-out, pinned: both agreement views read the ledger by their own
    # path and apply neither the forward-claim nor the leakage exclusion,
    # because a stakes read is neither scored nor ranked. Routing them through
    # `store.stratify` would silently narrow a published population, and this
    # is the test that would notice.
    data_root = tmp_path / "data"
    _write_big_case_cell(
        data_root, "agree", "scotus/1", pred_score=0.9, eval_scores=[0.8], leakage_suspected=True
    )
    _write_big_case_cell(
        data_root, "agree", "scotus/2", pred_score=0.5, eval_scores=[0.55], leakage_suspected=True
    )
    _write_big_case_cell(
        data_root, "agree", "scotus/3", pred_score=0.1, eval_scores=[0.2], leakage_suspected=True
    )

    # Every cell is flagged, so the stratified join keeps none of them...
    assert stratify(data_root, frozen_only=False).cells == []
    # ...while the agreement view still reads all three.
    assert _by_predictor(big_case_agreement(data_root, frozen_only=False))["agree"].cases == 3


def test_the_agreement_views_drop_a_voided_event(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The one exception to the carve-out above: a voided event's stakes reads
    # were taken across two petitions filed under one id, so they leave the
    # panel instead of mixing into it.
    data_root = tmp_path / "data"
    for case_id, pred, panel in (("scotus/1", 0.9, 0.8), ("scotus/2", 0.5, 0.55)):
        _write_big_case_cell(data_root, "agree", case_id, pred_score=pred, eval_scores=[panel])
    _write_big_case_cell(data_root, "agree", "scotus/3", pred_score=0.1, eval_scores=[0.2])
    assert _by_predictor(big_case_agreement(data_root, frozen_only=False))["agree"].cases == 3

    _void(monkeypatch, ("scotus/3", "evt-petition-disposition"))

    assert _by_predictor(big_case_agreement(data_root, frozen_only=False))["agree"].cases == 2


def test_big_case_agreement_averages_the_evaluator_panel(tmp_path: Path) -> None:
    # Two evaluators disagree on one case; the panel mean is what the predictor's
    # score is correlated against.
    data_root = tmp_path / "data"
    _write_big_case_cell(data_root, "p", "scotus/1", pred_score=0.9, eval_scores=[0.2, 1.0])
    _write_big_case_cell(data_root, "p", "scotus/2", pred_score=0.1, eval_scores=[0.1, 0.1])
    result = _by_predictor(big_case_agreement(data_root, frozen_only=False))
    # case1 panel mean = 0.6 > case2's 0.1, and pred 0.9 > 0.1 → concordant → +1.
    assert result["p"].rank_agreement == 1.0
    assert result["p"].cases == 2


def test_big_case_agreement_uses_the_latest_prediction_score(tmp_path: Path) -> None:
    # No stamped run id on these gradings, so the legacy fallback joins the
    # latest prediction, whose score wins. Latest scores (0.1, 0.9) are concordant
    # with the panel (0.2, 0.8) → +1. A stale earlier score of 0.9 on case 1, if
    # used, would tie the x-axis with case 2 → undefined (None). So +1 proves the
    # recency latch.
    data_root = tmp_path / "data"
    _write_big_case_cell(data_root, "p", "scotus/1", pred_score=0.1, eval_scores=[0.2])
    _write_big_case_cell(data_root, "p", "scotus/2", pred_score=0.9, eval_scores=[0.8])
    stale = CasePaths(data_root, "scotus", 1).event("evt-petition-disposition")
    write_json(
        stale.prediction("p", "p0"),
        Prediction(
            case_id="scotus/1",
            event_id="evt-petition-disposition",
            predictor_id="p",
            engine=Engine.claude_code,
            run_id="p0",
            created_at=datetime(2026, 6, 1, tzinfo=UTC),  # earlier than the p1 run
            input_snapshot="corpus",
            granted=1,
            probability=0.7,
            predicted_disposition=Disposition.granted,
            big_case_score=0.9,
        ),
    )
    result = _by_predictor(big_case_agreement(data_root, frozen_only=False))
    assert result["p"].rank_agreement == 1.0
    assert result["p"].cases == 2


def test_big_case_agreement_single_case_reports_null_agreement(tmp_path: Path) -> None:
    # One comparable case: the block is present (cases=1) but the rank correlation
    # is undefined with a single point — distinct from the absent-from-map case.
    data_root = tmp_path / "data"
    _write_big_case_cell(data_root, "p", "scotus/1", pred_score=0.5, eval_scores=[0.5])
    entry = _by_predictor(big_case_agreement(data_root, frozen_only=False))["p"]
    assert entry.cases == 1
    assert entry.rank_agreement is None


def test_big_case_agreement_skips_a_predictor_without_a_score(tmp_path: Path) -> None:
    # An evaluator gave a read but the predictor emitted no big_case_score → the
    # case is not comparable, so the predictor is absent from the map.
    data_root = tmp_path / "data"
    _write_big_case_cell(data_root, "p", "scotus/1", pred_score=None, eval_scores=[0.5])
    assert _by_predictor(big_case_agreement(data_root, frozen_only=False)) == {}


def test_big_case_agreement_empty_when_no_ledger(tmp_path: Path) -> None:
    assert _by_predictor(big_case_agreement(tmp_path / "nope")) == {}


def test_build_leaderboard_attaches_big_case_when_supplied() -> None:
    ev = _evaluation("p1")
    board = build_leaderboard(
        [_forward(ev)], big_case={("p1", None): BigCaseLeaderboard(rank_agreement=0.5, cases=4)}
    )
    assert board.entries[0].big_case is not None
    assert board.entries[0].big_case.rank_agreement == 0.5
    # Without the map the dimension is simply null (backward-compatible).
    assert build_leaderboard([_forward(ev)]).entries[0].big_case is None


def _frozen_stamp(digest: str = "sha256:blessed") -> ProcessVersion:
    return ProcessVersion(
        label="proc-v1", digest=digest, stamped_at=datetime(2026, 1, 1, tzinfo=UTC)
    )


def test_frozen_leaderboard_excludes_unstamped_shakedown_cells(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The headline: a shakedown cell (no stamp) is out of the frozen board, a
    blessed-process cell is in. Same ledger, two scopes."""
    bless_process(monkeypatch, "sha256:blessed")
    data_root = tmp_path / "data"
    _write_cell(data_root, _evaluation("shakedown", event_id="evt-a"), process_version=None)
    _write_cell(data_root, _evaluation("frozen", event_id="evt-b"), process_version=_frozen_stamp())

    frozen = build_leaderboard(iter_stratified_evaluations(data_root))
    assert [e.predictor_id for e in frozen.entries] == ["frozen"]

    all_versions = build_leaderboard(
        iter_stratified_evaluations(data_root, frozen_only=False), process_scope="all"
    )
    assert {e.predictor_id for e in all_versions.entries} == {"shakedown", "frozen"}


def test_a_shakedown_evaluation_cannot_ride_a_frozen_rerun_into_the_headline(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The lossy-join seam, closed: an evaluation names its predictor but not
    the prediction run it graded, so the frozen filter joins to the *latest*
    prediction — and without the grading-side gate, a shakedown evaluation
    (no harness stamp of its own) would enter the frozen headline the moment
    its predictor re-ran the event under the frozen process. The same cell
    whose evaluation carries a post-freeze harness stamp is in, so the gate
    cuts on the evaluation's stamp and nothing more — never on the
    agent-written `created_at`, which is not the harness's word.
    """
    freeze = datetime(2026, 9, 1, tzinfo=UTC)
    bless_process(monkeypatch, "sha256:blessed", since=freeze)
    stamp = ProcessVersion(
        label="proc-v1", digest="sha256:blessed", stamped_at=datetime(2026, 9, 2, tzinfo=UTC)
    )
    data_root = tmp_path / "data"
    # Unstamped evaluation (the shakedown shape); the predictor later re-ran
    # under the frozen process, so the latest prediction's stamp alone would
    # admit it.
    _write_cell(data_root, _evaluation("frozen", event_id="evt-a"), process_version=stamp)
    assert iter_stratified_evaluations(data_root) == []
    # The identical cell whose evaluation the harness stamped post-freeze is
    # in — even though its agent-written created_at (June) predates the
    # freeze, which is exactly the field the gate must not consult.
    _write_cell(
        data_root,
        _evaluation("frozen", event_id="evt-a", run_id="r2", process_version=stamp),
        process_version=stamp,
    )
    assert [ev.run_id for ev, *_ in iter_stratified_evaluations(data_root)] == ["r2"]


def test_a_cell_stamped_with_an_unblessed_digest_is_not_frozen(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Stamped is not enough — the digest must be blessed. A process that drifted
    under the same label carries a different digest and stays out of the headline."""
    bless_process(monkeypatch, "sha256:blessed")
    data_root = tmp_path / "data"
    _write_cell(
        data_root,
        _evaluation("drifted", event_id="evt-a"),
        process_version=_frozen_stamp("sha256:drifted"),
    )
    assert iter_stratified_evaluations(data_root) == []


def test_the_default_frozen_board_is_empty_during_shakedown(tmp_path: Path) -> None:
    """With no digest blessed (the shipped state), the frozen headline is empty
    even over a full stamped-nowhere ledger — the honest 'nothing frozen yet'."""
    data_root = tmp_path / "data"
    _write_cell(data_root, _evaluation("alpha", event_id="evt-a"))
    board = build_leaderboard(iter_stratified_evaluations(data_root))
    assert board.predictors_ranked == 0
    assert board.process_scope == "frozen"


def test_the_board_records_the_freeze_constants(tmp_path: Path) -> None:
    """What `frozen` meant is answerable from the artifact alone.

    The record mirrors the tree's constants exactly — including on an `all`
    board, where it states the partition's definition, not that it applied.
    """
    data_root = tmp_path / "data"
    _write_cell(data_root, _evaluation("alpha", event_id="evt-a"))
    for scope in ("frozen", "all"):
        board = build_leaderboard(
            iter_stratified_evaluations(data_root, frozen_only=scope == "frozen"),
            process_scope=scope,
        )
        assert board.frozen_process is not None
        # The Supreme Court docket's record: a prediction slice's blessed
        # digests are no part of it. `test_counting_windows` pins what that
        # record holds against the registry's own rows; here the board
        # carries it whole.
        assert board.frozen_process == process_version.frozen_process_record()
        # Deterministically sorted — not merely coincident with the map's
        # insertion order — so the byte-identity round-trip holds.
        assert board.frozen_process.digests == sorted(board.frozen_process.digests)
        assert board.frozen_process.since == process_version.FROZEN_SINCE


def test_big_case_agreement_defaults_to_frozen(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The big-case section must not show a shakedown read beside a frozen board."""
    bless_process(monkeypatch, "sha256:blessed")
    data_root = tmp_path / "data"
    _write_big_case_cell(data_root, "shakedown", "scotus/1", pred_score=0.5, eval_scores=[0.6, 0.4])
    # Frozen default: the unstamped shakedown read is excluded.
    assert _by_predictor(big_case_agreement(data_root)) == {}
    # All-versions still sees it.
    assert "shakedown" in _by_predictor(big_case_agreement(data_root, frozen_only=False))


def _big_case_cell(
    data_root: Path, *, case: str, evaluator: str, score: float, predictor: str = "p-a"
) -> None:
    """One evaluator's big-case read on one case, with the cell it targets."""
    _write_cell(
        data_root,
        _evaluation(
            predictor,
            case_id=case,
            evaluator_id=evaluator,
            big_case=BigCaseAssessment(evaluator_score=score),
        ),
        process_version=_frozen_stamp(),
    )


def test_evaluator_agreement_is_positive_when_the_panel_orders_alike(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    bless_process(monkeypatch, "sha256:blessed")
    root = tmp_path / "data"
    for case, (a, b, c) in {
        "scotus/1": (0.9, 0.8, 0.85),
        "scotus/2": (0.5, 0.6, 0.55),
        "scotus/3": (0.1, 0.2, 0.15),
    }.items():
        _big_case_cell(root, case=case, evaluator="eval-a", score=a)
        _big_case_cell(root, case=case, evaluator="eval-b", score=b)
        _big_case_cell(root, case=case, evaluator="eval-c", score=c)
    agreement = evaluator_agreement(root)
    assert set(agreement) == {"eval-a", "eval-b", "eval-c"}
    assert all(v.events == 3 for v in agreement.values())
    assert all(v.rank_agreement == 1.0 for v in agreement.values())


def test_the_agreement_views_read_the_scotus_population_only(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A prediction slice's big-case reads never enter a SCOTUS agreement panel.

    The lower-court case carries a read that inverts the panel's ordering, so
    were it pooled the agreement would leave 1.0 and the case count would rise.
    """
    bless_process(monkeypatch, "sha256:blessed")
    root = tmp_path / "data"
    for case, (a, b) in {
        "scotus/1": (0.9, 0.8),
        "scotus/2": (0.5, 0.6),
        "scotus/3": (0.1, 0.2),
        "cand/101": (0.95, 0.05),
    }.items():
        _big_case_cell(root, case=case, evaluator="eval-a", score=a)
        _big_case_cell(root, case=case, evaluator="eval-b", score=b)
    agreement = evaluator_agreement(root)
    assert all(v.events == 3 for v in agreement.values())
    assert all(v.rank_agreement == 1.0 for v in agreement.values())


def test_one_inverting_grader_drags_the_whole_small_panel_negative(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A property of the measure worth knowing before reading it.

    Leave-one-out means each grader is scored against the *mean* of the others, so
    on a three-judge panel one inverting grader sits in both peers' comparison and
    can turn them negative — the two who agree with each other still post negative
    agreement. That is not a bug in the statistic, it is what a panel this small
    supports: with three judges there is no majority to be an outlier against.

    So a negative figure identifies a *disagreement in the panel*, not a
    disagreement by the grader carrying it. Read the whole map, not one row, and
    read it beside `events`.
    """
    bless_process(monkeypatch, "sha256:blessed")
    root = tmp_path / "data"
    for case, (a, b, c) in {
        "scotus/1": (0.9, 0.8, 0.1),
        "scotus/2": (0.5, 0.6, 0.5),
        "scotus/3": (0.1, 0.2, 0.9),
    }.items():
        _big_case_cell(root, case=case, evaluator="eval-a", score=a)
        _big_case_cell(root, case=case, evaluator="eval-b", score=b)
        _big_case_cell(root, case=case, evaluator="eval-c", score=c)
    agreement = evaluator_agreement(root)
    # The inverter reads fully reversed, which is the signal.
    assert agreement["eval-c"].rank_agreement == -1.0
    # But so does a grader that agreed with a peer, because the peer mean it is
    # scored against contains the inverter.
    assert agreement["eval-a"].rank_agreement is not None
    assert agreement["eval-a"].rank_agreement < 0
    # And the third reads *undefined*: averaging the aligned grader against the
    # inverter leaves a flat peer series with no ordering to correlate against,
    # so the answer is silence rather than a fabricated zero.
    assert agreement["eval-b"].rank_agreement is None
    assert agreement["eval-b"].events == 3


def test_an_evaluator_is_never_scored_against_a_panel_containing_itself(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    bless_process(monkeypatch, "sha256:blessed")
    """Leave-one-out is the whole design. With a panel of two, a self-inclusive
    mean would correlate each grader half with itself, so two graders who disagree
    completely would still post positive agreement. They must post -1.
    """
    root = tmp_path / "data"
    for case, (a, b) in {"scotus/1": (0.9, 0.1), "scotus/2": (0.1, 0.9)}.items():
        _big_case_cell(root, case=case, evaluator="eval-a", score=a)
        _big_case_cell(root, case=case, evaluator="eval-b", score=b)
    agreement = evaluator_agreement(root)
    assert agreement["eval-a"].rank_agreement == -1.0
    assert agreement["eval-b"].rank_agreement == -1.0


def test_an_event_only_one_evaluator_read_contributes_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    bless_process(monkeypatch, "sha256:blessed")
    # Agreement needs a peer. A solo read is not a disagreement, and counting it
    # would let a single-grader event dilute the correlation toward zero.
    root = tmp_path / "data"
    _big_case_cell(root, case="scotus/1", evaluator="eval-a", score=0.9)
    _big_case_cell(root, case="scotus/2", evaluator="eval-a", score=0.2)
    _big_case_cell(root, case="scotus/2", evaluator="eval-b", score=0.3)
    agreement = evaluator_agreement(root)
    assert agreement["eval-a"].events == 1  # only scotus/2 had a peer
    # One shared event cannot support a correlation.
    assert agreement["eval-a"].rank_agreement is None


def test_evaluator_agreement_honours_the_frozen_partition(tmp_path: Path) -> None:
    # Same partition as the predictor-side view, keyed on the prediction's stamp,
    # so the two agreement blocks always describe the same cells.
    root = tmp_path / "data"
    for case in ("scotus/1", "scotus/2"):
        for ev, score in (("eval-a", 0.9), ("eval-b", 0.8)):
            _write_cell(
                root,
                _evaluation(
                    "p-a",
                    case_id=case,
                    evaluator_id=ev,
                    big_case=BigCaseAssessment(evaluator_score=score),
                ),
                process_version=None,  # shakedown
            )
    assert evaluator_agreement(root, frozen_only=True) == {}
    assert evaluator_agreement(root, frozen_only=False) != {}


def test_the_board_names_every_gate_version_its_cells_were_scored_under() -> None:
    """The gate partitions the population, and no digest records that it moved.

    A process change moves a digest and the frozen filter sees it. A salience
    change does not move anything — it just hands the tournament a different set
    of petitions — so the only way a reader can tell that a board spans two
    gated populations is if the board says so.
    """
    cells = [
        _forward(_evaluation("p1", base_rate_salience_version="sal-v1")),
        _forward(_evaluation("p1", base_rate_salience_version="sal-v2")),
        _forward(_evaluation("p2", base_rate_salience_version="sal-v1")),
        _forward(_evaluation("p2")),  # no basis recorded -> no version to report
    ]
    board = build_leaderboard(cells)
    assert board.salience_versions == ["sal-v1", "sal-v2"]  # sorted, deduped, nulls dropped


def test_a_board_with_no_banded_baseline_names_no_gate_version() -> None:
    """Empty, not a fabricated default — a merits cell has no scorer to pin."""
    board = build_leaderboard([_forward(_evaluation("p1"))])
    assert board.salience_versions == []


def test_two_moments_of_one_stage_never_share_a_block() -> None:
    """Two moments are two populations, so they must not share a mean.

    The later moment answers the same question with strictly more evidence, so
    pooling them would publish a figure over a mixture of information sets —
    the error the stage axis, the salience version and the claim-set version
    each already refuse on their own axis.
    """
    board = build_leaderboard(
        [
            _forward(_evaluation("a", correct=1, brier_score=0.1)),  # cert@distribution
            _forward(_evaluation("a", correct=0, brier_score=0.9), moment=Moment.cvsg),
            _forward(_evaluation("a", correct=1, brier_score=0.2), stage=Stage.merits),
            _forward(
                _evaluation("a", correct=1, brier_score=0.3),
                stage=Stage.merits,
                moment=Moment.briefed,
            ),
        ]
    )
    # Only cert's first moment ranks; every later moment reports unranked.
    assert board.evaluations_total == 1
    assert set(board.stages) == {"cert@cvsg", "merits@grant", "merits@briefed"}
    # And the two merits moments keep separate figures rather than averaging.
    assert board.stages["merits@grant"].evaluations_total == 1
    assert board.stages["merits@briefed"].evaluations_total == 1


def test_a_stage_with_no_recorded_moment_keys_bare() -> None:
    """Honest rather than guessed: "stage known, moment not" is its own block."""
    board = build_leaderboard([_forward(_evaluation("a"), stage=Stage.interim, moment=None)])
    assert set(board.stages) == {"interim"}


def test_big_case_agreement_counts_cases_not_events(tmp_path: Path) -> None:
    """Stakes are a property of the case, so its moments contribute one point.

    Two moments would otherwise put two *non-independent* observations into a
    rank correlation that assumes independence, and `cases` would be counting
    events while calling them cases.
    """
    moments_read = (("evt-petition-disposition", 0.8, 0.7), ("evt-order-judgment", 0.6, 0.5))
    for event_id, own, panel in moments_read:
        _write_cell(
            tmp_path,
            _evaluation("p", event_id=event_id, big_case=BigCaseAssessment(evaluator_score=panel)),
            big_case_score=own,
        )
    ((predictor, agreement),) = _by_predictor(
        big_case_agreement(tmp_path, frozen_only=False)
    ).items()
    assert predictor == "p"
    assert agreement.cases == 1  # one case, two moments


def test_stratum_keys_on_the_harness_stamp_not_the_agent_clock(tmp_path: Path) -> None:
    # The regression this rule exists for: an agent-written created_at that
    # predates the resolution must not buy a forward classification when the
    # harness ran the cell after it.
    data_root = tmp_path / "data"
    _write_cell(
        data_root,
        _evaluation("alpha", event_id="evt-a"),
        predicted_at=datetime(2026, 6, 20, tzinfo=UTC),
        resolved_at=date(2026, 6, 23),
        process_version=ProcessVersion(
            label="proc-v2", digest="sha256:any", stamped_at=datetime(2026, 6, 25, tzinfo=UTC)
        ),
    )

    run = stratify(data_root, frozen_only=False)

    assert [stratum for _, stratum, _, _ in run.cells] == [RETROSPECTIVE]
    assert run.excluded == []


def test_a_misprovisioned_forward_cell_is_excluded_under_the_exclude_policy(
    tmp_path: Path,
) -> None:
    # The record contradicts itself: context.mode says forward, the outcome
    # existed at the harness clock. Not a valid observation of any stratum.
    data_root = tmp_path / "data"
    _write_cell(
        data_root,
        _evaluation("alpha", event_id="evt-a"),
        predicted_at=datetime(2026, 6, 25, tzinfo=UTC),
        resolved_at=date(2026, 6, 23),
        context=_frozen_context(),
    )

    run = stratify(data_root, frozen_only=False)

    assert run.cells == []
    assert len(run.excluded) == 1
    assert "forward" in run.excluded[0].reason


def test_a_misprovisioned_cell_routes_retrospective_under_that_policy(tmp_path: Path) -> None:
    # The variant policy shares the machinery and the count: the cell lands in
    # the retrospective stratum AND still appears on the exclusion ledger.
    data_root = tmp_path / "data"
    _write_cell(
        data_root,
        _evaluation("alpha", event_id="evt-a"),
        predicted_at=datetime(2026, 6, 25, tzinfo=UTC),
        resolved_at=date(2026, 6, 23),
        context=_frozen_context(),
    )

    run = stratify(data_root, frozen_only=False, policy="retrospective")

    assert [stratum for _, stratum, _, _ in run.cells] == [RETROSPECTIVE]
    assert len(run.excluded) == 1


def test_the_board_publishes_the_forward_claim_record(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    _write_cell(
        data_root,
        _evaluation("alpha", event_id="evt-a"),
        predicted_at=datetime(2026, 6, 25, tzinfo=UTC),
        resolved_at=date(2026, 6, 23),
        context=_frozen_context(),
    )
    run = stratify(data_root, frozen_only=False)

    board = build_leaderboard(
        run.cells, process_scope="all", forward_claim=forward_claim_record(len(run.excluded))
    )

    assert board.forward_claim is not None
    assert board.forward_claim.policy == "exclude"
    assert board.forward_claim.excluded == 1


def _voided(case_id: str, event_id: str) -> VoidedEvent:
    # The fixture ledger's short event ids (`evt-a`) are not the canonical shape the
    # registry validates, so the stand-in row skips validation.
    return VoidedEvent.model_construct(
        case_id=case_id,
        event_id=event_id,
        ground="redocketed",
        detection="outcome-triggered",
        declared=date(2026, 10, 14),
        defect="a docket number reassigned in a test",
    )


def _void(monkeypatch: pytest.MonkeyPatch, *events: tuple[str, str]) -> None:
    """Void ``events`` for one test, as a dated freeze-record entry would."""
    monkeypatch.setattr(voids, "VOIDED_EVENTS", {event: _voided(*event) for event in events})


def test_a_voided_event_leaves_every_stratum_and_denominator(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # A voided event's outcome describes another petition: its grading is an
    # observation of nothing, so it lands in its own ledger before any stratum,
    # forward-claim or leakage denominator counts it, and the event beside it
    # is untouched.
    data_root = tmp_path / "data"
    _write_cell(
        data_root,
        _evaluation("alpha", event_id="evt-a", leakage_suspected=False),
        predicted_at=datetime(2026, 6, 20, tzinfo=UTC),
        resolved_at=date(2026, 6, 23),
    )
    _write_cell(
        data_root,
        _evaluation("alpha", event_id="evt-b", leakage_suspected=False),
        predicted_at=datetime(2026, 6, 20, tzinfo=UTC),
        resolved_at=date(2026, 6, 23),
    )
    _void(monkeypatch, ("scotus/123", "evt-a"))

    run = stratify(data_root, frozen_only=False)

    assert [evaluation.event_id for evaluation, *_ in run.cells] == ["evt-b"]
    assert [cell.evaluation.event_id for cell in run.voided] == ["evt-a"]
    assert run.voided[0].reason.startswith(voids.VOIDED_EXCLUSION_REASON)
    assert "freeze record 2026-10-14" in run.voided[0].reason
    # Not a breach and not a leak: the other two ledgers never see it, and
    # it is in neither denominator.
    assert run.excluded == [] and run.leaked == []
    assert run.leakage_assessed == 1


def test_without_the_registry_row_the_same_event_is_scored(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The control: the exclusion turns on the registry row and nothing else.
    data_root = tmp_path / "data"
    _write_cell(
        data_root,
        _evaluation("alpha", event_id="evt-a"),
        predicted_at=datetime(2026, 6, 20, tzinfo=UTC),
        resolved_at=date(2026, 6, 23),
    )
    _void(monkeypatch)

    run = stratify(data_root, frozen_only=False)

    assert len(run.cells) == 1
    assert list(run.voided) == []


def test_both_boards_publish_the_voided_events_and_name_each_dropped_grading(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The de-count is never silent: each board carries the block, and the
    # stderr ledger names every grading it dropped.
    data_root = tmp_path / "data"
    _write_cell(
        data_root,
        _evaluation("alpha", event_id="evt-a"),
        predicted_at=datetime(2026, 6, 20, tzinfo=UTC),
        resolved_at=date(2026, 6, 23),
    )
    _write_cell(
        data_root,
        _evaluation("beta", event_id="evt-b"),
        predicted_at=datetime(2026, 6, 20, tzinfo=UTC),
        resolved_at=date(2026, 6, 23),
    )
    _void(monkeypatch, ("scotus/123", "evt-a"))
    env = {"FEDCOURTS_DATA_ROOT": str(data_root)}

    out = tmp_path / "leaderboard.json"
    result = runner.invoke(app, ["leaderboard", "--out", str(out), "--all-versions"], env=env)
    assert result.exit_code == 0, result.output
    assert "::warning::voided-event exclusion: scotus/123 evt-a alpha" in result.output
    board = read_model(out, Leaderboard)
    assert board.voided_events is not None
    assert board.voided_events.excluded == 1
    assert board.voided_events.events == ["scotus/123 evt-a"]
    assert board.voided_events.by_predictor == {"alpha": 1}
    assert board.voided_events.correct_by_predictor == {"alpha": 1}
    assert board.voided_events.mean_brier_by_predictor == {"alpha": 0.1}
    assert [entry.predictor_id for entry in board.entries] == ["beta"]

    claims = tmp_path / "claim-scores.json"
    result = runner.invoke(app, ["claim-scores", "--out", str(claims), "--all-versions"], env=env)
    assert result.exit_code == 0, result.output
    claim_board = read_model(claims, ClaimScoreBoard)
    assert claim_board.voided_events == board.voided_events


def test_a_board_with_nothing_voided_in_scope_omits_the_block(tmp_path: Path) -> None:
    # The committed voided event is pre-freeze, so a frozen board carries no
    # `voided_events` key at all, and committed boards keep their bytes.
    data_root = tmp_path / "data"
    _write_cell(
        data_root,
        _evaluation("alpha", event_id="evt-a"),
        predicted_at=datetime(2026, 6, 20, tzinfo=UTC),
        resolved_at=date(2026, 6, 23),
    )
    out = tmp_path / "leaderboard.json"
    result = runner.invoke(
        app,
        ["leaderboard", "--out", str(out), "--all-versions"],
        env={"FEDCOURTS_DATA_ROOT": str(data_root)},
    )
    assert result.exit_code == 0, result.output
    assert read_model(out, Leaderboard).voided_events is None
    assert "voided_events" not in json.loads(out.read_text(encoding="utf-8"))


def test_a_leaked_cell_the_clock_places_forward_is_excluded_by_the_bit(tmp_path: Path) -> None:
    # The hole the leakage exclusion closes, in its exact shape: an outcome
    # that resolves AFTER the prediction's harness clock, so the timing rule
    # classifies the cell `forward` and would publish it as claimable
    # forecasting performance. Nothing about the clock can see the leak.
    assert classify_stratum(datetime(2026, 6, 20, tzinfo=UTC), date(2026, 6, 23)) == FORWARD, (
        "the timing rule is unchanged — this cell is forward on the clock alone"
    )

    data_root = tmp_path / "data"
    _write_cell(
        data_root,
        _evaluation("alpha", event_id="evt-a", leakage_suspected=True),
        predicted_at=datetime(2026, 6, 20, tzinfo=UTC),
        resolved_at=date(2026, 6, 23),
    )

    run = stratify(data_root, frozen_only=False)

    assert run.cells == []
    assert len(run.leaked) == 1
    # The one string every surface names the exclusion by — the stderr line,
    # the ledger and the tests all read it from here.
    assert run.leaked[0].reason == LEAKAGE_EXCLUSION_REASON
    # An independent rule: nothing here breached a forward claim.
    assert run.excluded == []


def test_the_same_cell_without_the_bit_is_scored_forward(tmp_path: Path) -> None:
    # The control for the test above — the exclusion turns on the bit and
    # nothing else, so the stratum rule must still place this cell forward.
    data_root = tmp_path / "data"
    _write_cell(
        data_root,
        _evaluation("alpha", event_id="evt-a"),
        predicted_at=datetime(2026, 6, 20, tzinfo=UTC),
        resolved_at=date(2026, 6, 23),
    )

    run = stratify(data_root, frozen_only=False)

    assert [stratum for _, stratum, _, _ in run.cells] == [FORWARD]
    assert run.leaked == []


def test_a_null_leakage_bit_is_not_a_suspicion(tmp_path: Path) -> None:
    # Null is "not assessed" — most of the ledger — and must be scored, or the
    # board empties. The denominator is what says nothing was checked.
    data_root = tmp_path / "data"
    _write_cell(data_root, _evaluation("alpha", event_id="evt-a"))

    run = stratify(data_root, frozen_only=False)

    assert len(run.cells) == 1
    assert run.leaked == []
    assert run.leakage_assessed == 0


def test_an_assessed_clean_cell_is_scored_and_counted_in_the_denominator(
    tmp_path: Path,
) -> None:
    data_root = tmp_path / "data"
    _write_cell(data_root, _evaluation("alpha", event_id="evt-a", leakage_suspected=False))

    run = stratify(data_root, frozen_only=False)

    assert len(run.cells) == 1
    assert run.leaked == []
    assert run.leakage_assessed == 1


def test_an_unsuspected_pre_lift_codex_grading_leaves_the_denominator(tmp_path: Path) -> None:
    # A row-blind codex log could not show the calls an unsuspected verdict
    # rests on, so the pass scores the cell but does not count the bit; a
    # suspected verdict on the same vintage still counts, and still leaks.
    data_root = tmp_path / "data"
    _write_cell(
        data_root,
        _evaluation("codex-baseline", event_id="evt-a", leakage_suspected=False),
        prediction_run_id="20260816T173750Z",
    )
    _write_cell(
        data_root,
        _evaluation("codex-baseline", event_id="evt-b", leakage_suspected=True),
        prediction_run_id="20260816T173750Z",
    )
    _write_cell(
        data_root,
        _evaluation("codex-baseline", event_id="evt-c", leakage_suspected=False),
        prediction_run_id="20260827T155120Z",
    )

    run = stratify(data_root, frozen_only=False)

    assert run.leakage_assessed == 2
    assert [cell.evaluation.event_id for cell in run.leaked] == ["evt-b"]
    assert sorted(ev.event_id for ev, _, _, _ in run.cells) == ["evt-a", "evt-c"]


def test_a_leaked_cell_leaves_the_retrospective_rank_key(tmp_path: Path) -> None:
    # The standing the issue names: the retrospective pair is a rank key, so a
    # near-perfect leaked cell would order a predictor above an honest one that
    # has no forward cells either. After the exclusion `alpha` has no scored
    # cell at all and cannot outrank `beta`.
    data_root = tmp_path / "data"
    _write_cell(
        data_root,
        _evaluation(
            "alpha", event_id="evt-a", correct=1, brier_score=0.0001, leakage_suspected=True
        ),
        predicted_at=datetime(2026, 6, 25, tzinfo=UTC),
        resolved_at=date(2026, 6, 23),
    )
    _write_cell(
        data_root,
        _evaluation("beta", event_id="evt-b", correct=0, brier_score=0.5),
        predicted_at=datetime(2026, 6, 25, tzinfo=UTC),
        resolved_at=date(2026, 6, 23),
    )

    run = stratify(data_root, frozen_only=False)
    board = build_leaderboard(run.cells, process_scope="all")

    assert [entry.predictor_id for entry in board.entries] == ["beta"]
    assert board.retrospective_evaluations == 1
    assert board.events_scored == 1


def test_the_board_publishes_the_leakage_exclusion_record(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    _write_cell(
        data_root,
        _evaluation("alpha", event_id="evt-a", leakage_suspected=True),
        predicted_at=datetime(2026, 6, 25, tzinfo=UTC),
        resolved_at=date(2026, 6, 23),
    )
    _write_cell(
        data_root,
        _evaluation("beta", event_id="evt-b", leakage_suspected=False),
        predicted_at=datetime(2026, 6, 25, tzinfo=UTC),
        resolved_at=date(2026, 6, 23),
    )
    run = stratify(data_root, frozen_only=False)

    board = build_leaderboard(
        run.cells,
        process_scope="all",
        leakage_exclusion=leakage_record(
            [(cell.evaluation.predictor_id, cell.reason) for cell in run.leaked],
            run.leakage_assessed,
        ),
    )

    assert board.leakage_exclusion is not None
    assert board.leakage_exclusion.excluded == 1
    assert board.leakage_exclusion.assessed == 2
    assert board.leakage_exclusion.by_predictor == {"alpha": 1}


def test_an_unexcluded_ledger_publishes_the_honest_zero(tmp_path: Path) -> None:
    # The empty state is a published zero beside a denominator, never an absent
    # block: "nothing leaked" and "nothing was checked" have to stay readable
    # apart.
    data_root = tmp_path / "data"
    _write_cell(data_root, _evaluation("alpha", event_id="evt-a", leakage_suspected=False))
    run = stratify(data_root, frozen_only=False)

    record = leakage_record(
        [(cell.evaluation.predictor_id, cell.reason) for cell in run.leaked],
        run.leakage_assessed,
    )

    assert record.excluded == 0
    assert record.assessed == 1
    assert record.by_predictor == {}


def test_a_cell_both_rules_catch_rides_both_exclusion_ledgers(tmp_path: Path) -> None:
    # Two independent questions over one population, so the counts are
    # published side by side and never netted against each other.
    data_root = tmp_path / "data"
    _write_cell(
        data_root,
        _evaluation("alpha", event_id="evt-a", leakage_suspected=True),
        predicted_at=datetime(2026, 6, 25, tzinfo=UTC),
        resolved_at=date(2026, 6, 23),
        context=_frozen_context(),
    )

    run = stratify(data_root, frozen_only=False)

    assert run.cells == []
    assert len(run.excluded) == 1
    assert len(run.leaked) == 1
    # Both ledgers and both denominators are filled before either rule drops
    # the cell, which is the ordering this asserts: move the leakage check
    # above the breach check and this count goes to zero.
    assert run.leakage_assessed == 1
    assert run.claimed_forward == 1


def test_the_cli_publishes_the_leakage_block_and_names_each_dropped_cell(
    tmp_path: Path,
) -> None:
    # The registered effect check, executed: the stderr ledger and the
    # published block are what make the exclusion non-silent, and both are CLI
    # wiring that no unit test reaches.
    data_root = tmp_path / "data"
    _write_cell(
        data_root,
        _evaluation("alpha", event_id="evt-a", leakage_suspected=True),
        predicted_at=datetime(2026, 6, 25, tzinfo=UTC),
        resolved_at=date(2026, 6, 23),
    )
    _write_cell(
        data_root,
        _evaluation("beta", event_id="evt-b", leakage_suspected=False),
        predicted_at=datetime(2026, 6, 25, tzinfo=UTC),
        resolved_at=date(2026, 6, 23),
    )
    out = tmp_path / "leaderboard.json"

    result = runner.invoke(
        app,
        ["leaderboard", "--out", str(out), "--all-versions"],
        env={"FEDCOURTS_DATA_ROOT": str(data_root)},
    )

    assert result.exit_code == 0, result.output
    assert "::warning::leakage exclusion: scotus/123 evt-a alpha" in result.output
    # The denominator rides with the count: a bare number cannot be read,
    # because a null bit is "not assessed" rather than "clean".
    assert "(1 of 2 assessed cell(s) excluded as leakage-suspected)" in result.output
    board = read_model(out, Leaderboard)
    assert board.leakage_exclusion is not None
    assert board.leakage_exclusion.excluded == 1
    assert board.leakage_exclusion.assessed == 2
    assert board.leakage_exclusion.by_predictor == {"alpha": 1}
    assert [entry.predictor_id for entry in board.entries] == ["beta"]


def test_the_claim_scores_cli_publishes_the_same_block(tmp_path: Path) -> None:
    # The second surface built from the same pass: both boards have to state
    # the population they were built over, or they cannot be read together.
    data_root = tmp_path / "data"
    _write_cell(
        data_root,
        _evaluation("alpha", event_id="evt-a", leakage_suspected=True),
        predicted_at=datetime(2026, 6, 25, tzinfo=UTC),
        resolved_at=date(2026, 6, 23),
    )
    out = tmp_path / "claim-scores.json"

    result = runner.invoke(
        app,
        ["claim-scores", "--out", str(out), "--all-versions"],
        env={"FEDCOURTS_DATA_ROOT": str(data_root)},
    )

    assert result.exit_code == 0, result.output
    assert "::warning::leakage exclusion: scotus/123 evt-a alpha" in result.output
    board = read_model(out, ClaimScoreBoard)
    assert board.leakage_exclusion is not None
    assert board.leakage_exclusion.excluded == 1
    assert board.evaluations_total == 0


def test_the_leakage_exclusion_outranks_the_retrospective_policy(tmp_path: Path) -> None:
    # The forward-claim policy is flippable; the leakage bit is not. Under
    # `retrospective` a breaching cell is counted — unless it also leaked.
    data_root = tmp_path / "data"
    _write_cell(
        data_root,
        _evaluation("alpha", event_id="evt-a", leakage_suspected=True),
        predicted_at=datetime(2026, 6, 25, tzinfo=UTC),
        resolved_at=date(2026, 6, 23),
        context=_frozen_context(),
    )

    run = stratify(data_root, frozen_only=False, policy="retrospective")

    assert run.cells == []
    assert len(run.leaked) == 1


def test_a_breaching_mootness_cell_stays_procedural_under_the_retrospective_policy(
    tmp_path: Path,
) -> None:
    # Procedural wins over the breach's forced routing: a mootness-basis
    # outcome must never enter the timing strata, whatever the forward-claim
    # policy — the cell still rides the exclusion ledger.
    data_root = tmp_path / "data"
    _write_cell(
        data_root,
        _evaluation("alpha", event_id="evt-a"),
        predicted_at=datetime(2026, 6, 25, tzinfo=UTC),
        resolved_at=date(2026, 6, 23),
        disposition_basis="mootness",
        context=_frozen_context(),
    )

    run = stratify(data_root, frozen_only=False, policy="retrospective")

    assert [stratum for _, stratum, _, _ in run.cells] == [PROCEDURAL]
    assert len(run.excluded) == 1


def test_scored_prediction_fallback_keys_on_the_harness_stamp(tmp_path: Path) -> None:
    # A record with no stamped `prediction_run_id` takes the latest-prediction
    # fallback, and its latest-pick must match the stratified join's clock: a
    # run stamped later outranks a run merely created later.
    data_root = tmp_path / "data"
    ev = _evaluation("alpha", event_id="evt-a")
    _write_cell(data_root, ev, predicted_at=datetime(2026, 6, 20, tzinfo=UTC))
    court, _, docket = ev.case_id.partition("/")
    event = CasePaths(data_root, court, int(docket)).event(ev.event_id)
    write_json(
        event.prediction(ev.predictor_id, "p0"),
        Prediction(
            case_id=ev.case_id,
            event_id=ev.event_id,
            predictor_id=ev.predictor_id,
            engine=Engine.claude_code,
            run_id="p0",
            created_at=datetime(2026, 1, 1, tzinfo=UTC),
            input_snapshot="record/snapshots/2026-01-01.json",
            granted=1,
            probability=0.9,
            predicted_disposition=Disposition.granted,
            process_version=ProcessVersion(
                label="proc-v2",
                digest="sha256:any",
                stamped_at=datetime(2026, 12, 31, tzinfo=UTC),
            ),
        ),
    )

    scored = _scored_prediction(data_root / "cases", ev)

    assert scored is not None and scored.run_id == "p0"


# --- run collapse: one grading per cell per judge ---------------------------------


def _graded_at(day: int) -> ProcessVersion:
    """A harness stamp on the given June day — the clock a collapse orders on."""
    return ProcessVersion(
        label="proc-v2", digest="sha256:any", stamped_at=datetime(2026, 6, day, tzinfo=UTC)
    )


def test_a_regraded_cell_counts_once_in_the_aggregates(tmp_path: Path) -> None:
    """A re-graded cell is one observation, not two.

    Both gradings stay committed, so counting both would reweight the
    predictor's standing with no trace: accuracy and Brier drawn as a two-cell
    mean over one cell, and `evaluations` running ahead of `events_scored`
    without a second judge to explain it.
    """
    data_root = tmp_path / "data"
    _write_cell(
        data_root,
        _evaluation(
            "alpha", run_id="r1", correct=1, brier_score=0.1, process_version=_graded_at(1)
        ),
    )
    _write(
        data_root,
        _evaluation(
            "alpha", run_id="r2", correct=0, brier_score=0.4, process_version=_graded_at(2)
        ),
    )

    board = build_leaderboard(iter_stratified_evaluations(data_root, frozen_only=False))

    assert board.evaluations_total == 1
    (entry,) = board.entries
    assert entry.evaluators == 1
    forward = entry.forward
    assert forward is not None
    assert (forward.evaluations, forward.events_scored) == (1, 1)
    # The newest grading alone, not a blend of the two.
    assert forward.accuracy == 0.0
    assert forward.mean_brier_score == pytest.approx(0.4)


def test_the_surviving_grading_keys_on_the_harness_clock(tmp_path: Path) -> None:
    # The later *agent-written* created_at sits on the earlier-stamped run, so a
    # collapse that trusted the agent clock would keep the superseded grading —
    # and the clock the agent controls would pick which grading counts.
    data_root = tmp_path / "data"
    _write_cell(
        data_root,
        _evaluation(
            "alpha",
            run_id="r1",
            created_at=datetime(2026, 6, 30, tzinfo=UTC),
            process_version=_graded_at(1),
        ),
    )
    _write(
        data_root,
        _evaluation(
            "alpha",
            run_id="r2",
            created_at=datetime(2026, 6, 2, tzinfo=UTC),
            process_version=_graded_at(20),
        ),
    )

    cells = iter_stratified_evaluations(data_root, frozen_only=False)

    assert [ev.run_id for ev, *_ in cells] == ["r2"]


def test_a_naive_and_aware_created_at_mix_cannot_raise(tmp_path: Path) -> None:
    # Agent-written created_at carries no offset guarantee, so two unstamped
    # gradings of one cell can mix naive and aware clocks. They must still
    # order (naive reads as UTC) rather than raising out of the compare.
    data_root = tmp_path / "data"
    _write_cell(data_root, _evaluation("alpha", run_id="r1", created_at=datetime(2026, 6, 1)))
    _write(
        data_root, _evaluation("alpha", run_id="r2", created_at=datetime(2026, 6, 2, tzinfo=UTC))
    )

    cells = iter_stratified_evaluations(data_root, frozen_only=False)

    assert [ev.run_id for ev, *_ in cells] == ["r2"]


def test_the_collapse_never_crosses_evaluators(tmp_path: Path) -> None:
    # Evaluator multiplicity is the panel, not a duplicate: two judges reading
    # one prediction are two observations and both must count, or the panel
    # means and the `evaluators` column stop measuring anything.
    data_root = tmp_path / "data"
    _write_cell(data_root, _evaluation("alpha", evaluator_id="eval-a"))
    _write(data_root, _evaluation("alpha", evaluator_id="eval-b"))

    board = build_leaderboard(iter_stratified_evaluations(data_root, frozen_only=False))

    (entry,) = board.entries
    assert entry.evaluators == 2
    forward = entry.forward
    assert forward is not None
    assert (forward.evaluations, forward.events_scored) == (2, 1)


def test_the_collapse_runs_inside_the_scope_it_is_read_under(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A re-grade the scope excludes cannot take the in-scope grading with it.

    Collapsing before the scope gate would drop the cell from the frozen board
    outright — the newer shakedown run wins the collapse, then fails the gate —
    so an unblessed re-grade would delete a frozen observation.
    """
    bless_process(monkeypatch, "sha256:blessed", since=datetime(2026, 1, 1, tzinfo=UTC))
    data_root = tmp_path / "data"
    _write_cell(
        data_root,
        _evaluation("alpha", run_id="r1", process_version=_frozen_stamp()),
        process_version=_frozen_stamp(),
    )
    # Unstamped: newer on the clock, but outside the frozen scope.
    _write(data_root, _evaluation("alpha", run_id="r2"))

    assert [ev.run_id for ev, *_ in iter_stratified_evaluations(data_root)] == ["r1"]
    # Pooled, the re-grade is in scope and supersedes.
    pooled = iter_stratified_evaluations(data_root, frozen_only=False)
    assert [ev.run_id for ev, *_ in pooled] == ["r2"]


def test_the_board_publishes_how_many_gradings_the_collapse_dropped(tmp_path: Path) -> None:
    """A re-grade leaves no other mark, so the count is the whole audit trail.

    Every figure on the board is taken after the collapse, and the survivor
    carries nothing saying it superseded anything — so without this count a
    maintainer-reachable re-grade could move a standing with no published
    trace that it happened.
    """
    data_root = tmp_path / "data"
    _write_cell(
        data_root,
        _evaluation("alpha", run_id="r1", correct=1, process_version=_graded_at(1)),
    )
    _write(data_root, _evaluation("alpha", run_id="r2", correct=0, process_version=_graded_at(2)))

    run = stratify(data_root, frozen_only=False)
    board = build_leaderboard(run.cells, superseded_gradings=run.superseded)

    assert run.superseded == 1
    assert board.superseded_gradings == 1
    # And it is an audit line beside the counts, never a term inside them.
    assert board.evaluations_total == 1


def test_a_second_judge_is_not_a_superseded_grading(tmp_path: Path) -> None:
    # The collapse never crosses evaluators, so neither may its count: a panel
    # reading one cell is several observations, not a re-grade.
    data_root = tmp_path / "data"
    _write_cell(data_root, _evaluation("alpha", evaluator_id="eval-a"))
    _write(data_root, _evaluation("alpha", evaluator_id="eval-b"))

    assert stratify(data_root, frozen_only=False).superseded == 0


def test_the_superseded_count_is_scoped_like_the_board_it_sits_on(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Counted after the scope gate, exactly where the collapse runs.

    A re-grade the frozen scope excludes never displaces the frozen grading,
    so it superseded nothing *on that board* and must not appear in its audit
    line — while the pooled board, which the re-grade is in scope for, counts
    it. One ledger, two honest numbers.
    """
    bless_process(monkeypatch, "sha256:blessed", since=datetime(2026, 1, 1, tzinfo=UTC))
    data_root = tmp_path / "data"
    _write_cell(
        data_root,
        _evaluation("alpha", run_id="r1", process_version=_frozen_stamp()),
        process_version=_frozen_stamp(),
    )
    # Unstamped: newer on the clock, but outside the frozen scope.
    _write(data_root, _evaluation("alpha", run_id="r2"))

    assert stratify(data_root).superseded == 0
    assert stratify(data_root, frozen_only=False).superseded == 1


def test_a_decounted_predictions_grading_cannot_ride_a_frozen_rerun(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The stamped ``prediction_run_id`` anchors the frozen-scope join.

    A shakedown prediction is graded, then the predictor re-runs the event
    under the blessed process. Joined to the *latest* prediction, the old
    grading would attach to the frozen re-run and ride into the counted
    figures — a judgment of work the frozen process never produced. The stamp
    keeps the grading attributed to the run it judged, which the frozen scope
    then excludes; a record stamped before the field existed still takes the
    latest-prediction fallback, asserted beside it so retiring the fallback
    is a deliberate act rather than a refactor's side effect.
    """
    bless_process(monkeypatch, "sha256:blessed", since=datetime(2026, 1, 1, tzinfo=UTC))
    data_root = tmp_path / "data"
    rerun_stamp = ProcessVersion(
        label="proc-v1", digest="sha256:blessed", stamped_at=datetime(2026, 7, 1, tzinfo=UTC)
    )
    for predictor, named_run in (("alpha", "p1"), ("legacy", None)):
        # The graded shakedown: prediction p1 unstamped, its grading stamped
        # post-instant. `alpha`'s grading names p1; `legacy`'s predates the
        # field.
        _write_cell(
            data_root,
            _evaluation(
                predictor,
                event_id=f"evt-{predictor}",
                prediction_run_id=named_run,
                process_version=_graded_at(2),
            ),
            process_version=None,
        )
        # The frozen re-run, later on the harness clock than p1's authored date.
        event = CasePaths(data_root, "scotus", 123).event(f"evt-{predictor}")
        write_json(
            event.prediction(predictor, "p2"),
            Prediction(
                case_id="scotus/123",
                event_id=f"evt-{predictor}",
                predictor_id=predictor,
                engine=Engine.claude_code,
                run_id="p2",
                created_at=datetime(2026, 6, 30, tzinfo=UTC),
                input_snapshot="corpus",
                granted=1,
                probability=0.7,
                predicted_disposition=Disposition.granted,
                process_version=rerun_stamp,
            ),
        )

    counted = {cell[0].predictor_id for cell in stratify(data_root).cells}
    assert counted == {"legacy"}, (
        "the stamped grading must stay on its de-counted prediction (out of the "
        "frozen scope); only the legacy record takes the latest-prediction fallback"
    )
    # Both remain honest cells in the all-versions view.
    assert {cell[0].predictor_id for cell in stratify(data_root, frozen_only=False).cells} == {
        "alpha",
        "legacy",
    }


def test_the_big_case_column_keys_frozen_scope_on_the_named_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The stratified boards' de-counted-grading guard, on the big-case column.

    Same shape as the stratify test above: a shakedown prediction's big-case
    read is graded and stamped, then the predictor re-runs the event under
    the blessed process with a different `big_case_score`. The frozen
    agreement view must not admit the shakedown read on the re-run's stamp —
    the evaluator formed it against the run it graded — while a record
    stamped before the field existed still keys on the latest run.
    """
    bless_process(monkeypatch, "sha256:blessed", since=datetime(2026, 1, 1, tzinfo=UTC))
    data_root = tmp_path / "data"
    for predictor, named_run in (("alpha", "p1"), ("legacy", None)):
        case_id = f"scotus/{1 if predictor == 'alpha' else 2}"
        _write_big_case_cell(data_root, predictor, case_id, pred_score=0.9, eval_scores=[0.8])
        court, _, docket = case_id.partition("/")
        event = CasePaths(data_root, court, int(docket)).event("evt-petition-disposition")
        # Re-point the grading's identity and stamp it post-instant.
        eval_path = event.evaluation("eval-0", predictor, "r1")
        record = read_model(eval_path, Evaluation)
        write_json(
            eval_path,
            record.model_copy(
                update={"prediction_run_id": named_run, "process_version": _graded_at(2)}
            ),
        )
        # The frozen re-run, later on the harness clock, scoring its own size.
        write_json(
            event.prediction(predictor, "p2"),
            Prediction(
                case_id=case_id,
                event_id="evt-petition-disposition",
                predictor_id=predictor,
                engine=Engine.claude_code,
                run_id="p2",
                created_at=datetime(2026, 6, 30, tzinfo=UTC),
                input_snapshot="corpus",
                granted=1,
                probability=0.7,
                predicted_disposition=Disposition.granted,
                big_case_score=0.1,
                process_version=ProcessVersion(
                    label="proc-v1",
                    digest="sha256:blessed",
                    stamped_at=datetime(2026, 7, 1, tzinfo=UTC),
                ),
            ),
        )

    frozen = _by_predictor(big_case_agreement(data_root))
    assert "alpha" not in frozen, (
        "the stamped shakedown read must stay keyed to its unfrozen run, not "
        "ride the frozen re-run into the frozen view"
    )
    assert frozen["legacy"].cases == 1  # the fallback keys on the frozen latest


def test_the_superseded_count_is_taken_before_the_forward_claim_exclusion(
    tmp_path: Path,
) -> None:
    """Its population is the scope gate's, which is wider than the board's.

    The count is taken where the collapse runs, and the forward-claim exclusion
    runs after — so a supersession of a cell the exclusion then drops is
    counted while the cell itself reaches no block. That is a live population
    statement the published contract makes, and it must fail here if the count
    ever moves behind the exclusion.
    """
    data_root = tmp_path / "data"
    _write_cell(
        data_root,
        _evaluation("alpha", run_id="r1", process_version=_graded_at(1)),
        predicted_at=datetime(2026, 6, 25, tzinfo=UTC),
        resolved_at=date(2026, 6, 23),
        context=_frozen_context(),
    )
    _write(data_root, _evaluation("alpha", run_id="r2", process_version=_graded_at(2)))

    run = stratify(data_root, frozen_only=False)
    board = build_leaderboard(run.cells, process_scope="all", superseded_gradings=run.superseded)

    assert len(run.excluded) == 1
    assert run.cells == []
    assert (board.predictors_ranked, board.evaluations_total) == (0, 0)
    assert board.superseded_gradings == 1


def test_unequal_scored_set_coverage_is_readable_off_the_board(tmp_path: Path) -> None:
    """The per-predictor coverage row: a differential scored set is visible.

    Grading is gated per event, so a predictor whose cells landed after its
    events were graded is ranked over a subset of the board's scored events.
    The board's own count is the union — never the sum — so an entry below it
    was ranked over a different population than one at it.
    """
    data_root = tmp_path / "data"
    _write_cell(data_root, _evaluation("alpha", event_id="evt-a"))
    _write_cell(data_root, _evaluation("alpha", event_id="evt-b"))
    _write_cell(data_root, _evaluation("beta", event_id="evt-a"))

    board = build_leaderboard(iter_stratified_evaluations(data_root, frozen_only=False))

    assert board.events_scored == 2
    coverage = {entry.predictor_id: entry.events_scored for entry in board.entries}
    assert coverage == {"alpha": 2, "beta": 1}


def test_coverage_counts_events_not_gradings(tmp_path: Path) -> None:
    """A second judge deepens the panel; it does not widen the scored set.

    Counting gradings here would make panel depth read as coverage, and a
    predictor that drew two judges on one event would appear to cover twice the
    ground of one that drew a single judge on the same event.
    """
    data_root = tmp_path / "data"
    _write_cell(data_root, _evaluation("alpha", evaluator_id="eval-a"))
    _write(data_root, _evaluation("alpha", evaluator_id="eval-b"))

    board = build_leaderboard(iter_stratified_evaluations(data_root, frozen_only=False))

    (entry,) = board.entries
    assert (board.events_scored, entry.events_scored) == (1, 1)
    forward = entry.forward
    assert forward is not None
    # Equal coverage over unequal panel depth is exactly the residual the
    # coverage check does not certify, so the two counts must stay distinct.
    assert forward.evaluations == 2


def test_a_coverage_denominator_below_its_entries_is_refused() -> None:
    """The comparability check must not be able to fail open.

    It reads `entry.events_scored < covered`, so a denominator left below its
    entries reports every entry as fully covered — silence that looks exactly
    like even coverage. An entry's events are a subset of the union, so the
    shape is unreachable from real cells and the model refuses it outright.
    """
    entry = LeaderboardEntry(predictor_id="alpha", rank=1, evaluators=1, events_scored=3)
    with pytest.raises(ValidationError, match="events_scored 1 is below alpha's 3"):
        Leaderboard(predictors_ranked=1, evaluations_total=3, events_scored=1, entries=[entry])


def test_a_stage_block_denominates_its_own_coverage(tmp_path: Path) -> None:
    # A non-cert population is scored on its own events, so pooling it into the
    # cert denominator would make every stage entry read as short coverage.
    data_root = tmp_path / "data"
    _write_cell(data_root, _evaluation("alpha", event_id="evt-a"))
    _write_cell(data_root, _evaluation("alpha", event_id=_MERITS_EVENT_ID), stage=Stage.merits)

    board = build_leaderboard(iter_stratified_evaluations(data_root, frozen_only=False))

    assert board.events_scored == 1
    merits = board.stages[stage_moment_key(Stage.merits, first_moment(Stage.merits))]
    assert merits.events_scored == 1
    assert [entry.events_scored for entry in merits.entries] == [1]


def test_cli_warns_when_the_scored_sets_are_unequal(tmp_path: Path) -> None:
    # The hazard has to be loud at build time: a reader comparing two engines
    # off this board must not have to subtract the coverage counts to find out
    # that the comparison is over different populations.
    data_root = tmp_path / "data"
    _write_cell(data_root, _evaluation("alpha", event_id="evt-a"))
    _write_cell(data_root, _evaluation("alpha", event_id="evt-b"))
    _write_cell(data_root, _evaluation("beta", event_id="evt-a"))

    result = runner.invoke(
        app,
        ["leaderboard", "--out", str(tmp_path / "leaderboard.json"), "--all-versions"],
        env={"FEDCOURTS_DATA_ROOT": str(data_root)},
    )

    assert result.exit_code == 0, result.output
    assert "leaderboard [cert]: unequal scored-set coverage" in result.output
    assert "beta 1/2" in result.output


def test_cli_warns_per_population_not_against_the_cert_union(tmp_path: Path) -> None:
    """A stage block is warned on against its own denominator.

    Measuring a merits entry against the cert union would report short coverage
    for every non-cert entry there is — the populations are scored on different
    events, so only a within-population comparison means anything.
    """
    data_root = tmp_path / "data"
    _write_cell(data_root, _evaluation("alpha", event_id="evt-a"))
    _write_cell(data_root, _evaluation("beta", event_id="evt-a"))
    _write_cell(data_root, _evaluation("alpha", event_id=_MERITS_EVENT_ID), stage=Stage.merits)

    result = runner.invoke(
        app,
        ["leaderboard", "--out", str(tmp_path / "leaderboard.json"), "--all-versions"],
        env={"FEDCOURTS_DATA_ROOT": str(data_root)},
    )

    assert result.exit_code == 0, result.output
    # Both cert entries cover the cert set; the merits block holds one predictor
    # covering its one event. Neither population is short, and `beta`'s absence
    # from the merits block is not a coverage shortfall in it.
    assert "unequal scored-set coverage" not in result.output


def test_cli_stays_quiet_when_every_predictor_covers_the_scored_set(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    _write_cell(data_root, _evaluation("alpha", event_id="evt-a"))
    _write_cell(data_root, _evaluation("beta", event_id="evt-a"))

    result = runner.invoke(
        app,
        ["leaderboard", "--out", str(tmp_path / "leaderboard.json"), "--all-versions"],
        env={"FEDCOURTS_DATA_ROOT": str(data_root)},
    )

    assert result.exit_code == 0, result.output
    assert "unequal scored-set coverage" not in result.output


def _write_big_case_read(
    data_root: Path,
    predictor_id: str,
    case_id: str,
    evaluator_id: str,
    run_id: str,
    score: float,
) -> None:
    """One judge's big-case read on an existing cell, under its own run id."""
    court, _, docket = case_id.partition("/")
    event = CasePaths(data_root, court, int(docket)).event("evt-petition-disposition")
    write_json(
        event.evaluation(evaluator_id, predictor_id, run_id),
        Evaluation(
            case_id=case_id,
            event_id="evt-petition-disposition",
            predictor_id=predictor_id,
            evaluator_id=evaluator_id,
            engine=Engine.claude_code,
            run_id=run_id,
            # Later than `_write_big_case_cell`'s reads, which is what makes
            # this the re-grade rather than the superseded read.
            created_at=datetime(2026, 6, 25, tzinfo=UTC),
            correct=1,
            big_case=BigCaseAssessment(evaluator_score=score),
        ),
    )


def test_big_case_agreement_counts_a_regraded_read_once(tmp_path: Path) -> None:
    """A judge that re-graded a cell contributes one read to the panel mean.

    Weighted twice, its superseded read drags the case's panel mean and can
    invert the predictor's ordering against the panel — here from +1 to -1.
    """
    data_root = tmp_path / "data"
    _write_big_case_cell(data_root, "p", "scotus/1", pred_score=0.9, eval_scores=[0.0, 1.0])
    _write_big_case_read(data_root, "p", "scotus/1", "eval-0", "r2", 1.0)
    _write_big_case_cell(data_root, "p", "scotus/2", pred_score=0.1, eval_scores=[0.8, 0.8])

    result = _by_predictor(big_case_agreement(data_root, frozen_only=False))

    # Panel mean 1.0 on case 1 (not 0.667 over three reads) keeps it above
    # case 2's 0.8, so the predictor's ordering is concordant with the panel's.
    assert result["p"].cases == 2
    assert result["p"].rank_agreement == 1.0


def test_evaluator_agreement_counts_a_regraded_read_once(tmp_path: Path) -> None:
    """The leave-one-out comparison sees each judge's current read, once.

    A superseded read sits inside the judge's own mean *and* every peer's
    peer-mean. Here it would tie eval-0 across both cases on its own axis,
    which is tau-b's undefined case — a coefficient lost to a re-grade.
    """
    data_root = tmp_path / "data"
    _write_big_case_cell(data_root, "p", "scotus/1", pred_score=0.9, eval_scores=[1.0, 0.0])
    _write_big_case_read(data_root, "p", "scotus/1", "eval-0", "r2", 0.0)
    _write_big_case_cell(data_root, "p", "scotus/2", pred_score=0.5, eval_scores=[0.5, 0.5])

    result = evaluator_agreement(data_root, frozen_only=False)

    assert result["eval-0"].events == 2
    assert result["eval-0"].rank_agreement == 1.0


def test_the_agreement_views_collapse_inside_the_scope_they_are_read_under(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A shakedown re-grade must not delete a frozen big-case read.

    The reachable shape is a local re-run: the re-grade is unstamped, so its
    `created_at` fallback clocks newer than the frozen grading's harness stamp
    while failing `graded_in_window`. Collapsing before the scope gate would
    hand the collapse to the shakedown run and then drop it at the gate, taking
    the frozen read out of the frozen board with it — so the frozen view keeps
    the frozen reads, and only the pooled view sees the re-grade.
    """
    bless_process(monkeypatch, "sha256:blessed", since=datetime(2026, 1, 1, tzinfo=UTC))
    data_root = tmp_path / "data"
    for case_id, score in (("scotus/1", 0.9), ("scotus/2", 0.1)):
        _write_cell(
            data_root,
            _evaluation(
                "alpha",
                case_id=case_id,
                run_id="r1",
                process_version=_frozen_stamp(),
                big_case=BigCaseAssessment(evaluator_score=score),
            ),
            process_version=_frozen_stamp(),
            big_case_score=score,
        )
    # Unstamped re-grade of the first case, inverting that judge's read.
    _write(
        data_root,
        _evaluation(
            "alpha",
            case_id="scotus/1",
            run_id="r2",
            big_case=BigCaseAssessment(evaluator_score=0.0),
        ),
    )

    frozen = _by_predictor(big_case_agreement(data_root))
    pooled = _by_predictor(big_case_agreement(data_root, frozen_only=False))

    # Frozen: the r1 reads order with the predictor's own scores.
    assert frozen["alpha"].cases == 2
    assert frozen["alpha"].rank_agreement == 1.0
    # Pooled: the re-grade is in scope, supersedes, and inverts the ordering.
    assert pooled["alpha"].cases == 2
    assert pooled["alpha"].rank_agreement == -1.0


# --- The per-band forward cut and the realized always-deny floor -------------


def _band_context(band: str | None, version: str | None = "sal-v1") -> PredictionContext:
    return PredictionContext(
        mode="forward",
        snapshot_date=date(2026, 1, 5),
        signals_observable=True,
        distribution_count=3,
        band=band,
        salience_version=version,
        term=2025,
    )


def _banded_board(data_root: Path) -> Leaderboard:
    """The board ``fedcourts leaderboard`` builds, over a fixture ledger."""
    run = stratify(data_root, frozen_only=False)
    return build_leaderboard(
        run.cells, facts=cell_facts(run.cells, data_root), superseded_gradings=run.superseded
    )


def _write_banded_ledger(data_root: Path) -> None:
    """Pooled accuracy beats pooled always-deny while the `low` band falls below its own.

    `high`: three granted petitions, all called granted — 3/3 against an
    always-deny 0/3. `low`: four denied petitions, two called denied and two
    called granted — 2/4 against an always-deny 4/4. One further granted
    petition, called granted, froze no band, so it files under the no-band key.
    Pooled, 6/8 beats the floor's 4/8.
    """
    cells: list[tuple[str, PredictionContext | None, Disposition, Disposition]] = [
        ("evt-h1", _band_context("high"), Disposition.granted, Disposition.granted),
        ("evt-h2", _band_context("high"), Disposition.granted, Disposition.granted),
        ("evt-h3", _band_context("high"), Disposition.granted, Disposition.granted),
        ("evt-l1", _band_context("low"), Disposition.denied, Disposition.denied),
        ("evt-l2", _band_context("low"), Disposition.denied, Disposition.denied),
        ("evt-l3", _band_context("low"), Disposition.granted, Disposition.denied),
        ("evt-l4", _band_context("low"), Disposition.granted, Disposition.denied),
        ("evt-bare", None, Disposition.granted, Disposition.granted),
    ]
    for event_id, context, predicted, actual in cells:
        _write_cell(
            data_root,
            _evaluation("alpha", event_id=event_id, correct=int(predicted == actual)),
            context=context,
            predicted_disposition=predicted,
            actual_disposition=actual,
        )


def test_by_band_exposes_a_band_below_its_own_floor_under_a_pooled_lift(
    tmp_path: Path,
) -> None:
    _write_banded_ledger(tmp_path)
    (entry,) = _banded_board(tmp_path).entries
    assert entry.forward is not None and entry.by_band is not None
    # Pooled, the predictor clears always-deny on the same cells …
    assert entry.forward.accuracy == pytest.approx(6 / 8)
    assert entry.forward.always_deny_accuracy == pytest.approx(4 / 8)
    assert entry.forward.accuracy_lift == pytest.approx(2 / 8)
    assert entry.forward.grants_realized == 4
    # … while the `low` band falls below its own floor, which only the cut shows.
    high = entry.by_band["sal-v1/high"]
    low = entry.by_band["sal-v1/low"]
    assert (high.accuracy, high.always_deny_accuracy) == (1.0, 0.0)
    assert high.accuracy_lift == pytest.approx(1.0)
    assert (low.accuracy, low.always_deny_accuracy) == (0.5, 1.0)
    assert low.accuracy_lift == pytest.approx(-0.5)
    assert (high.grants_realized, low.grants_realized) == (3, 0)


def test_by_band_evaluations_sum_to_the_forward_stratum(tmp_path: Path) -> None:
    _write_banded_ledger(tmp_path)
    (entry,) = _banded_board(tmp_path).entries
    assert entry.forward is not None and entry.by_band is not None
    assert set(entry.by_band) == {"sal-v1/high", "sal-v1/low", NO_BAND_KEY}
    assert entry.by_band[NO_BAND_KEY].evaluations == 1
    assert sum(block.evaluations for block in entry.by_band.values()) == (entry.forward.evaluations)
    assert sum(block.events_scored for block in entry.by_band.values()) == (
        entry.forward.events_scored
    )


def test_by_band_keys_on_the_scored_predictions_frozen_band(tmp_path: Path) -> None:
    """The graded run's frozen band, not a later run's nor a re-derived one.

    The evaluation names run `p1`, frozen at `low`. A later run `p2` of the
    same event — the band a strengthened petition would read today — froze
    `high`; it was never graded, so it must not move the cell.
    """
    ev = _evaluation("alpha", event_id="evt-a", prediction_run_id="p1")
    _write_cell(tmp_path, ev, context=_band_context("low"))
    event = CasePaths(tmp_path, "scotus", 123).event("evt-a")
    later = read_model(event.prediction("alpha", "p1"), Prediction).model_copy(
        update={
            "run_id": "p2",
            "created_at": datetime(2026, 6, 21, tzinfo=UTC),
            "context": _band_context("high"),
        }
    )
    write_json(event.prediction("alpha", "p2"), later)
    (entry,) = _banded_board(tmp_path).entries
    assert entry.by_band is not None
    assert set(entry.by_band) == {"sal-v1/low"}


def test_a_band_without_a_version_files_under_the_no_band_key(tmp_path: Path) -> None:
    _write_cell(
        tmp_path, _evaluation("alpha", event_id="evt-a"), context=_band_context("high", None)
    )
    (entry,) = _banded_board(tmp_path).entries
    assert entry.by_band is not None
    assert set(entry.by_band) == {NO_BAND_KEY}


def test_a_gvr_is_a_miss_for_always_deny_and_for_a_granted_call(tmp_path: Path) -> None:
    # A GVR grants the petition, so it sits on the granted side of the binary
    # target — but the label is `gvr`, and exact match scores both a `granted`
    # call and the synthetic `denied` one as misses.
    ev = _evaluation("alpha", event_id="evt-a", correct=0, brier_score=0.09)
    _write_cell(
        tmp_path,
        ev,
        context=_band_context("high"),
        predicted_disposition=Disposition.granted,
        actual_disposition=Disposition.gvr,
    )
    event = CasePaths(tmp_path, "scotus", 123).event("evt-a")
    outcome = read_model(event.outcome, Outcome)
    assert is_correct(read_model(event.prediction("alpha", "p1"), Prediction), outcome) == 0
    run = stratify(tmp_path, frozen_only=False)
    (fact,) = cell_facts(run.cells, tmp_path).values()
    assert fact == CellFacts(
        clock=fact.clock,
        band_key="sal-v1/high",
        always_deny_correct=0,
        recomputed_correct=0,
        grant_family=True,
        granted=1,
        brier_reproduces=True,
        probability=fact.probability,
    )
    (entry,) = _banded_board(tmp_path).entries
    assert entry.forward is not None
    assert (entry.forward.accuracy, entry.forward.always_deny_accuracy) == (0.0, 0.0)
    assert entry.forward.accuracy_lift == 0.0
    assert entry.forward.grants_realized == 1


#: A harness clock for hand-built facts: one instant, so no cell is earlier.
_CLOCK = datetime(2026, 1, 1, tzinfo=UTC)


def _cert_facts(
    *evals: Evaluation, band: str = "sal-v1/high", always_deny_correct: int = 1
) -> dict[Any, CellFacts]:
    return {
        _evaluation_key(ev): CellFacts(
            clock=_CLOCK,
            band_key=band,
            always_deny_correct=always_deny_correct,
            recomputed_correct=ev.correct or 0,
            grant_family=False,
            granted=0,
            brier_reproduces=True,
            probability=0.5,
        )
        for ev in evals
    }


def test_cert_cvsg_stage_entries_carry_by_band_and_other_stages_do_not() -> None:
    cvsg = _evaluation("alpha", event_id="evt-order-cvsg-disposition")
    interim = _evaluation("alpha", event_id="evt-motion-disposition")
    board = build_leaderboard(
        [
            _forward(cvsg, Stage.cert, Moment.cvsg),
            _forward(interim, Stage.interim),
        ],
        facts=_cert_facts(cvsg),
    )
    (cvsg_entry,) = board.stages[stage_moment_key(Stage.cert, Moment.cvsg)].entries
    assert cvsg_entry.by_band is not None
    assert set(cvsg_entry.by_band) == {"sal-v1/high"}
    assert cvsg_entry.forward is not None
    assert cvsg_entry.forward.always_deny_accuracy == 1.0
    (interim_entry,) = board.stages[
        stage_moment_key(Stage.interim, first_moment(Stage.interim))
    ].entries
    # No band off the cert axis, so the cut is absent; and with no skill map
    # the interim floor has no fact to read, so its fields stay null.
    assert interim_entry.by_band is None
    assert interim_entry.forward is not None
    assert interim_entry.forward.always_deny_accuracy is None
    assert interim_entry.forward.accuracy_lift is None
    assert interim_entry.forward.grants_realized is None
    assert "by_band" not in interim_entry.model_dump(mode="json")


def test_floor_fields_stay_null_unless_every_accuracy_cell_has_facts() -> None:
    # A floor over fewer cells than accuracy would be an unpaired difference.
    covered = _evaluation("alpha", event_id="evt-a")
    uncovered = _evaluation("alpha", event_id="evt-b")
    ungraded = _evaluation("alpha", event_id="evt-c", correct=None)
    board = build_leaderboard(
        [_forward(covered), _forward(uncovered), _forward(ungraded)],
        facts=_cert_facts(covered),
    )
    (entry,) = board.entries
    assert entry.forward is not None
    assert entry.forward.accuracy_scored == 2
    assert entry.forward.always_deny_accuracy is None
    assert entry.forward.accuracy_lift is None
    # The uncovered cells still count in the cut, under the no-band key.
    assert entry.by_band is not None
    assert {key: block.evaluations for key, block in entry.by_band.items()} == {
        "sal-v1/high": 1,
        NO_BAND_KEY: 2,
    }


def test_grants_expected_enters_each_event_once_at_its_admitted_rate() -> None:
    # Two judges graded evt-a at 0.2 and 0.4: one event at their mean. evt-b's
    # grading is outside the prior-Term skill column, so it carries no rate.
    judge_a = _evaluation("alpha", event_id="evt-a", segment_base_rate=0.2)
    judge_b = _evaluation("alpha", event_id="evt-a", evaluator_id="eval-b", segment_base_rate=0.4)
    unscored = _evaluation("alpha", event_id="evt-b", segment_base_rate=0.9)
    board = build_leaderboard(
        [_forward(judge_a), _forward(judge_b), _forward(unscored)],
        skills={
            _evaluation_key(judge_a): CellSkill(brier=0.1, prior_term_baseline=0.04),
            _evaluation_key(judge_b): CellSkill(brier=0.1, prior_term_baseline=0.16),
        },
        facts=_cert_facts(judge_a, judge_b, unscored),
    )
    forward = board.entries[0].forward
    assert forward is not None
    assert forward.grants_expected == pytest.approx(0.3)
    assert forward.grants_expected_scored == 1


def test_band_and_floor_fields_never_move_the_ranking() -> None:
    # `beta` has the larger lift over always-deny (0.5 against alpha's 0) but
    # the lower accuracy: the order is the accuracy order with or without facts.
    alpha = _evaluation("alpha", correct=1, brier_score=0.2)
    beta_hit = _evaluation("beta", event_id="evt-a", correct=1, brier_score=0.2)
    beta_miss = _evaluation("beta", event_id="evt-b", correct=0, brier_score=0.2)
    cells = [_forward(alpha), _forward(beta_hit), _forward(beta_miss)]
    facts = {
        **_cert_facts(alpha, band="sal-v1/a", always_deny_correct=1),
        **_cert_facts(beta_hit, beta_miss, band="sal-v1/b", always_deny_correct=0),
    }
    plain = build_leaderboard(cells)
    banded = build_leaderboard(cells, facts=facts)
    assert [e.predictor_id for e in plain.entries] == ["alpha", "beta"]
    assert [(e.rank, e.predictor_id) for e in banded.entries] == [
        (e.rank, e.predictor_id) for e in plain.entries
    ]
    lifts = [e.forward.accuracy_lift if e.forward else None for e in banded.entries]
    assert lifts == [pytest.approx(0.0), pytest.approx(0.5)]
    # Without facts the entry serializes no `by_band` key at all.
    assert "by_band" not in plain.entries[0].model_dump(mode="json")


def test_grants_count_the_grant_family_not_the_binary_target(tmp_path: Path) -> None:
    # `granted-in-part` is on the granted side of `actual_granted` but keeps its
    # own statpack bucket, so the band rates `grants_expected` sums never count
    # it; `gvr` is in the family.
    for event_id, disposition in (
        ("evt-gip", Disposition.granted_in_part),
        ("evt-gvr", Disposition.gvr),
    ):
        _write_cell(
            tmp_path,
            _evaluation("alpha", event_id=event_id, correct=1),
            context=_band_context("high"),
            predicted_disposition=disposition,
            actual_disposition=disposition,
        )
    (entry,) = _banded_board(tmp_path).entries
    assert entry.forward is not None
    assert entry.forward.grants_realized == 1
    run = stratify(tmp_path, frozen_only=False)
    families = {key[1]: fact.grant_family for key, fact in cell_facts(run.cells, tmp_path).items()}
    assert families == {"evt-gip": False, "evt-gvr": True}
    # The in-sample rate reads the Brier's own binary target, so both are grants.
    targets = {key[1]: fact.granted for key, fact in cell_facts(run.cells, tmp_path).items()}
    assert targets == {"evt-gip": 1, "evt-gvr": 1}
    assert entry.forward.in_sample_grant_rate == 1.0


def test_realized_grants_are_paired_to_the_expected_events() -> None:
    # Both events are grants; only evt-a carries an admitted rate, so the pair
    # to compare is 0.3 expected against 1 realized — not against 2.
    rated = _evaluation("alpha", event_id="evt-a", segment_base_rate=0.3)
    unrated = _evaluation("alpha", event_id="evt-b")
    facts = {
        _evaluation_key(ev): CellFacts(
            clock=_CLOCK,
            band_key="sal-v1/high",
            always_deny_correct=0,
            recomputed_correct=1,
            grant_family=True,
            granted=1,
            brier_reproduces=True,
            probability=0.5,
        )
        for ev in (rated, unrated)
    }
    forward = (
        build_leaderboard(
            [_forward(rated), _forward(unrated)],
            skills={_evaluation_key(rated): CellSkill(brier=0.1, prior_term_baseline=0.49)},
            facts=facts,
        )
        .entries[0]
        .forward
    )
    assert forward is not None
    assert forward.grants_realized == 2
    assert forward.grants_expected == pytest.approx(0.3)
    assert forward.grants_expected_scored == 1
    assert forward.grants_realized_expected_scored == 1


def _in_sample_facts(graded: Sequence[tuple[Evaluation, int]]) -> dict[Any, CellFacts]:
    return {
        _evaluation_key(ev): CellFacts(
            clock=_CLOCK,
            band_key="sal-v1/high",
            always_deny_correct=1 - target,
            recomputed_correct=ev.correct or 0,
            grant_family=bool(target),
            granted=target,
            brier_reproduces=True,
            probability=0.5,
        )
        for ev, target in graded
    }


def test_in_sample_skill_scores_against_the_blocks_own_grant_rate() -> None:
    # Four events, one granted: c = 1/4. Reference Briers (c - y)^2 are 0.5625
    # on the grant and 0.0625 on each denial, summing to 0.75; the forecast
    # Briers sum to 0.16, so skill = 1 - 0.16 / 0.75.
    evals = [
        (_evaluation("alpha", event_id="evt-a", brier_score=0.1), 1),
        (_evaluation("alpha", event_id="evt-b", brier_score=0.01), 0),
        (_evaluation("alpha", event_id="evt-c", brier_score=0.02), 0),
        (_evaluation("alpha", event_id="evt-d", brier_score=0.03), 0),
    ]
    board = build_leaderboard([_forward(ev) for ev, _ in evals], facts=_in_sample_facts(evals))
    (entry,) = board.entries
    for block in (entry.forward, (entry.by_band or {})["sal-v1/high"]):
        assert block is not None
        assert block.in_sample_grant_rate == pytest.approx(0.25)
        assert block.in_sample_events_scored == 4
        assert block.in_sample_skill_scored == 4
        assert block.population_in_sample_skill_score == pytest.approx(1 - 0.16 / 0.75)


def test_a_forecaster_reporting_the_in_sample_rate_scores_exactly_zero() -> None:
    # The defining property: c = 1/3 over three events, each forecast at c, so
    # every Brier is the reference (c - y)^2 and the skill is 0 — on the binary
    # target, one per event, whatever the panel depth.
    c = 1 / 3
    evals = [
        (
            _evaluation("alpha", event_id="evt-a", evaluator_id="eval-a", brier_score=(c - 1) ** 2),
            1,
        ),
        (
            _evaluation("alpha", event_id="evt-a", evaluator_id="eval-b", brier_score=(c - 1) ** 2),
            1,
        ),
        (_evaluation("alpha", event_id="evt-b", brier_score=c**2), 0),
        (_evaluation("alpha", event_id="evt-c", brier_score=c**2), 0),
    ]
    forward = (
        build_leaderboard([_forward(ev) for ev, _ in evals], facts=_in_sample_facts(evals))
        .entries[0]
        .forward
    )
    assert forward is not None
    assert forward.in_sample_grant_rate == pytest.approx(c)
    assert forward.population_in_sample_skill_score == pytest.approx(0.0, abs=1e-12)


def test_in_sample_skill_is_null_where_the_rate_is_degenerate() -> None:
    # Every event denied: c = 0, every reference Brier is 0, and the ratio is
    # undefined — null with a zero count, never an infinity and never a zero.
    # The rate itself is still published.
    evals = [
        (_evaluation("alpha", event_id="evt-a", brier_score=0.01), 0),
        (_evaluation("alpha", event_id="evt-b", brier_score=0.04), 0),
    ]
    forward = (
        build_leaderboard([_forward(ev) for ev, _ in evals], facts=_in_sample_facts(evals))
        .entries[0]
        .forward
    )
    assert forward is not None
    assert forward.in_sample_grant_rate == 0.0
    assert forward.in_sample_events_scored == 2
    assert forward.population_in_sample_skill_score is None
    assert forward.in_sample_skill_scored == 0
    granted = [(_evaluation("alpha", event_id="evt-a", brier_score=0.01), 1)]
    forward = (
        build_leaderboard([_forward(ev) for ev, _ in granted], facts=_in_sample_facts(granted))
        .entries[0]
        .forward
    )
    assert forward is not None
    assert forward.in_sample_grant_rate == 1.0
    assert forward.population_in_sample_skill_score is None
    assert forward.in_sample_skill_scored == 0


def test_in_sample_rate_counts_each_event_once_however_deep_its_panel() -> None:
    # evt-a (granted) is graded by three judges, evt-b (denied) by one. The
    # rate is 1/2 over the two events — not 3/4 over the four gradings — while
    # every grading still enters the skill's ratio of sums at (0.5 - y)^2.
    evals = [
        (_evaluation("alpha", event_id="evt-a", evaluator_id="eval-a", brier_score=0.04), 1),
        (_evaluation("alpha", event_id="evt-a", evaluator_id="eval-b", brier_score=0.09), 1),
        (_evaluation("alpha", event_id="evt-a", evaluator_id="eval-c", brier_score=0.16), 1),
        (_evaluation("alpha", event_id="evt-b", brier_score=0.01), 0),
    ]
    forward = (
        build_leaderboard([_forward(ev) for ev, _ in evals], facts=_in_sample_facts(evals))
        .entries[0]
        .forward
    )
    assert forward is not None
    assert forward.in_sample_grant_rate == pytest.approx(0.5)
    assert forward.in_sample_events_scored == 2
    assert forward.in_sample_skill_scored == 4
    assert forward.population_in_sample_skill_score == pytest.approx(1 - 0.30 / 1.0)


def test_in_sample_skill_needs_cert_facts_and_a_brier() -> None:
    # A grading with no Brier, or with no facts (a non-cert cell), is outside
    # the column; with no facts at all the fields stay at their empty values.
    scored = _evaluation("alpha", event_id="evt-a", brier_score=0.1)
    unscored = _evaluation("alpha", event_id="evt-b", brier_score=None)
    uncovered = _evaluation("alpha", event_id="evt-c", brier_score=0.2)
    denied = _evaluation("alpha", event_id="evt-d", brier_score=0.05)
    facts = _in_sample_facts([(scored, 1), (unscored, 0), (denied, 0)])
    cells = [_forward(ev) for ev in (scored, unscored, uncovered, denied)]
    forward = build_leaderboard(cells, facts=facts).entries[0].forward
    assert forward is not None
    assert forward.in_sample_events_scored == 2
    assert forward.in_sample_skill_scored == 2
    assert forward.population_in_sample_skill_score == pytest.approx(1 - 0.15 / 0.5)
    plain = build_leaderboard(cells).entries[0].forward
    assert plain is not None
    assert plain.in_sample_grant_rate is None
    assert plain.population_in_sample_skill_score is None
    assert (plain.in_sample_events_scored, plain.in_sample_skill_scored) == (0, 0)


@pytest.mark.parametrize(("stamped", "reproduces"), [(0.49, True), (0.09, False)])
def test_in_sample_skill_needs_every_brier_to_reproduce(
    tmp_path: Path, stamped: float, reproduces: bool
) -> None:
    # Both cells forecast `granted` at 0.7. evt-a was granted (Brier 0.09);
    # evt-b is now denied (Brier 0.49). A grading of evt-b still stamped 0.09
    # was taken against a superseded outcome, so the figure is null rather
    # than pairing that Brier with a baseline read off the current one.
    _write_cell(
        tmp_path,
        _evaluation("alpha", event_id="evt-a", correct=1, brier_score=0.09),
        context=_band_context("high"),
        predicted_disposition=Disposition.granted,
        actual_disposition=Disposition.granted,
    )
    _write_cell(
        tmp_path,
        _evaluation("alpha", event_id="evt-b", correct=0, brier_score=stamped),
        context=_band_context("high"),
        predicted_disposition=Disposition.granted,
        actual_disposition=Disposition.denied,
    )
    (entry,) = _banded_board(tmp_path).entries
    forward = entry.forward
    assert forward is not None
    assert forward.in_sample_grant_rate == pytest.approx(0.5)
    if reproduces:
        assert forward.in_sample_skill_scored == 2
        assert forward.population_in_sample_skill_score == pytest.approx(1 - 0.58 / 0.5)
    else:
        assert forward.in_sample_skill_scored == 0
        assert forward.population_in_sample_skill_score is None


def test_in_sample_skill_never_moves_the_ranking() -> None:
    # `alpha` is the more accurate; `beta` is far ahead on in-sample skill. The
    # order is the accuracy order whatever the in-sample column reads. beta's
    # evt-b is deliberately a miss at Brier 0: the two columns are set
    # independently so that they point opposite ways.
    alpha = [
        (_evaluation("alpha", event_id="evt-a", correct=1, brier_score=0.5), 1),
        (_evaluation("alpha", event_id="evt-b", correct=1, brier_score=0.5), 0),
    ]
    beta = [
        (_evaluation("beta", event_id="evt-a", correct=1, brier_score=0.0), 1),
        (_evaluation("beta", event_id="evt-b", correct=0, brier_score=0.0), 0),
    ]
    cells = [_forward(ev) for ev, _ in (*alpha, *beta)]
    banded = build_leaderboard(cells, facts=_in_sample_facts([*alpha, *beta]))
    assert [e.predictor_id for e in banded.entries] == ["alpha", "beta"]
    skills = [
        e.forward.population_in_sample_skill_score if e.forward else None for e in banded.entries
    ]
    assert skills == [pytest.approx(-1.0), pytest.approx(1.0)]
    plain = build_leaderboard(cells)
    assert [(e.rank, e.predictor_id) for e in banded.entries] == [
        (e.rank, e.predictor_id) for e in plain.entries
    ]


def test_a_grading_stamped_against_a_superseded_outcome_leaves_the_floor_null(
    tmp_path: Path,
) -> None:
    # The grading says the `granted` call was right; the committed outcome now
    # reads `denied`. A floor off the current outcome beside an accuracy off
    # the old one is unpaired, so the floor and both lifts stay null.
    _write_cell(
        tmp_path,
        _evaluation("alpha", event_id="evt-a", correct=1),
        context=_band_context("high"),
        predicted_disposition=Disposition.granted,
        actual_disposition=Disposition.denied,
    )
    (entry,) = _banded_board(tmp_path).entries
    assert entry.forward is not None and entry.by_band is not None
    for block in (entry.forward, entry.by_band["sal-v1/high"]):
        assert block.accuracy == 1.0
        assert block.always_deny_accuracy is None
        assert block.accuracy_lift is None
        assert block.event_always_deny_accuracy is None
        assert block.event_accuracy_lift is None
        # The grant counts need only the facts, which are present.
        assert block.grants_realized == 0


def test_event_weighted_accuracy_counts_each_petition_once() -> None:
    # evt-a: three judges, all correct, outcome granted (always-deny misses).
    # evt-b: one judge, wrong, outcome denied (always-deny hits).
    deep = [_evaluation("alpha", event_id="evt-a", evaluator_id=f"eval-{i}") for i in "abc"]
    thin = _evaluation("alpha", event_id="evt-b", correct=0)
    facts = {
        **_cert_facts(*deep, always_deny_correct=0),
        **_cert_facts(thin, always_deny_correct=1),
    }
    board = build_leaderboard([_forward(ev) for ev in [*deep, thin]], facts=facts)
    forward = board.entries[0].forward
    assert forward is not None
    assert (forward.accuracy, forward.always_deny_accuracy) == (0.75, 0.25)
    assert forward.accuracy_lift == pytest.approx(0.5)
    assert forward.accuracy_events_scored == 2
    assert (forward.event_accuracy, forward.event_always_deny_accuracy) == (0.5, 0.5)
    assert forward.event_accuracy_lift == 0.0


def test_event_fields_are_null_where_one_events_gradings_disagree() -> None:
    agree = _evaluation("alpha", event_id="evt-a", correct=1)
    left = _evaluation("alpha", event_id="evt-b", correct=1)
    right = _evaluation("alpha", event_id="evt-b", evaluator_id="eval-b", correct=0)
    forward = (
        build_leaderboard(
            [_forward(agree), _forward(left), _forward(right)],
            facts=_cert_facts(agree, left, right, always_deny_correct=0),
        )
        .entries[0]
        .forward
    )
    assert forward is not None
    assert forward.accuracy_events_scored == 2
    assert forward.event_accuracy is None
    assert forward.event_always_deny_accuracy is None
    assert forward.event_accuracy_lift is None
    # The grading-weighted pair is unaffected.
    assert forward.always_deny_accuracy == 0.0


def test_paired_events_ignore_the_band_and_file_each_under_its_earliest_cell() -> None:
    both = [_evaluation(p, event_id="evt-both") for p in ("alpha", "beta")]
    alpha_only = _evaluation("alpha", event_id="evt-alpha")
    split_alpha = _evaluation("alpha", event_id="evt-split")
    split_beta = _evaluation("beta", event_id="evt-split")
    ungraded = [_evaluation(p, event_id="evt-null", correct=None) for p in ("alpha", "beta")]
    evals = [*both, alpha_only, split_alpha, split_beta, *ungraded]
    # beta's cell on the split event ran first, under a lower band: the event
    # still pairs, files under beta's band, and counts as a band mismatch.
    (beta_key,) = _cert_facts(split_beta)
    facts = {
        **_cert_facts(*both, alpha_only, split_alpha, *ungraded),
        beta_key: replace(
            _cert_facts(split_beta)[beta_key],
            band_key="sal-v1/low",
            clock=_CLOCK - timedelta(days=1),
        ),
    }
    board = build_leaderboard([_forward(ev) for ev in evals], facts=facts)
    assert board.paired is not None
    assert board.paired.predictors == ["alpha", "beta"]
    assert board.paired.events == 2
    assert board.paired.by_band == {"sal-v1/high": 1, "sal-v1/low": 1}
    assert board.paired.band_mismatches == 1
    # The ungraded event qualifies for neither; alpha's own event is its loss.
    assert {e.predictor_id: e.unpaired_events for e in board.paired.entries} == {
        "alpha": 1,
        "beta": 0,
    }
    paired_alpha = next(e for e in board.paired.entries if e.predictor_id == "alpha")
    assert paired_alpha.forward is not None and paired_alpha.forward.events_scored == 2
    cvsg = build_leaderboard(
        [_forward(ev, Stage.cert, Moment.cvsg) for ev in both], facts=_cert_facts(*both)
    )
    block = cvsg.stages[stage_moment_key(Stage.cert, Moment.cvsg)]
    assert block.paired is not None
    assert block.paired.by_band == {"sal-v1/high": 1}
    # A stage block pairs but never ranks.
    assert [e.rank for e in block.paired.entries] == [None, None]
    # Without facts there is no band filing, and the key is absent.
    plain = build_leaderboard([_forward(ev) for ev in both])
    assert plain.paired is not None
    assert "by_band" not in plain.model_dump(mode="json")["paired"]


def test_a_paired_event_needs_a_brier_as_well_as_an_accuracy() -> None:
    graded = _evaluation("alpha", event_id="evt-a", correct=1, brier_score=0.1)
    unscored = _evaluation("beta", event_id="evt-a", correct=1, brier_score=None)
    board = build_leaderboard([_forward(graded), _forward(unscored)])
    assert board.paired is not None
    # beta holds no qualifying cell, so it is outside the set and alpha pairs
    # with itself: its own qualifying events, ranked 1.
    assert board.paired.predictors == ["alpha"]
    assert [(e.predictor_id, e.rank, e.paired_events) for e in board.entries] == [
        ("alpha", 1, 1),
        ("beta", None, None),
    ]


def test_an_empty_paired_set_ranks_nobody() -> None:
    board = build_leaderboard(
        [
            _forward(_evaluation("alpha", event_id="evt-a")),
            _forward(_evaluation("beta", event_id="evt-b")),
        ]
    )
    assert board.paired is not None
    assert board.paired.events == 0
    assert [(e.predictor_id, e.rank) for e in board.entries] == [
        ("alpha", None),
        ("beta", None),
    ]
    assert board.predictors_ranked == 0
    assert all(engine.forward is None for engine in board.paired.entries)
    assert [e.unpaired_events for e in board.paired.entries] == [1, 1]


def test_cli_writes_the_banded_cut(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    _write_banded_ledger(data_root)
    out = tmp_path / "leaderboard.json"
    result = runner.invoke(
        app,
        ["leaderboard", "--out", str(out), "--all-versions"],
        env={"FEDCOURTS_DATA_ROOT": str(data_root)},
    )
    assert result.exit_code == 0, result.output
    payload = json.loads(out.read_text())
    (entry,) = payload["entries"]
    assert set(entry["by_band"]) == {"sal-v1/high", "sal-v1/low", NO_BAND_KEY}
    assert entry["by_band"]["sal-v1/low"]["accuracy_lift"] == pytest.approx(-0.5)
    assert payload["paired"]["by_band"] == {
        "sal-v1/high": 3,
        "sal-v1/low": 4,
        NO_BAND_KEY: 1,
    }


def test_a_pooled_entry_and_a_paired_engine_list_the_boundaries_inside_their_cells() -> None:
    """Cells on both sides of a boundary list it with each side's count; a
    boundary every cell sits after is outside the span and is not listed; a
    cell with no `pipeline_sha` sits on neither side and is counted beside."""
    names = [boundary.name for boundary in HARNESS_BOUNDARIES]
    early, late = names[0], names[-1]
    cells = [
        _evaluation("alpha", event_id=f"evt-{n}", evaluator_id=judge)
        for n in ("a", "b", "c")
        for judge in ("e1", "e2")
    ] + [_evaluation("beta", event_id="evt-a")]
    side_of: dict[str, BoundarySide | None] = {"evt-a": "before", "evt-b": "after", "evt-c": None}
    # The cells run either side of the early boundary, and all before the late one.
    clock_of = {"evt-a": _SEP_20, "evt-b": _SEP_20 + timedelta(days=5), "evt-c": _SEP_20}
    sides = {
        _evaluation_key(ev): CellSides(
            clock=clock_of[ev.event_id], sides={early: side_of[ev.event_id], late: "after"}
        )
        for ev in cells
    }
    board = build_leaderboard([_forward(ev) for ev in cells], boundaries=sides)
    alpha = next(e for e in board.entries if e.predictor_id == "alpha")
    # Cells, not gradings: two judges on each event count it once.
    assert [(b.boundary, b.before, b.after, b.unstamped) for b in alpha.boundaries] == [
        (early, 1, 1, 1)
    ]
    assert alpha.boundaries[0].scope == HARNESS_BOUNDARIES[0].reach
    beta = next(e for e in board.entries if e.predictor_id == "beta")
    assert beta.boundaries == []
    assert "boundaries" not in beta.model_dump(mode="json")
    # The paired figure lists over each engine's paired cells: only evt-a pairs.
    assert board.paired is not None
    assert all(engine.boundaries == [] for engine in board.paired.entries)


def _write_log(data_root: Path, ev: Evaluation, calls: Sequence[tuple[str, str]]) -> None:
    """A predict retrieval log in the ``p1`` run directory ``_write_cell`` writes."""
    write_json(
        CasePaths(data_root, "scotus", 123)
        .event(ev.event_id)
        .prediction_retrieval_log(ev.predictor_id, "p1"),
        RetrievalLog(
            case_id=ev.case_id,
            run_id="p1",
            role=UsageRole.predictor,
            actor_id=ev.predictor_id,
            engine=Engine.claude_code,
            calls=[RetrievalCall(tool=tool, query=query) for tool, query in calls],
        ),
    )


def test_each_cell_reads_its_self_provisioning_off_its_own_scored_log(tmp_path: Path) -> None:
    """A filing fetch reads `reached`; a fetch-tool row naming no address
    `target_blind`; a log with neither `none`; a missing or invalid log, or a
    grading with no scored prediction, `unlogged`. The log is the one in the
    scored run's directory, whatever run the prediction document names."""
    filing = "https://www.supremecourt.gov/DocketPDF/25/25-901/1/20251001_bio.pdf"
    queries: dict[str, list[tuple[str, str]] | None] = {
        "alpha": [("WebFetch", f"{filing}\nSummarize the opposition")],
        "beta": [("WebFetch", "Summarize the opposition")],
        "gamma": [("Bash", "ls record/documents")],
        "delta": None,
        "epsilon": None,
    }
    cells = []
    for pid, calls in queries.items():
        ev = _evaluation(pid)
        _write_cell(tmp_path, ev)
        if calls is not None:
            _write_log(tmp_path, ev, calls)
        cells.append(_forward(ev))
    event = CasePaths(tmp_path, "scotus", 123).event("evt-motion-stay")
    # An unreadable log is as unknown as a missing one.
    event.prediction_retrieval_log("epsilon", "p1").write_text("{not json", encoding="utf-8")
    # alpha's prediction document names a run other than the directory it sits
    # in: the log is still read from the scored run's directory.
    path = event.prediction("alpha", "p1")
    write_json(path, read_model(path, Prediction).model_copy(update={"run_id": "elsewhere"}))
    # A grading whose predictor wrote no prediction at all.
    orphan = _evaluation("zeta")
    _write(tmp_path, orphan)
    cells.append(_forward(orphan))
    readings = cell_provisioning(cells, tmp_path)
    assert {key[2]: reading for key, reading in readings.items()} == {
        "alpha": "reached",
        "beta": "target_blind",
        "gamma": "none",
        "delta": "unlogged",
        "epsilon": "unlogged",
        "zeta": "unlogged",
    }


def _provisioned(
    cells: Sequence[Evaluation], reading: dict[tuple[str, str], Provisioning | None]
) -> dict[Any, Provisioning]:
    """Every cell ``none`` but those ``reading`` names; a ``None`` there leaves it out."""
    out: dict[Any, Provisioning] = {}
    for ev in cells:
        value = reading.get((ev.predictor_id, ev.event_id), "none")
        if value is not None:
            out[_evaluation_key(ev)] = value
    return out


def _two_engine_cells() -> list[Evaluation]:
    """Two engines on events a, b and c, two judges each; only evt-a is called wrong."""
    return [
        _evaluation(pid, event_id=f"evt-{n}", evaluator_id=judge, correct=int(n != "a"))
        for pid in ("alpha", "beta")
        for n in ("a", "b", "c")
        for judge in ("e1", "e2")
    ]


def test_self_provisioning_is_counted_and_the_common_record_read_without_moving_a_rank() -> None:
    """Entries and paired engines count their cells by reading (cells, not
    gradings, forward only on an entry); the common-record reading keeps only
    the paired events every engine's log reads `none` on; ranks and paired
    figures are the ones the board carries without the reading."""
    cells = _two_engine_cells()
    retro = _evaluation("alpha", event_id="evt-r")
    provisioning = _provisioned(
        [*cells, retro],
        {
            ("alpha", "evt-a"): "reached",
            ("beta", "evt-c"): "target_blind",
            ("alpha", "evt-r"): "reached",
        },
    )
    strata = [*(_forward(ev) for ev in cells), _retro(retro)]
    plain = build_leaderboard(strata)
    board = build_leaderboard(strata, provisioning=provisioning)
    alpha = next(e for e in board.entries if e.predictor_id == "alpha")
    beta = next(e for e in board.entries if e.predictor_id == "beta")
    # The retrospective reach is not counted: the entry's count is its forward cells'.
    assert alpha.self_provisioning == SelfProvisioningCount(
        cells=3, reached=1, target_blind=0, unlogged=0
    )
    assert beta.self_provisioning == SelfProvisioningCount(
        cells=3, reached=0, target_blind=1, unlogged=0
    )
    assert board.paired is not None and plain.paired is not None
    common = board.paired.common_record
    assert common is not None
    # evt-a: alpha reached; evt-c: beta's fetch target is unknown. Only evt-b
    # is left, and both engines called it right.
    assert common.events == 1
    assert [
        (e.predictor_id, e.forward and (e.forward.evaluations, e.forward.accuracy))
        for e in common.entries
    ] == [("alpha", (2, 1.0)), ("beta", (2, 1.0))]
    # Descriptive only: the ranks and every paired figure are unchanged.
    assert [(e.predictor_id, e.rank, e.forward) for e in board.paired.entries] == [
        (e.predictor_id, e.rank, e.forward) for e in plain.paired.entries
    ]
    assert [(e.predictor_id, e.rank) for e in board.entries] == [
        (e.predictor_id, e.rank) for e in plain.entries
    ]
    # Unsupplied, nothing is listed.
    dumped = plain.model_dump(mode="json")
    assert "common_record" not in dumped["paired"]
    assert all("self_provisioning" not in e for e in dumped["entries"])


def test_an_unread_or_unmapped_cell_keeps_its_event_out_of_the_common_record() -> None:
    """`unlogged`, and a grading the reading does not cover at all, drop the
    event like a reach; with every event dropped the reading is empty."""
    cells = _two_engine_cells()
    partial = build_leaderboard(
        [_forward(ev) for ev in cells],
        provisioning=_provisioned(cells, {("alpha", "evt-a"): "unlogged", ("beta", "evt-c"): None}),
    )
    assert partial.paired is not None and partial.paired.common_record is not None
    assert partial.paired.common_record.events == 1
    beta = next(e for e in partial.entries if e.predictor_id == "beta")
    # A grading missing from the reading counts its cell unlogged.
    assert beta.self_provisioning == SelfProvisioningCount(
        cells=3, reached=0, target_blind=0, unlogged=1
    )
    empty = build_leaderboard(
        [_forward(ev) for ev in cells],
        provisioning=_provisioned(cells, {("alpha", f"evt-{n}"): "reached" for n in "abc"}),
    )
    assert empty.paired is not None and empty.paired.common_record is not None
    assert empty.paired.common_record.events == 0
    assert all(e.forward is None for e in empty.paired.common_record.entries)


def test_a_stage_block_carries_the_self_provisioning_reading() -> None:
    """A non-cert stage's entries and paired figure carry the reading too."""
    cells = [
        _evaluation(pid, event_id=f"evt-{n}", evaluator_id="e1")
        for pid in ("alpha", "beta")
        for n in ("a", "b")
    ]
    board = build_leaderboard(
        [_forward(ev, stage=Stage.interim) for ev in cells],
        provisioning=_provisioned(cells, {("alpha", "evt-a"): "reached"}),
    )
    (stage,) = board.stages.values()
    alpha = next(e for e in stage.entries if e.predictor_id == "alpha")
    assert alpha.self_provisioning == SelfProvisioningCount(
        cells=2, reached=1, target_blind=0, unlogged=0
    )
    assert stage.paired is not None and stage.paired.common_record is not None
    assert stage.paired.common_record.events == 1
    assert all(e.self_provisioning is not None for e in stage.paired.entries)


def test_a_replay_boundary_admits_replay_cells_of_its_predictors_alone() -> None:
    (replay,) = [b for b in HARNESS_BOUNDARIES if b.name == "replay-moment-cut"]
    assert replay.reach == "replay cells"
    assert boundary_admits(replay, "codex-baseline", "replay")
    assert not boundary_admits(replay, "codex-baseline", "forward")
    assert not boundary_admits(replay, "claude-baseline", "replay")
    scrub = HARNESS_BOUNDARIES[0]
    # A docket-scoped reach is printed as scope, never applied as a filter.
    assert scrub.reach == "self-represented dockets"
    assert boundary_admits(scrub, "claude-baseline", "forward")


def test_each_paired_engine_carries_its_figure_per_assigned_band() -> None:
    """The per-band reading: every engine's paired gradings filed under one band
    per event, so each band's figures are over the same events for every engine;
    an event with no facts files under `(none)`, so the filing sums to `events`."""
    one = [_evaluation(p, event_id="evt-1", correct=c) for p, c in (("alpha", 1), ("beta", 0))]
    two = [_evaluation(p, event_id="evt-2", correct=1) for p in ("alpha", "beta")]
    bare = [_evaluation(p, event_id="evt-3", correct=1) for p in ("alpha", "beta")]
    (beta_two,) = _cert_facts(two[1])
    facts = {
        **_cert_facts(*one),
        **_cert_facts(two[0], band="sal-v1/low"),
        # beta's cell on evt-2 froze another band but ran later: alpha's files it.
        beta_two: replace(_cert_facts(two[1])[beta_two], clock=_CLOCK + timedelta(days=1)),
    }
    board = build_leaderboard([_forward(ev) for ev in (*one, *two, *bare)], facts=facts)
    assert board.paired is not None
    assert board.paired.by_band == {NO_BAND_KEY: 1, "sal-v1/high": 1, "sal-v1/low": 1}
    assert sum(board.paired.by_band.values()) == board.paired.events
    assert board.paired.band_mismatches == 1
    for engine in board.paired.entries:
        assert set(engine.by_band) == {NO_BAND_KEY, "sal-v1/high", "sal-v1/low"}
        assert all(block.events_scored == 1 for block in engine.by_band.values())
    beta = next(e for e in board.paired.entries if e.predictor_id == "beta")
    assert beta.by_band["sal-v1/high"].accuracy == 0.0
    # beta's own entry files its evt-2 cell under its own frozen band.
    beta_entry = next(e for e in board.entries if e.predictor_id == "beta")
    assert beta_entry.by_band is not None and "sal-v1/low" not in beta_entry.by_band
    # Without facts — a non-cert block — there is no filing at all.
    plain = build_leaderboard([_forward(ev) for ev in one])
    assert plain.paired is not None
    assert plain.paired.by_band == {} and plain.paired.entries[0].by_band == {}


#: An instant just before the earliest registered boundary (2026-09-21T18:01:19Z).
_SEP_20 = datetime(2026, 9, 20, tzinfo=UTC)


def test_a_boundary_with_only_unstamped_cells_is_still_listed() -> None:
    name = HARNESS_BOUNDARIES[0].name
    cells = [_evaluation("alpha", event_id=f"evt-{n}") for n in ("a", "b")]
    sides = {
        _evaluation_key(cells[0]): CellSides(
            clock=_SEP_20 + timedelta(days=2), sides={name: "after"}
        ),
        _evaluation_key(cells[1]): CellSides(clock=_SEP_20, sides={name: None}),
    }
    board = build_leaderboard([_forward(ev) for ev in cells], boundaries=sides)
    (entry,) = board.entries
    assert [(b.boundary, b.before, b.after, b.unstamped) for b in entry.boundaries] == [
        (name, 0, 1, 1)
    ]


def test_a_pooled_entry_is_the_cell_weighted_figure_over_both_windows() -> None:
    """Pooling computes over the pooled cells, never an average of window figures:
    accuracy and Brier weight every cell once, skill is a ratio of pooled sums."""
    early = CountingWindow(
        label="proc-a", digest="sha256:" + "a" * 64, opens=datetime(2026, 1, 1, tzinfo=UTC)
    )
    late = CountingWindow(
        label="proc-b", digest="sha256:" + "b" * 64, opens=datetime(2026, 4, 1, tzinfo=UTC)
    )
    graded = [
        (early, 1, 0.1, 0.25),
        (early, 1, 0.2, 0.25),
        (early, 0, 0.6, 0.30),
        (late, 0, 0.9, 0.20),
    ]
    evals = [
        _evaluation("alpha", event_id=f"evt-{n}", correct=correct, brier_score=brier)
        for n, (_w, correct, brier, _b) in enumerate(graded)
    ]
    windows = {_evaluation_key(ev): w for ev, (w, *_rest) in zip(evals, graded, strict=True)}
    skills = {
        _evaluation_key(ev): CellSkill(brier=brier, prior_term_baseline=baseline)
        for ev, (_w, _c, brier, baseline) in zip(evals, graded, strict=True)
    }
    board = build_leaderboard([_forward(ev) for ev in evals], skills=skills, cell_windows=windows)
    (entry,) = board.entries
    assert entry.forward is not None
    assert entry.forward.accuracy == pytest.approx(2 / 4)
    assert entry.forward.mean_brier_score == pytest.approx(1.8 / 4)
    assert entry.forward.population_brier_skill_score == pytest.approx(1 - 1.8 / 1.0)
    assert [(w.process_window, w.n) for w in entry.windows] == [("proc-a", 3), ("proc-b", 1)]
    cut = {e.process_window: e.forward for e in board.by_protocol}
    assert cut["proc-a"] is not None and cut["proc-a"].accuracy == pytest.approx(2 / 3)
    assert cut["proc-b"] is not None and cut["proc-b"].accuracy == 0.0
    # Not the mean of the two windows' figures (1/3), which would weight a
    # one-cell window like a three-cell one.
    assert entry.forward.accuracy != pytest.approx((2 / 3 + 0.0) / 2)


def test_an_unstamped_entry_lists_only_the_boundaries_inside_its_span() -> None:
    """Unstamped cells sit on neither side, but a boundary outside the cells'
    span still cuts nothing: only the one their harness clocks straddle is listed."""
    first, last = HARNESS_BOUNDARIES[0].name, HARNESS_BOUNDARIES[-1].name
    cells = [_evaluation("alpha", event_id=f"evt-{n}") for n in ("a", "b")]
    sides = {
        _evaluation_key(ev): CellSides(clock=clock, sides={first: None, last: None})
        for ev, clock in zip(cells, (_SEP_20, _SEP_20 + timedelta(days=5)), strict=True)
    }
    (entry,) = build_leaderboard([_forward(ev) for ev in cells], boundaries=sides).entries
    assert [(b.boundary, b.before, b.after, b.unstamped) for b in entry.boundaries] == [
        (first, 0, 0, 2)
    ]


# Two blessed claude-judge digests and their labels, from the registry.
_V8_JUDGE = "sha256:fbc0e9c364d846c5701fed0d34727d4ea7c0f002ee9337fe98f791fbb0479d13"
_V9_JUDGE = "sha256:167b7d71693168778880bf001df7e3a46c6d61d57061d8e66ecf6801d88ebd12"
_V8_PEER = "sha256:9670e1c147a723e68534d88ec494cb2c7b7463dcf18dbadecadf3108f08383b1"
# Every label that blessed the newer judge digest, proc-v9 and each label since
# that carried it forward, in the string order the readings list them. A panel
# reading pairing it with a proc-v8 digest names the union.
_V9_JUDGE_LABELS = sorted(process_version.EVALUATE_BLESSING_LABELS[_V9_JUDGE])
_V8_V9_PANEL_LABELS = sorted({"proc-v8", *_V9_JUDGE_LABELS})


def _judge_stamp(digest: str, label: str = "proc-v9") -> ProcessVersion:
    return ProcessVersion(label=label, digest=digest, stamped_at=datetime(2026, 1, 1, tzinfo=UTC))


def test_mean_reasoning_quality_is_read_per_judge_rubric() -> None:
    """The pooled mean spans every rubric; each (evaluator, digest) reading is
    the mean over that rubric's own grades, named by the label that blessed its
    digest (not the stamp's), and a digest no label blessed is named nothing."""
    cells = [
        _forward(
            _evaluation(
                "alpha",
                event_id="evt-a",
                evaluator_id="judge",
                reasoning_quality=0.4,
                # Stamped under a later label; the digest's blessing names it.
                process_version=_judge_stamp(_V8_JUDGE, "proc-v9"),
            )
        ),
        _forward(
            _evaluation(
                "alpha",
                event_id="evt-b",
                evaluator_id="judge",
                reasoning_quality=0.8,
                process_version=_judge_stamp(_V9_JUDGE),
            )
        ),
        _forward(
            _evaluation(
                "alpha",
                event_id="evt-c",
                evaluator_id="judge",
                reasoning_quality=1.0,
                process_version=_judge_stamp(_V9_JUDGE),
            )
        ),
        _forward(
            _evaluation(
                "alpha",
                event_id="evt-a",
                evaluator_id="other",
                reasoning_quality=0.6,
                process_version=_judge_stamp("sha256:never-blessed"),
            )
        ),
    ]
    stratum = build_leaderboard(cells).entries[0].forward
    assert stratum is not None
    assert stratum.mean_reasoning_quality == pytest.approx(0.7)
    readings = [
        (r.evaluator_id, r.digest, r.labels, r.n, r.mean_reasoning_quality)
        for r in stratum.reasoning_quality_rubrics
    ]
    assert readings == [
        ("judge", _V9_JUDGE, _V9_JUDGE_LABELS, 2, pytest.approx(0.9)),
        ("judge", _V8_JUDGE, ["proc-v8"], 1, 0.4),
        ("other", "sha256:never-blessed", [], 1, 0.6),
    ]


def test_an_ungraded_stratum_omits_its_rubric_readings() -> None:
    stratum = build_leaderboard([_forward(_evaluation("alpha", reasoning_quality=None))])
    forward = stratum.entries[0].forward
    assert forward is not None and forward.reasoning_quality_rubrics == []
    assert "reasoning_quality_rubrics" not in forward.model_dump(mode="json")


def test_signature_readings_read_maximal_panels_and_set_mixed_points_aside() -> None:
    """A case part of a panel read joins the panel it was read under; a point
    holding one judge under two digests joins no reading; a point read only
    under a digest two panels share sits in both."""
    old_a, shared_b, new_a = ("a", _V8_JUDGE), ("b", _V8_PEER), ("a", _V9_JUDGE)
    points = [
        ((0.1, 0.2), "c1", [old_a, shared_b]),
        ((0.2, 0.3), "c2", [old_a, shared_b]),
        ((0.3, 0.1), "c3", [old_a]),
        ((0.4, 0.5), "c4", [new_a, shared_b]),
        ((0.5, 0.6), "c5", [new_a, shared_b]),
        ((0.6, 0.4), "c6", [shared_b]),
        ((0.9, 0.9), "c7", [old_a, new_a]),
    ]
    readings, mixed = signature_readings(points)
    assert mixed == 1
    shaped = [
        (
            [(r.evaluator_id, r.digest, r.n) for r in reading.signature],
            reading.labels,
            reading.cases,
        )
        for reading in readings
    ]
    assert shaped == [
        ([("a", _V9_JUDGE, 2), ("b", _V8_PEER, 3)], _V8_V9_PANEL_LABELS, 3),
        ([("a", _V8_JUDGE, 3), ("b", _V8_PEER, 3)], ["proc-v8"], 4),
    ]
    assert readings[1].rank_agreement == kendall_tau_b(
        [(0.1, 0.2), (0.2, 0.3), (0.3, 0.1), (0.6, 0.4)]
    )


def _write_stamped_read(
    data_root: Path,
    case: int,
    evaluator_id: str,
    digest: str,
    score: float,
    *,
    own: float,
    event_id: str = "evt-petition-disposition",
) -> None:
    """One stamped big-case read on ``case``'s ``event_id``, with the cell it grades."""
    event = CasePaths(data_root, "scotus", case).event(event_id)
    write_json(
        event.prediction("p", "p1"),
        Prediction(
            case_id=f"scotus/{case}",
            event_id=event_id,
            predictor_id="p",
            engine=Engine.claude_code,
            run_id="p1",
            created_at=datetime(2026, 6, 20, tzinfo=UTC),
            input_snapshot="corpus",
            granted=1,
            probability=0.7,
            predicted_disposition=Disposition.granted,
            big_case_score=own,
        ),
    )
    write_json(
        event.evaluation(evaluator_id, "p", "r1"),
        Evaluation(
            case_id=f"scotus/{case}",
            event_id=event_id,
            predictor_id="p",
            evaluator_id=evaluator_id,
            engine=Engine.claude_code,
            run_id="r1",
            created_at=datetime(2026, 6, 24, tzinfo=UTC),
            correct=1,
            big_case=BigCaseAssessment(evaluator_score=score),
            process_version=_judge_stamp(digest),
        ),
    )


def test_a_digest_move_splits_the_panel_readings_and_sets_a_straddling_case_aside(
    tmp_path: Path,
) -> None:
    """A judge on digest A for some cases and B for others gives two readings; a
    case it read at two moments under both is mixed, outside every reading yet
    still in the pooled count — and the same straddle makes the peer's
    leave-one-out point on that case mixed too."""
    data_root = tmp_path / "data"
    for case, (own, a, b) in enumerate([(0.1, 0.2, 0.3), (0.5, 0.4, 0.5), (0.9, 0.8, 0.7)], 1):
        _write_stamped_read(data_root, case, "judge", _V8_JUDGE, a, own=own)
        _write_stamped_read(data_root, case, "peer", _V8_PEER, b, own=own)
    for case, (own, a, b) in enumerate([(0.2, 0.1, 0.2), (0.6, 0.7, 0.6)], 4):
        _write_stamped_read(data_root, case, "judge", _V9_JUDGE, a, own=own)
        _write_stamped_read(data_root, case, "peer", _V8_PEER, b, own=own)
    # Case 6: the judge read its first moment under A and its second under B.
    _write_stamped_read(data_root, 6, "judge", _V8_JUDGE, 0.5, own=0.5)
    _write_stamped_read(data_root, 6, "peer", _V8_PEER, 0.5, own=0.5)
    _write_stamped_read(
        data_root, 6, "judge", _V9_JUDGE, 0.6, own=0.5, event_id="evt-brief-judgment"
    )

    board = _by_predictor(big_case_agreement(data_root, frozen_only=False))["p"]
    assert board.cases == 6
    assert board.mixed_signature_points == 1
    assert [
        ([r.digest for r in reading.signature], reading.labels, reading.cases)
        for reading in board.by_signature
    ] == [
        ([_V9_JUDGE, _V8_PEER], _V8_V9_PANEL_LABELS, 2),
        ([_V8_JUDGE, _V8_PEER], ["proc-v8"], 3),
    ]
    agreement = evaluator_agreement(data_root, frozen_only=False)
    assert agreement["peer"].events == 6
    assert agreement["peer"].mixed_signature_points == 1
    assert sorted(r.cases for r in agreement["peer"].by_signature) == [2, 3]


def test_the_panel_figures_carry_their_signature_readings(tmp_path: Path) -> None:
    """Every read on one rubric per judge: one reading, equal to the pooled figure."""
    data_root = tmp_path / "data"
    for case, own, reads in [(1, 0.1, [0.2, 0.3]), (2, 0.5, [0.4, 0.6]), (3, 0.9, [0.8, 0.7])]:
        _write_big_case_cell(data_root, "p", f"scotus/{case}", pred_score=own, eval_scores=reads)
    board = _by_predictor(big_case_agreement(data_root, frozen_only=False))["p"]
    (reading,) = board.by_signature
    assert reading.rank_agreement == board.rank_agreement
    assert reading.cases == board.cases == 3
    assert [(r.evaluator_id, r.digest, r.n) for r in reading.signature] == [
        ("eval-0", None, 3),
        ("eval-1", None, 3),
    ]
    assert reading.labels == []
    assert board.mixed_signature_points == 0
    assert "mixed_signature_points" not in board.model_dump(mode="json")
    agreement = evaluator_agreement(data_root, frozen_only=False)
    (first,) = agreement["eval-0"].by_signature
    assert first.cases == agreement["eval-0"].events == 3
    assert first.rank_agreement == agreement["eval-0"].rank_agreement


def _link_context(links: list[str] | None) -> PredictionContext:
    return _band_context("high").model_copy(update={"vide_links": links})


def test_by_link_files_each_cell_by_its_frozen_links_and_sums_to_forward(
    tmp_path: Path,
) -> None:
    for event_id, links in (
        ("evt-a", ["24-99"]),
        ("evt-b", []),
        ("evt-c", []),
        ("evt-d", None),
    ):
        _write_cell(tmp_path, _evaluation("alpha", event_id=event_id), context=_link_context(links))
    (entry,) = _banded_board(tmp_path).entries
    assert entry.forward is not None and entry.by_link is not None
    assert {key: block.evaluations for key, block in entry.by_link.items()} == {
        LINKED_KEY: 1,
        UNLINKED_KEY: 2,
        NO_LINK_KEY: 1,
    }
    assert sum(block.evaluations for block in entry.by_link.values()) == (entry.forward.evaluations)


def test_by_link_never_moves_the_ranking(tmp_path: Path) -> None:
    def board(alpha_links: list[str], beta_links: list[str]) -> Leaderboard:
        for event_id in ("evt-a", "evt-b"):
            _write_cell(
                tmp_path,
                _evaluation("alpha", event_id=event_id),
                context=_link_context(alpha_links),
            )
            _write_cell(
                tmp_path,
                _evaluation("beta", event_id=event_id, correct=0),
                context=_link_context(beta_links),
            )
        return _banded_board(tmp_path)

    first, second = board(["24-9"], []), board([], ["24-9"])
    assert [e.predictor_id for e in first.entries] == [e.predictor_id for e in second.entries]
    for a, b in zip(first.entries, second.entries, strict=True):
        assert a.by_link is not None and b.by_link is not None
        assert set(a.by_link) != set(b.by_link)
        assert a.model_copy(update={"by_link": None}) == b.model_copy(update={"by_link": None})


def test_a_board_without_facts_carries_no_by_link() -> None:
    ev = _evaluation("alpha", event_id="evt-a")
    (entry,) = build_leaderboard([_forward(ev)]).entries
    assert entry.by_link is None
    assert "by_link" not in entry.model_dump(mode="json")


def _calibration_facts(
    graded: Sequence[tuple[Evaluation, float, int]],
) -> dict[Any, CellFacts]:
    return {
        _evaluation_key(ev): CellFacts(
            clock=_CLOCK,
            band_key="sal-v1/high",
            always_deny_correct=1 - target,
            recomputed_correct=ev.correct or 0,
            grant_family=bool(target),
            granted=target,
            brier_reproduces=True,
            probability=probability,
        )
        for ev, probability, target in graded
    }


def _calibration_block(graded: Sequence[tuple[Evaluation, float, int]]) -> LeaderboardStratum:
    board = build_leaderboard(
        [_forward(ev) for ev, _, _ in graded], facts=_calibration_facts(graded)
    )
    forward = board.entries[0].forward
    assert forward is not None
    return forward


def test_reliability_bins_close_below_and_the_top_bin_closes_at_one() -> None:
    edges = RELIABILITY_BIN_EDGES
    assert edges[0] == 0.0 and edges[-1] == 1.0
    assert list(edges) == sorted(set(edges))
    assert reliability_bin_index(0.0) == 0
    assert reliability_bin_index(0.0499) == 0
    assert reliability_bin_index(0.05) == 1
    assert reliability_bin_index(0.75) == len(edges) - 2
    assert reliability_bin_index(1.0) == len(edges) - 2


def test_grants_forecast_sums_the_predictors_own_probabilities_once_per_event() -> None:
    # evt-a is graded by two judges and must enter once: 0.6 + 0.02 + 0.3, not
    # 1.52. Two of the three events granted.
    graded = [
        (_evaluation("alpha", event_id="evt-a", evaluator_id="eval-a"), 0.6, 1),
        (_evaluation("alpha", event_id="evt-a", evaluator_id="eval-b"), 0.6, 1),
        (_evaluation("alpha", event_id="evt-b"), 0.02, 0),
        (_evaluation("alpha", event_id="evt-c"), 0.3, 1),
    ]
    block = _calibration_block(graded)
    assert block.grants_forecast == pytest.approx(0.92)
    assert block.grants_forecast_scored == 3
    assert block.grants_forecast_realized == 2
    assert block.grants_forecast_scored == block.in_sample_events_scored


def test_grants_forecast_takes_two_runs_of_one_event_at_their_mean() -> None:
    graded = [
        (_evaluation("alpha", event_id="evt-a", evaluator_id="eval-a"), 0.2, 0),
        (_evaluation("alpha", event_id="evt-a", evaluator_id="eval-b"), 0.4, 0),
    ]
    block = _calibration_block(graded)
    assert block.grants_forecast == pytest.approx(0.3)
    assert [b.events for b in block.reliability_bins] == [0, 0, 0, 1, 0, 0]


def test_every_reliability_bin_is_listed_and_a_thin_bin_carries_counts_only() -> None:
    # Twelve events at 0.02 (none granted) fill the first bin past the minimum;
    # two at 0.8 (both granted) leave the top bin under it.
    low = [(_evaluation("alpha", event_id=f"evt-low-{i}"), 0.02, 0) for i in range(12)]
    high = [(_evaluation("alpha", event_id=f"evt-high-{i}"), 0.8, 1) for i in range(2)]
    block = _calibration_block([*low, *high])
    bins = block.reliability_bins
    assert [(b.lower, b.upper) for b in bins] == list(itertools.pairwise(RELIABILITY_BIN_EDGES))
    assert [b.events for b in bins] == [12, 0, 0, 0, 0, 2]
    assert sum(b.events for b in bins) == block.grants_forecast_scored
    assert sum(b.grants for b in bins) == block.grants_forecast_realized
    assert bins[0].mean_probability == pytest.approx(0.02)
    assert bins[0].observed_granted_rate == 0.0
    assert (bins[-1].events, bins[-1].grants) == (2, 2)
    assert bins[-1].mean_probability is None
    assert bins[-1].observed_granted_rate is None
    assert MIN_EVENTS_FOR_RELIABILITY == 10


def test_the_murphy_terms_read_the_registered_bins() -> None:
    # 12 events at 0.02, none granted; 2 at 0.8, both granted. Base rate 2/14.
    # Reliability = (12 * 0.02^2 + 2 * 0.2^2) / 14; resolution =
    # (12 * (0 - 1/7)^2 + 2 * (1 - 1/7)^2) / 14.
    low = [(_evaluation("alpha", event_id=f"evt-low-{i}"), 0.02, 0) for i in range(12)]
    high = [(_evaluation("alpha", event_id=f"evt-high-{i}"), 0.8, 1) for i in range(2)]
    block = _calibration_block([*low, *high])
    assert block.forecast_reliability == pytest.approx((12 * 0.0004 + 2 * 0.04) / 14)
    assert block.forecast_resolution == pytest.approx((12 * (1 / 7) ** 2 + 2 * (6 / 7) ** 2) / 14)


def test_the_murphy_terms_are_null_on_a_block_under_the_minimum() -> None:
    graded = [(_evaluation("alpha", event_id=f"evt-{i}"), 0.1, 0) for i in range(9)]
    block = _calibration_block(graded)
    assert block.grants_forecast == pytest.approx(0.9)
    assert block.forecast_reliability is None
    assert block.forecast_resolution is None


def test_calibration_fields_need_cert_facts_and_a_brier() -> None:
    scored = _evaluation("alpha", event_id="evt-a")
    unscored = _evaluation("alpha", event_id="evt-b", brier_score=None)
    uncovered = _evaluation("alpha", event_id="evt-c")
    facts = _calibration_facts([(scored, 0.4, 1), (unscored, 0.9, 0)])
    cells = [_forward(ev) for ev in (scored, unscored, uncovered)]
    forward = build_leaderboard(cells, facts=facts).entries[0].forward
    assert forward is not None
    assert forward.grants_forecast == pytest.approx(0.4)
    assert forward.grants_forecast_scored == 1
    plain = build_leaderboard(cells).entries[0].forward
    assert plain is not None
    assert plain.grants_forecast is None
    assert plain.grants_forecast_scored is None
    assert plain.reliability_bins == []
    # A block with no forecast count serializes as it did without the fields.
    dumped = plain.model_dump(mode="json")
    assert "grants_forecast" not in dumped
    assert "forecast_reliability" not in dumped
    assert "reliability_bins" not in dumped
    assert "reliability_bins" in forward.model_dump(mode="json")


def test_calibration_reads_the_scored_predictions_probability_off_cell_facts(
    tmp_path: Path,
) -> None:
    ev = _evaluation("alpha", event_id="evt-a")
    _write_cell(tmp_path, ev, context=_band_context("high"))
    event = CasePaths(tmp_path, "scotus", 123).event("evt-a")
    scored = read_model(event.prediction("alpha", "p1"), Prediction)
    run = stratify(tmp_path, frozen_only=False)
    (fact,) = cell_facts(run.cells, tmp_path).values()
    assert fact.probability == scored.probability


def _engine_cells(
    forecasts: Mapping[str, Sequence[float]], targets: Sequence[int]
) -> tuple[list[Cell], dict[Any, CellFacts]]:
    """One forward cert cell per (engine, event), with each engine's own probability."""
    graded = [
        (_evaluation(pid, event_id=f"evt-{index}"), probability, targets[index])
        for pid, probabilities in forecasts.items()
        for index, probability in enumerate(probabilities)
    ]
    return [_forward(ev) for ev, _, _ in graded], _calibration_facts(graded)


def test_the_engine_mean_scores_the_mean_forecast_per_event_beside_each_engine() -> None:
    # Two events, the first granted. Means are 0.6 and 0.2: Brier (0.16 + 0.04) / 2.
    cells, facts = _engine_cells({"alpha": [0.8, 0.1], "beta": [0.4, 0.3]}, [1, 0])
    paired = build_leaderboard(cells, facts=facts).paired
    assert paired is not None and paired.engine_mean is not None
    mean = paired.engine_mean
    assert (mean.events, mean.grants) == (2, 1)
    assert mean.grants_forecast == pytest.approx(0.8)
    assert mean.brier == pytest.approx(0.1)
    assert mean.engine_brier == {
        "alpha": pytest.approx((0.04 + 0.01) / 2),
        "beta": pytest.approx((0.36 + 0.09) / 2),
    }
    # It can beat the best engine; it can never be worse than the engines' average.
    assert mean.brier <= sum(mean.engine_brier.values()) / 2


def _line_cells(
    rows: Sequence[tuple[str, str, float, int, float | None, str | None, timedelta]],
    *,
    fallback: Collection[str] = (),
    disagree: Collection[str] = (),
) -> tuple[list[Cell], dict[Any, CellFacts]]:
    """Forward cert cells for the amicus line: (engine, event, probability, target,
    stamped line rate, frozen arm, clock offset), each with a 10% risk-set band rate."""
    cells: list[Cell] = []
    facts: dict[Any, CellFacts] = {}
    for pid, event, probability, target, rate, arm, offset in rows:
        ev = _evaluation(
            pid,
            event_id=event,
            amicus_line_rate=rate,
            segment_base_rate=0.1,
            base_rate_basis="risk_set",
        )
        cells.append(_forward(ev))
        facts[_evaluation_key(ev)] = CellFacts(
            clock=_CLOCK + offset,
            band_key="sal-v1/high",
            always_deny_correct=1 - target,
            recomputed_correct=ev.correct or 0,
            grant_family=bool(target),
            granted=target,
            brier_reproduces=True,
            probability=probability,
            amicus_arm=arm,
            amicus_fallback=event in fallback,
            amicus_rate_agrees=event not in disagree,
        )
    return cells, facts


_NOW = timedelta(0)
_LATER = timedelta(hours=1)


def test_the_amicus_line_scores_each_events_earliest_cell_beside_band_and_engines() -> None:
    # evt-0 granted: beta ran first, with a brief on the docket (`some`, 0.4);
    # alpha ran later in the same arm. evt-1 denied, both `none` (0.02).
    cells, facts = _line_cells(
        [
            ("alpha", "evt-0", 0.8, 1, 0.5, "some", _LATER),
            ("beta", "evt-0", 0.4, 1, 0.4, "some", _NOW),
            ("alpha", "evt-1", 0.1, 0, 0.02, "none", _NOW),
            ("beta", "evt-1", 0.3, 0, 0.02, "none", _LATER),
        ]
    )
    paired = build_leaderboard(cells, facts=facts).paired
    assert paired is not None and paired.amicus_line is not None
    line = paired.amicus_line
    assert line.rule == AMICUS_LINE_RULE
    assert (line.events, line.left_out, line.grants) == (2, 0, 1)
    assert line.grants_forecast == pytest.approx(0.42)
    assert line.brier == pytest.approx((0.6**2 + 0.02**2) / 2)
    assert line.band_brier == pytest.approx((0.9**2 + 0.1**2) / 2)
    assert line.engine_brier == {
        "alpha": pytest.approx((0.04 + 0.01) / 2),
        "beta": pytest.approx((0.36 + 0.09) / 2),
    }
    assert line.by_arm == {"none": 1, "some": 1}
    assert (line.fallback_events, line.arm_mismatches) == (0, 0)
    assert "amicus_line" in paired.model_dump(mode="json")


def test_the_amicus_line_counts_fallbacks_and_arm_mismatches() -> None:
    cells, facts = _line_cells(
        [
            ("alpha", "evt-0", 0.8, 1, 0.1, "none", _NOW),
            ("beta", "evt-0", 0.4, 1, 0.4, "some", _LATER),
        ],
        fallback={"evt-0"},
    )
    paired = build_leaderboard(cells, facts=facts).paired
    assert paired is not None and paired.amicus_line is not None
    line = paired.amicus_line
    # The earliest cell's arm and rate stand for the event.
    assert line.by_arm == {"none": 1}
    assert line.grants_forecast == pytest.approx(0.1)
    assert (line.fallback_events, line.arm_mismatches) == (1, 1)


def test_the_amicus_line_leaves_out_an_event_a_cell_carries_no_stamped_rate_on() -> None:
    cells, facts = _line_cells(
        [
            ("alpha", "evt-0", 0.8, 1, 0.4, "some", _NOW),
            ("beta", "evt-0", 0.4, 1, 0.4, "some", _LATER),
            # beta's cell on evt-1 froze a line the stamp did not verify.
            ("alpha", "evt-1", 0.1, 0, 0.02, "none", _NOW),
            ("beta", "evt-1", 0.3, 0, None, "none", _LATER),
        ]
    )
    paired = build_leaderboard(cells, facts=facts).paired
    assert paired is not None and paired.amicus_line is not None
    assert (paired.events, paired.amicus_line.events, paired.amicus_line.left_out) == (2, 1, 1)


def test_the_amicus_line_leaves_out_a_rate_the_committed_prediction_did_not_freeze() -> None:
    cells, facts = _line_cells(
        [
            ("alpha", "evt-0", 0.8, 1, 0.4, "some", _NOW),
            ("beta", "evt-0", 0.4, 1, 0.4, "some", _LATER),
            ("alpha", "evt-1", 0.1, 0, 0.02, "none", _NOW),
            ("beta", "evt-1", 0.3, 0, 0.02, "none", _LATER),
        ],
        disagree={"evt-1"},
    )
    paired = build_leaderboard(cells, facts=facts).paired
    assert paired is not None and paired.amicus_line is not None
    assert (paired.amicus_line.events, paired.amicus_line.left_out) == (1, 1)


def test_no_amicus_line_while_no_event_carries_one() -> None:
    cells, facts = _engine_cells({"alpha": [0.8, 0.1], "beta": [0.4, 0.3]}, [1, 0])
    paired = build_leaderboard(cells, facts=facts).paired
    assert paired is not None and paired.amicus_line is None
    assert "amicus_line" not in paired.model_dump(mode="json")


def test_the_engine_mean_takes_each_engine_once_however_deep_its_panel() -> None:
    # alpha is graded by two judges on the one event; its forecast still weighs
    # one half of the mean, not two thirds.
    graded = [
        (_evaluation("alpha", event_id="evt-0", evaluator_id="eval-a"), 0.9, 1),
        (_evaluation("alpha", event_id="evt-0", evaluator_id="eval-b"), 0.9, 1),
        (_evaluation("beta", event_id="evt-0"), 0.3, 1),
    ]
    board = build_leaderboard(
        [_forward(ev) for ev, _, _ in graded], facts=_calibration_facts(graded)
    )
    assert board.paired is not None and board.paired.engine_mean is not None
    assert board.paired.engine_mean.grants_forecast == pytest.approx(0.6)


def test_the_engine_mean_leaves_out_an_event_an_engine_has_no_facts_on() -> None:
    graded = [
        (_evaluation("alpha", event_id="evt-0"), 0.8, 1),
        (_evaluation("alpha", event_id="evt-1"), 0.1, 0),
        (_evaluation("beta", event_id="evt-0"), 0.4, 1),
        (_evaluation("beta", event_id="evt-1"), 0.3, 0),
    ]
    paired = build_leaderboard(
        [_forward(ev) for ev, _, _ in graded], facts=_calibration_facts(graded[:3])
    ).paired
    assert paired is not None and paired.engine_mean is not None
    assert paired.events == 2
    assert paired.engine_mean.events == 1


def test_the_engine_mean_drops_an_event_one_grading_has_no_facts_on() -> None:
    # alpha's second judge graded a cell the facts do not cover: the event is
    # left out rather than read off half of alpha's gradings.
    graded = [
        (_evaluation("alpha", event_id="evt-0", evaluator_id="eval-a"), 0.9, 1),
        (_evaluation("beta", event_id="evt-0"), 0.3, 1),
        (_evaluation("alpha", event_id="evt-1"), 0.2, 0),
        (_evaluation("beta", event_id="evt-1"), 0.1, 0),
    ]
    uncovered = _evaluation("alpha", event_id="evt-0", evaluator_id="eval-b")
    paired = build_leaderboard(
        [*(_forward(ev) for ev, _, _ in graded), _forward(uncovered)],
        facts=_calibration_facts(graded),
    ).paired
    assert paired is not None and paired.engine_mean is not None
    assert (paired.events, paired.engine_mean.events) == (2, 1)
    assert paired.engine_mean.grants_forecast == pytest.approx(0.15)


def test_the_engine_mean_needs_two_engines_and_facts() -> None:
    solo_cells, solo_facts = _engine_cells({"alpha": [0.8, 0.1]}, [1, 0])
    solo = build_leaderboard(solo_cells, facts=solo_facts).paired
    assert solo is not None and solo.engine_mean is None
    cells, _ = _engine_cells({"alpha": [0.8], "beta": [0.4]}, [1])
    bare = build_leaderboard(cells).paired
    assert bare is not None and bare.engine_mean is None
    assert "engine_mean" not in bare.model_dump(mode="json")


def _merits_forecast(
    ev: Evaluation,
    probability: float,
    disturbed: int,
    predicted: Mapping[str, VoteValue],
    actual: Mapping[str, VoteValue] | None,
) -> MeritsForecast:
    """A merits cell's scored prediction and outcome, with a complete vote record or none."""
    record: dict[str, Any] = {}
    if actual is not None:
        record = {
            "votes": [JusticeVote(justice=name, vote=vote) for name, vote in actual.items()],
            "vote_provenance": VoteProvenance(
                source="supremecourt-opinions",
                participating=sum(vote != VoteValue.recused for vote in actual.values()),
                complete=True,
            ),
        }
    return MeritsForecast(
        prediction=Prediction(
            case_id=ev.case_id,
            event_id=ev.event_id,
            predictor_id=ev.predictor_id,
            engine=Engine.claude_code,
            run_id="p1",
            created_at=datetime(2026, 6, 20, tzinfo=UTC),
            input_snapshot="corpus",
            granted=1,
            probability=probability,
            predicted_disposition=Disposition.other,
            judgment=Judgment.reversed,
            votes=[JusticeVote(justice=name, vote=vote) for name, vote in predicted.items()],
        ),
        outcome=Outcome(
            case_id=ev.case_id,
            event_id=ev.event_id,
            resolved_at=date(2026, 6, 23),
            actual_disposition=Disposition.other,
            actual_granted=disturbed,
            judgment=Judgment.reversed,
            **record,
        ),
    )


_MAJ, _DIS = VoteValue.majority, VoteValue.dissent


def test_the_engine_mean_reads_a_merits_block_off_the_scored_predictions() -> None:
    """P(disturbed) averaged per event against the disturbed binary, and the
    majority call scored by the bench rule beside each engine's own block."""
    agreed = {"Alito": _MAJ, "Gorsuch": _MAJ, "Barrett": _MAJ}
    actual = {"Roberts": _MAJ, "Thomas": _MAJ, "Kagan": _DIS, **agreed}
    calls = {
        "alpha": {"Roberts": _MAJ, "Thomas": _DIS, "Kagan": _DIS, **agreed},
        "beta": {"Roberts": _MAJ, "Thomas": _MAJ, "Kagan": _MAJ, **agreed},
        "gamma": {"Roberts": _DIS, "Thomas": _MAJ, "Kagan": _DIS, **agreed},
    }
    probabilities = {"alpha": 0.9, "beta": 0.6, "gamma": 0.3}
    evs = {pid: _evaluation(pid, event_id=_MERITS_EVENT_ID) for pid in calls}
    merits = {
        _evaluation_key(ev): _merits_forecast(ev, probabilities[pid], 1, calls[pid], actual)
        for pid, ev in evs.items()
    }
    cells = [_forward(ev, Stage.merits) for ev in evs.values()]
    key = stage_moment_key(Stage.merits, first_moment(Stage.merits))
    paired = build_leaderboard(cells, merits=merits).stages[key].paired
    assert paired is not None and paired.engine_mean is not None
    mean = paired.engine_mean
    assert (mean.events, mean.grants) == (1, 1)
    assert mean.grants_forecast == pytest.approx(0.6)
    assert mean.brier == pytest.approx(0.16)
    assert mean.engine_brier["gamma"] == pytest.approx(0.49)
    # Each engine misses one of six Justices; two of three have each Justice right.
    assert mean.vote_events == 1
    assert mean.vote_accuracy == pytest.approx(1.0)
    assert mean.engine_vote_accuracy is not None
    assert sorted(mean.engine_vote_accuracy) == ["alpha", "beta", "gamma"]
    assert all(v == pytest.approx(5 / 6) for v in mean.engine_vote_accuracy.values())


def test_the_majority_call_makes_no_call_without_more_than_half_of_the_engines() -> None:
    """A split, an omission and a Justice named twice each leave no majority."""
    ev = _evaluation("alpha", event_id=_MERITS_EVENT_ID)

    def block(votes: list[tuple[str, VoteValue]]) -> Prediction:
        forecast = _merits_forecast(ev, 0.5, 1, {"Roberts": _MAJ}, None)
        return forecast.prediction.model_copy(
            update={"votes": [JusticeVote(justice=name, vote=vote) for name, vote in votes]}
        )

    majority = majority_votes(
        [
            block([("John G. Roberts, Jr.", _MAJ), ("Kagan", _MAJ), ("Alito", _MAJ)]),
            block([("Roberts", _MAJ), ("Kagan", _DIS), ("Alito", _MAJ), ("Alito", _DIS)]),
            block([("Roberts", _DIS), ("Kagan", VoteValue.concur_in_judgment)]),
        ]
    )
    # Roberts: two of three. Kagan: three values. Alito: one clear call of three.
    assert [(vote.justice, vote.vote) for vote in majority] == [("Roberts", _MAJ)]
    # Two engines that disagree give no call: one of two is not more than half.
    assert majority_votes([block([("Roberts", _MAJ)]), block([("Roberts", _DIS)])]) == []


def test_the_engine_mean_vote_line_is_omitted_without_a_complete_vote_record() -> None:
    evs = {pid: _evaluation(pid, event_id=_MERITS_EVENT_ID) for pid in ("alpha", "beta")}
    merits = {
        _evaluation_key(ev): _merits_forecast(ev, 0.5, 0, {"Roberts": _MAJ}, None)
        for ev in evs.values()
    }
    key = stage_moment_key(Stage.merits, first_moment(Stage.merits))
    paired = (
        build_leaderboard([_forward(ev, Stage.merits) for ev in evs.values()], merits=merits)
        .stages[key]
        .paired
    )
    assert paired is not None and paired.engine_mean is not None
    assert paired.engine_mean.brier == pytest.approx(0.25)
    assert paired.engine_mean.vote_events is None
    dumped = paired.engine_mean.model_dump(mode="json")
    assert not {"vote_events", "vote_accuracy", "engine_vote_accuracy"} & set(dumped)


def _merits_block(
    calls: Mapping[str, Sequence[Mapping[str, VoteValue]]],
    actual: Sequence[Mapping[str, VoteValue] | None],
) -> tuple[list[Cell], dict[Any, MeritsForecast]]:
    """One forward merits cell per (engine, case), each at P(disturbed) 0.5 on a disturbed case."""
    cells: list[Cell] = []
    merits: dict[Any, MeritsForecast] = {}
    for pid, blocks in calls.items():
        for index, block in enumerate(blocks):
            ev = _evaluation(pid, case_id=f"scotus/{index + 1}", event_id=_MERITS_EVENT_ID)
            cells.append(_forward(ev, Stage.merits))
            merits[_evaluation_key(ev)] = _merits_forecast(ev, 0.5, 1, block, actual[index])
    return cells, merits


_BENCH = {name: _MAJ for name in ("Roberts", "Thomas", "Alito", "Kagan", "Gorsuch", "Barrett")}
_MERITS_KEY = stage_moment_key(Stage.merits, first_moment(Stage.merits))


def test_the_vote_line_needs_three_engines() -> None:
    """With two engines a majority is both, which can never beat the weaker one."""
    cells, merits = _merits_block({"alpha": [_BENCH], "beta": [_BENCH]}, [_BENCH])
    paired = build_leaderboard(cells, merits=merits).stages[_MERITS_KEY].paired
    assert paired is not None and paired.engine_mean is not None
    assert paired.engine_mean.events == 1
    assert paired.engine_mean.vote_events is None


def test_the_vote_line_is_over_the_events_with_a_complete_record_only() -> None:
    blocks = {pid: [_BENCH, _BENCH] for pid in ("alpha", "beta", "gamma")}
    cells, merits = _merits_block(blocks, [_BENCH, None])
    paired = build_leaderboard(cells, merits=merits).stages[_MERITS_KEY].paired
    assert paired is not None and paired.engine_mean is not None
    assert (paired.engine_mean.events, paired.engine_mean.vote_events) == (2, 1)


def test_the_vote_line_keeps_a_zero_and_leaves_a_recused_justice_out() -> None:
    """Every engine wrong on every sitting Justice is a 0.0, serialized; a call
    on a Justice who took no part scores nothing."""
    actual = {**_BENCH, "Jackson": VoteValue.recused}
    wrong = {**{name: _DIS for name in _BENCH}, "Jackson": _MAJ}
    cells, merits = _merits_block({pid: [wrong] for pid in ("alpha", "beta", "gamma")}, [actual])
    paired = build_leaderboard(cells, merits=merits).stages[_MERITS_KEY].paired
    assert paired is not None and paired.engine_mean is not None
    assert paired.engine_mean.vote_accuracy == 0.0
    dumped = paired.engine_mean.model_dump(mode="json")
    assert dumped["vote_accuracy"] == 0.0
    assert dumped["engine_vote_accuracy"] == {"alpha": 0.0, "beta": 0.0, "gamma": 0.0}


def test_the_vote_line_leaves_out_an_event_an_engine_is_graded_on_two_runs_of() -> None:
    """Two scored runs are two vote blocks: the probabilities still average,
    and the event has no single ballot."""
    cells, merits = _merits_block({pid: [_BENCH] for pid in ("alpha", "beta", "gamma")}, [_BENCH])
    second = _evaluation(
        "alpha", case_id="scotus/1", event_id=_MERITS_EVENT_ID, evaluator_id="eval-b"
    )
    rerun = _merits_forecast(second, 0.9, 1, _BENCH, _BENCH)
    merits[_evaluation_key(second)] = MeritsForecast(
        prediction=rerun.prediction.model_copy(update={"run_id": "p2"}), outcome=rerun.outcome
    )
    cells.append(_forward(second, Stage.merits))
    paired = build_leaderboard(cells, merits=merits).stages[_MERITS_KEY].paired
    assert paired is not None and paired.engine_mean is not None
    mean = paired.engine_mean
    assert mean.events == 1
    assert mean.grants_forecast == pytest.approx((0.7 + 0.5 + 0.5) / 3)
    assert mean.vote_events is None


def test_the_engine_mean_leaves_out_a_merits_event_an_engine_has_no_forecast_on() -> None:
    blocks = {pid: [_BENCH, _BENCH] for pid in ("alpha", "beta", "gamma")}
    cells, merits = _merits_block(blocks, [_BENCH, _BENCH])
    dropped = next(key for key in merits if key[0] == "scotus/2")
    del merits[dropped]
    paired = build_leaderboard(cells, merits=merits).stages[_MERITS_KEY].paired
    assert paired is not None and paired.engine_mean is not None
    assert (paired.events, paired.engine_mean.events, paired.engine_mean.vote_events) == (2, 1, 1)


def _cuts(
    cells: Sequence[tuple[int, int, str, str, int, int]],
    cases: Sequence[tuple[str, int, str, str]],
) -> MeritsCutsInput:
    return MeritsCutsInput(
        fit=MeritsCutsFit(
            rule="merits-cuts-v1",
            court_below_rule="court-below-v1",
            party_rule="party-v1",
            min_parsed=30,
            cells=[
                MeritsCutCell(
                    term=term, decided_term=decided, cut=cut, key=key, parsed=n, disturbed=d
                )
                for term, decided, cut, key, n, d in cells
            ],
            cases=[
                MeritsCutCase(case_id=case_id, term=term, court_below=court, united_states=side)
                for case_id, term, court, side in cases
            ],
        )
    )


#: OT2024 judgments of OT2024 grants: ca9 disturbed 36 of 40 and ca5 6 of 10;
#: the United States as petitioner 8 of 10, absent 34 of 40. Unsplit 42 of 50.
_CUT_CELLS = (
    (2024, 2024, "court_below", "ca9", 40, 36),
    (2024, 2024, "court_below", "ca5", 10, 6),
    (2024, 2024, "united_states", "none", 40, 34),
    (2024, 2024, "united_states", "petitioner", 10, 8),
)


def test_the_merits_cuts_lines_score_each_cut_beside_the_unsplit_rate() -> None:
    """The forecasts were made on 2026-06-20, in OT2025, on cases granted in
    OT2025: the class rate where its pool meets the minimum, else the unsplit."""
    blocks = {pid: [_BENCH, _BENCH] for pid in ("alpha", "beta")}
    cells, merits = _merits_block(blocks, [_BENCH, _BENCH])
    cuts = _cuts(
        _CUT_CELLS,
        [("scotus/1", 2025, "ca9", "petitioner"), ("scotus/2", 2025, "ca5", "none")],
    )
    paired = build_leaderboard(cells, merits=merits, merits_cuts=cuts).stages[_MERITS_KEY].paired
    assert paired is not None and paired.merits_cuts is not None
    lines = paired.merits_cuts
    assert (lines.rule, lines.events, lines.left_out, lines.disturbed) == (
        "merits-cuts-v1",
        2,
        0,
        2,
    )
    assert lines.unsplit_brier == pytest.approx(0.16**2)
    # ca9 reads its own 0.90; ca5 is thin and reads the unsplit 0.84.
    assert lines.court_below.brier == pytest.approx((0.10**2 + 0.16**2) / 2)
    assert lines.court_below.disturbed_forecast == pytest.approx(0.90 + 0.84)
    assert lines.court_below.fallback_events == 1
    # The petitioner class is thin; `none` reads its own 0.85.
    assert lines.united_states.brier == pytest.approx((0.16**2 + 0.15**2) / 2)
    assert lines.united_states.fallback_events == 1
    assert lines.engine_brier == {"alpha": pytest.approx(0.25), "beta": pytest.approx(0.25)}


def test_the_merits_cuts_lines_read_no_judgment_of_the_forecasts_own_term() -> None:
    """Judgments handed down in OT2025 are not pooled for a forecast made in
    OT2025, so the pool is empty and the event is left out."""
    cells, merits = _merits_block({"alpha": [_BENCH]}, [_BENCH])
    later = tuple((term, 2025, cut, key, n, d) for term, _, cut, key, n, d in _CUT_CELLS)
    cuts = _cuts(later, [("scotus/1", 2025, "ca9", "none")])
    paired = build_leaderboard(cells, merits=merits, merits_cuts=cuts).stages[_MERITS_KEY].paired
    assert paired is not None and paired.merits_cuts is None
    assert "merits_cuts" not in paired.model_dump(mode="json")


def test_the_merits_cuts_lines_leave_out_an_event_whose_case_the_fit_does_not_class() -> None:
    blocks = {pid: [_BENCH, _BENCH] for pid in ("alpha", "beta")}
    cells, merits = _merits_block(blocks, [_BENCH, _BENCH])
    cuts = _cuts(_CUT_CELLS, [("scotus/1", 2025, "ca9", "none")])
    paired = build_leaderboard(cells, merits=merits, merits_cuts=cuts).stages[_MERITS_KEY].paired
    assert paired is not None and paired.merits_cuts is not None
    assert (paired.events, paired.merits_cuts.events, paired.merits_cuts.left_out) == (2, 1, 1)


def test_a_merits_block_carries_no_cuts_lines_without_the_fit() -> None:
    cells, merits = _merits_block({"alpha": [_BENCH]}, [_BENCH])
    paired = build_leaderboard(cells, merits=merits).stages[_MERITS_KEY].paired
    assert paired is not None and paired.merits_cuts is None


def test_a_fit_under_another_rule_name_draws_no_merits_cuts_line() -> None:
    cells, merits = _merits_block({"alpha": [_BENCH]}, [_BENCH])
    cuts = _cuts(_CUT_CELLS, [("scotus/1", 2025, "ca9", "none")])
    other = MeritsCutsInput(fit=cuts.fit.model_copy(update={"rule": "merits-cuts-v0"}))
    assert (
        build_leaderboard(cells, merits=merits, merits_cuts=cuts).stages[_MERITS_KEY].paired
    ).merits_cuts is not None  # type: ignore[union-attr]
    paired = build_leaderboard(cells, merits=merits, merits_cuts=other).stages[_MERITS_KEY].paired
    assert paired is not None and paired.merits_cuts is None


def test_a_merits_block_carries_no_engine_mean_without_its_forecasts() -> None:
    evs = [_evaluation(pid, event_id=_MERITS_EVENT_ID) for pid in ("alpha", "beta")]
    key = stage_moment_key(Stage.merits, first_moment(Stage.merits))
    paired = build_leaderboard([_forward(ev, Stage.merits) for ev in evs]).stages[key].paired
    assert paired is not None and paired.engine_mean is None


def test_merits_forecasts_resolve_the_scored_prediction_of_merits_cells_only(
    tmp_path: Path,
) -> None:
    data_root = tmp_path / "data"
    merits = _evaluation("alpha", event_id=_MERITS_EVENT_ID, prediction_run_id="p1")
    _write_voting_cell(
        data_root,
        merits,
        predicted=[JusticeVote(justice="Roberts", vote=VoteValue.majority)],
        complete=True,
    )
    cert = _evaluation("alpha", case_id="scotus/9", event_id=_CERT_EVENT_ID)
    forecasts = merits_forecasts([_forward(merits, Stage.merits), _forward(cert)], data_root)
    assert list(forecasts) == [_evaluation_key(merits)]
    (forecast,) = forecasts.values()
    assert forecast.prediction.probability == 0.7
    assert forecast.outcome.actual_granted == 1
