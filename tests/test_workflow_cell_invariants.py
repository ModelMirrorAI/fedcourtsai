"""Structural invariants of the agent-cell workflows that no runtime check sees.

These contracts live only as lines in workflow YAML, so a refactor can drop any
of them while every gate stays green:

* the **qp-topics oracle fence** — `data/qp-topics/` membership encodes cert
  outcomes (docs/qp-topic.md), so every workflow that puts an agent in a repo
  checkout deletes the directory first (the labeler in `run-analytics` instead
  moves it aside and restores from the commit, because its measure step needs
  the reference set back);
* the **back-test ledger fence** — a replayed petition is decided, so the
  committed `data/cases/` tree in the replay's own checkout can hold the
  outcome its cells are forecasting; `run-backtest` removes it before the cells
  and restores it from the commit before anything downstream reads the
  checkout, and every clause of that is step order and one restore source;
  the big-case board (`metrics/big-cases.{json,md}`), which names decided
  cases beside their outcomes and moments, leaves and comes back from the
  commit on the same terms, before the review PR step stages `metrics/`, and
  so does the merits-cuts fit (`metrics/merits-cuts.json`), which lists every
  merits-opening docket beside thin per-class outcome counts;
* the **qp labels push guard** — the labeler's PR step refuses a push whose
  batch ledger does not strictly extend `main`'s or whose labeler-sourced rows
  do not contain `main`'s byte for byte, reading both operands from files
  (the row arrays outgrow one argv string) and treating a jq that could not
  run as a refusal on its own terms, never as the condition failing;
* the **qp frame count** — the size of the labeling frame crosses from the
  extract job to the measure step as a job output, one integer, while the
  `.batch.json` sidecar it is read from stays on the extract runner: the count
  is what lets the docket pack measure the labeled share of the frame, the
  sidecar is the draw's shape the labeler is fenced from;
* the **committed-record bracket** — the evaluate cell hides the committed
  `predictions/`/`evaluations/` trees from its judge and restores them the
  moment the agent stops, and both ends are step *order*: a hide before the
  staging step finds nothing to stage, a hide that never runs grades with every
  predictor name in view, and a late restore meets a consumer of the trees it
  has not put back;
* the **corpus base URL** — a corpus-reading surface addresses its estate with
  one variable, in one spelling, and names no per-half address and no split
  flag: the store's address *is* the split mode, so a job that named the mode
  beside it could turn the split off with the store addressed and answer every
  payload read empty, and a job pairing halves by hand could read one
  environment's index against another's store;
* the **forward leakage guard** — `run-predict`'s provisioning step is the one
  place `--refuse-terminal` defends the forward information set, and it sits
  behind `continue-on-error`, so losing the flag fails nothing at runtime;
* the **codex MCP wiring** — the live codex cells and the engine-smoke codex
  leg must name the same sidecar URL, write the client config to the same
  file, and pin the same `CODEX_HOME`, or the smoke answers a question about a
  configuration nothing else runs;
* the **codex invocation surface** — the two cell workflows' codex-action
  steps, the permission profile `fedcourtsai.mcp` emits for them to select,
  the npm pins of the same CLI in `run-backtest` and `integration-test`, and
  `CodexRunner.build_command`'s argv are one invocation described in several
  places, held in lockstep only by comments; a drifted member runs codex under
  sandbox or search semantics nothing else uses, and every gate stays green;
* the **engine hang bound** — an engine step's own `timeout-minutes` does not
  conclude a step that will not conclude, so an arm/disarm pair brackets *every*
  engine step with a runner-level watchdog. It ends a step whose required
  outputs are complete and quiescent (the completion sentinel, which is the
  trigger that saves finished work) and, failing that, ends the engine and the
  step's own tree at a deadline well inside the job cap, leaving its diagnostics
  in the cell artifact; the whole guard is step order, one deadline, one
  sentinel hand-over, and one artifact path, with everything the escalation
  needs defaulted inside the script, which is why the bracket's env stays the
  keys asserted below;
* the **labeler transcript capture** — the qp-topic labeler's execution log is
  scanned and published as a short-lived artifact, and every clause of that
  (the scan gate, the retention window, the survive-failure condition, and the
  post-agent checkout the scanner is installed from, since the scan holds the
  engine key) is a YAML attribute nothing else checks;
* the **labeler progress capture** — the labels the run did write, and their
  line count, leave the runner on every outcome it survives, because a
  labeling step killed at its cap writes no execution log and the count is
  then the only record of how far it got;
* the **gemini context-file surface** — every directory admitted to a gemini
  cell's workspace (the checkout it launches in, and the cell's own case tree
  under the back-test work root, which `GeminiRunner.build_command` adds) is
  also a `GEMINI.md` discovery root, read
  at startup and again whenever a file tool touches a path beneath it, so a
  context file anywhere in the tree would be standing instructions to every
  gemini cell that no prompt, config or schema records;
* the **ledger instruction-file surface** — every engine's cells read under
  `data/`, and Claude Code, Codex and gemini-cli each load a context file
  (`CLAUDE.md`, `AGENTS.md`, `GEMINI.md`, …) from the tree they work in,
  so one committed anywhere in the ledger would be standing instructions to a
  later cell; the tree is pinned against the path jail's own name set;
* the **run-surface retry** — the run-record steps and the handoff writes both
  route their `gh` calls through `scripts/gh_retry.sh`'s `gh_retry`; the steps
  that cannot safely source it carry an inline copy, which only stays a copy
  while something compares the two; and the handoff writes stay fatal on
  exhaustion, since a retry that quietly became tolerated would turn a lost
  round into a green run.

Each would regress silently: the cell still runs, the artifact still validates,
the integration gate stays green. So the contracts get pinned here instead.
"""

import io
import json
import os
import re
import subprocess
import textwrap
import tomllib
from contextlib import redirect_stdout
from datetime import date
from pathlib import Path
from typing import Any

import pytest
import yaml
from pydantic import AliasChoices

from fedcourtsai import contest, repair_passes
from fedcourtsai.agent_feedback import (
    _GH_ATTEMPTS,
    _GH_BACKOFF_SECONDS,
    _GH_TIMEOUT_SECONDS,
)
from fedcourtsai.backtest_comparison import handoff_plan
from fedcourtsai.cli import _echo_text_coverage
from fedcourtsai.collect import (
    BOARD_ARTIFACTS,
    BOARD_BRANCH,
    BOARD_JAIL_PATHS,
    CONTEST_BRANCH,
    LABEL_BRANCHES,
    REFRESH_BRANCH,
    SUMMARIES_BRANCH,
    UPDATES_BRANCH,
    PathChange,
    assert_contest_within_jail,
    is_agent_context_path,
)
from fedcourtsai.config import Settings
from fedcourtsai.mcp import CODEX_CELL_PERMISSION_PROFILE, codex_mcp_config
from fedcourtsai.metrics_refresh import REFRESH_ARTIFACTS
from fedcourtsai.ops import DAILY_DIGEST_LABEL
from fedcourtsai.paths import CasePaths
from fedcourtsai.pipeline.documents import TextCoverage, TextCoverageCut
from fedcourtsai.pipeline.runner import CodexRunner, RunRequest, _cell_env
from fedcourtsai.public_update import archive_path
from fedcourtsai.registry import load_mcp_servers, load_predictors, resolve_mcp_servers
from fedcourtsai.schemas import UsageRole
from tests.workflow_argv import command_argv
from tests.workflow_gate import gated_jobs, own_condition, own_needs

REPO_ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = REPO_ROOT / ".github" / "workflows"
ACTIONS = REPO_ROOT / ".github" / "actions"
GH_RETRY_SCRIPT = REPO_ROOT / "scripts" / "gh_retry.sh"

# Every workflow that runs an agent inside a repo checkout deletes the oracle;
# the labeler's divert/restore counterpart is asserted separately below.
QP_FENCED_WORKFLOWS = (
    "run-predict.yml",
    "run-evaluate.yml",
    "run-backtest.yml",
    "integration-test.yml",
)

#: The merits forecasts' artifact name: a stub round's is apart, so it never
#: shadows a real round's for the merits pilot.
MERITS_FORECASTS = "${{ env.BT_ENGINE == 'stub' && 'merits-forecasts-stub' || 'merits-forecasts' }}"


def _base_url_spellings() -> tuple[str, str]:
    """The env key a workflow sets and the repo variable it reads, taken from
    the setting itself rather than retyped.

    ``Settings.corpus_base_url`` declares exactly the two: the namespaced name
    the workflows use as an env key, and the bare name a GitHub variable
    carries. Reading them from the model is what makes a rename *there* fail
    *here* — retyped, a renamed alias would leave every job's env key inert,
    the store unaddressed, and so the split off: payload reads answering empty
    from a payload-free index, with every check green.
    """
    alias = Settings.model_fields["corpus_base_url"].validation_alias
    assert isinstance(alias, AliasChoices), (
        "the corpus base URL must declare AliasChoices — the workflow env key "
        "and the repo-variable name are read from it"
    )
    assert len(alias.choices) == 2 and all(isinstance(c, str) for c in alias.choices), (
        f"expected exactly two plain-name aliases (env key, variable), got {alias.choices}"
    )
    namespaced, bare = alias.choices
    assert isinstance(namespaced, str) and isinstance(bare, str)  # narrowed above
    return namespaced, bare


# The one sanctioned spelling of a corpus-reading surface's address: one base
# URL per environment, from which `fedcourtsai.paths` fixes both store halves.
# No `||` — an unset variable already interpolates to the empty string, so a
# fallback can only name *another* variable, forking the read path between two
# surfaces that must resolve the same estate.
BASE_URL_ENV_KEY, _BASE_URL_VARIABLE = _base_url_spellings()
BASE_URL_ENV_EXPRESSION = "${{ vars." + _BASE_URL_VARIABLE + " }}"

# The spellings that may appear nowhere on the workflow surface, in either the
# env casing or the composite-input casing. Each names a store half or the mode
# directly, and the mode is a consequence of the store's address: a workflow
# naming one either pairs two environments' halves or states a mode the address
# contradicts — and a falsy mode beside an addressed store turns the split off,
# leaving every payload read empty while the run stays green.
# `corpus-split` is deliberately absent: workflow prose says "the corpus-split
# mode" legitimately, and an input of that name is inert unless something
# consumes it under an env name this tuple already bans.
FORBIDDEN_ADDRESS_SPELLINGS = (
    "CORPUS_REMOTE_URL",
    "CASESTORE_URL",
    "FEDCOURTS_CORPUS_SPLIT",
    "corpus-remote-url",
    "casestore-url",
)


def _load(name: str) -> dict[Any, Any]:
    data = yaml.safe_load((WORKFLOWS / name).read_text())
    assert isinstance(data, dict)
    return data


def _norm(condition: str) -> str:
    """One-line form of a step condition, for substring assertions on a gate.

    A condition long enough to need a `>-` block is one whose line breaks are
    the author's formatting rather than its meaning, and a folded scalar's
    exact whitespace depends on how the block was indented. Collapsing every
    whitespace run to one space lets a gate be asserted on what it says.
    """
    return " ".join(str(condition).split())


def _run_blocks(wf: dict[str, Any]) -> list[str]:
    return [
        step["run"]
        for job in wf["jobs"].values()
        for step in job.get("steps", []) or []
        if isinstance(step.get("run"), str)
    ]


def test_every_agent_checkout_deletes_the_qp_topic_oracle() -> None:
    for name in QP_FENCED_WORKFLOWS:
        fences = [
            step
            for job in _load(name)["jobs"].values()
            for step in job.get("steps", []) or []
            if "rm -rf data/qp-topics" in str(step.get("run") or "")
        ]
        assert fences, (
            f"{name}: no step deletes data/qp-topics before its agent runs — "
            "the directory's membership encodes cert outcomes (docs/qp-topic.md)"
        )
        for step in fences:
            # Unconditional by design: a condition that evaluates false
            # re-admits the oracle with every check still green.
            assert "if" not in step, f"{name}: the oracle fence must not carry an `if:`"


# The tools the labeling contract denies, in the order the workflows name
# them: delegation, the shell, retrieval. `--allowedTools` only pre-approves —
# it denies nothing, and neither delegation, reads, nor a sandboxed shell
# command is permission-gated in the first place — so each of these is
# reachable unless it is named on the denial flag, and the labeling prompt's
# rules about them are prose until then. `Task` is the delegation tool's older
# name, carried so the denial survives a CLI generation that still uses it.
_LABELER_DENIED = ("Agent", "Task", "Explore", "Bash", "WebFetch", "WebSearch")

# Flags that decide what the labeler may reach. Exactly one may appear, and it
# must be the grant this posture is declared as: `--tools` would reset the
# whole built-in set (silently re-admitting a denied name, or dropping the
# reads the contract runs on), and a second `--allowedTools` line would stack
# a wider grant under a first line that still reads correct.
_LABELER_GRANT_FLAGS = ("--allowedTools", "--tools")


def _assert_labeler_denials(args: str) -> None:
    """Every surface sending the labeler's block denies the same tools.

    Workflow text only: this pins what the invocation asks for, never what
    the engine then does with it. The behaviour is the `qp-labeler-smoke`
    dispatch's to observe.
    """
    lines = [line.strip() for line in args.splitlines() if line.strip()]
    denied = [line for line in lines if line.startswith("--disallowedTools")]
    assert denied == ["--disallowedTools " + ",".join(_LABELER_DENIED)], (
        "the labeler's denial list is not the contract's: a single headless "
        "session cannot be finished by a subagent that dies with it, the prompt "
        "tells the labeler it has no shell, and the extract is its whole "
        f"evidentiary input (got {denied})"
    )
    # Denied and not also granted — a tool named on both reads to any auditor
    # of the block as one the labeler may still reach.
    granted = [line for line in lines if line.split(maxsplit=1)[0] in _LABELER_GRANT_FLAGS]
    assert granted == ["--allowedTools Write,Edit"], (
        f"the labeler's grant is not the declared whole-tool pair (got {granted})"
    )
    for tool in _LABELER_DENIED:
        assert tool not in granted[0], f"{tool} is both granted and denied"


def test_the_labeler_reaches_exactly_the_qp_io_directory() -> None:
    """The labeler's file access outside the checkout is one granted directory.

    The pinned CLI confines reads and writes to the checkout plus explicit
    `--add-dir` grants, so the extract and the output slot live in a dedicated
    `qp-io` subdirectory of $RUNNER_TEMP and that subdirectory is the one
    grant. Three ways this could rot silently: the grant widens to the bare
    temp directory (which holds the diverted oracle — handing the labeler the
    reference set destroys the measurement), one of the staged paths drifts
    out of the granted directory (the agent is structurally unable to reach
    it and every run fails no-output, the shape run 31894995596 diagnosed),
    or the sandbox's socat dependency drops from the install (the CLI's
    sandbox fails to initialize at startup)."""
    wf = _load("run-analytics.yml")
    steps = wf["jobs"]["qp-topic-label"]["steps"]
    label = next(s for s in steps if "claude-code-action" in str(s.get("uses") or ""))
    args = label["with"]["claude_args"]
    assert "--add-dir ${{ runner.temp }}/qp-io" in args
    # The scrub hardens the permission mode to `default` whatever the flag
    # says and honors whole-tool grants alone, so the posture is declared as
    # what runs: default mode, Write and Edit granted — and a restored
    # `bypassPermissions` would be dead text that reads as a wider grant than
    # the one in force.
    assert "--permission-mode default" in args
    assert "--allowedTools Write,Edit" in args
    assert "bypassPermissions" not in args
    _assert_labeler_denials(args)
    # The grant is the subdirectory, never the bare temp dir beside the oracle.
    assert "--add-dir ${{ runner.temp }}\n" not in args + "\n"
    for env_key in ("QP_TEXTS", "LABELS_OUT"):
        assert "${{ runner.temp }}/qp-io/" in label["env"][env_key]
    # The oracle's diversion target sits outside the granted directory.
    oracle = next(s for s in steps if "qp-topics-oracle" in str(s.get("run") or ""))
    assert '"$RUNNER_TEMP/qp-topics-oracle"' in oracle["run"]
    measure = next(s for s in steps if "qp-topic-measure" in str(s.get("uses") or ""))
    assert measure["with"]["labels"] == "${{ runner.temp }}/qp-io/qp-labels.jsonl"
    assert measure["with"]["texts"] == "${{ runner.temp }}/qp-io/qp-texts.json"
    sandbox = next(s for s in steps if "bubblewrap" in str(s.get("run") or ""))
    assert "socat" in sandbox["run"]


def test_the_labeler_diverts_and_restores_the_oracle() -> None:
    """The labeler needs the reference set back for its measure step, so it
    moves the directory aside and restores it from the commit — restoring the
    agent's own bytes would let a labeler grade against a file it wrote."""
    runs = _run_blocks(_load("run-analytics.yml"))
    assert any('mv data/qp-topics "$RUNNER_TEMP/qp-topics-oracle"' in run for run in runs)
    restore = next(run for run in runs if "git checkout -- data/qp-topics" in run)
    # The wipe before the restore, and the untracked-residue refusal after it,
    # are what make the fence cover the accrual base: `git checkout --`
    # restores tracked files only, and the measure step reads the committed
    # labels artifact from this path — an untracked file the agent planted
    # would survive a bare restore and ride into the published union.
    assert restore.index("rm -rf data/qp-topics") < restore.index("git checkout -- data/qp-topics")
    assert "git status --porcelain -- data/qp-topics" in restore, (
        "the pristine assertion must refuse untracked residue under data/qp-topics"
    )


#: Every workflow that writes gemini's env-redaction allowlist, and whether the
#: cells it configures carry the back-test replay clock. The sanitizer strips
#: every custom var, so for that engine the allowlist *is* the cell env contract.
GEMINI_ALLOWLIST_WORKFLOWS = (
    ("run-backtest.yml", True),
    ("run-predict.yml", False),
    ("run-evaluate.yml", False),
    ("integration-test.yml", False),
)


def _gemini_allowlist(name: str) -> set[str]:
    """The `security.environmentVariableRedaction.allowed` set one workflow writes."""
    text = (WORKFLOWS / name).read_text(encoding="utf-8")
    settings = [
        json.loads(match)
        for match in re.findall(r"printf '%s\\n' '(\{.*?\})'", text)
        if "environmentVariableRedaction" in match
    ]
    assert len(settings) == 1, f"expected exactly one allowlist writer in {name}"
    allowed = settings[0]["security"]["environmentVariableRedaction"]["allowed"]
    return set(allowed)


#: The largest prompt template a gemini cell reads in one tool call. gemini-cli
#: cuts every tool result older than the latest down to
#: ``tools.truncateToolOutputThreshold`` characters (first fifth, last four
#: fifths), so a threshold below the template's size drops its middle from the
#: agent's context once the next call lands.
GEMINI_CELL_PROMPTS = (
    Path(".github/prompts/predict.md"),
    Path(".github/prompts/evaluate.md"),
    Path(".github/prompts/predict-trial.md"),
    Path(".github/prompts/evaluate-trial.md"),
)


def test_every_gemini_settings_writer_keeps_the_whole_prompt_in_context() -> None:
    """Each workflow that writes gemini's settings sets a tool-output threshold
    at least twice the largest cell prompt, so a template read whole stays
    whole in the agent's context and has room to grow."""
    floor = 2 * max(len(path.read_text(encoding="utf-8")) for path in GEMINI_CELL_PROMPTS)
    for name, _ in GEMINI_ALLOWLIST_WORKFLOWS:
        text = (WORKFLOWS / name).read_text(encoding="utf-8")
        settings = [
            json.loads(match)
            for match in re.findall(r"printf '%s\\n' '(\{.*?\})'", text)
            if "environmentVariableRedaction" in match
        ]
        assert len(settings) == 1, f"expected exactly one gemini settings writer in {name}"
        threshold = settings[0].get("tools", {}).get("truncateToolOutputThreshold")
        assert isinstance(threshold, int), f"{name}: no tools.truncateToolOutputThreshold"
        assert threshold >= floor, f"{name}: threshold {threshold} is under {floor}"


def test_every_gemini_allowlist_covers_its_own_cell_env_contract() -> None:
    """Gemini's sanitizer strips every custom var, so the allowlist *is* the cell
    env contract for that engine — and a variable missing from it is silent.
    `REPLAY_CUTOFF` is the sharpest case: `fedcourts query` reads it from the
    environment rather than from a flag, so a stripped one narrows nothing and
    says nothing. Asserted against the `_cell_env` the runner actually builds,
    so a variable added to the contract cannot reach claude and codex while
    gemini quietly loses it. The live lanes carry no replay clock at all, and
    their allowlists are checked against a clock-free request on the same
    footing rather than being exempted — they may still name `DECIDED_BEFORE`,
    a harmless superset, but nothing requires them to name the cutoff day.
    """
    for name, replays in GEMINI_ALLOWLIST_WORKFLOWS:
        allowed = _gemini_allowlist(name)
        clock: dict[str, object] = (
            {"decided_before": 2024, "replay_cutoff": date(2026, 6, 30)} if replays else {}
        )
        request = RunRequest(
            role=UsageRole.predictor,
            court_id="scotus",
            docket_id=1,
            event_id="evt-petition-disposition",
            actor_id="claude-baseline",
            run_id="20260706T000000Z",
            prompt=Path(".github/prompts/predict.md"),
            data_root=Path("data"),
            **clock,  # type: ignore[arg-type]
        )
        assert set(_cell_env(request, "model")) <= allowed, name
        if replays:
            # Named explicitly on the one lane that sets them, so a rename in
            # `_cell_env` cannot satisfy the subset check with the wrong pair.
            assert {"DECIDED_BEFORE", "REPLAY_CUTOFF"} <= allowed, name


# What crosses from the replay job to the token holder is named by one tested
# derivation (`backtest_comparison.handoff_plan`), which both jobs call with
# the dispatch and the run id and neither reads off the disk.
BACKTEST_HANDOFF_PATHS = """\
plan=$(uv run fedcourts backtest-handoff-plan --replay "$BT_REPLAY" \\
  --candidate "$BT_CANDIDATE" --run-id "$GITHUB_RUN_ID")
report=$(jq -r '.report' <<<"$plan")
record=$(jq -r '.record // ""' <<<"$plan")
"""


def _backtest_report_upload(steps: list[dict[str, Any]]) -> int:
    """The replay job's one hand-off: the arm's report, and its record file
    where a model ran, staged out of the tree and uploaded for the publish job."""
    stage = next(i for i, step in enumerate(steps) if step.get("id") == "report")
    uploads = [
        i for i, step in enumerate(steps) if "upload-artifact" in str(step.get("uses") or "")
    ]
    found = [i for i in uploads if steps[i]["with"]["name"] == "backtest-report"]
    assert len(found) == 1, f"expected exactly one report upload, found {found}"
    # The one other upload is the merits forecasts', pinned below.
    assert [steps[i]["with"]["name"] for i in uploads if i not in found] == [MERITS_FORECASTS]
    upload = steps[found[0]]
    assert upload["with"]["path"] == "${{ runner.temp }}/backtest-report", (
        "only the staged report may cross, never the checkout's metrics/"
    )
    assert upload.get("if") == "steps.report.outputs.present == 'true'"
    assert stage < found[0]
    run = str(steps[stage]["run"])
    assert '[ -L "metrics/$report" ]' in run, "a symlinked report must be refused"
    assert '[ -L "metrics/$file" ] || [ ! -f "metrics/$file" ]' in run, (
        "a symlinked report or record file must be refused"
    )
    assert '[ -L "$(dirname "metrics/$file")" ]' in run, "nor one under a symlinked directory"
    assert 'for file in "$report" "$record"; do' in run, "nothing else may cross"
    assert BACKTEST_HANDOFF_PATHS in run
    # The standing steps name their record file as the plan does.
    replay_runs = "\n".join(str(step.get("run") or "") for step in steps)
    for kind in ("cert", "merits"):
        planned = handoff_plan(kind, "", "77").record
        assert planned == f"backtest-record/{kind}-77.jsonl"
        assert f'--record "metrics/backtest-record/{kind}-${{GITHUB_RUN_ID}}.jsonl"' in replay_runs
    # Implicit `success()`: a failed replay hands nothing off.
    assert "if" not in steps[stage]
    return found[0]


def test_the_backtest_replay_brackets_its_cells_with_the_ledger_removal() -> None:
    """A replayed petition is decided, so the committed ledger in the same
    checkout can hold the `outcome.json` the cell is being asked to forecast —
    or a merits event whose existence alone discloses the grant. The three
    engines read that tree on unequal terms and the harness probes only for
    stray *writes*, so the whole fence is step *order* and one restore source:
    nothing at runtime notices a removal that stopped happening, a restore
    reinstating bytes a cell could have written, or a restore that landed after
    a consumer of the tree. `cert-backtest` itself reads nothing under the
    ledger — its population, snapshots and scored outcomes come from the
    corpus, and its cells are provisioned under `--work-dir` — which is what
    makes the fence free.
    """
    steps = _load("run-backtest.yml")["jobs"]["backtest"]["steps"]
    runs = [str(step.get("run") or "") for step in steps]

    def index(needle: str) -> int:
        found = [i for i, run in enumerate(runs) if needle in run]
        assert len(found) == 1, f"expected exactly one step running {needle!r}, found {found}"
        return found[0]

    # The fence step runs the removal and nothing else, which is also what
    # tells it apart from the restore step's own wipe of the same path.
    fences = [i for i, run in enumerate(runs) if run.strip() == "rm -rf data/cases"]
    assert len(fences) == 1, f"expected exactly one bare data/cases removal, found {fences}"
    remove = fences[0]
    # The cell steps, named by the scratch root only their invocations pass:
    # `cert-backtest` alone also matches the PR step's `cert-backtest-plan`.
    first, last = _backtest_cell_steps(runs)
    restore = index("git checkout -- data/cases")
    # Likewise pinned to the invocation, not the PR body's echo of it.
    salience = index('fedcourts salience-replay --terms "$BT_TERMS"')
    upload = _backtest_report_upload(steps)

    assert remove < first, "the ledger leaves the tree before the replay cells run"
    assert last < restore < salience, (
        "the restore follows every cell step and precedes the salience-gate arm"
    )
    assert restore < upload, "the report leaves for the publish job from a restored tree"
    # The wipe before the checkout is what makes the restore cover untracked
    # files: `git checkout --` restores tracked paths only, so a cell that
    # wrote its own directory under data/cases would survive a bare restore.
    wipe = runs[restore].find("rm -rf data/cases")
    assert 0 <= wipe < runs[restore].index("git checkout -- data/cases"), (
        "the restore must wipe data/cases before checking it out"
    )
    assert "git status --porcelain -- data/cases" in runs[restore], (
        "the pristine assertion must refuse untracked residue under data/cases"
    )
    # Unconditional, like the oracle fence beside it: a condition that
    # evaluates false re-admits the ledger with every check still green. That
    # holds on the salience-gate path too, which runs no cells but shares the
    # checkout.
    assert "if" not in steps[remove]
    # The restore, by contrast, must run behind a failed or timed-out replay
    # too — the steps after it read this checkout either way.
    assert steps[restore].get("if") == "${{ !cancelled() }}"
    assert "continue-on-error" not in steps[restore]


def test_the_backtest_replay_brackets_its_cells_with_the_big_case_board_removal() -> None:
    """The big-case board names decided petitions beside their outcomes, and
    its decided cases are among the petitions the replay can draw: each resolved
    event in the JSON carries `actual_disposition`, and in both files a case's
    moment names its newest predicted event, where a merits moment discloses
    the grant. So both halves leave the tree with the ledger. The review PR
    salience-gate arm writes under `metrics/` in the same checkout after the
    cells, so the restore must land before it, and from the commit rather than
    the index, which would reinstate bytes a cell could have staged. Nothing
    the replay runs reads the board — it is a render target of `fedcourts
    big-cases` and the metrics refresh, neither of which runs here.
    """
    # The fenced paths are the board's own, every half of it, so a rename or a
    # new companion file breaks here rather than on the runner.
    paths = " ".join(f"metrics/{name}" for name in BOARD_ARTIFACTS)
    for name in BOARD_ARTIFACTS:
        assert (REPO_ROOT / "metrics" / name).is_file()
    steps = _load("run-backtest.yml")["jobs"]["backtest"]["steps"]
    runs = [str(step.get("run") or "") for step in steps]

    def index(needle: str) -> int:
        found = [i for i, run in enumerate(runs) if needle in run]
        assert len(found) == 1, f"expected exactly one step running {needle!r}, found {found}"
        return found[0]

    # The fence step runs the removal and nothing else.
    fences = [i for i, run in enumerate(runs) if run.strip() == f"rm -f {paths}"]
    assert len(fences) == 1, f"expected exactly one bare removal of {paths}, found {fences}"
    remove = fences[0]
    first, last = _backtest_cell_steps(runs)
    restore = index(f"git checkout HEAD -- {paths}")
    salience = index('fedcourts salience-replay --terms "$BT_TERMS"')
    upload = _backtest_report_upload(steps)

    assert remove < first, "the board leaves the tree before the replay cells run"
    assert last < restore < salience < upload, (
        "the restore follows the cells and precedes the salience-gate arm and the upload"
    )
    assert f"git status --porcelain -- {paths}" in runs[restore], (
        "the pristine assertion must refuse a board differing from the commit"
    )
    # Unconditional, like the ledger fence: a condition that evaluates false
    # re-admits the board with every check still green.
    assert "if" not in steps[remove]
    assert steps[restore].get("if") == "${{ !cancelled() }}"
    assert "continue-on-error" not in steps[restore]


def test_the_backtest_replay_brackets_its_cells_with_the_update_history_removal() -> None:
    """The weekly update history names decided events beside their outcome
    words, so it leaves the replay's tree with the board, unconditionally, and
    comes back with it from the commit before the salience-gate arm."""
    steps = _load("run-backtest.yml")["jobs"]["backtest"]["steps"]
    runs = [str(step.get("run") or "") for step in steps]
    staged = archive_path(Path("metrics"), "2026-W42").parent.as_posix()
    fences = [i for i, run in enumerate(runs) if run.strip() == f"rm -rf {staged}"]
    assert len(fences) == 1, f"expected exactly one bare removal of {staged}, found {fences}"
    remove = fences[0]
    assert "if" not in steps[remove]
    first, last = _backtest_cell_steps(runs)
    restore = next(i for i, run in enumerate(runs) if f"git checkout HEAD -- {staged}" in run)
    assert remove < first <= last < restore
    assert f"git status --porcelain -- {staged})" in runs[restore]
    assert steps[restore].get("if") == "${{ !cancelled() }}"


def test_the_backtest_replay_brackets_its_cells_with_the_merits_cuts_fit_removal() -> None:
    """The merits-cuts fit lists every merits-opening docket and thin per-class
    outcome counts, so it leaves the replay's tree unconditionally and comes
    back from the commit, where the commit holds it, before the salience arm."""
    steps = _load("run-backtest.yml")["jobs"]["backtest"]["steps"]
    runs = [str(step.get("run") or "") for step in steps]
    [fit] = [path for path in REFRESH_ARTIFACTS if path.endswith("merits-cuts.json")]
    fences = [i for i, run in enumerate(runs) if run.strip() == f"rm -f {fit}"]
    assert len(fences) == 1, f"expected exactly one bare removal of {fit}, found {fences}"
    remove = fences[0]
    assert "if" not in steps[remove]
    first, last = _backtest_cell_steps(runs)
    restore = next(i for i, run in enumerate(runs) if f"git checkout HEAD -- {fit}" in run)
    assert remove < first <= last < restore
    assert f"git ls-tree --name-only HEAD {fit})" in runs[restore]
    assert f"git status --porcelain -- {fit})" in runs[restore]
    assert steps[restore].get("if") == "${{ !cancelled() }}"
    assert "continue-on-error" not in steps[restore]
    salience = next(i for i, run in enumerate(runs) if "fedcourts salience-replay" in run)
    assert restore < salience


def _backtest_cell_steps(runs: list[str]) -> tuple[int, int]:
    """The first and last of the back-test's three cell steps: cert's, merits'
    and the comparison's, which runs either kind twice.

    Each is named by the scratch root only a cell invocation passes, and each
    must be the one step invoking its commands, so a further arm that runs
    cells fails here until the fences are checked around it too.
    """
    cells = [i for i, run in enumerate(runs) if '--work-dir "$work_dir"' in run]
    commands = [
        sorted(
            name
            for name in (
                "fedcourts cert-backtest \\",
                "fedcourts merits-backtest \\",
                "fedcourts cert-backtest-compare \\",
                "fedcourts merits-backtest-compare \\",
            )
            if name in runs[i]
        )
        for i in cells
    ]
    assert commands == [
        ["fedcourts cert-backtest \\"],
        ["fedcourts merits-backtest \\"],
        ["fedcourts cert-backtest-compare \\", "fedcourts merits-backtest-compare \\"],
    ], commands
    return cells[0], cells[-1]


def test_the_backtest_publish_job_checks_the_report_before_it_mints() -> None:
    """The publish job holds the dev App token, whose bypass covers `main`'s
    approval rule, and reads bytes a replay cell could have written. So every
    step that reads them runs before the mint: the hand-off must hold the arm's
    report, at most this run's record file beside it, and nothing else, each as
    a regular file at a path the job derives for itself; the report overlays
    the committed copy rather than replacing `metrics/` (an upload drops
    dotfiles, and a replaced tree would stage their deletion) and the record
    file must be new, the record being append-only; the tree may then differ
    from the commit at those paths alone, the report modified or, for an arm's
    first, new; the record is read back through the schema, the plan is
    rendered, and the change and the prose are scanned for secrets.
    The token steps run only on a checked change, and run git and gh alone."""
    steps = _load("run-backtest.yml")["jobs"]["publish"]["steps"]
    names = [step.get("name") for step in steps]
    stage_at = next(i for i, step in enumerate(steps) if step.get("id") == "stage")
    mint_at = names.index("Mint app token")
    assert stage_at < mint_at
    run = str(steps[stage_at]["run"])
    assert "rm -rf metrics" not in run and "git add -A" not in run
    assert BACKTEST_HANDOFF_PATHS in run, "both jobs derive the same two paths"
    # The publisher also reads what the check below is told to expect.
    assert 'kind=$(jq -r \'.kind // ""\' <<<"$plan")' in run
    assert 'predictor=$(jq -r \'.predictor // ""\' <<<"$plan")' in run
    assert 'held=$(cd "$dir" && find . -mindepth 1 ! -type d | LC_ALL=C sort)' in run
    assert 'elif [ "$held" != "./$report" ]; then' in run
    assert '[ -L "$dir/$report" ]' in run
    assert '[ -n "$(find "$dir" -mindepth 1 -type l)" ]' in run
    assert 'cp "$dir/$report" "metrics/$report"' in run
    assert '[ -e "metrics/$record" ] || [ -L "metrics/$record" ]' in run, (
        "a record file is never rewritten"
    )
    # What crossed is checked as data, by kind, predictor and arm, before it is staged.
    assert 'uv run fedcourts backtest-handoff-check "${check[@]}"' in run
    assert run.index("backtest-handoff-check") < run.index('git add "$path"')
    allowed = (
        '" M metrics/${report}" | "?? metrics/${report}") ;;\n'
        + '    "?? metrics/${record}")\n'
        + '      [ "$recorded" = true ] || line=\n'
        + '      paths+=("metrics/$record") ;;\n'
        + "    *) line= ;;\n"
    )
    assert allowed in run, "the tree may differ at the report and the new record file alone"
    assert "uv run fedcourts cert-backtest-plan" in run
    assert "uv run fedcourts scan-diff-for-secrets" in run
    assert run.index('git add "$path"') < run.index("scan-diff-for-secrets")
    assert run.rstrip().endswith('echo "land=true" >> "$GITHUB_OUTPUT"')
    for step in steps[mint_at:]:
        assert step.get("if") == "steps.stage.outputs.land == 'true'", step.get("name")
        assert "uv run" not in str(step.get("run") or ""), step.get("name")


def test_case_summaries_sit_inside_the_backtest_ledger_fence() -> None:
    """A committed case summary of a decided petition states its outcome, so a
    replay cell must not read one. No fence of its own does that: the summary
    path sits under `data/cases/`, which the back-test removes whole before its
    cells run (the test above pins the step). This pins the other half — that
    the summary layout stays inside the removed tree — so moving summaries out
    of `data/cases/` fails here instead of quietly re-admitting outcomes."""
    summary = CasePaths(Path("data"), "scotus", 1).summary("2026-09-20")
    assert summary.is_relative_to(Path("data/cases"))
    steps = _load("run-backtest.yml")["jobs"]["backtest"]["steps"]
    assert any(str(step.get("run") or "").strip() == "rm -rf data/cases" for step in steps)


def test_the_qp_labels_push_guard_checks_rows_not_ledger_counts() -> None:
    """A run exactly one batch behind lands a same-length ledger with identical
    {batch, labeler, published} tuples — every batch is ceiling-sized — so a
    tuple-prefix check alone passes in precisely the stale case it exists for.
    The registered rule is row immutability for labeler-published entries, and
    the guard must deliver it mechanically: ledger strict extension plus
    byte-identical containment of every labeler-sourced row main publishes."""
    runs = _run_blocks(_load("run-analytics.yml"))
    guard = next(run for run in runs if "stale or divergent" in run)
    assert 'select(.source == "labeler")' in guard
    assert "($a - $b) | length == 0" in guard, "row containment, not counts, is the check"
    assert "($b | length) > ($a | length)" in guard, (
        "the ledger must strictly extend main's — an equal ledger is a settled rerun"
    )
    # The operands travel as files. The row arrays are the artifact's whole
    # labeler-sourced content, past the kernel's 128 KiB per-argument cap from
    # the second batch on, so an `--argjson` carrying them never starts jq;
    # `-se` reads them as files and makes jq's own exit the verdict. Every
    # assertion below reads the block's code, not its comments, so prose
    # naming the rejected form cannot satisfy or defeat one.
    code = "\n".join(line for line in guard.splitlines() if not line.lstrip().startswith("#"))
    assert "--argjson" not in code, "the row sets do not fit one argv string"
    assert 'jq -se "$2" "$3" "$4"' in code
    assert '"$RUNNER_TEMP/landed-ledger.json" "$RUNNER_TEMP/incoming-ledger.json"' in code
    assert '"$RUNNER_TEMP/landed-rows.json" "$RUNNER_TEMP/incoming-rows.json"' in code
    # Fail closed on the check's own terms: a jq that could not run (exit
    # above 1 — missing file, malformed operand, program error) must end the
    # step on its own message, never fall through as the condition failing.
    assert "|| rc=$?" in code and '[ "$rc" -gt 1 ]' in code and 'exit "$rc"' in code, (
        "an unrunnable check must refuse as unrunnable, not as a false condition"
    )
    # The prior is read from the fetched ref, not the work tree: `checkout -f`
    # leaves untracked files in place, so while main does not carry the
    # artifact a tree read would hand the guard the run's own file as the
    # prior and refuse the first batch.
    assert 'git cat-file -e "origin/main:${LABELS_DIR}/${LABELS_NAME}"' in guard
    assert 'git show "origin/main:${LABELS_DIR}/${LABELS_NAME}"' in guard
    # Between the branch switch and the copy back into the tree, the only
    # mentions of the artifact path are the ref-qualified reads and the error
    # prose — never a bare tree read, under any quoting.
    switched = guard[
        guard.index('git checkout -q -f -B "$BRANCH" origin/main') : guard.index(
            'cp "$RUNNER_TEMP/qp-topics.json" "${LABELS_DIR}/${LABELS_NAME}"'
        )
    ]
    bare = switched.replace("origin/main:${LABELS_DIR}/${LABELS_NAME}", "").replace(
        "newest ${LABELS_DIR}/${LABELS_NAME}", ""
    )
    assert "${LABELS_DIR}/${LABELS_NAME}" not in bare, (
        "the prior must come from origin/main, never from the checked-out tree"
    )


def _env_mappings(name: str) -> list[tuple[str, dict[str, Any]]]:
    """Every ``env:`` mapping in the workflow — workflow-, job-, and step-level."""
    wf = _load(name)
    found: list[tuple[str, dict[str, Any]]] = []
    if isinstance(wf.get("env"), dict):
        found.append((f"{name}: workflow env", wf["env"]))
    for job_id, job in wf["jobs"].items():
        if isinstance(job.get("env"), dict):
            found.append((f"{name}: job {job_id}", job["env"]))
        for step in job.get("steps", []) or []:
            if isinstance(step.get("env"), dict):
                label = step.get("name", step.get("uses", "run step"))
                found.append((f"{name}: job {job_id}, step {label!r}", step["env"]))
    return found


# Every workflow that addresses the corpus estate: the cell workflows, the
# writer lanes, the integration scenarios, and the analysis surface. A workflow
# leaving this set — or a new corpus-reading workflow not joining it — is a
# deliberate act.
# staging-corpus-refresh.yml is deliberately absent: its source and destination
# are pinned on the command line from dedicated variables, so it reads NO
# ambient corpus variable at all, and the pinning test below holds it to that.
BASE_URL_WORKFLOWS = {
    "corpus-check.yml",
    "integration-test.yml",
    "run-analytics.yml",
    "run-backtest.yml",
    "run-evaluate.yml",
    "run-predict.yml",
    "run-pull.yml",
    "run-repair.yml",
    "run-seed.yml",
    "summarize.yml",
}


def test_the_corpus_base_url_is_spelled_once_across_the_reading_workflows() -> None:
    """Every env block addressing the corpus names one base URL, verbatim —
    and the workflows carrying it are exactly the corpus-reading set.

    A respelled expression (a fallback naming another variable, a different
    variable outright) forks the read path between two surfaces that must
    agree: the cell workflows and the integration scenarios certify each other
    only while their env is byte-identical. And a workflow that drops the
    address entirely does not uniformly fail — its index reads raise, but its
    payload reads answer empty from a payload-free index, which is silent — so
    coverage is pinned per workflow, not as a count.
    """
    covered: set[str] = set()
    for name in sorted(p.name for p in WORKFLOWS.glob("*.y*ml")):
        for context, env in _env_mappings(name):
            if BASE_URL_ENV_KEY not in env:
                continue
            covered.add(name)
            assert env[BASE_URL_ENV_KEY] == BASE_URL_ENV_EXPRESSION, (
                f"{context}: {BASE_URL_ENV_KEY} must be exactly "
                f"{BASE_URL_ENV_EXPRESSION!r}, got {env[BASE_URL_ENV_KEY]!r}"
            )
    assert covered == BASE_URL_WORKFLOWS, (
        f"corpus base-URL coverage drifted: {sorted(covered ^ BASE_URL_WORKFLOWS)}"
    )


def test_no_workflow_surface_names_a_store_half_or_the_split_mode() -> None:
    """Every workflow and composite addresses the corpus by base URL alone.

    The store's address is the split mode (`Settings.corpus_split`), so these
    spellings are not merely redundant: a falsy mode forwarded beside
    an addressed store turns the split off and every payload read answers
    empty from a payload-free index — a run that stays green and produces
    nothing. A half named on its own outranks the derived one, so it can pair
    one environment's index with another's store just as quietly. Textual on
    purpose, over `.github/workflows/*.y*ml` and `.github/actions/*/action.y*ml`:
    an `env:` value, a composite input, a `with:` line and a comment all count,
    because each is how the spelling would come back.
    """
    surfaces = sorted(WORKFLOWS.glob("*.y*ml")) + sorted(ACTIONS.glob("*/action.y*ml"))
    for path in surfaces:
        text = path.read_text(encoding="utf-8")
        where = path.relative_to(REPO_ROOT)
        for spelling in FORBIDDEN_ADDRESS_SPELLINGS:
            assert spelling not in text, (
                f"{where} names {spelling}: a corpus-reading surface addresses "
                f"its estate with {BASE_URL_ENV_EXPRESSION} alone, from which both "
                "store halves — and so the split mode — derive"
            )


# The variables the staging runbook's scenario repoint sets on the staging
# environment — the refresh lane must reference NEITHER, or the repoint moves
# the seeder's source with it.
_SCENARIO_REPOINT_VARS = (
    "vars.CORPUS_BASE_URL",
    "vars.FEDCOURTS_CORPUS_POINTER",
)


def test_the_refresh_lane_pins_its_source_out_of_the_scenario_variables() -> None:
    """The refresh lane's source and the scenarios' corpus wiring are disjoint.

    The seeder reads from — and its refusal rail compares against — a source
    pinned on the command line from a dedicated production-source variable.
    The staging runbook repoints the scenario variables at the staging pair,
    so a reference to either of them here would have that repoint silently
    move the seeder's source, and the rail with it: the seeder would read the
    staging pair as its own source and refuse every legitimate re-seed. The
    guard is textual on purpose — no expression anywhere in the file, not
    just no env mapping — and the source and destination come from distinct
    variables so the two sides can never be flipped together.
    """
    text = (WORKFLOWS / "staging-corpus-refresh.yml").read_text(encoding="utf-8")
    for expression in _SCENARIO_REPOINT_VARS:
        assert expression not in text, (
            f"staging-corpus-refresh.yml references {expression}, which the "
            "staging runbook's scenario repoint moves — the refresh lane's "
            "source must come only from its dedicated production-source "
            "variables"
        )
    pinned = {
        "SOURCE_BASE": "${{ vars.PROD_CORPUS_BASE_URL }}",
        "DEST_BASE": "${{ vars.STAGING_CORPUS_BASE_URL }}",
    }
    seed_steps = [
        step
        for job in _load("staging-corpus-refresh.yml")["jobs"].values()
        for step in job.get("steps", []) or []
        if "corpus-seed-slice" in str(step.get("run", ""))
    ]
    assert len(seed_steps) == 1, "expected exactly one seeding step"
    env = seed_steps[0].get("env") or {}
    for key, expression in pinned.items():
        assert env.get(key) == expression, (
            f"seed step env {key} must be exactly {expression!r}, got {env.get(key)!r}"
        )
    backing = [
        expression.removeprefix("${{ ").removesuffix(" }}") for expression in pinned.values()
    ]
    assert len(set(backing)) == len(backing), (
        f"the source and the destination must come from distinct variables, got {backing}"
    )
    run_block = str(seed_steps[0]["run"])
    for flag, variable in (
        ("--source-base-url", '"${SOURCE_BASE}"'),
        ("--dest-base-url", '"${DEST_BASE}"'),
    ):
        assert f"{flag} {variable}" in run_block, (
            f"the seed invocation must pass {flag} {variable} — the pin is "
            "only a pin if the command consumes it"
        )
    # The textual guard above is name-based, so also pin the env surfaces
    # exactly: a corpus URL smuggled in under a different name would land in
    # one of these mappings.
    assert set(env) == {
        "DOCKETS",
        "APPLY",
        "SOURCE_BASE",
        "DEST_BASE",
    }, f"unexpected seed-step env keys: {sorted(env)}"
    job_envs = [
        job["env"]
        for job in _load("staging-corpus-refresh.yml")["jobs"].values()
        if isinstance(job.get("env"), dict)
    ]
    assert job_envs == [{"FEDCOURTS_CORPUS_BACKEND": "ranged"}], (
        f"the refresh job's env must be exactly the backend literal, got {job_envs}"
    )


# The corpus composites resolve their own corpus connection — the sidecar even
# hydrates full-query bodies server-side — so their address rides a `with:`
# input rather than env. Same one-spelling rule, one level up, and it covers
# every corpus composite: a call site is the only place the input is set.
CORPUS_COMPOSITES = ("corpus-sidecar", "corpus-readonly", "corpus-ranged")
COMPOSITE_BASE_URL_INPUT = "corpus-base-url"


def test_corpus_composite_call_sites_pass_the_base_url_with_the_same_spelling() -> None:
    """Every corpus composite call site addresses the estate, in the canonical
    spelling. A call site that omitted it would run with no corpus at all; one
    that respelled it — another environment's pinned address, say — would serve
    a different estate than the job's own in-process reads resolve, and, for the
    sidecar, bodiless `full` rows to every cell while the run stays green.
    A composite's ``required:`` does not enforce this, so the call sites do."""
    for name in sorted(p.name for p in WORKFLOWS.glob("*.y*ml")):
        for job_id, job in _load(name)["jobs"].items():
            for step in job.get("steps", []) or []:
                uses = str(step.get("uses", ""))
                if not any(uses.endswith(f"actions/{c}") for c in CORPUS_COMPOSITES):
                    continue
                with_block = step.get("with") or {}
                assert with_block.get(COMPOSITE_BASE_URL_INPUT) == BASE_URL_ENV_EXPRESSION, (
                    f"{name}: job {job_id}: {uses} {COMPOSITE_BASE_URL_INPUT} must "
                    f"be exactly {BASE_URL_ENV_EXPRESSION!r}, got "
                    f"{with_block.get(COMPOSITE_BASE_URL_INPUT)!r}"
                )


# The out-of-band corpus index pointer, in its one spelling and its one home.
# It is the only corpus variable that REDIRECTS a read — the store URLs say
# where to look, this says which blob to read there — so both halves are
# pinned: the exact expression (no `|| ''`, which would be a no-op an unset
# variable already gives, and no respelling), and the exact set of surfaces
# that may carry it.
POINTER_ENV_EXPRESSION = "${{ vars.FEDCOURTS_CORPUS_POINTER }}"
# The fenced form run-analytics's corpus pulls carry, as the corpus-readonly
# composite's explicit input (the sidecar composite's rule: every call site
# shows its read configuration): forwarded only off `main`, so a pointer that
# ever appears at repository scope still cannot repoint a prod-bound run of a
# publishing lane — the scenario lane accepts that residual as a provisioning
# discipline (docs/security.md's "staging environment only" rule). `ref_name`,
# the environment expression's own key, so the fence is its exact complement:
# whatever binds `prod` forwards nothing, tag refs included.
FENCED_POINTER_INPUT_EXPRESSION = (
    "${{ github.ref_name != 'main' && vars.FEDCOURTS_CORPUS_POINTER || '' }}"
)
# The scenario lane alone may carry the variable as env. The production lanes
# read the pair the committed pointer names, so a pointer reaching
# run-predict/run-evaluate/the writers would repoint a real run's corpus at
# another blob — hence a pinned set rather than a count, exactly as the base
# URL is pinned above. run-analytics carries it only as the fenced composite
# input, pinned by its own test below.
POINTER_WORKFLOWS = {"integration-test.yml"}


def test_the_corpus_pointer_is_spelled_once_and_scoped_to_the_scenario_lane() -> None:
    """The pointer override travels as env in one spelling, on one workflow.

    A copy-paste onto a production lane silently redirects that lane's corpus
    reads to whatever blob the variable names; a respelling forks the read
    path between the job env and the sidecar input, which must agree for the
    sidecar to serve the same pair the in-process reads resolve. (The other
    carrier — run-analytics's fenced composite input — has its own pin two
    tests below.)
    """
    covered: set[str] = set()
    for name in sorted(p.name for p in WORKFLOWS.glob("*.y*ml")):
        for context, env in _env_mappings(name):
            if "FEDCOURTS_CORPUS_POINTER" not in env:
                continue
            covered.add(name)
            assert env["FEDCOURTS_CORPUS_POINTER"] == POINTER_ENV_EXPRESSION, (
                f"{context}: the corpus pointer must be exactly "
                f"{POINTER_ENV_EXPRESSION!r}, got {env['FEDCOURTS_CORPUS_POINTER']!r}"
            )
    assert covered == POINTER_WORKFLOWS, (
        f"corpus pointer coverage drifted: {sorted(covered ^ POINTER_WORKFLOWS)}"
    )


def test_sidecar_call_sites_pass_the_pointer_with_the_same_spelling() -> None:
    """A sidecar call site's pointer input matches the job env's expression.

    The sidecar is a separate process resolving its own corpus connection, so
    a call site whose pointer disagrees with the job env serves one blob's
    index rows to cells whose in-process reads resolve another's.
    """
    for name in sorted(p.name for p in WORKFLOWS.glob("*.y*ml")):
        for job_id, job in _load(name)["jobs"].items():
            for step in job.get("steps", []) or []:
                if not str(step.get("uses", "")).endswith("actions/corpus-sidecar"):
                    continue
                pointer = (step.get("with") or {}).get("corpus-pointer")
                if pointer is None:
                    continue
                assert pointer == POINTER_ENV_EXPRESSION, (
                    f"{name}: job {job_id}: corpus-sidecar corpus-pointer must be "
                    f"exactly {POINTER_ENV_EXPRESSION!r}, got {pointer!r}"
                )


# The lanes whose corpus jobs resolve their environment from the dispatching
# ref, so a staging dispatch rehearses against the staging pair.
REHEARSABLE_CORPUS_LANES = frozenset({"run-analytics.yml", "summarize.yml"})


def test_corpus_readonly_call_sites_carry_the_pointer_only_on_the_rehearsable_lane() -> None:
    """The rehearsable lanes' corpus pulls (run-analytics, summarize) forward
    the out-of-band pointer as the
    composite's fenced explicit input — resolution alone would leave a
    staging-bound pull resolving the committed production digest against the
    staging remote — and no production lane passes one at all: a pointer on
    run-predict/run-evaluate/run-backtest would repoint a real run's corpus
    at whatever blob the variable names."""
    for name in sorted(p.name for p in WORKFLOWS.glob("*.y*ml")):
        for job_id, job in _load(name)["jobs"].items():
            for step in job.get("steps", []) or []:
                if not str(step.get("uses", "")).endswith("actions/corpus-readonly"):
                    continue
                pointer = (step.get("with") or {}).get("corpus-pointer")
                if name in REHEARSABLE_CORPUS_LANES:
                    assert pointer == FENCED_POINTER_INPUT_EXPRESSION, (
                        f"{name}: job {job_id}: corpus-readonly must forward the fenced "
                        f"pointer, got {pointer!r}"
                    )
                else:
                    assert pointer is None, (
                        f"{name}: job {job_id}: a production lane must not pass "
                        f"corpus-pointer, got {pointer!r}"
                    )


# The codex cell's MCP wiring, in the one spelling every surface must share.
# The live cells and the engine-smoke codex leg certify each other only while
# these agree: the smoke exists to say what a real codex transcript's MCP
# items look like, and an answer collected under different wiring than the
# cells run is an answer about a configuration nothing else uses. Each half is
# separately silent when it drifts — a config written where the CLI does not
# read it, a port the sidecar does not serve, a server id the manifest does not
# resolve, a home the session rollout does not land in — and the cell still
# runs, still validates, and still reports no MCP calls. The redirect carries a
# second stake now that the same file declares the cell's permission profile:
# written where the CLI does not read it, the codex step names a profile no
# config defines and the cell dies at startup instead of degrading.
CODEX_MCP_HTTP_URL = "--http-url courtlistener=http://127.0.0.1:8378/mcp"
# The spellings that point a client at the sidecars: the CourtListener URL by
# name; `--sidecar`, which emits every resolved server at its own sidecar URL
# (`mcp.sidecar_urls`); and the probe leg's variable, which is one or the other
# by scenario.
CODEX_MCP_SIDECAR_SPELLINGS = (CODEX_MCP_HTTP_URL, "--sidecar", '"$SIDECARS"')
PROBE_SIDECARS_EXPRESSION = (
    "${{ matrix.scenario == 'engine-tool-smoke' && '--sidecar' || "
    "'--http-url=courtlistener=http://127.0.0.1:8378/mcp' }}"
)
CODEX_MCP_CONFIG_REDIRECT = "> .codex/config.toml"
CODEX_HOME_EXPRESSION = "${{ github.workspace }}/.codex"
CODEX_MCP_WORKFLOWS = ("run-predict.yml", "run-evaluate.yml", "integration-test.yml")


def _joined_run_blocks(name: str) -> list[str]:
    """Every ``run:`` block with whitespace collapsed, so a cosmetic re-wrap
    cannot split a flag off the command it belongs to."""
    return [" ".join(block.split()) for block in _run_blocks(_load(name))]


# gemini-cli discovers context files by name in every workspace directory: the
# default `GEMINI.md`, and `MEMORY.md` where a project-memory directory is in
# play. `context.fileName` in a settings file cannot retire either — the CLI
# unions the configured name with the built-in one rather than replacing it —
# so the only control on this channel is that no such file is in the tree.
GEMINI_CONTEXT_FILENAMES = ("GEMINI.md", "MEMORY.md")


# Walks the whole checkout, data/ and docs/ included, so it carries both lane
# marks; a change that adds such a file is `code` and runs the full suite.
@pytest.mark.reads_data
@pytest.mark.reads_docs
def test_no_file_in_the_checkout_is_a_gemini_context_file() -> None:
    """The checkout is a context-file discovery root for every gemini cell.

    A gemini cell launches in the checkout, and the back-test additionally
    admits each cell's case tree, so anything named like a context file inside either
    tree is read into the model's context before the prompt contract is —
    instructions with none of a prompt's review, no process-digest input, and
    no artifact. Nothing in this repository is meant to be one; the pin is that
    nothing becomes one by accident, under any directory, including a path an
    agent's own tooling might drop one in.
    """
    found = sorted(
        path.relative_to(REPO_ROOT).as_posix()
        for name in GEMINI_CONTEXT_FILENAMES
        for path in REPO_ROOT.rglob(name)
        if ".git/" not in path.as_posix() and path.is_file()
    )
    assert found == [], (
        "these files are read into every gemini cell's context by name: " + ", ".join(found)
    )


# Walks data/, so it carries the data lane's mark; a change that adds such a
# file is `code` and runs the full suite.
@pytest.mark.reads_data
def test_no_file_under_data_is_an_agent_instruction_file() -> None:
    """Every engine's cells read the ledger, so no agent context file lives in it.

    Claude Code loads a nested `CLAUDE.md` when it reads a file in that
    directory, Codex gathers `AGENTS.md` from the root down to its working
    directory, and
    gemini-cli discovers `GEMINI.md` / `MEMORY.md` anywhere in its workspace. A
    cell that browses `data/` would take one committed there as instructions.
    The path jail refuses such an addition on the auto-merged lanes; this pins
    the tree itself, so one that arrived by any other writer fails CI too. The
    name set is the jail's own, case-insensitive, at any depth.
    """
    data_root = REPO_ROOT / "data"
    assert data_root.is_dir(), "no data/ tree at the repo root — the scan would pass vacuously"
    files = (p.relative_to(REPO_ROOT).as_posix() for p in data_root.rglob("*") if p.is_file())
    found = sorted(rel for rel in files if is_agent_context_path(rel))
    assert found == [], (
        "these files under data/ are read as instructions by an agent cell: " + ", ".join(found)
    )


def test_the_codex_mcp_wiring_agrees_across_the_cells_and_the_smoke() -> None:
    """`mcp-config --engine codex` is invoked identically on both surfaces:
    same sidecar URL and server id, redirected to the file the CLI reads."""
    for name in CODEX_MCP_WORKFLOWS:
        blocks = [b for b in _joined_run_blocks(name) if "mcp-config --engine codex" in b]
        assert blocks, f"{name}: no codex mcp-config invocation found"
        for block in blocks:
            assert any(spelling in block for spelling in CODEX_MCP_SIDECAR_SPELLINGS), (
                f"{name}: codex mcp-config must name the sidecar as one of "
                f"{CODEX_MCP_SIDECAR_SPELLINGS!r}; a drifted port or server id "
                f"silently falls back to a stdio spawn or fails the step"
            )
            assert CODEX_MCP_CONFIG_REDIRECT in block, (
                f"{name}: codex mcp-config must write {CODEX_MCP_CONFIG_REDIRECT!r} "
                f"— the CODEX_HOME the cell runs under"
            )


def test_the_probe_names_the_web_search_sidecar_only_where_one_was_launched() -> None:
    """The boot probe launches no web search sidecar, so its config must not
    name one: the probe leg's variable is `--sidecar` for the tool probe alone."""
    text = (WORKFLOWS / "integration-test.yml").read_text(encoding="utf-8")
    assert f"SIDECARS: {PROBE_SIDECARS_EXPRESSION}" in text
    assert "web-search: ${{ matrix.scenario == 'engine-tool-smoke' && 'true' || 'false' }}" in text


def test_only_the_sidecar_launch_step_names_the_search_provider_key() -> None:
    """The provider key reaches the composite's launch input and nothing else:
    no agent step, config step or other job carries it, in any workflow."""
    carriers = set()
    for path in sorted(WORKFLOWS.glob("*.yml")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if "WEB_SEARCH_API_KEY" in line:
                assert line.strip().startswith("web-search-api-key:"), f"{path.name}: {line}"
                carriers.add(path.name)
    assert carriers == {"run-predict.yml", "run-evaluate.yml", "integration-test.yml"}
    action = (ACTIONS / "mcp-sidecar" / "action.yml").read_text(encoding="utf-8")
    # The env binding, the emptiness test and the unset: no other step reads it.
    assert action.count("WEB_SEARCH_API_KEY") == 3
    assert action.count("WEB_SEARCH_API_KEY: ${{ inputs.web-search-api-key }}") == 1


def test_a_predict_cell_is_bounded_by_its_own_context_and_never_unbounded() -> None:
    """The date bound is the leakage control on a predict cell's searches, so
    run-predict hands the sidecar the cell's context and never the unbounded
    switch; a judge and the probes, which forecast nothing, serve unbounded."""
    predict = (WORKFLOWS / "run-predict.yml").read_text(encoding="utf-8")
    assert "web-search-unbounded" not in predict
    assert (
        "web-search-context: data/cases/${{ matrix.court }}/${{ matrix.docket }}"
        + "/record/context.json"
    ) in predict
    for name in ("run-evaluate.yml", "integration-test.yml"):
        text = (WORKFLOWS / name).read_text(encoding="utf-8")
        assert "web-search-context" not in text, name
        assert text.count('web-search-unbounded: "true"') == text.count("web-search:"), name


def test_the_sidecar_launch_lets_the_command_refuse_a_double_or_missing_bound() -> None:
    """The composite passes both bound flags as given, so `mcp-serve` is what
    refuses a launch naming both or neither; and its quiet exit keys on the
    words `mcp-serve` prints for an actor without the server."""
    action = (ACTIONS / "mcp-sidecar" / "action.yml").read_text(encoding="utf-8")
    assert "bound+=(--unbounded)" in action and 'bound+=(--context "$WEB_SEARCH_CONTEXT")' in action
    assert "elif" not in action
    assert 'grep -q "has no manifest server" web-search-sidecar.log' in action
    cli = (REPO_ROOT / "src" / "fedcourtsai" / "cli.py").read_text(encoding="utf-8")
    assert "has no manifest server" in cli
    # Both sidecars are launched before either health wait.
    assert action.index("Launch the web search sidecar") < action.index(
        "Wait for the CourtListener MCP sidecar"
    )


# A credential-shaped env name on an `mcp-config` step is the one input that
# changes what the command writes: stdio entries inject token values from the
# emitting process's environment into the generated file, which is the residual
# the localhost sidecar retired. `--http-url` entries carry no token whatever
# the env holds, so this is defence for the day someone drops the flag.
_CREDENTIAL_ENV_NAME = re.compile(r"TOKEN|SECRET|PASSWORD|CREDENTIAL|API_KEY|AUTH", re.IGNORECASE)


def test_no_mcp_config_step_can_inject_a_token_into_the_file_it_writes() -> None:
    """Every `mcp-config` step's env is identifiers only — no credential-shaped
    name, no `secrets.` expression — on the cell workflows and the smoke leg
    alike, so no generated client config can carry a token value."""
    seen: set[str] = set()
    for path in sorted(WORKFLOWS.glob("*.y*ml")):
        for job_id, job in _load(path.name)["jobs"].items():
            for step in job.get("steps", []) or []:
                run = step.get("run")
                if not isinstance(run, str) or "mcp-config" not in run:
                    continue
                seen.add(path.name)
                context = f"{path.name}: job {job_id}, step {step.get('name')!r}"
                for key, value in (step.get("env") or {}).items():
                    assert not _CREDENTIAL_ENV_NAME.search(key), (
                        f"{context}: credential-shaped env {key!r} on an mcp-config "
                        f"step — a stdio entry would write its value into the "
                        f"generated config file"
                    )
                    assert "secrets." not in str(value), (
                        f"{context}: env {key!r} interpolates a secret into an mcp-config step"
                    )
    assert CODEX_MCP_WORKFLOWS[1] in seen, "the smoke leg must generate its own MCP config"


def test_every_codex_home_is_the_workspace_dir_the_config_is_written_into() -> None:
    """One spelling of ``CODEX_HOME`` everywhere, and the smoke declares it.

    The config lands in ``.codex`` and the session rollout the usage, retrieval,
    and shape captures read lands under it, so a step that omits the variable
    gets the CLI's own default (or, in the local cascade, a temp home named
    after a pid) and every one of those reads misses in silence.
    """
    declared: set[str] = set()
    for path in sorted(WORKFLOWS.glob("*.y*ml")):
        for context, env in _env_mappings(path.name):
            if "CODEX_HOME" not in env:
                continue
            declared.add(path.name)
            assert env["CODEX_HOME"] == CODEX_HOME_EXPRESSION, (
                f"{context}: CODEX_HOME must be exactly {CODEX_HOME_EXPRESSION!r}, "
                f"got {env['CODEX_HOME']!r}"
            )
    assert CODEX_MCP_WORKFLOWS[1] in declared, (
        "the engine-smoke codex leg must pin CODEX_HOME: unset, the cascade "
        "picks a temp home and neither the MCP config nor the shape "
        "distillation finds what it is looking for"
    )


def _provision_lines(name: str) -> list[str]:
    """Every provision-snapshot invocation, with shell continuations joined so
    a cosmetic re-wrap cannot split a flag off its command, and shell comments
    skipped so prose mentioning the command is not scanned as one."""
    return [
        line
        for run in _run_blocks(_load(name))
        for line in run.replace("\\\n", " ").splitlines()
        if "provision-snapshot" in line and not line.lstrip().startswith("#")
    ]


def test_the_forward_cell_provisions_with_the_leakage_guard() -> None:
    """`--refuse-terminal --mode forward --event` is the forward cell's only
    leakage guard, and its step is `continue-on-error`, so a dropped flag
    fails nothing at runtime — a decided event's outcome would simply be
    handed to a "forward" predictor."""
    lines = _provision_lines("run-predict.yml")
    assert lines, "run-predict.yml no longer provisions a snapshot"
    for line in lines:
        assert "--refuse-terminal" in line and "--mode forward" in line and "--event" in line, line


def test_the_evaluate_cell_provisions_without_the_forward_guard() -> None:
    # The mirror pin: an evaluator provisions the outcome-bearing record, so
    # refusing terminal events there would break every evaluate cell.
    lines = _provision_lines("run-evaluate.yml")
    assert lines, "run-evaluate.yml no longer provisions a snapshot"
    for line in lines:
        assert "--refuse-terminal" not in line, line


def test_only_trusted_repo_code_carries_the_corpus_credentials() -> None:
    """A cell's read credentials ride `run:` steps of our own code, never an action.

    The containment the cell workflows rest on is that the corpus role's
    credentials sit in the `env:` of individual steps rather than the job env,
    so no agent step inherits them. A runtime guard asserts the job half before
    the agent runs; nothing pins the step half, and the block is hand-copied
    once per provisioning step, so the drift this catches is one paste landing
    on a `uses:` step — an engine action, say — which would hand a model's
    process live cloud credentials with no guard in the way.
    """
    for name in ("run-predict.yml", "run-evaluate.yml", "run-backtest.yml"):
        carriers = [
            step
            for job in _load(name)["jobs"].values()
            for step in job.get("steps", []) or []
            if any(
                key.startswith("AWS_") and key not in ("AWS_REGION", "AWS_DEFAULT_REGION")
                for key in (step.get("env") or {})
            )
        ]
        for step in carriers:
            label = step.get("name") or step.get("uses") or "<unnamed>"
            assert "uses" not in step, (
                f"{name}: step {label!r} hands corpus credentials to an action; "
                "they belong to `run:` steps of this repo's own code only"
            )
            assert "uv run fedcourts" in step["run"], (
                f"{name}: step {label!r} carries corpus credentials but runs "
                "something other than the fedcourts CLI"
            )
    # Liveness: the scan really does find the provisioning steps, so a workflow
    # that stopped carrying credentials at all cannot pass this vacuously.
    assert [
        step
        for job in _load("run-evaluate.yml")["jobs"].values()
        for step in job.get("steps", []) or []
        if "AWS_SECRET_ACCESS_KEY" in (step.get("env") or {})
    ]


def test_the_predict_lane_never_stages_an_opinion() -> None:
    """The majority opinion is the outcome, so a predict cell must never be handed it.

    `provision-opinion` writes `record/opinion/`, and the whole guarantee that a
    predictor cannot read it is that the predict lane does not invoke the command
    — there is no flag to mis-set and no default to drift. That makes this pin
    the guard itself rather than a check on one: a step added here would hand
    every forward cell the decision it is forecasting, and nothing at runtime
    would refuse it.
    """
    # The liveness half: this lane really does provision, so a scan finding
    # nothing is a broken loader rather than a clean predict workflow.
    assert _provision_lines("run-predict.yml")
    for name in ("run-predict.yml", "run-backtest.yml"):
        blocks = _run_blocks(_load(name))
        assert blocks, f"{name} has no run blocks to scan"
        for run in blocks:
            for line in run.replace("\\\n", " ").splitlines():
                if line.lstrip().startswith("#"):
                    continue
                assert "provision-opinion" not in line, f"{name}: {line}"


def test_the_evaluate_cell_brackets_its_agent_with_the_committed_record_hide() -> None:
    """The judge's blinding is only as good as the tree beside the staging area.

    `hide-cell-record` takes the committed `predictions/`/`evaluations/` trees
    out of the working tree and `restore-cell-record` puts them back, and both
    ends of that bracket are pure step *order* — nothing at runtime notices a
    hide that moved before the staging step (which reads those predictions), a
    hide that never runs (the judge grades with every predictor name in view and
    the cell still validates), or a restore that landed after a consumer of the
    committed trees. `docs/process-version.md` treats what the harness takes off
    disk as part of the evaluator's information set, so dropping this step would
    silently restore the old one under a freshly blessed digest.
    """
    steps = _load("run-evaluate.yml")["jobs"]["evaluate"]["steps"]
    runs = [str(step.get("run") or "") for step in steps]

    def index(needle: str) -> int:
        found = [i for i, run in enumerate(runs) if needle in run]
        assert len(found) == 1, f"expected exactly one step running {needle!r}, found {found}"
        return found[0]

    stage = index("provision-blinded-predictions")
    hide = index("hide-cell-record")
    restore = index("restore-cell-record")
    # Every step that reads the committed trees after the agent stops: the two
    # captures write *into* `evaluations/`, and the last three read it.
    consumers = [
        index("record-usage"),
        index("record-retrieval"),
        index("unblind-evaluations"),
        index("stamp-cell"),
        index("validate data"),
    ]
    agents = [
        i for i, step in enumerate(steps) if str(step.get("id") or "").startswith("evaluate_")
    ]
    assert len(agents) == 3, "expected the three engine steps"

    assert stage < hide < min(agents), "the hide runs after the staging step, before every agent"
    assert max(agents) < restore < min(consumers), "the restore is the first post-agent step"
    # Unconditional, like the oracle fence beside it: a condition that evaluates
    # false re-admits the committed record with every check still green.
    assert "if" not in steps[hide]
    # The restore, by contrast, must run even behind a failed or timed-out
    # agent, whose cell is still recorded from the committed trees.
    assert steps[restore].get("if") == "${{ !cancelled() }}"
    assert "continue-on-error" not in steps[restore]


def test_the_predict_cell_brackets_its_agent_with_the_committed_record_hide() -> None:
    """A predictor forecasts from its own record, not from the other engines'.

    The committed `predictions/`/`evaluations/` trees carry every predictor's
    forecasts, the same case's earlier moments included, so a cell that reads
    one is no longer an independent forecaster. The predict cell takes them out
    of the tree with the evaluate cell's own bracket: the hide after
    provisioning (the last pre-agent reader of the committed trees), before
    every engine step, unconditionally; the restore as the first post-agent
    reader, even behind a failed agent.
    """
    steps = _load("run-predict.yml")["jobs"]["predict"]["steps"]
    runs = [str(step.get("run") or "") for step in steps]

    def index(needle: str) -> int:
        found = [i for i, run in enumerate(runs) if needle in run]
        assert len(found) == 1, f"expected exactly one step running {needle!r}, found {found}"
        return found[0]

    provision = next(i for i, s in enumerate(steps) if s.get("id") == "provision")
    materialize = index("materialize-event")
    hide = index("hide-cell-record")
    restore = index("restore-cell-record")
    consumers = [
        index("record-usage"),
        index("record-retrieval"),
        index("stamp-cell"),
        index("validate data"),
    ]
    agents = [i for i, step in enumerate(steps) if str(step.get("id") or "").startswith("predict_")]
    assert len(agents) == 3, "expected the three engine steps"

    assert max(provision, materialize) < hide < min(agents)
    assert max(agents) < restore < min(consumers), "the restore is the first post-agent reader"
    assert "if" not in steps[hide]
    assert steps[restore].get("if") == "${{ !cancelled() }}"
    assert "continue-on-error" not in steps[restore]


@pytest.mark.parametrize("name", ["run-predict.yml", "run-evaluate.yml"])
def test_the_hidden_trees_are_marked_skip_worktree_before_they_leave(name: str) -> None:
    """A deletion `git status` shows is one an agent restores.

    An agent may "tidy" a plain deletion back with a restore, so each
    cell marks every tracked path it removes skip-worktree first: the status
    stays clean, and `git restore .` / `git checkout -- .` / `git reset --hard`
    leave the paths alone. The mark must cover the oracle and both cell trees,
    and precede both removals in the same step.
    """
    (step,) = [
        s
        for job in _load(name)["jobs"].values()
        for s in job.get("steps", []) or []
        if "hide-cell-record" in str(s.get("run") or "")
    ]
    run = str(step["run"])
    mark = run.index("--skip-worktree")
    for pathspec in (
        "data/qp-topics",
        "':(glob)data/cases/*/*/events/*/predictions/**'",
        "':(glob)data/cases/*/*/events/*/evaluations/**'",
    ):
        assert run.index(pathspec) < mark, pathspec
    assert mark < run.index("rm -rf data/qp-topics") < run.index("hide-cell-record")


def test_the_forward_refusal_short_circuits_every_agent_step() -> None:
    """A refused forward cell runs no agent at all.

    Two outcomes refuse, and each sets `refused=true` on its own step: the
    provisioning gate's exit 3 (the record gate, the staleness bound, or the
    textual scan) and an unprovisioned record — no snapshot in the corpus, or a
    provisioning write that did not land complete, which the `record` step reads
    off disk. Every step that would spend tokens, hold a credential, or write a
    runner-local config for the agent — the MCP retrieval config, the engine
    installs and runs, and the event materialization — must carry *both*
    halves of the gate, or a refused cell produces a context-less prediction
    claiming a mode it never had.
    """
    wf = _load("run-predict.yml")
    steps = wf["jobs"]["predict"]["steps"]
    provision = next(s for s in steps if s.get("id") == "provision")
    assert provision.get("continue-on-error") is True
    assert "--max-snapshot-age-days" in provision["run"]  # the staleness bound is armed
    assert 'echo "refused=true"' in provision["run"]
    record = next(s for s in steps if s.get("id") == "record")
    assert record.get("continue-on-error") is True
    assert "assert-cell-record" in record["run"]
    assert 'echo "refused=true"' in record["run"]
    # The record check is itself gated on provisioning, and on that half only:
    # a cell the forward gate refused was never provisioned by design, so
    # re-asserting its record would report the refusal as an incomplete write.
    assert record.get("if") == "steps.provision.outputs.refused != 'true'"
    # The watchdog's arm step belongs here too: it guards the engine steps'
    # window, so a refused cell — which runs no engine — must not arm a killer
    # over the deterministic steps that follow. It is also the one member whose
    # gate is the refusal halves *alone*, because it brackets whichever engine
    # runs rather than one of them. Its disarm counterpart is deliberately
    # absent: that one is `always()`, because a cell that armed nothing must
    # still be safe to stand down.
    gated = [
        "Configure agent retrieval (MCP)",
        "Materialize the event definition for the ledger",
        "Predict with Claude Code",
        "Arm the engine watchdog",
        "Predict with Codex",
        "Install the pinned engine CLI",
        "Predict with Gemini",
    ]
    names = [s.get("name") for s in steps]
    for name in gated:
        step = next(s for s in steps if s.get("name") == name)
        for half in (
            "steps.provision.outputs.refused != 'true'",
            "steps.record.outputs.refused != 'true'",
        ):
            assert half in str(step.get("if")), (name, half)
    # The gate can only hold for steps that run after both refusal points.
    assert all(
        names.index(name) > names.index("Assert the provisioned record landed") for name in gated
    )
    # And the arm step's gate is *only* those halves: an engine clause there
    # would leave the other two engines' steps unbracketed.
    arm = next(s for s in steps if s.get("name") == "Arm the engine watchdog")
    assert str(arm["if"]) == (
        "steps.provision.outputs.refused != 'true' && steps.record.outputs.refused != 'true'"
    ), "the arm step is gated on one engine, so the other engines' steps run unguarded"


def test_the_predict_cell_records_retrieval_mode_from_its_context() -> None:
    # The retrieval log's mode comes from the provisioned record where one
    # exists, with the workflow literal as the fallback — one source of truth
    # for the mode, which is what matters wherever a provisioner writes
    # `replay` (a refused cell writes no context and never reaches this step).
    runs = _run_blocks(_load("run-predict.yml"))
    line = next(r for r in runs if "record-retrieval" in r)
    assert "--mode forward --mode-from-context" in line


def test_the_qp_labeler_transcript_is_captured_and_short_lived() -> None:
    """The transcript artifact contract: captured always, scanned first, 1-day.

    The labeler's turn-by-turn transcript is the only record of *how* a
    no-output run failed, and it embeds the QP text the agent read — so it must
    be uploaded on every path the action survives (a gate-refusing run is as
    diagnostic as a no-output one), only after the secret scan passed, and
    under the same shortest-offered retention the qp-texts extract argues for.
    """
    wf = _load("run-analytics.yml")
    steps = wf["jobs"]["qp-topic-label"]["steps"]
    label = next(s for s in steps if "claude-code-action" in str(s.get("uses") or ""))
    assert label.get("id") == "label", "the labeling step needs an id for its outputs"
    scan = next(s for s in steps if s.get("id") == "transcript_scan")
    # A tampered tree is a run that needs diagnosing, and the scanner is
    # installed out of the labeler's reach (asserted below), so the tree's
    # state must not gate the capture: the transcript survives the tampering
    # it is evidence of.
    assert "steps.pristine.outcome" not in scan["if"]
    pristine = next(s for s in steps if s.get("id") == "pristine")
    assert "assert the tree is pristine" in pristine["name"]
    # The assertion must record a real outcome even on a labeler failure: a run
    # that both failed and tampered has to say which, and a skipped step says
    # nothing.
    assert "!cancelled()" in pristine["if"]
    # What the assertion does gate is the *number*. The measure step runs this
    # checkout's `fedcourts qp-topics`, so a rigged tree must never reach it.
    # The step carries an `if:` of its own (the labels-not-the-verdict gate
    # pinned below), and a named `if:` carries no implicit `success()` — so
    # the assertion has to be named in that condition explicitly.
    measure = next(s for s in steps if s.get("id") == "measure")
    assert "steps.pristine.outcome == 'success'" in _norm(measure["if"]), (
        "the measure step's own condition must name the tree-pristine assertion"
    )
    assert steps.index(pristine) < steps.index(measure)
    assert scan.get("continue-on-error") is True  # withhold, never fail the labels result
    assert "scan-diff-for-secrets" in scan["run"]
    assert scan.get("timeout-minutes") == 5  # bounded inside the job's post-agent budget
    # The labeler held no key, only exchanged tokens the shape detectors catch.
    assert "ANTHROPIC_API_KEY" not in scan["run"] and "ANTHROPIC_API_KEY" not in str(scan["env"])
    # The transcript surface, not the generic one: an execution log's own tool
    # ids are high-entropy by format, so the --extra-file detector suite
    # convicts every real transcript and the artifact only ever publishes
    # empty. --transcript-file keeps containment + the credential shapes.
    assert "--transcript-file" in scan["run"]
    assert "--extra-file" not in scan["run"]
    # The action must run the pre-installed pinned CLI: its own installer
    # skips the package postinstall and the native binary goes missing.
    assert label["with"]["path_to_claude_code_executable"] == "${{ steps.claude-cli.outputs.path }}"
    # The pinned CLI comes from the engine-cli action every claude cell uses,
    # which runs the package's own installer (the postinstall --ignore-scripts
    # suppresses is what places the native binary); the one pin it reads is
    # held by tests/test_workflow_engine_pins.py.
    install = next(s for s in steps if s.get("id") == "claude-cli")
    assert install["uses"] == "./.github/actions/engine-cli"
    assert install["with"]["engine"] == "claude-code"
    # Ordered before the label step, or the output resolves empty and the
    # action silently falls back to its own broken installer.
    assert steps.index(install) < steps.index(label)
    # The secret-free property the step's comment claims.
    assert "secrets." not in str(install.get("env") or {})
    upload = next(s for s in steps if (s.get("with") or {}).get("name") == "qp-label-transcript")
    assert upload["with"]["path"] == "${{ steps.label.outputs.execution_file }}"
    assert upload["with"]["retention-days"] == 1
    assert "!cancelled()" in upload["if"]
    assert "steps.transcript_scan.outcome == 'success'" in upload["if"]


def test_the_qp_labeler_partial_output_survives_the_step_cap() -> None:
    """What the labeler wrote leaves the runner even when the step is killed.

    The action writes its execution log at exit, so a step killed at its cap
    leaves no transcript at all — and the labels file is then the only progress
    record there is, the one thing that separates a slow labeler from a stuck
    one. Both surfaces therefore report the line count on every outcome the
    runner survives and upload the file itself, and the count is arithmetic
    only: it lands in a public step summary with nothing scanned ahead of it.
    """
    for workflow, job in (
        ("run-analytics.yml", "qp-topic-label"),
        ("integration-test.yml", "qp-labeler-smoke"),
    ):
        steps = _load(workflow)["jobs"][job]["steps"]
        agent_at = next(
            i for i, s in enumerate(steps) if "claude-code-action" in str(s.get("uses") or "")
        )
        count = next(s for s in steps if s.get("id") == "label_lines")
        # First among the post-agent steps: everything below it can withhold —
        # a scanner build reaches the network, a scan can hit — and this one
        # needs nothing but the file system.
        assert steps.index(count) == agent_at + 1, f"{workflow}: the count must follow the agent"
        assert count["if"] == "${{ !cancelled() }}", (
            f"{workflow}: the count must survive the labeling step's failure"
        )
        # Counted the way `read_label_lines` reads the file — non-blank lines,
        # final newline or not — never `wc -l`, whose newline count drops a
        # complete last line written without one. On the paid lane the measure
        # step gates on this number, so the two must not disagree.
        assert "awk 'NF{n++} END{print n+0}'" in count["run"], (
            f"{workflow}: the count must match how the labels file is read"
        )
        assert "wc -l" not in count["run"], f"{workflow}: newline counting is the wrong count"
        assert "present=" in count["run"]
        assert "GITHUB_STEP_SUMMARY" in count["run"], f"{workflow}: the count must be durable"
        # A count, never the file: this summary is published unscanned.
        assert "cat " not in count["run"]
        # `wc` comes off PATH like every other tool a verdict rests on, and the
        # agent's subprocesses can prepend to it for every later step.
        assert count["env"]["PATH"].startswith("/usr/local/sbin:"), (
            f"{workflow}: the count must not resolve `awk` off an agent-writable PATH"
        )
        upload = next(s for s in steps if (s.get("with") or {}).get("name") == "qp-labels")
        assert upload["with"]["path"] == "${{ runner.temp }}/qp-io/qp-labels.jsonl"
        assert upload["with"]["retention-days"] == 1, f"{workflow}: the extract's own window"
        assert "!cancelled()" in upload["if"], (
            f"{workflow}: the runs worth uploading for are the ones that failed"
        )

    # The paid lane publishes it through the same isolated scanner the
    # transcript goes through: unlike the measure step's artifact, these bytes
    # face no validator, and they are uploaded before the one that would have
    # read them ran at all.
    lane = _load("run-analytics.yml")["jobs"]["qp-topic-label"]["steps"]
    scan = next(s for s in lane if s.get("id") == "labels_scan")
    assert scan.get("continue-on-error") is True  # withhold, never fail the run
    assert "steps.scanner_install.outcome == 'success'" in scan["if"]
    assert "steps.label_lines.outputs.present == 'true'" in scan["if"]
    assert '"$SCANNER" -E -s -P -m fedcourtsai.cli scan-diff-for-secrets' in scan["run"]
    assert scan["working-directory"].endswith("/.transcript-scanner")
    assert "ANTHROPIC_API_KEY" not in scan["run"] and "ANTHROPIC_API_KEY" not in str(scan["env"])
    # The generic surface, entropy heuristic included: a labels line is case
    # ids, docket numbers and vocabulary words, none high-entropy by format.
    assert "--extra-file" in scan["run"] and "--transcript-file" not in scan["run"]
    assert "unset PYTHONPATH" in scan["run"] and "unset LD_PRELOAD" in scan["run"]
    lane_upload = next(s for s in lane if (s.get("with") or {}).get("name") == "qp-labels")
    assert "steps.labels_scan.outcome == 'success'" in lane_upload["if"]
    measure = next(s for s in lane if s.get("id") == "measure")
    assert lane.index(lane_upload) < lane.index(measure), (
        "the capture is charged before the measure step, which may refuse"
    )
    # And the scanner is built whenever there is something to scan — the capped
    # run has no execution file and is exactly the run whose labels must travel.
    for step_id in ("scanner_clear",):
        gate = next(s for s in lane if s.get("id") == step_id)["if"]
        assert "steps.label_lines.outputs.present == 'true'" in gate

    # The smoke builds no scanner — running the workspace's Python after an
    # agent held a Write grant over that workspace is what the paid lane's
    # fresh checkout exists to avoid — so it runs the containment half with the
    # image's own grep, off a pinned PATH, for the exchanged tokens' shapes.
    smoke = _load("integration-test.yml")["jobs"]["qp-labeler-smoke"]["steps"]
    guard = next(s for s in smoke if s.get("id") == "labels_guard")
    assert guard["env"]["PATH"].startswith("/usr/local/sbin:")
    assert "grep -qE -e 'sk-ant-[A-Za-z0-9_-]{20,}|eyJ" in guard["run"]
    assert "ANTHROPIC_API_KEY" not in str(guard["env"]), "the smoke's labeler holds no key"
    # `grep` exits 2 when it cannot read the file, which a bare `if` reads as
    # "no match" and publishes on — the one class the paid lane withholds for.
    assert "|| status=$?" in guard["run"] and '"$status" -ne 1' in guard["run"], (
        "the containment check must withhold on grep's error exit, not only on a hit"
    )
    assert guard.get("continue-on-error") is True
    smoke_upload = next(s for s in smoke if (s.get("with") or {}).get("name") == "qp-labels")
    assert "steps.labels_guard.outcome == 'success'" in smoke_upload["if"]


def test_the_qp_labeling_run_publishes_on_its_count_not_on_the_agents_verdict() -> None:
    """A complete batch must publish even when the action fails the step late.

    `claude-code-action` fails a step *after the fact* when a successful result
    used more turns than `--max-turns` allows, so the complaint arrives with
    every label line already on disk. Riding the default `success()` there
    would cost such a run its measurement and its PR, so publication keys on
    the count step's number against the extract job's batch size instead — one
    label line per extract row, which is exactly what `qp-topics` refuses to
    publish without.

    Three things must hold alongside it. The labeling step's own exit stays its
    own, so a turn overrun still fails the job. A short file must still make
    the run **red**: it no longer reaches `qp-topics` to be refused there, and
    a skipped step is silent, so an explicit refusal step carries the redness
    a green-but-half-finished run would otherwise escape with. And the
    tree-pristine assertion is what stands between a rigged checkout and the
    command that measures out of it, so it is named in the measure step's own
    condition, which carries no implicit `success()`.

    The turn cap sits clear of the measured pace for the same reason — the two
    complete ceiling-sized batches at the finishing tier took 76 and 128 turns
    — so the bound the lane is designed around is the step's own 40-minute cap:
    the one the ceiling is derived from, and the one whose expiry still leaves
    the written rows on disk.
    """
    steps = _load("run-analytics.yml")["jobs"]["qp-topic-label"]["steps"]
    label = next(s for s in steps if s.get("id") == "label")
    turns = [
        line.split()[1]
        for line in str(label["with"]["claude_args"]).splitlines()
        if line.strip().startswith("--max-turns")
    ]
    assert len(turns) == 1 and int(turns[0]) >= 200, (
        f"the labeler's turn cap must sit clear of the measured 76-128 range: {turns}"
    )
    assert label.get("timeout-minutes") == 40, "the step cap is the bound the ceiling is sized to"
    # The action's verdict is still the job's verdict: a turn overrun is a red
    # run, and only its effect on the publish is decoupled.
    assert "continue-on-error" not in label, (
        "the labeling step's own exit stays untouched — the job must still fail"
    )

    # A short file is refused out loud, because the measure step it would have
    # died in is now skipped instead, and a skip is silent. The refusal must
    # not be `continue-on-error`, or the run it exists to redden stays green —
    # and nothing downstream may be gated on it, or it costs a complete batch
    # its PR on the very failure this test exists for.
    refusal = next(s for s in steps if s.get("name") == "Refuse a labels file short of the batch")
    refusal_gate = _norm(refusal["if"])
    assert "!cancelled()" in refusal_gate, refusal_gate
    short = "steps.label_lines.outputs.lines != needs.qp-topic-extract.outputs.batch-rows"
    assert short in refusal_gate, refusal_gate
    assert "continue-on-error" not in refusal, "the refusal must actually fail the job"
    assert "exit 1" in refusal["run"]
    assert "id" not in refusal, (
        "the refusal carries no id, so no later step can be gated on its outcome"
    )

    count = next(s for s in steps if s.get("id") == "label_lines")
    assert 'echo "lines=$lines" >> "$GITHUB_OUTPUT"' in count["run"], (
        "the publication gate reads the count, so the count must be an output"
    )

    measure = next(s for s in steps if s.get("id") == "measure")
    # The refusal is charged after the diagnostics and before the measure step,
    # so a run that publishes nothing is still fully readable.
    assert steps.index(count) < steps.index(refusal) < steps.index(measure)
    gate = _norm(measure["if"])
    # `!cancelled()`, never `always()`: a cancelled run publishes nothing.
    assert "!cancelled()" in gate and "always()" not in gate, gate
    assert "steps.pristine.outcome == 'success'" in gate, (
        "the measure step's condition must still refuse a tampered tree"
    )
    # The gate is the count against the extract job's batch size — a value
    # fixed before the agent started, never the extract file on this runner,
    # which sits inside the labeler's one granted directory.
    assert "steps.label_lines.outputs.lines != ''" in gate, gate
    equality = "steps.label_lines.outputs.lines == needs.qp-topic-extract.outputs.batch-rows"
    assert equality in gate, gate
    # And nothing in it reads the agent's own verdict, which is the whole point.
    assert "steps.label.outcome" not in gate and "steps.label.conclusion" not in gate, gate

    # The hand-off follows measure rather than the default gate: a named `if:`
    # carries no implicit `success()`, so every gate is spelled out, and the
    # publish job keys on the hand-off's outcome alone, past a failed job.
    stage = next(s for s in steps if s.get("id") == "stage_publish")
    upload = next(s for s in steps if s.get("id") == "publish_upload")
    assert steps.index(measure) < steps.index(stage) < steps.index(upload)
    # The labels cross only behind the measure step's success; the run's spend
    # record crosses on any outcome it was written on, so a refused or short
    # run still lands what it cost.
    # The side coder's stamping step stands where the measure step does on
    # its frame, so its success carries the codes file exactly as the measure
    # step's carries the labels.
    assert _norm(stage["if"]) == (
        "${{ !cancelled() && ((steps.measure.outcome == 'success' "
        "&& needs.qp-topic-resolve.outputs.replicate != 'true') "
        "|| steps.side_codes.outcome == 'success' || steps.spend.outcome == 'success') }}"
    )
    assert 'if [ "$MEASURED" = success ]; then' in stage["run"]
    # A replicate's measure step succeeds without writing labels, so its
    # success is not a published measurement.
    published = (
        "${{ ((steps.measure.outcome == 'success' "
        "&& needs.qp-topic-resolve.outputs.replicate != 'true') "
        "|| steps.side_codes.outcome == 'success') "
        "&& 'success' || 'unpublished' }}"
    )
    assert _norm(stage["env"]["MEASURED"]) == published
    assert "steps.stage_publish.outcome == 'success'" in _norm(upload["if"])
    assert '[ -L "$1" ]' in stage["run"], "the source side refuses a symlinked file"


def test_the_qp_publish_job_rechecks_the_hand_off_before_the_mint() -> None:
    """The publish job keys on the hand-off alone and re-holds what crossed."""
    wf = _load("run-analytics.yml")
    assert wf["jobs"]["qp-topic-label"]["outputs"]["publish"] == (
        "${{ steps.publish_upload.outcome }}"
    )
    publish_gate = _norm(wf["jobs"]["qp-topic-publish"]["if"])
    assert publish_gate.startswith(
        "${{ !cancelled() && needs.qp-topic-label.outputs.publish == 'success' && "
    ), publish_gate
    assert "needs.qp-topic-label.result" not in publish_gate, (
        "the publish job must not read the label job's verdict, which a turn overrun fails"
    )
    # The labels file crossed from the labeler's runner, so the publish job
    # holds it to the strict model again, on every ref, before the mint.
    publish_steps = wf["jobs"]["qp-topic-publish"]["steps"]
    names = [s.get("name") for s in publish_steps]
    revalidate = publish_steps[names.index("Re-validate the measured artifact")]
    assert "uv run fedcourts validate data/qp-topics" in revalidate["run"]
    # The measured block lands in a public PR body, so it is bounded and
    # scanned with every file of the hand-off, which holds the labels file and
    # its measured block, the run's spend record, or both — and nothing else.
    assert "-gt 65536" in revalidate["run"]
    assert 'for f in "${present[@]}"; do scan+=(--extra-file "$f"); done' in revalidate["run"]
    assert '"$dir/${LABELS_NAME}" "$dir/measured.txt" "$dir/spend.json"' in revalidate["run"]
    assert (
        '! -path "$dir/${LABELS_NAME}" ! -path "$dir/measured.txt"' in revalidate["run"]
        and '! -path "$dir/spend.json"' in revalidate["run"]
    )
    assert "the labels file crossed without its measured block" in revalidate["run"]
    # The spend record lands under the slot its own run id spells, which must
    # be this run's, before the strict model holds the record to that name.
    assert '[ "$run_id" != "$GITHUB_RUN_ID" ]' in revalidate["run"]
    assert "if" not in revalidate
    assert names.index("Re-validate the measured artifact") < names.index("Mint app token")


def test_the_qp_transcript_scanner_runs_from_an_install_the_labeler_never_saw() -> None:
    """The scan holds the engine key, so it must import no byte the agent wrote.

    `setup-python-env` installs this project editable, so a workspace `uv run`
    resolves `fedcourtsai` through the checkout and its gitignored venv — both
    written to freely by a labeler holding an unscoped Write grant, and the venv
    side is invisible to the tree-pristine assertion, which compares tracked
    files only. The scanner therefore comes from a second checkout taken after
    the agent finished and fetched from GitHub, with its own venv inside it.
    """
    steps = _load("run-analytics.yml")["jobs"]["qp-topic-label"]["steps"]
    label_at = steps.index(next(s for s in steps if s.get("id") == "label"))
    scan = next(s for s in steps if s.get("id") == "transcript_scan")
    scan_at = steps.index(scan)

    src = next(s for s in steps if s.get("id") == "scanner_src")
    assert "actions/checkout@" in src["uses"]
    assert src["with"]["path"] == ".transcript-scanner"
    # Resolved against the remote at this run's own commit — never out of the
    # workspace object store, which the agent rewrites as freely as the tree.
    assert src["with"]["ref"] == "${{ github.sha }}"
    assert src["with"]["persist-credentials"] is False
    # After the agent, or the tree it clones is a tree the agent outlived.
    assert label_at < steps.index(src) < scan_at

    # A `.git` planted at the path would be reused, hooks and all, rather than
    # replaced — so the path is cleared before the clone, and the clone is
    # gated on that having worked: a swallowed `rm` failure is the one case
    # that hands the checkout exactly the `.git` it must not reuse.
    clear = next(s for s in steps if s.get("id") == "scanner_clear")
    assert ".transcript-scanner" in clear["run"]
    assert label_at < steps.index(clear) < steps.index(src)
    assert "steps.scanner_clear.outcome == 'success'" in src["if"]
    # Global and system git config are executable (`core.hooksPath`,
    # `init.templateDir`) and fire during a checkout.
    assert src["env"]["GIT_CONFIG_NOSYSTEM"] == "1"
    assert "${{ runner.temp }}" in src["env"]["GIT_CONFIG_GLOBAL"]

    install = next(s for s in steps if s.get("id") == "scanner_install")
    # A package cache the labeler can write reaches the import path as surely
    # as a venv it can write, and so does the interpreter the venv is built on
    # — uv keeps both under the runner user's home by default.
    assert ".transcript-scanner" in install["env"]["UV_CACHE_DIR"]
    assert ".transcript-scanner" in install["env"]["UV_PYTHON_INSTALL_DIR"]
    assert "--managed-python" in install["run"]
    assert "sync --locked" in install["run"]
    assert "steps.scanner_src.outcome == 'success'" in install["if"]
    assert steps.index(src) < steps.index(install) < scan_at
    # `uv` sits where `setup-uv` put it — writable by the runner user without
    # sudo — so the path recorded before the agent ran is not enough on its own.
    assert install["env"]["UV_SHA256"] == "${{ steps.uv-bin.outputs.sha256 }}"
    assert "sha256sum --check" in install["run"]
    # `rm`, `git` and `sha256sum` all come off PATH, and `$GITHUB_PATH` prepends
    # ahead of everything — so the toolchain PATH is pinned to root-owned
    # directories, which puts those three behind the same sudo as the image.
    for step in (clear, src, install):
        assert step["env"]["PATH"].startswith("/usr/local/sbin:")
    # The scan must not run at all without the install: `$SCANNER` is a path
    # inside the workspace, and an ungated step would execute whatever is there.
    assert "steps.scanner_install.outcome == 'success'" in scan["if"]

    # `$GITHUB_ENV` and `$GITHUB_PATH` are appendable from any earlier step,
    # the labeling step's subprocesses included, and the runner applies those
    # writes to every step that follows — so a planted `PYTHONPATH` or
    # `LD_PRELOAD` reaches the one process holding the key regardless of what
    # is on the import path. Both the build and the scan strip them.
    for step in (install, scan):
        assert "unset PYTHONPATH" in step["run"]
        assert "unset LD_PRELOAD" in step["run"]

    # None of the three may fail the run: the artifact is the labels, and a
    # scanner that failed to build leaves the scan its existing fail-closed
    # path — no executable, so the transcript is withheld rather than published.
    for step in (clear, src, install):
        assert step.get("continue-on-error") is True

    # And the scan invokes that install by absolute path. A bare `uv run` here
    # is the whole bug: it resolves the project out of the labeler's workspace.
    # `-E -s` is the exhaustive form of the unset above over the PYTHON* family;
    # `-P` drops the implicit working-directory entry, which `-m` would
    # otherwise put *first* on `sys.path` — and a run step's default working
    # directory is the workspace the labeler wrote to. The working-directory
    # override is the same answer from the other side; neither alone is
    # load-bearing, and dropping either quietly re-opens the import path.
    assert "uv run" not in scan["run"]
    assert '"$SCANNER" -E -s -P -m fedcourtsai.cli scan-diff-for-secrets' in scan["run"]
    assert scan["env"]["SCANNER"].endswith(".transcript-scanner/.venv/bin/python")
    assert scan["working-directory"].endswith("/.transcript-scanner")
    assert "-E -s -P -m fedcourtsai.cli" in install["run"]


def test_the_qp_frame_count_crosses_as_a_value_and_the_sidecar_stays_behind() -> None:
    """The frame size travels between the two labeling jobs, the draw's shape does not.

    The extract job is the only one that can count the QP-bearing frame, and the
    docket pack needs that count to measure the labeled share of the frame rather
    than bound it (docs/qp-topic.md). It crosses as a **job output** — one
    integer — read out of the `.batch.json` sidecar inside the job that wrote it.
    The sidecar itself must not cross: it carries the Term x fee-class shape of
    the draw and which rows are the measurement, which is exactly what the
    labeling job is fenced off. Both halves are YAML-only, so nothing at runtime
    notices if the value becomes a file.
    """
    wf = _load("run-analytics.yml")
    extract = wf["jobs"]["qp-topic-extract"]
    label = wf["jobs"]["qp-topic-label"]

    assert extract["outputs"]["frame-rows"] == "${{ steps.extract.outputs.frame-rows }}"
    # The batch's own size crosses on the same terms and for a different
    # consumer: the labeling job's publication gate compares it against the
    # label lines the run left behind, and the denominator of that comparison
    # must be a number the labeler could not edit — the extract file itself
    # sits in the agent's one granted directory.
    assert extract["outputs"]["batch-rows"] == "${{ steps.extract.outputs.batch-rows }}"
    step = next(s for s in extract["steps"] if s.get("id") == "extract")
    # Read from the sidecar in the job that wrote it, and emitted as a bare
    # integer — the digit check is what keeps a malformed file out of the output.
    assert "qp-texts.batch.json" in step["run"]
    assert step["run"].count("*[!0-9]*)") == 2, "both counts need the digit guard"
    assert 'echo "frame-rows=$frame" >> "$GITHUB_OUTPUT"' in step["run"]
    assert 'echo "batch-rows=$rows" >> "$GITHUB_OUTPUT"' in step["run"]

    # One file crosses the job boundary on a topic frame, and it is the extract.
    # The side-coding frame adds its modes sidecar alone, as its own artifact,
    # which the labeling job downloads only after its agent step (below).
    uploads = [s for s in extract["steps"] if "upload-artifact" in str(s.get("uses") or "")]
    assert [u["with"]["path"] for u in uploads] == [
        "${{ runner.temp }}/qp-texts.json",
        "${{ runner.temp }}/alignment-modes.json",
    ], (
        "only the extract (and the side coder's modes sidecar) may leave the extract job: "
        "another upload is how the batch sidecar reaches the labeler"
    )
    assert _norm(uploads[1]["if"]) == (
        "${{ steps.extract.outputs.owed == 'true' && env.QP_FRAME == 'alignment-sides' }}"
    )
    assert [u["with"]["name"] for u in uploads] == ["qp-texts", "alignment-modes"]
    assert "batch.json" not in json.dumps(label), (
        "the labeling job must never name the batch sidecar: it is the draw's shape"
    )

    # The value reaches the deterministic measure step, by the declared output.
    measure = next(
        s for s in label["steps"] if s.get("uses") == "./.github/actions/qp-topic-measure"
    )
    assert measure["with"]["frame-rows"] == "${{ needs.qp-topic-extract.outputs.frame-rows }}"
    action = yaml.safe_load((ACTIONS / "qp-topic-measure" / "action.yml").read_text())
    # Optional, so the scenario's canned legs — which cut no frame — still run
    # the same composite, and an absent count leaves the cut on its bound.
    assert action["inputs"]["frame-rows"]["required"] is False
    assert action["inputs"]["frame-rows"]["default"] == ""
    run = next(s for s in action["runs"]["steps"] if s.get("id") == "measure")["run"]
    assert 'extra=(--frame-rows "$FRAME_ROWS")' in run
    assert '"${extra[@]+"${extra[@]}"}"' in run, (
        "an empty frame must expand to no argument, not to an empty one"
    )


def test_the_qp_measure_composite_is_shared_by_the_paid_run_and_the_scenario() -> None:
    """Production and the token-free scenario must invoke the same composite.

    The point of the `qp-topic` integration scenario is that it exercises the
    exact post-label steps the paid labeling run depends on — the no-output
    guard, the publication gate, the publish-and-validate path. That only
    holds while both surfaces call `qp-topic-measure` rather than one of them
    inlining a copy that can drift.
    """
    composite = "./.github/actions/qp-topic-measure"

    label_steps = _load("run-analytics.yml")["jobs"]["qp-topic-label"]["steps"]
    production = [s for s in label_steps if s.get("uses") == composite]
    assert len(production) == 1, "the labeling job must measure through the composite"

    # The paid job must consume the measured block through the composite's
    # declared output, never a path convention that a composite-internal
    # rename would silently break after the model spend. It reaches the PR
    # body through the hand-off, which copies it from that output.
    assert production[0].get("id") == "measure"
    stage = next(s for s in label_steps if s.get("id") == "stage_publish")
    assert _norm(stage["env"]["MEASURED_FILE"]) == (
        "${{ steps.measure.outputs.measured-file || steps.side_codes.outputs.measured-file }}"
    ), "the hand-off must read the measured block from the composite's output"
    assert '"$RUNNER_TEMP/qp-publish/measured.txt"' in stage["run"]
    publish_steps = _load("run-analytics.yml")["jobs"]["qp-topic-publish"]["steps"]
    pr_step = next(
        s
        for s in publish_steps
        if s.get("name") == ("Open or update the labels PR, and merge it once green")
    )
    assert pr_step["env"]["MEASURED_FILE"] == "${{ runner.temp }}/qp-publish/measured.txt", (
        "the PR body must read the measured block the hand-off carried"
    )
    # And no inlined copy of the measure invocation may reappear beside it
    # (`--labels` marks the command; the job's prose mentions the command name).
    label_runs = [str(s.get("run") or "") for s in label_steps]
    assert not any("--labels" in run for run in label_runs)

    scenario_steps = _load("integration-test.yml")["jobs"]["scenario"]["steps"]
    scenario = [s for s in scenario_steps if s.get("uses") == composite]
    assert len(scenario) == 3, "the scenario drives the composite's three paths"
    # Two failure paths (no output, gate refusal) must be tolerated so the
    # scenario can assert they failed; the faithful pass must not be, so a
    # publish regression fails the leg outright.
    tolerated = [s for s in scenario if s.get("continue-on-error") is True]
    assert len(tolerated) == 2
    untolerated = [s for s in scenario if s.get("continue-on-error") is not True]
    assert untolerated[0]["with"]["labeler"] == "canned/reference"


def test_the_staging_seed_accepts_the_only_list_shape_its_form_can_produce() -> None:
    """`dockets` is a `string` input, and GitHub renders those as a single-line
    field — so the per-line list the description asks for cannot be typed into
    the dispatch form at all, and a pasted one arrives space-joined. The step
    must therefore split on whitespace, not newlines alone; writing the value
    verbatim hands `corpus-seed-slice` one long "id" and the run dies at the
    grammar check having done nothing.
    """
    workflow = _load("staging-corpus-refresh.yml")
    dockets = workflow[True]["workflow_dispatch"]["inputs"]["dockets"]
    # If this ever becomes a multi-line input type, the split below stops being
    # load-bearing and this test should be revisited rather than deleted.
    assert dockets["type"] == "string"
    # The contract has to admit what the form can actually give.
    assert "spaces work" in dockets["description"]

    step = next(
        s
        for s in workflow["jobs"]["refresh"]["steps"]
        if str(s.get("name", "")).startswith("Seed the staging corpus slice")
    )
    run = str(step["run"])
    # The one pipeline that builds the docket file, comments excluded.
    (build,) = [
        line.strip()
        for line in run.splitlines()
        if "dockets_file" in line and not line.strip().startswith("#") and ">" in line
    ]
    assert r"tr -s ' \t\r' '\n'" in build, "split the docket list on whitespace"
    # `grep -v` exits 1 on an all-blank value, which pipefail would turn into a
    # step failure before the command's own emptiness refusal is reached.
    assert "grep -v" not in build
    assert "sed '/^$/d'" in build


# The retried steps, by the surface they live on. A step sources the shared
# script when it runs after a checkout into a workspace no agent has written
# to; every other one carries an inline copy instead — pinned identical below.
SOURCING_OPS_STEPS = (
    "Collect recent workflow runs",
    "Collect scheduled runs",
    "Collect issues wearing a stale fan-out label",
    "Escalate a failing data-validation verdict",
    "Escalate a failing AI watchlist check",
    "Escalate a discovery frontier that is behind",
    "Escalate an actor that stopped reaching a tool",
    "Warn when the month's web search spend passes its level",
    "Sweep the off-ledger spend records",
)
# `(workflow, job, step name)` for the record-keeping writes that source the
# script: each runs after its own job's checkout, in a workspace no agent has
# touched. Empty on the run surfaces — the fan-outs' own records go to the step
# summary, which needs no API call and so no retry — and kept as a table rather
# than deleted, because the next such write belongs here and the tests below
# already scan whatever it holds.
SOURCING_HANDOFF_STEPS: tuple[tuple[str, str, str], ...] = ()
# The composites, whose `uses: ./.github/actions/...` resolution already proves
# a workspace checkout put `scripts/` on disk. Empty because no composite makes
# a GitHub API call today, and kept as a table for the same reason
# `SOURCING_HANDOFF_STEPS` is: the next one belongs here, and the tests below
# already scan whatever it holds.
SOURCING_COMPOSITES: tuple[str, ...] = ()
# `(workflow, job, step name)` for each step that inlines its own copy.
INLINE_GH_RETRY_STEPS = (
    ("run-pull.yml", "pull", "Open the failure run-log issue"),
    ("run-pull.yml", "live", "Open the failure run-log issue"),
    ("run-seed.yml", "guard", "Escalate a cancelled or failed seed walk"),
    ("run-seed.yml", "guard", "Escalate a failing OCR sweep projection"),
)
# The find-or-create alarms, where an exhausted listing that reads as an empty
# result opens a second thread for the same broken day.
FIND_OR_CREATE_ALARM_STEPS = (
    ("run-pull.yml", "pull", "Open the failure run-log issue"),
    ("run-pull.yml", "live", "Open the failure run-log issue"),
)
# The writes that decide whether a queued round runs at all: retried, never
# tolerated. An exhausted retry must still fail its step. Empty for the same
# reason `SOURCING_HANDOFF_STEPS` is, and kept for the same reason.
FATAL_HANDOFF_STEPS: tuple[tuple[str, str, str], ...] = ()
# Any `gh` invocation, with the `gh_retry` prefix when it carries one — the
# assertion below is that every match has the prefix. `\b` anchors the prefix so
# a name merely *ending* in `gh_retry` cannot pass as the wrapper, and `\s+`
# absorbs the extra spacing a line continuation leaves once it is joined.
BARE_GH_CALL = re.compile(r"(?:\bgh_retry\s+)?\bgh\s+[a-z-]+")
# Not part of the API surface these steps latch, and safe to leave unwrapped:
# `gh` sub-commands that talk to no server.
LOCAL_GH_SUBCOMMANDS = frozenset({"help", "version"})


def _gh_retry_body(text: str) -> str:
    """Return the `gh_retry` definition inside `text`, dedented to column zero.

    `yaml.safe_load` already strips a block scalar's own indentation, so an
    inline copy arrives at column zero like the script's; the dedent is
    defensive, for a copy that ends up nested inside a shell block. It is the
    only normalization applied — everything else has to match byte for byte.
    """
    lines = text.splitlines()
    start = next(i for i, line in enumerate(lines) if line.strip() == "gh_retry() {")
    indent = " " * (len(lines[start]) - len(lines[start].lstrip()))
    # The closing brace at the definition's own indent ends it.
    end = next(i for i in range(start + 1, len(lines)) if lines[i] == f"{indent}}}")
    return textwrap.dedent("\n".join(lines[start : end + 1]))


def _named_step(workflow: str, job: str, name: str) -> dict[str, Any]:
    steps = _load(workflow)["jobs"][job]["steps"]
    (step,) = [s for s in steps if s.get("name") == name]
    assert isinstance(step, dict)
    return step


def _composite_run(name: str) -> str:
    action = yaml.safe_load((ACTIONS / name / "action.yml").read_text())
    (step,) = action["runs"]["steps"]
    return str(step["run"])


def _uncommented(run: str) -> list[str]:
    """The run block's code lines, with `\\`-continuations joined into one line.

    A call split across a continuation is one command, and scanning the raw
    lines would see `gh \\` and `issue list …` as two — neither of which
    matches, so an unwrapped call written that way would pass unnoticed.
    """
    joined = re.sub(r"\\\n\s*", " ", run)
    return [line for line in joined.splitlines() if not line.strip().startswith("#")]


def test_every_inline_gh_retry_copy_matches_the_shared_script() -> None:
    """The steps that cannot source `gh_retry` duplicate it; nothing else notices drift.

    `run-pull`'s failure alarms and `run-seed`'s guard exist precisely to fire
    when the run fell over early, so they cannot `source` a file the checkout
    may never have produced; the `rejected` jobs take no checkout at all,
    because one added to a job whose whole purpose is to close a stranded issue
    is one more way to strand it; and the back-test's report step runs in a
    workspace its own agent cells have had write access to, where sourcing a
    file would run agent-authored shell against the job's token. That leaves
    several hand-maintained copies of
    the retry, and a fix applied to the script alone — a longer timeout, a
    fourth attempt — would silently reach only some of the call sites. Compare
    them here so the divergence fails a test instead of being discovered during
    an outage.
    """
    canonical = _gh_retry_body(GH_RETRY_SCRIPT.read_text())
    # A body that lost its bounds would still "match" every identical copy,
    # so pin the shape the script's header promises as well.
    assert 'timeout "${GH_RETRY_TIMEOUT:-30}"' in canonical
    assert "for attempt in 1 2 3" in canonical
    assert "sleep $((attempt * 5))" in canonical
    # Both annotations go to stderr: on stdout they would be captured into the
    # `num=$(gh_retry …)` command substitutions rather than reaching the log.
    assert canonical.count(">&2") == 2

    for workflow, job, name in INLINE_GH_RETRY_STEPS:
        run = str(_named_step(workflow, job, name)["run"])
        assert _gh_retry_body(run) == canonical, (
            f"{workflow}:{job}:{name} has drifted from scripts/gh_retry.sh"
        )
        # And the copy must say it is one, so the next editor knows to keep it
        # in step rather than "improving" it locally.
        assert "Inline copy of scripts/gh_retry.sh" in run


def test_run_seeds_early_validator_duplicates_every_late_refusal_verbatim() -> None:
    """`Validate dispatch inputs` is a fail-fast copy, not a second opinion.

    run-seed refuses a malformed dispatch twice: once up front, ahead of the
    corpus pull, so a typo costs seconds rather than a walk window on the shared
    corpus-write lock, and again inside the step that acts on the input, which is
    the check of record because a step has to be safe on whatever reaches it.
    The pair only earns that arrangement while it is one refusal in two places —
    the same grammar, the same splitting, the same `::error::` text. Let one copy
    drift and the same mistake reports differently depending on where it was
    caught, which is worse than having caught it once.
    """
    steps = _load("run-seed.yml")["jobs"]["seed"]["steps"]
    (early,) = [s for s in steps if s.get("name") == "Validate dispatch inputs"]
    early_errors = _error_lines(str(early["run"]))
    assert early_errors, "the up-front validator refuses nothing"
    # Every refusal a dispatch-only step can print must be printable up front in
    # exactly the same words. The step's own guards differ — its `if:` already
    # narrows the mode, so a late copy needs no mode conjunct the early one does
    # — but the text a maintainer reads may not.
    #
    # The list is curated rather than derived from "every step that can print an
    # `::error::`", because one other kind of annotation in this lane is
    # correctly absent from the up-front copy and would make a derived list
    # fail: a refusal the early validator does not duplicate because the input
    # is parsed where it is consumed (the `refresh_terms` Term grammar). The
    # walk lane refuses exactly one dispatch input at a distance; the
    # maintenance passes share the idiom on run-repair, pinned by the sibling
    # below.
    for owner in ("Re-serve the named dockets",):
        late_errors = _error_lines(str(_named_step("run-seed.yml", "seed", owner)["run"]))
        assert late_errors, f"{owner}: refuses nothing, so the pairing is vacuous"
        drifted = late_errors - early_errors
        assert not drifted, (
            f"{owner}: refusal text absent from `Validate dispatch inputs` — "
            f"the two copies must stay word-for-word identical: {sorted(drifted)}"
        )


# Every run-repair step that acts on the selector, and the job it lives in. The
# list is curated rather than derived for the reason the run-seed pairing above
# states: a derived list would also sweep in run-time failures that are not
# input refusals (the questions-presented backfill's convergence check). A new
# pass that refuses a selector field belongs here; nothing enforces that but
# this comment.
#
# A step may fail at run time as well as refuse its input — the OCR recovery
# verifies its own write — so each entry carries the substrings of its
# **run-time** failures, which have no up-front copy by construction: nothing in
# a credential-free validation job can know whether a content-store write
# landed. They are named rather than pattern-matched, and each is asserted to
# actually appear, so the exemption cannot outlive the check it exempts.
REPAIR_PASS_STEPS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("repair", "Re-derive the distribution counts", ()),
    ("repair", "Converge stored docket markings", ()),
    ("repair", "Backfill the dated response signals", ()),
    ("repair", "Backfill the interim arrival stamps", ()),
    ("repair", "Remove ungranted merits phantoms", ()),
    ("repair", "Converge disposition labels", ()),
    ("repair", "Record the lost outcomes", ()),
    ("repair", "Back-fill the committed event definitions", ()),
    ("repair", "Clear the decision-below fill stamps", ()),
    ("regrade", "Re-grade named cells", ()),
    ("regrade", "Remove named refused attempts", ()),
    ("handoff-projection", "Write the application back-fill projection", ()),
    ("handoff-projection", "Write the OCR worklist", ()),
    ("handoff-projection", "Write the re-cut worklist", ()),
    ("handoff-projection", "Write the document back-fill worklist", ()),
    ("handoff-parse", "Read the vote records", ()),
    ("handoff-parse", "Walk the application back-fill", ()),
    ("votes", "Stamp the planned vote records", ()),
    ("applications", "Land the planned applications", ()),
    ("decision-record", "Fill the decision record", ()),
    (
        "opinion-record",
        "Insert the planned opinion record",
        ("backfill-opinion-record exited",),
    ),
    (
        "documents",
        "Write the recovered filings",
        ("ocr-recover-petitions wrote nothing", "apply did not converge"),
    ),
    (
        "documents-dry-run",
        "Read the re-cut plan against the stored filings",
        ("recut-documents read nothing",),
    ),
    (
        "documents",
        "Write the re-cut filings",
        ("recut-documents wrote nothing", "apply did not converge"),
    ),
    (
        "documents",
        "Write the back-filled documents",
        ("backfill-documents wrote nothing", "apply did not converge"),
    ),
)


def test_run_repairs_selector_gate_duplicates_every_pass_refusal_verbatim() -> None:
    """The selector gate's pass table is a fail-fast copy, not a second opinion.

    run-repair refuses a malformed dispatch twice: once in a credential-free
    job every writer job depends on, which runs the pass table in
    `src/fedcourtsai/repair_passes.py`, so a typo is refused before an App
    token is minted or the corpus-write lock is taken, and again inside the
    pass that acts on the field, which is the check of record because a step
    has to be safe on whatever reaches it. The pair only earns that arrangement
    while it is one refusal in two places — the same grammar, the same
    splitting, the same `::error::` text. Let one copy drift and the same
    mistake reports differently depending on where it was caught, which is
    worse than having caught it once. The table holds each refusal in the
    step's own shell words, placeholders included, so the texts compare
    directly.

    A step's **run-time** failures are held apart (`REPAIR_PASS_STEPS`): they
    report what a write did, which the up-front gate cannot know and must not
    claim to.
    """
    early_errors = {f'echo "::error::{text}"' for text in repair_passes.REFUSALS}
    for job, owner, runtime in REPAIR_PASS_STEPS:
        late_errors = _error_lines(str(_named_step("run-repair.yml", job, owner)["run"]))
        assert late_errors, f"{owner}: refuses nothing, so the pairing is vacuous"
        for marker in runtime:
            matched = {line for line in late_errors if marker in line}
            assert matched, (
                f"{owner}: no `::error::` line contains {marker!r} — the run-time "
                "failure this entry exempts is gone, so the exemption is stale"
            )
            late_errors -= matched
        assert late_errors, (
            f"{owner}: every refusal it emits is exempted as a run-time failure, "
            "so the pairing covers nothing"
        )
        drifted = late_errors - early_errors
        assert not drifted, (
            f"{owner}: refusal text absent from the selector gate's pass table "
            f"(`repair_passes.REFUSALS`) — the two copies must stay word-for-word "
            f"identical: {sorted(drifted)}"
        )


def test_every_input_gated_step_on_a_scheduled_workflow_is_fail_closed() -> None:
    """An input comparison in a scheduled workflow must be false on a schedule.

    On a schedule the `inputs` context is empty, so `inputs.<mode> != 'none'`
    compares null against a string and evaluates TRUE — a dispatch-only writer
    step gated on the mode alone would fire on every scheduled window, which is
    precisely what these gates exist to prevent. Two shapes are safe on their
    own and are what this admits: a `github.event_name == 'workflow_dispatch'`
    conjunct, which no schedule satisfies, and a comparison against `''`, which
    a schedule's null equals under the same coercion that makes `!= 'none'`
    dangerous. Everything else is refused.
    """
    checked = 0
    for path in sorted(WORKFLOWS.glob("*.y*ml")):
        wf = _load(path.name)
        triggers = wf.get("on") or wf.get(True) or {}
        if "schedule" not in triggers:
            continue
        for job in wf["jobs"].values():
            for step in job.get("steps", []):
                condition = str(step.get("if", ""))
                if "inputs." not in condition:
                    continue
                checked += 1
                fail_closed = (
                    "github.event_name == 'workflow_dispatch'" in condition or "!= ''" in condition
                )
                assert fail_closed, (
                    f"{path.name}: step {step.get('name')!r} gates on an input "
                    "with neither a `github.event_name == 'workflow_dispatch'` "
                    "conjunct nor a comparison against '' — on a schedule the "
                    "empty inputs context can make that comparison TRUE, so the "
                    "step would run on every window"
                )
    assert checked, "no scheduled workflow gates a step on an input; the invariant is vacuous"


def test_every_run_repair_pass_gates_on_an_equality_against_a_declared_pass() -> None:
    """run-repair's pass gates name their pass affirmatively, never by `!=`.

    An affirmative gate — an equality, or an allow-list membership test — is
    false under an empty `inputs` context, so it stays fail-closed if this
    workflow ever grows a trigger that carries no inputs; an inequality is TRUE
    there. That hazard is the scheduled-workflow check's above, headed off here
    by shape rather than by a conjunct that would be tautological on a
    dispatch-only workflow. Pinning each gated value against the declared choice
    options also catches the quieter failure: a gate naming a value the selector
    cannot produce never fires at all, and a dispatch of it looks exactly like a
    converged no-op.

    Job-level `if:` is checked with the steps, and for a second reason: the
    corpus job's gate is what grants a pass the read-write role, `id-token:
    write` and the App token. A deny-list there would hand every future selector
    value the full writer credential set by default.
    """
    wf = _load("run-repair.yml")
    # YAML parses a bare `on:` key to the boolean True, so both spellings are
    # tried before indexing.
    triggers = wf.get("on") or wf.get(True) or {}
    options = set(triggers["workflow_dispatch"]["inputs"]["repair"]["options"])
    gated = 0
    for job in wf["jobs"].values():
        for gate in (job,) if "if" in job else ():
            condition = own_condition(gate)
            if "inputs.repair" not in condition:
                continue
            gated += 1
            assert "inputs.repair !=" not in condition, (
                "a run-repair job gates on `inputs.repair !=` — an inequality is "
                "TRUE under an empty inputs context, and on the corpus job it "
                "would also grant the writer credentials to every pass added "
                "later by default; name the passes affirmatively instead"
            )
            # A job gated to one mode as well names that mode in quotes too;
            # it is not a pass, so it is set aside before the pass check.
            selector = re.sub(r"inputs\.repair_mode [!=]= '[a-z-]+'", "", condition)
            named = set(re.findall(r"[\"']([a-z][a-z-]+)[\"']", selector))
            assert named, "a run-repair job gates on inputs.repair without naming a pass"
            unknown = named - options
            assert not unknown, (
                f"a run-repair job gate names {sorted(unknown)}, which the "
                "`repair` choice cannot produce — the job can never run"
            )
        for step in job.get("steps", []):
            condition = str(step.get("if", ""))
            if "inputs.repair " not in condition:
                continue
            gated += 1
            assert "!= 'none'" not in condition or "inputs.repair !=" not in condition, (
                f"{step.get('name')!r}: gated on `inputs.repair != 'none'` — an "
                "inequality is TRUE under an empty inputs context; name the pass "
                "with `==` instead"
            )
            named = set(re.findall(r"inputs\.repair == '([a-z-]+)'", condition))
            assert named, f"{step.get('name')!r}: gates on inputs.repair without naming a pass"
            unknown = named - options
            assert not unknown, (
                f"{step.get('name')!r}: names {sorted(unknown)}, which the "
                f"`repair` choice cannot produce — the step can never run"
            )
    assert gated, "run-repair carries no selector-gated step; the invariant is vacuous"


# GitHub's documented maximum is 10 `workflow_dispatch` inputs per workflow, and
# the "Run workflow" form is where it bites: inputs past the limit are simply
# unreachable through the UI a maintainer dispatches from. A workflow can still
# be *authored* past it, so nothing but this check stops per-pass inputs from
# accumulating back over the cap one PR at a time.
GITHUB_MAX_DISPATCH_INPUTS = 10


def test_no_workflow_declares_more_dispatch_inputs_than_the_ui_can_render() -> None:
    """Every workflow stays within GitHub's 10-input dispatch cap.

    Past the cap the extra inputs exist in the file and are reachable by API,
    but the "Run workflow" form silently stops rendering them — so a maintainer
    dispatching through the UI cannot set them, and a pass documented as
    dispatch-gated becomes undispatchable without anyone being told. Counted per
    workflow rather than pinned per name so a new workflow inherits the check.
    """
    checked = 0
    for path in sorted(WORKFLOWS.glob("*.y*ml")):
        triggers = _load(path.name).get("on") or _load(path.name).get(True) or {}
        dispatch = triggers.get("workflow_dispatch") or {}
        inputs = (dispatch or {}).get("inputs") or {}
        if not inputs:
            continue
        checked += 1
        assert len(inputs) <= GITHUB_MAX_DISPATCH_INPUTS, (
            f"{path.name}: declares {len(inputs)} workflow_dispatch inputs, past "
            f"GitHub's documented maximum of {GITHUB_MAX_DISPATCH_INPUTS} — the "
            "Run workflow form stops rendering the rest, so they cannot be set "
            "from the UI at all. Consolidate them behind a generic selector "
            "rather than adding one input per pass."
        )
    assert checked, "no workflow declares dispatch inputs; the invariant is vacuous"


def _error_lines(run: str) -> set[str]:
    """Every ``::error::`` annotation a block can emit, indentation stripped.

    Compared as a set rather than in order, because the up-front copy carries
    every step's refusals in one script while each step carries only its own.
    """
    return {line.strip() for line in run.splitlines() if "::error::" in line}


def test_the_python_seams_bounds_match_the_shared_script() -> None:
    """The Python-side `gh` seams hold the same three numbers as the script.

    Two Python seams bound their calls themselves, because the commands they
    back are invoked from Python rather than wrapped in shell:
    `agent_feedback.py`'s default runner, whose constants this test compares to
    the script directly, and `authz.py`'s default permission lookup, whose
    constants `test_authz.py` pins equal to `agent_feedback.py`'s — so the pin
    to the script is transitive, and deleting either link breaks the chain.
    The constants say they are kept identical to the script's, which is only
    true while something compares them — the same reason the inline copies
    above are pinned. A longer timeout or a fourth attempt applied on one side
    alone would otherwise leave the surfaces silently disagreeing about how
    long a degraded API is tolerated.
    """
    canonical = _gh_retry_body(GH_RETRY_SCRIPT.read_text())
    assert f'timeout "${{GH_RETRY_TIMEOUT:-{_GH_TIMEOUT_SECONDS}}}"' in canonical
    assert f"for attempt in {' '.join(str(n) for n in range(1, _GH_ATTEMPTS + 1))}" in canonical
    assert f"sleep $((attempt * {_GH_BACKOFF_SECONDS}))" in canonical


def test_the_agent_free_post_checkout_steps_source_the_shared_script() -> None:
    """Where sourcing is safe, the step uses the file, not another private copy.

    One spelling everywhere, and an absolute one: a relative `source` would
    also work today but would silently depend on the step's working directory
    staying the workspace.
    """
    source_line = 'source "${GITHUB_WORKSPACE}/scripts/gh_retry.sh"'
    ops_steps = _load("run-ops.yml")["jobs"]["ops"]["steps"]
    by_name = {s.get("name"): s for s in ops_steps}
    for name in SOURCING_OPS_STEPS:
        run = str(by_name[name]["run"])
        assert source_line in run, f"run-ops step {name!r} must source the retry"
        assert "gh_retry() {" not in run, f"run-ops step {name!r} must not re-define it"

    for site in SOURCING_HANDOFF_STEPS:
        run = str(_named_step(*site)["run"])
        assert source_line in run, f"{site} must source the retry"
        assert "gh_retry() {" not in run, f"{site} must not re-define it"

    # A composite is reached through `uses: ./.github/actions/...`, and a
    # local action ref resolves relative to the workspace — so the action
    # running at all already proves a default-path checkout put `scripts/`
    # there. That is the same assumption, not an extra one.
    for name in SOURCING_COMPOSITES:
        composite = _composite_run(name)
        assert source_line in composite, f"{name} must source the retry"
        assert "gh_retry() {" not in composite, f"{name} must not re-define it"


def test_no_retried_step_makes_an_unretried_github_api_call() -> None:
    """Every `gh` call in these steps goes through the wrapper.

    Scoped to the run surfaces' record-keeping and handoff writes rather than
    the whole repository: elsewhere — ci.yml's label read, the collect jobs'
    own PR plumbing — a bare `gh` call is fine, and a repo-wide ban would be a
    rule nobody could keep. Here it is the whole point.
    """
    ops_steps = _load("run-ops.yml")["jobs"]["ops"]["steps"]
    by_name = {s.get("name"): s for s in ops_steps}
    blocks = [str(by_name[name]["run"]) for name in SOURCING_OPS_STEPS]
    # `FATAL_HANDOFF_STEPS` is a cross-cut of the other two rather than a third
    # set, so the union is de-duplicated — included anyway, so that a fatal site
    # added there and nowhere else is still scanned.
    sites = list(
        dict.fromkeys(INLINE_GH_RETRY_STEPS + SOURCING_HANDOFF_STEPS + FATAL_HANDOFF_STEPS)
    )
    blocks += [str(_named_step(*site)["run"]) for site in sites]
    blocks += [_composite_run(name) for name in SOURCING_COMPOSITES]

    for block in blocks:
        for line in _uncommented(block):
            for call in BARE_GH_CALL.findall(line):
                if call.split()[-1] in LOCAL_GH_SUBCOMMANDS:
                    continue
                assert call.startswith("gh_retry"), f"unretried GitHub API call: {line.strip()}"


def test_the_handoff_writes_stay_fatal_on_exhaustion() -> None:
    """A retry absorbs a blip; it must never turn a real outage into a pass.

    A write on `FATAL_HANDOFF_STEPS` *is* the work — the record that keeps a
    finished or declined round from reading as a stalled fan-out — so none of
    them may tolerate an exhausted retry: no `continue-on-error` on the step, and
    no `|| true` swallowing the non-zero return the wrapper exists to deliver at
    the end of three attempts. The set is empty while every such record is a step
    summary, which no API call can lose; the assertion stands ready for the next
    one rather than being a rule someone has to remember to reinstate.

    The other half of the invariant is an absence, and it is the load-bearing
    half. No stage may hand work to another by filing a labelled issue:
    run-predict and run-evaluate each derive their own backlog from committed
    state on their own schedule, and nothing keys on `issues: labeled` to receive
    such a handoff anyway (`tests/test_workflow_auth_gate.py` sweeps the trigger
    side). The coupling would come back as a step that *applies* a fan-out label,
    so that is what is asserted absent across every workflow — a mention is fine,
    since run-ops reads those labels to report on them; applying one is the
    coupling. A lost round is then impossible rather than merely fatal.
    """
    for site in FATAL_HANDOFF_STEPS:
        step = _named_step(*site)
        assert "continue-on-error" not in step, f"{site} must fail its job on exhaustion"
        for line in _uncommented(str(step["run"])):
            if "gh_retry gh" in line:
                assert "||" not in line, f"{site} swallows an exhausted retry: {line.strip()}"

    fan_out_labels = ("run:predict", "run:evaluate", "run:pull", "run:backtest")
    # `gh` spells label application four ways; each is a write that would restore
    # a stage-to-stage handoff, and a mention on any other line is a read.
    applying = ("--label", "--add-label", "label create", "labels:")
    for path in sorted(WORKFLOWS.glob("*.yml")):
        for line in _uncommented(path.read_text()):
            if not any(label in line for label in fan_out_labels):
                continue
            assert not any(verb in line for verb in applying), (
                f"{path.name} applies a fan-out label: {line.strip()} — nothing triggers "
                "on a label, and each stage derives its own backlog from committed state"
            )


def test_the_list_of_retried_ops_steps_is_complete() -> None:
    """The scope above is a name list, so a *fifth* `gh`-calling step is the hole.

    Adding one to `run-ops` with an unwrapped `gh issue create` in it would pass
    every assertion above simply by not being listed. Invert the question — any
    step in that workflow that talks to `gh` at all must be on the list — so the
    enumeration cannot silently fall behind the workflow. Scoped to the whole
    file rather than the `ops` job, because a second job is exactly the shape a
    new reporting surface takes here, and one scanned job would leave it out.
    """
    calling = {
        str(step.get("name"))
        for job in _load("run-ops.yml")["jobs"].values()
        for step in job.get("steps", [])
        if any(BARE_GH_CALL.search(line) for line in _uncommented(str(step.get("run") or "")))
    }
    assert calling == set(SOURCING_OPS_STEPS)


def test_the_retried_listings_are_captured_before_they_are_filtered() -> None:
    """A retried listing is assigned to a variable, not piped into `jq`.

    Each of these lookups feeds a find-or-create: an empty result reads as "no
    issue yet", which opens a duplicate thread for the same broken day.
    `pipefail` is what keeps a failed listing from reaching that branch, and it
    is a lot of weight for one shell option to carry, so the shape is pinned
    instead: the retried listing lands in a variable, making an exhausted retry
    the assignment's own failure.
    """
    blocks = [str(_named_step(*site)["run"]) for site in FIND_OR_CREATE_ALARM_STEPS]
    for block in blocks:
        assert "listing=$(gh_retry gh issue list" in block
        assert '<<<"$listing"' in block
        # No survivor of the old shape: a `gh` call feeding a pipe directly.
        assert not [
            line for line in _uncommented(block) if "gh_retry gh issue list" in line and "|" in line
        ]


# The latched alarms that close themselves on a green check, with the title
# each one files its issue under.
SELF_CLEARING_ALARM_STEPS = (
    ("run-seed.yml", "guard", "Escalate a cancelled or failed seed walk", "Seed walk failing"),
    (
        "run-seed.yml",
        "guard",
        "Escalate a failing OCR sweep projection",
        "OCR sweep failing",
    ),
    (
        "run-ops.yml",
        "ops",
        "Escalate a failing data-validation verdict",
        "Data validation failing",
    ),
    (
        "run-ops.yml",
        "ops",
        "Escalate a discovery frontier that is behind",
        "Discovery frontier behind",
    ),
    (
        "run-ops.yml",
        "ops",
        "Escalate an actor that stopped reaching a tool",
        "Tool reach: an actor stopped reaching a tool",
    ),
)


def test_a_self_clearing_alarm_closes_only_the_issue_it_filed() -> None:
    """A green check closes the alarm's own issue, never another one under its label.

    Both steps close the issue their lookup finds once the check is green
    again. A lookup keyed on the label alone closes any open issue that carries
    it, a hand-filed one included, with nothing to say the work it tracked was
    not done. So the lookup must select on the exact title the step files under
    and on the workflow bot as author, and the label-only shape must not
    return.
    """
    for workflow, job, name, title in SELF_CLEARING_ALARM_STEPS:
        run = str(_named_step(workflow, job, name)["run"])
        code = "\n".join(_uncommented(run))
        assert f'--title "{title}"' in code, f"{workflow}:{name} no longer files {title!r}"
        assert f'select(.title == "{title}"' in code, (
            f"{workflow}:{name} must match its own title before closing"
        )
        assert '.user.login == "github-actions[bot]"' in code, (
            f"{workflow}:{name} must match the workflow bot as author before closing"
        )
        # The retried listing is captured before jq filters it, so an exhausted
        # retry fails the assignment instead of reading as "no issue".
        assert 'listing=$(gh_retry gh api "repos/${REPO}/issues?labels=' in code
        assert '<<<"$listing")' in code
        assert "--json number --jq '.[0].number'" not in code


# The codex invocation surface, described in several places that certify each
# other only while they agree: the codex-action steps of the two cell
# workflows (the action pin and its `codex-version` / `codex-args` /
# `permission-profile` inputs), every codex-action step of the integration
# suite — the `engine-actions-smoke` probe, whose entire claim is that the
# cells' input block is still *accepted*, and each repro-family leg, whose
# claim is that a defect reproduces under the cells' invocation; both are
# worth nothing if the block they send is not the cells' — the permission
# profile `fedcourtsai.mcp` emits into the
# `$CODEX_HOME/config.toml` those steps select by name, the npm pins of the
# same CLI in run-backtest and the engine smoke, and
# `CodexRunner.build_command`'s argv. Each carries a "keep in lockstep" comment
# and nothing else held them together: a member that drifts runs codex under
# sandbox or web-search semantics nothing else uses — a strictly smaller (or
# larger) information set than the engines it is scored against — and the cell
# still runs, still validates, and stays green.
CODEX_ACTION_CELL_WORKFLOWS = ("run-predict.yml", "run-evaluate.yml")
CODEX_ACTION_SMOKE_WORKFLOW = "integration-test.yml"
CODEX_NPM_PIN_WORKFLOWS = ("run-backtest.yml", "integration-test.yml")
# The inputs that make the invocation what it is. The prompt and the model may
# differ on an integration leg (the boot probe sends a one-word prompt against
# a resolved default, a repro leg its own record's cell); everything that
# decides how codex runs does not. `safety-strategy` is `unprivileged-user` and
# `codex-user` names the account it runs as — the two together are the fix for
# the runner-wedge, so a real member that regained `drop-sudo` (or dropped the
# account) would reintroduce the mutation this pin exists to keep out.
CODEX_LOCKSTEP_INPUTS = (
    "codex-version",
    "codex-args",
    "permission-profile",
    "safety-strategy",
    "codex-user",
    "effort",
    "allow-bot-users",
)

# The codex invocations held OUT of the lockstep equality below, keyed on
# (workflow, step id) so an exemption cannot travel to another file. Every
# invocation that runs a turn (both cell steps and the integration suite's
# `repro_codex` and `actions_smoke_codex` legs) is held to the cells'
# `unprivileged-user` + `codexcell` block. The one exemption runs no turn: the
# engine-smoke cascade's prompt-less sign-in, which starts the action's proxy
# for a cell the runner seam launches and so has no invocation to hold; its
# own inputs are pinned whole by the bare-CLI sign-in test.
CODEX_LOCKSTEP_EXEMPT_STEPS: frozenset[tuple[str, str]] = frozenset(
    {("integration-test.yml", "cascade-codex-sign-in")}
)

# The action path and the bare-CLI path express ONE network posture in two
# dialects, so they cannot be compared for equality.
#
# The constraint: codex-action selects a permission profile — a table in the
# trusted `$CODEX_HOME/config.toml` — and refuses a `sandbox_workspace_write`
# or `sandbox_mode` override in `codex-args` alongside it, so the action-side
# posture is *declarative* and lives in the emitted config file. `CodexRunner`
# drives `codex exec` directly with no action in front of it and no
# `permission-profile` concept to pass; its posture is *imperative*, the legacy
# sandbox flags the CLI still accepts. Neither dialect can be spelled on the
# other surface.
#
# So the two are held together by this mapping instead: each action-side
# profile setting against the runner argv fragment that expresses the same
# grant. It is asserted in BOTH directions — every profile setting must have
# its runner fragment, and every sandbox/network fragment in the runner argv
# must be a setting the profile declares — so neither surface can gain or lose
# a grant the other does not have.
#
# This table is now the only place the runner's sandbox mode is pinned (the
# action's `sandbox:` input it used to be compared against is gone), so editing
# it is a change to what a codex cell may reach, not a test fix. Bring it to
# security review, and dispatch the engine smokes named in docs/testing.md.
CODEX_POSTURE_PARITY: dict[str, tuple[str, ...]] = {
    # `extends = ":workspace"` inherits the built-in workspace filesystem
    # policy, which is what `--sandbox workspace-write` selects on the CLI.
    "extends=:workspace": ("--sandbox", "workspace-write"),
    # `[...network] enabled = true` compiles to an unrestricted network policy
    # for sandboxed commands — the same grant the legacy override makes.
    "network.enabled=true": ("-c", "sandbox_workspace_write.network_access=true"),
}
# The runner argv tokens that decide sandbox or network posture. Anything here
# that the mapping above does not account for is drift the mapping would miss.
CODEX_RUNNER_POSTURE_TOKENS = ("--sandbox", "sandbox_workspace_write.network_access=true")

# Ends on a word character, never a dot: prose comments in the run blocks can
# put a sentence-ending period right after a pin.
_CODEX_NPM_PIN = re.compile(r"@openai/codex@([\w-]+(?:\.[\w-]+)*)")


def _codex_action_steps(name: str) -> list[dict[str, Any]]:
    """Every step in a workflow that drives codex through the pinned action."""
    steps: list[dict[str, Any]] = [
        step
        for job in _load(name)["jobs"].values()
        for step in job.get("steps", []) or []
        if str(step.get("uses") or "").startswith("openai/codex-action@")
        and (name, step.get("id")) not in CODEX_LOCKSTEP_EXEMPT_STEPS
    ]
    assert steps, f"{name}: no codex-action step — the invocation this pins is gone"
    return steps


def _codex_action_step(name: str) -> dict[str, Any]:
    """The one codex-action step of a cell workflow.

    A cell workflow runs exactly one codex invocation; the integration suite
    runs several (the action-path smoke, and each repro-family leg), and every
    one of them is held to the same block below.
    """
    steps = _codex_action_steps(name)
    assert len(steps) == 1, f"{name}: expected exactly one codex-action step, found {len(steps)}"
    return steps[0]


def _config_overrides(argv: list[str]) -> list[str]:
    """The values handed to ``-c``, in order — the config surface itself."""
    return [argv[i + 1] for i, flag in enumerate(argv[:-1]) if flag == "-c"]


def _cell_permission_profile() -> dict[str, Any]:
    """The emitted profile the cell steps select, parsed from its own TOML.

    Emitted for the codex cell's real manifest, so this is the document the
    workflow step writes to ``$CODEX_HOME/config.toml``, not a stub of it.
    """
    registry = REPO_ROOT / "config" / "predictors.yaml"
    actor = next((a for a in load_predictors(registry) if a.id == "codex-baseline"), None)
    assert actor is not None, "no `codex-baseline` predictor: the cell this test describes is gone"
    servers = resolve_mcp_servers(load_mcp_servers(registry), actor.mcp_servers)
    document = tomllib.loads(codex_mcp_config(servers))
    # The emitter owns the whole trusted document, so a posture key added at the
    # top level would never reach `_profile_posture_settings`' guard below.
    assert set(document) == {"default_permissions", "permissions", "mcp_servers"}, (
        f"the emitted codex config carries {sorted(document)!r}; a key outside "
        f"retrieval and permissions is configuration no surface compares"
    )
    assert document["default_permissions"] == CODEX_CELL_PERMISSION_PROFILE
    profiles = document["permissions"]
    assert set(profiles) == {CODEX_CELL_PERMISSION_PROFILE}, (
        f"the emitted config.toml declares {sorted(profiles)!r}; the cells select "
        f"exactly one profile, and an unselected second one is dead configuration "
        f"a reader would take for the live policy"
    )
    profile = profiles[CODEX_CELL_PERMISSION_PROFILE]
    assert isinstance(profile, dict)
    return profile


# Every key a cell profile may carry, split into the two that decide posture
# and the one that does not. A key outside this set is a grant (or a narrowing)
# CODEX_POSTURE_PARITY has never been asked about, so it fails here rather than
# reaching a cell unmapped — `filesystem` and `workspace_roots` are the two the
# schema allows next, and either would move what the cell can touch.
_PROFILE_POSTURE_KEYS = ("extends", "network")
_PROFILE_INERT_KEYS = ("description",)


def _profile_posture_settings(profile: dict[str, Any]) -> set[str]:
    """The profile's sandbox/network grants, in the mapping's own spelling."""
    unknown = sorted(set(profile) - set(_PROFILE_POSTURE_KEYS) - set(_PROFILE_INERT_KEYS))
    assert not unknown, (
        f"the cell permission profile carries {unknown!r}, which this test does "
        f"not know how to compare against the runner — add it to "
        f"CODEX_POSTURE_PARITY (with its runner-side expression) or to "
        f"_PROFILE_INERT_KEYS if it decides nothing"
    )
    settings: set[str] = set()
    if "extends" in profile:
        settings.add(f"extends={profile['extends']}")
    network = profile.get("network") or {}
    assert isinstance(network, dict)
    for key, value in network.items():
        settings.add(f"network.{key}={str(value).lower()}")
    return settings


def test_every_codex_step_keeps_its_uv_cache_where_the_sandbox_can_write() -> None:
    """A codex step that pins a uv cache pins it under `/tmp`.

    The cell's permission profile extends `:workspace`, whose writable roots
    are the checkout, `/tmp` and `$TMPDIR`. A cache anywhere else, the cell
    account's home included, is read-only to every command the cell spawns, and
    `uv run fedcourts ...` stops until the cell works around it. The path also
    reaches the cell's logged commands, so it names neither engine nor account.
    """
    pinned = 0
    for name in (*CODEX_ACTION_CELL_WORKFLOWS, CODEX_ACTION_SMOKE_WORKFLOW):
        for step in _codex_action_steps(name):
            env = step.get("env") or {}
            if "UV_CACHE_DIR" not in env:
                assert name == CODEX_ACTION_SMOKE_WORKFLOW, f"{name}: a cell step pins no uv cache"
                continue
            pinned += 1
            cache = env["UV_CACHE_DIR"]
            assert cache.startswith("/tmp/"), f"{name}: {cache} is outside the sandbox's roots"
            assert "codex" not in cache, f"{name}: {cache} names the engine or its account"
            assert env.get("UV_NO_SYNC") == "1", f"{name}: the cell could sync the runner's venv"
    assert pinned >= 3, "the cell steps and the repro leg each pin a cache"

    # The setup action no longer builds a cache in the home the sandbox closes.
    setup = (ACTIONS / "codex-user-setup" / "action.yml").read_text()
    assert '"$home/.cache/uv"' not in setup


def test_the_codex_invocation_surface_agrees_across_cells_smoke_and_runner(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """One codex invocation, every surface that makes it: both cell steps and
    every action-path leg of the integration suite share the action pin and its
    inputs; the profile they select is the one the emitted config.toml
    declares; the runner reaches the same network posture through the mapping
    below; the npm installs pin the CLI version the action pins."""
    # The runner adds its sign-in proxy's provider where the environment
    # names one; the surface compared here is the one without it.
    monkeypatch.delenv("FEDCOURTS_CODEX_PROXY_PORT", raising=False)
    predict, evaluate = (_codex_action_step(name) for name in CODEX_ACTION_CELL_WORKFLOWS)
    # Every action-path leg the integration suite runs, not just the boot
    # probe: a repro-family leg reproduces a defect against the cells'
    # invocation, and one that drifted would reproduce against an invocation
    # nothing runs.
    smokes = _codex_action_steps(CODEX_ACTION_SMOKE_WORKFLOW)
    assert predict["uses"] == evaluate["uses"], (
        f"the codex-action pin differs between the cell workflows: "
        f"{predict['uses']!r} vs {evaluate['uses']!r} — one permission-profile "
        f"contract cannot be validated against two action versions"
    )
    for smoke in smokes:
        assert smoke["uses"] == predict["uses"], (
            f"an action-path leg pins {smoke['uses']!r} but the cells run "
            f"{predict['uses']!r} — the leg would certify a version nothing else "
            f"uses, which is the exact failure it exists to catch"
        )
    for key in CODEX_LOCKSTEP_INPUTS:
        # Presence first: a `.get()` comparison would pass vacuously when an
        # input vanishes from every surface at once, and `safety-strategy` has
        # no other anchor in the repo.
        for name, step in (
            ("run-predict.yml", predict),
            ("run-evaluate.yml", evaluate),
            *((CODEX_ACTION_SMOKE_WORKFLOW, smoke) for smoke in smokes),
        ):
            assert key in step["with"], (
                f"{name}: codex-action input {key!r} is missing — it is part "
                f"of the lockstep invocation surface"
            )
            # The legacy input the profile replaced. It does not compose with
            # `permission-profile` — the action refuses the pair — so a surface
            # that regains it fails at run time, after the cell is funded.
            assert "sandbox" not in step["with"], (
                f"{name}: codex-action input `sandbox:` is back alongside "
                f"`permission-profile:`; the action refuses both together"
            )
        assert predict["with"][key] == evaluate["with"][key], (
            f"codex-action input {key!r} differs between the cell workflows: "
            f"{predict['with'][key]!r} vs {evaluate['with'][key]!r}"
        )
        for smoke in smokes:
            assert predict["with"][key] == smoke["with"][key], (
                f"codex-action input {key!r} differs between the cells and an "
                f"action-path leg: {predict['with'][key]!r} vs {smoke['with'][key]!r} "
                f"— such a leg's claim is only about the block it sends"
            )

    # The profile the steps name is the profile the emitted config declares —
    # the two ends of a selection that fails at startup if they disagree.
    profile = _cell_permission_profile()
    assert predict["with"]["permission-profile"] == CODEX_CELL_PERMISSION_PROFILE, (
        f"the cell steps select {predict['with']['permission-profile']!r} but "
        f"fedcourtsai.mcp emits {CODEX_CELL_PERMISSION_PROFILE!r} — codex refuses "
        f"a `default_permissions` naming a profile its config.toml does not define"
    )

    # The runner's argv is the same invocation for back-tests and the stub
    # cascade. Its `-c` overrides must match the action's on the dialect the two
    # share, and its sandbox/network posture must match the profile's through
    # CODEX_POSTURE_PARITY on the dialect they do not.
    request = RunRequest(
        role=UsageRole.predictor,
        court_id="scotus",
        docket_id=1,
        event_id="evt-petition-disposition",
        actor_id="codex-baseline",
        run_id="20260101T000000Z",
        prompt=Path(".github/prompts/predict.md"),
        data_root=Path("data"),
    )
    argv = CodexRunner().build_command(request).argv
    action_args = json.loads(str(predict["with"]["codex-args"]))
    assert isinstance(action_args, list) and action_args[::2] == ["-c"] * (len(action_args) // 2), (
        f"codex-args must be `-c key=value` pairs only, got {action_args!r} — any "
        f"other flag would decide how codex runs without any surface below "
        f"comparing it against the runner"
    )
    # The action's overrides are the runner's minus the posture ones the profile
    # carries instead; nothing the action passes may be missing from the runner.
    action_overrides = set(_config_overrides(action_args))
    runner_overrides = set(_config_overrides(argv))
    assert action_overrides <= runner_overrides, (
        f"codex config overrides drifted: the action passes "
        f"{sorted(action_overrides - runner_overrides)!r}, which "
        f"CodexRunner.build_command does not"
    )
    mapped_overrides = {
        fragment[1]
        for fragment in CODEX_POSTURE_PARITY.values()
        if fragment[0] == "-c" and len(fragment) == 2
    }
    assert runner_overrides - action_overrides == mapped_overrides, (
        f"the runner's extra config overrides "
        f"{sorted(runner_overrides - action_overrides)!r} are not the ones "
        f"CODEX_POSTURE_PARITY maps the profile onto ({sorted(mapped_overrides)!r})"
    )

    # Both directions of the mapping. Forward: every grant the profile declares
    # is expressed in the runner's argv.
    settings = _profile_posture_settings(profile)
    assert settings == set(CODEX_POSTURE_PARITY), (
        f"the profile declares {sorted(settings)!r} but CODEX_POSTURE_PARITY maps "
        f"{sorted(CODEX_POSTURE_PARITY)!r} — an unmapped profile setting is a "
        f"posture the runner is never checked against"
    )
    for setting, fragment in CODEX_POSTURE_PARITY.items():
        assert any(
            tuple(argv[index : index + len(fragment)]) == fragment
            for index in range(len(argv) - len(fragment) + 1)
        ), (
            f"the profile's {setting!r} has no counterpart in the runner's argv: "
            f"expected {list(fragment)!r}, got {argv!r}"
        )
    # Reverse: every sandbox/network decision the runner's argv makes is one the
    # profile declares, so the runner cannot quietly gain a grant the cells lack.
    for token in CODEX_RUNNER_POSTURE_TOKENS:
        assert token in argv, (
            f"the runner no longer passes {token!r}; CODEX_POSTURE_PARITY maps the "
            f"profile onto it, so the mapping now certifies a posture nothing runs"
        )
    # argv[-1] is the free-text kickoff instruction, scanned out: a prompt that
    # happens to say "network" is not runner posture drift.
    unmapped = [
        token
        for token in argv[:-1]
        if ("sandbox" in token or "network" in token)
        and not any(token in fragment for fragment in CODEX_POSTURE_PARITY.values())
    ]
    assert not unmapped, (
        f"the runner passes sandbox/network argv {unmapped!r} that no "
        f"CODEX_POSTURE_PARITY entry maps to a profile setting — the action path "
        f"would run without it"
    )

    # The CLI the action installs is the CLI the npm surfaces install: both read
    # the one pin in engines/<engine>/, the action through the
    # engine-cli step's version and the npm surfaces through the same action
    # installing codex itself. A literal npm pin re-appearing would split them.
    assert str(predict["with"]["codex-version"]) == "${{ steps.engine-cli.outputs.version }}"
    for name in CODEX_NPM_PIN_WORKFLOWS:
        literal = {
            pin for block in _joined_run_blocks(name) for pin in _CODEX_NPM_PIN.findall(block)
        }
        assert not literal, f"{name}: a literal @openai/codex pin {sorted(literal)!r}"
        installs = [
            step
            for job in _load(name)["jobs"].values()
            for step in job.get("steps") or []
            if step.get("uses") == "./.github/actions/engine-cli"
            and str((step.get("with") or {}).get("install-codex", "false")) != "false"
        ]
        assert installs, f"{name}: no engine-cli step installs codex for the npm surface"


# The engine hang bound, which is a handful of step attributes and their ORDER.
# A step that will not conclude outlives its own `timeout-minutes` — it stays
# `in_progress` until the job cap cancels the runner, which runs none of the
# capture tail and leaves GitHub no logs to serve, so the hang erases its own
# evidence and spends the whole budget. The watchdog converts that into a
# concluded step the tail salvages, and every clause of it is YAML nothing at
# runtime notices: an arm step that does not precede *every* engine step leaves
# some engine unguarded, a disarm step that does not follow the last of them
# leaves a killer running through the capture steps, a fire time at or above a
# step's own timeout never bites first, a sentinel the arm step does not hand
# over leaves only the deadline, and a bundle the artifact does not carry is
# thrown away with the runner.
ENGINE_WATCHDOG_SCRIPT = "scripts/engine-watchdog.sh"
ENGINE_WATCHDOG_DIR = "engine-watchdog"
#: The **engine deadline**: one value, in minutes, for every engine of every
#: cell. Each cell job sets it once as job env; every engine step's
#: `timeout-minutes` reads it and the arm step derives the watchdog's fire time
#: from it, `ENGINE_DEADLINE_MARGIN_S` and `ENGINE_COMPLETION_EXTENSION_S`
#: earlier. That fire time is over 3x the longest completed engine step observed
#: since 2026-08-01 (13.9 minutes, any engine, either workflow) —
#: docs/pipeline.md carries the distribution.
ENGINE_DEADLINE_MINUTES = 55
ENGINE_DEADLINE_MARGIN_S = 180
#: The **completion extension**: how far past the fire time a cell whose
#: outputs are complete at it may run so its quiescence grace can finish. The
#: cells take it out of the fire time, so the extension ends where the
#: escalation's margin begins.
ENGINE_COMPLETION_EXTENSION_S = 320
#: The engine-actions-smoke legs' own value: the same bracket around a
#: one-word boot probe: 13 minutes, so the watchdog fires at the probe's
#: ten-minute budget.
ENGINE_SMOKE_DEADLINE_MINUTES = 13
ENGINE_DEADLINE_STEP_TIMEOUT = "${{ fromJSON(env.ENGINE_DEADLINE_MINUTES) }}"
#: The boot probes' fire time: a one-word probe writes no cell output, so it has
#: no completion to extend for.
ENGINE_DEADLINE_ARITHMETIC = (
    "WATCHDOG_DEADLINE_S=$((ENGINE_DEADLINE_MINUTES * 60 - DEADLINE_MARGIN_S))"
)
#: A real cell's fire time, the extension taken out of it as well.
ENGINE_CELL_DEADLINE_ARITHMETIC = (
    "WATCHDOG_DEADLINE_S=$((ENGINE_DEADLINE_MINUTES * 60 - DEADLINE_MARGIN_S"
    + " - COMPLETION_EXTENSION_S))"
)
ENGINE_EXTENSION_HANDOVER = 'WATCHDOG_EXTENSION_S="$COMPLETION_EXTENSION_S"'
#: The worst setup ahead of an engine step plus the worst capture tail behind
#: it, measured since 2026-08-01 (5.4 and 1.3 minutes), rounded up. The job cap
#: has to hold the deadline plus this, or a cell the deadline ended is cancelled
#: before its tail runs.
CELL_JOB_OVERHEAD_MINUTES = 7
ENGINE_WATCHDOG_CELL_JOBS = {"run-predict.yml": "predict", "run-evaluate.yml": "evaluate"}
#: The disarm step's guard on the pid it signals: the pid file sits on a path
#: the agent can write, so only a pid whose command line names this script is
#: ever killed.
PID_OWNERSHIP_CHECK = 'grep -qa engine-watchdog.sh "/proc/$pid/cmdline"'
# The arm step's whole configuration: the bundle's home, the codex home it
# lists, the cell's identifiers (the sentinel is resolved from them), and the
# margin the fire time is derived with. The deadline itself is deliberately
# absent — it is *derived* in the run block from the job's one value, so a key
# here would be a second source for it. So is the sentinel, for the same reason.
ENGINE_WATCHDOG_ARM_ENV = {
    "CODEX_HOME",
    "WATCHDOG_DIR",
    "COURT_ID",
    "DOCKET_ID",
    "EVENT_ID",
    "ACTOR_ID",
    "RUN_ID",
    "DEADLINE_MARGIN_S",
    "COMPLETION_EXTENSION_S",
}
#: The role each cell workflow's arm step must ask `cell-outputs` for. A
#: sentinel resolved for the wrong role names files the cell never writes, so it
#: would never fire — silently, which is the failure mode the whole bracket
#: exists to remove.
ENGINE_WATCHDOG_SENTINEL_ROLE = {"run-predict.yml": "predict", "run-evaluate.yml": "evaluate"}
#: The cells' gemini step: the one invocation, retried in place on a transient
#: fault inside the same engine deadline (the script states the rules;
#: tests/test_gemini_cell.py drives them against a stub engine).
GEMINI_CELL_SCRIPT = "scripts/gemini-cell.sh"
GEMINI_INVOCATION = 'gemini --yolo --model "$MODEL_ID" --prompt "$PROMPT" --output-format json'
#: The actor variable each cell workflow's gemini step names its cell by.
GEMINI_CELL_ACTOR = {"run-predict.yml": "$PREDICTOR_ID", "run-evaluate.yml": "$EVALUATOR_ID"}
#: The script's knobs. The workflows leave every one at its shipped default, so
#: the bound a test pins below is the bound production runs.
GEMINI_CELL_KNOBS = {
    "GEMINI_MAX_ATTEMPTS",
    "GEMINI_RETRY_MIN_REMAINING_S",
    "GEMINI_RETRY_BACKOFF_S",
    "GEMINI_RESULT_FILE",
}
#: The longest completed engine step observed since 2026-08-01 (13.9 minutes,
#: any engine, either workflow), rounded up — docs/pipeline.md carries the
#: distribution. A retry must have at least this much runway inside the
#: watchdog's fire time, or it is a cell the deadline then kills.
LONGEST_OBSERVED_ENGINE_STEP_S = 14 * 60


def _shipped_watchdog_default(var: str) -> int:
    """A watchdog knob's shipped default, read from the script itself."""
    script = (REPO_ROOT / ENGINE_WATCHDOG_SCRIPT).read_text()
    match = re.search(r'="\$\{' + var + r':-(\d+)\}"', script)
    assert match, f"no shipped default for {var}"
    return int(match.group(1))


def _engine_step_indices(steps: list[dict[str, object]]) -> list[int]:
    """Every step in a cell job that spends an engine's tokens, in order."""
    engine_steps = ("claude-code-action", "openai/codex-action@")
    found = [
        i
        for i, step in enumerate(steps)
        if any(marker in str(step.get("uses") or "") for marker in engine_steps)
        or str(step.get("name") or "").endswith("with Gemini")
    ]
    assert len(found) == 3, f"expected three engine steps, found {found}"
    return found


def test_every_engine_step_of_a_cell_is_bracketed_by_the_watchdog() -> None:
    assert (REPO_ROOT / ENGINE_WATCHDOG_SCRIPT).is_file()
    for name, job_name in ENGINE_WATCHDOG_CELL_JOBS.items():
        job = _load(name)["jobs"][job_name]
        steps = job["steps"]
        engines = _engine_step_indices(steps)
        arm, disarm = steps[engines[0] - 1], steps[engines[-1] + 1]
        assert arm.get("name") == "Arm the engine watchdog", (
            f"{name}: the step before the first engine step does not arm the watchdog"
        )
        assert disarm.get("name") == "Disarm the engine watchdog", (
            f"{name}: the step after the last engine step does not disarm the watchdog"
        )
        # Nothing but engine steps inside the bracket. A step that runs *within*
        # the guarded window is a step the deadline's discovery would have to
        # tell apart from the engine's, and the two npm/CLI installs that used to
        # sit here are exactly that shape — so they were moved out ahead of it.
        assert engines == list(range(engines[0], engines[-1] + 1)), (
            f"{name}: a non-engine step sits inside the watchdog bracket"
        )
        # The gate may narrow the *window* (a refused predict cell runs no engine)
        # but must never narrow it to one engine: re-adding `matrix.engine ==
        # 'codex'` here would leave every claude and gemini cell unbracketed with
        # the whole suite green. `run-evaluate` has no refusal gate at all, so
        # its arm step carries no condition; only `run-predict` has one.
        assert "matrix.engine" not in str(arm.get("if") or ""), (
            f"{name}: the arm step is gated on one engine, so the others run unguarded"
        )
        assert ENGINE_WATCHDOG_SCRIPT in str(arm["run"])
        # The production patterns are the script's defaults; an override here
        # would point the watchdog at a process the cell does not run. Pinned as
        # an exact set rather than an absence, so a `WATCHDOG_*_MATCH` slipped
        # in later is a failure and not a silent re-aiming.
        assert set(arm["env"]) == ENGINE_WATCHDOG_ARM_ENV, (
            f"{name}: unexpected watchdog configuration {sorted(arm['env'])!r}"
        )
        assert arm["env"]["CODEX_HOME"] == CODEX_HOME_EXPRESSION
        # Outside the workspace: the bundle is evidence about a cell that may
        # be wedged inside that tree, so the tree must not be able to rewrite
        # it. The disarm step is what carries it back for the upload.
        assert arm["env"]["WATCHDOG_DIR"] == f"${{{{ runner.temp }}}}/{ENGINE_WATCHDOG_DIR}"
        # One deadline, one place: the job's env, read by every engine step and
        # by the arm step's derivation — never a per-engine literal.
        assert job["env"]["ENGINE_DEADLINE_MINUTES"] == str(ENGINE_DEADLINE_MINUTES)
        assert arm["env"]["DEADLINE_MARGIN_S"] == str(ENGINE_DEADLINE_MARGIN_S)
        assert arm["env"]["COMPLETION_EXTENSION_S"] == str(ENGINE_COMPLETION_EXTENSION_S)
        arm_run = str(arm["run"])
        assert ENGINE_CELL_DEADLINE_ARITHMETIC in arm_run
        assert 'WATCHDOG_DEADLINE_S="$WATCHDOG_DEADLINE_S"' in arm_run, (
            f"{name}: the derived fire time never reaches the detached watchdog"
        )
        # The extension the fire time made room for is the one the watchdog is
        # told to grant: a watchdog left at its default would never defer, and
        # one told a longer figure would run past the step's own timeout.
        assert ENGINE_EXTENSION_HANDOVER in arm_run, (
            f"{name}: the completion extension never reaches the detached watchdog"
        )
        for index in engines:
            assert steps[index].get("timeout-minutes") == ENGINE_DEADLINE_STEP_TIMEOUT, (
                f"{name}: {steps[index]['name']} does not honour the engine deadline"
            )
        # fire time < step timeout < job cap, with room on both sides: the
        # watchdog's whole escalation (three graces, each rounded up to a poll)
        # fits inside the margin, so a step it ends concludes before the runner's
        # own timeout; and the job cap holds the deadline plus the setup and tail
        # around it, so the tail still runs.
        escalation_s = 3 * (
            _shipped_watchdog_default("WATCHDOG_STEP_GRACE_S")
            + _shipped_watchdog_default("WATCHDOG_POLL_S")
        )
        assert escalation_s < ENGINE_DEADLINE_MARGIN_S < ENGINE_DEADLINE_MINUTES * 60
        # The extension holds the whole quiescence grace plus the polls it takes
        # to observe it, so a last write made at the fire time itself can still
        # be seen quiet; and extension plus margin leave a fire time to speak of.
        observed_quiet_s = _shipped_watchdog_default(
            "WATCHDOG_QUIESCE_S"
        ) + 2 * _shipped_watchdog_default("WATCHDOG_POLL_S")
        assert observed_quiet_s <= ENGINE_COMPLETION_EXTENSION_S
        assert (
            ENGINE_DEADLINE_MARGIN_S + ENGINE_COMPLETION_EXTENSION_S
            < ENGINE_DEADLINE_MINUTES * 60 // 2
        )
        assert job["timeout-minutes"] > ENGINE_DEADLINE_MINUTES + CELL_JOB_OVERHEAD_MINUTES, (
            f"{name}: the job cap leaves no room for the tail after the engine deadline"
        )
        # `always()`, so an engine that failed, timed out, or never ran still
        # stands its killer down before the capture tail.
        assert disarm.get("if") == "${{ always() }}"
        assert "engine-watchdog.pid" in str(disarm["run"])
        assert PID_OWNERSHIP_CHECK in str(disarm["run"]), (
            f"{name}: the disarm step signals a pid it has not checked is the watchdog's"
        )
        assert ENGINE_WATCHDOG_DIR in str(disarm["run"]), (
            f"{name}: the disarm step does not carry the bundle back for the upload"
        )
        # The evidence has to leave the runner, and the cell artifact is the
        # only thing that does; the collect job commits `data/` alone, so the
        # bundle reaches a maintainer without reaching the ledger.
        upload = next(s for s in steps if s.get("name") == "Upload cell output")
        assert ENGINE_WATCHDOG_DIR in str(upload["with"]["path"]).split()


def test_the_engine_deadline_is_one_value_across_every_cell_surface() -> None:
    """Every surface that runs a real cell carries the same engine deadline.

    A workflow env cannot be shared across workflow files, so the value is
    spelled once per workflow and held equal here: the two cell jobs and the
    integration suite's application-repro leg, which runs a real evaluate cell
    and would otherwise certify a bound production does not run. The
    engine-actions-smoke legs carry the probe's own 13 minutes on the same
    expression, and nothing else in the suite may set the variable.
    """
    for name, job_name in ENGINE_WATCHDOG_CELL_JOBS.items():
        assert _load(name)["jobs"][job_name]["env"]["ENGINE_DEADLINE_MINUTES"] == str(
            ENGINE_DEADLINE_MINUTES
        )
    scenario = _load("integration-test.yml")["jobs"]["scenario"]
    assert scenario["env"]["ENGINE_DEADLINE_MINUTES"] == (
        f"${{{{ {PROBE_SCENARIO} && "
        f"'{ENGINE_SMOKE_DEADLINE_MINUTES}' || '{ENGINE_DEADLINE_MINUTES}' }}}}"
    )
    expected = {"run-predict.yml": 1, "run-evaluate.yml": 1, "integration-test.yml": 1}
    for name in sorted(p.name for p in WORKFLOWS.glob("*.yml")):
        text = (WORKFLOWS / name).read_text()
        spelled = len(re.findall(r"^\s+ENGINE_DEADLINE_MINUTES:", text, flags=re.MULTILINE))
        assert spelled == expected.get(name, 0), f"{name} sets the engine deadline {spelled}x"


def test_the_boot_probe_runs_inside_the_same_deadline_bracket() -> None:
    """engine-actions-smoke arms the cells' bracket around every engine's probe.

    It is a required leg of the promotion gate and the daily canary, so this is
    what exercises the deadline wiring — arm, the derived fire time, the step
    timeouts that read the one value, and the disarm — on each engine's real
    invocation block before a paid round does.
    """
    steps = _load("integration-test.yml")["jobs"]["scenario"]["steps"]
    names = [str(s.get("name") or "") for s in steps]
    arm_at = names.index("Arm the engine deadline for the boot probe")
    probes = [
        "Smoke the Claude Code cell invocation",
        "Smoke the Codex cell invocation",
        "Smoke the Gemini cell invocation",
    ]
    assert names[arm_at + 1 : arm_at + 4] == probes, "a non-probe step sits inside the bracket"
    assert names[arm_at + 4] == "Disarm the engine deadline for the boot probe"
    arm, disarm = steps[arm_at], steps[arm_at + 4]
    assert arm.get("if") == ACTIONS_SMOKE_IF
    assert ENGINE_DEADLINE_ARITHMETIC in str(arm["run"])
    assert arm["env"]["DEADLINE_MARGIN_S"] == str(ENGINE_DEADLINE_MARGIN_S)
    assert "COMPLETION_EXTENSION_S" not in arm["env"], "a boot probe has no completion to extend"
    assert ENGINE_DEADLINE_MARGIN_S < ENGINE_SMOKE_DEADLINE_MINUTES * 60
    for probe in steps[arm_at + 1 : arm_at + 4]:
        assert probe.get("timeout-minutes") == ENGINE_DEADLINE_STEP_TIMEOUT
    assert disarm.get("if") == f"${{{{ always() && {PROBE_SCENARIO} }}}}"
    assert "engine-watchdog.pid" in str(disarm["run"])
    assert PID_OWNERSHIP_CHECK in str(disarm["run"])


def _shipped_gemini_cell_default(var: str) -> int:
    """A gemini-cell knob's shipped default, read from the script itself."""
    script = (REPO_ROOT / GEMINI_CELL_SCRIPT).read_text()
    match = re.search(r'="\$\{' + var + r':-(\d+)\}"', script)
    assert match, f"no shipped default for {var}"
    return int(match.group(1))


def test_the_gemini_engine_step_retries_in_place_inside_the_engine_deadline() -> None:
    """Only gemini's step retries, a bounded number of times, inside the bracket.

    The retry lives in the engine step itself, so it inherits the step's
    `timeout-minutes` and the watchdog bracket around it — the bracket test
    above holds both — and can add no step inside that bracket. What is pinned
    here is the rest of the bound: the cells run the shared script at its
    shipped knobs, those knobs allow one or two extra attempts, a retry starts
    only with a whole longest-observed cell's runway left before the watchdog
    fires, and an attempt is classified by the runner's own classifier and
    retried only on a transient fault, from a reset output root.
    """
    for name, job_name in ENGINE_WATCHDOG_CELL_JOBS.items():
        steps = _load(name)["jobs"][job_name]["steps"]
        engine_steps = [steps[i] for i in _engine_step_indices(steps)]
        runners = [s for s in engine_steps if GEMINI_CELL_SCRIPT in yaml.safe_dump(s)]
        assert [str(s["name"]) for s in runners] == [
            next(str(s["name"]) for s in engine_steps if str(s["name"]).endswith("with Gemini"))
        ], f"{name}: the in-step retry must be gemini's step and only gemini's"
        (step,) = runners
        run = " ".join(str(step["run"]).split())
        role = ENGINE_WATCHDOG_SENTINEL_ROLE[name]
        assert f'cp {GEMINI_CELL_SCRIPT} "$RUNNER_TEMP/gemini-cell.sh"' in run, (
            f"{name}: the step must run a copy taken before the agent has the tree"
        )
        assert f'bash "$RUNNER_TEMP/gemini-cell.sh" {role} "{GEMINI_CELL_ACTOR[name]}"' in run, (
            f"{name}: the gemini step names the wrong cell role or actor"
        )
        assert set(step["env"]) & GEMINI_CELL_KNOBS == set(), (
            f"{name}: the gemini step overrides the script's bound"
        )
        assert step.get("timeout-minutes") == ENGINE_DEADLINE_STEP_TIMEOUT

    script = (REPO_ROOT / GEMINI_CELL_SCRIPT).read_text()
    # One or two extra attempts, never more.
    assert 2 <= _shipped_gemini_cell_default("GEMINI_MAX_ATTEMPTS") <= 3
    # A retry's runway: past the watchdog's margin and the completion extension
    # — which together are how far under the deadline it fires — by a whole
    # longest cell, and short of the deadline itself, so a retry is reachable at
    # all.
    min_remaining = _shipped_gemini_cell_default("GEMINI_RETRY_MIN_REMAINING_S")
    assert (
        ENGINE_DEADLINE_MARGIN_S + ENGINE_COMPLETION_EXTENSION_S + LONGEST_OBSERVED_ENGINE_STEP_S
        < min_remaining
        < ENGINE_DEADLINE_MINUTES * 60
    )
    # The backoff is spent inside the same check, never beside it.
    assert "deadline_s=$((ENGINE_DEADLINE_MINUTES * 60))" in script
    assert '[ $((SECONDS + wait_s + min_remaining_s)) -gt "$deadline_s" ]' in script
    # Classified by the runner's own classifier; retried only on `transient`.
    assert "harness engine-attempt-class" in script
    assert '[ "$verdict" != transient ]' in script
    # From a clean root: snapshotted before the loop, reset before each retry.
    assert script.index("harness cell-output-snapshot") < script.index("while :; do")
    assert script.index("harness cell-output-reset") > script.index("while :; do")
    # The harness never holds the engine's key.
    assert 'harness() { env -u GEMINI_API_KEY uv run fedcourts "$@"; }' in script


def test_a_cell_that_lands_no_output_is_named_in_the_job_log() -> None:
    """A no-output cell concludes green, so its record step names it.

    The collect job owns the miss (its `no_output` fact counts against the
    cell's attempt cap), but a fan-out with one silent cell reads as a clean
    run until someone counts the cells. A warning annotation names it in the
    run's own summary, without failing the job collect still needs to finish.
    """
    for name, job_name in ENGINE_WATCHDOG_CELL_JOBS.items():
        steps = _load(name)["jobs"][job_name]["steps"]
        (record,) = [s for s in steps if s.get("name") == "Record cell status"]
        run = " ".join(str(record["run"]).split())
        actor = GEMINI_CELL_ACTOR[name].removeprefix("$")
        assert (
            f"::warning::cell ${{{actor}}} ${{COURT_ID}}/${{DOCKET_ID}} ${{EVENT_ID}} "
            "produced no output (no_output;"
        ) in run, f"{name}: a no-output cell is not named in the job log"
        # A warning, never an error: the job must still conclude for collect.
        assert "::error::" not in run
    # A refused predict cell ran no engine and its gate has said so already.
    steps = _load("run-predict.yml")["jobs"]["predict"]["steps"]
    (record,) = [s for s in steps if s.get("name") == "Record cell status"]
    assert '[ "$CELL_REFUSED" != "true" ]' in str(record["run"])
    assert record["env"]["CELL_REFUSED"] == (
        "${{ steps.provision.outputs.refused == 'true' || steps.record.outputs.refused == 'true' }}"
    )


# The workflows that read the watchdog's bundle: the two cell workflows plus
# integration-test's two standalone disarm sites (the repro leg and the boot
# probe).
ENGINE_WATCHDOG_MARKER_WORKFLOWS = (
    "run-predict.yml",
    "run-evaluate.yml",
    "integration-test.yml",
)


def test_every_disarm_surface_names_every_watchdog_marker() -> None:
    """The script's marker set is the single source of truth for its readers.

    A marker the watchdog grows that no disarm surface reads is invisible
    exactly when it matters: the bundle still carries it, but the run summary
    and the warning both report a cell where nothing happened. So the set is
    derived from the script's own writes and asserted against every surface
    that enumerates markers, rather than pinned twice by hand.
    """
    script = (REPO_ROOT / ENGINE_WATCHDOG_SCRIPT).read_text()
    markers = set(re.findall(r'>>?\s*"\$dir/([A-Z][A-Z_]*)"', script))
    # The exact set moves in lockstep with the script; asserting it here keeps
    # the regex honest (a parse that finds nothing would vacuously pass below).
    assert markers == {"REAPED", "FIRED", "STOOD_DOWN", "SUSPENDED"}
    loops = 0
    for name in ENGINE_WATCHDOG_MARKER_WORKFLOWS:
        text = (WORKFLOWS / name).read_text()
        for match in re.finditer(r"for marker in ([A-Z_ ]+); do", text):
            assert set(match.group(1).split()) == markers, (
                f"{name}: a marker summary loop enumerates {match.group(1)!r}"
            )
            loops += 1
    assert loops == 4, f"marker summary loops found: {loops}"


def test_no_watchdog_surface_holds_a_github_credential() -> None:
    """The watchdog reports on the runner only, so it holds no credential.

    Every account it leaves — log, marker, bundle — rides the cell's own tail
    (a step the watchdog ends *concludes*, which is what lets that tail run),
    so nothing about it needs a token: no mint step beside the arming, no
    GitHub credential in an arm or disarm step's env, and no HTTP client in
    the script.
    """
    script = (REPO_ROOT / ENGINE_WATCHDOG_SCRIPT).read_text()
    assert "curl" not in script and "PATCH" not in script
    for name in ENGINE_WATCHDOG_MARKER_WORKFLOWS:
        workflow = _load(name)
        for job_name, job in workflow["jobs"].items():
            for step in job.get("steps", []):
                step_name = str(step.get("name") or "")
                assert "watchdog" not in str(step.get("id") or ""), (
                    f"{name}/{job_name}: a watchdog-named step id survives ({step.get('id')})"
                )
                if "watchdog" in step_name.lower() or "engine deadline" in step_name.lower():
                    env = step.get("env") or {}
                    assert not any("TOKEN" in key for key in env), (
                        f"{name}/{job_name}: {step_name} holds a credential"
                    )
                    assert "secrets." not in str(env)


def test_a_deadline_stop_is_recorded_in_the_cells_status() -> None:
    """A watchdog that acted at the deadline leaves a record that outlives the runner.

    The disarm step reads the `FIRED` / `STOOD_DOWN` markers from the copy the
    watchdog wrote and publishes `deadline`; the status step folds it into
    `status.json` beside `agent_ok` (never into it), which the collect job
    renders into the draft PR's reason column.
    """
    for name, job_name in ENGINE_WATCHDOG_CELL_JOBS.items():
        steps = _load(name)["jobs"][job_name]["steps"]
        disarm_run = str(next(s for s in steps if s.get("id") == "disarm")["run"])
        assert '"$RUNNER_TEMP/engine-watchdog/FIRED"' in disarm_run
        assert '"$RUNNER_TEMP/engine-watchdog/STOOD_DOWN"' in disarm_run
        assert 'echo "deadline=$deadline" >> "$GITHUB_OUTPUT"' in disarm_run
        status = next(s for s in steps if s.get("name") == "Record cell status")
        assert status["env"]["ENGINE_DEADLINE"] == "${{ steps.disarm.outputs.deadline == 'true' }}"
        assert "deadline" not in str(status["env"]["AGENT_OK"]), (
            f"{name}: the deadline must name a stop, never decide readiness"
        )
        assert "engine_deadline:$engine_deadline" in str(status["run"])


def test_the_arm_step_hands_the_watchdog_this_cells_completion_sentinel() -> None:
    """The reaper's whole input, and where it may and may not come from.

    The completion sentinel is what converts the observed failure — an agent
    that finishes and a step that then will not conclude — into a concluded step
    with its output intact. Three properties make that safe, and all three are
    YAML: the list is resolved by `cell-outputs` for **this role** (a
    wrong-role list names files the cell never writes, so the reaper would never
    fire and nothing would say why); it reaches the detached watchdog as **env**
    on the launch line, never as a file, because the agent owns the workspace
    for the whole of its turn and a list it could rewrite is a list it could
    satisfy without doing the work; and resolving it is **bounded and
    best-effort**, so a slow CLI costs the reaper and never the deadline.
    """
    for name, job_name in ENGINE_WATCHDOG_CELL_JOBS.items():
        steps = _load(name)["jobs"][job_name]["steps"]
        arm_run = str(next(s for s in steps if s.get("name") == "Arm the engine watchdog")["run"])
        role = ENGINE_WATCHDOG_SENTINEL_ROLE[name]
        assert f"uv run fedcourts cell-outputs --role {role}" in arm_run, (
            f"{name}: the arm step does not resolve this cell's own completion set"
        )
        assert "timeout 60 uv run fedcourts cell-outputs" in arm_run, (
            f"{name}: resolving the sentinel is unbounded, so it can delay the deadline"
        )
        # Handed over on the launch line itself.
        for var in ("WATCHDOG_OUTPUT_DIR=", "WATCHDOG_SENTINEL_PATHS="):
            assert var in arm_run, f"{name}: the watchdog is launched without {var}"
        # A resolution that failed leaves the deadline armed rather than the
        # step unguarded, and says so where the run is read.
        assert "no completion sentinel for" in arm_run


def test_a_reaped_cell_is_recorded_as_the_success_its_work_was() -> None:
    """The reaper is worth nothing downstream if a reaped cell lands as a draft.

    Ending the step is what the watchdog does, so the engine step's conclusion on
    that path is a *failure* the watchdog itself caused. `collect` reads
    `agent_ok` to decide ready-versus-draft, so without this the fix would
    convert destroyed work into demoted work. The relaxation is exactly one
    flag; `produced` and `validated` are untouched, so a reaped cell whose output
    is malformed still goes to the draft PR.

    The flag is read from the runner-temp marker rather than the workspace copy
    the disarm step derives beside it — what is read is what the watchdog wrote.
    That is a *provenance* claim and not a boundary: the agent runs as the same
    runner user, and two of the three engines are unsandboxed, so the marker is
    forgeable. SECURITY.md carries that residual; what this pins is that the
    workspace copy, which the agent has had the whole cell to write, is not the
    thing consulted.
    """
    reaped = "steps.disarm.outputs.reaped == 'true'"
    for name, job_name in ENGINE_WATCHDOG_CELL_JOBS.items():
        steps = _load(name)["jobs"][job_name]["steps"]
        disarm = next(s for s in steps if s.get("name") == "Disarm the engine watchdog")
        assert disarm.get("id") == "disarm", f"{name}: the disarm step publishes no output"
        disarm_run = str(disarm["run"])
        assert 'if [ -f "$RUNNER_TEMP/engine-watchdog/REAPED" ]' in disarm_run, (
            f"{name}: the reap flag is not read from the copy the watchdog wrote"
        )
        assert 'echo "reaped=$reaped" >> "$GITHUB_OUTPUT"' in disarm_run
        status = next(s for s in steps if s.get("name") == "Record cell status")
        assert reaped in str(status["env"]["AGENT_OK"]), (
            f"{name}: a reaped cell is recorded as an agent that stopped early"
        )
        # Its tokens were really spent, and the engine log the capture reads is
        # a complete one — the hang is after the agent, not during it. The
        # `!cancelled()` beside it keeps that the only gate: one with no status
        # function is ANDed with an implicit `success()`, which a failed step
        # earlier in the tail would make false for a cell that spent its budget.
        usage = next(s for s in steps if s.get("name") == "Capture model usage")
        assert reaped in str(usage["if"]), f"{name}: a reaped cell's usage is never captured"
        assert "!cancelled()" in str(usage["if"]), (
            f"{name}: the usage gate's implicit success() swallows the reaped clause"
        )


def _conclude_the_cell(run: str, outcomes: str, reaped: str) -> subprocess.CompletedProcess[str]:
    """Run a cell job's verdict step body as the runner would, under `bash -e`."""
    return subprocess.run(
        ["bash", "-e", "-c", run],
        env={
            "PATH": os.environ["PATH"],
            "COURT_ID": "scotus",
            "DOCKET_ID": "1",
            "EVENT_ID": "evt-x",
            "ENGINE_OUTCOMES": outcomes,
            "REAPED": reaped,
        },
        capture_output=True,
        text=True,
        check=False,
    )


def test_a_cell_job_fails_for_every_engine_ending_but_a_success_or_a_reap() -> None:
    """A reaped cell's job concludes green, and nothing else is forgiven.

    Every engine step is `continue-on-error` so that a reap — the watchdog
    ending a step whose work was complete — need not redden the job, and with it
    the run and the lane's public status. That tolerance would also swallow a
    timeout, a max-turns stop and a deadline kill, so one step at the foot of
    the job hands the failure back for all of those. Pinned here: the tolerance
    and the verdict travel together, the verdict reads each step's `outcome`
    (a tolerated step's `conclusion` is always success), nothing but the log
    replay follows it, no tail gate reads an engine step's `conclusion`, and
    the step's own shell gives the verdict the comments claim.
    """
    for name, job_name in ENGINE_WATCHDOG_CELL_JOBS.items():
        steps = _load(name)["jobs"][job_name]["steps"]
        engines = [steps[i] for i in _engine_step_indices(steps)]
        for step in engines:
            assert step.get("continue-on-error") is True, (
                f"{name}: {step['name']} fails the job before the verdict can excuse a reap"
            )
        names = [str(s.get("name") or "") for s in steps]
        at = names.index("Conclude the cell")
        verdict = steps[at]
        assert "continue-on-error" not in verdict, f"{name}: the verdict must fail the job"
        assert "id" not in verdict, f"{name}: no later step may be gated on the verdict"
        assert _norm(str(verdict["if"])) == "${{ !cancelled() }}"
        assert names[at + 1 :] == ["Show the sidecar logs"], (
            f"{name}: only the log replay may follow the verdict"
        )
        assert verdict["env"]["ENGINE_OUTCOMES"] == " ".join(
            f"${{{{ steps.{step['id']}.outcome }}}}" for step in engines
        ), f"{name}: the verdict does not read every engine step's outcome"
        assert verdict["env"]["REAPED"] == "${{ steps.disarm.outputs.reaped == 'true' }}"
        for step in steps:
            gate = str(step.get("if") or "") + yaml.safe_dump(step.get("env") or {})
            for engine in engines:
                assert f"steps.{engine['id']}.conclusion" not in gate, (
                    f"{name}: {step.get('name')} reads a tolerated step's conclusion"
                )

        run = str(verdict["run"])
        for outcomes, reaped, code in (
            ("success skipped skipped", "false", 0),
            ("skipped skipped success", "false", 0),
            ("skipped skipped skipped", "false", 0),  # a refused cell ran no engine
            ("  ", "false", 0),  # a job that never reached its engine steps
            ("skipped skipped failure", "true", 0),  # the reap
            ("skipped skipped failure", "false", 1),
            ("failure skipped skipped", "false", 1),
            ("skipped cancelled skipped", "false", 1),
            ("skipped skipped failure", "", 1),
            ("skipped skipped failure", "True", 1),  # only the literal expression value
        ):
            done = _conclude_the_cell(run, outcomes, reaped)
            assert done.returncode == code, (name, outcomes, reaped, done.stdout, done.stderr)
            assert ("::error::" in done.stdout) == (code == 1), (name, outcomes, reaped)


def test_the_cell_artifact_ships_only_the_cells_own_event_directory() -> None:
    """The upload's `data` entry is scoped to the matrix event directory.

    Everything a cell legitimately produces lives under its own
    `data/cases/<court>/<docket>/events/<event_id>/`; the rest of the checkout is
    the cell's stale view of run-start `main`, and shipping it hands collect a
    tree whose pre-existing files may have been advanced by the deterministic
    writers while the matrix ran. Collect's union refuses those stale copies, but
    the refusal path should be the backstop, not the diet: a bare `data` entry
    here reopens the wholesale shipment.

    The `status.json` entry is load-bearing beyond its content: upload-artifact
    roots the archive at the matched paths' common ancestor, and a file at the
    workspace root pins that ancestor to the root — drop it and the deep data/
    path loses its prefix inside the artifact, the collect union finds no
    `data/` at every cell, and (because a missing source is tolerated for
    early-dead cells) the run collects a silent, empty union rather than failing.
    """
    scoped = "data/cases/${{ matrix.court }}/${{ matrix.docket }}/events/${{ matrix.event_id }}"
    for name, job_name in ENGINE_WATCHDOG_CELL_JOBS.items():
        steps = _load(name)["jobs"][job_name]["steps"]
        upload = next(s for s in steps if s.get("name") == "Upload cell output")
        entries = [
            line.strip() for line in str(upload["with"]["path"]).splitlines() if line.strip()
        ]
        assert entries == ["status.json", scoped, ENGINE_WATCHDOG_DIR], (
            f"{name}: the cell artifact must carry exactly the status file, the "
            f"matrix-scoped event directory, and the watchdog bundle; got {entries}"
        )


REPRO_SCENARIO = "codex-application-repro"
#: The repro leg's job cap: the cell jobs' own, since the leg runs a real
#: evaluate cell under the same engine deadline.
REPRO_JOB_TIMEOUT_MINUTES = 70


def test_the_repro_leg_runs_under_the_cells_engine_deadline() -> None:
    """The repro leg reproduces a production cell, bound and all.

    Its engine step reads the same engine deadline the cells do, its watchdog
    fires the cells' margin and completion extension earlier, and its job cap
    leaves the tail room after the deadline — raised for this leg alone, because
    a cap this long on the boot probes would turn a hung smoke into an hour of
    billed silence.
    """
    job = _load("integration-test.yml")["jobs"]["scenario"]
    steps = job["steps"]
    arm = next(s for s in steps if s.get("name") == "Arm the engine watchdog")
    assert REPRO_SCENARIO in str(arm.get("if"))
    assert "WATCHDOG_DEADLINE_S" not in arm["env"], "the repro deadline is a second literal"
    assert arm["env"]["DEADLINE_MARGIN_S"] == str(ENGINE_DEADLINE_MARGIN_S)
    assert arm["env"]["COMPLETION_EXTENSION_S"] == str(ENGINE_COMPLETION_EXTENSION_S)
    assert ENGINE_CELL_DEADLINE_ARITHMETIC in str(arm["run"])
    assert ENGINE_EXTENSION_HANDOVER in str(arm["run"])
    engine = next(
        s
        for s in steps
        if str(s.get("uses") or "").startswith("openai/codex-action@")
        and REPRO_SCENARIO in str(s.get("if"))
    )
    assert engine["timeout-minutes"] == ENGINE_DEADLINE_STEP_TIMEOUT
    assert ENGINE_DEADLINE_MINUTES + CELL_JOB_OVERHEAD_MINUTES < REPRO_JOB_TIMEOUT_MINUTES
    cap = str(job["timeout-minutes"])
    assert f"'{REPRO_SCENARIO}' && {REPRO_JOB_TIMEOUT_MINUTES} ||" in cap, (
        f"the repro leg's job cap is not {REPRO_JOB_TIMEOUT_MINUTES}: {cap}"
    )


def test_the_repro_leg_reports_its_two_halves_separately() -> None:
    """Work done, and step concluded, are different questions with different fixes.

    The whole finding this leg was retuned around is that the two can disagree:
    the agent completes and the step does not. A verdict that collapsed them
    would report the next regression as "the leg went red" without saying which
    half broke, which is the reading the retune exists to make possible. The
    output half is counted against the same `cell-outputs` list the watchdog's
    sentinel waits on, so the leg and the reaper cannot disagree about what
    "complete" means.
    """
    steps = _load("integration-test.yml")["jobs"]["scenario"]["steps"]
    verdict = next(
        s for s in steps if str(s.get("name") or "").startswith("Assert the repro cell ran")
    )
    run = str(verdict["run"])
    assert "uv run fedcourts cell-outputs --role evaluate" in run, (
        "the leg counts outputs by a rule of its own rather than the sentinel's"
    )
    for half in ("codex-application-repro outputs:", "codex-application-repro step:"):
        assert half in run, f"the leg does not report {half!r}"
    # It must report on a *failed* engine step too — that is the case whose
    # halves matter most, and an implicit `success()` would skip it silently.
    # `!cancelled()` rather than `always()`: a cancelled leg has nothing to read,
    # and one cancelled during setup would add a misleading second error to an
    # already-red run.
    assert "!cancelled()" in str(verdict.get("if"))
    assert "steps.repro_disarm.outputs.reaped" in str(verdict.get("env", {}))


# The one condition every engine-actions-smoke step is gated on. A leg whose
# steps are gated on something subtly different runs nothing and reports
# green, which is the vacuous pass the scenario exists to replace.
#
# Two scenarios share those steps, so the condition names both: the boot probe
# and the tool probe drive the same invocation blocks with a different prompt.
# One term, with no `||` of its own, so it composes with an engine clause or a
# longer disjunction without parentheses a condition reader would have to parse.
PROBE_SCENARIO = (
    """contains(fromJSON('["engine-actions-smoke", "engine-tool-smoke"]'), matrix.scenario)"""
)
ACTIONS_SMOKE_IF = f"${{{{ {PROBE_SCENARIO} }}}}"
ACTIONS_SMOKE_ENGINES = ("claude-code", "codex", "gemini")


_GEMINI_SETTINGS = re.compile(r"(\{\"tools\":\{[^}]*\},\"context\":\{\"fileFiltering\".*?\]\}\}\})")


def _gemini_settings_literal(name: str) -> str:
    """The one `.gemini/settings.json` literal a workflow writes."""
    found = {
        match.group(1)
        for block in _joined_run_blocks(name)
        for match in _GEMINI_SETTINGS.finditer(block)
    }
    assert len(found) == 1, f"{name}: expected one gemini settings literal, found {len(found)}"
    return found.pop()


def _actions_smoke_steps() -> list[dict[str, Any]]:
    job = _load("integration-test.yml")["jobs"]["scenario"]
    return [
        step
        for step in job["steps"]
        if "engine-actions-smoke" in str(step.get("if") or "")
        and "engine-smoke'" not in str(step.get("if") or "")
    ]


def test_a_cells_three_engines_are_handed_the_same_kickoff() -> None:
    """The kickoff is one contract, hand-copied three times.

    The cell identifiers and the paths a cell must find ride in the kickoff
    text rather than in the env, because an engine may sanitize the shell —
    so the kickoff *is* the contract's delivery channel, and three engines
    given three different ones are three different processes answering three
    different questions. The digest cannot catch that: it hashes the prompt
    template and the resolved registry config, and the kickoff is neither.
    Each engine carries the text under its own key (an action input for
    claude and codex, a step env var for gemini), so the three are literally
    separate copies and drift is an ordinary editing slip.
    """
    for name, job_name in ENGINE_WATCHDOG_CELL_JOBS.items():
        steps = _load(name)["jobs"][job_name]["steps"]
        kickoffs = {
            str(step.get("name")): str(
                (step.get("with") or {}).get("prompt") or (step.get("env") or {}).get("PROMPT")
            )
            for i, step in enumerate(steps)
            if i in _engine_step_indices(steps)
        }
        assert len(kickoffs) == 3, f"{name}: expected three engine steps, got {sorted(kickoffs)}"
        for step_name, text in kickoffs.items():
            # Non-vacuity: a renamed input would leave three absent kickoffs,
            # which are equal to each other and prove nothing. The identifier
            # block is what makes each one a cell contract at all.
            assert "COURT_ID=" in text, (
                f"{name}: {step_name} carries no identifier block — the kickoff is "
                "absent or has moved to another key, and comparing three of those "
                "would pass having compared nothing"
            )
        assert len(set(kickoffs.values())) == 1, (
            f"{name}: the three engine steps carry different kickoff text — "
            f"{ {k: len(v) for k, v in kickoffs.items()} }; an edit reached some "
            "engines and not others, and no digest would show it"
        )
        # The record directory is the predict cell's contract alone: an
        # evaluate cell's staged inputs are not one directory, and the local
        # runner's mirror branches on exactly this. Pinned per workflow so the
        # YAML cannot drop the line while the Python-side test stays green.
        names_record = "record/" in next(iter(kickoffs.values()))
        assert names_record == (name == "run-predict.yml"), (
            f"{name}: the kickoff {'names' if names_record else 'does not name'} the "
            "case-level record directory; that line belongs to the predict cell and "
            "to no other"
        )


# The claude-code-action inputs that decide how a Claude cell signs in: the
# bound environment's federation variables, and no key, which the action would
# prefer to federation.
CLAUDE_AUTH_INPUTS = {
    "anthropic_federation_rule_id": "${{ vars.ANTHROPIC_FEDERATION_RULE_ID }}",
    "anthropic_organization_id": "${{ vars.ANTHROPIC_ORGANIZATION_ID }}",
    "anthropic_service_account_id": "${{ vars.ANTHROPIC_SERVICE_ACCOUNT_ID }}",
    "anthropic_workspace_id": "${{ vars.ANTHROPIC_WORKSPACE_ID }}",
}


def test_no_workflow_names_the_anthropic_key() -> None:
    """Every Claude caller federates, so no job reads the key secret: a secret a
    job names reaches its runner at job start, where an injected cell could
    recover it."""
    workflows = Path(__file__).resolve().parent.parent / ".github"
    for path in sorted(
        [*workflows.glob("workflows/*.yml"), *workflows.glob("actions/*/action.yml")]
    ):
        text = path.read_text()
        assert "anthropic_api_key" not in text.lower(), path.name


def test_the_claude_cells_sign_in_by_federation() -> None:
    """Both cell lanes carry the same sign-in, in a job that can mint its token.

    The action fetches the job's GitHub OIDC token for the exchange, so the job
    must hold `id-token: write`; and no input, step-level or job-level env may
    put a key in front of federation.
    """
    for name, job_name in (("run-predict.yml", "predict"), ("run-evaluate.yml", "evaluate")):
        job = _load(name)["jobs"][job_name]
        assert job["permissions"].get("id-token") == "write", name
        assert "ANTHROPIC_API_KEY" not in (job.get("env") or {}), name
        assert "ANTHROPIC_API_KEY" not in (_load(name).get("env") or {}), name
        steps = [
            step
            for step in job["steps"]
            if str(step.get("uses") or "").startswith("anthropics/claude-code-action@")
        ]
        assert len(steps) == 1, f"{name}: expected one claude-code-action step"
        (step,) = steps
        auth = {k: v for k, v in step["with"].items() if k in CLAUDE_AUTH_INPUTS}
        assert auth == CLAUDE_AUTH_INPUTS, f"{name}: the Claude cell's sign-in drifted"
        assert "anthropic_api_key" not in step["with"], name
        assert "claude_code_oauth_token" not in step["with"], name
        assert "ANTHROPIC_API_KEY" not in (step.get("env") or {}), name


# The federated sign-in every Codex step takes: codex-action's own, which
# starts the Responses API proxy under the bound environment's three OpenAI
# federation variables. No step passes a key, and none passes anything a
# release could read as leave to sign in another way.
CODEX_OIDC_INPUTS = {
    "github-oidc": "true",
    "oidc-audience": "${{ vars.OPENAI_WIF_AUDIENCE }}",
    "identity-provider-id": "${{ vars.OPENAI_IDENTITY_PROVIDER_ID }}",
    "service-account-id": "${{ vars.OPENAI_SERVICE_ACCOUNT_ID }}",
}
CODEX_OTHER_SIGN_INS = ("openai-api-key", "responses-api-endpoint")


def _codex_action_sites(name: str) -> list[tuple[str, dict[str, Any], list[dict[str, Any]], int]]:
    """Every codex-action step of a workflow, with its job, siblings and place."""
    return [
        (job_name, job, job.get("steps") or [], index)
        for job_name, job in _load(name)["jobs"].items()
        for index, step in enumerate(job.get("steps") or [])
        if str(step.get("uses") or "").startswith("openai/codex-action@")
    ]


def test_every_codex_action_cell_signs_in_through_the_action() -> None:
    """Each codex-action step that runs a turn takes the action's own sign-in.

    The step passes the three federation variables as the action's OIDC
    inputs and no key, in a job that may mint an OIDC token; it runs codex as
    the separate account `codex-user-setup` provisioned, which is what keeps
    the agent out of the proxy's memory; and no local step stands between the
    workflow and the action's sign-in. A sign-in that fails ends the engine
    step, which the cell workflows tolerate, and the job fails at its verdict
    step.
    """
    seen = 0
    for name in ("run-predict.yml", "run-evaluate.yml", "integration-test.yml"):
        assert "codex-federation" not in (WORKFLOWS / name).read_text(), name
        for job_name, job, steps, index in _codex_action_sites(name):
            step = steps[index]
            inputs = step["with"]
            if "prompt" not in inputs:
                continue
            seen += 1
            where = f"{name}:{job_name}:{step.get('id')}"
            assert job["permissions"].get("id-token") == "write", where
            assert {k: inputs.get(k) for k in CODEX_OIDC_INPUTS} == CODEX_OIDC_INPUTS, where
            for other in CODEX_OTHER_SIGN_INS:
                assert other not in inputs, where
            assert "OPENAI_API_KEY" not in (step.get("env") or {}), where
            assert inputs["safety-strategy"] == "unprivileged-user", where
            setups = [
                earlier
                for earlier in steps[:index]
                if earlier.get("uses") == "./.github/actions/codex-user-setup"
                and str(earlier["if"]).strip("${} ") in str(step["if"])
            ]
            assert len(setups) == 1, f"{where}: no single account setup precedes it"
            assert setups[0]["with"]["codex-user"] == inputs["codex-user"], where
    assert seen == 4, f"expected four codex-action cell steps, found {seen}"


def test_every_bare_cli_codex_step_signs_in_through_the_action() -> None:
    """A step that runs codex through the runner seam takes its sign-in from
    codex-action too, called with no prompt.

    The back-test's replay steps and the engine-smoke cascade hand the seam
    the proxy's port. Each lane has one prompt-less codex-action step, which
    starts the proxy and launches nothing: it passes the OIDC inputs and no
    key, installs the version `engine-cli` resolved, keeps its home apart
    from any cell's, and does not drop the runner's sudo. The step after it
    reads the port from the file the proxy announces itself in, under the
    same condition, and the lockfile's CLI is installed after both, since
    npm refuses the action's global install over a link already there. The
    merits scan names no OpenAI key either: no lane holds one.
    """
    lanes = {
        "run-backtest.yml": ("backtest", "codex-pin", "codex-sign-in", "codex-proxy", 3),
        "integration-test.yml": (
            "scenario",
            "cascade-codex-pin",
            "cascade-codex-sign-in",
            "cascade-codex-proxy",
            1,
        ),
    }
    for name, (job_name, pin_id, sign_in_id, port_id, expected) in lanes.items():
        job = _load(name)["jobs"][job_name]
        steps = job["steps"]
        assert job["permissions"].get("id-token") == "write", name
        prompt_less = [
            index
            for found, _job, _steps, index in _codex_action_sites(name)
            if found == job_name and "prompt" not in steps[index]["with"]
        ]
        assert len(prompt_less) == 1, f"{name}: {len(prompt_less)} prompt-less codex-action steps"
        (at,) = prompt_less
        pin, sign_in, port_step = steps[at - 1], steps[at], steps[at + 1]
        assert (pin.get("id"), sign_in.get("id"), port_step.get("id")) == (
            pin_id,
            sign_in_id,
            port_id,
        ), name
        assert pin["uses"] == "./.github/actions/engine-cli", name
        assert pin["with"] == {"engine": "codex"}, name
        assert pin.get("if") == sign_in.get("if") == port_step.get("if"), name
        for step in (pin, sign_in, port_step):
            assert "continue-on-error" not in step, name
        inputs = sign_in["with"]
        assert {k: inputs.get(k) for k in CODEX_OIDC_INPUTS} == CODEX_OIDC_INPUTS, name
        assert {k: v for k, v in inputs.items() if k not in CODEX_OIDC_INPUTS} == {
            "allow-bot-users": "fedcourtsai-data[bot],fedcourtsai-dispatch[bot]",
            "codex-version": f"${{{{ steps.{pin_id}.outputs.version }}}}",
            "codex-home": "${{ runner.temp }}/codex-sign-in",
            "safety-strategy": "unsafe",
        }, name
        assert "env" not in sign_in, name
        read = str(port_step["run"])
        assert '"$RUNNER_TEMP/codex-sign-in/${GITHUB_RUN_ID}.json"' in read, name
        assert 'echo "port=$port" >> "$GITHUB_OUTPUT"' in read, name
        assert "exit 0" not in read, name
        installs = [
            index
            for index, step in enumerate(steps)
            if step.get("uses") == "./.github/actions/engine-cli"
            and str((step.get("with") or {}).get("install-codex", "false")) != "false"
        ]
        assert installs and min(installs) > at + 1, f"{name}: codex is installed before the sign-in"
        port = f"${{{{ steps.{port_id}.outputs.port }}}}"
        cells = [
            (index, step)
            for index, step in enumerate(steps)
            if "FEDCOURTS_CODEX_PROXY_PORT" in (step.get("env") or {})
        ]
        assert len(cells) == expected, f"{name}: {len(cells)} codex step(s) given the port"
        for index, step in cells:
            where = f"{name}:{step.get('name')}"
            assert at + 1 < index, where
            assert step["env"]["FEDCOURTS_CODEX_PROXY_PORT"] == port, where
            assert "OPENAI_API_KEY" not in step["env"], where


def test_no_workflow_or_action_names_the_openai_key() -> None:
    """No workflow and no composite action reads an OpenAI key, as a secret or
    as an environment name, so there is none for an environment to hold and no
    sign-in a Codex step could take in place of the federated one."""
    for path in [*sorted(WORKFLOWS.glob("*.yml")), *sorted(ACTIONS.rglob("*.yml"))]:
        text = path.read_text()
        assert "OPENAI_API_KEY" not in text, path.name
        assert not re.search(r"secrets\.[A-Z0-9_]*(OPENAI|CODEX)", text), path.name


def test_no_workflow_starts_a_codex_sign_in_of_its_own() -> None:
    """codex-action's sign-in is the only one: no composite action starts a
    Responses API proxy, and every codex-action step, with a prompt or
    without, passes the OIDC inputs, so none can reuse a proxy another step
    started or take a key."""
    assert not (ACTIONS / "codex-federation").exists()
    for path in [*sorted(ACTIONS.rglob("*.yml")), *sorted(WORKFLOWS.glob("*.yml"))]:
        assert "responses-api-proxy" not in path.read_text(), path
    for path in sorted(ACTIONS.rglob("*.yml")):
        assert "openai/codex-action@" not in path.read_text(), path
    seen = 0
    for path in sorted(WORKFLOWS.glob("*.yml")):
        for job_name, _job, steps, index in _codex_action_sites(path.name):
            seen += 1
            inputs = steps[index]["with"]
            where = f"{path.name}:{job_name}"
            assert {k: inputs.get(k) for k in CODEX_OIDC_INPUTS} == CODEX_OIDC_INPUTS, where
            for other in CODEX_OTHER_SIGN_INS:
                assert other not in inputs, where
    assert seen == 6, f"expected six codex-action steps, found {seen}"


RUNNER_FEDERATION_ENV = {
    "ANTHROPIC_FEDERATION_RULE_ID": (
        "${{ steps.claude-federation.outputs.token-file != '' "
        "&& vars.ANTHROPIC_FEDERATION_RULE_ID || '' }}"
    ),
    "ANTHROPIC_ORGANIZATION_ID": (
        "${{ steps.claude-federation.outputs.token-file != '' "
        "&& vars.ANTHROPIC_ORGANIZATION_ID || '' }}"
    ),
    "ANTHROPIC_SERVICE_ACCOUNT_ID": (
        "${{ steps.claude-federation.outputs.token-file != '' "
        "&& vars.ANTHROPIC_SERVICE_ACCOUNT_ID || '' }}"
    ),
    "ANTHROPIC_WORKSPACE_ID": (
        "${{ steps.claude-federation.outputs.token-file != '' "
        "&& vars.ANTHROPIC_WORKSPACE_ID || '' }}"
    ),
    "ANTHROPIC_IDENTITY_TOKEN_FILE": "${{ steps.claude-federation.outputs.token-file }}",
    "ANTHROPIC_CONFIG_DIR": "${{ steps.claude-federation.outputs.config-dir }}",
    "ANTHROPIC_PROFILE": (
        "${{ steps.claude-federation.outputs.token-file != '' && 'default' || '' }}"
    ),
}


def test_the_engine_smoke_names_its_cell_once_and_fences_a_rehearsal() -> None:
    """One step decides the smoke cell's predictor, and a rehearsal is fenced.

    The MCP sidecar, the MCP client config and the cascade all read the naming
    step's outputs, so the three cannot disagree about which actor the cell is.
    The naming step refuses a district docket unless the dispatch selected
    `engine-smoke`, so a run the promotion gate counts cannot have run trial
    cells in the Court's place. And the rehearsal arm of the cascade step sends
    the command's output to runner files rather than the run log, where the
    Court's arm tees it.
    """
    job = _load("integration-test.yml")["jobs"]["scenario"]
    steps = job["steps"]
    named = {step.get("name"): step for step in steps}
    naming = named["Name the smoke cell's predictor"]
    assert naming.get("id") == "smoke_cell"
    assert naming["env"]["SELECTION"] == "${{ needs.plan.outputs.selection }}"
    script = naming["run"]
    guard = script.index('[ "$COURT" != scotus ] && [ "$SELECTION" != engine-smoke ]')
    assert guard < script.index("GITHUB_OUTPUT"), "the refusal precedes any output"
    assert "predictor=%s-baseline\\nrehearse=\\n" in script
    assert "predictor=%s-trial\\nrehearse=--rehearse-trial\\n" in script

    predictor = "${{ steps.smoke_cell.outputs.predictor }}"
    cascade = named["Run one real-engine cascade cell over the service sidecar"]
    assert cascade["env"]["PREDICTOR"] == predictor
    assert cascade["env"]["REHEARSE"] == "${{ steps.smoke_cell.outputs.rehearse }}"
    readers = [
        step
        for step in steps
        if predictor in (step.get("with") or {}).values()
        or predictor in (step.get("env") or {}).values()
    ]
    assert len(readers) == 3, "the sidecar, the client config and the cascade read one name"
    assert steps.index(naming) < min(steps.index(step) for step in readers)

    run = cascade["run"]
    rehearsal, court_arm = run.split("\nelse\n", 1)
    rehearsal = rehearsal[rehearsal.index('if [ -n "$REHEARSE" ]; then') :]
    assert '"${cell[@]}" > cascade-output.log 2> cascade-stderr.log' in rehearsal
    assert "tee" not in rehearsal, "a rehearsal's transcript never reaches the run log"
    assert '"${cell[@]}" | tee cascade-output.log' in court_arm

    assert "needs.plan.outputs.court != 'scotus'" in job["timeout-minutes"]


def test_the_runner_driven_claude_cells_sign_in_by_federation() -> None:
    """The back-test's replays and the engine-smoke cascade federate like the cells.

    Each starts the `claude-federation` action before its engine step, handing
    it the two identifiers it refuses to start without, in a job that can mint
    the OIDC token; hands the engine step the federated sign-in and no key; and
    stops the refresh after the engine step whatever its outcome.
    """
    rule_env = {
        "ANTHROPIC_FEDERATION_RULE_ID": "${{ vars.ANTHROPIC_FEDERATION_RULE_ID }}",
        "ANTHROPIC_ORGANIZATION_ID": "${{ vars.ANTHROPIC_ORGANIZATION_ID }}",
    }
    cases = (
        (
            "run-backtest.yml",
            "backtest",
            ("Run the cert back-test", "Run the merits back-test"),
        ),
        (
            "integration-test.yml",
            "scenario",
            ("Run one real-engine cascade cell over the service sidecar",),
        ),
    )
    for name, job_name, engine_steps in cases:
        job = _load(name)["jobs"][job_name]
        assert job["permissions"].get("id-token") == "write", name
        steps = job["steps"]
        uses = [
            index
            for index, step in enumerate(steps)
            if step.get("uses") == "./.github/actions/claude-federation"
        ]
        assert len(uses) == 2, f"{name}: expected one start and one stop"
        start, stop = (steps[index] for index in uses)
        assert start.get("id") == "claude-federation", name
        assert "with" not in start, f"{name}: the start step runs the action's default mode"
        assert start.get("env") == rule_env, f"{name}: the start step needs the rule's ids"
        assert "vars." not in str(start["if"]), f"{name}: a missing rule must fail, not skip"
        assert stop["with"] == {"mode": "stop"}, name
        assert str(stop["if"]).replace("${{ ", "").startswith("always()"), name
        by_name = {str(step.get("name")): index for index, step in enumerate(steps)}
        for step_name in engine_steps:
            index = by_name[step_name]
            assert uses[0] < index < uses[1], f"{name}: {step_name} runs outside the sign-in"
            env = steps[index]["env"]
            auth = {key: value for key, value in env.items() if key in RUNNER_FEDERATION_ENV}
            assert auth == RUNNER_FEDERATION_ENV, f"{name}: {step_name}'s Claude sign-in drifted"
            assert "ANTHROPIC_API_KEY" not in env, f"{name}: {step_name} names the key"


def test_the_action_path_smoke_invokes_each_engine_the_way_the_cells_do() -> None:
    """The `engine-actions-smoke` legs run the cells' own invocation surfaces.

    The scenario claims only that each engine still *accepts* the block a cell
    sends it — the layer the engine smoke never traverses, since that leg
    drives the bare CLI through the runner. The claim is worth exactly the
    fidelity of the blocks, so the pins live here: the two actions at the same
    shas the cells use (the codex `with:` inputs are compared value by value
    above), gemini through the same CLI call `run-predict` makes, and every
    step gated on one spelling of one condition so a leg cannot go green
    having invoked nothing.
    """
    steps = _actions_smoke_steps()
    assert steps, "the engine-actions-smoke scenario has no steps at all"
    for step in steps:
        condition = str(step["if"])
        # The deadline bracket's disarm is the one `always()` member: an
        # invocation that failed or timed out must still stand its watchdog
        # down. It invokes nothing, so it cannot make the leg vacuously green.
        if step.get("name") == "Disarm the engine deadline for the boot probe":
            assert condition == f"${{{{ always() && {PROBE_SCENARIO} }}}}"
            continue
        per_engine = [
            f"${{{{ {PROBE_SCENARIO} && matrix.engine == '{engine}' }}}}"
            for engine in ACTIONS_SMOKE_ENGINES
        ]
        assert condition == ACTIONS_SMOKE_IF or condition in per_engine, (
            f"unexpected engine-actions-smoke condition: {condition!r}"
        )

    by_id = {step.get("id"): step for step in steps}

    # Claude: the cells' action at the cells' sha, with the inputs that decide
    # how it runs. `github_token` is the one deliberate deviation — the cells
    # mint an App token for the agent's issue comment, and a probe must not —
    # so it is pinned to the job token rather than left free.
    claude = by_id["actions_smoke_claude"]
    cell_claude = next(
        step
        for step in _load("run-predict.yml")["jobs"]["predict"]["steps"]
        if str(step.get("uses") or "").startswith("anthropics/claude-code-action@")
    )
    assert claude["uses"] == cell_claude["uses"], (
        "the action-path smoke pins a different claude-code-action than the cells"
    )
    assert claude["with"]["allowed_bots"] == cell_claude["with"]["allowed_bots"]
    for auth_input in CLAUDE_AUTH_INPUTS:
        assert claude["with"][auth_input] == cell_claude["with"][auth_input], (
            f"the action-path smoke signs in differently from the cells ({auth_input}), "
            "so a green smoke would not rehearse the cells' sign-in"
        )
    assert claude["with"]["settings"] == cell_claude["with"]["settings"]
    assert claude["with"]["github_token"] == "${{ github.token }}", (
        "the smoke must hand claude-code-action the job's read-capped token: "
        "omitting it triggers the action's OIDC fallback, which mints an "
        "installation token defaulting to contents/issues/pull-requests write"
    )
    # The args the cells pass, minus the model (resolved per engine below).
    cell_args = {
        line.strip()
        for line in str(cell_claude["with"]["claude_args"]).splitlines()
        if line.strip() and not line.strip().startswith("--model")
    }
    smoke_args = {
        line.strip()
        for line in str(claude["with"]["claude_args"]).splitlines()
        if line.strip() and not line.strip().startswith("--model")
    }
    assert smoke_args == cell_args, (
        f"claude_args drifted between the cell and the smoke: {sorted(smoke_args ^ cell_args)}"
    )

    # Gemini has no pinned action (the upstream one `uses:` unpinned actions),
    # so its production invocation is the CLI call the cells' gemini step makes
    # through `scripts/gemini-cell.sh` — which this leg runs too, so the probe
    # reproduces the invocation flag for flag and the wrapper around it.
    gemini = by_id["actions_smoke_gemini"]
    cell_gemini = next(
        step
        for step in _load("run-predict.yml")["jobs"]["predict"]["steps"]
        if str(step.get("name") or "") == "Predict with Gemini"
    )
    script = (REPO_ROOT / GEMINI_CELL_SCRIPT).read_text()
    assert script.count(GEMINI_INVOCATION) == 1, (
        "the cell's gemini invocation moved out of its script; this test's expectation is stale"
    )
    for step in (cell_gemini, gemini):
        run = " ".join(str(step["run"]).split())
        assert f'cp {GEMINI_CELL_SCRIPT} "$RUNNER_TEMP/gemini-cell.sh"' in run
        assert 'bash "$RUNNER_TEMP/gemini-cell.sh" predict "$PREDICTOR_ID"' in run, (
            f"{step['name']} does not run the cells' gemini script as a predict cell"
        )
    # Nothing calls the CLI around the script, where a second copy of the
    # invocation could drift from the one the cells and the probe share.
    for path in sorted(WORKFLOWS.glob("*.yml")):
        assert "gemini --yolo" not in path.read_text(), (
            f"{path.name} invokes gemini directly rather than through {GEMINI_CELL_SCRIPT}"
        )
    # The settings file is part of what gemini is invoked *with* — the CLI
    # reads it at startup and `mcp-config --base-settings` merges over it — and
    # its schema has twice produced a silent no-op from a wrong namespace, so a
    # probe sending a trimmed one would certify a configuration the cells do
    # not run. One literal, compared whole, across the cell step and the
    # workflow step both engine legs share.
    settings = _gemini_settings_literal("integration-test.yml")
    assert settings == _gemini_settings_literal("run-predict.yml"), (
        "the gemini settings literal drifted between the cell step and the "
        "integration workflow's — that file is part of the invocation surface"
    )
    assert settings == _gemini_settings_literal("run-evaluate.yml"), (
        "the evaluate cell's gemini settings literal differs from the predict "
        "cell's — a judge refused the record files a predictor may read falls "
        "back to shell reads its retrieval log does not show as file reads"
    )
    assert (
        gemini["env"]["GEMINI_CLI_TRUST_WORKSPACE"]
        == (cell_gemini["env"]["GEMINI_CLI_TRUST_WORKSPACE"])
    )
    assert gemini["env"]["GEMINI_API_KEY"] == cell_gemini["env"]["GEMINI_API_KEY"]

    # Each engine's key reaches only its own leg: the step conditions above
    # already partition them, and no leg may carry a second engine's secret.
    for engine, step in (
        ("claude-code", claude),
        ("codex", by_id["actions_smoke_codex"]),
        ("gemini", gemini),
    ):
        rendered = yaml.safe_dump(step)
        for other, secret in (
            ("claude-code", "ANTHROPIC_API_KEY"),
            ("codex", "OPENAI_API_KEY"),
            ("gemini", "GEMINI_API_KEY"),
        ):
            if other == engine:
                continue
            assert secret not in rendered, f"the {engine} leg carries {other}'s key"


def test_the_action_path_smoke_probes_the_model_a_cell_would_run() -> None:
    """The probe resolves its model from the package, and that is the model a
    cell resolves too.

    A literal here would drift the day an engine's default moves, leaving the
    smoke certifying an invocation production no longer makes. So the step
    reads `DEFAULT_MODELS`, and this holds the other half of that equivalence:
    the baseline predictors pin no override, so `DEFAULT_MODELS` *is* what the
    predict matrix resolves into their cells. If one ever takes an override,
    the smoke has to follow it rather than this assertion being deleted.
    """
    predictors = yaml.safe_load((REPO_ROOT / "config" / "predictors.yaml").read_text())
    baselines = {
        entry["engine"]: entry
        for entry in predictors["predictors"]
        if entry["id"] in {"claude-baseline", "codex-baseline", "gemini-baseline"}
    }
    assert set(baselines) == set(ACTIONS_SMOKE_ENGINES)
    for engine, entry in baselines.items():
        assert entry.get("model") is None, (
            f"{entry['id']} pins model {entry['model']!r}, so a cell of this engine no "
            f"longer runs DEFAULT_MODELS[{engine!r}] — the action-path smoke's model "
            f"resolution must follow the registry override instead"
        )

    (resolve,) = [step for step in _actions_smoke_steps() if step.get("id") == "cell"]
    run = " ".join(str(resolve["run"]).split())
    assert "from fedcourtsai.pricing import DEFAULT_MODELS" in run
    for engine in ACTIONS_SMOKE_ENGINES:
        assert f"{engine})" in run, f"the resolve step names no cell identity for {engine}"
    # The resolved value rides into an action's `with:` block, so it is
    # shape-screened before it becomes a step output.
    assert "*[!a-zA-Z0-9.-]*" in run
    # And every engine's invocation reads it, rather than one of them keeping
    # a literal that the resolve step's existence would then hide.
    readers = {
        str(step.get("id"))
        for step in _actions_smoke_steps()
        if "steps.cell.outputs.model" in yaml.safe_dump(step)
    }
    assert readers >= {
        "actions_smoke_claude",
        "actions_smoke_codex",
        "actions_smoke_gemini",
    }, f"an invocation does not read the resolved model: {sorted(readers)}"


TOOL_SMOKE_IF = "${{ matrix.scenario == 'engine-tool-smoke' }}"


def test_the_tool_probe_refuses_any_environment_but_the_read_only_one(tmp_path: Path) -> None:
    """The tool probe's agent reads search results, so it runs only under `prod`.

    The boot probe may run under `staging` because its input is a fixed word.
    The tool probe shares its invocation blocks, which hand the agent the
    job's environment, and reads text nobody here wrote, so the same shape
    under `staging` would sit one OIDC exchange from a write-capable role.
    The refusal is the control: the job's first step, on the expression the
    job binds, failing before an engine is installed or a key is read.
    """
    job = _load("integration-test.yml")["jobs"]["scenario"]
    guard = job["steps"][0]
    assert guard["name"] == "Refuse the tool probe outside the read-only environment"
    assert guard["if"] == TOOL_SMOKE_IF
    assert set(guard["env"]) == {"BOUND_ENVIRONMENT"}
    assert guard["env"]["BOUND_ENVIRONMENT"] == job["environment"]
    script = tmp_path / "guard.sh"
    script.write_text(str(guard["run"]))
    for bound, refused in (("prod", False), ("staging", True), ("", True), ("feature", True)):
        result = subprocess.run(
            ["bash", str(script)],
            env={"PATH": os.environ["PATH"], "BOUND_ENVIRONMENT": bound},
            capture_output=True,
            text=True,
            check=False,
        )
        assert (result.returncode != 0) == refused, (bound, result.stdout)


def test_the_tool_probe_is_judged_from_the_captured_log_and_only_on_its_own_legs() -> None:
    """The verdict reads the harness's retrieval log, after the capture wrote it.

    A boot probe is asked for no tools, so the assertion must not run on its
    legs (it would fail every gate run), and it must not be tolerant on the
    tool probe's (a missing tool is the leg's whole finding).
    """
    steps = _load("integration-test.yml")["jobs"]["scenario"]["steps"]
    names = [str(step.get("name")) for step in steps]
    verdict = steps[names.index("Assert the tool probe reached every kind of tool")]
    assert names.index(ACTIONS_SMOKE_CAPTURE_STEP) < names.index(verdict["name"])
    assert verdict["if"] == TOOL_SMOKE_IF
    assert "continue-on-error" not in verdict
    run = " ".join(str(verdict["run"]).split())
    assert "set -euo pipefail" in run
    assert 'uv run fedcourts tool-probe-check --log "$log"' in run
    capture = steps[names.index(ACTIONS_SMOKE_CAPTURE_STEP)]
    assert verdict["env"]["CAPTURE_ROOT"] == capture["env"]["FEDCOURTS_DATA_ROOT"]
    # The prompt both probes are handed is chosen by the leg's scenario and by
    # nothing a dispatcher types.
    choose = steps[names.index("Choose the probe's prompt")]
    assert set(choose["env"]) == {"SCENARIO"}
    assert choose["env"]["SCENARIO"] == "${{ matrix.scenario }}"
    for step_id in ("actions_smoke_claude", "actions_smoke_codex"):
        (step,) = [s for s in steps if s.get("id") == step_id]
        assert step["with"]["prompt"] == "${{ steps.probe.outputs.prompt }}"
    (gemini,) = [s for s in steps if s.get("id") == "actions_smoke_gemini"]
    assert gemini["env"]["PROMPT"] == "${{ steps.probe.outputs.prompt }}"


ACTIONS_SMOKE_CAPTURE_STEP = "Assert the cells' usage and retrieval capture parses the probe's log"
# The engine-to-log flags the cells' capture tail passes, each naming the env
# var it reads. Shared by the cell steps and the probe, so a source the cells
# move to cannot leave the probe parsing a log nothing reads.
CAPTURE_SOURCE_FLAGS = (
    '--claude-execution-file "$CLAUDE_EXECUTION_FILE"',
    '--codex-sessions-dir "$CODEX_HOME/sessions"',
    '--gemini-telemetry-file "$GEMINI_TELEMETRY_FILE"',
)


def test_the_action_path_smoke_runs_the_cells_capture_tail_and_fails_on_a_miss() -> None:
    """The probe's engine log goes through the cells' own usage and retrieval parse.

    On a cell the two captures are best-effort, so a log format an action or
    CLI bump moved would cost every cell its `usage.json` and an honest
    `retrieval_log.json` while the run stays green. The probe runs the same two
    commands over the log it already produced and makes them fail: so the
    pins are fidelity to the cells' capture (the same commands, sources, env
    and retrieval mode flags), the failing posture (`--strict`, no
    continue-on-error, a validate over exactly the two artifacts), and a
    scratch data root under the runner temp dir rather than `data/`.
    """
    steps = _actions_smoke_steps()
    names = [str(step.get("name")) for step in steps]
    assert ACTIONS_SMOKE_CAPTURE_STEP in names, "the probe no longer runs the cells' capture"
    probe = steps[names.index(ACTIONS_SMOKE_CAPTURE_STEP)]
    # After every invocation and the codex teardown that surfaces the rollout:
    # earlier, the codex leg would parse an empty sessions dir.
    ids = [step.get("id") for step in steps]
    for engine_step in ("actions_smoke_claude", "actions_smoke_codex", "actions_smoke_gemini"):
        assert ids.index(engine_step) < names.index(ACTIONS_SMOKE_CAPTURE_STEP)
    teardown = next(
        i
        for i, step in enumerate(steps)
        if str(step.get("uses") or "").endswith("/codex-user-teardown")
    )
    assert teardown < names.index(ACTIONS_SMOKE_CAPTURE_STEP)

    # A failing step, never the cells' tolerant one.
    assert probe["if"] == ACTIONS_SMOKE_IF
    assert "continue-on-error" not in probe
    run = " ".join(str(probe["run"]).split())
    assert "set -euo pipefail" in run
    assert "uv run fedcourts record-usage" in run
    assert "uv run fedcourts record-retrieval" in run
    assert "--strict" in run
    assert 'uv run fedcourts validate "$FEDCOURTS_DATA_ROOT"' in run
    assert '"OK: 2 artifact(s) valid"*' in run, "validate must be held to the two artifacts"
    assert ".output_tokens > 0" in run

    # Into scratch, never the ledger.
    env = probe["env"]
    assert str(env["FEDCOURTS_DATA_ROOT"]).startswith("${{ runner.temp }}/")
    assert env["CLAUDE_EXECUTION_FILE"] == (
        "${{ steps.actions_smoke_claude.outputs.execution_file }}"
    )

    # Both cell workflows' capture tails, which share one engine-to-log shape.
    for name, job_name in (("run-predict.yml", "predict"), ("run-evaluate.yml", "evaluate")):
        cell_steps = [
            step
            for step in _load(name)["jobs"][job_name]["steps"]
            if str(step.get("name")) in ("Capture model usage", "Capture retrieval log")
        ]
        assert len(cell_steps) == 2, f"{name}: the capture steps were renamed"
        for cell in cell_steps:
            cell_run = " ".join(str(cell["run"]).split())
            for flag in CAPTURE_SOURCE_FLAGS:
                assert flag in cell_run, f"{name}: {cell['name']} no longer passes {flag}"
                assert flag in run, f"the probe's capture does not pass the cells' {flag}"
            # The same files: the codex rollout root and gemini's telemetry log.
            for var in ("CODEX_HOME", "GEMINI_TELEMETRY_FILE"):
                assert env[var] == cell["env"][var], f"the probe reads {var} from elsewhere"
    (retrieval_step,) = [
        step
        for step in _load("run-predict.yml")["jobs"]["predict"]["steps"]
        if str(step.get("name")) == "Capture retrieval log"
    ]
    retrieval_cell = " ".join(str(retrieval_step["run"]).split())
    for flags in ("--role predictor", "--mode forward --mode-from-context"):
        assert flags in retrieval_cell, f"the cell's retrieval capture dropped {flags}"
        assert flags in run, f"the probe's retrieval capture does not pass {flags}"


def test_the_text_coverage_summary_truncation_matches_the_cli_ledger_headers() -> None:
    """The text-coverage job's step summary is truncated at the first ledger
    header by an awk sentinel, because the summary is readable without login
    while the artifact is not — the untruncated case-id ledgers must never
    land on the page. The sentinel couples a workflow regex to the CLI's
    ledger-header spellings, so this pins them together: renaming a header in
    `_echo_text_coverage` without moving the awk pattern would silently dump
    every case id onto the summary (the size guard bounds, but the sentinel
    is the control)."""
    wf = _load("run-analytics.yml")
    steps = wf["jobs"]["text-coverage"]["steps"]
    run = next(s["run"] for s in steps if "awk" in s.get("run", ""))
    match = re.search(r"awk '/(.+?)/\{exit\}", run)
    assert match, "the truncation sentinel awk pattern is gone from the summary step"
    pattern = re.compile(match.group(1))

    coverage = TextCoverage(
        cases=3,
        cases_read=2,
        distributed=3,
        distributed_without_petition=1,
        queued=2,
        queued_cert_forms=1,
        queued_application_forms=1,
        queued_without_petition=1,
        queued_without_application=1,
        unopened_petitions=0,
        offloaded=True,
        cuts=[TextCoverageCut(kind="petition", segment="scored", documents=2, empty=1)],
        empty_documents={"scotus/1": ["petition"]},
        queued_without_petition_cases=["scotus/2"],
        # Every ledger, so the sentinel is pinned against all of them and not
        # only the two that happen to print first.
        queued_without_application_cases=["scotus/3"],
    )
    buffer = io.StringIO()
    with redirect_stdout(buffer):
        _echo_text_coverage(coverage)
    lines = buffer.getvalue().splitlines()

    matched = [i for i, line in enumerate(lines) if pattern.search(line)]
    assert matched, (
        "no line of the CLI report matches the workflow's truncation sentinel — "
        + "a ledger header was renamed and the summary would carry every case id"
    )
    kept = lines[: matched[0]]
    assert not any(
        any(case_id in line for case_id in ("scotus/1", "scotus/2", "scotus/3")) for line in kept
    ), "a ledger case id sits above the truncation sentinel — the summary would leak it"

    # EVERY header, not just the first one printed. A ledger is printed only
    # when it is non-empty, so a header missing from the sentinel leaks its
    # whole ledger onto the login-free summary on any run where the ledgers
    # above it happen to be empty — which is the state a drained gap reaches.
    headers = [line for line in lines if re.match(r"^\S.*\(\d+ case\(s\)\):$", line)]
    assert len(headers) == 3, f"expected three ledger headers, got {headers}"
    unguarded = [header for header in headers if not pattern.search(header)]
    assert not unguarded, (
        "a ledger header is outside the workflow's truncation sentinel, so a run "
        + f"whose earlier ledgers are empty would publish its case ids: {unguarded}"
    )


def test_the_daily_digest_job_keeps_its_narrow_permission_surface() -> None:
    """The digest job opens issues, so its grant is pinned rather than inherited.

    It exists as a separate job for exactly one reason — permissions are
    per-job — so that grant is the thing an edit must not widen by accident. It
    reads the committed ledger and writes issues; it touches no branch, no
    environment, and no secret, and a `contents: write` or an `environment:`
    appearing here would mean the reporting surface had grown a writer's
    capability.
    """
    job = _load("run-ops.yml")["jobs"]["daily-digest"]
    assert job["permissions"] == {"contents": "read", "issues": "write"}
    assert "environment" not in job
    assert "secrets." not in yaml.safe_dump(job), "the digest job needs no secret"


def test_the_daily_digest_job_is_parked_by_the_pause_variable_and_nothing_else() -> None:
    """The job's only gate is the maintainer's standing pause variable.

    The digest is optional reading once the website carries every prediction,
    so it parks on a repository variable rather than by deleting the job: the
    code and the label stay, and clearing the variable resumes it. The gate
    must fail open — an absent variable runs the job, so a pause is always an
    explicit act — and must not key on the schedule string, which would be
    true for every cron it does not name.
    """
    job = _load("run-ops.yml")["jobs"]["daily-digest"]
    # The whole expression, not substrings: a second disjunct — a dispatch
    # bypass, a schedule test — would pass a looser check while making the
    # gate two rules, and a dispatch is the ops report's recovery handle, which
    # must never post a digest the maintainer parked.
    assert job["if"] == "${{ vars.DAILY_DIGEST_PAUSED != 'true' }}"


def test_no_workflow_triggers_on_a_digest_label() -> None:
    """Every label the reporting surfaces create must stay non-triggering.

    A reporting job holding `issues: write` opens an issue every day, creating
    its label with `--force`; if any workflow ever keyed on one of those labels,
    a report would start a run — a spending one, if the label were ever added to a fan-out.
    Nothing enforces the property but this assertion, so it reads every
    workflow rather than the ones that post.
    """
    for path in sorted(WORKFLOWS.glob("*.y*ml")):
        workflow = _load(path.name)
        # `on` parses to the truthy bool key in YAML; tolerate either spelling.
        triggers = workflow.get("on") or workflow.get(True) or {}
        for label in (DAILY_DIGEST_LABEL,):
            assert label not in yaml.safe_dump(triggers), (
                f"{path.name} triggers on the non-triggering {label} label"
            )
            for name, job in (workflow.get("jobs") or {}).items():
                conditions = [str(job.get("if", ""))]
                conditions += [str(step.get("if", "")) for step in job.get("steps", [])]
                for condition in conditions:
                    assert label not in condition, (
                        f"{path.name}:{name} gates on the non-triggering {label} label"
                    )


def _schedule(name: str) -> list[str]:
    """The cron literals a workflow declares, in file order."""
    workflow = _load(name)
    triggers = workflow.get("on") or workflow.get(True) or {}
    return [str(entry["cron"]) for entry in (triggers.get("schedule") or [])]


def test_the_back_test_cron_is_one_weekend_slot_off_every_other_workflows() -> None:
    """The fortnight's runway, and the offset grid it has to respect.

    A released fortnight derives a plan, waits an unbounded human interval on
    the hold, runs up to its 330-minute cap and then lands a **reviewed** PR —
    all before the working week starts. Only a weekend slot leaves that much
    room, so the day is pinned here rather than left to a later edit that would
    quietly shorten the runway. The minute is pinned
    clear of every other workflow's for the reason the whole grid exists: GitHub
    queues a repository's crons together, so slots that share a minute contend.
    """
    crons = _schedule("run-backtest.yml")
    assert len(crons) == 1, f"run-backtest declares {len(crons)} crons; the cadence is one slot"
    minute, hour, day_of_month, month, day_of_week = crons[0].split()
    assert day_of_week == "6", "the back-test cron must fire on Saturday"
    assert (day_of_month, month) == ("*", "*"), (
        "a day-of-month stride resets every month and is not a fortnight; the "
        "parity guard is what halves this cron"
    )
    # Early on Saturday, so the runway spans the weekend.
    assert int(hour) < 12
    others = [
        cron
        for path in sorted(WORKFLOWS.glob("*.y*ml"))
        if path.name != "run-backtest.yml"
        for cron in _schedule(path.name)
    ]
    assert others, "no other schedules to compare against — has the cron layout moved?"
    assert all(cron.split()[0] != minute for cron in others), (
        f"minute :{minute} is already taken by another workflow's schedule"
    )


def test_the_fortnight_parity_guard_is_a_step_because_it_has_to_be() -> None:
    """Biweekly, computed where a fortnight can actually be computed.

    GitHub cron has no fortnight and workflow expressions have no date
    function, so neither the `on:` block nor a job-level `if` can express this
    cadence: the guard runs in a shell, and the shell is where this pins it. An
    odd week must end as a cheap SUCCESS — a failing guard would read as a
    broken lane every other week and train the maintainer to ignore it — and
    the job must stay cheap enough that half the year's runs cost nothing:
    no checkout, no corpus, no credential.
    """
    cadence = _load("run-backtest.yml")["jobs"]["cadence"]
    assert own_condition(cadence) == "github.event_name == 'schedule'", (
        "the guards are the cron's; a dispatch is already a human's choice"
    )
    parity = next(step for step in cadence["steps"] if step.get("id") == "parity")
    run = str(parity["run"])
    assert "date -u +%V" in run, "the parity must key on the ISO week, not on a run counter"
    assert "% 2" in run
    # The direction is registered, not stylistic: the freeze record's cadence
    # entry names the even weeks as the ones that run, so a flipped comparison
    # would move every registered release date while staying green here.
    assert "% 2)) -eq 0 ]; then run=true" in run, "even ISO weeks are the registered releases"
    assert "10#" in run, "a leading-zero ISO week must be forced to base 10"
    assert "exit 1" not in run, "a skipped fortnight is a success, not a failure"

    body = yaml.safe_dump(cadence)
    assert "actions/checkout" not in body
    assert "corpus-readonly" not in body
    assert "secrets." not in body
    assert "create-github-app-token" not in body
    # Both guards decide the fortnight, and an unrun guard leaves an empty
    # output that compares false rather than a missing one that compares true.
    proceed = str(_load("run-backtest.yml")["jobs"]["cadence"]["outputs"]["proceed"])
    assert "steps.parity.outputs.run == 'true'" in proceed
    assert "steps.overlap.outputs.clear == 'true'" in proceed


def test_the_cadence_job_skips_a_fortnight_queued_behind_a_running_twin() -> None:
    """The overlap guard, and its deliberate fail-open.

    The concurrency group sits on the replay job alone, so it serializes the
    spends and nothing else: without this guard two crons could both derive a
    plan and both ask for a release while an earlier fortnight is wedged against
    its 330-minute cap or parked on the hold. The guard reads this workflow's
    own run history to recognise itself as that twin. It fails *open* on an
    unreadable history on purpose — the hold, not this guard, is what stands
    between a plan and a spend — so an API blip costs a maintainer one
    declinable ask rather than a lost sample. A hung call is the same case,
    which is why the API call carries its own `timeout`: without one it would
    run out the job cap and fail the fortnight instead.
    """
    cadence = _load("run-backtest.yml")["jobs"]["cadence"]
    assert cadence["permissions"] == {"actions": "read"}
    overlap = next(step for step in cadence["steps"] if step.get("id") == "overlap")
    run = str(overlap["run"])
    assert "actions/workflows/run-backtest.yml/runs" in run
    assert overlap["env"]["GH_TOKEN"] == "${{ github.token }}"
    assert "timeout 30 gh api" in run, "an unbounded gh call fails the fortnight it guards"
    assert "::warning::" in run and "exit 1" not in run, (
        "an unreadable run history must warn and proceed, never fail the fortnight"
    )


def test_the_back_test_cron_path_pins_every_parameter_it_replays_under() -> None:
    """A `schedule` carries no inputs, so the pins are the run.

    On a cron the `inputs` context is empty: a step reading `inputs.engine`
    would route no engine at all and one reading `inputs.limit` would pass an
    empty `--limit`. So each parameter is resolved ONCE at workflow level and
    every job reads from there — the plan the hold is judged on and the command
    the release runs cannot describe different spends. The pinned values are the
    standing measurement: consecutive fortnights are comparable only because
    nothing about the dispatch moves between them, and what a fortnight costs is
    whatever the usage ledger measures against exactly this limit, scope and
    engine.
    """
    workflow = _load("run-backtest.yml")
    env = workflow["env"]
    assert env["BT_REPLAY"] == "${{ github.event_name == 'schedule' && 'cert' || inputs.replay }}"
    assert env["BT_ENGINE"] == "${{ github.event_name == 'schedule' && 'auto' || inputs.engine }}"
    assert env["BT_LIMIT"] == "${{ github.event_name == 'schedule' && '10' || inputs.limit }}"
    # `paid`, not the wider `all`: the paid class carries ~2.3x the grant-family
    # mass per petition and is the only population the per-band segment
    # breakdown scores, so ten unfiltered petitions would leave the lift reading
    # against a near-pure-denial floor and the bands empty.
    assert env["BT_SCOPE"] == "${{ github.event_name == 'schedule' && 'paid' || inputs.scope }}"
    assert env["BT_SPREAD"] == "${{ github.event_name == 'schedule' && 'true' || inputs.spread }}"
    # Unset IS the pin (no engine opted out), and the `x && y || z` idiom could
    # not express it anyway: '' is falsy, so the true branch falls through.
    assert env["BT_SKIP_ENGINES"] == "${{ inputs.skip_engines }}"

    for job_id in ("plan", "backtest"):
        for step in workflow["jobs"][job_id]["steps"]:
            label = step.get("name", step.get("uses", "run step"))
            assert "inputs." not in yaml.safe_dump(step), (
                f"run-backtest:{job_id} step {label!r} reads a dispatch input directly — "
                "on the cron path that value is empty"
            )

    # The plan a maintainer releases reads the pins rather than restating them:
    # a retyped `--limit 10` is the one document able to describe a spend the
    # run does not make.
    plan = next(
        step
        for step in workflow["jobs"]["plan"]["steps"]
        if step.get("name") == "Report the plan for release"
    )
    for variable in ("$BT_ENGINE", "$BT_LIMIT", "$BT_SCOPE"):
        assert variable in str(plan["run"]), (
            f"the plan report hardcodes {variable} instead of reading it"
        )


def test_the_back_test_dispatch_keeps_its_free_default_and_its_parameters() -> None:
    """The cadence adds a way in; it takes none away.

    The dispatch is the episodic campaign path and its `engine` default is the
    free offline stub, so an accidental dispatch still spends nothing. Pinned
    beside the cron pins above because the two paths are easy to conflate: a
    default quietly moved to `auto` would turn every misclick into a campaign.
    """
    workflow = _load("run-backtest.yml")
    # `on` parses to the truthy bool key in YAML; tolerate either spelling.
    triggers = workflow.get("on") or workflow.get(True) or {}
    inputs = triggers["workflow_dispatch"]["inputs"]
    assert set(inputs) == {
        "replay",
        "engine",
        "limit",
        "terms",
        "skip_engines",
        "scope",
        "spread",
        "candidate",
    }
    assert inputs["engine"]["default"] == "stub"
    assert inputs["replay"]["default"] == "cert"
    # A comparison is dispatch-only and names its candidate; the default names none.
    assert inputs["replay"]["options"] == [
        "cert",
        "merits",
        "cert-compare",
        "merits-compare",
        "salience-gate",
    ]
    assert inputs["candidate"]["default"] == ""
    assert inputs["limit"]["default"] == "25"
    assert inputs["spread"]["default"] is False


def test_the_labeler_smoke_sends_the_labeling_lanes_own_invocation_block() -> None:
    """The smoke certifies the paid labeler only while the two blocks agree.

    integration-test's qp-labeler-smoke exists because the labeler's
    invocation block is one nothing else sends: the pinned CLI handed to the
    action, the sandbox settings with the subprocess env scrub, the
    scrub-hardened default mode with its Write/Edit grant and its denial
    list, and the one --add-dir grant. Each half is separately
    silent when it drifts — the smoke still runs, still greens — so the
    whole `with:` and `env:` mappings are pinned equal (the argument block
    modulo its one --model line: the smoke pins the lane's dispatch default,
    read from the lane rather than restated), and so is the credential
    posture the smoke's job comment calls part of what it tests: contents
    read only, no id-token, and the no-cloud-credential tripwire and the
    oracle fence both ahead of the agent, in both jobs. (The CLI version pin
    is held equal across workflows by the transcript-capture test above.)
    """
    lane_wf = _load("run-analytics.yml")
    lane_job = lane_wf["jobs"]["qp-topic-label"]
    smoke_job = _load("integration-test.yml")["jobs"]["qp-labeler-smoke"]

    def agent_index(steps: list[dict[str, Any]]) -> int:
        return next(
            i for i, s in enumerate(steps) if "claude-code-action" in str(s.get("uses") or "")
        )

    lane_steps, smoke_steps = lane_job["steps"], smoke_job["steps"]
    lane, smoke = lane_steps[agent_index(lane_steps)], smoke_steps[agent_index(smoke_steps)]
    assert lane["uses"] == smoke["uses"], "the action pins diverge"
    assert lane["env"] == smoke["env"], "the agent-step env mappings diverge"

    # The model is the one deliberate difference: the smoke pins the lane's
    # own dispatch default, so a default bump moves both or fails here — and
    # the lane's side is anchored to its input, so a hardcoded model there
    # cannot leave the smoke certifying the wrong tier.
    triggers = lane_wf.get("on") or lane_wf.get(True) or {}
    default_model = triggers["workflow_dispatch"]["inputs"]["label_model"]["default"]

    def split_args(step: dict[str, Any]) -> tuple[list[str], str]:
        lines = [line.strip() for line in str(step["with"]["claude_args"]).splitlines()]
        lines = [line for line in lines if line]
        model = [line for line in lines if line.split(maxsplit=1)[0] == "--model"]
        assert len(model) == 1, f"expected exactly one --model line, got {model}"
        return [line for line in lines if line not in model], model[0]

    lane_args, lane_model = split_args(lane)
    smoke_args, smoke_model = split_args(smoke)
    assert lane_args == smoke_args, "the argument blocks diverge"
    # Asserted on the smoke's own copy rather than inferred from the equality
    # above: the denials are what make the labeling contract structural, and
    # the leg that rehearses the block has to carry them in its own right.
    _assert_labeler_denials(str(smoke["with"]["claude_args"]))
    assert lane_model == "--model ${{ needs.qp-topic-resolve.outputs.model }}", (
        "the lane's model line must read the resolved model"
    )
    assert smoke_model == f"--model {default_model}", (
        "the smoke's model is not the labeling lane's dispatch default"
    )

    # The rest of the `with:` mapping, wholesale: a key added to one side —
    # an mcp config, an allowlist, a different token handoff — is a different
    # block however equal the compared keys stay. The prompt travels verbatim
    # but for the LABELER literal, which carries the pinned default where the
    # lane interpolates its input, and the QP_FRAME literal, where the smoke
    # labels the petition frame the lane reads off its mode.
    lane_with = {k: v for k, v in lane["with"].items() if k != "claude_args"}
    smoke_with = {k: v for k, v in smoke["with"].items() if k != "claude_args"}
    lane_with["prompt"] = (
        str(lane_with["prompt"])
        .replace("${{ needs.qp-topic-resolve.outputs.model }}", default_model)
        .replace("${{ env.QP_FRAME }}", "petitions")
        .replace(
            "${{ needs.qp-topic-resolve.outputs.prompt }}", ".github/prompts/qp-topic-label.md"
        )
    )
    assert lane_with == smoke_with, "the with: mappings diverge beyond the model"

    # The credential posture, and the two fences the agent must run behind.
    # `id-token` is the federated sign-in's, under a Claude-only environment
    # (test_workflow_auth_gate.py pins the environments and the tripwire).
    grant = {"contents": "read", "id-token": "write"}
    assert smoke_job["permissions"] == grant, "the smoke job's grant widened"
    assert lane_job["permissions"] == grant, "the lane job's grant widened"
    for job_name, steps, at in (
        ("qp-topic-label", lane_steps, agent_index(lane_steps)),
        ("qp-labeler-smoke", smoke_steps, agent_index(smoke_steps)),
    ):
        tripwire = next(
            (i for i, s in enumerate(steps) if "grep -E '^AWS_'" in str(s.get("run") or "")),
            None,
        )
        assert tripwire is not None and tripwire < at, (
            f"{job_name}: the no-cloud-credential tripwire must precede the agent"
        )
        subject = next(
            (
                i
                for i, s in enumerate(steps)
                if (s.get("with") or {}).get("mode") == "assert-claude-only"
            ),
            None,
        )
        assert subject is not None and subject < at, (
            f"{job_name}: the Claude-only subject tripwire must precede the agent"
        )
        # The lane moves the oracle aside (its measure step needs it back);
        # the smoke deletes it. Either way it must leave the tree pre-agent.
        fence = next(
            (
                i
                for i, s in enumerate(steps)
                if 'mv data/qp-topics "$RUNNER_TEMP/qp-topics-oracle"' in str(s.get("run") or "")
                or str(s.get("run") or "").strip() == "rm -rf data/qp-topics"
            ),
            None,
        )
        assert fence is not None and fence < at, (
            f"{job_name}: the oracle must leave the tree before the agent starts"
        )


def test_run_analytics_environments_resolve_from_the_dispatching_branch() -> None:
    """A job that hard-pins `environment: prod` makes a new mode's first run
    anywhere its production run — the rehearsability the branch resolution
    exists to provide. Every environment-binding job must carry the
    branch-resolving tail of `integration-test.yml`'s expression, with no
    override input (`main` binds prod, `staging` binds
    the staging pair, anything else binds nothing — fail-closed; the same
    literal `test_workflow_auth_gate.py` pins as BRANCH_RESOLVED_ENVIRONMENT),
    `tool-usage`
    must stay environment-free (it reads committed `data/` only), as must
    `merits-coverage-alarm`, `order-reconcile-alarm` and
    `coverage-verdict-alarm` (each reads one run
    artifact and writes an issue with the ambient token, so an environment
    would only hand it secrets it has no use for), and every
    concurrency group must carry the ref, because two refs are two
    environments reading two corpus pairs and one must never cancel — or
    queue behind — the other."""
    resolved = "${{ github.ref_name == 'main' && 'prod' || github.ref_name }}"
    # The run gate binds no environment and reads no corpus, so it holds no
    # concurrency group either (test_workflow_auth_gate.py pins its shape).
    # The labeling lane's mode reader and its hold reach nothing a corpus pair
    # holds: the resolve and rejected jobs bind no environment, and the hold
    # binds `review` (or `review-auto`), which `test_workflow_auth_gate.py`
    # pins. None holds a concurrency group, because a group admits one pending
    # job and replaces it with the next — a round parked on the hold would be
    # cancelled by the following week's.
    hold_jobs = {"qp-topic-resolve", "qp-topic-approval", "qp-topic-rejected"}
    for job_id, job in gated_jobs(_load("run-analytics.yml")).items():
        if job_id in hold_jobs:
            assert "concurrency" not in job, f"{job_id} must not hold a concurrency group"
            if job_id != "qp-topic-approval":
                assert "environment" not in job, f"{job_id} reaches nothing; no environment"
            continue
        if job_id in {
            "tool-usage",
            "merits-coverage-alarm",
            "order-reconcile-alarm",
            "coverage-verdict-alarm",
        }:
            assert "environment" not in job, f"{job_id} reaches nothing; no environment"
        elif job_id in {"qp-topic-label", "contest-reconcile"}:
            # The labeler and the contest reconciliation bind the Claude-only
            # counterpart of the same resolution (test_workflow_auth_gate.py
            # pins it).
            assert job.get("environment") == (
                "${{ format('claude-{0}', "
                "github.ref_name == 'main' && 'prod' || github.ref_name) }}"
            ), "qp-topic-label does not resolve its Claude-only environment from the branch"
        else:
            assert job.get("environment") == resolved, (
                f"{job_id} does not resolve its environment from the dispatching branch"
            )
        group = (job.get("concurrency") or {}).get("group", "")
        assert group.endswith("-${{ github.ref_name }}"), (
            f"{job_id}'s concurrency group is shared across refs: {group}"
        )


def test_run_analytics_publish_steps_are_fenced_to_the_main_ref() -> None:
    """With the environments branch-resolved, what keeps a staging dispatch a
    rehearsal is the fence on publication: every step that mints the App
    token, sets the git identity, or opens the review PR must gate on the
    `main` ref. The dev App's credentials live on the prod environment alone,
    so an unfenced mint on staging fails rather than narrows — but the fence
    is asserted, not inferred, because a future credential added to staging
    would turn that failure into a publish. The fence keys on the exact
    branch ref (`github.ref`), not `github.ref_name`, which a tag named
    `main` also satisfies — the prod deployment-branch policy is the real
    gate for that case, and the fence states the property without leaning
    on it. The publisher set is derived, not enumerated: every job holding a
    mint step is a publishing job, and every step that mints or that touches
    the minted token is a publisher — so a new consumer of the token, or a
    mint added to a third job, lands inside the fence's sweep by default.
    A publisher may carry further conjuncts, but conjuncts only: a
    disjunction anywhere in the condition is a route around the fence, so
    `||` is refused outright."""
    fence = "github.ref == 'refs/heads/main'"
    wf = _load("run-analytics.yml")
    publishing_jobs = {
        job_id: job["steps"]
        for job_id, job in wf["jobs"].items()
        if any("create-github-app-token" in str(s.get("uses") or "") for s in job["steps"])
    }
    assert set(publishing_jobs) == {
        "metrics-refresh",
        "big-cases",
        "contest-forecast",
        "public-updates",
        "qp-topic-publish",
        "alignment-fit-publish",
    }, f"the publishing-job set moved: {sorted(publishing_jobs)}"
    for job_id, steps in publishing_jobs.items():
        publishers = [
            step
            for step in steps
            if "create-github-app-token" in str(step.get("uses") or "")
            or "steps.app-token.outputs" in yaml.safe_dump(step)
        ]
        assert len(publishers) == 3, (
            f"{job_id}: expected mint + identity + PR steps, found {len(publishers)}"
        )
        for step in publishers:
            condition = _norm(step.get("if") or "")
            assert condition.startswith("${{ ") and condition.endswith(" }}"), (
                f"{job_id}: publish step {step.get('name')!r} carries no condition at all"
            )
            # As a positive conjunct, never negated and never disjoined: both
            # are routes around the fence that a bare substring match misses.
            assert f"&& {fence}" in condition or condition.startswith(f"${{{{ {fence}"), (
                f"{job_id}: publish step {step.get('name')!r} is not fenced to the main ref"
            )
            assert "||" not in condition, (
                f"{job_id}: publish step {step.get('name')!r} disjoins its fence away: {condition}"
            )
        rehearsal_notes = [
            step for step in steps if "github.ref != 'refs/heads/main'" in str(step.get("if") or "")
        ]
        assert rehearsal_notes, (
            f"{job_id}: a rehearsal leaves no summary record that the fence held"
        )


def test_every_run_analytics_cron_is_claimed_by_exactly_one_job() -> None:
    """A `schedule` gate is fail-open on any cron it does not name.

    `run-analytics` carries several crons — the weekly metrics refresh and the
    daily big-case board — so a job gating on the event class alone would run on
    both, which is how a weekly artifact quietly becomes a daily one. Each
    scheduled job must name its own cron's minute, and every declared cron must
    be claimed, so neither adding a cron nor renaming a minute can leave a tick
    that fires nothing or a job that fires on everything."""
    wf = _load("run-analytics.yml")
    crons = _schedule("run-analytics.yml")
    assert len(crons) == len(set(crons)), f"duplicate cron in run-analytics: {crons}"
    claims = {
        cron: [
            job_id
            for job_id, job in wf["jobs"].items()
            if f"startsWith(github.event.schedule, '{cron.split()[0]} ')"
            in str(job.get("if") or "")
        ]
        for cron in crons
    }
    assert all(len(jobs) == 1 for jobs in claims.values()), f"crons are not claimed 1:1: {claims}"
    for job_id, job in wf["jobs"].items():
        condition = str(job.get("if") or "")
        if "github.event_name == 'schedule'" not in condition:
            continue
        assert "github.event.schedule" in condition, (
            f"{job_id} gates on the event class rather than on which cron fired, "
            "so it runs on every cron the workflow declares"
        )


def test_run_pull_polls_live_every_two_hours_and_enriches_on_four_windows() -> None:
    """The live cadence and the budgeted steps inside it are set separately.

    The live poll is budget-free, so it runs every two hours on two cron entries
    whose shared `47 ` minute selects the `live` job. Its awaiting-grading
    enrichment step spends CourtListener budget, so it must gate on the one
    four-window entry by its exact string: a `startsWith` on the minute, or a
    renamed cron the gate no longer names, would either run the step on all
    twelve windows (tripling the spend against the daily ceiling the pull
    windows already approach) or silently on none.
    """
    wf = _load("run-pull.yml")
    crons = _schedule("run-pull.yml")
    assert len(crons) == len(set(crons)), f"duplicate cron in run-pull: {crons}"
    # `slot` reads the pull cron to guard the `pull` job, not to claim the
    # window: it writes nothing.
    claims = {
        cron: [
            job_id
            for job_id, job in wf["jobs"].items()
            if job_id != "slot"
            and f"startsWith(github.event.schedule, '{cron.split()[0]} ')"
            in str(job.get("if") or "")
        ]
        for cron in crons
    }
    assert all(len(jobs) == 1 for jobs in claims.values()), f"crons are not claimed 1:1: {claims}"
    live = [cron for cron, jobs in claims.items() if jobs == ["live"]]
    hours = sorted(int(hour) for cron in live for hour in cron.split()[1].split(","))
    assert hours == list(range(0, 24, 2)), f"live windows are not every two hours: {hours}"

    step = next(s for s in wf["jobs"]["live"]["steps"] if s.get("id") == "enrich-awaiting")
    gate = str(step.get("if") or "")
    assert "startsWith" not in gate, "the enrichment gate must name one cron, not a minute"
    named = [cron for cron in live if f"github.event.schedule == '{cron}'" in gate]
    assert len(named) == 1, f"the enrichment gate names {named}, not one declared live cron"
    assert len(named[0].split()[1].split(",")) == 4, (
        f"the enrichment step runs on {named[0]!r}, not four windows a day"
    )
    assert "github.event_name != 'schedule'" in gate, "a live dispatch must still enrich"


def test_every_run_analytics_mode_is_gated_by_a_job_and_every_job_by_a_mode() -> None:
    """The `mode` choice is the operator's whole surface, so an option that no
    job gates on is a dispatch that silently does nothing — and a job gating on
    a string the choice does not offer is unreachable."""
    wf = _load("run-analytics.yml")
    triggers = wf.get("on") or wf.get(True) or {}
    options = set(triggers["workflow_dispatch"]["inputs"]["mode"]["options"])
    gated = {
        mode
        for mode in options
        for job in wf["jobs"].values()
        if f"inputs.mode == '{mode}'" in str(job.get("if") or "")
    }
    assert gated == options, f"modes offered but never gated: {sorted(options - gated)}"
    for job_id, job in gated_jobs(wf).items():
        condition = str(job.get("if") or "")
        named = {mode for mode in options if f"inputs.mode == '{mode}'" in condition}
        assert named or own_needs(job), f"{job_id} gates on no declared mode"


def test_the_contest_branch_is_spelled_the_same_in_all_three_places() -> None:
    """The contest-forecast lane auto-merges into `main` behind the same three
    literals as the board's, and the `paths` jail's non-match path is a pass, so
    the producer's push, the jail's selector and `main-base`'s allowlist are
    held to `collect.CONTEST_BRANCH`. The producer must also run the jail
    itself, on the artifact path the command writes."""
    analytics_wf = (WORKFLOWS / "run-analytics.yml").read_text()
    ci = (WORKFLOWS / "ci.yml").read_text()
    assert f"BRANCH: {CONTEST_BRANCH}" in analytics_wf, "the producer does not push the branch"
    assert f"\n            {CONTEST_BRANCH}) jail=contest ;;" in ci, (
        "ci.yml's paths jail does not select the contest branch"
    )
    assert f"github.head_ref == '{CONTEST_BRANCH}'" in ci, (
        "main-base's allowlist does not carry the contest branch"
    )
    job = _load("run-analytics.yml")["jobs"]["contest-forecast"]
    dumped = "\n".join(str(step.get("run") or "") for step in job["steps"])
    assert "uv run fedcourts contest-forecast --contest" in dumped
    assert "uv run fedcourts assert-contest-paths --name-status-file" in dumped
    staged = contest.forecast_path(Path("data"), job["env"]["CONTEST"]).as_posix()
    assert_contest_within_jail([PathChange("A", staged)])
    assert 'artifact="data/contest/${CONTEST}/contest-forecast.json"' in dumped
    assert job["env"]["CONTEST"] in {
        c.id for c in contest.load_contests(Path(__file__).resolve().parents[1] / "config")
    }


def test_the_contest_build_runs_exactly_when_its_reconciliation_did() -> None:
    """The contest-forecast job mints the dev App token, and its grant now rests
    on the reconcile job's: it names no cron or mode of its own, so it must
    need that job, run on any result but `skipped`, and take that job's file
    only behind the hand-off flag and before the token exists. The reconcile
    job names the lane's cron and mode and holds no token at all."""
    jobs = _load("run-analytics.yml")["jobs"]
    reconcile, forecast = jobs["contest-reconcile"], jobs["contest-forecast"]
    assert "contest-reconcile" in forecast["needs"]
    assert " ".join(str(forecast["if"]).split()).startswith(
        "${{ !cancelled() && needs.contest-reconcile.result != 'skipped' "
        + "&& needs.authorize.result == 'success'"
    )
    assert "github.event.schedule" not in str(forecast["if"])
    condition = " ".join(str(reconcile["if"]).split())
    assert condition.startswith(
        "${{ ((github.event_name == 'schedule' && startsWith(github.event.schedule, '24 ')) "
        + "|| inputs.mode == 'contest-forecast') && needs.authorize.result == 'success'"
    )
    assert reconcile["env"]["CONTEST"] == forecast["env"]["CONTEST"]
    assert "create-github-app-token" not in str(reconcile["steps"])
    names = [str(step.get("name") or "") for step in forecast["steps"]]
    handoff = ("Download the reconciliations", "Check the reconciliations before building on them")
    for name in handoff:
        step = forecast["steps"][names.index(name)]
        assert step["if"] == "${{ needs.contest-reconcile.outputs.written == 'true' }}"
        assert names.index(name) < names.index("Mint app token")
    check = str(forecast["steps"][names.index(handoff[1])]["run"])
    for command in ("assert-contest-paths", "fedcourts validate data", "scan-diff-for-secrets"):
        assert command in check
    readings = contest.reconciliations_path(Path("data"), reconcile["env"]["CONTEST"]).as_posix()
    assert_contest_within_jail([PathChange("M", readings)])


def test_the_big_case_board_branch_is_spelled_the_same_in_all_three_places() -> None:
    """The board branch is three literals across two workflows and one module,
    and the `paths` jail's non-match path is a **pass** — so a drift between them
    does not fail, it silently disarms the only thing standing in for a reviewer
    on a lane that auto-merges into `main`. `collect.BOARD_BRANCH` is the
    spelling; this asserts the producer's push, the jail's branch selector and
    `main-base`'s routing allowlist all carry it. The artifact paths get the same
    treatment, because a CLI default that drifts from the jail's set leaves the
    producer staging nothing while the jail still passes."""
    analytics_wf = (WORKFLOWS / "run-analytics.yml").read_text()
    ci = (WORKFLOWS / "ci.yml").read_text()
    assert f"BRANCH: {BOARD_BRANCH}" in analytics_wf, "the producer does not push the board branch"
    assert f"\n            {BOARD_BRANCH}) jail=board ;;" in ci, (
        "ci.yml's paths jail does not select the board branch"
    )
    assert f"github.head_ref == '{BOARD_BRANCH}'" in ci, (
        "main-base's allowlist does not carry the board branch"
    )
    for artifact in BOARD_ARTIFACTS:
        assert f"metrics/{artifact}" in BOARD_JAIL_PATHS
        assert f"metrics/{artifact}" in analytics_wf, (
            f"the board job does not stage metrics/{artifact}"
        )


def test_the_update_history_branch_is_spelled_the_same_in_all_three_places() -> None:
    """The board's three-literal argument, for the weekly update history: the
    producer's push, the `paths` jail's selector and `main-base`'s allowlist all
    carry `collect.UPDATES_BRANCH`, and the producer stages the directory
    `public_update.archive_path` writes into."""
    analytics_wf = (WORKFLOWS / "run-analytics.yml").read_text()
    ci = (WORKFLOWS / "ci.yml").read_text()
    assert f"BRANCH: {UPDATES_BRANCH}" in analytics_wf
    assert f"\n            {UPDATES_BRANCH}) jail=updates ;;" in ci
    assert f"github.head_ref == '{UPDATES_BRANCH}'" in ci
    staged = archive_path(Path("metrics"), "2026-W42").parent.as_posix()
    assert f"git add -A {staged}; fi\n" in analytics_wf


def test_the_newer_unattended_branches_are_spelled_the_same_in_all_three_places() -> None:
    """The board's three-literal argument, for the metrics refresh, the case
    summaries and the labeling frames: each branch `collect` names is selected
    by ci.yml's `paths` jail and allowed by `main-base`, so a drift cannot leave
    an unattended lane on the jail's passing non-match path."""
    ci = (WORKFLOWS / "ci.yml").read_text()
    summarize = (WORKFLOWS / "summarize.yml").read_text()
    assert f"\n            {REFRESH_BRANCH}) jail=refresh ;;" in ci
    assert f"\n            {SUMMARIES_BRANCH}) jail=summaries ;;" in ci
    assert f"\n            {'|'.join(LABEL_BRANCHES)}) jail=labels ;;" in ci
    for branch in (REFRESH_BRANCH, SUMMARIES_BRANCH, *LABEL_BRANCHES):
        assert f"github.head_ref == '{branch}'" in ci, f"main-base does not allow {branch}"
    assert f"BRANCH: {SUMMARIES_BRANCH}" in summarize


@pytest.mark.parametrize(
    ("workflow", "job"),
    [
        ("summarize.yml", "publish"),
        ("run-analytics.yml", "metrics-refresh"),
        ("run-analytics.yml", "qp-topic-publish"),
    ],
)
def test_the_newer_unattended_lanes_merge_through_the_pinned_script(
    workflow: str, job: str
) -> None:
    """Each lane lands its PR as the board does: the merge script read from the
    job's own commit, the check-run listing on the ambient token, and the
    `checks: read` that listing needs."""
    wf = yaml.safe_load((WORKFLOWS / workflow).read_text())
    spec = wf["jobs"][job]
    assert spec["permissions"].get("checks") == "read"
    runs = "\n".join(str(step.get("run", "")) for step in spec["steps"])
    assert 'git show "${GITHUB_SHA}:scripts/merge-when-green.sh" > "$script"' in runs
    assert any(
        (step.get("env") or {}).get("CHECKS_TOKEN") == "${{ github.token }}"
        for step in spec["steps"]
    )


def test_a_carried_branch_and_a_side_coding_batch_wait_for_the_maintainer() -> None:
    """The fixed summaries and labeling branches are unprotected, so a tree that
    carried an open PR's content forward is never merged unattended, and the side
    coder's codes, which have no reference gate, never are either."""
    summarize = yaml.safe_load((WORKFLOWS / "summarize.yml").read_text())
    (sum_run,) = [
        str(s["run"])
        for s in summarize["jobs"]["publish"]["steps"]
        if "merge-when-green.sh" in str(s.get("run", ""))
    ]
    skip = sum_run.index('if [ "$open" != "0" ]; then\n  echo "Carries an open PR')
    assert skip < sum_run.index("gh pr merge --auto")
    analytics = yaml.safe_load((WORKFLOWS / "run-analytics.yml").read_text())
    (label_run,) = [
        str(s["run"])
        for s in analytics["jobs"]["qp-topic-publish"]["steps"]
        if "merge-when-green.sh" in str(s.get("run", ""))
    ]
    land = label_run[label_run.index("land() {") :]
    assert land.index('if [ -n "$carried" ]; then') < land.index("gh pr merge --auto")
    assert land.index('if [ "$QP_FRAME" = alignment-sides ]') < land.index("gh pr merge --auto")
    assert label_run.count('carried="open-branch"') == 1
    assert label_run.count('carried="spend-records"') == 1


def test_staging_base_holds_a_dev_app_pr_into_staging_to_the_sync() -> None:
    """The dev App bypasses `staging: code owners`, so `staging-base` fails any
    dev App PR into `staging` whose head is not this repository's `main`. The
    comparison is the shell's, exact: an expression's `==` ignores case."""
    ci = yaml.safe_load((WORKFLOWS / "ci.yml").read_text())
    job = ci["jobs"]["staging-base"]
    condition = " ".join(str(job["if"]).split())
    assert "github.base_ref == 'staging'" in condition
    # The App the promotion gate resolves as `apps/fedcourtsai-dev`.
    assert "github.event.pull_request.user.login == 'fedcourtsai-dev[bot]'" in condition
    assert job["permissions"] == {}
    (step,) = job["steps"]
    assert step["env"]["HEAD_REF"] == "${{ github.head_ref }}"
    assert step["env"]["HEAD_REPO"] == "${{ github.event.pull_request.head.repo.full_name }}"
    assert 'if [ "$HEAD_REF" = main ] && [ "$HEAD_REPO" = "$REPO" ]; then' in step["run"]
    assert step["run"].rstrip().endswith("exit 1")


def test_the_sync_lands_through_the_pinned_merge_script() -> None:
    """Armed auto-merge never exercises the code-owner bypass, so the sync job
    merges its PR itself, with the script read from its own commit."""
    wf = yaml.safe_load((WORKFLOWS / "sync-staging.yml").read_text())
    job = wf["jobs"]["sync"]
    assert job["permissions"] == {"contents": "read", "checks": "read", "actions": "read"}
    (step,) = [s for s in job["steps"] if "land_sync" in str(s.get("run", ""))]
    assert step["env"]["CHECKS_TOKEN"] == "${{ github.token }}"
    run = str(step["run"])
    assert 'git show "${GITHUB_SHA}:scripts/merge-when-green.sh" > "$script"' in run
    # The script refuses a staging base unless the caller opts in, and the
    # head is re-read on each bounded try because `main` keeps moving.
    assert 'MERGE_SYNC=true MERGE_WAIT_SECONDS=600 bash "$script" "$1" "$head" < /dev/null' in run
    assert "for try in 1 2 3; do" in run
    assert run.count('land_sync "') == 2
    assert job["timeout-minutes"] >= 3 * 10 + 5


def test_the_big_case_board_job_reaches_nothing_but_the_ledger_and_its_own_pr() -> None:
    """The board is ledger-only by contract, and the job is where that is
    enforceable: it must assume no cloud role, pull no corpus, and hold no
    `id-token` permission — the whole reason it can run daily and outside the
    corpus-settled window. The one credential it holds is the PR token, which
    the fence test above already keeps on `main`-ref runs."""
    job = _load("run-analytics.yml")["jobs"]["big-cases"]
    # `checks: read` is the merge's check-run listing; every write stays on the
    # App token.
    assert job["permissions"] == {"contents": "read", "checks": "read"}, (
        "the board job's job-level permissions widened; the PR write lives on the "
        "App token, not on GITHUB_TOKEN"
    )
    dumped = yaml.safe_dump(job)
    for reach in ("corpus-readonly", "configure-aws-credentials", "role-to-assume", "id-token"):
        assert reach not in dumped, f"the ledger-only board job reaches {reach}"
    assert "uv run fedcourts big-cases" in dumped


def test_the_update_history_job_reaches_nothing_but_the_ledger_and_its_own_pr() -> None:
    """The board's ledger-only contract, held by the weekly update history job
    too, which also never binds `website`: the Buttondown key stays with the
    one job that drafts the email."""
    job = _load("run-analytics.yml")["jobs"]["public-updates"]
    assert job["permissions"] == {"contents": "read", "checks": "read"}
    assert "website" not in str(job["environment"])
    dumped = yaml.safe_dump(job)
    for reach in ("corpus-readonly", "configure-aws-credentials", "role-to-assume", "id-token"):
        assert reach not in dumped, f"the ledger-only history job reaches {reach}"
    assert "uv run fedcourts archive-public-updates" in dumped
    assert "BUTTONDOWN" not in dumped


def _repair_job(job: str) -> dict[str, Any]:
    found = _load("run-repair.yml")["jobs"][job]
    assert isinstance(found, dict)
    return found


def _repair_steps(job: str) -> list[dict[str, Any]]:
    steps = _repair_job(job)["steps"]
    assert isinstance(steps, list)
    return steps


def _step_names(steps: list[dict[str, Any]]) -> list[str]:
    return [str(s.get("name", s.get("uses", ""))) for s in steps]


#: The passes that fetch and parse third-party content, so run as the
#: credential split: a projection job, a credential-free parse job, a writer.
SPLIT_PASSES = (
    "opinion-votes",
    "order-votes",
    "application-backfill",
    "opinion-record",
    "ocr-recovery",
    "recut",
    "document-backfill",
)


def test_the_parse_job_holds_no_credential_of_any_kind() -> None:
    """The job that fetches and parses the Court's content can mint nothing.

    No `id-token` (so the runner hands its steps no OIDC request pair), no
    environment (so no environment secret or variable is in reach), no secret
    or App token anywhere in it, and a guard that asserts the absence of the
    pair and of every AWS credential variable — which is true here, unlike in
    a job holding the permission.
    """
    job = _repair_job("handoff-parse")
    assert job["permissions"] == {"contents": "read"}
    assert "environment" not in job
    assert "env" not in job
    text = yaml.safe_dump(job)
    for forbidden in (
        "secrets.",
        "vars.",
        "app-token",
        "configure-aws-credentials",
        "corpus-readonly",
    ):
        assert forbidden not in text, f"the parse job reaches {forbidden!r}"
    steps = _repair_steps("handoff-parse")
    names = _step_names(steps)
    guard = steps[names.index("Assert no credential reaches the parse")]
    run = str(guard["run"])
    assert "OIDC token minting is reachable" in run
    assert "AWS credential variables reached" in run
    assert "env" not in guard, "the guard must read the job's own environment, not a blanked one"
    # The guard runs before anything the parse fetched is read.
    for name in (
        "Install the OCR binaries",
        "Read the vote records",
        "Walk the application back-fill",
        "Read the opinion record",
        "Read the scanned filings",
        "Re-cut the head-cut filings",
        "Fetch the missing documents",
    ):
        assert names.index(name) > names.index("Assert no credential reaches the parse"), name
    setup = next(s for s in steps if s.get("uses") == "./.github/actions/setup-python-env")
    assert setup.get("with", {}).get("save-cache") == "false", "the parse job must not save a cache"


def test_the_lend_job_holds_the_link_source_token_and_nothing_else() -> None:
    """The one token holder of the link-source split reads JSON and writes the link book."""
    lend = _repair_job("handoff-lend")
    for name in SPLIT_PASSES:
        # The parse needs it, so it runs wherever the parse does.
        assert f"inputs.repair == '{name}'" in str(lend["if"]), name
    assert own_needs(lend) == ["validate", "handoff-projection"]
    assert lend["permissions"] == {"contents": "read"}, "no id-token: no AWS role, no corpus"
    dumped = yaml.safe_dump(lend)
    assert "corpus-readonly" not in dumped and "AWS_ROLE" not in dumped
    assert "create-github-app-token" not in dumped
    holders = [
        str(step.get("name")) for step in lend["steps"] if "secrets." in yaml.safe_dump(step)
    ]
    assert holders == ["Read the link source"]
    calls = [
        argv
        for step in lend["steps"]
        for argv in command_argv(str(step.get("run", "")), ("uv", "run", "fedcourts"))
    ]
    (call,) = calls
    assert call[0] == "backfill-documents" and "--lend-out" in call
    assert "--plan-out" not in call and "--apply" not in call
    # Every step but the first-party no-op guard is gated on the one pass that lends.
    for step in lend["steps"]:
        assert "document-backfill" in str(step.get("if")) or "steps.mode" in str(step.get("if"))
    # The parse takes the book by the id this job published, and holds no secret.
    parse = _repair_job("handoff-parse")
    assert "secrets." not in yaml.safe_dump(parse)
    book = next(s for s in parse["steps"] if s.get("name") == "Download the link book")
    assert "needs.handoff-lend.outputs.book-artifact" in str(book["with"]["artifact-ids"])


def test_the_split_passes_run_projection_then_parse_then_an_apply_only_writer() -> None:
    """The job graph: projection -> parse -> writer, the writer on an apply only."""
    projection, parse = _repair_job("handoff-projection"), _repair_job("handoff-parse")
    for job in (projection, parse):
        for name in SPLIT_PASSES:
            assert f"inputs.repair == '{name}'" in str(job["if"]), name
    assert projection["permissions"] == {"contents": "read", "id-token": "write"}
    assert "corpus-readonly" in yaml.safe_dump(projection)
    assert "AWS_ROLE_TO_ASSUME }}" not in yaml.safe_dump(projection), "the projection reads only"
    assert own_needs(parse) == ["validate", "handoff-projection", "handoff-lend"]
    for writer in ("votes", "applications", "opinion-record", "documents"):
        job = _repair_job(writer)
        # A writer that binds its plan to the projection needs that job too,
        # for the artifact id it published.
        binds = writer == "documents"
        expected = ["validate", "handoff-projection", "handoff-parse"] if binds else None
        assert own_needs(job) == (expected or ["validate", "handoff-parse"]), writer
        assert "inputs.repair_mode == 'apply'" in _norm(str(job["if"])), writer
        group = _norm(str(job["concurrency"]["group"]))
        assert "inputs.repair_mode == 'apply' && 'corpus-write'" in group, writer
        names = _step_names(job["steps"])
        download = names.index("Download the plan")
        # Nothing in a writer fetches the Court's site or parses a PDF: every
        # CLI call there reads the plan.
        for step in job["steps"]:
            run = str(step.get("run", ""))
            for line in run.splitlines():
                if "fedcourts stamp-" in line or "fedcourts backfill-" in line:
                    assert "--from-plan" in _norm(run), f"{writer}: {line.strip()}"
            # The documents writer's one other invocation per pass is its
            # witness, which fetches nothing (`--probe=0`, `--max-cases 0`).
            for argv in command_argv(run, ("uv", "run", "fedcourts")):
                if argv[0] == "ocr-recover-petitions":
                    assert "--from-plan" in argv or "--probe=0" in argv, f"{writer}: {argv}"
                if argv[0] in ("recut-documents", "backfill-documents"):
                    witness = argv[argv.index("--max-cases") + 1] == "0"
                    assert "--from-plan" in argv or witness, f"{writer}: {argv}"
        token = names.index("Mint app token")
        assert token > download, f"{writer}: the App token is minted before the plan lands"
        token_steps = [
            n
            for n, s in zip(names, job["steps"], strict=True)
            if "steps.app-token" in yaml.safe_dump(s)
        ]
        assert len(token_steps) == 2, f"{writer}: the App token reaches {token_steps}"


def test_the_handoff_artifacts_are_short_lived_and_named_per_run() -> None:
    """A public repo's run artifact is downloadable by any signed-in user while it exists."""
    uploads = [
        (job_id, step)
        for job_id, job in _load("run-repair.yml")["jobs"].items()
        for step in job.get("steps", [])
        if str(step.get("uses", "")).startswith("actions/upload-artifact@")
    ]
    assert {job_id for job_id, _ in uploads} == {
        "handoff-projection",
        "handoff-lend",
        "handoff-parse",
    }
    for job_id, step in uploads:
        with_ = step["with"]
        assert with_["retention-days"] == 1, job_id
        assert str(with_["name"]).endswith("-${{ github.run_id }}"), job_id
        assert str(with_["path"]).startswith("${{ runner.temp }}/handoff/"), job_id
        assert "corpus" not in str(with_["path"]), job_id
    downloads = [
        (job_id, step["with"])
        for job_id, job in _load("run-repair.yml")["jobs"].items()
        for step in job.get("steps", [])
        if str(step.get("uses", "")).startswith("actions/download-artifact@")
    ]
    by_name = {str(with_["name"]) for _, with_ in downloads if "name" in with_}
    # The plan alone is read by name, by the writers that bind nothing to the
    # projection. The projection and the link book are read by id, each from
    # the output of the job that uploaded it.
    assert by_name == {"repair-plan-${{ github.run_id }}"}
    # A download by id reads another job's output, which a parse cannot forge:
    # the upload step's own id, published by the job that ran it.
    published = {
        f"${{{{ needs.{job_id}.outputs.{key} }}}}": value
        for job_id, job in _load("run-repair.yml")["jobs"].items()
        for key, value in (job.get("outputs") or {}).items()
    }
    upload_ids = {
        f"${{{{ steps.{step['id']}.outputs.artifact-id }}}}" for _, step in uploads if "id" in step
    }
    by_id = [with_ for _, with_ in downloads if "artifact-ids" in with_]
    assert by_id, "no writer downloads a hand-off by id; the binding is untested"
    for with_ in by_id:
        assert "name" not in with_
        assert published.get(str(with_["artifact-ids"])) in upload_ids, with_["artifact-ids"]


def test_the_corpus_writers_pull_fresh_inside_the_lock_and_push_in_the_same_job() -> None:
    """No blob pulled before the lock is ever pushed: pull, apply and push in one locked job."""
    for writer in ("applications", "opinion-record", "documents"):
        job = _repair_job(writer)
        names = _step_names(job["steps"])
        assert job["permissions"] == {"contents": "read", "id-token": "write"}, writer
        role = names.index("Configure AWS credentials (corpus S3 remote, read-write)")
        pull = names.index("Pull the current corpus from the remote")
        runs = [str(s.get("run", "")) for s in job["steps"]]
        push = next(i for i, run in enumerate(runs) if "uv run fedcourts corpus-push" in run)
        assert role < pull < push, writer
        assert "uv run fedcourts corpus-pull" in runs[pull], writer
        assert "corpus-readonly" not in yaml.safe_dump(job), f"{writer} reads a pre-lock blob"
        roles = [
            n
            for n, s in zip(names, job["steps"], strict=True)
            if "AWS_ROLE_TO_ASSUME }}" in yaml.safe_dump(s)
        ]
        assert roles == ["Configure AWS credentials (corpus S3 remote, read-write)"], writer
    votes = _repair_job("votes")
    assert votes["permissions"] == {"contents": "read"}, "the vote writer needs no corpus at all"
    assert "AWS_" not in yaml.safe_dump(votes)


def test_the_commit_steps_hold_no_aws_session() -> None:
    """The step holding the App token blanks the AWS session and asserts it.

    True where an OIDC blank is not: a step's `env:` does override the
    variables the credentials action exported, which run 36895735187's own AWS
    guard passed on, ahead of the OIDC guard that failed.
    """
    for job, name in (
        ("applications", "Commit the back-filled corpus"),
        ("decision-record", "Commit the decision-record corpus pointer"),
        ("opinion-record", "Commit the opinion-record corpus pointer"),
        ("documents", "Commit the documents pointer"),
    ):
        step = _named_step("run-repair.yml", job, name)
        env = step.get("env", {})
        for key in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN"):
            assert env.get(key) == "", f"{key} is not blanked on {name!r}"
        assert "AWS credential variables reached" in str(step["run"]), name


def test_the_decision_record_holds_the_lock_and_write_credentials_on_an_apply_only() -> None:
    """A dry run is a read: no lock, no write role, no App token.

    The decision-record back-fill's dry run reads the index and the stored
    snapshots, so it must not hold `corpus-write` (a queued production window
    would be evicted behind it) and must hold nothing that writes. The apply
    takes the lock for the whole job, the read-write role for the write step,
    and mints the App token only after that step has exited.
    """
    job = _repair_job("decision-record")
    group = _norm(str(job["concurrency"]["group"]))
    assert "inputs.repair_mode == 'apply' && 'corpus-write'" in group
    steps = job["steps"]
    names = _step_names(steps)
    write = names.index("Fill the decision record")
    apply_only = (
        "Configure AWS credentials (corpus S3 remote, read-write)",
        "Fill the decision record",
        "Mint app token",
        "Configure git identity",
        "Commit the decision-record corpus pointer",
    )
    for name in apply_only:
        step = steps[names.index(name)]
        assert _norm(str(step.get("if", ""))) == "${{ inputs.repair_mode == 'apply' }}", (
            f"{name!r} is not gated to an apply"
        )
    for name in (
        "Mint app token",
        "Configure git identity",
        "Commit the decision-record corpus pointer",
    ):
        assert names.index(name) > write, f"{name!r} runs before the write step exits"
    token_steps = [
        n for n, s in zip(names, steps, strict=True) if "steps.app-token" in yaml.safe_dump(s)
    ]
    assert set(token_steps) == {
        "Configure git identity",
        "Commit the decision-record corpus pointer",
    }
    roles = [
        n for n, s in zip(names, steps, strict=True) if "AWS_ROLE_TO_ASSUME }}" in yaml.safe_dump(s)
    ]
    assert roles == ["Configure AWS credentials (corpus S3 remote, read-write)"]
    assert names.index("Configure AWS credentials (corpus S3 remote, read-write)") < write


def test_the_opinion_record_steps_suspend_workflow_commands_around_fetched_text() -> None:
    """Both steps that print readings off a fetched PDF suspend workflow commands.

    The parse prints them, and the writer prints the plan's copy back; either
    way text from a PDF reaches the step log, so commands are suspended under
    a random token, and only the command's own ledger lines reach the summary.
    """
    for job, name in (
        ("handoff-parse", "Read the opinion record"),
        ("opinion-record", "Insert the planned opinion record"),
    ):
        run = str(_named_step("run-repair.yml", job, name)["run"])
        invocation = run.index("uv run fedcourts backfill-opinion-record")
        assert run.index('echo "::stop-commands::${stop_token}"') < invocation, name
        assert run.index('echo "::${stop_token}::"') > invocation, name
        summary_writes = [ln.strip() for ln in run.splitlines() if "GITHUB_STEP_SUMMARY" in ln]
        assert summary_writes == ['>> "$GITHUB_STEP_SUMMARY" || true'], (name, summary_writes)
        assert "--first-term 2018 --last-term 2025" in _norm(run), name
        assert "--cache-dir" not in run, name
    # The projection reads the same Terms, so the parse fetches only what the
    # record lacks across the whole range.
    projection = str(
        _named_step("run-repair.yml", "handoff-projection", "Write the opinion-record projection")[
            "run"
        ]
    )
    assert "--first-term 2018 --last-term 2025" in _norm(projection)


@pytest.mark.parametrize(
    ("workflow", "job"), [("run-repair.yml", "votes"), ("run-seed.yml", "order-votes")]
)
def test_the_vote_writers_hold_the_plan_and_their_writes_to_one_shape(
    workflow: str, job: str
) -> None:
    """Both vote writers — the dispatched pass and the daily sweep — check the
    downloaded artifact is the one plan file, suspend workflow commands around
    the ledger that echoes the plan's text, and refuse anything but changed
    committed `outcome.json` files before the App token exists."""
    steps = _load(workflow)["jobs"][job]["steps"]
    names = _step_names(steps)
    check = str(steps[names.index("Check the downloaded plan")]["run"])
    assert '"f plan.json"' in check and "git status --porcelain" in check
    stamp = names.index("Stamp the planned vote records")
    run = str(steps[stamp]["run"])
    invocation = run.index("uv run fedcourts stamp-")
    assert run.index('echo "::stop-commands::${stop_token}"') < invocation, workflow
    assert run.index('echo "::${stop_token}::"') > invocation, workflow
    only = names.index("Check the stamp wrote only outcome files")
    assert names.index("Check the downloaded plan") < stamp < only < names.index("Mint app token")
    guard = str(steps[only]["run"])
    assert "git status --porcelain --untracked-files=all" in guard
    assert r"'^ M data/cases/[^/]+/[^/]+/events/[^/]+/outcome\.json$'" in guard
    assert "exit 1" in guard
    assert "steps.app-token" not in yaml.safe_dump(steps[only])


def _guards_oidc(step: dict[str, Any]) -> bool:
    return "ACTIONS_ID_TOKEN_REQUEST" in str(step.get("run", ""))


def test_no_job_that_guards_against_oidc_holds_id_token() -> None:
    """An OIDC guard is true only in a job with no `id-token` permission.

    In a job holding `id-token: write`, the runner injects the OIDC request
    pair into every step at run time, after the step's own `env:`, so a step
    that blanks the pair and asserts it is empty fails every run — and the
    separation it claims does not exist. So a job carrying the guard must not
    hold the permission (nor inherit it from the workflow), and no step
    anywhere may pretend to blank the pair.
    """
    guarded = 0
    for path in sorted(WORKFLOWS.glob("*.y*ml")):
        workflow = yaml.safe_load(path.read_text())
        top = workflow.get("permissions") or {}
        for job_id, job in workflow.get("jobs", {}).items():
            for step in job.get("steps", []):
                env = step.get("env") or {}
                assert not {"ACTIONS_ID_TOKEN_REQUEST_URL", "ACTIONS_ID_TOKEN_REQUEST_TOKEN"} & set(
                    env
                ), (
                    f"{path.name}:{job_id} blanks the OIDC request pair in a step's env — the "
                    "runner sets it after the step env, so the blank is a no-op"
                )
            if not any(_guards_oidc(step) for step in job.get("steps", [])):
                continue
            guarded += 1
            permissions = job.get("permissions", top)
            held = permissions if isinstance(permissions, dict) else {}
            assert held.get("id-token") in (None, "none"), (
                f"{path.name}:{job_id} asserts no OIDC token can be minted, but holds "
                "`id-token`; the guard fails every run there"
            )
            assert isinstance(permissions, dict), (
                f"{path.name}:{job_id} guards against OIDC under a blanket permissions grant"
            )
    assert guarded >= 4, "fewer OIDC-guarded jobs than expected; the invariant is vacuous"


def test_the_application_plan_crosses_only_as_its_one_day_run_artifact() -> None:
    """The PII carve-out's *where*: one artifact, named per run, kept one day.

    The application back-fill's plan carries served docket JSON, party contact
    blocks included, and crosses under the carve-out docs/data-sources.md
    records: the parse job uploads it on an apply as `repair-plan-<run_id>`
    with one day of retention, and the applications writer in the same run is
    the one job that downloads it. No step holds the apply back any more.
    """
    steps = _repair_steps("handoff-parse")
    names = _step_names(steps)
    assert "Hold the application plan" not in names
    upload = steps[names.index("Upload the plan")]
    gate = _norm(str(upload["if"]))
    # On an apply only, but for the re-cut, whose dry-run reader judges the
    # plan too (its carve-out names both modes).
    assert gate.startswith("${{ (inputs.repair_mode == 'apply' && (")
    assert gate.endswith(") || inputs.repair == 'recut' }}")
    for name in SPLIT_PASSES:
        assert f"inputs.repair == '{name}'" in gate, name
    assert upload["with"]["name"] == "repair-plan-${{ github.run_id }}"
    assert upload["with"]["retention-days"] == 1
    assert upload["with"]["path"] == "${{ runner.temp }}/handoff/plan.json"
    uploads = [
        s
        for s in steps
        if str(s.get("uses", "")).startswith("actions/upload-artifact@")
        and "repair-plan" in str(s.get("with", {}).get("name", ""))
    ]
    assert uploads == [upload]
    # The applications writer downloads exactly that artifact, and only on an apply.
    writer = _repair_job("applications")
    assert own_condition(writer) == (
        "inputs.repair == 'application-backfill' && inputs.repair_mode == 'apply'"
    )
    downloads = [
        s
        for s in writer["steps"]
        if str(s.get("uses", "")).startswith("actions/download-artifact@")
    ]
    assert [d["with"]["name"] for d in downloads] == ["repair-plan-${{ github.run_id }}"]
    # Never committed: the plan lands under the runner's temp directory, outside
    # the checkout, and the writer's commit stages the corpus pointer and data/.
    commit = writer["steps"][_step_names(writer["steps"]).index("Commit the back-filled corpus")]
    staged = [line.strip() for line in str(commit["run"]).splitlines() if "git add" in line]
    assert staged == ["git add corpus/corpus.db.ref", "git add data/"]


def test_no_plan_text_reaches_a_step_summary_or_log() -> None:
    """The PII carve-out's *never printed*: the plan file is only ever a CLI argument.

    In the parse job and the applications writer, the plan's path is named
    only as `--plan-out` (the walk writes it) and `--from-plan` (the writer
    reads it), and by the downloaded-file check; no step cats, greps, jq's or
    otherwise echoes it, so what reaches a log or the step summary is the
    command's own ledger — counts and parsed fields, pinned free of the served
    record by tests/test_application_backfill.py.
    """
    allowed = (
        '--plan-out "${HANDOFF_PLAN}"',
        '--from-plan "${HANDOFF_PLAN}"',
        '"f plan.json"',
        "one plan.json file",
    )
    for job in ("handoff-parse", "applications"):
        for step in _repair_steps(job):
            run = str(step.get("run", ""))
            for token in allowed:
                run = run.replace(token, "")
            assert "HANDOFF_PLAN" not in run, (job, step.get("name"))
            assert "plan.json" not in run, (job, step.get("name"))
            # An action handed the plan's path (other than the one upload and
            # the one download, which name the directory) could print it.
            with_text = yaml.safe_dump(step.get("with", {}))
            if "plan.json" in with_text or "HANDOFF_PLAN" in with_text:
                assert step.get("name") == "Upload the plan", (job, step.get("name"))
    # The walk and the writer pipe the CLI's ledger, and nothing else, into the summary.
    expected = {
        ("handoff-parse", "Walk the application back-fill"): ['| tee -a "$GITHUB_STEP_SUMMARY"'],
        ("applications", "Land the planned applications"): [
            '| tee -a "$GITHUB_STEP_SUMMARY" || status=$?'
        ],
    }
    for (job, name), lines in expected.items():
        steps = _repair_steps(job)
        run = str(steps[_step_names(steps).index(name)]["run"])
        summary = [line.strip() for line in run.splitlines() if "GITHUB_STEP_SUMMARY" in line]
        assert summary == lines, (job, summary)


def test_the_application_writer_validates_the_whole_plan_before_it_writes() -> None:
    """The PII carve-out's limit on content is the writer's whole-plan check.

    The writer reads the plan through `--from-plan` with its bound, which
    re-checks it whole (`apply_application_plan`) and refuses a plan carrying
    anything beyond supremecourt.gov docket JSON and the fields parsed from it
    before the first write; the downloaded artifact is checked to be the one
    plan file first.
    """
    steps = _repair_steps("applications")
    names = _step_names(steps)
    check = names.index("Check the downloaded plan")
    land = names.index("Land the planned applications")
    assert check < land
    run = _norm(str(steps[land]["run"]).replace("\\\n", " "))
    assert (
        'uv run fedcourts backfill-applications --term "${REPAIR_TARGET}" '
        '--from-plan "${HANDOFF_PLAN}" --apply --max-rows "${REPAIR_BOUND}"'
    ) in run


def test_the_ocr_plan_text_is_only_ever_a_cli_argument() -> None:
    """The OCR plan's carve-out's *never printed*, as on the application plan.

    The plan carries text read off the filings, a self-represented filer's
    contact details among it. In the parse and the writer its path is named
    only as `--plan-out` and `--from-plan` and in the downloaded-file check,
    and the writer suspends workflow commands while the ledger that echoes the
    plan's identifiers prints.
    """
    allowed = (
        '--plan-out "${HANDOFF_PLAN}"',
        '--from-plan "${HANDOFF_PLAN}"',
        "'f plan/plan.json'",
        "one plan.json",
    )
    for job, name in (
        ("handoff-parse", "Read the scanned filings"),
        ("handoff-parse", "Re-cut the head-cut filings"),
        ("handoff-parse", "Fetch the missing documents"),
        ("documents", "Check the downloaded plan"),
        ("documents", "Write the recovered filings"),
        ("documents", "Write the re-cut filings"),
        ("documents", "Write the back-filled documents"),
        ("documents-dry-run", "Check the downloaded plan"),
        ("documents-dry-run", "Read the re-cut plan against the stored filings"),
    ):
        run = str(_named_step("run-repair.yml", job, name)["run"])
        for token in allowed:
            run = run.replace(token, "")
        assert "HANDOFF_PLAN" not in run and "plan.json" not in run, (job, name)
    for job, name, printed in (
        ("documents", "Write the recovered filings", "summarize /tmp/ocr-apply.txt"),
        ("documents", "Write the re-cut filings", "summarize /tmp/recut-apply.txt"),
        ("documents", "Write the back-filled documents", "summarize /tmp/document-apply.txt"),
        (
            "handoff-parse",
            "Fetch the missing documents",
            'head -c 300000 /tmp/document-parse.txt >> "$GITHUB_STEP_SUMMARY"',
        ),
        (
            "documents-dry-run",
            "Read the re-cut plan against the stored filings",
            'head -c 300000 /tmp/recut-dry.txt >> "$GITHUB_STEP_SUMMARY"',
        ),
        (
            "handoff-parse",
            "Re-cut the head-cut filings",
            'head -c 300000 /tmp/recut-parse.txt >> "$GITHUB_STEP_SUMMARY"',
        ),
    ):
        land = str(_named_step("run-repair.yml", job, name)["run"])
        invocation = land.index("uv run fedcourts")
        assert land.index('echo "::stop-commands::${stop_token}"') < invocation, name
        resume = land.index('echo "::${stop_token}::"')
        assert resume > land.index(printed) > invocation, name


def test_the_documents_writer_mints_its_app_token_only_after_the_push() -> None:
    """No GitHub write credential exists while the plan is being landed."""
    steps = _repair_steps("documents")
    names = _step_names(steps)
    for landing in (
        "Write the recovered filings",
        "Write the re-cut filings",
        "Write the back-filled documents",
    ):
        land = names.index(landing)
        assert "uv run fedcourts corpus-push" in str(steps[land]["run"]), landing
        assert names.index("Mint app token") > land, landing
    assert "app-token" not in yaml.safe_dump(steps[: names.index("Mint app token")])
    roles = [
        n for n, s in zip(names, steps, strict=True) if "AWS_ROLE_TO_ASSUME" in yaml.safe_dump(s)
    ]
    assert roles == ["Configure AWS credentials (corpus S3 remote, read-write)"]


def test_the_recut_dry_run_reader_holds_the_read_only_role_alone() -> None:
    """The re-cut's dry run reads the stored text after the parse, and writes nothing.

    The read-only role and nothing else: no `corpus-write` lock (it pushes
    nothing, and holding the group for a read would queue the scheduled writer
    windows behind it), no remote-writes switch, no App token, no read-write
    role. Both files by artifact id, checked before anything reads them, and
    the one CLI call is the reader without `--apply`.
    """
    job = _repair_job("documents-dry-run")
    assert own_needs(job) == ["validate", "handoff-projection", "handoff-parse"]
    assert own_condition(job) == (
        "inputs.repair == 'recut' && inputs.repair_mode != 'apply' "
        "&& needs.handoff-parse.outputs.plan-artifact != '' "
        "&& needs.handoff-projection.outputs.projection-artifact != ''"
    )
    assert job["environment"] == "prod"
    assert job["permissions"] == {"contents": "read", "id-token": "write"}
    assert "concurrency" not in job
    text = yaml.safe_dump(job)
    for forbidden in (
        "FEDCOURTS_REMOTE_WRITES",
        "app-token",
        "secrets.",
        "AWS_ROLE_TO_ASSUME }}",
        "configure-aws-credentials",
        "corpus-push",
        "git commit",
    ):
        assert forbidden not in text, f"the dry-run reader reaches {forbidden!r}"
    assert "corpus-readonly" in text
    names = _step_names(job["steps"])
    assert names.index("Check the downloaded plan") < names.index(
        "Read the re-cut plan against the stored filings"
    )
    argvs = [
        argv
        for step in job["steps"]
        for argv in command_argv(str(step.get("run", "")), ("uv", "run", "fedcourts"))
    ]
    assert len(argvs) == 1 and argvs[0][0] == "recut-documents"
    assert "--from-plan" in argvs[0] and "--apply" not in argvs[0]


def test_the_evaluate_cell_provisions_its_snapshot_before_its_opinion() -> None:
    """Snapshot first, opinion second — the order the grader's slot depends on.

    `provision-snapshot` empties the record subtrees it owns, the opinion slot
    among them, because a body postdates every predict moment and must never
    survive into a forecaster's record. That makes the two steps order-dependent
    in one direction only: reversed, the evaluate cell's opinion is staged and
    then silently blanked, and the semantic family's coverage census would read
    the gap as the Court having written nothing to grade against.
    """
    steps = [
        step
        for job in _load("run-evaluate.yml")["jobs"].values()
        for step in job.get("steps", []) or []
        if "provision-snapshot" in (step.get("run") or "")
        or "provision-opinion" in (step.get("run") or "")
    ]
    order = ["snapshot" if "provision-snapshot" in step["run"] else "opinion" for step in steps]
    assert order == ["snapshot", "opinion"], order


def test_the_evaluate_cell_stages_every_writing_on_every_row() -> None:
    """`--writings` is passed unconditionally, pilot row or not.

    The registered forecast-document grade checks a forecast of who writes
    separately against the concurrences and dissents, so every evaluate cell
    stages them; a row-keyed condition would let a registered cell grade
    without the writings its prompt names.
    """
    [step] = [
        step
        for job in _load("run-evaluate.yml")["jobs"].values()
        for step in job.get("steps", []) or []
        if "provision-opinion" in (step.get("run") or "")
    ]
    assert "PILOT_SECTION" not in (step.get("env") or {})
    run = step["run"]
    assert run.strip() == (
        'uv run fedcourts provision-opinion --court "$COURT_ID" --docket "$DOCKET_ID" --writings'
    )


def test_the_settled_case_cascades_keep_both_of_their_refusals() -> None:
    """The cascade legs' two guards, pinned where they are invisible at runtime.

    `--require-predictions` and `--require-record` are the only two things that
    make a green cascade leg over the settled case mean anything: without the
    first, an agent that finishes blocked exits 0 over a validly-empty ledger;
    without the second, a cell with no snapshot, no `context.json` and no
    documents certifies a production posture it never ran in. Both fail *open*
    if the flag is dropped — the run goes green — so nothing at runtime would
    report the loss. Both legs carry them: the engine smoke, and the token-free
    stub leg that exercises the same seam and refusal at no cost.
    """
    lines = [
        line
        for run in _run_blocks(_load("integration-test.yml"))
        for line in run.replace("\\\n", " ").splitlines()
        if "local-cascade" in line and not line.lstrip().startswith("#")
    ]
    # The settled case is the plan job's `$COURT`/`$DOCKET`; the collect leg's
    # fixture cells name their own case and are not this guard's subject.
    settled = [line for line in lines if '--court "$COURT"' in line]
    engines = sorted(
        "real" if '--engine "$ENGINE"' in line else "stub" if "--engine stub" in line else "?"
        for line in settled
    )
    assert engines == ["real", "stub"], settled
    for line in settled:
        assert "--require-predictions" in line, line
        assert "--require-record" in line, line


#: The runner image every workflow job runs on, named exactly.
PINNED_RUNNER = "ubuntu-26.04"


def test_every_workflow_job_runs_on_the_pinned_runner_image() -> None:
    """Every job names the pinned runner image, never a moving alias.

    The runner image sits under every cell, writer and gate but is no input to
    the process digest, so a moving label such as `ubuntu-latest` changes the
    harness under unchanged digests whenever GitHub re-points it — and during
    a phased migration two runs of one workflow can land on different images.
    A move to a new image is a deliberate edit of this constant and every job,
    with its own integration run and freeze-record note. Checked per job rather
    than per file, so a new job or workflow inherits it.
    """
    checked = 0
    for path in sorted(WORKFLOWS.glob("*.y*ml")):
        for name, job in (_load(path.name).get("jobs") or {}).items():
            if "uses" in job:
                # A reusable-workflow call takes its runner from the callee, so
                # only a callee in this repo — whose own jobs this test checks —
                # keeps the pin; an external one would escape it unseen.
                assert str(job["uses"]).startswith("./"), (
                    f"{path.name}: job {name!r} calls an external workflow "
                    f"({job['uses']}) whose runner this pin cannot see"
                )
                continue
            assert job.get("runs-on") == PINNED_RUNNER, (
                f"{path.name}: job {name!r} runs on {job.get('runs-on')!r}, "
                f"not the pinned {PINNED_RUNNER!r}"
            )
            checked += 1
    assert checked >= 50, f"only {checked} jobs checked — did the workflow glob move?"


def test_the_merits_forecasts_leave_without_their_record_and_only_after_a_scan() -> None:
    """A merits replay cell's forecast is what the grading pilot reads, and its
    provisioned record holds stored snapshot and document text, which never
    leaves the runner: the kept tree is the harness's allowlist, so the upload
    reads it and nothing else, and refuses a tree holding anything but regular
    files and directories. The cells ran with their engine's credential in
    reach and wrote free text, so the upload waits on a scan for the key
    and for credential shapes, and a fault there withholds the forecasts
    without failing the job that hands off the report."""
    steps = _load("run-backtest.yml")["jobs"]["backtest"]["steps"]
    [merits] = [s for s in steps if "fedcourts merits-backtest \\" in str(s.get("run") or "")]
    assert '--keep-cells "$RUNNER_TEMP/merits-cells"' in merits["run"]
    assert '[ "$BT_LIMIT" -gt 20 ]' in merits["run"]
    collect = next(i for i, step in enumerate(steps) if step.get("id") == "forecasts")
    run = str(steps[collect]["run"])
    assert "! -type f ! -type d" in run
    assert run.index("! -type f ! -type d") < run.index("scan-diff-for-secrets")
    assert "uv run fedcourts scan-diff-for-secrets" in run
    assert '--run-id "$run_id"' in run
    assert "--known-secret-env GEMINI_API_KEY" in run
    assert "OPENAI_API_KEY" not in run, "the codex lane held a proxy port, not a key"
    assert "ANTHROPIC_API_KEY" not in run, "the claude lane held a token file, not a key"
    assert run.index("scan-diff-for-secrets") < run.index('echo "present=true"')
    assert steps[collect].get("continue-on-error") is True
    [upload] = [
        i
        for i, step in enumerate(steps)
        if "upload-artifact" in str(step.get("uses") or "")
        and step["with"]["name"] == MERITS_FORECASTS
    ]
    assert collect < upload
    assert steps[upload]["with"]["path"] == "${{ steps.forecasts.outputs.dir }}"
    # The step re-applies the allowlist and withholds on any other file.
    assert "outside the forecast allowlist" in run
    assert 'mktemp -d "$RUNNER_TEMP/merits-forecasts.XXXXXXXX"' in run
    assert "steps.forecasts.outputs.present == 'true'" in steps[upload]["if"]


def test_the_application_labeling_mode_reads_its_frame_off_the_mode_alone() -> None:
    """The two labeling modes differ only in the frame and the labels file they name.

    Every job of the labeling lane reads ``QP_FRAME`` and ``LABELS_NAME`` off
    the same mode expression, so the extract, the measurement and the PR can
    never name different frames, and each frame's fixed PR branch is its own.
    """
    wf = _load("run-analytics.yml")
    triggers = wf.get("on") or wf.get(True) or {}
    modes = triggers["workflow_dispatch"]["inputs"]["mode"]["options"]
    assert {"qp-topic-label", "qp-topic-label-applications"} <= set(modes)
    frame = "${{ needs.qp-topic-resolve.outputs.frame }}"
    name = "${{ needs.qp-topic-resolve.outputs.labels-name }}"
    for job in ("qp-topic-extract", "qp-topic-label", "qp-topic-publish"):
        env = wf["jobs"][job]["env"]
        assert _norm(env["QP_FRAME"]) == frame, job
        assert _norm(env["LABELS_NAME"]) == name, job
        assert "qp-topic-resolve" in wf["jobs"][job]["needs"], job
    # The resolve job is the one reader of the mode and the crons: it gates on
    # both labeling modes and both labeling crons, and its step maps each to
    # exactly one frame and labels file.
    resolve = wf["jobs"]["qp-topic-resolve"]
    gate = _norm(resolve["if"])
    assert "inputs.mode == 'qp-topic-label' || inputs.mode == 'qp-topic-label-applications'" in (
        gate
    )
    crons = _schedule("run-analytics.yml")
    run = next(s for s in resolve["steps"] if s.get("id") == "resolve")["run"]
    for cron, mode in (
        ("8 9 * * 6", "qp-topic-label"),
        ("4 9 * * 0", "qp-topic-label-applications"),
    ):
        assert cron in crons
        assert f"startsWith(github.event.schedule, '{cron.split()[0]} ')" in gate
        assert f'"schedule:{cron}") mode={mode}; scheduled=true ;;' in run
    assert "qp-topic-label) frame=petitions; labels=qp-topics.json ;;" in run
    assert (
        "qp-topic-label-applications) frame=applications; labels=qp-topics-applications.json ;;"
        in run
    )
    assert wf["jobs"]["qp-topic-extract"]["if"].startswith(
        "${{ needs.qp-topic-resolve.outputs.mode != ''"
    )
    extract = next(s for s in wf["jobs"]["qp-topic-extract"]["steps"] if s.get("id") == "extract")
    assert 'qp-corpus --frame "$QP_FRAME"' in extract["run"]
    measure = next(s for s in wf["jobs"]["qp-topic-label"]["steps"] if s.get("id") == "measure")
    assert measure["with"]["frame"] == "${{ env.QP_FRAME }}"
    publish = next(
        s
        for s in wf["jobs"]["qp-topic-publish"]["steps"]
        if s.get("name") == "Open or update the labels PR, and merge it once green"
    )
    branch = _norm(publish["env"]["BRANCH"])
    assert "'qp-topics/applications-refresh'" in branch and "'qp-topics/refresh'" in branch
    assert "needs.qp-topic-resolve.outputs.frame == 'applications'" in branch


def test_the_docket_only_petition_mode_is_a_third_frame_of_the_labeling_lane() -> None:
    """`qp-topic-label-petition-dockets` reuses the lane and differs only by frame.

    The resolve job maps the mode to the `petition-dockets` frame and its own
    labels file, with no cron; the measure composite admits the frame; and the
    extract's pending-batch read and the publish job name the frame's own fixed
    branch, which the labels jail and the `paths` and `main-base` selectors know.
    """
    wf = _load("run-analytics.yml")
    triggers = wf.get("on") or wf.get(True) or {}
    mode = "qp-topic-label-petition-dockets"
    assert mode in triggers["workflow_dispatch"]["inputs"]["mode"]["options"]
    resolve = wf["jobs"]["qp-topic-resolve"]
    assert f"inputs.mode == '{mode}'" in _norm(resolve["if"])
    run = next(s for s in resolve["steps"] if s.get("id") == "resolve")["run"]
    assert f"{mode}) frame=petition-dockets; labels=qp-topics-petition-dockets.json ;;" in run
    assert f"mode={mode}; scheduled=true" not in run
    branch_name = "qp-topics/petition-dockets-refresh"
    carry = next(s for s in wf["jobs"]["qp-topic-extract"]["steps"] if s.get("id") == "carry")
    publish = next(
        s
        for s in wf["jobs"]["qp-topic-publish"]["steps"]
        if s.get("name") == "Open or update the labels PR, and merge it once green"
    )
    clause = f"needs.qp-topic-resolve.outputs.frame == 'petition-dockets' && '{branch_name}'"
    for step in (carry, publish):
        assert clause in _norm(step["env"]["BRANCH"])
    assert LABEL_BRANCHES[branch_name] == "data/qp-topics/qp-topics-petition-dockets.json"
    ci = (REPO_ROOT / ".github/workflows/ci.yml").read_text()
    assert f"|{branch_name}|" in ci
    assert f"github.head_ref == '{branch_name}'" in ci
    action = (REPO_ROOT / ".github/actions/qp-topic-measure/action.yml").read_text()
    assert "petitions|applications|petition-dockets) ;;" in action


def test_a_replicate_mode_labels_the_reference_alone_and_publishes_no_labels() -> None:
    """The two replicate modes reuse the labeling lane with one switch, `replicate`.

    The resolve job maps each to its frame with ``replicate=true``; the extract
    then cuts the reference rows alone, the measure step records the run instead
    of writing a labels file, and neither the spend record nor the hand-off
    counts the replicate's successful measurement as a published one — so the
    publish job lands the spend record alone.
    """
    wf = _load("run-analytics.yml")
    triggers = wf.get("on") or wf.get(True) or {}
    modes = triggers["workflow_dispatch"]["inputs"]["mode"]["options"]
    assert {"qp-topic-replicate", "qp-topic-replicate-applications"} <= set(modes)
    resolve = wf["jobs"]["qp-topic-resolve"]
    assert (
        "inputs.mode == 'qp-topic-replicate' || inputs.mode == 'qp-topic-replicate-applications'"
        in _norm(resolve["if"])
    )
    run = next(s for s in resolve["steps"] if s.get("id") == "resolve")["run"]
    assert "qp-topic-replicate) frame=petitions; labels=qp-topics.json; replicate=true ;;" in run
    assert (
        "qp-topic-replicate-applications) frame=applications; "
        "labels=qp-topics-applications.json; replicate=true ;;" in run
    )
    # No cron resolves to a replicate.
    assert "replicate=false" in run
    assert resolve["outputs"]["replicate"] == "${{ steps.resolve.outputs.replicate }}"
    extract = next(s for s in wf["jobs"]["qp-topic-extract"]["steps"] if s.get("id") == "extract")
    assert extract["env"]["REPLICATE"] == "${{ needs.qp-topic-resolve.outputs.replicate }}"
    assert 'if [ "$REPLICATE" = true ]; then' in extract["run"]
    assert "cut_args+=(--reference-only)" in extract["run"]
    label_steps = wf["jobs"]["qp-topic-label"]["steps"]
    measure = next(s for s in label_steps if s.get("id") == "measure")
    assert "outputs.replicate == 'true'" in _norm(measure["with"]["replicate-out"])
    for step_id in ("spend", "stage_publish"):
        step = next(s for s in label_steps if s.get("id") == step_id)
        assert "needs.qp-topic-resolve.outputs.replicate != 'true'" in _norm(
            step["env"]["MEASURED"]
        ), step_id
    spend = next(s for s in label_steps if s.get("id") == "spend")
    assert '--replicate-file "$RUNNER_TEMP/qp-replicate.json"' in spend["run"]
    assert measure["with"]["prompt-file"] == "${{ needs.qp-topic-resolve.outputs.prompt }}"
    # The publish runner, which no agent held, refuses labels in a replicate's hand-off.
    revalidate = next(
        s for s in wf["jobs"]["qp-topic-publish"]["steps"] if s.get("id") == "revalidate"
    )
    assert revalidate["env"]["REPLICATE"] == "${{ needs.qp-topic-resolve.outputs.replicate }}"
    assert "a replicate's hand-off carries a labels file" in revalidate["run"]
    action = (REPO_ROOT / ".github" / "actions" / "qp-topic-measure" / "action.yml").read_text()
    assert '--replicate-out "$REPLICATE_OUT" --prompt-file "$PROMPT_FILE"' in action


def test_a_scheduled_label_run_takes_the_dispatch_default_model() -> None:
    """A schedule carries no inputs, so the resolve job supplies the model.

    It must be the dispatch input's own default — the model the smoke
    certifies — and the closed set it refuses outside of must be the input's
    choice list, since the value is spliced into the agent's `claude_args`.
    """
    wf = _load("run-analytics.yml")
    triggers = wf.get("on") or wf.get(True) or {}
    model = triggers["workflow_dispatch"]["inputs"]["label_model"]
    run = next(s for s in wf["jobs"]["qp-topic-resolve"]["steps"] if s.get("id") == "resolve")[
        "run"
    ]
    assert f'model="${{MODEL:-{model["default"]}}}"' in run
    assert f"\n  {'|'.join(model['options'])}) ;;" in run


def test_a_scheduled_label_run_stands_down_on_a_converged_frame() -> None:
    """Only a scheduled run passes `--converged-ok`, and every later job keys on `owed`."""
    wf = _load("run-analytics.yml")
    extract = wf["jobs"]["qp-topic-extract"]
    step = next(s for s in extract["steps"] if s.get("id") == "extract")
    assert step["env"]["SCHEDULED"] == "${{ needs.qp-topic-resolve.outputs.scheduled }}"
    assert 'if [ "$SCHEDULED" = true ]; then\n  cut_args=(--converged-ok)' in step["run"]
    assert 'echo "owed=false" >> "$GITHUB_OUTPUT"' in step["run"]
    assert extract["outputs"]["owed"] == "${{ steps.extract.outputs.owed }}"
    assert _norm(wf["jobs"]["qp-topic-approval"]["if"]).startswith(
        "${{ needs.qp-topic-extract.outputs.owed == 'true'"
    )
    assert _norm(wf["jobs"]["qp-topic-label"]["if"]).startswith(
        "${{ needs.qp-topic-approval.result == 'success'"
    )


def test_the_documents_writer_rereads_the_tip_around_its_dedupe() -> None:
    """The dedupe's refusal guard reads committed `data/`, which a collect PR can
    move under it: the writer fast-forwards before the merge, and its commit
    refuses output that landed since under a case the merge moved away from."""
    steps = {str(step.get("name")): step for step in _repair_steps("documents")}
    dedupe = str(steps["Dedupe live-minted duplicate rows"]["run"])
    assert dedupe.index("git merge --ff-only FETCH_HEAD") < dedupe.index("dedupe-live-rows --apply")
    commit = str(steps["Commit the documents pointer"]["run"])
    # Without `--no-renames` a moved directory reads as renamed, not deleted.
    assert "--no-renames --name-only --diff-filter=D HEAD -- data/cases" in commit
    assert commit.index("merged away since it ran") < commit.index("git commit -m")


def test_the_side_coding_mode_rides_the_labeling_lane_on_its_own_frame() -> None:
    """The merits side coder is the labeling lane's third frame.

    It reads its frame, artifact directory and prompt off the resolve job like
    the topic frames, keeps its modes sidecar away from the agent (uploaded as
    its own artifact, downloaded only after the agent step and outside the one
    granted directory), stamps its codes on the same gate the measure step
    runs on, and lands on its own fixed branch, which `main-base` admits.
    """
    wf = _load("run-analytics.yml")
    triggers = wf.get("on") or wf.get(True) or {}
    assert "alignment-side-code" in triggers["workflow_dispatch"]["inputs"]["mode"]["options"]
    assert {"cron": "14 9 * * 4"} in triggers["schedule"]
    resolve = wf["jobs"]["qp-topic-resolve"]
    assert "startsWith(github.event.schedule, '14 ')" in _norm(resolve["if"])
    assert "inputs.mode == 'alignment-side-code'" in _norm(resolve["if"])
    run = next(s for s in resolve["steps"] if s.get("id") == "resolve")["run"]
    assert '"schedule:14 9 * * 4") mode=alignment-side-code; scheduled=true ;;' in run
    assert "alignment-side-code) frame=alignment-sides; labels=alignment-side-codes.json ;;" in run
    assert (
        "alignment-sides) dir=data/merits-alignment; "
        "prompt=.github/prompts/alignment-side-code.md ;;"
    ) in run
    assert "*) dir=data/qp-topics; prompt=.github/prompts/qp-topic-label.md ;;" in run

    extract = next(s for s in wf["jobs"]["qp-topic-extract"]["steps"] if s.get("id") == "extract")
    assert '--modes-out "$RUNNER_TEMP/alignment-modes.json"' in extract["run"]

    steps = wf["jobs"]["qp-topic-label"]["steps"]
    index = {s.get("id") or s.get("name"): i for i, s in enumerate(steps)}
    download = steps[index["modes"]]
    assert download["with"] == {
        "name": "alignment-modes",
        "path": "${{ runner.temp }}/alignment-modes",
    }, "the modes sidecar lands outside the qp-io grant"
    assert index["label"] < index["pristine"] < index["modes"] < index["side_codes"]
    side = steps[index["side_codes"]]
    gate = _norm(side["if"])
    for clause in (
        "env.QP_FRAME == 'alignment-sides'",
        "steps.pristine.outcome == 'success'",
        "steps.modes.outcome == 'success'",
        "steps.label_lines.outputs.lines == needs.qp-topic-extract.outputs.batch-rows",
    ):
        assert clause in gate, clause
    assert "steps.label.outcome" not in gate
    assert "uv run fedcourts alignment-side-codes" in side["run"]
    # The extract sits in the agent's writable directory and the stamp reads
    # grant dates from it, so its digest is fixed at the extract job and checked.
    assert extract_job_outputs_digest(wf)
    assert side["env"]["EXTRACT_SHA256"] == "${{ needs.qp-topic-extract.outputs.extract-sha256 }}"
    assert "/usr/bin/sha256sum --check --status" in side["run"]
    assert side["run"].index("sha256sum") < side["run"].index("alignment-side-codes")
    assert '--modes "$RUNNER_TEMP/alignment-modes/alignment-modes.json"' in side["run"]
    measure = steps[index["measure"]]
    assert "env.QP_FRAME != 'alignment-sides'" in _norm(measure["if"])

    # The committed record leaves the agent's tree on every frame, and the
    # pristine assertion restores it from the commit before anything reads it.
    aside = steps[index["Move the committed record out of the labeler's tree"]]
    assert "if" not in aside, "the record fence must not carry an `if:`"
    assert index["Move the committed record out of the labeler's tree"] < index["label"]
    assert 'mv data "$RUNNER_TEMP/record-aside/data"' in aside["run"]
    assert 'mv metrics "$RUNNER_TEMP/record-aside/metrics"' in aside["run"]
    restore = steps[index["pristine"]]["run"]
    assert restore.index("rm -rf data metrics") < restore.index("git checkout -- data metrics")
    assert "git status --porcelain -- data metrics" in restore

    for job in ("qp-topic-extract", "qp-topic-publish"):
        branch = next(s for s in wf["jobs"][job]["steps"] if "BRANCH" in (s.get("env") or {}))[
            "env"
        ]["BRANCH"]
        assert "needs.qp-topic-resolve.outputs.frame == 'alignment-sides'" in branch
        assert "'merits-alignment/side-codes'" in branch
    ci = _norm(_load("ci.yml")["jobs"]["main-base"]["if"])
    assert "github.head_ref == 'merits-alignment/side-codes'" in ci


def extract_job_outputs_digest(wf: dict[str, Any]) -> bool:
    """Whether the labeling extract job publishes the extract's digest as an output."""
    job = wf["jobs"]["qp-topic-extract"]
    step = next(s for s in job["steps"] if s.get("id") == "extract")
    return (
        job["outputs"].get("extract-sha256") == "${{ steps.extract.outputs.extract-sha256 }}"
        and 'sha256sum "$RUNNER_TEMP/qp-texts.json"' in step["run"]
    )


def test_the_side_codes_are_restamped_where_no_agent_ran() -> None:
    """The harness fields are stamped again on the publish runner.

    The labeling job's stamp ran beside its agent, so the publish job
    re-stamps from the coder's lines, the digest-checked extract and the
    modes sidecar, ahead of the re-validation, and publishes that file.
    """
    wf = _load("run-analytics.yml")
    publish = wf["jobs"]["qp-topic-publish"]["steps"]
    names = [s.get("id") or s.get("name") for s in publish]
    restamp = publish[names.index("restamp")]
    assert names.index("Download the measured artifact") < names.index("restamp")
    assert names.index("restamp") < names.index("revalidate")
    assert "sha256sum --check --status" in restamp["run"]
    assert restamp["env"]["EXTRACT_SHA256"] == (
        "${{ needs.qp-topic-extract.outputs.extract-sha256 }}"
    )
    assert '--codes "$lines"' in restamp["run"]
    assert 'cp "${LABELS_DIR}/${LABELS_NAME}" "$dir/${LABELS_NAME}"' in restamp["run"]
    assert 'cp "$RUNNER_TEMP/restamp-report.txt" "$dir/measured.txt"' in restamp["run"]
    downloads = {
        s["with"]["name"]: s for s in publish if "download-artifact" in str(s.get("uses") or "")
    }
    assert {"qp-publish", "qp-texts", "alignment-modes"} == set(downloads)


def test_the_alignment_fit_is_computed_read_only_and_published_reviewed() -> None:
    """The fit job holds the corpus read-only role and no write credential; the
    publish job holds the App token and no corpus role, checks the file adds one
    Term, and opens a reviewed PR on its own fixed branch, never merging it."""
    wf = _load("run-analytics.yml")
    modes = wf[True]["workflow_dispatch"]["inputs"]["mode"]["options"]
    assert "alignment-fit" in modes
    fit = wf["jobs"]["alignment-fit"]
    assert fit["permissions"] == {"contents": "read", "id-token": "write"}
    fit_text = json.dumps(fit)
    assert "create-github-app-token" not in fit_text
    assert "AWS_ROLE_TO_ASSUME_READONLY" in fit_text
    assert "fedcourts alignment-fit --term" in fit_text
    publish = wf["jobs"]["alignment-fit-publish"]
    assert publish["permissions"] == {"contents": "read"}
    publish_text = json.dumps(publish)
    assert "corpus-readonly" not in publish_text
    assert "id-token" not in publish_text
    names = [s.get("id") or s.get("name") for s in publish["steps"]]
    assert names.index("check") < names.index("app-token")
    assert "fedcourts assert-alignment-fits" in publish_text
    assert "gh pr merge" not in publish_text and "merge-when-green" not in publish_text
    pr = next(s for s in publish["steps"] if s.get("name") == "Open the review PR")
    # A fit under review is never replaced by a second dispatch.
    assert pr["run"].index("--state open") < pr["run"].index("push --force")
    assert pr["env"]["BRANCH"] == "merits-alignment/fits"
    assert pr["if"] == "${{ github.ref == 'refs/heads/main' }}"
    gate = wf["jobs"]["run-gate"]["needs"]
    assert "alignment-fit" in gate and "alignment-fit-publish" in gate
    ci = _norm(_load("ci.yml")["jobs"]["main-base"]["if"])
    assert "github.head_ref == 'merits-alignment/fits'" in ci


def test_the_merits_coverage_check_and_its_alarm_split_their_credentials() -> None:
    """The check job reads the corpus; the alarm job writes one issue and reads none.

    One job holding both the corpus role and `issues: write` could post what
    it read. The check job therefore holds the read-only role and no issue
    write, and the alarm job the ambient issue write, no `id-token`, no
    environment and no corpus step: it sees only the artifact. The alarm also
    needs the check job to have succeeded, so a check that could not run
    leaves the issue as it stood, and it writes only on the `main` ref.
    """
    jobs = _load("run-analytics.yml")["jobs"]
    check, alarm = jobs["merits-coverage"], jobs["merits-coverage-alarm"]

    assert check["permissions"] == {"contents": "read", "id-token": "write"}
    assert any("corpus-readonly" in str(s.get("uses") or "") for s in check["steps"])
    run = next(s["run"] for s in check["steps"] if "merits-coverage-check" in str(s.get("run")))
    assert '[ "$status" -ne 0 ] && [ "$status" -ne 3 ]' in run, (
        "an alarm (exit 3) must reach the alarm job; any other failure must not"
    )

    assert alarm["permissions"] == {"contents": "read", "issues": "write"}
    assert "merits-coverage" in alarm["needs"]
    assert "needs.merits-coverage.result == 'success'" in _norm(alarm["if"])
    assert not any("corpus" in str(s.get("uses") or "") for s in alarm["steps"])
    writers = [s for s in alarm["steps"] if "GH_TOKEN" in (s.get("env") or {})]
    assert [s["if"] for s in writers] == ["${{ github.ref == 'refs/heads/main' }}"]
    assert "merits-coverage-alarm" in writers[0]["run"]


def test_the_order_reconciliation_splits_its_read_from_its_issue_write() -> None:
    """The order-list reconciliation never holds a corpus role and an issue write together.

    The reconciling job fetches and parses the Court's PDFs, so the only role
    it holds is the read-only one, with no issue write; the alarm job holds
    the ambient issue write, no `id-token`, no environment and no corpus step,
    and sees only the artifact. The alarm needs the reconciliation to have
    succeeded, so one that could not run leaves the issue as it stood, and it
    writes only on the `main` ref.
    """
    jobs = _load("run-analytics.yml")["jobs"]
    check, alarm = jobs["order-reconcile"], jobs["order-reconcile-alarm"]

    assert check["permissions"] == {"contents": "read", "id-token": "write"}
    assert any("corpus-readonly" in str(s.get("uses") or "") for s in check["steps"])
    run = next(s["run"] for s in check["steps"] if "fedcourts order-reconcile" in str(s.get("run")))
    assert '[ "$status" -ne 0 ] && [ "$status" -ne 3 ]' in run, (
        "an alarm (exit 3) must reach the alarm job; any other failure must not"
    )

    assert alarm["permissions"] == {"contents": "read", "issues": "write"}
    assert "order-reconcile" in alarm["needs"]
    assert "needs.order-reconcile.result == 'success'" in _norm(alarm["if"])
    assert not any("corpus" in str(s.get("uses") or "") for s in alarm["steps"])
    writers = [s for s in alarm["steps"] if "GH_TOKEN" in (s.get("env") or {})]
    assert [s["if"] for s in writers] == ["${{ github.ref == 'refs/heads/main' }}"]
    assert "order-reconcile-alarm" in writers[0]["run"]


def test_the_coverage_verdict_splits_its_read_from_its_issue_write() -> None:
    """The forecast-coverage verdict never holds a corpus role and an issue write together.

    The verdict job holds the read-only role and no issue write; the alarm job
    holds the ambient issue write, no `id-token`, no environment and no corpus
    step, and sees only the artifact. The alarm needs the verdict job to have
    succeeded, so a verdict that was never reached leaves the issue as it
    stood, and it writes only on the `main` ref. The verdict job gates on its
    own cron, so no other schedule tick starts it.
    """
    workflow = _load("run-analytics.yml")
    jobs = workflow["jobs"]
    check, alarm = jobs["coverage-verdict"], jobs["coverage-verdict-alarm"]

    assert check["permissions"] == {"contents": "read", "id-token": "write"}
    assert any("corpus-readonly" in str(s.get("uses") or "") for s in check["steps"])
    run = next(
        s["run"] for s in check["steps"] if "fedcourts coverage-verdict" in str(s.get("run"))
    )
    assert '[ "$status" -ne 0 ] && [ "$status" -ne 3 ]' in run, (
        "an alarm (exit 3) must reach the alarm job; any other failure must not"
    )
    assert "coverage-verdict --sg-list" in run, (
        "the daily verdict reads the Solicitor General's listing; docs/security.md says so"
    )
    crons = [entry["cron"] for entry in workflow[True]["schedule"]]
    assert [c for c in crons if c.startswith("9 ")] == ["9 16 * * *"]
    assert "startsWith(github.event.schedule, '9 ')" in _norm(check["if"])

    assert alarm["permissions"] == {"contents": "read", "issues": "write"}
    assert "coverage-verdict" in alarm["needs"]
    assert "needs.coverage-verdict.result == 'success'" in _norm(alarm["if"])
    assert not any("corpus" in str(s.get("uses") or "") for s in alarm["steps"])
    writers = [s for s in alarm["steps"] if "GH_TOKEN" in (s.get("env") or {})]
    assert [s["if"] for s in writers] == ["${{ github.ref == 'refs/heads/main' }}"]
    assert "coverage-verdict-alarm" in writers[0]["run"]


def test_a_gemini_cell_keeps_its_refused_request_as_shapes_only() -> None:
    """The client-error report stays on the runner; its distillation rides the bundle.

    gemini-cli's report holds the request a model call was refused over, which
    is the cell's prompt, record text and retrievals, and a cell artifact is
    downloadable. So the disarm step of each cell job runs the distiller into
    the bundle directory the artifact already uploads, and no step anywhere
    copies, moves or uploads a report file itself.
    """
    for name, job_name in ENGINE_WATCHDOG_CELL_JOBS.items():
        steps = _load(name)["jobs"][job_name]["steps"]
        disarm = next(s for s in steps if s.get("name") == "Disarm the engine watchdog")
        disarm_run = str(disarm["run"])
        assert "uv run fedcourts gemini-error-shapes" in disarm_run, (
            f"{name}: a refused gemini request leaves no account in the cell artifact"
        )
        assert f"--out {ENGINE_WATCHDOG_DIR}/gemini-error-shapes.json" in disarm_run
        # The step that reads the report dir holds no engine or GitHub
        # credential: its env is the cell's coordinates and paths alone.
        assert not any("secrets." in str(value) for value in disarm.get("env", {}).values()), (
            f"{name}: the disarm step, which reads the engine's temp dir, holds a secret"
        )
        for step in steps:
            text = str(step.get("run") or "") + str(step.get("with") or "")
            assert "gemini-client-error" not in text, (
                f"{name}: step {step.get('name')!r} handles a raw client-error report"
            )
