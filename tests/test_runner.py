"""The offline ``stub`` runner backend produces schema-valid, validatable cells."""

from __future__ import annotations

import io
import json
import os
import signal
import sys
import tempfile
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from datetime import date
from itertools import pairwise
from pathlib import Path

import pytest
from typer.testing import CliRunner

from fedcourtsai.cli import app
from fedcourtsai.paths import CasePaths, EventPaths
from fedcourtsai.pipeline import runner as runner_module
from fedcourtsai.pipeline.runner import (
    DRAIN_CUTOFF_NOTICE,
    FAULT_TEXT_MAX,
    AttemptClass,
    ClaudeCodeRunner,
    CodexRunner,
    CommandResult,
    EngineFailed,
    EngineQuotaExhausted,
    EngineUnavailable,
    GeminiRunner,
    RunRequest,
    StubRunner,
    _backoff_delay,
    _failure_is_terminal_quota,
    _failure_is_transient,
    _input_snapshot,
    _pump,
    _run_subprocess,
    _run_subprocess_capturing,
    classify_engine_attempt,
    engine_attempt_fault,
    engine_result_error,
    get_runner,
    run_piped,
)
from fedcourtsai.process_version import ENGINE_RETRIEVAL
from fedcourtsai.schemas import (
    Disposition,
    Engine,
    Evaluation,
    Outcome,
    PredictableEvent,
    Prediction,
    PredictionContext,
    UsageRole,
)
from fedcourtsai.serialize import read_model, write_json, write_yaml

COURT = "ca9"
DOCKET = 64512345
EVENT = "evt-motion-stay"
PREDICTOR = "stub-baseline"
EVALUATOR = "stub-judge"
RUN = "20260628T120000Z"


@pytest.fixture(autouse=True)
def _no_ambient_codex_key(monkeypatch: pytest.MonkeyPatch) -> None:
    """A set OPENAI_API_KEY makes CodexRunner.run perform a real `codex login`
    unless the test injects login_runner — on a keyed dev shell that would
    spawn a real process. Structural guard: every test starts without the
    key (and without a caller CODEX_HOME); the login tests set it back
    explicitly."""
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("CODEX_HOME", raising=False)
    monkeypatch.delenv("FEDCOURTS_CODEX_PROXY_PORT", raising=False)


def _seed_event(data_root: Path) -> None:
    """Write the git event definition the ledger references expect for the case."""
    events = CasePaths(data_root, COURT, DOCKET).event(EVENT)
    write_yaml(
        events.event_file,
        PredictableEvent(
            event_id=EVENT,
            case_id=f"{COURT}/{DOCKET}",
            kind="motion",
            title="Motion to stay pending appeal",
        ),
    )


def _predict_request(data_root: Path, *, run: str = RUN, actor: str = PREDICTOR) -> RunRequest:
    return RunRequest(
        role=UsageRole.predictor,
        court_id=COURT,
        docket_id=DOCKET,
        event_id=EVENT,
        actor_id=actor,
        run_id=run,
        prompt=Path(".github/prompts/predict.md"),
        data_root=data_root,
    )


def _predict_artifacts(events: EventPaths, actor: str = PREDICTOR) -> list[Path]:
    """The three documents a predict cell leaves, in the sorted order runners report."""
    return sorted(
        [
            events.prediction(actor, RUN),
            events.reasoning(actor, RUN),
            events.predicted_reasoning(actor, RUN),
        ]
    )


def _evaluate_request(data_root: Path) -> RunRequest:
    return RunRequest(
        role=UsageRole.evaluator,
        court_id=COURT,
        docket_id=DOCKET,
        event_id=EVENT,
        actor_id=EVALUATOR,
        run_id=RUN,
        prompt=Path(".github/prompts/evaluate.md"),
        data_root=data_root,
    )


def _write_outcome(data_root: Path, disposition: Disposition, granted: int) -> None:
    events = CasePaths(data_root, COURT, DOCKET).event(EVENT)
    write_json(
        events.outcome,
        Outcome(
            case_id=f"{COURT}/{DOCKET}",
            event_id=EVENT,
            resolved_at=date(2026, 6, 28),
            actual_disposition=disposition,
            actual_granted=granted,
        ),
    )


# --- registry ------------------------------------------------------------------


def test_get_runner_returns_the_stub_backend() -> None:
    assert get_runner().backend == "stub"
    assert get_runner("stub").backend == "stub"


def test_get_runner_returns_the_real_engine_backends() -> None:
    assert get_runner("claude-code").backend == "claude-code"
    assert get_runner("codex").backend == "codex"
    assert get_runner("gemini").backend == "gemini"


def test_get_runner_rejects_unknown_backend() -> None:
    with pytest.raises(KeyError, match="unknown runner backend"):
        get_runner("does-not-exist")


# --- agentic engine backends ---------------------------------------------------


class _Recorder:
    """A `command_runner` seam that records the call and returns a canned result."""

    def __init__(self, code: int = 0, stderr: str = "") -> None:
        self.code = code
        self.stderr = stderr
        self.argv: list[str] = []
        self.env: dict[str, str] = {}

    def __call__(self, argv: Sequence[str], env: Mapping[str, str]) -> CommandResult:
        self.argv = list(argv)
        self.env = dict(env)
        return CommandResult(returncode=self.code, stderr=self.stderr)


def test_claude_runner_builds_the_workflow_env_contract(tmp_path: Path) -> None:
    recorder = _Recorder()
    runner = ClaudeCodeRunner(command_runner=recorder)

    # The agent "writes" the prediction documents the runner then reports.
    request = _predict_request(tmp_path / "data")
    StubRunner().run(request)
    written = runner.run(request)

    # The cell env-var contract is byte-identical to run-predict.yml's export.
    assert recorder.env["COURT_ID"] == COURT
    assert recorder.env["DOCKET_ID"] == str(DOCKET)
    assert recorder.env["EVENT_ID"] == EVENT
    assert recorder.env["PREDICTOR_ID"] == PREDICTOR
    assert recorder.env["RUN_ID"] == RUN
    assert recorder.env["MODEL_ID"] == "claude-fable-5-2"
    assert "EVALUATOR_ID" not in recorder.env
    # Live cells carry no replay clock; both halves are back-test-only.
    assert "DECIDED_BEFORE" not in recorder.env
    assert "REPLAY_CUTOFF" not in recorder.env
    # The command targets the `claude` CLI in print mode with the workflow's args.
    assert recorder.argv[0] == "claude"
    assert "-p" in recorder.argv
    assert "bypassPermissions" in recorder.argv
    assert "claude-fable-5-2" in recorder.argv
    # The registry prompt path rides in the instruction it passes the agent.
    assert ".github/prompts/predict.md" in recorder.argv[recorder.argv.index("-p") + 1]
    # It reports the artifacts the agent left at the canonical paths.
    events = CasePaths(tmp_path / "data", COURT, DOCKET).event(EVENT)
    assert written == _predict_artifacts(events)


def test_a_blind_replay_cell_exports_only_the_term_half(tmp_path: Path) -> None:
    recorder = _Recorder()
    runner = ClaudeCodeRunner(command_runner=recorder)
    request = _predict_request(tmp_path / "data")
    StubRunner().run(request)
    runner.run(replace(request, decided_before=1998))
    # Every replay cell carries its own October Term, which is what the prompt
    # contract anchors on and what it passes to `fedcourts query`. The blind arm
    # was given no cutoff, so there is no day half to export.
    assert recorder.env["DECIDED_BEFORE"] == "1998"
    assert "REPLAY_CUTOFF" not in recorder.env


def test_a_dated_replay_cell_exports_both_halves_of_the_clock(tmp_path: Path) -> None:
    recorder = _Recorder()
    runner = ClaudeCodeRunner(command_runner=recorder)
    request = _predict_request(tmp_path / "data")
    StubRunner().run(request)
    runner.run(replace(request, decided_before=2024, replay_cutoff=date(2026, 6, 30)))
    # The Term stays the case's own docket Term — never re-derived from the day,
    # which for this pair would read OT2025 — and the day rides beside it, where
    # `fedcourts query` reads it for itself and can only narrow what the Term
    # admitted.
    assert recorder.env["DECIDED_BEFORE"] == "2024"
    assert recorder.env["REPLAY_CUTOFF"] == "2026-06-30"


def test_evaluate_uses_the_evaluator_id_env_var(tmp_path: Path) -> None:
    recorder = _Recorder()
    runner = ClaudeCodeRunner(command_runner=recorder)
    runner.run(_evaluate_request(tmp_path / "data"))
    # An evaluate cell tags the actor under EVALUATOR_ID, never PREDICTOR_ID.
    assert recorder.env["EVALUATOR_ID"] == EVALUATOR
    assert "PREDICTOR_ID" not in recorder.env


def test_codex_runner_gets_the_inline_identifier_kickoff(tmp_path: Path) -> None:
    recorder = _Recorder()
    runner = CodexRunner(command_runner=recorder)
    runner.run(_predict_request(tmp_path / "data", actor=PREDICTOR))
    assert recorder.argv[:2] == ["codex", "exec"]
    assert "gpt-6.2-astra" in recorder.argv
    # Codex gets the same kickoff as the other engines (as the workflow's
    # `prompt` input does): the template by reference, the identifiers inline.
    kickoff = recorder.argv[-1]
    assert ".github/prompts/predict.md" in kickoff
    assert f"PREDICTOR_ID={PREDICTOR}" in kickoff
    assert "EVENT_ID=" in kickoff


def test_the_predict_kickoff_names_the_case_level_record_directory(tmp_path: Path) -> None:
    """A predict cell is told where its provisioned inputs are, in the kickoff.

    The template says it too, but the kickoff is the channel that survives an
    engine which never opens the template, and `record/` is case-level — a
    sibling of `events/` — so a cell hunting under its own event finds
    nothing. An evaluate cell gets no such line, because its staged inputs are
    not one directory; the asymmetry mirrors the two cell workflows and is
    pinned so neither half drifts into the other.
    """
    data_root = tmp_path / "data"
    predict = _Recorder()
    CodexRunner(command_runner=predict).run(_predict_request(data_root, actor=PREDICTOR))
    expected = (data_root / "cases" / COURT / str(DOCKET) / "record").as_posix()
    assert f"Your provisioned inputs are at {expected}/" in predict.argv[-1]

    evaluate = _Recorder()
    CodexRunner(command_runner=evaluate).run(_evaluate_request(data_root))
    assert "Your provisioned inputs are at" not in evaluate.argv[-1]


# The live predict kickoff, byte for byte. A cell writing to the repository
# ledger is the production path — what `run-predict.yml` hands its three engine
# steps — so nothing the harness learns about scratch roots may reach it. Pinned
# whole rather than by substring: the failure this guards against is an extra
# line, and every substring assertion in this file would pass with one.
_LEDGER_PREDICT_KICKOFF = """\
Read .github/prompts/predict.md, then produce the prediction for this cell:

COURT_ID={court}
DOCKET_ID={docket}
EVENT_ID={event}
PREDICTOR_ID={actor}
RUN_ID={run}
MODEL_ID={model}

Your provisioned inputs are at {record}/ — the case-level directory (a sibling \
of events/, not a child of it) holding the snapshot, context.json, and any \
provisioned documents.

These values are authoritative; the same identifiers are exported as \
environment variables on engines that pass them through, but if `$COURT_ID` \
expands empty in your shell, use the literals above. Write only the output \
files the prompt contract names for your cell. Do not commit, push, or open a \
PR. You run headless with no interactive input; if you are blocked, record it \
in flags.json and explain it in reasoning.md, then finish — do not wait for a \
reply."""


def test_a_ledger_cell_gets_the_production_kickoff_unchanged(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A cell writing to the ledger is told nothing extra about where to write.

    The output-root override exists for cells the harness places under a
    scratch root; the live lane is the ledger, and its kickoff must stay what
    the workflows hand their engines. The pin is the whole text, so a stray
    line cannot slip through a substring check.
    """
    data_root = tmp_path / "data"
    monkeypatch.setenv("FEDCOURTS_DATA_ROOT", str(data_root))
    recorder = _Recorder()
    runner = ClaudeCodeRunner(command_runner=recorder)
    runner.run(_predict_request(data_root))
    assert recorder.argv[recorder.argv.index("-p") + 1] == _LEDGER_PREDICT_KICKOFF.format(
        court=COURT,
        docket=DOCKET,
        event=EVENT,
        actor=PREDICTOR,
        run=RUN,
        model=runner.model,
        record=CasePaths(data_root, COURT, DOCKET).record.as_posix(),
    )

    evaluate = _Recorder()
    ClaudeCodeRunner(command_runner=evaluate).run(_evaluate_request(data_root))
    assert "Write your output files under" not in evaluate.argv[-1]


def test_a_scratch_root_cell_is_told_where_to_write_absolutely(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Off the ledger, the kickoff names the output directory and overrides the template.

    The prompt templates name a repo-relative `data/cases/...` output path,
    which is wrong for every cell the harness places under a scratch root — the
    cert back-test's work root, a cascade over a temp tree. An engine that
    followed the template wrote its six files into the checkout's `data/` while
    the runner read the work root, and the cell was lost; the instruction that
    removes the ambiguity belongs in the kickoff the harness composes, not in
    the frozen template. Asserted for all three engines, since the contract is
    delivered three separate times.
    """
    monkeypatch.setenv("FEDCOURTS_DATA_ROOT", str(tmp_path / "ledger"))
    work_root = tmp_path / "backtest-cells"
    kickoffs = []
    for build, flag in ((ClaudeCodeRunner, "-p"), (CodexRunner, None), (GeminiRunner, "--prompt")):
        recorder = _Recorder()
        build(command_runner=recorder).run(_predict_request(work_root))
        # Each engine carries the kickoff on its own argument: a flag's value
        # for claude and gemini, the trailing positional for codex.
        kickoffs.append(
            recorder.argv[-1] if flag is None else recorder.argv[recorder.argv.index(flag) + 1]
        )

    target = (
        CasePaths(work_root, COURT, DOCKET)
        .event(EVENT)
        .prediction_dir(PREDICTOR, RUN)
        .resolve()
        .as_posix()
    )
    for kickoff in kickoffs:
        assert f"Write your output files under {target}/ — and do not read" in kickoff
        # And it says which of the two paths governs, so an engine reading both
        # the template and the kickoff is not left to choose.
        assert "the `data/cases/...` output path the prompt template names" in kickoff
    # One contract, three deliveries: the three texts agree line for line
    # except MODEL_ID, which is each engine's own.
    without_model = {
        tuple(line for line in kickoff.splitlines() if not line.startswith("MODEL_ID="))
        for kickoff in kickoffs
    }
    assert len(without_model) == 1

    # An evaluate cell off the ledger gets the same override, pointed at the
    # directory its per-predictor outputs sit under.
    evaluate = _Recorder()
    CodexRunner(command_runner=evaluate).run(_evaluate_request(work_root))
    evaluations = (
        CasePaths(work_root, COURT, DOCKET).event(EVENT).evaluator_dir(EVALUATOR).resolve()
    )
    assert f"Write your output files under {evaluations.as_posix()}/ (" in evaluate.argv[-1]


def test_gemini_runner_builds_the_headless_yolo_call(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    data_root = tmp_path / "data"
    # The ledger, so this is the live lane's invocation: a cell off the ledger
    # carries one flag more (see the two tests below).
    monkeypatch.setenv("FEDCOURTS_DATA_ROOT", str(data_root))
    recorder = _Recorder()
    runner = GeminiRunner(command_runner=recorder)
    request = _predict_request(data_root)
    StubRunner().run(request)
    written = runner.run(request)

    # The command reproduces run-predict.yml's headless Gemini invocation.
    assert recorder.argv[:2] == ["gemini", "--yolo"]
    assert "gemini-4-carbon" in recorder.argv
    assert recorder.argv[-2:] == ["--output-format", "json"]
    # The kickoff prompt rides on --prompt: the template by reference, ids inline,
    # because Gemini's CLI strips the env-var channel from the agent's shell.
    kickoff = recorder.argv[recorder.argv.index("--prompt") + 1]
    assert ".github/prompts/predict.md" in kickoff
    assert f"PREDICTOR_ID={PREDICTOR}" in kickoff
    # A headless run must trust the workspace or the CLI exits 55; auth
    # (GEMINI_API_KEY) is inherited from the ambient environment, never set here.
    assert recorder.env["GEMINI_CLI_TRUST_WORKSPACE"] == "true"
    assert recorder.env["MODEL_ID"] == "gemini-4-carbon"
    # It reports the artifacts the agent left at the canonical paths.
    events = CasePaths(tmp_path / "data", COURT, DOCKET).event(EVENT)
    assert written == _predict_artifacts(events)


def test_a_ledger_gemini_cell_carries_no_workspace_flag(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A forward cell writes under the checkout's `data/`, already the workspace.

    Gemini's file tools are bounded to the launch directory and the CLI's own
    per-project temp dir. The live lane launches in the checkout and writes
    inside it, so nothing is admitted and the command line stays exactly what
    `run-predict.yml` / `run-evaluate.yml` hand the CLI. Pinned whole rather
    than by substring: the failure this guards against is an extra flag, and a
    substring assertion would pass with one.
    """
    data_root = tmp_path / "data"
    monkeypatch.setenv("FEDCOURTS_DATA_ROOT", str(data_root))
    recorder = _Recorder()
    runner = GeminiRunner(command_runner=recorder)
    request = _predict_request(data_root)
    StubRunner().run(request)
    runner.run(request)
    kickoff = recorder.argv[recorder.argv.index("--prompt") + 1]
    assert recorder.argv == [
        "gemini",
        "--yolo",
        "--model",
        runner.model,
        "--prompt",
        kickoff,
        "--output-format",
        "json",
    ]


def test_a_scratch_root_gemini_cell_admits_its_own_case_tree(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Off the ledger, the cell's case tree is passed as an extra workspace directory.

    A replay cell writes under the back-test's work root, which is outside both
    the launch directory and the CLI's per-project temp dir, so every
    `write_file` there is refused and the cell can only land through the shell
    tool. `--include-directories` takes the cell's own case tree absolutely, on
    the same condition the kickoff names its output directory absolutely on —
    never the work root, whose other cases' files would otherwise be
    `GEMINI.md` discovery roots for this cell.
    """
    monkeypatch.setenv("FEDCOURTS_DATA_ROOT", str(tmp_path / "ledger"))
    work_root = tmp_path / "backtest-cells"
    recorder = _Recorder()
    request = _predict_request(work_root)
    StubRunner().run(request)
    runner = GeminiRunner(command_runner=recorder)
    runner.run(request)
    kickoff = recorder.argv[recorder.argv.index("--prompt") + 1]
    case_tree = CasePaths(work_root.resolve(), COURT, DOCKET).base.as_posix()
    # Pinned whole, symmetric with the ledger test: the flag is additive and
    # nothing else about the call moves.
    assert recorder.argv == [
        "gemini",
        "--yolo",
        "--model",
        runner.model,
        "--include-directories",
        case_tree,
        "--prompt",
        kickoff,
        "--output-format",
        "json",
    ]
    assert ".github/prompts/predict.md" in kickoff

    # An evaluate cell off the ledger is admitted the same way — the boundary is
    # the tree, not the role.
    evaluate = _Recorder()
    GeminiRunner(command_runner=evaluate).run(_evaluate_request(work_root))
    assert evaluate.argv[evaluate.argv.index("--include-directories") + 1] == case_tree

    # The other two engines reach the work root under their own rules and gain
    # no flag from this.
    codex = _Recorder()
    CodexRunner(command_runner=codex).run(request)
    assert "--include-directories" not in codex.argv
    claude = _Recorder()
    ClaudeCodeRunner(command_runner=claude).run(request)
    assert "--include-directories" not in claude.argv


def test_a_gemini_cell_s_admission_holds_no_other_case_or_the_work_root(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The admitted directory is the cell's case tree and nothing above or beside it.

    Admission makes a directory a `GEMINI.md` discovery root, and the CLI's
    just-in-time discovery walks upward from a touched path only as far as that
    root. A context file planted at the work root, or in another case's tree,
    must therefore sit outside what this cell's CLI ever reads as instructions.
    """
    monkeypatch.setenv("FEDCOURTS_DATA_ROOT", str(tmp_path / "ledger"))
    work_root = tmp_path / "backtest-cells" / "gemini"
    recorder = _Recorder()
    request = _predict_request(work_root)
    StubRunner().run(request)
    GeminiRunner(command_runner=recorder).run(request)
    admitted = Path(recorder.argv[recorder.argv.index("--include-directories") + 1])
    assert recorder.argv.count("--include-directories") == 1
    assert admitted == CasePaths(work_root.resolve(), COURT, DOCKET).base
    other_case = CasePaths(work_root.resolve(), COURT, DOCKET + 1).base
    for outside in (work_root.resolve(), work_root.resolve() / "cases", other_case):
        assert not outside.is_relative_to(admitted)
    # The cell's own output directory still sits inside what is admitted.
    target = CasePaths(work_root.resolve(), COURT, DOCKET).event(EVENT)
    assert target.prediction_dir(PREDICTOR, request.run_id).is_relative_to(admitted)


def test_nonzero_exit_raises_engine_failed(tmp_path: Path) -> None:
    runner = ClaudeCodeRunner(command_runner=_Recorder(code=1))
    with pytest.raises(EngineFailed, match="exited 1"):
        runner.run(_predict_request(tmp_path / "data"))


def test_missing_binary_raises_engine_unavailable() -> None:
    # The default subprocess executor maps a missing CLI to a clear EngineUnavailable.
    with pytest.raises(EngineUnavailable, match="not on PATH"):
        _run_subprocess(["fedcourts-no-such-binary-xyz"], {})


# --- transient-retry-with-backoff --------------------------
#
# A cell that fails on a transient fault (429 / quota / 5xx / timeout) is retried
# with exponential backoff + jitter; a permanent fault (content filter, context
# length, auth) is a hard failure with no retry. The whole path is offline: the
# `command_runner` seam supplies the failure, and the injected `sleep` / `jitter`
# seams make the backoff instant and deterministic — no real waiting, no network.


class _SequenceRunner:
    """A `command_runner` that returns queued results in order, counting calls."""

    def __init__(self, results: list[CommandResult]) -> None:
        self._results = list(results)
        self.calls = 0

    def __call__(self, argv: Sequence[str], env: Mapping[str, str]) -> CommandResult:
        self.calls += 1
        return self._results.pop(0)


def _identity_jitter(ceiling: float) -> float:
    """Deterministic-in-test jitter: the exponential ceiling itself, so a test can
    assert exact backoff waits without the default's randomness."""
    return ceiling


def test_transient_failure_retries_then_succeeds(tmp_path: Path) -> None:
    request = _predict_request(tmp_path / "data")
    StubRunner().run(request)  # the agent "output" the successful retry then reports
    seq = _SequenceRunner([CommandResult(1, "HTTP 429 Quota exceeded"), CommandResult(0)])
    sleeps: list[float] = []
    runner = ClaudeCodeRunner(command_runner=seq, sleep=sleeps.append, jitter=_identity_jitter)

    written = runner.run(request)

    assert seq.calls == 2  # failed once (transient), retried, succeeded
    assert len(sleeps) == 1  # exactly one backoff wait between the two tries
    events = CasePaths(tmp_path / "data", COURT, DOCKET).event(EVENT)
    assert written == _predict_artifacts(events)


def test_permanent_failure_is_not_retried(tmp_path: Path) -> None:
    # A 400 content-filter trip is deterministic; retrying it only re-spends tokens.
    seq = _SequenceRunner([CommandResult(1, "Error 400: content filter blocked the request")])
    sleeps: list[float] = []
    runner = ClaudeCodeRunner(command_runner=seq, sleep=sleeps.append, jitter=_identity_jitter)

    with pytest.raises(EngineFailed, match="exited 1"):
        runner.run(_predict_request(tmp_path / "data"))

    assert seq.calls == 1  # one try, no retry
    assert sleeps == []  # and no backoff wait


def test_transient_failure_stops_at_the_attempt_cap(tmp_path: Path) -> None:
    # A persistently-degraded upstream exhausts the budget and hard-fails.
    seq = _SequenceRunner([CommandResult(1, "503 Service Unavailable")] * 3)
    sleeps: list[float] = []
    runner = ClaudeCodeRunner(
        command_runner=seq, max_attempts=3, sleep=sleeps.append, jitter=_identity_jitter
    )

    with pytest.raises(EngineFailed, match="retry budget exhausted"):
        runner.run(_predict_request(tmp_path / "data"))

    assert seq.calls == 3  # tried the full attempt budget
    assert len(sleeps) == 2  # a backoff between each pair of tries, none after the last


def test_a_terminal_quota_fails_at_once_and_names_the_cause(tmp_path: Path) -> None:
    """A spent daily allowance is not a throttle: one attempt, then a hard failure.

    The message carries a bare 429 and the word quota, so the ordinary transient
    set reads it as retryable — and the retry budget then buys three identical
    failures per cell. The terminal marker overrides that, and the failure is
    raised as its own type so a caller can stop attempting the engine instead of
    re-learning it cell by cell.
    """
    seq = _SequenceRunner(
        [
            CommandResult(
                1,
                "ApiError: 429 TerminalQuotaError: You have exhausted your daily "
                + "quota on this model.",
            )
        ]
    )
    sleeps: list[float] = []
    runner = ClaudeCodeRunner(command_runner=seq, sleep=sleeps.append, jitter=_identity_jitter)

    with pytest.raises(EngineQuotaExhausted, match="terminal quota"):
        runner.run(_predict_request(tmp_path / "data"))

    assert seq.calls == 1  # one try: no retry can clear a spent allowance
    assert sleeps == []  # and no backoff wait


def test_a_terminal_quota_failure_is_an_engine_failure() -> None:
    # The subclass relationship is the contract: a caller that absorbs failed
    # cells catches EngineFailed and still catches this one.
    assert issubclass(EngineQuotaExhausted, EngineFailed)


@pytest.mark.parametrize(
    "stderr",
    [
        "TerminalQuotaError",
        "429 TerminalQuotaError: You have exhausted your daily quota on this model",
        "you have exhausted your daily quota",
    ],
)
def test_terminal_quota_signatures_are_not_retryable(stderr: str) -> None:
    assert _failure_is_terminal_quota(CommandResult(1, stderr))
    assert not _failure_is_transient(CommandResult(1, stderr))


@pytest.mark.parametrize(
    "stderr",
    [
        # An ordinary throttle keeps the retry it has always had: it clears
        # within the budget, and refusing to retry it would lose a cell that
        # would have come back.
        "HTTP 429 Too Many Requests",
        "429 Quota exceeded for quota metric 'generate requests'",
        "rate limit reached; retry-after: 30",
    ],
)
def test_an_ordinary_throttle_is_still_transient(stderr: str) -> None:
    assert not _failure_is_terminal_quota(CommandResult(1, stderr))
    assert _failure_is_transient(CommandResult(1, stderr))


def test_backoff_grows_exponentially_and_is_capped(tmp_path: Path) -> None:
    request = _predict_request(tmp_path / "data")
    StubRunner().run(request)
    # Four transient failures then success; base 2, cap 10, identity jitter so the
    # ceiling is the wait: 2, 4, 8, then the exponential is capped at 10.
    seq = _SequenceRunner([CommandResult(1, "429 quota exceeded")] * 4 + [CommandResult(0)])
    sleeps: list[float] = []
    runner = ClaudeCodeRunner(
        command_runner=seq,
        max_attempts=5,
        backoff_base_seconds=2.0,
        backoff_max_seconds=10.0,
        sleep=sleeps.append,
        jitter=_identity_jitter,
    )

    runner.run(request)

    assert sleeps == [2.0, 4.0, 8.0, 10.0]


def test_retry_after_hint_is_honored_with_jitter_added_on_top(tmp_path: Path) -> None:
    request = _predict_request(tmp_path / "data")
    StubRunner().run(request)
    seq = _SequenceRunner(
        [CommandResult(1, "429 Too Many Requests; Retry-After: 7"), CommandResult(0)]
    )
    sleeps: list[float] = []
    runner = ClaudeCodeRunner(
        command_runner=seq,
        backoff_base_seconds=2.0,
        sleep=sleeps.append,
        jitter=_identity_jitter,
    )
    runner.run(request)
    # Retry-After (7) is a floor honored in full, with jitter (here identity of the
    # base, 2) added ON TOP to desync cells sharing the hint — never applied below.
    assert sleeps == [9.0]


def test_retry_after_hint_is_capped_at_backoff_max(tmp_path: Path) -> None:
    request = _predict_request(tmp_path / "data")
    StubRunner().run(request)
    # A large retry-after is bounded so a retrying cell cannot sleep into the CI
    # job timeout — the same bound the exponential ceiling gets.
    seq = _SequenceRunner([CommandResult(1, "429 retry-after: 999"), CommandResult(0)])
    sleeps: list[float] = []
    runner = ClaudeCodeRunner(
        command_runner=seq, backoff_max_seconds=30.0, sleep=sleeps.append, jitter=_identity_jitter
    )
    runner.run(request)
    assert sleeps == [30.0]


@pytest.mark.parametrize(
    "stderr",
    [
        "HTTP 429 Too Many Requests",
        "Quota exceeded for this model",
        "insufficient_quota",
        "503 Service Unavailable",
        "500 Internal Server Error",
        "error: RESOURCE_EXHAUSTED",
        "overloaded_error: the model is overloaded",
        "the request timed out",
        "deadline exceeded",
        "Connection reset by peer",
        # Node's fetch losing the model call, as the gemini CLI reports it.
        "TypeError: fetch failed",
        # Gemini's INVALID_STREAM envelope, as the CLI writes it on exit.
        '{"error":{"type":"INVALID_STREAM","message":"Invalid stream: The model '
        + 'returned an empty response or malformed tool call."}}',
        # A response the server stopped sending part-way, in each wording
        # Node's fetch gives it: the rejection, its cause, and the cause's code.
        "Error: terminated",
        "Error when talking to Gemini API TypeError: terminated\n    at Fetch.onAborted",
        "[cause]: SocketError: other side closed",
        "code: 'UND_ERR_SOCKET',",
        # Node's spellings of a dropped, refused or unresolved connection.
        "Error: read ECONNRESET",
        "connect ECONNREFUSED 127.0.0.1:8378",
        # The same rejection on a capture with CRLF line endings.
        "TypeError: terminated\r\n    at Fetch.onAborted",
        "getaddrinfo EAI_AGAIN generativelanguage.googleapis.com",
        "Error: socket hang up",
    ],
)
def test_transient_signatures_are_retryable(stderr: str) -> None:
    assert _failure_is_transient(CommandResult(1, stderr))


@pytest.mark.parametrize(
    "stderr",
    [
        "",  # unclassifiable -> permanent (not retried)
        "Error 400: content filter blocked the request",
        "context length exceeded: 200000 tokens requested",
        "401 Unauthorized: invalid api key",
        "404 Not Found",
        # Bare 500-599 numbers that are NOT provider statuses (a docket id, a line
        # number): the narrowed 5xx set must not misread these as a transient 5xx.
        "content filter tripped on docket 555 near line 512",
        "invalid request: 511 tokens over the context window",
        # The near-misses around Gemini's INVALID_STREAM: only the *stream*
        # wording buys a retry. A prompt that elicits a malformed tool call
        # elicits it again, and an empty response attributed to a safety block or
        # a MAX_TOKENS truncation is deterministic in the same way a
        # content-filter trip is — the class this set exists to leave alone.
        "the model returned a malformed tool call",
        "Response blocked by safety filter: the model returned an empty response",
        "finishReason: MAX_TOKENS — model returned an empty response",
        # "terminated" buys a retry only as the whole of an error's message,
        # which is how a dropped response body reads. Inside a longer message it is an
        # ended process or session, and that ends the same way again.
        "Error: terminated by signal SIGKILL",
        "Error: session terminated: the tool budget is spent",
        "the sandbox process was terminated",
        # A pipe whose local reader is gone, a crashed tool server as readily
        # as a lost connection.
        "Error: write EPIPE",
    ],
)
def test_permanent_signatures_are_not_retryable(stderr: str) -> None:
    assert not _failure_is_transient(CommandResult(1, stderr))


# What gemini-cli 0.49.0 prints on stdout when a turn's stream goes bad: an
# ordinary zero exit, the fault inside the JSON result (run-predict's gemini
# cell on 2026-10-02, abridged to the fields the classifier reads).
_INVALID_STREAM_RESULT = (
    '{"session_id": "s", "response": "", "stats": {"models": {}}, "error": '
    + '{"type": "INVALID_STREAM", "message": "Invalid stream: The model returned '
    + 'an empty response or malformed tool call."}}'
)


_FETCH_FAILED_RESULT = (
    '{"session_id": "s", "error": {"type": "Error", "message": '
    + '"exception TypeError: fetch failed sending request", "code": 1}}'
)

# What gemini-cli 0.49.0 leaves on stderr when the API closes the connection
# while a response is streaming: Node's fetch rejection with its cause, then the
# error object, whose message is the bare "terminated" (run-predict's gemini
# cell on 2026-11-14, with the stack and the socket's addresses abridged).
_TERMINATED_RESULT = (
    '{\n  "session_id": "s",\n  "error": {\n    "type": "Error",\n'
    + '    "message": "terminated",\n    "code": 1\n  }\n}\n'
)
_DROPPED_STREAM_STDERR = (
    "YOLO mode is enabled. All tool calls will be automatically approved.\n"
    + "Error executing tool mcp_courtlistener_call_endpoint: Error: MCP tool "
    + "'call_endpoint' reported an error.\n"
    + "Error when talking to Gemini API Full report available at: "
    + "/tmp/gemini-client-error-Turn.run-sendMessageStream-2026-11-14T01-36-28-901Z.json "
    + "TypeError: terminated\n"
    + "    at Fetch.onAborted (node:internal/deps/undici/undici:13933:53)\n"
    + "    at TCP.done (node:internal/tls/wrap:780:7) {\n"
    + "  [cause]: SocketError: other side closed\n"
    + "      at TLSSocket.onHttpSocketEnd (chunk-VLV2BYPM.js:207476:27) {\n"
    + "    code: 'UND_ERR_SOCKET',\n"
    + "    socket: {\n      remotePort: 443,\n      bytesRead: 44463\n    }\n  }\n}\n"
    + _TERMINATED_RESULT
)

# The client error a turn ends on when the API refuses its request: the error
# object gemini-cli 0.49.0 leaves, abridged to the fields the classifier reads.
_BAD_REQUEST_RESULT = (
    '{"session_id": "s", "error": {"type": "Error", "message": '
    + '"{\\"error\\": {\\"code\\": 400, \\"status\\": \\"INVALID_ARGUMENT\\"}}", "code": 144}}'
)


@pytest.mark.parametrize(
    ("returncode", "stdout", "stderr", "expected"),
    [
        # A clean turn, whatever its stderr chatter says.
        (0, '{"session_id": "s", "response": "done"}', "", AttemptClass.ok),
        (0, '{"response": "done"}', "Ripgrep is not available; request timed out", AttemptClass.ok),
        (0, "", "", AttemptClass.ok),
        (0, "not json at all", "", AttemptClass.ok),
        # The observed failure: zero exit, the fault only in the result.
        (0, _INVALID_STREAM_RESULT, "", AttemptClass.transient),
        # A zero exit's error is read alone: stderr cannot promote a permanent
        # result error to a retry.
        (
            0,
            '{"error": {"type": "FatalToolExecutionError", "message": "no such file"}}',
            "429 rate limit",
            AttemptClass.permanent,
        ),
        # A non-zero exit reads stderr, as the runner's retry loop does …
        (1, "", "HTTP 429 Too Many Requests", AttemptClass.transient),
        (1, "", "context length exceeded", AttemptClass.permanent),
        (1, "", "", AttemptClass.permanent),
        # … plus the result's error, when the CLI wrote one.
        (1, _INVALID_STREAM_RESULT, "", AttemptClass.transient),
        # A model call the network dropped (run-predict's gemini cells on
        # 2026-10-17, abridged to the fields the classifier reads).
        (1, _FETCH_FAILED_RESULT, "", AttemptClass.transient),
        # The same fault as the CLI actually left it on a failed exit: the stack
        # and the error object on stderr, nothing parseable on stdout.
        (
            1,
            "",
            "    at async GeminiChat.makeApiCallAndProcessStream (chunk.js:321564:28)\n"
            + _FETCH_FAILED_RESULT,
            AttemptClass.transient,
        ),
        # A failing exit is classified on the fault the engine reported, not
        # on what the turn recovered from earlier: a model call the CLI retried
        # itself, then the client error that ended the turn (evaluate round
        # 20261110T154355Z's gemini-judge cell, abridged).
        (
            1,
            "",
            "Attempt 1 failed: exception TypeError: fetch failed sending request\n"
            + "    at async GeminiChat.makeApiCallAndProcessStream (chunk.js:321564:28)\n"
            + _BAD_REQUEST_RESULT,
            AttemptClass.permanent,
        ),
        # The same client error where the CLI wrote its result to stdout.
        (
            1,
            _BAD_REQUEST_RESULT,
            "Attempt 1 failed: exception TypeError: fetch failed sending request",
            AttemptClass.permanent,
        ),
        # The reverse order: a recovered client error, then the dropped call
        # that ended the turn, is still a serving hiccup.
        (
            1,
            "",
            "Attempt 1 failed: 400 INVALID_ARGUMENT, context length exceeded\n"
            + _FETCH_FAILED_RESULT,
            AttemptClass.transient,
        ),
        # A connection the API dropped mid-stream: exit 1, the report on stderr
        # saying only "terminated". Read alone, that report is the hiccup.
        (1, "", _DROPPED_STREAM_STDERR, AttemptClass.transient),
        # The same drop where the CLI wrote its result to stdout.
        (1, _TERMINATED_RESULT, "", AttemptClass.transient),
        # A dropped stream the turn recovered from does not make the client
        # error it later ended on a hiccup.
        (
            1,
            "",
            "TypeError: terminated\n  [cause]: SocketError: other side closed\n"
            + _BAD_REQUEST_RESULT,
            AttemptClass.permanent,
        ),
        # A reported spent quota is terminal whatever throttle preceded it, and
        # a recovered one does not make a later reported fault terminal.
        (
            1,
            "",
            "HTTP 429 Too Many Requests\n"
            + '{"error": {"type": "TerminalQuotaError", "message": "quota exceeded"}}',
            AttemptClass.terminal_quota,
        ),
        (
            1,
            "",
            "TerminalQuotaError: You have exhausted your daily quota on this model\n"
            + _BAD_REQUEST_RESULT,
            AttemptClass.permanent,
        ),
        # The result on stdout is the engine's verdict where both streams
        # carry an error object.
        (1, _BAD_REQUEST_RESULT, _FETCH_FAILED_RESULT, AttemptClass.permanent),
        # Any line-opening JSON object with an error counts as the report,
        # whoever wrote it: a stated limit of the reading, pinned here.
        (
            1,
            "",
            '{"jsonrpc": "2.0", "error": {"message": "tool not found"}}\n'
            + "TypeError: fetch failed",
            AttemptClass.permanent,
        ),
        # With no error object the whole of stderr is read, as the runner's
        # retry loop reads it: nothing marks one line as the last word.
        (
            1,
            "",
            "HTTP 429 Too Many Requests\nError: the turn ended",
            AttemptClass.transient,
        ),
        # A spent quota overrides the throttle words it carries, on either surface.
        (
            1,
            "",
            "TerminalQuotaError: You have exhausted your daily quota on this model. 429",
            AttemptClass.terminal_quota,
        ),
        (
            0,
            '{"error": {"type": "TerminalQuotaError", "message": "quota exceeded"}}',
            "",
            AttemptClass.terminal_quota,
        ),
    ],
)
def test_classify_engine_attempt(
    returncode: int, stdout: str, stderr: str, expected: AttemptClass
) -> None:
    assert classify_engine_attempt(returncode, stdout, stderr) is expected


@pytest.mark.parametrize(
    "stderr",
    [
        "HTTP 429 Too Many Requests",
        "503 Service Unavailable",
        "connection reset",
        "TypeError: fetch failed",
        "TypeError: terminated\n  [cause]: SocketError: other side closed",
        "Error: terminated by signal SIGKILL",
        "TerminalQuotaError: exhausted your daily quota 429",
        "context length exceeded",
        "",
    ],
)
def test_the_attempt_classifier_agrees_with_the_runners_retry_on_every_stderr(
    stderr: str,
) -> None:
    """The workflow step and the local runner read one signature set.

    On a non-zero exit where the engine reported no error, in its result or
    as an object on stderr, the classifier's verdict is exactly the runner's
    retry decision — so the step cannot retry what the runner would not, nor
    give up on what the runner would retry.
    """
    result = CommandResult(1, stderr)
    verdict = classify_engine_attempt(1, "", stderr)
    assert (verdict is AttemptClass.transient) == _failure_is_transient(result)
    assert (verdict is AttemptClass.terminal_quota) == _failure_is_terminal_quota(result)


def test_engine_result_error_reads_only_a_result_objects_error() -> None:
    assert engine_result_error(_INVALID_STREAM_RESULT) == (
        "INVALID_STREAM: Invalid stream: The model returned an empty response or "
        + "malformed tool call."
    )
    assert engine_result_error('{"error": "plain text"}') == "plain text"
    assert engine_result_error('{"error": {}}') is None
    assert engine_result_error('{"error": null}') is None
    assert engine_result_error('["error"]') is None
    assert engine_result_error("") is None


def test_the_engine_attempt_class_command_prints_the_verdict(tmp_path: Path) -> None:
    stdout = tmp_path / "out.json"
    stdout.write_text(_INVALID_STREAM_RESULT)
    stderr = tmp_path / "err.txt"
    stderr.write_text("YOLO mode is enabled.\n")
    args = ["engine-attempt-class", "--stdout-file", str(stdout), "--stderr-file", str(stderr)]
    result = CliRunner().invoke(app, [*args, "--exit-code", "0"])
    assert result.exit_code == 0, result.output
    assert result.output.strip() == "transient"
    # A capture that is missing reads as empty: a non-zero exit with nothing
    # to recognize stays on the permanent side.
    missing = tmp_path / "missing"
    result = CliRunner().invoke(
        app,
        [
            "engine-attempt-class",
            "--exit-code",
            "2",
            "--stdout-file",
            str(missing),
            "--stderr-file",
            str(missing),
        ],
    )
    assert result.exit_code == 0, result.output
    assert result.output.strip() == "permanent"


def test_backoff_delay_prefers_a_capped_retry_after() -> None:
    # A retry-after wins over the exponential and is capped at cap.
    honored = _backoff_delay(
        1, CommandResult(1, "retry-after: 99"), base=2.0, cap=30.0, jitter=_identity_jitter
    )
    assert honored == 30.0
    # With no hint, the exponential ceiling: base * 2**(attempt-1) = 2 * 2**2 = 8.
    computed = _backoff_delay(
        3, CommandResult(1, "429"), base=2.0, cap=30.0, jitter=_identity_jitter
    )
    assert computed == 8.0


# --- a fault inside the result: gemini's zero-exit INVALID_STREAM ---------------
#
# gemini-cli ends a turn whose stream went bad with exit 0 and the fault inside
# the JSON result it prints. The Gemini runner reads that result, so such a turn
# retries like any transient fault, from an output root reset to what it held
# before the first attempt; the claude and codex runners never read stdout.

_INVALID_STREAM = json.dumps(
    {
        "error": {
            "type": "INVALID_STREAM",
            "message": "The model returned an empty response or malformed tool call",
        }
    }
)


class _AttemptRunner:
    """A `command_runner` whose attempts each run a side effect, then return a result."""

    def __init__(self, attempts: list[tuple[Callable[[], object], CommandResult]]) -> None:
        self._attempts = list(attempts)
        self.calls = 0

    def __call__(self, argv: Sequence[str], env: Mapping[str, str]) -> CommandResult:
        self.calls += 1
        effect, result = self._attempts.pop(0)
        effect()
        return result


def _nothing() -> None:
    return None


def _gemini(seq: _AttemptRunner, sleeps: list[float]) -> GeminiRunner:
    return GeminiRunner(command_runner=seq, sleep=sleeps.append, jitter=_identity_jitter)


def test_a_zero_exit_invalid_stream_retries_from_a_reset_root(tmp_path: Path) -> None:
    request = _predict_request(tmp_path / "data")
    events = CasePaths(tmp_path / "data", COURT, DOCKET).event(EVENT)
    half = events.prediction_dir(PREDICTOR, RUN) / "reasoning.md"

    def half_written() -> None:
        half.parent.mkdir(parents=True, exist_ok=True)
        half.write_text("half a turn\n")

    seq = _AttemptRunner(
        [
            (half_written, CommandResult(0, stdout=_INVALID_STREAM)),
            (lambda: StubRunner().run(request), CommandResult(0, stdout="{}")),
        ]
    )
    sleeps: list[float] = []

    written = _gemini(seq, sleeps).run(request)

    assert seq.calls == 2
    assert len(sleeps) == 1
    assert written == _predict_artifacts(events)
    # The retry's own reasoning, not the failed turn's half-written one.
    assert half.read_text() != "half a turn\n"


def test_the_reset_removes_what_a_failed_attempt_added(tmp_path: Path) -> None:
    request = _predict_request(tmp_path / "data")
    events = CasePaths(tmp_path / "data", COURT, DOCKET).event(EVENT)
    stray = events.prediction_dir(PREDICTOR, RUN) / "scratch.md"

    def leave_stray() -> None:
        stray.parent.mkdir(parents=True, exist_ok=True)
        stray.write_text("draft\n")

    seq = _AttemptRunner(
        [
            (leave_stray, CommandResult(0, stdout=_INVALID_STREAM)),
            (lambda: StubRunner().run(request), CommandResult(0)),
        ]
    )

    _gemini(seq, []).run(request)

    assert not stray.exists()


def test_a_persistent_invalid_stream_fails_at_the_attempt_cap(tmp_path: Path) -> None:
    seq = _AttemptRunner([(_nothing, CommandResult(0, stdout=_INVALID_STREAM))] * 3)
    sleeps: list[float] = []

    with pytest.raises(EngineFailed, match="retry budget exhausted") as raised:
        _gemini(seq, sleeps).run(_predict_request(tmp_path / "data"))

    assert seq.calls == 3
    assert len(sleeps) == 2
    assert "INVALID_STREAM" in str(raised.value)


def test_a_failure_message_names_only_a_screened_fault_type(tmp_path: Path) -> None:
    # The message reaches a back-test report; the result's free text never does,
    # and a type that is not a bare identifier is dropped whole.
    for fault, named in (("INVALID_STREAM", "(INVALID_STREAM)"), ("x y\n::error::z", None)):
        result = json.dumps({"error": {"type": fault, "message": "secret-looking free text"}})
        seq = _AttemptRunner([(_nothing, CommandResult(0, stdout=result))] * 3)

        with pytest.raises(EngineFailed) as raised:
            _gemini(seq, []).run(_predict_request(tmp_path / "data"))

        message = str(raised.value)
        assert "free text" not in message
        assert "::error::" not in message
        if named is not None:
            assert named in message


def test_a_clean_gemini_turn_is_not_retried(tmp_path: Path) -> None:
    request = _predict_request(tmp_path / "data")
    seq = _AttemptRunner(
        [(lambda: StubRunner().run(request), CommandResult(0, stdout='{"response": "ok"}'))]
    )
    sleeps: list[float] = []

    written = _gemini(seq, sleeps).run(request)

    assert seq.calls == 1
    assert sleeps == []
    assert written == _predict_artifacts(CasePaths(tmp_path / "data", COURT, DOCKET).event(EVENT))


def test_a_zero_exit_permanent_fault_with_no_output_fails_without_a_retry(
    tmp_path: Path,
) -> None:
    result = json.dumps({"error": {"type": "FatalInputError", "message": "prompt too long"}})
    seq = _AttemptRunner([(_nothing, CommandResult(0, stdout=result))])
    sleeps: list[float] = []

    with pytest.raises(EngineFailed, match="exited 0") as raised:
        _gemini(seq, sleeps).run(_predict_request(tmp_path / "data"))

    assert seq.calls == 1
    assert sleeps == []
    assert not isinstance(raised.value, EngineQuotaExhausted)


def test_an_attempt_that_produced_the_judgment_keeps_it(tmp_path: Path) -> None:
    # A retry would wipe a prediction the turn already wrote, so the turn stands.
    request = _predict_request(tmp_path / "data")
    seq = _AttemptRunner(
        [(lambda: StubRunner().run(request), CommandResult(0, stdout=_INVALID_STREAM))]
    )

    written = _gemini(seq, []).run(request)

    assert seq.calls == 1
    assert written == _predict_artifacts(CasePaths(tmp_path / "data", COURT, DOCKET).event(EVENT))


def test_an_attempt_that_wrote_its_flags_is_not_retried(tmp_path: Path) -> None:
    # A flags.json is a disclosure; a fresh session would know nothing of it.
    request = _predict_request(tmp_path / "data")
    events = CasePaths(tmp_path / "data", COURT, DOCKET).event(EVENT)
    flags = events.prediction_flags(PREDICTOR, RUN)

    def flag() -> None:
        flags.parent.mkdir(parents=True, exist_ok=True)
        flags.write_text("{}\n")

    seq = _AttemptRunner([(flag, CommandResult(0, stdout=_INVALID_STREAM))])

    with pytest.raises(EngineFailed, match=r"flags\.json"):
        _gemini(seq, []).run(request)

    assert seq.calls == 1
    assert flags.is_file()


def test_a_zero_exit_spent_quota_stops_the_engine(tmp_path: Path) -> None:
    result = json.dumps(
        {
            "error": {
                "type": "TerminalQuotaError",
                "message": "You have exhausted your daily quota on this model",
            }
        }
    )
    assert classify_engine_attempt(0, result, "") is AttemptClass.terminal_quota
    seq = _AttemptRunner([(_nothing, CommandResult(0, stdout=result))])

    with pytest.raises(EngineQuotaExhausted):
        _gemini(seq, []).run(_predict_request(tmp_path / "data"))

    assert seq.calls == 1


def test_an_evaluate_retry_keeps_the_evaluator_s_earlier_work(tmp_path: Path) -> None:
    # An evaluate cell's root is the whole evaluator directory, which may hold
    # earlier runs' committed work; the reset removes only what the failed
    # attempt added.
    request = _evaluate_request(tmp_path / "data")
    evaluator = CasePaths(tmp_path / "data", COURT, DOCKET).event(EVENT).evaluator_dir(EVALUATOR)
    earlier = evaluator / "other-predictor" / "20260101T000000Z" / "evaluation.md"
    earlier.parent.mkdir(parents=True)
    earlier.write_text("an earlier run's grade\n")
    added = evaluator / "scratch.md"

    def half_written() -> None:
        added.write_text("half a turn\n")

    seq = _AttemptRunner(
        [
            (half_written, CommandResult(0, stdout=_INVALID_STREAM)),
            (_nothing, CommandResult(0)),
        ]
    )

    _gemini(seq, []).run(request)

    assert seq.calls == 2
    assert earlier.read_text() == "an earlier run's grade\n"
    assert not added.exists()


def test_a_gemini_transient_nonzero_exit_retries_from_a_reset_root(tmp_path: Path) -> None:
    request = _predict_request(tmp_path / "data")
    events = CasePaths(tmp_path / "data", COURT, DOCKET).event(EVENT)
    stray = events.prediction_dir(PREDICTOR, RUN) / "scratch.md"

    def leave_stray() -> None:
        stray.parent.mkdir(parents=True, exist_ok=True)
        stray.write_text("draft\n")

    seq = _AttemptRunner(
        [
            (leave_stray, CommandResult(1, "503 Service Unavailable")),
            (lambda: StubRunner().run(request), CommandResult(0)),
        ]
    )

    written = _gemini(seq, []).run(request)

    assert seq.calls == 2
    assert not stray.exists()
    assert written == _predict_artifacts(events)


def test_a_gemini_nonzero_exit_after_writing_its_judgment_is_not_retried(
    tmp_path: Path,
) -> None:
    # Unlike claude and codex, a Gemini turn that already wrote its prediction
    # is not retried over it: a non-zero exit then is a failed cell.
    request = _predict_request(tmp_path / "data")
    seq = _AttemptRunner(
        [(lambda: StubRunner().run(request), CommandResult(1, "503 Service Unavailable"))] * 3
    )

    with pytest.raises(EngineFailed, match="produced the cell's output"):
        _gemini(seq, []).run(request)

    assert seq.calls == 1


def test_a_gemini_attempt_whose_judgment_fails_its_schema_is_retried(tmp_path: Path) -> None:
    # A prediction its own model refuses is no finished work: the retry
    # discards it with the rest of the failed turn.
    request = _predict_request(tmp_path / "data")
    events = CasePaths(tmp_path / "data", COURT, DOCKET).event(EVENT)

    def malformed() -> None:
        prediction = events.prediction(PREDICTOR, RUN)
        prediction.parent.mkdir(parents=True, exist_ok=True)
        prediction.write_text('{"granted": "perhaps"}')

    seq = _AttemptRunner(
        [
            (malformed, CommandResult(0, stdout=_INVALID_STREAM)),
            (lambda: StubRunner().run(request), CommandResult(0)),
        ]
    )

    written = _gemini(seq, []).run(request)

    assert seq.calls == 2
    assert written == _predict_artifacts(events)
    read_model(events.prediction(PREDICTOR, RUN), Prediction)


_REPORTED_UNAVAILABLE = json.dumps({"error": {"type": "Error", "message": "503 unavailable"}})
_REPORTED_BAD_REQUEST = json.dumps(
    {"error": {"type": "Error", "message": "code 400 INVALID_ARGUMENT"}}
)


def _whole_cell(request: RunRequest, events: EventPaths) -> Callable[[], None]:
    def write() -> None:
        StubRunner().run(request)
        events.prediction_retrieval(PREDICTOR, RUN).write_text("what was read\n")
        events.prediction_tooling(PREDICTOR, RUN).write_text("{}\n")

    return write


@pytest.mark.parametrize("stderr", [_REPORTED_UNAVAILABLE, _REPORTED_BAD_REQUEST])
def test_a_gemini_reported_fault_over_a_whole_cell_keeps_its_output(
    tmp_path: Path, stderr: str
) -> None:
    # The fault arrived after the work: every owed file is there and the
    # prediction validates, so the cell is not an engine-failed loss, whether
    # the classifier reads the reported fault as transient or as permanent.
    request = _predict_request(tmp_path / "data")
    events = CasePaths(tmp_path / "data", COURT, DOCKET).event(EVENT)
    seq = _AttemptRunner([(_whole_cell(request, events), CommandResult(1, stderr))] * 3)

    written = _gemini(seq, []).run(request)

    assert seq.calls == 1
    assert events.prediction(PREDICTOR, RUN) in written


def test_a_gemini_turn_ended_from_outside_over_a_whole_cell_is_a_failed_cell(
    tmp_path: Path,
) -> None:
    # No error object: something else ended the turn, so it is no finished cell.
    request = _predict_request(tmp_path / "data")
    events = CasePaths(tmp_path / "data", COURT, DOCKET).event(EVENT)
    seq = _AttemptRunner([(_whole_cell(request, events), CommandResult(143, ""))] * 3)

    with pytest.raises(EngineFailed):
        _gemini(seq, []).run(request)

    assert seq.calls == 1


def test_claude_and_codex_never_read_stdout(tmp_path: Path) -> None:
    # Their stdout is not captured; a result-shaped fault there changes nothing.
    request = _predict_request(tmp_path / "data")
    StubRunner().run(request)
    claude = _SequenceRunner([CommandResult(0, stdout=_INVALID_STREAM)])
    ClaudeCodeRunner(command_runner=claude).run(request)
    codex = _SequenceRunner([CommandResult(0, stdout=_INVALID_STREAM)])
    CodexRunner(command_runner=codex).run(request)
    assert (claude.calls, codex.calls) == (1, 1)


def test_the_capturing_executor_tees_and_keeps_both_streams() -> None:
    result = _run_subprocess_capturing(
        [sys.executable, "-c", "import sys; print('{}'); sys.stderr.write('warn\\n')"], {}
    )

    assert result.returncode == 0
    assert result.stdout == "{}\n"
    assert result.stderr == "warn\n"


def test_a_leftover_child_holding_the_pipe_does_not_stall_the_executor(
    monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str]
) -> None:
    # The engine exits but leaves a process attached to its pipes: the wait for
    # the readers ends at the drain bound, what arrived before is kept, and the
    # cut-off is named on stderr in fixed text.
    monkeypatch.setattr(runner_module, "PIPE_DRAIN_SECONDS", 0.5)
    script = (
        "import subprocess, sys; child = subprocess.Popen(['sleep', '20']); "
        + "print(child.pid); print('before exit'); sys.stdout.flush()"
    )
    started = time.monotonic()
    result = run_piped([sys.executable, "-c", script], {"PATH": os.environ.get("PATH", "")})
    elapsed = time.monotonic() - started
    pid_line, kept = result.stdout.splitlines()[:2]
    os.kill(int(pid_line), signal.SIGKILL)

    assert elapsed < 10
    assert kept == "before exit"
    assert DRAIN_CUTOFF_NOTICE in capfd.readouterr().err


def test_a_clean_exit_writes_no_cutoff_notice(capfd: pytest.CaptureFixture[str]) -> None:
    run_piped([sys.executable, "-c", "print('ok')"], {})
    assert DRAIN_CUTOFF_NOTICE not in capfd.readouterr().err


def test_a_failing_log_write_still_keeps_every_line() -> None:
    # A reader that stopped on a failed write would leave the engine blocked on
    # a full pipe, and lose the lines the classifier reads.
    class BrokenSink(io.StringIO):
        def write(self, text: str) -> int:
            raise OSError("log gone")

    kept: list[str] = []
    _pump(io.StringIO("first\nsecond\n"), BrokenSink(), "", kept, None)
    assert kept == ["first\n", "second\n"]


def test_undecodable_engine_output_is_replaced_not_fatal() -> None:
    result = run_piped(
        [sys.executable, "-c", "import sys; sys.stdout.buffer.write(b'\\xff ok\\n')"], {}
    )
    assert result.returncode == 0
    assert result.stdout == "� ok\n"


def test_the_capturing_executor_maps_a_missing_binary() -> None:
    with pytest.raises(EngineUnavailable, match="not on PATH"):
        _run_subprocess_capturing(["fedcourts-no-such-binary-xyz"], {})


# --- predict -------------------------------------------------------------------


def test_predict_writes_the_schema_valid_prediction_documents(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    events = CasePaths(data_root, COURT, DOCKET).event(EVENT)

    written = StubRunner().run(_predict_request(data_root))

    assert written == _predict_artifacts(events)
    assert all(p.is_file() for p in written)

    prediction = read_model(events.prediction(PREDICTOR, RUN), Prediction)
    assert prediction.case_id == f"{COURT}/{DOCKET}"
    assert prediction.event_id == EVENT
    assert prediction.predictor_id == PREDICTOR
    assert prediction.run_id == RUN
    assert prediction.engine == Engine.claude_code
    assert prediction.predicted_disposition == Disposition.denied
    # created_at is derived from the run id, so the stub needs no clock.
    assert prediction.created_at.strftime("%Y%m%dT%H%M%SZ") == RUN
    assert prediction.input_snapshot == (
        f"data/cases/{COURT}/{DOCKET}/record/snapshots/2026-06-28.json"
    )
    assert events.reasoning(PREDICTOR, RUN).read_text().endswith("\n")
    # Both prose pointers name a document that is actually beside the prediction.
    assert prediction.reasoning_doc == "reasoning.md"
    assert prediction.predicted_reasoning_doc == "predicted_reasoning.md"
    assert events.predicted_reasoning(PREDICTOR, RUN).read_text().endswith("\n")


def test_predict_prose_documents_are_distinct(tmp_path: Path) -> None:
    # The split's point: the forecast of the court's reasoning is its own document,
    # not a copy of the predictor's rationale for its number.
    data_root = tmp_path / "data"
    events = CasePaths(data_root, COURT, DOCKET).event(EVENT)
    StubRunner().run(_predict_request(data_root))

    rationale = events.reasoning(PREDICTOR, RUN).read_text()
    forecast = events.predicted_reasoning(PREDICTOR, RUN).read_text()
    assert rationale != forecast
    # The forecast speaks to what the court will do; the rationale to the number.
    assert "Solicitor General" in forecast
    assert "P(granted)" in rationale


def test_predict_is_deterministic(tmp_path: Path) -> None:
    # Same inputs (including the output root) → byte-identical artifacts: no clock,
    # no randomness, so re-running the cell reproduces it exactly.
    data_root = tmp_path / "data"
    prediction = CasePaths(data_root, COURT, DOCKET).event(EVENT).prediction(PREDICTOR, RUN)
    StubRunner().run(_predict_request(data_root))
    first = prediction.read_bytes()
    StubRunner().run(_predict_request(data_root))
    assert prediction.read_bytes() == first


# --- evaluate ------------------------------------------------------------------


def test_evaluate_scores_each_predictor_against_the_outcome(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    events = CasePaths(data_root, COURT, DOCKET).event(EVENT)

    # Two predictors produce predictions, then the event resolves denied.
    StubRunner().run(_predict_request(data_root, actor="stub-baseline"))
    StubRunner().run(_predict_request(data_root, actor="other-predictor"))
    _write_outcome(data_root, Disposition.denied, granted=0)

    written = StubRunner().run(_evaluate_request(data_root))

    # One evaluation pair per predictor.
    assert len(written) == 4
    for predictor in ("stub-baseline", "other-predictor"):
        evaluation = read_model(events.evaluation(EVALUATOR, predictor, RUN), Evaluation)
        assert evaluation.evaluator_id == EVALUATOR
        assert evaluation.predictor_id == predictor
        # The stub predicted denied; the outcome is denied → correct, Brier 0.
        assert evaluation.correct == 1
        assert evaluation.brier_score == 0.0
        assert evaluation.vote_accuracy is None
        md = events.evaluation_dir(EVALUATOR, predictor, RUN) / "evaluation.md"
        assert md.read_text().endswith("\n")


def test_evaluate_brier_tracks_the_outcome(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    events = CasePaths(data_root, COURT, DOCKET).event(EVENT)
    StubRunner().run(_predict_request(data_root))
    # Stub predicts denied / P(granted)=0; a granted outcome makes it wrong.
    _write_outcome(data_root, Disposition.granted, granted=1)

    StubRunner().run(_evaluate_request(data_root))

    evaluation = read_model(events.evaluation(EVALUATOR, PREDICTOR, RUN), Evaluation)
    assert evaluation.correct == 0
    assert evaluation.brier_score == 1.0


def test_evaluate_with_no_outcome_writes_nothing(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    StubRunner().run(_predict_request(data_root))
    # No outcome.json yet: there is nothing to evaluate.
    assert StubRunner().run(_evaluate_request(data_root)) == []


# --- end to end through `fedcourts validate` -----------------------------------


def test_stub_artifacts_pass_validate(tmp_path: Path) -> None:
    data_root = tmp_path / "data"
    _seed_event(data_root)
    StubRunner().run(_predict_request(data_root))
    _write_outcome(data_root, Disposition.denied, granted=0)
    StubRunner().run(_evaluate_request(data_root))

    result = CliRunner().invoke(app, ["validate", str(data_root)])

    assert result.exit_code == 0, result.output
    assert "valid" in result.output


# The federated sign-in a workflow's `claude-federation` action stands up.
FEDERATION_ENV = {
    "ANTHROPIC_FEDERATION_RULE_ID": "fdrl_fake",
    "ANTHROPIC_ORGANIZATION_ID": "org-fake",
    "ANTHROPIC_SERVICE_ACCOUNT_ID": "svac_fake",
    "ANTHROPIC_WORKSPACE_ID": "wrkspc_fake",
    "ANTHROPIC_IDENTITY_TOKEN_FILE": "/tmp/claude-federation/identity-token",
    "ANTHROPIC_CONFIG_DIR": "/tmp/claude-federation/config",
    "ANTHROPIC_PROFILE": "default",
}


def test_an_empty_own_sign_in_is_withheld_from_the_claude_agent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # A federated workflow withholds the key by setting it empty; an empty key
    # in the CLI's env would be tried ahead of the token file.
    monkeypatch.setenv("ANTHROPIC_API_KEY", "")
    for name, value in FEDERATION_ENV.items():
        monkeypatch.setenv(name, value)
    request = _predict_request(tmp_path / "data")
    StubRunner().run(request)
    recorder = _Recorder()
    ClaudeCodeRunner(command_runner=recorder).run(request)
    assert "ANTHROPIC_API_KEY" not in recorder.env
    for name, value in FEDERATION_ENV.items():
        assert recorder.env[name] == value


def test_agent_env_is_scrubbed_of_cloud_creds_and_foreign_keys(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The back-test's calling process holds the read-only cloud credentials
    # (corpus pull + content-store reads) and every provider's key; the spawned
    # agent must inherit only its own engine's auth — the live cell workflows'
    # guard-asserted posture, enforced here at the shared runner seam.
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "AKIAFAKE")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "fake-secret")
    monkeypatch.setenv("AWS_SESSION_TOKEN", "fake-session")
    monkeypatch.setenv("AWS_REGION", "us-east-2")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "fake-anthropic")
    monkeypatch.setenv("CLAUDE_CODE_OAUTH_TOKEN", "fake-oauth")
    for name, value in FEDERATION_ENV.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setenv("OPENAI_API_KEY", "fake-openai")
    monkeypatch.setenv("GEMINI_API_KEY", "fake-gemini")
    monkeypatch.setenv("GOOGLE_API_KEY", "fake-google")
    monkeypatch.setenv("GOOGLE_APPLICATION_CREDENTIALS", "/tmp/fake-sa.json")
    # Credential-shaped names no runner declares: the shape predicate must drop
    # them for every engine (a dev shell's tokens, an SSH agent socket).
    undeclared = ("GITHUB_TOKEN", "GH_TOKEN", "COURTLISTENER_AGENT_API_TOKEN", "SSH_AUTH_SOCK")
    for name in undeclared:
        monkeypatch.setenv(name, "fake-undeclared")

    request = _predict_request(tmp_path / "data")
    StubRunner().run(request)

    gemini_vars = {"GEMINI_API_KEY", "GOOGLE_API_KEY", "GOOGLE_APPLICATION_CREDENTIALS"}
    claude_vars = {
        "ANTHROPIC_API_KEY",
        "ANTHROPIC_AUTH_TOKEN",
        "CLAUDE_CODE_OAUTH_TOKEN",
        *FEDERATION_ENV,
    }
    by_engine = [
        (CodexRunner, {"OPENAI_API_KEY"}, claude_vars | gemini_vars),
        (ClaudeCodeRunner, claude_vars, {"OPENAI_API_KEY"} | gemini_vars),
        (GeminiRunner, gemini_vars, claude_vars | {"OPENAI_API_KEY"}),
    ]
    for cls, own, foreign in by_engine:
        recorder = _Recorder()
        if cls is CodexRunner:
            # A set OPENAI_API_KEY triggers the codex login-first step; stub
            # it out — this test is about the exec env, not the login.
            CodexRunner(command_runner=recorder, login_runner=lambda _key, _env: 0).run(request)
        else:
            cls(command_runner=recorder).run(request)
        for name in own & set(os.environ):
            assert recorder.env[name] != ""  # every set own auth var survives
        for name in foreign | set(undeclared):
            assert name not in recorder.env
        # Credential-shaped AWS vars are gone; the non-secret region stays.
        assert "AWS_ACCESS_KEY_ID" not in recorder.env
        assert "AWS_SECRET_ACCESS_KEY" not in recorder.env
        assert "AWS_SESSION_TOKEN" not in recorder.env
        assert recorder.env["AWS_REGION"] == "us-east-2"
        # The cell contract still rides on top of the scrubbed base.
        assert recorder.env["COURT_ID"] == COURT


def _codex_overrides(argv: list[str]) -> set[str]:
    # Each `-c` carries its own value, so pair them off rather than indexing a
    # single occurrence.
    return {value for flag, value in pairwise(argv) if flag == "-c"}


def test_codex_runner_grants_subprocess_network(tmp_path: Path) -> None:
    # The workspace-write sandbox denies network to spawned commands by
    # default; the runner mirrors the live codex step's grant so replay and
    # cascade cells can reach the corpus surface like the other engines.
    recorder = _Recorder()
    CodexRunner(command_runner=recorder).run(_predict_request(tmp_path / "data"))
    assert "sandbox_workspace_write.network_access=true" in _codex_overrides(recorder.argv)
    assert "workspace-write" in recorder.argv  # the sandbox mode itself stays on


def test_codex_runner_selects_live_web_search(tmp_path: Path) -> None:
    # `exec` has no `--search` flag and the default `cached` mode registers a
    # search tool that cannot reach the open web, so the runner selects `live`
    # through config: a codex cell that cannot reach the open web is scored on
    # a smaller information set than claude and gemini. The mode is
    # load-bearing — `web_search=true` parses but is discarded by the CLI.
    recorder = _Recorder()
    CodexRunner(command_runner=recorder).run(_predict_request(tmp_path / "data"))
    assert "web_search=live" in _codex_overrides(recorder.argv)
    assert recorder.argv.count("-c") == 2  # each override keeps its own flag


def test_codex_retrieval_surface_matches_the_process_digest_declaration(tmp_path: Path) -> None:
    # The digest hashes a declared capability list, so a change to what codex
    # can reach must move it. If these drift apart, two different processes
    # share one process version and the pre-registration record stops meaning
    # what it says.
    recorder = _Recorder()
    CodexRunner(command_runner=recorder).run(_predict_request(tmp_path / "data"))
    overrides = _codex_overrides(recorder.argv)
    declared = ENGINE_RETRIEVAL["codex"]
    assert ("web" in declared) == ("web_search=live" in overrides)
    assert ("subprocess-network" in declared) == (
        "sandbox_workspace_write.network_access=true" in overrides
    )


def test_codex_runner_logs_in_with_the_env_api_key_before_exec(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # `codex exec` never reads OPENAI_API_KEY from the environment (requests
    # would go out with no credential and 401); the runner must feed it to
    # `codex login --with-api-key` first, the way codex-action does for the
    # live cells. The login seam receives the key directly (stdin in the real
    # runner — never argv) and a scrubbed env.
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-key")
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "AKIAFAKE")
    calls: list[str] = []
    login_env: dict[str, str] = {}
    recorder = _Recorder()

    def login(api_key: str, env: Mapping[str, str]) -> int:
        calls.append(api_key)
        login_env.update(env)
        return 0

    def exec_and_record(argv: Sequence[str], env: Mapping[str, str]) -> CommandResult:
        calls.append("exec")
        return recorder(argv, env)

    CodexRunner(command_runner=exec_and_record, login_runner=login).run(
        _predict_request(tmp_path / "data")
    )
    # Login happened exactly once, before exec, with the key.
    assert calls == ["sk-test-key", "exec"]
    # The key never rides argv, and the login env is the same scrubbed base
    # the agent gets (own auth kept, cloud credentials gone).
    assert all("sk-test-key" not in arg for arg in recorder.argv)
    assert login_env["OPENAI_API_KEY"] == "sk-test-key"
    assert "AWS_ACCESS_KEY_ID" not in login_env
    # With no caller CODEX_HOME, login and exec share a run-scoped temp auth
    # home — an API-key run never touches a dev box's ~/.codex.
    assert login_env["CODEX_HOME"] == recorder.env["CODEX_HOME"]
    assert login_env["CODEX_HOME"].startswith(tempfile.gettempdir())


def test_codex_runner_honors_a_caller_set_codex_home(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # An explicit CODEX_HOME (a workflow pointing at its workspace) wins over
    # the run-scoped default, for login and exec alike.
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-key")
    monkeypatch.setenv("CODEX_HOME", str(tmp_path / "auth-home"))
    login_env: dict[str, str] = {}
    recorder = _Recorder()

    def login(_api_key: str, env: Mapping[str, str]) -> int:
        login_env.update(env)
        return 0

    CodexRunner(command_runner=recorder, login_runner=login).run(
        _predict_request(tmp_path / "data")
    )
    assert login_env["CODEX_HOME"] == str(tmp_path / "auth-home")
    assert recorder.env["CODEX_HOME"] == str(tmp_path / "auth-home")


def test_codex_runner_skips_login_without_an_env_key(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # No env key -> no login: an existing CODEX_HOME login (a subscription
    # dev box) is left to serve, exactly as before.
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    logins: list[str] = []

    def login(api_key: str, _env: Mapping[str, str]) -> int:
        logins.append(api_key)
        return 0

    CodexRunner(command_runner=_Recorder(), login_runner=login).run(
        _predict_request(tmp_path / "data")
    )
    assert logins == []


def test_codex_runner_fails_loudly_when_login_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-key")
    with pytest.raises(EngineFailed, match="codex login"):
        CodexRunner(command_runner=_Recorder(), login_runner=lambda _key, _env: 1).run(
            _predict_request(tmp_path / "data")
        )


def test_codex_runner_signs_in_through_a_named_proxy_and_holds_no_key(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # A workflow's federated sign-in names a localhost proxy by its port. The
    # CLI is pointed at it as a provider of its own, no login runs, and the
    # run-scoped home is still chosen, since that is where the workflow looks
    # for the session rollouts.
    monkeypatch.setenv("FEDCOURTS_CODEX_PROXY_PORT", "41163")
    logins: list[str] = []
    recorder = _Recorder()

    def login(api_key: str, _env: Mapping[str, str]) -> int:
        logins.append(api_key)
        return 0

    CodexRunner(command_runner=recorder, login_runner=login).run(
        _predict_request(tmp_path / "data")
    )
    assert logins == []
    # Exactly the provider table, over what an unproxied cell carries: a
    # name, the proxy's address and the wire API, and no credential variable,
    # so the CLI attaches none.
    monkeypatch.delenv("FEDCOURTS_CODEX_PROXY_PORT")
    plain = _Recorder()
    CodexRunner(command_runner=plain).run(_predict_request(tmp_path / "data"))
    table = "model_providers.fedcourts-responses-proxy"
    assert _codex_overrides(recorder.argv) - _codex_overrides(plain.argv) == {
        'model_provider="fedcourts-responses-proxy"',
        f'{table}.name="FedCourts Responses API proxy"',
        f'{table}.base_url="http://127.0.0.1:41163/v1"',
        f'{table}.wire_api="responses"',
    }
    assert _codex_overrides(plain.argv) <= _codex_overrides(recorder.argv)
    assert "OPENAI_API_KEY" not in recorder.env
    assert recorder.env["CODEX_HOME"].startswith(tempfile.gettempdir())
    # The prompt is still the last argument.
    assert not recorder.argv[-1].startswith("model_provider")


def test_codex_runner_keeps_a_caller_set_codex_home_under_a_proxy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The engine-smoke cascade's shape: the workflow pins the home its MCP
    # config was written into, and the proxied sign-in leaves it alone.
    monkeypatch.setenv("FEDCOURTS_CODEX_PROXY_PORT", "41163")
    monkeypatch.setenv("CODEX_HOME", str(tmp_path / "workspace-home"))
    logins: list[str] = []
    recorder = _Recorder()

    def login(api_key: str, _env: Mapping[str, str]) -> int:
        logins.append(api_key)
        return 0

    CodexRunner(command_runner=recorder, login_runner=login).run(
        _predict_request(tmp_path / "data")
    )
    assert logins == []
    assert recorder.env["CODEX_HOME"] == str(tmp_path / "workspace-home")
    assert 'model_provider="fedcourts-responses-proxy"' in _codex_overrides(recorder.argv)


def test_codex_runner_names_no_provider_without_a_proxy(tmp_path: Path) -> None:
    recorder = _Recorder()
    CodexRunner(command_runner=recorder).run(_predict_request(tmp_path / "data"))
    assert not any("model_provider" in override for override in _codex_overrides(recorder.argv))
    assert "CODEX_HOME" not in recorder.env


def test_codex_runner_refuses_a_key_beside_a_proxy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("FEDCOURTS_CODEX_PROXY_PORT", "41163")
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-key")
    logins: list[str] = []
    recorder = _Recorder()

    def login(api_key: str, _env: Mapping[str, str]) -> int:
        logins.append(api_key)
        return 0

    with pytest.raises(EngineFailed, match="two sign-ins"):
        CodexRunner(command_runner=recorder, login_runner=login).run(
            _predict_request(tmp_path / "data")
        )
    assert logins == []
    assert recorder.argv == []


@pytest.mark.parametrize(
    "value", ["0", "65536", "41163/v1", "localhost:1", "-1", " 80", "٣", "9" * 5000]
)
def test_codex_runner_refuses_a_proxy_port_that_is_not_a_port(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, value: str
) -> None:
    monkeypatch.setenv("FEDCOURTS_CODEX_PROXY_PORT", value)
    recorder = _Recorder()
    with pytest.raises(EngineFailed, match="is not a port"):
        CodexRunner(command_runner=recorder).run(_predict_request(tmp_path / "data"))
    assert recorder.argv == []


def test_stub_input_snapshot_names_the_provisioned_snapshot(tmp_path: Path) -> None:
    """The stub names the file provisioning wrote, not the one the run id implies.

    `stamp-cell` compares `input_snapshot` against the provisioned snapshot, so a
    stub cell dating its path from the run id would model a cell that fails that
    check — and on a replay cell the two days are routinely different, because
    provisioning dates the file from the moment it placed the cell at.
    """
    data_root = tmp_path / "data"
    case = CasePaths(data_root, "scotus", 7)
    write_json(
        case.cell_context,
        PredictionContext(
            mode="replay",
            snapshot_date=date(2024, 6, 24),
            signals_observable=False,
        ),
    )
    request = RunRequest(
        role=UsageRole.predictor,
        court_id="scotus",
        docket_id=7,
        event_id="evt-petition-disposition",
        actor_id="claude-baseline",
        run_id="20260401T000000Z",
        prompt=tmp_path / "prompt.md",
        data_root=data_root,
    )

    assert _input_snapshot(request).endswith("record/snapshots/2024-06-24.json")


def test_stub_input_snapshot_falls_back_to_the_run_id_day(tmp_path: Path) -> None:
    """With no provisioned context there is nothing to name but the run's own day."""
    request = RunRequest(
        role=UsageRole.predictor,
        court_id="scotus",
        docket_id=8,
        event_id="evt-petition-disposition",
        actor_id="claude-baseline",
        run_id="20260401T000000Z",
        prompt=tmp_path / "prompt.md",
        data_root=tmp_path / "data",
    )

    assert _input_snapshot(request).endswith("record/snapshots/2026-04-01.json")


@pytest.mark.parametrize(
    ("stdout", "stderr", "expected"),
    [
        # The result's error, type and message.
        (
            '{"error": {"type": "INVALID_STREAM", "message": "Invalid stream."}}',
            "",
            "INVALID_STREAM: Invalid stream.",
        ),
        # A failed exit's object on stderr, after the stack.
        (
            "",
            "    at async Turn.run (chunk.js:1:2)\n"
            + '{\n  "session_id": "s",\n  "error": {"type": "Error", '
            + '"message": "exception TypeError: fetch failed sending request"}\n}',
            "Error: exception TypeError: fetch failed sending request",
        ),
        # No object anywhere: stderr's last line that is not a stack frame.
        (
            "",
            "API error: request exceeds the context length\n    at x (y.js:1:2)\n",
            "API error: request exceeds the context length",
        ),
        # Credential shapes the harness's scan names go, short and dotted ones
        # too, with the scan's marker naming the shape (the brackets screened).
        (
            "",
            "denied for key=" + "AIza" + "Sy" + "0" * 33 + " 100%",
            "denied for key redacted:google-key 100",
        ),
        ("", "id " + "AKIA" + "IOSFODNN7EXAMPLE" + " refused", "id redacted:aws-key-id refused"),
        # A long run no named shape covers still goes.
        ("", "session " + "q" * 30 + " lost", "session REDACTED lost"),
        # Unsafe characters go, the step's own punctuation among them.
        ("", "<b>`boom`</b> (x); y", "b boom /b x y"),
        # A real message that opens with "at" is not a stack frame.
        ("", "at capacity: model overloaded", "at capacity: model overloaded"),
        # Node's fetch failure with a cause ends on braces; the last line that
        # still says something is named.
        (
            "",
            "TypeError: fetch failed\n"
            + "    at node:internal/deps/undici:1:1 {\n"
            + "  [cause]: ConnectTimeoutError: Connect Timeout Error\n"
            + "      at onConnectTimeout (x.js:1:1) {\n"
            + "    code: 'UND_ERR_CONNECT_TIMEOUT'\n"
            + "  }\n"
            + "}\n",
            "code: 'UND_ERR_CONNECT_TIMEOUT'",
        ),
        # The error object is found though a later {-line follows it.
        (
            "",
            '{"error": {"type": "Error", "message": "fetch failed"}}\n{"level": "warn"}',
            "Error: fetch failed",
        ),
        ("", "", None),
        ("not json", "    at only (a.js:1:1)", None),
    ],
)
def test_engine_attempt_fault(stdout: str, stderr: str, expected: str | None) -> None:
    assert engine_attempt_fault(stdout, stderr) == expected


def test_engine_attempt_fault_is_cut_at_its_bound() -> None:
    fault = engine_attempt_fault("", "word " * 100)
    assert fault is not None
    assert len(fault) <= FAULT_TEXT_MAX
    assert fault.endswith("...")
