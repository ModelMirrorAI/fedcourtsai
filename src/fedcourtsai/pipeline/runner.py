"""Engine-runner seam: produce a predict/evaluate cell's artifacts behind an interface.

The live ``run-predict`` / ``run-evaluate`` workflows hand one matrix cell to a
coding agent (``claude-code-action`` or the Codex equivalent), which reasons over
the snapshot and writes the cell's artifacts at the canonical paths. That agent
call costs tokens and only runs inside Actions, so the cell *mechanics* — where
output lands, that it is schema-valid, that ``validate`` accepts it — cannot be
exercised in pytest or locally.

This module is the seam that makes those mechanics testable, mirroring the
:mod:`fedcourtsai.backtest` ``Backtester`` seam (where ``ConstantBacktester`` /
``PriorVoteBacktester`` are offline reference engines). A :class:`Runner` takes
the cell inputs — court, docket, event, the acting predictor/evaluator id, the
run id, the role, the prompt template, and the output root — and is responsible
for writing that cell's artifacts at the paths :mod:`fedcourtsai.ids` /
:mod:`fedcourtsai.paths` resolve. The agentic engines target the same seam in the
workflow; the offline :class:`StubRunner` here writes deterministic, schema-valid
canned artifacts with no model call and no network, so its output is byte-stable
and identical in *shape* to what the workflow produces.

Three families of backend target this seam. The offline :class:`StubRunner` is the
fast reference used in tests and ``local-cascade --engine stub``. The agentic
:class:`ClaudeCodeRunner` / :class:`CodexRunner` / :class:`GeminiRunner` drive the
*real* headless agents (``claude`` / ``codex`` / ``gemini``) over the identical
cell contract — the same inline-identifier kickoff prompt and env vars, the same
registry prompt template, the same output paths the live workflows use — so
``local-cascade`` and the cert back-test can exercise a real engine end-to-end
exactly as CI would. The live workflows still invoke their engine through the CLI
directly (or an action wrapper); these backends are the library mirror of that,
not a replacement for it.

The third is the offline :class:`ReplayRunner`: it emits a *captured real cell's*
prediction from a committed cassette instead of calling a model. The stub's output
is intentionally trivial (the ``denied``/0.0 floor), so it cannot catch a bug in the
code that *consumes* realistic agent output — the scoring metrics, the leaderboard
roll-up. Replay closes that gap: a recorded prediction carries a real calibrated
probability and panel votes, so an evaluate cell run over it computes a non-degenerate
Brier score and vote accuracy, and the leaderboard rolls up real numbers — all
offline and token-free. It reuses the stub's evaluate path (the deterministic
scoring is exactly the consume path under test); only the prediction is replayed.
"""

from __future__ import annotations

import json
import os
import random
import re
import subprocess
import sys
import tempfile
import threading
import time
from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import date, datetime
from enum import StrEnum
from pathlib import Path
from typing import IO, ClassVar, Protocol, TextIO

from ..config import get_settings, load_runner_config
from ..finalize import (
    FinalizeRole,
    OutputSnapshot,
    agent_output_validates,
    agent_produced_output,
    cell_output_root,
    cell_outputs_complete,
    reset_output_root,
    snapshot_output_root,
)
from ..ids import case_id as make_case_id
from ..ids import parse_run_id
from ..paths import CasePaths, EventPaths
from ..pricing import DEFAULT_MODELS
from ..schemas import (
    ClaimDistribution,
    ClaimProbability,
    Disposition,
    Engine,
    Evaluation,
    Judgment,
    JusticeVote,
    Outcome,
    PredictableEvent,
    Prediction,
    PredictionContext,
    SemanticClaim,
    SemanticGrade,
    SemanticGradeBlock,
    SemanticSupport,
    Stage,
    UsageRole,
    VoteValue,
)
from ..secretscan import redact_credentials
from ..serialize import read_model, write_json
from .base_rates import PER_CURIAM_LABEL
from .claims import (
    DISTRIBUTION_CLAIMS,
    declared_claim_set,
    declared_distribution_claims,
    trial_distribution_labels,
)
from .evaluate import brier_score, is_correct, judgment_correct, vote_accuracy
from .justices import SERVICE_FLOOR, bench_on
from .semantic import declared_semantic_claim_set

# Canned values the stub reports. Deterministic by construction — no clock, no
# randomness — so the same request always produces byte-identical artifacts. The
# disposition is the trivial floor (`denied`/0.0), the same baseline
# `ConstantBacktester` uses, so the stub commits to nothing it could be "right"
# about by luck.
_STUB_DISPOSITION = Disposition.denied
_STUB_PROBABILITY = 0.0
_STUB_GRANTED = 0
# Every Justice's chance of writing, on a per-Justice distribution claim.
_STUB_WRITER_PROBABILITY = 0.0
_STUB_REASONING_QUALITY = 0.5
# A canned mid-scale stakes read, so the stub's prediction carries the same
# optional field a real predictor emits (exercised by the cert back-test's
# big-case capture); a fixed value, like the reasoning-quality floor.
_STUB_BIG_CASE_SCORE = 0.5
# The stub's merits-cell floor, the merits mirror of the `denied`/0.0 pair: an
# affirmance is the undisturbed outcome, so P(disturbed)=0.0 is the same
# commit-to-nothing floor. The one-entry vote block satisfies the schema's
# judgment=>votes contract with an obviously synthetic name — the stub knows no
# roster, and inventing nine Justices would dress the floor up as a forecast.
_STUB_JUDGMENT = Judgment.affirmed
_STUB_MERITS_VOTES = (JusticeVote(justice="stub-justice", vote=VoteValue.majority),)


@dataclass(frozen=True)
class RunRequest:
    """The inputs one predict/evaluate cell receives, role-tagged.

    These are exactly what the workflow passes a cell: the case (``court_id`` /
    ``docket_id``) and ``event_id`` to act on, the acting ``actor_id`` (the
    ``predictor_id`` for a predict cell, the ``evaluator_id`` for an evaluate
    cell), the shared ``run_id``, the ``role`` that selects which artifacts to
    produce, the ``prompt`` template the live engine would follow, and the
    ``data_root`` output root the artifacts are written under.

    ``prompt`` is carried for parity with the live engine (which reads it) even
    though the stub does not consult it; it is part of the cell contract.

    ``decided_before`` and ``replay_cutoff`` are the two halves of the back-test
    replay clock, set only when a decided case is replayed as of a past moment
    (the cert back-test's engine replay). Live cells set neither.

    ``decided_before`` is the case's own **October-Term year**, exported as
    ``DECIDED_BEFORE``. Every cell on the replay arm has one, and the prompt
    contract is written against it as a Term: it is what the cell anchors
    statpack rows behind and what it passes to ``fedcourts query
    --decided-before``. It is the docket Term and nothing derived from a date,
    so it is self-excluding — a case's own row never clears a bar set at its own
    Term.

    ``replay_cutoff`` is the calendar day the cell was provisioned at, exported
    as ``REPLAY_CUTOFF``, and every cell but a blind one has it — the
    **dated** and **truncated** arms (the blind arm was
    given no cutoff). ``fedcourts query`` reads it for itself and applies it as
    a second bar on top of whatever ``--decided-before`` set. Because an undated
    prior cannot be tested against a day, that bar can only **remove** rows the
    Term already admitted — the priors that had not yet resolved when this cell
    was placed. Nothing about the Term is re-derived from it.
    """

    role: UsageRole
    court_id: str
    docket_id: int
    event_id: str
    actor_id: str
    run_id: str
    prompt: Path
    data_root: Path
    decided_before: int | None = None
    replay_cutoff: date | None = None

    @property
    def case_id(self) -> str:
        return make_case_id(self.court_id, self.docket_id)

    @property
    def event_paths(self) -> EventPaths:
        return CasePaths(self.data_root, self.court_id, self.docket_id).event(self.event_id)


class Runner(Protocol):
    """An engine that produces one cell's artifacts at the canonical paths.

    The same seam the agentic engines target in the workflow: given a
    :class:`RunRequest`, write the cell's artifacts (a prediction and its prose
    documents for a predict cell, an evaluation pair per scored predictor for an
    evaluate cell) and return the paths written, in sorted order.
    """

    @property
    def backend(self) -> str: ...

    def run(self, request: RunRequest) -> list[Path]: ...


def _created_at(run_id: str) -> datetime:
    """The cell's ``created_at``, derived from the run id so the stub has no clock.

    Run ids are UTC timestamps (:func:`fedcourtsai.ids.run_id`), so reusing the
    run id's instant keeps the stub a pure function of its request.
    """
    return parse_run_id(run_id)


def _input_snapshot(request: RunRequest) -> str:
    """The snapshot path the cell would have read, as a stable string.

    The workflow provisions a case's latest corpus snapshot under ``record/`` and
    the predictor reads it; the stub names that same path so its
    ``input_snapshot`` matches the shape of a real prediction. Rendered relative
    to the data root's parent (typically repo-relative, e.g. ``data/cases/...``)
    when possible, else as an absolute path — the ledger's commonest spelling
    rather than the bare basename the prompt now contracts, deliberately: this
    is the harness naming a file it resolved, not an agent answering a prompt
    it never read, and both reduce to the same day under ``stamp-cell``.

    The day comes from the **provisioned context** where one is beside the case,
    and only falls back to the run id's own date where none is. The two are not
    the same day on a replay cell — provisioning dates the file from the snapshot
    it placed the cell at, not from when the run happened — and the run-id guess
    would make the stub name a file that does not exist. ``stamp-cell`` compares
    this field against the provisioned snapshot, so a stub cell guessing here
    would model a cell that fails that check: the stub exists to model a real
    cell, and this is the one field where guessing shows.
    """
    case = CasePaths(request.data_root, request.court_id, request.docket_id)
    snapshot = case.snapshot(
        _provisioned_day(case) or _created_at(request.run_id).date().isoformat()
    )
    try:
        return snapshot.relative_to(request.data_root.parent).as_posix()
    except ValueError:
        return snapshot.as_posix()


def _cell_day(request: RunRequest) -> date:
    """The cell's snapshot day, as :func:`_input_snapshot` names it."""
    case = CasePaths(request.data_root, request.court_id, request.docket_id)
    day = _provisioned_day(case)
    return date.fromisoformat(day) if day else _created_at(request.run_id).date()


def _provisioned_day(case: CasePaths) -> str | None:
    """The day ``record/context.json`` names, or ``None`` where there is no usable one.

    Tolerant like every other read of that file: absent, unreadable, or a shape
    that is not a :class:`~fedcourtsai.schemas.PredictionContext` all mean "the
    cell was not provisioned through the normal path", which is a fallback rather
    than a failure.
    """
    path = case.cell_context
    if not path.is_file():
        return None
    try:
        return PredictionContext.model_validate_json(path.read_text()).snapshot_date.isoformat()
    except (OSError, ValueError):
        return None


def _event_stage(events: EventPaths) -> Stage | None:
    """The cell's decision stage, read off the materialized ``event.yaml``.

    The provisioning step writes the event definition before any cell fans
    out, so a real cell can always read it; the stub tolerates its absence
    (some unit paths run without provisioning) and reads that as no stage —
    the cert-shaped default the stub always produced.
    """
    if not events.event_file.is_file():
        return None
    stage = read_model(events.event_file, PredictableEvent).stage
    return Stage(stage) if stage is not None else None


def _write_text(path: Path, text: str) -> None:
    """Write a newline-terminated markdown note, creating parents."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text if text.endswith("\n") else text + "\n")


@dataclass(frozen=True)
class StubRunner:
    """Offline reference engine: writes deterministic, schema-valid canned artifacts.

    The runner counterpart to ``ConstantBacktester`` — no model call, no network,
    fully determined by the request. A predict cell yields ``prediction.json`` +
    ``reasoning.md`` + ``predicted_reasoning.md``; an evaluate cell scores every
    predictor that produced a prediction for the event and yields an
    ``evaluation.json`` + ``evaluation.md``
    pair each, with the quantitative fields computed by the same
    :mod:`fedcourtsai.pipeline.evaluate` helpers the live evaluator must match.
    Output is byte-stable and identical in shape to what the workflow commits, so
    ``validate`` accepts it.
    """

    backend: str = "stub"
    engine: Engine = Engine.claude_code

    def run(self, request: RunRequest) -> list[Path]:
        if request.role == UsageRole.predictor:
            return self._predict(request)
        return self._evaluate(request)

    @staticmethod
    def _claims(event_id: str) -> list[ClaimProbability] | None:
        """The stub's answer to the event's declared claim set, or ``None`` for none.

        Mirrors the prompt contract: a cell answers every declared claim, and an
        event with no declared set (a motion, a non-merits order) declares none
        — the serialized record then carries a null ``claims``, which is what an
        agent omitting the field also produces. Every probability is the same
        canned deterministic floor the rest of the stub uses, which is what
        keeps the headline claims well-formed at either stage: the cert set's
        ``disposition`` and the merits set's ``judgment-disturbed`` must each
        restate ``probability`` exactly
        (:func:`fedcourtsai.pipeline.claims.score_claims` voids a divergent
        pair), and the stub's ``probability`` is that same floor. The cert
        increments take it rather than a considered number, since the stub
        reads no facts; both their baselines are ``None`` today, so neither
        claim scores regardless.
        """
        declared = declared_claim_set(event_id)
        if declared is None:
            return None
        _set_version, claim_ids = declared
        return [
            ClaimProbability(claim_id=claim_id, probability=_STUB_PROBABILITY)
            for claim_id in claim_ids
        ]

    @staticmethod
    def _claim_distributions(event_id: str, day: date) -> list[ClaimDistribution] | None:
        """The stub's distributions over the event's declared distribution claims.

        The distribution mirror of :meth:`_claims`: one per declared claim over
        the bench sitting on the cell's snapshot ``day``, so the offline cascade
        exercises the block and ``validate``'s conformance check. A trial claim
        spreads over its own outcomes instead of the bench. A categorical
        claim spreads its mass evenly over the bench and the per-curiam label, a
        per-Justice one gives every Justice the stub's writer probability. ``None`` for an
        event declaring none, as an agent omitting the field produces.
        """
        declared = declared_distribution_claims(event_id)
        if not declared or day < SERVICE_FLOOR:
            return None
        bench = bench_on(day)
        distributions = []
        for claim_id in declared:
            kind, _scored = DISTRIBUTION_CLAIMS[claim_id]
            trial = trial_distribution_labels(claim_id)
            if trial is not None:
                # Over the claim's own outcomes, with the stub's headline
                # probability on the headline side so the pair coheres.
                labels_all, side = trial
                rest = labels_all - side
                share = _STUB_PROBABILITY if side else 0.0
                probabilities = {label: share / len(side) for label in sorted(side)} | {
                    label: (1 - share) / len(rest) for label in sorted(rest)
                }
            elif kind == "categorical":
                labels = [*bench, PER_CURIAM_LABEL]
                probabilities = {label: 1 / len(labels) for label in labels}
            else:
                probabilities = dict.fromkeys(bench, _STUB_WRITER_PROBABILITY)
            distributions.append(ClaimDistribution(claim_id=claim_id, probabilities=probabilities))
        return distributions

    @staticmethod
    def _semantic_claims(event_id: str) -> list[SemanticClaim] | None:
        """The stub's propositions over the event's declared *semantic* set.

        The semantic mirror of :meth:`_claims`, and mandatory in the same sense:
        the merits moments declare ``semantic-v1``, so a merits cell states one
        proposition per declared claim and every other cell states none. The
        proposition names its claim's axis rather than forecasting anything —
        the stub reads no facts, and a canned string that pretended to a
        doctrinal call would read as a forecast in the fixture ledger. It exists
        so the offline cascade exercises the block end to end, including
        ``validate``'s conformance check.
        """
        declared = declared_semantic_claim_set(event_id)
        if declared is None:
            return None
        _set_version, specs = declared
        return [
            SemanticClaim(
                claim_id=spec.claim_id,
                proposition=f"stub cell: no forecast on the {spec.claim_id} axis",
            )
            for spec in specs
        ]

    @staticmethod
    def _semantic_grades(prediction: Prediction) -> SemanticGradeBlock | None:
        """The stub's grades: the availability mask on every declared claim.

        Not a canned convenience but the honest grade. Both ``semantic-v1``
        claims require a majority opinion body, the fixture corpus holds none,
        and the grading protocol says the mask's first ground is exactly that —
        so a stub that graded on the ordinal scale would be inventing a reading
        of a document that does not exist. The ``basis`` names which mask ground
        applied, as the protocol requires, and ``mask_ground`` states it as the
        counted field: ``not-ingested``, the conservative of the three. The stub
        knows only that the record carries no body, never that none was filed —
        so it names the ground that says the pipeline still owes the text rather
        than the one that would assert no opinion exists.

        ``None`` where the scored prediction carries **no** ``semantic_claims``
        block, which is the prompt's own rule: such a cell most likely ran under
        a process that never asked for the set, and grading absent propositions
        would enter a negative against a predictor never asked the question.
        """
        declared = declared_semantic_claim_set(prediction.event_id)
        if declared is None or prediction.semantic_claims is None:
            return None
        set_version, specs = declared
        return SemanticGradeBlock(
            declared_set_version=set_version,
            grades=[
                SemanticGrade(
                    claim_id=spec.claim_id,
                    grade=SemanticSupport.not_addressed,
                    basis=f"no {spec.requires} in the record to grade against",
                    mask_ground="not-ingested",
                )
                for spec in specs
            ],
        )

    def _predict(self, request: RunRequest) -> list[Path]:
        events = request.event_paths
        # A merits-stage cell (the event definition the workflow materialized
        # before fan-out says so) carries the merits contract: a judgment with
        # its mandatory vote block, `other` as the disposition label the cert
        # vocabulary cannot supply, and `probability` read as P(disturbed) —
        # still the commit-to-nothing floor (affirmed / 0.0).
        merits = _event_stage(events) == Stage.merits
        prediction = Prediction(
            case_id=request.case_id,
            event_id=request.event_id,
            predictor_id=request.actor_id,
            engine=self.engine,
            run_id=request.run_id,
            created_at=_created_at(request.run_id),
            input_snapshot=_input_snapshot(request),
            granted=_STUB_GRANTED,
            probability=_STUB_PROBABILITY,
            predicted_disposition=Disposition.other if merits else _STUB_DISPOSITION,
            judgment=_STUB_JUDGMENT if merits else None,
            votes=list(_STUB_MERITS_VOTES) if merits else [],
            big_case_score=_STUB_BIG_CASE_SCORE,
            claims=self._claims(request.event_id),
            claim_distributions=self._claim_distributions(request.event_id, _cell_day(request)),
            semantic_claims=self._semantic_claims(request.event_id),
            predicted_reasoning_doc=events.predicted_reasoning(
                request.actor_id, request.run_id
            ).name,
        )
        json_path = events.prediction(request.actor_id, request.run_id)
        md_path = events.reasoning(request.actor_id, request.run_id)
        predicted_md_path = events.predicted_reasoning(request.actor_id, request.run_id)
        write_json(json_path, prediction)
        _write_text(md_path, self._reasoning_md(request))
        _write_text(predicted_md_path, self._predicted_reasoning_md(request))
        return sorted([json_path, md_path, predicted_md_path])

    def _evaluate(self, request: RunRequest) -> list[Path]:
        events = request.event_paths
        if not events.outcome.is_file():
            # Nothing to score until the event resolves; mirrors the prompt's
            # "if there is no outcome.json, there is nothing to evaluate".
            return []
        outcome = read_model(events.outcome, Outcome)
        interim = _event_stage(events) == Stage.interim
        written: list[Path] = []
        for predictor_id, prediction in self._latest_predictions(events):
            evaluation = Evaluation(
                case_id=request.case_id,
                event_id=request.event_id,
                predictor_id=predictor_id,
                evaluator_id=request.actor_id,
                engine=self.engine,
                run_id=request.run_id,
                created_at=_created_at(request.run_id),
                correct=is_correct(prediction, outcome, interim=interim),
                brier_score=brier_score(prediction, outcome),
                judgment_correct=judgment_correct(prediction, outcome),
                vote_accuracy=vote_accuracy(prediction, outcome),
                reasoning_quality=_STUB_REASONING_QUALITY,
                semantic_grades=self._semantic_grades(prediction),
            )
            dir_ = events.evaluation_dir(request.actor_id, predictor_id, request.run_id)
            json_path = events.evaluation(request.actor_id, predictor_id, request.run_id)
            write_json(json_path, evaluation)
            _write_text(dir_ / "evaluation.md", self._evaluation_md(request, predictor_id))
            written.extend([json_path, dir_ / "evaluation.md"])
        return sorted(written)

    @staticmethod
    def _latest_predictions(events: EventPaths) -> list[tuple[str, Prediction]]:
        """Each predictor's latest prediction for the event, in predictor-id order.

        One evaluate cell scores every predictor once (the
        ``evaluations/<evaluator>/<predictor>/<run>`` layout has no slot for a
        predictor's run id), so where a predictor has several runs the stub scores
        its most recent — the largest ``run_id``, which sorts chronologically.
        """
        predictions_root = events.base / "predictions"
        if not predictions_root.is_dir():
            return []
        scored: list[tuple[str, Prediction]] = []
        for predictor_dir in sorted(p for p in predictions_root.iterdir() if p.is_dir()):
            runs = sorted(
                run_dir
                for run_dir in predictor_dir.iterdir()
                if (run_dir / "prediction.json").is_file()
            )
            if not runs:
                continue
            prediction = read_model(runs[-1] / "prediction.json", Prediction)
            scored.append((predictor_dir.name, prediction))
        return scored

    def _reasoning_md(self, request: RunRequest) -> str:
        return (
            f"# Stub prediction for {request.event_id}\n\n"
            f"Deterministic offline stub output for case `{request.case_id}`, "
            f"predictor `{request.actor_id}`, run `{request.run_id}`. No model was "
            "called and no facts were read; the prediction is the trivial "
            f"`{_STUB_DISPOSITION.value}` floor with P(granted) "
            f"{_STUB_PROBABILITY:.1f}. This document stands in for a real "
            "predictor's qualitative analysis so the cell mechanics can be "
            "exercised offline.\n"
        )

    def _predicted_reasoning_md(self, request: RunRequest) -> str:
        return (
            f"# Stub predicted reasoning for {request.event_id}\n\n"
            f"Deterministic offline stub output for case `{request.case_id}`, "
            f"predictor `{request.actor_id}`, run `{request.run_id}`. No facts were "
            "read, so the stub forecasts nothing about the court's own reasoning: on "
            f"the trivial `{_STUB_DISPOSITION.value}` floor it expects no further "
            "step of any kind — no relist, no call for the Solicitor General's "
            "views, no question presented taken, and no separate writing. Deliberately "
            "not phrased as a claim about the event's stage, since a predict cell may "
            "carry an application or a court-of-appeals matter as readily as a cert "
            "petition. This document stands in for a real predictor's "
            "forecast of the court's reasoning so the cell mechanics can be "
            "exercised offline.\n"
        )

    def _evaluation_md(self, request: RunRequest, predictor_id: str) -> str:
        return (
            f"# Stub evaluation of {predictor_id} for {request.event_id}\n\n"
            f"Deterministic offline stub scoring for case `{request.case_id}`, "
            f"evaluator `{request.actor_id}`, run `{request.run_id}`. The "
            "quantitative fields are computed in code from the prediction and the "
            "realized outcome; the reasoning-quality score is a fixed canned value "
            f"({_STUB_REASONING_QUALITY:.1f}). This document stands in for a real "
            "evaluator's qualitative write-up so the cell mechanics can be "
            "exercised offline.\n"
        )


# --- agentic engine backends ---------------------------------------------------
#
# The live `run-predict` / `run-evaluate` workflows hand a cell to a headless
# coding agent (`claude-code-action` / `codex-action`). These backends drive the
# *same* agents through their CLIs against the identical cell contract — the
# COURT_ID / DOCKET_ID / EVENT_ID / actor / RUN_ID env vars, the registry prompt
# file, and the canonical output paths — so a `local-cascade` run reproduces what
# CI does. They cannot run offline (a binary + auth are required), so the command
# construction is unit-tested through the `command_runner` seam while the default
# shells out for real.

# Default models + turn cap, matching the run-predict / run-evaluate workflows.
# The models come from the shared pricing table so this local mirror cannot
# drift from what the workflows' matrix resolves.
_CLAUDE_MODEL = DEFAULT_MODELS["claude-code"]
_CODEX_MODEL = DEFAULT_MODELS["codex"]
_GEMINI_MODEL = DEFAULT_MODELS["gemini"]
_MAX_TURNS = 120


@dataclass(frozen=True)
class CommandResult:
    """A finished agent invocation: its exit code and captured stderr.

    ``stderr`` is what the transient-vs-permanent classifier
    (:func:`_failure_is_transient`) reads to decide whether a non-zero exit is
    worth a retry: the CLIs surface the provider's HTTP fault as an exit code
    plus an error message on stderr, not as a distinguishable exit code, so a
    429 / quota / 5xx / timeout / dropped-stream fault is told from a
    content-filter or context-length trip by the message text. Empty on success
    and for any runner that does not capture stderr (an unclassifiable failure
    then reads as permanent).
    """

    returncode: int
    stderr: str = ""
    # The engine's stdout, for a runner that reads its result object
    # (:attr:`AgenticRunner.reads_result`); empty for one that leaves stdout
    # streaming to the log uncaptured.
    stdout: str = ""


# A command executor: run argv with env, return the finished :class:`CommandResult`
# (exit code + captured stderr). Injected so tests can assert on the constructed
# command — and drive the transient-retry path — without spawning a real agent.
CommandRunner = Callable[[Sequence[str], Mapping[str, str]], CommandResult]

# The codex login executor: feed the API key (over stdin, never argv) to
# `codex login --with-api-key` under env, return the exit code. A separate seam
# from CommandRunner so tests can assert the login happened — with the key on
# stdin — without changing the shared executor signature.
CodexLoginRunner = Callable[[str, Mapping[str, str]], int]


class EngineUnavailable(RuntimeError):
    """The engine CLI is not installed on PATH."""

    def __init__(self, binary: str) -> None:
        super().__init__(
            f"the {binary!r} CLI is not on PATH; install it (the devcontainer ships "
            "`claude`) or use the offline `--engine stub` backend"
        )


class EngineFailed(RuntimeError):
    """The engine CLI exited non-zero for a cell."""


class EngineQuotaExhausted(EngineFailed):
    """The engine CLI exited non-zero because the provider's quota is spent.

    A subclass rather than a message convention: a caller that absorbs a failed
    cell has to tell an ordinary failure from one that every *later* cell on
    the same engine will repeat, and reading that off an exception's prose is
    how a message edit silently changes behavior. An ordinary ``EngineFailed``
    says this cell failed; this says the engine will fail the next one too,
    until whatever window its allowance is measured over rolls over.
    """


@dataclass(frozen=True)
class EngineCommand:
    """One agent invocation: the argv to run and the cell env vars to set."""

    argv: list[str]
    env: dict[str, str]


def _cell_env(request: RunRequest, model: str) -> dict[str, str]:
    """The cell env-var contract the workflow exports, role-tagged.

    Byte-identical to the env ``run-predict.yml`` / ``run-evaluate.yml`` set for a
    cell: the case + event ids, the shared run id, the acting id under
    ``PREDICTOR_ID`` (predict) or ``EVALUATOR_ID`` (evaluate), and the model the
    engine runs (``MODEL_ID`` — the agent copies it into its artifact's ``model``
    field). ``DECIDED_BEFORE`` (the case's October-Term year) appears only on
    back-test replay cells, and ``REPLAY_CUTOFF`` (an ISO date) only on the
    dated and truncated ones among them — the live workflows set neither. Auth is never
    assembled here: the agent inherits it from the scrubbed base environment
    (:func:`_agent_base_env`), which passes through only the engine's own.
    """
    actor_var = "PREDICTOR_ID" if request.role == UsageRole.predictor else "EVALUATOR_ID"
    env = {
        "COURT_ID": request.court_id,
        "DOCKET_ID": str(request.docket_id),
        "EVENT_ID": request.event_id,
        actor_var: request.actor_id,
        "RUN_ID": request.run_id,
        "MODEL_ID": model,
    }
    if request.decided_before is not None:
        env["DECIDED_BEFORE"] = str(request.decided_before)
    if request.replay_cutoff is not None:
        env["REPLAY_CUTOFF"] = request.replay_cutoff.isoformat()
    return env


def _under_the_ledger(data_root: Path) -> bool:
    """Whether ``data_root`` is the repository's own ``data/`` tree.

    The one question :func:`_output_root_block` turns on, asked of the resolved
    paths so a relative invocation and an absolute one answer alike. The ledger
    is whatever the settings name it (default ``data/``, relative to the working
    directory), because that is the tree the prompt templates' ``data/cases/...``
    output path actually means. An unresolvable path is not the ledger: naming
    the output root outright is the safe answer to "I cannot tell".
    """
    try:
        return data_root.resolve() == (Path.cwd() / get_settings().data_root).resolve()
    except OSError:  # pragma: no cover - a path the OS refuses to resolve
        return False


def _admitted_workspace_root(request: RunRequest) -> Path | None:
    """The absolute case tree a workspace-bounded engine must be admitted to.

    ``None`` whenever there is nothing to admit: a cell writing to the ledger,
    which sits inside the launch directory already, and a path the OS refuses to
    resolve, which :func:`_under_the_ledger` reads as "not the ledger" but which
    cannot be named absolutely either. One resolution answers both questions, so
    a caller never resolves a second time and raises out of command construction
    where that one swallowed.

    Off the ledger the admitted directory is the cell's own case tree
    (``<root>/cases/<court>/<docket>/``), never the whole output root: admission
    also makes a directory a ``GEMINI.md`` discovery root, and the case tree is
    everything the harness provisions for the cell and everything the kickoff
    points it at, so a wider root would only widen which earlier cells' files can
    instruct this one.
    """
    if _under_the_ledger(request.data_root):
        return None
    try:
        root = request.data_root.resolve()
    except OSError:  # pragma: no cover - a path the OS refuses to resolve
        return None
    return CasePaths(root, request.court_id, request.docket_id).base


def _output_root_block(request: RunRequest) -> str:
    """The kickoff's output-path override, empty for a cell writing to the ledger.

    The prompt templates name a repo-relative ``data/cases/...`` output path.
    That is right for a live cell and wrong for every cell the harness places
    under a scratch root — the cert back-test's ``--work-dir``, a cascade over a
    temp tree — where an engine that follows the template writes into the
    checkout's ``data/`` while the runner reads the scratch root, and the cell is
    lost with no file where anyone looks for it. Engines do not resolve a
    repo-relative path against a root they were never told about the same way,
    and a harness that leaves two readings open is asking each of them to
    guess: whenever the output root is not the ledger, the kickoff names the
    cell's own directory outright and absolutely, and says which of the two
    paths governs.

    A cell writing to the ledger gets no such line, so the live predict and
    evaluate kickoffs stay byte-identical to the workflows' own.
    """
    if _under_the_ledger(request.data_root):
        return ""
    events = CasePaths(request.data_root.resolve(), request.court_id, request.docket_id).event(
        request.event_id
    )
    if request.role == UsageRole.predictor:
        target = events.prediction_dir(request.actor_id, request.run_id)
        shape = ""
    else:
        target = events.evaluator_dir(request.actor_id)
        shape = (
            " (one directory per predictor you score, then the run id; this "
            "cell's own run-keyed files sit beside them)"
        )
    # A prohibition rather than a pointer, because the tree the template names
    # is one an off-ledger cell has reason to stay out of entirely: a replay
    # cell's own case is decided, and the ledger in the same checkout may hold
    # the outcome it is being asked to forecast.
    return (
        f"Write your output files under {target.as_posix()}/{shape} — and do "
        "not read or write under the repository's data/ directory at all. This "
        "run's output root is not the repository ledger, so the "
        "`data/cases/...` output path the prompt template names does not apply "
        "to it; this line does.\n"
        "\n"
    )


def _claude_instruction(request: RunRequest, model: str) -> str:
    """The kickoff prompt, mirroring what the live workflows give their engines.

    The cell identifiers ride inline in the prompt text (with the env vars as a
    secondary channel), exactly as ``run-predict.yml`` / ``run-evaluate.yml``
    now phrase it: some engines sanitize the shell environment in CI, so the
    prompt — not the env — is the contract's delivery channel, and the local
    harness keeps the same shape so a cell reads identically here and in CI.

    A cell whose output root is not the ledger carries one line the workflows'
    kickoffs have no use for — see :func:`_output_root_block`.
    """
    prompt = request.prompt.as_posix()
    if request.role == UsageRole.predictor:
        task = f"Read {prompt}, then produce the prediction for this cell:"
        actor_line = f"PREDICTOR_ID={request.actor_id}"
        blocked_doc = "reasoning.md"
        # The predict kickoff names the case-level record directory outright,
        # as `run-predict.yml`'s does, so an engine that reads the identifiers
        # and never opens the template still lands on the provisioned inputs
        # instead of hunting for them under the event.
        record = CasePaths(request.data_root, request.court_id, request.docket_id).record
        record_block = (
            f"Your provisioned inputs are at {record.as_posix()}/ — the case-level "
            "directory (a sibling of events/, not a child of it) holding the snapshot, "
            "context.json, and any provisioned documents.\n"
            "\n"
        )
    else:
        task = (
            f"Read {prompt}, then score every predictor's prediction "
            "for this cell against its outcome.json:"
        )
        actor_line = f"EVALUATOR_ID={request.actor_id}"
        blocked_doc = "evaluation.md"
        # The evaluate kickoff names no record path, as `run-evaluate.yml`'s
        # does not: an evaluate cell's staged inputs are not one directory.
        record_block = ""
    return (
        f"{task}\n"
        "\n"
        f"COURT_ID={request.court_id}\n"
        f"DOCKET_ID={request.docket_id}\n"
        f"EVENT_ID={request.event_id}\n"
        f"{actor_line}\n"
        f"RUN_ID={request.run_id}\n"
        f"MODEL_ID={model}\n"
        "\n"
        f"{record_block}"
        f"{_output_root_block(request)}"
        "These values are authoritative; the same identifiers are exported as "
        "environment variables on engines that pass them through, but if "
        "`$COURT_ID` expands empty in your shell, use the literals above. "
        "Write only the output files the prompt contract names for your cell. "
        "Do not commit, push, or open a PR. You run headless with no "
        "interactive input; if you are blocked, record it in flags.json and "
        f"explain it in {blocked_doc}, then finish — do not wait for a reply."
    )


def _produced_artifacts(request: RunRequest) -> list[Path]:
    """The cell's output files that exist after an agent run, in sorted order.

    The agent writes at the canonical paths derived from the env contract; this
    collects what landed so the runner reports it (and the caller can validate it).
    A predict cell writes ``prediction.json`` with its two prose documents — the
    rationale for its numbers and the forecast of the court's reasoning; an evaluate
    cell writes one pair per predictor it scored, under this evaluator + run. Only
    files that exist are reported, so a cell that wrote no
    ``predicted_reasoning.md`` reports the two it did write rather than failing here
    — ``validate`` is what holds it to the pointer it declared.
    """
    events = request.event_paths
    if request.role == UsageRole.predictor:
        candidates: list[Path] = [
            events.prediction(request.actor_id, request.run_id),
            events.reasoning(request.actor_id, request.run_id),
            events.predicted_reasoning(request.actor_id, request.run_id),
        ]
    else:
        base = events.base / "evaluations" / request.actor_id
        candidates = [
            *base.glob(f"*/{request.run_id}/evaluation.json"),
            *base.glob(f"*/{request.run_id}/evaluation.md"),
        ]
    return sorted(p for p in candidates if p.is_file())


def _run_subprocess(argv: Sequence[str], env: Mapping[str, str]) -> CommandResult:
    """Default :data:`CommandRunner`: spawn the agent, capturing stderr.

    stdout is inherited so the agent's work still streams live into the run log;
    stderr is captured because that is where the CLIs print the provider's fault
    message, which :func:`_failure_is_transient` classifies. The captured text is
    echoed back to this process's stderr so a failure still explains itself in the
    log — nothing the agent wrote is swallowed, it just lands after the run rather
    than streaming.
    """
    try:
        completed = subprocess.run(
            list(argv), env=dict(env), check=False, stderr=subprocess.PIPE, text=True
        )
    except FileNotFoundError as exc:
        raise EngineUnavailable(str(argv[0])) from exc
    if completed.stderr:
        sys.stderr.write(completed.stderr)
    return CommandResult(returncode=completed.returncode, stderr=completed.stderr or "")


# How long the piped executor waits, once its engine has exited, for its output
# readers to reach end of stream. A process the engine left running can hold a
# pipe open indefinitely; the cell is over when the engine is, so the caller
# moves on.
PIPE_DRAIN_SECONDS = 10.0


def _pump(
    source: IO[str], sink: TextIO, prefix: str, keep: list[str], lock: threading.Lock | None
) -> None:
    """Copy an engine's output stream to ``sink`` line by line, keeping each line.

    Keeps draining ``source`` even when a write to ``sink`` fails: a reader that
    stopped would leave the engine blocked on a full pipe.
    """
    for line in source:
        keep.append(line)
        text = f"{prefix}{line}" if line.endswith("\n") else f"{prefix}{line}\n"
        try:
            if lock is None:
                sink.write(text)
                sink.flush()
            else:
                with lock:
                    sink.write(text)
                    sink.flush()
        except (OSError, ValueError):
            continue


# The one line the piped executor writes when an engine's output was still
# streaming at the drain bound. Fixed text, no engine content: it marks a
# classification read off cut-off streams without echoing what the engine wrote.
DRAIN_CUTOFF_NOTICE = (
    "engine output cut off: a stream was still open "
    f"{PIPE_DRAIN_SECONDS:g}s after the engine exited, so its fault classification "
    "read only what arrived before then\n"
)


def _write_drain_cutoff(lock: threading.Lock | None) -> None:
    """Say on stderr that the readers were abandoned at the drain bound."""
    try:
        if lock is None:
            sys.stderr.write(DRAIN_CUTOFF_NOTICE)
            sys.stderr.flush()
        else:
            with lock:
                sys.stderr.write(DRAIN_CUTOFF_NOTICE)
                sys.stderr.flush()
    except (OSError, ValueError):
        return


def run_piped(
    argv: Sequence[str],
    env: Mapping[str, str],
    *,
    prefix: str = "",
    lock: threading.Lock | None = None,
) -> CommandResult:
    """Spawn an engine with both streams piped, teed live and kept.

    Each line of stdout and stderr reaches this process's own stream as it is
    written (under ``prefix``, and under ``lock`` where several engines share
    the log), so the run log still shows the turn live, and is kept for the
    caller: stderr for the transient-fault classifier, stdout for an engine
    that reports its fault inside a zero-exit result
    (:func:`classify_engine_attempt`). Undecodable bytes are replaced rather
    than fatal. A missing binary is :class:`EngineUnavailable`.

    The wait for the readers is bounded by one shared deadline,
    :data:`PIPE_DRAIN_SECONDS` after the engine exits, across both streams: a
    process the engine left behind can hold a pipe open past the engine's own
    exit, and an unbounded wait would stall the caller until the job's cap. The
    readers are daemon threads, so one still attached to such a process never
    holds the command open either. The cost, in that case only: output still
    unread when the bound runs out is missing from what the classifier reads,
    so the executor says so on stderr — a fixed line carrying no engine output
    — and a classification read off the cut-off streams is visibly degraded.
    """
    try:
        process = subprocess.Popen(
            list(argv),
            env=dict(env),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            errors="replace",
        )
    except FileNotFoundError as exc:
        raise EngineUnavailable(str(argv[0])) from exc
    assert process.stdout is not None and process.stderr is not None  # both piped above
    out: list[str] = []
    err: list[str] = []
    readers = [
        threading.Thread(
            target=_pump, args=(process.stdout, sys.stdout, prefix, out, lock), daemon=True
        ),
        threading.Thread(
            target=_pump, args=(process.stderr, sys.stderr, prefix, err, lock), daemon=True
        ),
    ]
    for reader in readers:
        reader.start()
    returncode = process.wait()
    deadline = time.monotonic() + PIPE_DRAIN_SECONDS
    for reader in readers:
        reader.join(timeout=max(0.0, deadline - time.monotonic()))
    if any(reader.is_alive() for reader in readers):
        _write_drain_cutoff(lock)
    return CommandResult(
        returncode=returncode, stderr="".join(list(err)), stdout="".join(list(out))
    )


def _run_subprocess_capturing(argv: Sequence[str], env: Mapping[str, str]) -> CommandResult:
    """:data:`CommandRunner` for an engine whose fault can sit in its stdout.

    gemini-cli's ``--output-format json`` ends a turn whose stream went bad with
    a zero exit and the fault inside the result object it prints, so the
    classifier has to read stdout as well as stderr: :func:`run_piped`, unprefixed.
    """
    return run_piped(argv, env)


def _codex_login(api_key: str, env: Mapping[str, str]) -> int:
    """Default :data:`CodexLoginRunner`: ``codex login --with-api-key``.

    The key rides stdin — never argv, where any process listing could read
    it — and the CLI stores it under ``CODEX_HOME`` (``~/.codex`` unset).
    """
    try:
        # stdio is inherited (like the agent spawn) so a login failure explains
        # itself in the run log; the success message is one line of noise, and
        # the CLI masks the key in its own output — verified by running
        # 0.179.0, so a version bump re-checks that log-safety claim.
        return subprocess.run(
            ["codex", "login", "--with-api-key"],
            env=dict(env),
            input=api_key,
            text=True,
            check=False,
        ).returncode
    except FileNotFoundError as exc:
        raise EngineUnavailable("codex") from exc


# The port of a localhost Responses API proxy that signs Codex in. A workflow
# has codex-action start the proxy under workload identity and reads the port
# from the file the proxy announces itself in; the name carries no credential
# shape, so every engine's agent keeps it, and it names nothing an agent could
# not already reach: the proxy answers on localhost, and its port is in the
# listener table.
CODEX_PROXY_PORT_VAR = "FEDCOURTS_CODEX_PROXY_PORT"

# The model provider the proxy is declared as. The CLI attaches no credential
# to a provider that names none, and the proxy adds its own to each request.
_CODEX_PROXY_PROVIDER = "fedcourts-responses-proxy"


def _codex_proxy_port() -> int | None:
    """The proxy port the environment names, or ``None`` when it names none.

    A value that is not a port is a misconfigured sign-in, and fails here
    rather than sending a cell's requests to wherever it parses to.
    """
    raw = os.environ.get(CODEX_PROXY_PORT_VAR, "")
    if raw == "":
        return None
    if len(raw) > 5 or not raw.isascii() or not raw.isdigit() or not 1 <= int(raw) <= 65535:
        raise EngineFailed(f"{CODEX_PROXY_PORT_VAR} is not a port: {raw!r}")
    return int(raw)


def _codex_proxy_overrides() -> list[str]:
    """The ``-c`` overrides that point ``codex exec`` at the sign-in proxy.

    A provider table of the shape codex-action writes into the config of a
    live cell (a name, the proxy's base URL and the Responses wire API, and
    no credential variable), as command-line overrides: they layer over
    whatever config the home holds and write nothing into it. Empty when no
    proxy is named.
    """
    port = _codex_proxy_port()
    if port is None:
        return []
    table = f"model_providers.{_CODEX_PROXY_PROVIDER}"
    return [
        "-c",
        f'model_provider="{_CODEX_PROXY_PROVIDER}"',
        "-c",
        f'{table}.name="FedCourts Responses API proxy"',
        "-c",
        f'{table}.base_url="http://127.0.0.1:{port}/v1"',
        "-c",
        f'{table}.wire_api="responses"',
    ]


# Any env name of this shape confers — or points at — a credential. Shape-based
# rather than an enumerated list (the same family the Gemini CLI's sanitizer
# hard-filters), so the posture holds for names nobody thought to enumerate: a
# dev shell's GitHub or CourtListener token, a service-account file pointer, an
# SSH agent socket — not just the provider keys the runners declare.
_CREDENTIAL_SHAPE = re.compile(r"TOKEN|SECRET|PASSWORD|CREDENTIAL|API_KEY|AUTH")

# AWS_* variables the agent may keep: region names are non-secret routing
# config, the same exception the cell workflows' credential-free guard makes.
_AWS_REGION_VARS = frozenset({"AWS_REGION", "AWS_DEFAULT_REGION"})

# Claude's federated sign-in, which the claude runner declares as its own auth:
# the rule and the identities it names, the GitHub OIDC token file it exchanges,
# and the profile directory whose credential cache holds the exchanged access
# token. Only the token file is credential-shaped by name, so the rest are
# listed here to keep them from every other engine's agent as well: the
# profile directory is where the exchanged access token sits.
_CLAUDE_FEDERATION_VARS = (
    "ANTHROPIC_FEDERATION_RULE_ID",
    "ANTHROPIC_ORGANIZATION_ID",
    "ANTHROPIC_SERVICE_ACCOUNT_ID",
    "ANTHROPIC_WORKSPACE_ID",
    "ANTHROPIC_IDENTITY_TOKEN_FILE",
    "ANTHROPIC_CONFIG_DIR",
    "ANTHROPIC_PROFILE",
)


def _agent_base_env(own_auth: Collection[str]) -> dict[str, str]:
    """The scrubbed base environment an agent subprocess inherits.

    The calling process legitimately holds cloud credentials (the back-test's
    corpus pull and mid-replay content-store reads) and every provider's API
    key, but the agent it spawns must hold only its own engine's auth — the
    same no-credential-in-agent-env posture the live cell workflows
    guard-assert before their agent steps. Drops every ``AWS_*`` variable
    except the region names, every credential-shaped name
    (:data:`_CREDENTIAL_SHAPE`) and every Claude federation name not in
    ``own_auth``, and every ``own_auth`` name set to the empty string: a
    workflow withholds one sign-in by setting its variable empty, and an empty
    key must not reach a CLI that would try it ahead of the other sign-in.
    """
    keep = set(own_auth)
    return {
        name: value
        for name, value in os.environ.items()
        if (name in keep and value != "")
        or (
            name not in keep
            and name not in _CLAUDE_FEDERATION_VARS
            and not (
                (name.startswith("AWS_") and name not in _AWS_REGION_VARS)
                or _CREDENTIAL_SHAPE.search(name)
            )
        )
    }


# Signatures on a failed agent invocation's stderr that mark a *transient* fault —
# the subprocess-surface analogue of :func:`fedcourtsai.courtlistener.is_transient`,
# which for the pull client's httpx exceptions treats an HTTP 429 (throttle) or a
# 5xx (server-side) or a network/timeout error as retryable and everything else
# (a deterministic 4xx like a 404) as not. The agent CLIs do not surface the HTTP
# status as a distinguishable exit code, so we recover the same split from the
# provider's error text on stderr. Anything that matches none of these reads as
# permanent — a content-filter trip or a context-length blowout is deterministic,
# and retrying it only re-spends the cell's tokens, exactly as is_transient
# refuses to retry a 404. The same set reads the error an engine reports inside
# its JSON result (:func:`classify_engine_attempt`), which is the only surface
# gemini's INVALID_STREAM reaches — and the one the cell workflows' gemini step
# classifies its attempts on, so the step and this runner share one set.
_TRANSIENT_FAILURE = re.compile(
    r"""
    # A bare 429 is a distinctive status with low false-positive risk, so it
    # stays broad; the 5xx set is pinned to the statuses providers actually
    # return (a general \b5\d\d\b would match any 500-599 number — a docket id,
    # token count, or line number on a *permanent* failure — and burn retries).
      \b429\b                          # HTTP 429 Too Many Requests
    | \b(?:500|502|503|504|529)\b      # server 5xx (+ Anthropic 529 overloaded)
    | quota[\s_-]*exceeded             # OpenAI / Gemini quota
    | insufficient[\s_-]*quota
    | rate[\s_-]*limit                 # throttling, all three providers
    | resource[\s_-]*exhausted         # Gemini RESOURCE_EXHAUSTED (429)
    | overloaded                       # Anthropic 529 overloaded_error
    | (?:timed?[\s_-]*out|timeout)     # network / gateway timeout
    | deadline[\s_-]*exceeded          # gRPC deadline
    | (?:temporarily[\s_-]*)?unavailable  # 503 UNAVAILABLE / temporarily unavailable
    | connection[\s_-]*(?:reset|error|refused|aborted)
    # Node's fetch rejects with "TypeError: fetch failed" whenever a request got
    # no response — a dropped socket, a refused connection, a DNS or TLS
    # failure — which is how the gemini CLI reports a lost model call
    # ("exception TypeError: fetch failed sending request"). A refusal that
    # persists (egress blocked, the localhost sidecar down) is retried too, as
    # `connection refused` above already is: the attempts are capped, and a
    # request that never left the runner spends no model tokens.
    | fetch[\s_-]*failed
    # Gemini's INVALID_STREAM ("Invalid stream: The model returned an empty
    # response or malformed tool call") arrives seconds into a cell while
    # sibling cells on the same model run to completion — a serving hiccup,
    # which is what this set is for. Anchored on the *stream* wording, which
    # covers both the JSON `type` and the prose, and on nothing else in that
    # message: "malformed tool call" a prompt can deterministically elicit, and
    # a bare "empty response" is also how a safety block or a MAX_TOKENS
    # truncation reads — both deterministic, both re-spent on every retry.
    | invalid[\s_-]*stream             # Gemini INVALID_STREAM
    # A response the server stopped sending part-way: Node's fetch (undici)
    # rejects the body with "TypeError: terminated", caused by a SocketError
    # "other side closed" (code UND_ERR_SOCKET), and the gemini CLI exits 1
    # reporting only `{"type": "Error", "message": "terminated"}`. The report
    # is read alone, so the bare message has to be recognized; it is anchored
    # as the whole of an error's message, ending its line, since "terminated"
    # inside a longer message is how an ended process or session reads, which
    # no retry clears. The cause's own wording covers a CLI that reports the
    # cause instead.
    | \b(?:Type)?Error:[ ]terminated[ \t\r]*$
    | UND_ERR_SOCKET
    | other[\s_-]*side[\s_-]*closed
    # Node's own spellings of the faults the alternatives above name in prose
    # (a reset, refused or aborted connection) and of the name that did not
    # resolve, which `fetch failed` stands for there, as they appear in an
    # error's `code` or its "read ECONNRESET" message. EPIPE is left out: it is
    # also how a local pipe whose reader crashed reads, which the next attempt
    # meets again.
    | \b(?:ECONNRESET|ECONNREFUSED|ECONNABORTED|EAI_AGAIN)\b
    | socket[\s_-]*hang[\s_-]*up
    """,
    re.IGNORECASE | re.MULTILINE | re.VERBOSE,
)

# The provider wording that marks a quota as *spent* rather than throttled, which
# the transient set above cannot tell apart on its own: a daily allowance arrives
# as the same 429 a momentary throttle does, and only the message says which. Each
# alternative is quoted from an engine's real output, with the engine named, since
# a guessed marker either never fires or fires on an ordinary throttle.
_TERMINAL_QUOTA = re.compile(
    r"""
      TerminalQuotaError   # gemini CLI's own terminal-quota error class
    # gemini again, the prose it prints with it: "You have exhausted your daily
    # quota on this model".
    | exhausted[\s_-]*your[\s_-]*daily[\s_-]*quota
    """,
    re.IGNORECASE | re.VERBOSE,
)

# A server-advertised backoff hint on stderr — an HTTP ``Retry-After`` header (or
# a provider message echoing it), in whole seconds. Honored in place of the
# computed backoff when present (still capped at ``backoff_max_seconds``), since
# the server's own hint is better than a blind exponential guess.
_RETRY_AFTER = re.compile(r"retry[\s_-]*after[\s:=]+(\d+)", re.IGNORECASE)


def _failure_is_terminal_quota(result: CommandResult) -> bool:
    """Whether a failed cell's stderr says the engine's quota is spent for good.

    A throttle clears within the retry budget and a spent daily allowance does
    not, yet both arrive as a 429 — so the ordinary 429 the transient set reads
    would spend the whole backoff budget on a certain failure, per cell, for the
    rest of a campaign. These markers are the provider's own terminal wording,
    and each is quoted from a message an engine actually emitted rather than
    guessed at: the ``gemini`` CLI raises ``TerminalQuotaError`` and prints "You
    have exhausted your daily quota on this model". The other two engines are
    absent because no observed message of theirs draws the distinction; until
    one does, their quota faults stay on the ordinary transient path, which is
    the conservative reading (a retried throttle costs backoff, a
    misclassified one costs the cell).
    """
    return _text_is_terminal_quota(result.stderr)


def _text_is_terminal_quota(text: str) -> bool:
    """The terminal-quota test over a fault's text, whichever surface carried it."""
    return bool(_TERMINAL_QUOTA.search(text))


def _text_is_transient(text: str) -> bool:
    """The transient test over a fault's text; a terminal quota overrides it."""
    if _text_is_terminal_quota(text):
        return False
    return bool(_TRANSIENT_FAILURE.search(text))


def _failure_is_transient(result: CommandResult) -> bool:
    """Whether a non-zero-exit cell is worth retrying, from its stderr signature.

    The subprocess-surface mirror of :func:`fedcourtsai.courtlistener.is_transient`
    (429 / 5xx / timeout are transient; a deterministic client error is not).
    Matches known-transient provider signatures on stderr; an unrecognized or
    empty stderr reads as permanent, so an unclassifiable failure is not retried.

    A terminal quota (:func:`_failure_is_terminal_quota`) overrides the whole
    transient set, because its message carries the ordinary throttle signatures
    too — a 429, the word quota — and matching those first would retry the one
    fault that cannot clear.
    """
    return _text_is_transient(result.stderr)


class AttemptClass(StrEnum):
    """What one finished engine invocation amounted to, for an in-step retry.

    ``ok`` — the engine reported no fault; ``transient`` — a fault the
    signature set above reads as a serving hiccup, worth a fresh attempt;
    ``terminal_quota`` — the allowance is spent, which no attempt can clear;
    ``permanent`` — anything else, including a fault nothing recognizes.
    """

    ok = "ok"
    transient = "transient"
    terminal_quota = "terminal_quota"
    permanent = "permanent"


def engine_result_error(stdout: str) -> str | None:
    """The fault an engine reported *inside* its JSON result, as text, if any.

    gemini-cli's ``--output-format json`` ends a turn whose stream went bad
    with an ordinary zero exit and a result object carrying
    ``"error": {"type": "INVALID_STREAM", "message": ...}`` — so the exit code
    says nothing, and the fault is visible only here. The type and message are
    joined so the signature set reads both, as it reads a stderr line. Anything
    that does not parse as one JSON object with a non-empty ``error`` is no
    reported fault. (gemini-cli 0.49.0; re-check on a CLI bump.)
    """
    try:
        result = json.loads(stdout)
    except ValueError:
        return None
    if not isinstance(result, dict):
        return None
    error = result.get("error")
    if isinstance(error, dict):
        parts = [str(error.get(key) or "") for key in ("type", "message")]
        return ": ".join(part for part in parts if part) or None
    if isinstance(error, str) and error:
        return error
    return None


def classify_engine_attempt(returncode: int, stdout: str, stderr: str) -> AttemptClass:
    """Classify one finished engine invocation with the runner's own signatures.

    The one classifier the cell workflows' gemini step reads (through
    ``fedcourts engine-attempt-class``), built on the same signature set the
    local runner's retry loop reads, so the two cannot drift apart on what
    counts as transient.

    A zero exit with no error in the JSON result is ``ok``. A zero exit *with*
    one is classified on that error's text alone — the CLI's own verdict on the
    turn — and not on stderr, where a clean exit leaves incidental warnings that
    could carry a signature word.

    A non-zero exit is classified on the fault that ended it. Where the engine
    reported one — the error in its JSON result, or the same object where the
    CLI leaves it on stderr (:func:`_stderr_result_error`) — that error's text
    is read alone: the rest of stderr holds whatever the turn met and recovered
    from on the way, and a model call the CLI retried itself ("fetch failed")
    is not why a turn later refused with a client error ended. Where the engine
    reported nothing, the whole of stderr is read, as
    :func:`_failure_is_transient` reads it: no line of it is marked as the last
    word, and a throttle read as permanent costs the cell where a permanent
    fault retried costs only the capped attempts. Two limits follow from
    reading the report alone, both to re-check on a CLI bump: the report is its
    ``type`` and ``message``, so a status carried only in another field is not
    read; and the object on stderr is the latest line-opening JSON object with
    an ``error``, whoever wrote it, so one a tool logged ahead of an unreported
    fault is read in that fault's place. A terminal quota overrides
    the transient set on whichever text is read, as it does in the runner's
    retry loop.
    """
    error = engine_result_error(stdout)
    if returncode == 0:
        if error is None:
            return AttemptClass.ok
        text = error
    else:
        reported = error if error is not None else _stderr_result_error(stderr)
        text = reported if reported is not None else stderr
    if _text_is_terminal_quota(text):
        return AttemptClass.terminal_quota
    if _text_is_transient(text):
        return AttemptClass.transient
    return AttemptClass.permanent


#: The longest fault text :func:`engine_attempt_fault` prints.
FAULT_TEXT_MAX = 160

# A run of key-shaped characters long enough to be a credential, a session id or
# a signed-URL parameter that the harness's credential scan has no shape for:
# the catch-all after it, before a fault's text lands in a public annotation.
_LONG_TOKEN = re.compile(r"[A-Za-z0-9_+/=-]{24,}")
# Everything an annotation line may keep. No ``%`` (the runner's workflow-command
# escape), no ``<``/``>`` or backtick, no line break, and none of the ``(`` ``)``
# ``;`` the step's own line punctuates with, so the fault cannot mimic it.
_FAULT_UNSAFE = re.compile(r"[^A-Za-z0-9 _.,:'#/-]")


def _stderr_result_error(stderr: str) -> str | None:
    """The error object an engine left on its stderr, if any.

    On a failed exit gemini-cli writes the stack and then the same
    ``{"session_id": …, "error": {…}}`` object its JSON result would carry to
    stderr, leaving stdout empty. Each line that opens with ``{`` is tried as the
    start of one JSON object, latest first, whatever follows it; the first that
    decodes with an ``error`` wins. (gemini-cli 0.49.0; re-check on a CLI bump.)
    """
    lines = stderr.splitlines()
    decoder = json.JSONDecoder()
    for start in range(len(lines) - 1, -1, -1):
        if not lines[start].startswith("{"):
            continue
        try:
            obj, _ = decoder.raw_decode("\n".join(lines[start:]))
        except ValueError:
            continue
        error = engine_result_error(json.dumps(obj))
        if error is not None:
            return error
    return None


def engine_reported_error(stdout: str, stderr: str) -> bool:
    """Whether the engine itself reported the error its attempt ended on.

    True where the JSON result on stdout carries an ``error``, or the CLI left
    the same object on stderr as it does on a failed exit. That object is the
    engine's own account of a fault it met and gave up on, which a process
    ended from outside (a deadline's signal, a crash) does not leave: the
    classifier calls any unrecognized failing exit ``permanent``, so the class
    alone cannot tell the two apart.
    """
    return engine_result_error(stdout) is not None or _stderr_result_error(stderr) is not None


# A JavaScript stack frame: ``at fn (file.js:1:2)``, ``at async fn (…)`` or a bare
# ``at file.js:1:2`` — a location at the end, not just a leading "at".
_STACK_FRAME = re.compile(r"^\s*at\s.*(?:\(.*:\d+:\d+\)|:\d+:\d+)$")


def _screen_fault(text: str) -> str:
    """``text`` made safe for an annotation line; empty when nothing survives."""
    text = _LONG_TOKEN.sub("REDACTED", redact_credentials(text))
    return " ".join(_FAULT_UNSAFE.sub(" ", text).split())


def engine_attempt_fault(stdout: str, stderr: str) -> str | None:
    """One screened line naming what a failed engine attempt reported, if anything.

    For the annotation the cells' gemini step writes after an attempt's verdict,
    so a reader of the run's check annotations sees the fault without opening
    the job log. Read in order: the error in the JSON result on stdout, the same
    object where the CLI left it on stderr, then stderr's last line that is not
    a stack frame and still says something once screened (a closing brace does
    not). The text is screened for an annotation: redacted with the harness's
    credential scan (:func:`fedcourtsai.secretscan.redact_credentials`) and any
    other key-shaped run of 24 or more characters — which takes long
    identifiers and paths with it — characters outside a plain set replaced and
    whitespace collapsed, and the line cut at :data:`FAULT_TEXT_MAX`. ``None``
    when nothing is left.
    """
    reported = engine_result_error(stdout) or _stderr_result_error(stderr)
    if reported is not None:
        text = _screen_fault(reported)
    else:
        candidates = [
            _screen_fault(line) for line in stderr.splitlines() if not _STACK_FRAME.match(line)
        ]
        text = next((line for line in reversed(candidates) if line), "")
    if len(text) > FAULT_TEXT_MAX:
        text = text[: FAULT_TEXT_MAX - 3].rstrip() + "..."
    return text or None


def _retry_after_seconds(stderr: str) -> float | None:
    """The server's ``Retry-After`` hint in seconds if the stderr carries one."""
    match = _RETRY_AFTER.search(stderr)
    return float(match.group(1)) if match else None


def _full_jitter(ceiling: float) -> float:
    """Full-jitter default: a uniform draw in ``[0, ceiling]``.

    "Exponential backoff and jitter" (the AWS architecture note): spreading each
    retry uniformly below its exponential ceiling desynchronizes cells that were
    throttled together, so a fleet of 429'd cells does not stampede the upstream
    in lockstep on every retry. Injectable (:attr:`AgenticRunner.jitter`) so a
    test can make the wait deterministic.
    """
    return random.uniform(0.0, ceiling)


def _backoff_delay(
    attempt: int,
    result: CommandResult,
    base: float,
    cap: float,
    jitter: Callable[[float], float],
) -> float:
    """Seconds to wait before retry ``attempt`` (1-based over the *failed* tries).

    Honors a server ``Retry-After`` when the failure surfaced one; otherwise an
    exponential ceiling ``base * 2**(attempt-1)`` passed through ``jitter``. Both
    are capped at ``cap`` so a wait cannot read as a hang inside the CI job.
    """
    retry_after = _retry_after_seconds(result.stderr)
    if retry_after is not None:
        # Retry-After is a *floor*, not a ceiling — waiting less than the server
        # asked only re-trips the limit — so jitter is ADDED on top of it (not
        # applied below it) to still desync cells that share the same hint.
        return min(cap, retry_after + jitter(base))
    ceiling = min(cap, base * (2 ** (attempt - 1)))
    return jitter(ceiling)


_FAULT_TYPE = re.compile(r"[A-Za-z0-9_]{1,64}")


def _result_fault_type(stdout: str) -> str | None:
    """The fault's own type name from a result object, shape-screened, or ``None``.

    Only the type reaches a failure message, and only as a bare identifier: the
    message lands in a back-test report's lost-cell record, and a result object
    is the agent's turn's to shape, so its free text never rides along. The
    cells' gemini step screens the same field the same way for its warning.
    """
    try:
        result = json.loads(stdout)
    except ValueError:
        return None
    error = result.get("error") if isinstance(result, dict) else None
    kind = error.get("type") if isinstance(error, dict) else None
    return kind if isinstance(kind, str) and _FAULT_TYPE.fullmatch(kind) else None


def _added_since(snapshot: OutputSnapshot, path: Path) -> bool:
    """Whether ``path`` lies under the snapshot's root and was not there at the snapshot."""
    try:
        relative = Path(os.path.abspath(path)).relative_to(snapshot.root).as_posix()
    except ValueError:
        return False
    return relative not in snapshot.entries


@dataclass(frozen=True)
class AgenticRunner:
    """Drive a headless coding-agent CLI over one cell, off the shared seam.

    Subclasses supply :meth:`build_command` and name their engine's own auth
    variables in ``auth_vars``; this overlays a scrubbed ambient environment
    (:func:`_agent_base_env` — no cloud credentials, no other provider's key)
    with the cell contract, runs the command, and returns the artifacts the agent
    produced at the canonical paths. A non-zero exit is classified: a *transient*
    fault (429 / quota / 5xx / timeout / dropped stream —
    :func:`_failure_is_transient`) is retried
    with exponential backoff and jitter up to ``max_attempts``; a *permanent*
    fault (content filter, context length, auth) fails loudly and immediately.
    An engine that can report its fault inside a zero-exit result
    (:attr:`reads_result`) has every attempt classified on that result too.
    The ``command_runner`` seam lets tests assert on the built command — and drive
    the retry path — without spawning an agent; the ``sleep`` / ``jitter`` seams
    keep the backoff deterministic and instant under test.

    The retry knobs default to the shipped ``runner:`` ``tracking.yaml`` values so
    a directly-constructed runner (tests, ad-hoc use) behaves like production;
    :func:`get_runner` overrides them from the loaded :class:`RunnerConfig`.
    """

    backend: str
    engine: Engine
    model: str
    # The auth variable(s) this engine's CLI reads; every other
    # credential-shaped name is scrubbed from the spawned environment.
    auth_vars: tuple[str, ...] = ()
    # Default resolved in run() rather than stored as the field default: a
    # function-valued dataclass default reads to static analysis as a method on
    # the instance, so `self.command_runner(argv, env)` looks like a 3-arg call
    # to a 2-arg function. Keeping the default off the class sidesteps that.
    command_runner: CommandRunner | None = None
    # Transient-retry governor. Defaults mirror config.RunnerConfig / the shipped
    # tracking.yaml `runner:` section; get_runner() injects the configured values.
    max_attempts: int = 3
    backoff_base_seconds: float = 2.0
    backoff_max_seconds: float = 30.0
    # Backoff seams — the None-default / resolve-in-run trick again (see
    # command_runner): `sleep` blocks between retries, `jitter` maps an
    # exponential ceiling to an actual wait. Defaults are real time.sleep /
    # full-jitter; a test injects a recording no-op sleep and a deterministic
    # jitter so it neither waits nor flakes.
    sleep: Callable[[float], None] | None = None
    jitter: Callable[[float], float] | None = None
    # Whether this engine can end a failed turn with a zero exit, its fault
    # reported only inside the result object it prints: such an engine's stdout
    # is captured and every attempt is classified on it
    # (:meth:`_run_reading_result`). The others are classified on a non-zero
    # exit's stderr alone, their stdout left streaming uncaptured.
    reads_result: ClassVar[bool] = False

    def build_command(self, request: RunRequest) -> EngineCommand:  # pragma: no cover
        raise NotImplementedError

    def run(self, request: RunRequest) -> list[Path]:
        return self._run_with(request, {})

    def _run_with(self, request: RunRequest, extra_env: Mapping[str, str]) -> list[Path]:
        """The shared spawn, with an engine-specific env overlay under the cell
        contract (CodexRunner's run-scoped auth home), retrying transient faults.

        On a transient non-zero exit (429 / quota / 5xx / timeout / dropped
        stream) the command is
        re-run after an exponential-backoff-with-jitter wait, up to
        ``max_attempts`` total tries; a permanent fault, or the attempt cap, is a
        hard failure (:class:`EngineFailed`). The same command and env are reused
        across attempts — the cell contract is identical each try.

        A **terminal quota** is the one throttle-shaped fault on the permanent
        side (:func:`_failure_is_terminal_quota`): it fails on the first attempt,
        with no backoff, as :class:`EngineQuotaExhausted` — a subclass a caller
        can catch ahead of :class:`EngineFailed` to stop attempting that engine
        at all.
        """
        command = self.build_command(request)
        env = {**_agent_base_env(self.auth_vars), **extra_env, **command.env}
        sleep = self.sleep or time.sleep
        jitter = self.jitter or _full_jitter
        if self.reads_result:
            return self._run_reading_result(
                request,
                command,
                env,
                self.command_runner or _run_subprocess_capturing,
                sleep,
                jitter,
            )
        run_command = self.command_runner or _run_subprocess

        for attempt in range(1, self.max_attempts + 1):
            result = run_command(command.argv, env)
            if result.returncode == 0:
                return _produced_artifacts(request)
            base = (
                f"{self.backend} exited {result.returncode} "
                f"for cell {request.actor_id}/{request.event_id}"
            )
            if _failure_is_terminal_quota(result):
                # The allowance is spent, not throttled: the backoff budget would
                # buy three identical failures, and every later cell on this
                # engine would buy three more. Named apart so a caller can stop
                # attempting that engine instead of re-learning this per cell.
                raise EngineQuotaExhausted(
                    f"{base} (terminal quota: the engine's quota is exhausted "
                    "and no retry can clear it)"
                )
            if not _failure_is_transient(result):
                # Deterministic fault (content filter, context length, auth): a
                # retry would burn the same tokens for the same failure.
                raise EngineFailed(base)
            if attempt >= self.max_attempts:
                raise EngineFailed(
                    f"{base} after {attempt} attempts (transient failure, retry budget exhausted)"
                )
            sleep(
                _backoff_delay(
                    attempt, result, self.backoff_base_seconds, self.backoff_max_seconds, jitter
                )
            )
        # Unreachable: the loop returns on success or raises on the final attempt;
        # max_attempts >= 1 (RunnerConfig / the field) guarantees one iteration.
        raise AssertionError("retry loop exited without a result")  # pragma: no cover

    def _run_reading_result(
        self,
        request: RunRequest,
        command: EngineCommand,
        env: Mapping[str, str],
        run_command: CommandRunner,
        sleep: Callable[[float], None],
        jitter: Callable[[float], float],
    ) -> list[Path]:
        """The retry loop for an engine whose fault can arrive with a zero exit.

        The cell workflows' gemini step takes the same turns under the same
        rules (``scripts/gemini-cell.sh``), so a back-test cell and a live cell
        meet a bad stream alike:

        * **Every attempt is classified** by :func:`classify_engine_attempt`,
          over its exit code, its result object and its stderr; only a
          ``transient`` verdict retries, under this runner's backoff and
          attempt cap.
        * **Only from a clean output root.** The cell's output root is
          snapshotted before the first attempt and reset to that snapshot
          before each retry, so a half-written file from a failed turn is never
          read as the retry's output. An attempt that produced the cell's
          judgment artifact is not retried while that artifact holds to its
          schema (:func:`agent_output_validates`), since the retry would
          discard it; one whose artifact fails its schema is retried, since no
          reader would have kept it. Nor is an attempt retried that wrote its
          ``flags.json``, of which a fresh turn would know nothing, or whose
          root could not be snapshotted or reset.

        A zero-exit attempt that is not retried keeps what it produced, as the
        cell step does, and so does a failing exit on a fault the engine itself
        reported (:func:`engine_reported_error`) after the cell's output was
        complete (:func:`cell_outputs_complete`) and valid. A zero-exit attempt that
        produced nothing raises instead, so the caller records a classified
        failure rather than a cell that silently wrote nothing:
        :class:`EngineQuotaExhausted` for a spent quota, :class:`EngineFailed`
        otherwise. Any other non-zero exit raises as the shared loop does.
        """
        role = (
            FinalizeRole.predict if request.role == UsageRole.predictor else FinalizeRole.evaluate
        )
        events = request.event_paths
        flags = (
            events.prediction_flags(request.actor_id, request.run_id)
            if role is FinalizeRole.predict
            else events.evaluation_flags(request.actor_id, request.run_id)
        )
        root = cell_output_root(
            role,
            data_root=request.data_root,
            court=request.court_id,
            docket=request.docket_id,
            event=request.event_id,
            actor=request.actor_id,
            run_id=request.run_id,
        )
        snapshot: OutputSnapshot | None
        try:
            snapshot = snapshot_output_root(root)
        except (OSError, ValueError):
            snapshot = None
        cell = f"{request.actor_id}/{request.event_id}"

        for attempt in range(1, self.max_attempts + 1):
            result = run_command(command.argv, env)
            verdict = classify_engine_attempt(result.returncode, result.stdout, result.stderr)
            if verdict is AttemptClass.ok:
                return _produced_artifacts(request)
            produced = agent_produced_output(
                role,
                data_root=request.data_root,
                court=request.court_id,
                docket=request.docket_id,
                event=request.event_id,
                actor=request.actor_id,
                run_id=request.run_id,
            )
            base = f"{self.backend} exited {result.returncode} for cell {cell}"
            if result.returncode == 0:
                fault = _result_fault_type(result.stdout)
                base += f" reporting a {verdict.value} fault" + (f" ({fault})" if fault else "")
            if verdict is AttemptClass.terminal_quota and (result.returncode != 0 or not produced):
                raise EngineQuotaExhausted(
                    f"{base} (terminal quota: the engine's quota is exhausted "
                    "and no retry can clear it)"
                )
            keep = produced and agent_output_validates(
                role,
                data_root=request.data_root,
                court=request.court_id,
                docket=request.docket_id,
                event=request.event_id,
                actor=request.actor_id,
                run_id=request.run_id,
            )
            reason = self._retry_refusal(
                verdict, attempt, produced=keep, snapshot=snapshot, flags=flags
            )
            if reason is None:
                sleep(
                    _backoff_delay(
                        attempt, result, self.backoff_base_seconds, self.backoff_max_seconds, jitter
                    )
                )
                continue
            if result.returncode == 0 and produced:
                sys.stderr.write(f"{base}; not retried: {reason}; keeping its output\n")
                return _produced_artifacts(request)
            if (
                verdict in {AttemptClass.transient, AttemptClass.permanent}
                and engine_reported_error(result.stdout, result.stderr)
                and keep
                and cell_outputs_complete(
                    role,
                    data_root=request.data_root,
                    court=request.court_id,
                    docket=request.docket_id,
                    event=request.event_id,
                    actor=request.actor_id,
                    run_id=request.run_id,
                )
            ):
                sys.stderr.write(
                    f"{base} on a fault the engine reported after the cell's output was complete "
                    "and valid; keeping its output\n"
                )
                return _produced_artifacts(request)
            raise EngineFailed(f"{base} ({reason})" if verdict is AttemptClass.transient else base)
        raise AssertionError("retry loop exited without a result")  # pragma: no cover

    def _retry_refusal(
        self,
        verdict: AttemptClass,
        attempt: int,
        *,
        produced: bool,
        snapshot: OutputSnapshot | None,
        flags: Path,
    ) -> str | None:
        """Why a failed attempt is not retried, or ``None`` once its root is reset for one.

        The cell step's checks, and the reset after all of them: a root is only
        cleared once nothing in it is worth keeping.
        """
        refusal: str | None = None
        if verdict is not AttemptClass.transient:
            refusal = "the fault is not a transient one"
        elif attempt >= self.max_attempts:
            refusal = f"transient failure after {attempt} attempts, retry budget exhausted"
        elif produced:
            refusal = "the attempt produced the cell's output, which a retry would discard"
        elif snapshot is None:
            refusal = "the output root could not be snapshotted, so it cannot be reset"
        elif flags.is_file() and _added_since(snapshot, flags):
            refusal = (
                "the attempt wrote the cell's flags.json, "
                "a disclosure a fresh session would know nothing of"
            )
        else:
            try:
                reset_output_root(snapshot)
            except (OSError, ValueError):
                refusal = "the output root could not be reset to its snapshot"
        return refusal


@dataclass(frozen=True)
class ClaudeCodeRunner(AgenticRunner):
    """Run the ``claude`` CLI headless, mirroring ``run-predict``'s claude-code step.

    Auth is inherited from the environment: ``ANTHROPIC_API_KEY`` (pay-per-token),
    the federated sign-in a workflow stands up with its ``claude-federation``
    action (:data:`_CLAUDE_FEDERATION_VARS`, billed to the same workspace), or —
    for local iteration that does not bill per token — the subscription
    ``CLAUDE_CODE_OAUTH_TOKEN`` from ``claude setup-token``.
    """

    backend: str = "claude-code"
    engine: Engine = Engine.claude_code
    model: str = _CLAUDE_MODEL
    auth_vars: tuple[str, ...] = (
        "ANTHROPIC_API_KEY",
        "ANTHROPIC_AUTH_TOKEN",
        "CLAUDE_CODE_OAUTH_TOKEN",
        *_CLAUDE_FEDERATION_VARS,
    )
    max_turns: int = _MAX_TURNS

    def build_command(self, request: RunRequest) -> EngineCommand:
        argv = [
            "claude",
            "-p",
            _claude_instruction(request, self.model),
            "--model",
            self.model,
            "--max-turns",
            str(self.max_turns),
            "--permission-mode",
            "bypassPermissions",
        ]
        return EngineCommand(argv=argv, env=_cell_env(request, self.model))


@dataclass(frozen=True)
class CodexRunner(AgenticRunner):
    """Run the ``codex`` CLI headless, mirroring ``run-evaluate``'s codex step.

    Codex gets the same inline-identifier kickoff prompt as the other engines
    (as the workflow's ``prompt`` input now does). It signs in one of three
    ways, chosen by the environment.

    A workflow's federated sign-in names a localhost Responses API proxy by
    its port (:data:`CODEX_PROXY_PORT_VAR`). The proxy holds the credential
    and renews it, so the CLI is pointed at it as a model provider of its own
    and is handed nothing: no login runs and no key is stored. A key set
    beside the port is refused rather than chosen between.

    ``OPENAI_API_KEY`` is the key path — but unlike the other CLIs, ``codex
    exec`` never reads it from the environment: with only the variable set,
    requests go out with no credential at all and 401. The one supported
    API-key path is ``codex login --with-api-key``, which stores the key
    under ``CODEX_HOME``, so :meth:`run` performs that login first whenever
    the variable is non-empty.

    With neither, an existing login is left to serve.

    The first two run in a run-scoped home: unless the caller sets
    ``CODEX_HOME`` itself, login and exec share a temp-dir home, so a run
    never clobbers a dev box's ``~/.codex`` subscription login, a runner's
    at-rest key stays in the disposable temp dir, and the session rollouts
    land where a workflow looks for them under either sign-in.
    """

    backend: str = "codex"
    engine: Engine = Engine.codex
    model: str = _CODEX_MODEL
    auth_vars: tuple[str, ...] = ("OPENAI_API_KEY",)
    # Separate injectable seam for the login step (see CodexLoginRunner);
    # default resolved in run() for the same reason as command_runner's.
    login_runner: CodexLoginRunner | None = None

    def run(self, request: RunRequest) -> list[Path]:
        overlay: dict[str, str] = {}
        api_key = os.environ.get("OPENAI_API_KEY")
        proxied = _codex_proxy_port() is not None
        if proxied and api_key:
            raise EngineFailed(
                f"{CODEX_PROXY_PORT_VAR} and OPENAI_API_KEY are both set; "
                f"cell {request.actor_id}/{request.event_id} has two sign-ins "
                "and runs under neither"
            )
        if (proxied or api_key) and "CODEX_HOME" not in os.environ:
            home = Path(tempfile.gettempdir()) / f"fedcourts-codex-home-{os.getpid()}"
            home.mkdir(parents=True, exist_ok=True)
            overlay["CODEX_HOME"] = str(home)
        if api_key:
            login = self.login_runner or _codex_login
            code = login(api_key, {**_agent_base_env(self.auth_vars), **overlay})
            if code != 0:
                raise EngineFailed(
                    f"codex login --with-api-key exited {code}; "
                    f"cell {request.actor_id}/{request.event_id} cannot authenticate"
                )
        return self._run_with(request, overlay)

    def build_command(self, request: RunRequest) -> EngineCommand:
        argv = [
            "codex",
            "exec",
            "--model",
            self.model,
            "--sandbox",
            "workspace-write",
            # Grant spawned commands network, as the live codex step does: the
            # workspace-write sandbox denies it by default, which would leave a
            # replay/cascade codex cell unable to retrieve where the other
            # engines can.
            "-c",
            "sandbox_workspace_write.network_access=true",
            # Web search defaults to `cached`, which cannot reach the open
            # web, and `exec` has no `--search` flag — so select `live`
            # through config to match claude and gemini, which both carry it.
            # In lockstep with the live codex steps.
            "-c",
            "web_search=live",
            *_codex_proxy_overrides(),
            _claude_instruction(request, self.model),
        ]
        return EngineCommand(argv=argv, env=_cell_env(request, self.model))


@dataclass(frozen=True)
class GeminiRunner(AgenticRunner):
    """Run the ``gemini`` CLI headless, mirroring ``run-predict``'s Gemini step.

    Gemini drives its CLI directly — ``gemini --yolo --model M --prompt P
    --output-format json`` — the same headless call the workflow makes (the
    upstream ``run-gemini-cli`` action pulls unpinned actions the org's
    SHA-pinning policy rejects, so it is bypassed there too). Auth is the
    inherited ``GEMINI_API_KEY``; a headless run must trust the workspace
    explicitly (``GEMINI_CLI_TRUST_WORKSPACE=true``) or the CLI exits 55, and a
    cell writing outside the workspace boundary its file tools enforce needs its
    own case tree under that root passed as ``--include-directories`` (see
    :meth:`build_command`). As in
    the workflow, the cell identifiers ride inline in the prompt: Gemini's CLI
    sanitizer runs strict whenever ``GITHUB_SHA`` is set and strips every custom
    env var from the agent's shell **unless the workspace's
    ``.gemini/settings.json`` allowlists it** under
    ``security.environmentVariableRedaction.allowed`` — which the workflows
    (run-predict / run-evaluate / run-backtest) write with the ``_cell_env``
    contract, so in CI that contract reaches the shell too. The inline channel
    stays authoritative and is the fallback that always holds: a harness run with
    no such settings file (a bare local invocation) has only the prompt.
    """

    backend: str = "gemini"
    engine: Engine = Engine.gemini
    model: str = _GEMINI_MODEL
    # gemini-cli ends a turn whose stream went bad (INVALID_STREAM) with a zero
    # exit and the fault inside its JSON result.
    reads_result: ClassVar[bool] = True
    auth_vars: tuple[str, ...] = (
        "GEMINI_API_KEY",
        "GOOGLE_API_KEY",
        "GOOGLE_APPLICATION_CREDENTIALS",
    )

    def build_command(self, request: RunRequest) -> EngineCommand:
        argv = [
            "gemini",
            "--yolo",
            "--model",
            self.model,
        ]
        # Gemini's file tools (write_file / read_file / list_directory) refuse
        # any path outside the workspace, which is the launch directory plus the
        # CLI's own per-project temp dir — a refusal the model can only work
        # around through run_shell_command, at several extra turns a cell. A
        # cell whose output root is not the ledger writes under a scratch tree
        # (the cert back-test's `--work-dir`, a cascade over a temp tree) that
        # is neither, so that root is admitted into the workspace explicitly, on
        # exactly the condition :func:`_output_root_block` names it absolutely
        # on. The ledger is the right proxy for "inside the launch directory":
        # it is the checkout's own `data/`, resolved against the working
        # directory the CLI is launched from in every invocation shape here, so
        # a ledger cell needs no admission and its command line stays
        # byte-identical to the one the cell workflows hand the CLI.
        #
        # Admission is also what makes a directory a `GEMINI.md` context-file
        # discovery root — at startup, and again whenever a file tool touches a
        # path under it — so only the cell's own case tree is admitted (see
        # :func:`_admitted_workspace_root`), never the shared work root; the
        # checkout is a discovery root already, and `run-backtest.yml` states
        # the residual beside the root it creates. The
        # CLI splits the value on commas (`coerce: coerceCommaSeparated`), so a
        # hand-passed `--work-dir` holding one is admitted as two directories
        # that do not exist and the cell degrades to the shell path rather than
        # failing; mktemp never produces one. Both are gemini-cli 0.49.0
        # behaviour — re-check on any CLI bump.
        admitted = _admitted_workspace_root(request)
        if admitted is not None:
            argv += ["--include-directories", admitted.as_posix()]
        argv += [
            "--prompt",
            _claude_instruction(request, self.model),
            "--output-format",
            "json",
        ]
        env = {**_cell_env(request, self.model), "GEMINI_CLI_TRUST_WORKSPACE": "true"}
        return EngineCommand(argv=argv, env=env)


# --- replay backend ------------------------------------------------------------
#
# The offline `replay` engine emits a captured real cell's prediction from a
# committed cassette, then scores it with the stub's deterministic evaluate path.
# It exists to exercise the *consumers* of realistic agent output (the scoring
# metrics, the leaderboard roll-up) — which the stub's trivial floor cannot — with
# no model call and no network.

_CASSETTE_PREDICTION = "prediction.json"
_CASSETTE_REASONING = "reasoning.md"
_CASSETTE_PREDICTED_REASONING = "predicted_reasoning.md"


class ReplayUnavailable(EngineUnavailable):
    """The ``replay`` backend was selected but no cassette directory is configured."""

    def __init__(self) -> None:
        RuntimeError.__init__(
            self,
            "the 'replay' backend needs a cassette directory; set FEDCOURTS_REPLAY_ROOT "
            "to a recorded cassette (see tests/cassettes) or use the offline `--engine stub`",
        )


@dataclass(frozen=True)
class ReplayRunner(StubRunner):
    """Offline engine that replays a captured prediction, then scores it for real.

    A predict cell re-emits the cassette's recorded ``prediction.json`` /
    ``reasoning.md`` — a real calibrated forecast with panel votes — rebinding only
    the cell *identity* (case, event, predictor, run) to the request while keeping
    the recorded forecast verbatim. It replays a ``predicted_reasoning.md`` only when
    the cassette carries one, so a cassette stays a faithful capture of whatever the
    recorded cell wrote — and one without that document doubles as the fixture proving
    a prediction naming no forecast still validates.
    An evaluate cell reuses :class:`StubRunner`'s
    evaluate path unchanged, so the deterministic scoring (Brier, vote accuracy) —
    the consume path under test — runs over realistic input rather than the stub
    floor. The cassette is read-only; nothing here calls a model or the network.
    """

    backend: str = "replay"
    cassette_root: Path | None = None

    def _predict(self, request: RunRequest) -> list[Path]:
        if self.cassette_root is None:
            raise ReplayUnavailable
        recorded = read_model(self.cassette_root / _CASSETTE_PREDICTION, Prediction)
        events = request.event_paths
        # A cassette need not carry a forecast document. The emitted pointer tracks
        # what is actually replayed, so the prediction never names a file this run
        # did not write.
        recorded_forecast = self.cassette_root / _CASSETTE_PREDICTED_REASONING
        predicted_md_path = (
            events.predicted_reasoning(request.actor_id, request.run_id)
            if recorded_forecast.is_file()
            else None
        )
        # Keep the recorded forecast (probability, disposition, votes, …); rebind
        # only the identity fields to the cell being produced.
        prediction = recorded.model_copy(
            update={
                "case_id": request.case_id,
                "event_id": request.event_id,
                "predictor_id": request.actor_id,
                "run_id": request.run_id,
                "created_at": _created_at(request.run_id),
                "input_snapshot": _input_snapshot(request),
                "predicted_reasoning_doc": (
                    predicted_md_path.name if predicted_md_path is not None else None
                ),
            }
        )
        json_path = events.prediction(request.actor_id, request.run_id)
        md_path = events.reasoning(request.actor_id, request.run_id)
        write_json(json_path, prediction)
        _write_text(md_path, (self.cassette_root / _CASSETTE_REASONING).read_text())
        written = [json_path, md_path]
        if predicted_md_path is not None:
            _write_text(predicted_md_path, recorded_forecast.read_text())
            written.append(predicted_md_path)
        return sorted(written)


def _make_replay_runner() -> Runner:
    """Construct the replay runner from the configured cassette directory.

    Reads ``FEDCOURTS_REPLAY_ROOT`` via the settings so the zero-arg registry can
    build it; raises :class:`ReplayUnavailable` when no cassette is configured.
    """
    root = get_settings().replay_root
    if root is None:
        raise ReplayUnavailable
    return ReplayRunner(cassette_root=root)


def _agentic_backend(make: Callable[[], AgenticRunner]) -> Callable[[], Runner]:
    """A factory that builds an agent runner with the retry governor from config.

    ``make`` constructs the engine's runner with its own defaults; this overlays
    the transient-retry knobs read from ``tracking.yaml``'s ``runner:`` section.
    Reading them here — rather than baking constants into the classes — keeps that
    section the single tuning point, exactly as the ``pull`` governor's
    ``max_consecutive_transient_failures`` is read from the same file.
    """

    def build() -> Runner:
        cfg = load_runner_config(get_settings().config_root)
        return replace(
            make(),
            max_attempts=cfg.max_attempts,
            backoff_base_seconds=cfg.backoff_base_seconds,
            backoff_max_seconds=cfg.backoff_max_seconds,
        )

    return build


# Backends keyed by name, mirroring how the workflow selects an engine: the
# offline `stub` and `replay` plus the three real agents `local-cascade` and the
# cert back-test can drive.
_BACKENDS: dict[str, Callable[[], Runner]] = {
    "stub": StubRunner,
    "claude-code": _agentic_backend(ClaudeCodeRunner),
    "codex": _agentic_backend(CodexRunner),
    "gemini": _agentic_backend(GeminiRunner),
    "replay": _make_replay_runner,
}


def available_backends() -> tuple[str, ...]:
    """Every backend name :func:`get_runner` accepts, in registry order.

    The public read of ``_BACKENDS``, so a CLI help string can render the set
    rather than restate it — a hand-kept copy drifts the moment a backend lands,
    and ``--help`` is what a caller reads to discover what it may ask for.
    """
    return tuple(_BACKENDS)


def get_runner(backend: str = "stub") -> Runner:
    """Return the runner for ``backend`` (default the offline ``stub``).

    ``stub`` is deterministic and offline; ``replay`` is also offline but emits a
    captured prediction from the configured cassette (``FEDCOURTS_REPLAY_ROOT``);
    ``claude-code`` / ``codex`` / ``gemini`` drive the real headless agents
    (network + auth required). Raises ``KeyError`` for an unknown backend, naming
    the ones available, and :class:`ReplayUnavailable` if ``replay`` has no cassette.
    """
    try:
        factory = _BACKENDS[backend]
    except KeyError:
        raise KeyError(
            f"unknown runner backend {backend!r}; available: {sorted(_BACKENDS)}"
        ) from None
    return factory()
