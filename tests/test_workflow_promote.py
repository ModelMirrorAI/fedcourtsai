"""The staging→main promotion gate lives in scripts/promotion-gate.sh, invoked
from two places: the `promote` dispatch workflow (the maintainer's pre-flight
driver) and ci.yml's `promotion-gate` job (the required check on the promotion
PR). These tests lock that shape: both call sites delegate to the one script,
the promote workflow stays credential-minimal (no environment, no secrets,
ambient token only), the CI job is unreachable from anything but the same-repo
staging→main PR, and the freshness matcher's run-title coupling with the
integration-test workflow holds at both ends. The `main-base` merge-routing
jail and dependabot's staging targeting live here too: routing to `main` is
policy these tests keep mechanical.
"""

import json
import os
import re
import shlex
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import pytest
import yaml

from fedcourtsai import metrics_refresh
from fedcourtsai.collect import run_branch
from fedcourtsai.finalize import FinalizeRole
from fedcourtsai.promotion_record import RECORD_FILL_PREFIX
from tests.workflow_gate import gated_jobs, own_condition

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = ROOT / ".github" / "workflows"
ACTIONS = ROOT / ".github" / "actions"
GATE_SCRIPT = ROOT / "scripts" / "promotion-gate.sh"

# The branch→environment auto-resolution the integration-test workflow applies
# wherever it consumes the deploy-environment input. YAML anchors do not work
# in workflows, so the expression is duplicated at each site; pinning the one
# literal here is what keeps the sites from drifting apart.
ENV_RESOLUTION = (
    "inputs.deploy-environment != 'auto' && inputs.deploy-environment "
    "|| (github.ref_name == 'main' && 'prod' "
    "|| (startsWith(github.ref_name, 'promote/') && 'staging' || github.ref_name))"
)

# Whether a dispatch resolves its own case, pinned whole rather than by parts:
# the conjunction is the contract. Drop the left half and a pinned dispatch
# resolves anyway, overriding the very escape hatch the staging-corpus runbook
# tells a maintainer to use; drop the right and a corpus that cannot answer
# reddens the three scenarios that never read one.
RESOLVE_GATE = (
    'inputs.docket == \'\' && contains(fromJSON(\'["gate", "offline-gate", "all", '
    '"all-offline", "ranged-reads", "corpus-service", "stub-cascade", "engine-smoke"]\'), '
    "inputs.scenario)"
)

# The four whole-suite scenarios, whose titles carry the bare scenario name
# rather than a `<scenario> / <engine>` pair. Two of them — `gate` and
# `offline-gate` — are the shapes the freshness gate accepts as evidence;
# `all` and `all-offline` render the same way and are never evidence.
# Duplicated in the run-name and the concurrency group for the same reason
# ENV_RESOLUTION is.
WHOLE_SUITE_SCENARIOS = ("gate", "offline-gate", "all", "all-offline")
WHOLE_SUITE = (
    "(" + " || ".join(f"inputs.scenario == '{name}'" for name in WHOLE_SUITE_SCENARIOS) + ")"
)

# A scheduled run carries no inputs, so every expression that reads one has a
# schedule branch in front of it: the run title, the concurrency group, and the
# plan job's scenario. The canary's title is deliberately *not* a per-scenario
# shape — it must never satisfy the freshness gate for legs it did not run.
CANARY_TITLE_BRANCH = "github.event_name == 'schedule' && 'engine-actions-smoke (canary)'"
CANARY_SCENARIO = "${{ github.event_name == 'schedule' && 'canary' || inputs.scenario }}"

# The two scenarios whose legs spend model tokens, and therefore the two whose
# required-set entries carry an engine.
ENGINE_SCENARIOS = ("engine-smoke", "engine-actions-smoke")
# The per-engine scenario the gate never requires: its legs refuse outside
# `prod`, and a red leg there reports a tool out of an engine's reach.
TOOL_SMOKE = "engine-tool-smoke"

# The token-spending legs `offline-gate` drops, spelled as required-set entries.
SMOKE_ENTRIES = [
    "engine-smoke/claude-code",
    "engine-smoke/codex",
    "engine-smoke/gemini",
    "engine-actions-smoke/claude-code",
    "engine-actions-smoke/codex",
    "engine-actions-smoke/gemini",
]

needs_jq = pytest.mark.skipif(shutil.which("jq") is None, reason="the plan step shells out to jq")


def _load(path: Path) -> dict[Any, Any]:
    data = yaml.safe_load(path.read_text())
    assert isinstance(data, dict)
    return data


def _steps_text(job: dict[str, Any]) -> str:
    return "\n".join(str(step.get("run", "")) for step in job.get("steps", []))


def test_promote_is_dispatch_only_and_credential_minimal() -> None:
    wf = _load(WORKFLOWS / "promote.yml")
    # yaml parses the `on:` key as boolean True
    assert list(wf[True].keys()) == ["workflow_dispatch"]
    assert wf["permissions"] == {}
    job = wf["jobs"]["promote"]
    # Strictly read-only: the sync push and the promotion PR are both the
    # maintainer's own writes. Any write scope here (or a bound environment,
    # which would put App keys and role ARNs in reach) is a posture change.
    # No `issues: read` either: the quiescence gate reads run state alone, so a
    # scope that buys the job nothing must not sit in its token.
    assert job["permissions"] == {
        "contents": "read",
        "actions": "read",
    }
    assert "environment" not in job
    assert "secrets." not in (WORKFLOWS / "promote.yml").read_text()


def test_promote_delegates_both_gates_to_the_script() -> None:
    job = _load(WORKFLOWS / "promote.yml")["jobs"]["promote"]
    text = _steps_text(job)
    assert "scripts/promotion-gate.sh quiesce" in text
    assert "scripts/promotion-gate.sh freshness" in text
    assert "scripts/promotion-gate.sh registry" in text


def test_both_call_sites_run_the_registry_stage_with_the_refs_it_reads() -> None:
    """Step 0 reads origin/main's ledger and registry and the prereg/ tags from
    git: the required check runs it through `all`, the pre-flight on its own
    before freshness, and each checks out full history with tags, so a shallow
    clone can never read as a registry-less main with an empty ledger."""
    script = GATE_SCRIPT.read_text()
    all_stage = script.split("  all)", 1)[1].split(";;", 1)[0]
    order = [all_stage.index(stage) for stage in ("quiesce", "freshness ", 'registry "$2"')]
    assert order == sorted(order)
    assert "uv run fedcourts registry-gate --at" in script
    assert 'git rev-parse --verify -q "origin/main^{commit}"' in script

    gate = _promotion_gate_job()
    assert 'scripts/promotion-gate.sh all "$HEAD_SHA"' in _steps_text(gate)
    promote = _load(WORKFLOWS / "promote.yml")["jobs"]["promote"]
    for job in (gate, promote):
        checkout = job["steps"][0]
        assert checkout["uses"].startswith("actions/checkout@")
        assert checkout["with"]["fetch-depth"] == 0
        assert checkout["with"]["persist-credentials"] is False
        setups = [s for s in job["steps"] if s.get("uses") == "./.github/actions/setup-python-env"]
        assert setups and all(s["with"]["restore-cache"] == "false" for s in setups)

    names = [step.get("name", "") for step in promote["steps"]]
    registry = names.index("Process registry gate at the staging head")
    assert registry < names.index("Freshness gate at the staging head")
    assert 'scripts/promotion-gate.sh registry "$sha"' in promote["steps"][registry]["run"]


def test_the_contexts_stage_stays_out_of_the_automated_gates() -> None:
    """`contexts` reads a ruleset, which needs admin-level access; ci.yml's
    promotion-gate job holds only contents/actions/issues read. Wiring it into
    `all` — or into either automated call site — would turn a 403 on an advisory
    fact into a blocked promotion, so it stays the maintainer's to run. The
    `contexts_due` verdict is not this stage: it reads git alone, needs no
    token, and is in `all` on purpose, to say what an optional run would read."""
    script = GATE_SCRIPT.read_text()
    assert "contexts)" in script, "the stage exists"
    all_stage = script.split("  all)", 1)[1].split(";;", 1)[0]
    assert not re.search(r"(?<![\w-])contexts(?![\w-])", all_stage)
    for workflow in ("promote.yml", "ci.yml"):
        assert "promotion-gate.sh contexts" not in (WORKFLOWS / workflow).read_text()


def test_ci_promotion_gate_runs_only_on_the_same_repo_promotion_pr() -> None:
    job = _load(WORKFLOWS / "ci.yml")["jobs"]["promotion-gate"]
    condition = job["if"]
    assert "github.base_ref == 'main'" in condition
    # A hand-opened staging promotion, or a promotion train candidate.
    assert "(github.head_ref == 'staging' || startsWith(github.head_ref, 'promote/'))" in condition
    # A fork branch named `staging` must get the skip, never the gate.
    assert "github.event.pull_request.head.repo.full_name == github.repository" in condition
    assert "scripts/promotion-gate.sh all" in _steps_text(job)
    assert "environment" not in job
    # Freshness must see the PR *head* sha — no integration run ever carries
    # the synthetic merge-commit sha, so github.sha would be vacuously red.
    (gate_step,) = [s for s in job["steps"] if "promotion-gate.sh" in str(s.get("run", ""))]
    assert gate_step["env"]["HEAD_SHA"] == "${{ github.event.pull_request.head.sha }}"
    # The head ref rides along, so freshness pins runs to it and provenance
    # checks a candidate is a cut of staging.
    assert gate_step["env"]["HEAD_REF"] == "${{ github.head_ref }}"
    assert gate_step["run"] == 'scripts/promotion-gate.sh all "$HEAD_SHA" "$HEAD_REF"'


def test_freshness_title_coupling_holds_at_both_ends() -> None:
    # The gate greps integration-test run titles; the workflow's run-name is
    # what produces them. A drift on either side makes freshness pass or fail
    # vacuously, so both literals are pinned here.
    script = GATE_SCRIPT.read_text()
    # Start-anchored: a crafted value embedded mid-title must never satisfy a
    # per-scenario prefix.
    assert 'prefix="^integration-test: ${scenario} / ${engine} @"' in script
    assert 'prefix="^integration-test: ${scenario} /"' in script
    # The whole-suite acceptance: one green `gate` run counts for every
    # required scenario. Whole-line (-x) on the one fully-fixed title.
    assert 'grep -Fqx "integration-test: gate @ staging"' in script
    # And its narrowed twin, reachable only under the engine-smoke skip.
    assert 'grep -Fqx "integration-test: offline-gate @ staging"' in script
    # The every-scenario selections are never matched: their membership moves
    # with the workflow, not with the gate.
    assert "integration-test: all @" not in script
    assert "integration-test: all-offline @" not in script
    # The end-anchored suffix pins the staging deployment environment on the
    # per-scenario matches (unanchored, `@ staging-anything` would match); the
    # branch filter rejects same-sha runs from any other ref; and a title
    # that somehow preserved a newline is excluded before matching, so it can
    # never split into a fabricated extra line.
    assert 'grep "@ staging$"' in script
    # The branch pin is the promotion's own head ref, validated against a
    # fixed vocabulary before it reaches the jq filter.
    assert '.head_branch == "\'"${ref}"\'"' in script
    assert (
        "HEAD_REF_PATTERN='^(staging|promote/[0-9]{4}-[0-9]{2}-[0-9]{2}"
        + "(-([2-9]|[1-9][0-9]+))?)$'"
    ) in script
    assert '(.display_title | test("\\n")) | not' in script
    run_name = _load(WORKFLOWS / "integration-test.yml")["run-name"]
    assert isinstance(run_name, str)
    # Pinned in full: a scheduled run — which carries no inputs at all — must
    # title itself rather than render the degenerate ` / ` pair; a whole-suite
    # branch must yield `integration-test: <gate|offline-gate|all|all-offline>
    # @ <env>` — rendering the scenario itself, so none can collapse onto
    # another's title
    # — and the single-scenario branch the exact per-scenario shape the gate's
    # prefixes grep for.
    assert run_name == (
        f"integration-test: ${{{{ {CANARY_TITLE_BRANCH} "
        f"|| ({WHOLE_SUITE} && inputs.scenario "
        "|| format('{0} / {1}', inputs.scenario, inputs.engine)) }}"
        f" @ ${{{{ {ENV_RESOLUTION} }}}}"
    )


def test_every_title_component_is_a_closed_choice_input() -> None:
    # The freshness gate matches display titles, and the run-name renders
    # scenario, engine, and deploy-environment verbatim — so each must be a
    # server-validated `choice` whose options are a fixed vocabulary. A
    # free-text input here would let one green dispatch (the environment-free
    # collect scenario in particular) carry a crafted title that forges
    # freshness evidence.
    inputs = _load(WORKFLOWS / "integration-test.yml")[True]["workflow_dispatch"]["inputs"]
    for name in ("scenario", "engine", "deploy-environment"):
        assert inputs[name]["type"] == "choice", name
    assert inputs["deploy-environment"]["options"] == ["auto", "prod", "staging"]


def test_deploy_environment_resolution_is_identical_at_every_site() -> None:
    # The run-name's environment suffix is what freshness matches, and a job's
    # `environment:` is what the run actually binds; the same one expression
    # must produce all three, or a title could name an environment a job never
    # deployed to — and the plan job could resolve its case out of a different
    # environment's corpus than the legs then read.
    workflow = _load(WORKFLOWS / "integration-test.yml")
    inputs = workflow[True]["workflow_dispatch"]["inputs"]
    assert inputs["deploy-environment"]["default"] == "auto"
    for job in (
        "plan",
        "scenario",
    ):
        assert workflow["jobs"][job]["environment"] == f"${{{{ {ENV_RESOLUTION} }}}}", job
    # The labeler smoke binds the Claude-only counterpart of the same resolution.
    assert workflow["jobs"]["qp-labeler-smoke"]["environment"] == (
        f"${{{{ format('claude-{{0}}', {ENV_RESOLUTION}) }}}}"
    )
    assert f"@ ${{{{ {ENV_RESOLUTION} }}}}" in workflow["run-name"]
    # No further consumer: anywhere else reading the raw input would bypass the
    # resolution and see the literal string `auto`. Comment lines are dropped
    # first — the input's own YAML comment discusses the expression, and
    # documenting a hazard is not consuming the value.
    body = "\n".join(
        line
        for line in (WORKFLOWS / "integration-test.yml").read_text().splitlines()
        if not line.lstrip().startswith("#")
    )
    # The fifth site is the tool probe's refusal, which reads the scenario
    # job's own binding (a test of that step holds the two equal).
    assert body.count("inputs.deploy-environment") == 10  # 5 sites x 2 reads each


def _suite_literal() -> list[dict[str, Any]]:
    """The one tagged suite literal every derived selection in the plan step filters."""
    workflow = _load(WORKFLOWS / "integration-test.yml")
    (step,) = [s for s in workflow["jobs"]["plan"]["steps"] if s.get("id") == "plan"]
    body = str(step["run"])
    literal = body.split("suite='", 1)[1].split("'", 1)[0]
    entries = json.loads(literal)
    assert isinstance(entries, list)
    return entries


def _legs(entries: list[dict[str, Any]]) -> list[dict[str, str]]:
    """Entries as the matrix receives them: tags stripped, scenario and engine kept."""
    return [{"scenario": entry["scenario"], "engine": entry["engine"]} for entry in entries]


def _gate_matrix_entries() -> list[dict[str, str]]:
    """The `gate: true` legs of the suite literal — the required suite's matrix."""
    return _legs([entry for entry in _suite_literal() if entry["gate"]])


def test_the_gate_scenario_matrix_is_exactly_the_required_set() -> None:
    # `scenario=gate` is freshness evidence for the whole required set, so the
    # legs it runs and the set the gate demands must coincide — a leg missing
    # here would let the gate accept a `gate` run that never exercised a
    # required scenario. collect is required evidence too, but it rides its
    # own environment-free job rather than the matrix, so the matrix must
    # cover exactly the required set minus collect — and the whole-suite
    # equivalence then rests on the collect job firing inside a `gate` run,
    # asserted here beside the coverage claim it completes.
    entries = _gate_matrix_entries()
    as_required = [
        entry["scenario"] + (f"/{entry['engine']}" if entry["scenario"] in ENGINE_SCENARIOS else "")
        for entry in entries
    ]
    required = _required_scenario_entries()
    assert "collect" in required
    assert sorted(as_required) == sorted(entry for entry in required if entry != "collect")
    assert all(entry["scenario"] != "collect" for entry in _suite_literal())
    collect_if = _load(WORKFLOWS / "integration-test.yml")["jobs"]["collect-scenario"]["if"]
    assert "inputs.scenario == 'gate'" in collect_if
    # Every entry carries exactly the two legs' keys plus the two boolean
    # tags, with non-empty values: the engine legs' steps and their secret
    # ternaries read matrix.engine, and an empty engine would break the CLI
    # install's case-switch and drop every key.
    literal = _suite_literal()
    assert all(set(entry) == {"scenario", "engine", "gate", "spends"} for entry in literal)
    assert all(entry["scenario"] and entry["engine"] for entry in literal)
    assert all(isinstance(entry[tag], bool) for entry in literal for tag in ("gate", "spends"))
    # The `spends` tag is what the offline selections filter on, so it must
    # be true on exactly the legs that spend: both engine families and the
    # repro leg. A spender tagged false would put tokens behind a dispatch
    # that promises none.
    assert {entry["scenario"] for entry in literal if entry["spends"]} == {
        *ENGINE_SCENARIOS,
        TOOL_SMOKE,
        "codex-application-repro",
    }


def _plan_matrix(scenario: str, tmp_path: Path) -> list[dict[str, str]]:
    """Run the plan step's own shell for one dispatch and read back its matrix."""
    workflow = _load(WORKFLOWS / "integration-test.yml")
    (step,) = [s for s in workflow["jobs"]["plan"]["steps"] if s.get("id") == "plan"]
    script = tmp_path / f"plan-{scenario}.sh"
    script.write_text(str(step["run"]))
    output = tmp_path / f"output-{scenario}"
    output.write_text("")  # fresh per call: a second read must not see the first
    subprocess.run(
        ["bash", str(script)],
        check=True,
        env={
            "PATH": os.environ["PATH"],
            "SCENARIO": scenario,
            "ENGINE": "claude-code",
            "GITHUB_OUTPUT": str(output),
        },
    )
    (line,) = output.read_text().splitlines()
    assert line.startswith("matrix=")
    entries = json.loads(line.removeprefix("matrix="))
    assert isinstance(entries, list)
    return entries


@needs_jq
def test_offline_gate_is_the_gate_matrix_minus_exactly_the_engine_smokes(tmp_path: Path) -> None:
    # `offline-gate` is the promotion gate's required suite with the six
    # token-spending legs removed, and nothing else: a leg quietly dropped
    # alongside them would let a skipped-smoke promotion accept evidence that
    # never exercised a still-required scenario. Run the plan step's real
    # shell for both dispatches rather than re-deriving the filter here.
    full = _plan_matrix("gate", tmp_path)
    offline = _plan_matrix("offline-gate", tmp_path)
    assert full == _gate_matrix_entries()
    assert offline == [entry for entry in full if entry["scenario"] not in ENGINE_SCENARIOS]
    assert len(full) - len(offline) == len(SMOKE_ENTRIES)
    # The collect job is required evidence and costs no tokens, so it rides an
    # `offline-gate` run exactly as it rides a `gate` one.
    collect_if = _load(WORKFLOWS / "integration-test.yml")["jobs"]["collect-scenario"]["if"]
    assert "inputs.scenario == 'offline-gate'" in collect_if
    # A single-scenario dispatch is untouched by the whole-suite branch.
    assert _plan_matrix("qp-topic", tmp_path) == [{"scenario": "qp-topic", "engine": "claude-code"}]
    # The repro leg's engine is the literal's, not the dispatcher's.
    assert _plan_matrix("codex-application-repro", tmp_path) == [
        {"scenario": "codex-application-repro", "engine": "codex"}
    ]


def _whole_suite_scenarios(selection: str, tmp_path: Path) -> set[str]:
    """Every scenario a whole-suite dispatch runs: its matrix legs plus the
    standalone jobs whose gate admits it.

    Each standalone job's gate is a pure disjunction of affirmative
    equalities on `inputs.scenario`, which is asserted before it is read, so
    collecting those terms is the job's real verdict for that dispatch. The
    standalone jobs are pinned whole: a job added beside the matrix must name
    the scenario it runs here, or this helper would silently skip it.
    """
    jobs = gated_jobs(_load(WORKFLOWS / "integration-test.yml"))
    standalone = {"collect-scenario": "collect", "qp-labeler-smoke": "qp-labeler-smoke"}
    assert set(jobs) == {"plan", "scenario", *standalone}
    ran = {entry["scenario"] for entry in _plan_matrix(selection, tmp_path)}

    def admits(expression: str) -> bool:
        assert "&&" not in expression and "!" not in expression, expression
        equal = re.findall(r"inputs\.scenario == '([^']+)'", expression)
        assert len(equal) == expression.count("||") + 1, expression
        return selection in equal

    for job, scenario in standalone.items():
        if admits(own_condition(jobs[job])):
            ran.add(scenario)
    return ran


@needs_jq
def test_all_runs_every_scenario_and_contains_the_gate_suites(tmp_path: Path) -> None:
    # `all` means all: every scenario the dispatch form offers, the
    # dispatch-only ones included — a scenario added to the options and to no
    # selection would quietly fall outside the one dispatch whose name
    # promises it. `all-offline` is every token-free one. Each contains its
    # gate twin, so dispatching the every-scenario form never runs less than
    # the gate asks for — even though the gate never reads its title.
    workflow = _load(WORKFLOWS / "integration-test.yml")
    options = set(workflow[True]["workflow_dispatch"]["inputs"]["scenario"]["options"])
    single = options - set(WHOLE_SUITE_SCENARIOS)
    jobs_all = workflow["jobs"]
    everything = _whole_suite_scenarios("all", tmp_path)
    assert everything == single
    gate = _whole_suite_scenarios("gate", tmp_path)
    offline_gate = _whole_suite_scenarios("offline-gate", tmp_path)
    all_offline = _whole_suite_scenarios("all-offline", tmp_path)
    assert gate <= everything
    assert offline_gate <= all_offline
    # Leg for leg, too: every gate leg (engine included) is an `all` leg.
    all_legs = _plan_matrix("all", tmp_path)
    assert all(leg in all_legs for leg in _gate_matrix_entries())
    assert all_legs == _legs(_suite_literal())
    # The token-spending scenarios — and nothing else — are what the offline
    # every-scenario selection leaves out.
    spenders = {*ENGINE_SCENARIOS, TOOL_SMOKE, "codex-application-repro", "qp-labeler-smoke"}
    assert all_offline == single - spenders
    # The gate suites reach no dispatch-only scenario: a repro inside `gate`
    # would turn an open defect into a blocked promotion.
    for dispatch_only in spenders - set(ENGINE_SCENARIOS):
        assert dispatch_only not in gate, dispatch_only
        assert dispatch_only not in offline_gate, dispatch_only
    # Legs that share an `all` run must not share an artifact name:
    # upload-artifact refuses a duplicate name within one run, so a name not
    # keyed on the matrix fails (or silently drops) the second leg's upload.
    # Every upload in the matrix job carries the matrix key in its name — the
    # codex transcript shapes are uploaded by both the codex engine-smoke leg
    # and the repro leg, which share an `all` run and the codex engine. The
    # standalone jobs run once per run, so their fixed names cannot collide.
    for step in jobs_all["scenario"]["steps"]:
        if str(step.get("uses") or "").startswith("actions/upload-artifact"):
            assert "matrix.scenario" in str(step["with"]["name"]), step.get("name")
    # The engine legs ride `all` once per engine, as they ride `gate`.
    full = all_legs
    for scenario in (*ENGINE_SCENARIOS, TOOL_SMOKE):
        assert [e["engine"] for e in full if e["scenario"] == scenario] == [
            "claude-code",
            "codex",
            "gemini",
        ]


@needs_jq
def test_the_canary_runs_exactly_the_action_path_legs_the_gate_requires(tmp_path: Path) -> None:
    # The scheduled canary is derived from the same suite literal as `all`, so
    # it can only ever run legs the promotion gate also requires — and it runs
    # every one of them, or a daily green would cover fewer engines than it
    # appears to. It is also the whole of the schedule's fan-out: a canary that
    # picked up a corpus-reading leg would go red on corpus state, which is not
    # what a boot canary is for.
    canary = _plan_matrix("canary", tmp_path)
    assert canary == [
        entry for entry in _gate_matrix_entries() if entry["scenario"] == "engine-actions-smoke"
    ]
    assert [entry["engine"] for entry in canary] == ["claude-code", "codex", "gemini"]
    # And `canary` is reachable only from the schedule branch — never a
    # dispatchable scenario, whose options a title component must come from.
    workflow = _load(WORKFLOWS / "integration-test.yml")
    (step,) = [s for s in workflow["jobs"]["plan"]["steps"] if s.get("id") == "plan"]
    assert step["env"]["SCENARIO"] == CANARY_SCENARIO
    assert "canary" not in workflow[True]["workflow_dispatch"]["inputs"]["scenario"]["options"]


def test_which_jobs_a_scheduled_run_admits_is_stated_not_coerced() -> None:
    # A schedule carries an empty `inputs` context, and GitHub compares it
    # against a string numerically — so `inputs.scenario != 'collect'` is TRUE
    # on a schedule (NaN != NaN) while an equality is false. The canary needs
    # the first two jobs and must not start the third, and both halves of that
    # must be *stated*: leaving the plan/scenario gates as bare inequalities
    # would make the canary depend on the coercion rule, which is the same
    # trap docs/pipeline.md tells authors to harden away everywhere else.
    jobs = _load(WORKFLOWS / "integration-test.yml")["jobs"]
    for name in ("plan", "scenario"):
        assert own_condition(jobs[name]) == (
            "github.event_name == 'schedule' || (inputs.scenario != 'collect' "
            "&& inputs.scenario != 'qp-labeler-smoke')"
        ), name
    # The standalone jobs stay affirmative — equalities — and an empty inputs
    # context satisfies none of them, so the schedule excludes them by shape,
    # with no clause of their own to keep in step.
    for name in (
        "collect-scenario",
        "qp-labeler-smoke",
    ):
        standalone_if = own_condition(jobs[name])
        assert "github.event_name" not in standalone_if, name
        assert "!=" not in standalone_if, name


def test_the_canary_is_scheduled_off_every_other_cron_minute() -> None:
    # GitHub queues every repository's crons together, so a schedule sharing a
    # minute with another is the likeliest to be dropped. The canary keeps its
    # own minute (and its own hour) across the repository.
    workflow = _load(WORKFLOWS / "integration-test.yml")
    (canary,) = workflow[True]["schedule"]
    minute, hour = canary["cron"].split()[:2]
    others: list[str] = []
    for path in sorted(WORKFLOWS.glob("*.y*ml")):
        if path.name == "integration-test.yml":
            continue
        triggers = _load(path)[True]  # yaml parses the `on:` key as boolean True
        if not isinstance(triggers, dict):
            continue
        others.extend(entry["cron"] for entry in triggers.get("schedule") or [])
    assert others, "no other schedules to compare against — has the cron layout moved?"
    assert all(cron.split()[0] != minute for cron in others), (
        f"the canary's minute {minute!r} collides with another schedule's"
    )
    assert all(cron.split()[1] != hour for cron in others), (
        f"the canary's hour {hour!r} collides with another schedule's"
    )


def test_a_canary_run_can_never_satisfy_the_freshness_gate(tmp_path: Path) -> None:
    # The canary spends tokens on the same legs the gate requires, so the one
    # thing it must not do is look like evidence: it runs from `main` (the
    # gate reads only `staging` heads) and binds `prod`, and its title carries
    # no `<scenario> / <engine> @` pair at all. Behaviour, not shape — feed the
    # canary title to the real stage, including in the shape it could never
    # actually have, and nothing is satisfied.
    for title in (
        "integration-test: engine-actions-smoke (canary) @ prod",
        "integration-test: engine-actions-smoke (canary) @ staging",
    ):
        result = _run_freshness(tmp_path, [title])
        assert result.returncode == 1, title
        assert _missing(result) == _required_scenario_entries(), title


def test_the_whole_suite_selections_are_dispatchable_and_titled_bare() -> None:
    # The gate accepts a `gate` or `offline-gate` title only if such a run can
    # exist, and only if its title renders bare; `all` and `all-offline`
    # render the same way, so none can be mistaken for a per-scenario run.
    workflow = _load(WORKFLOWS / "integration-test.yml")
    options = workflow[True]["workflow_dispatch"]["inputs"]["scenario"]["options"]
    for name in WHOLE_SUITE_SCENARIOS:
        assert name in options, name
    # The plan step's own couplings, pinned without shelling out so the
    # selection shapes keep a check on a runner with no jq: every whole-suite
    # scenario shares the one tagged literal, filtered on its two tags.
    (step,) = [s for s in workflow["jobs"]["plan"]["steps"] if s.get("id") == "plan"]
    body = str(step["run"])
    for name in WHOLE_SUITE_SCENARIOS:
        assert f"\n{name})\n" in body, name
    # One literal, every derivation filtered from it. A second literal is
    # what could drift from the first.
    assert body.count("suite='") == 1
    assert body.count("matrix='") == 0
    assert "matrix=$(legs '.gate')" in body
    assert "matrix=$(legs '.gate and (.spends | not)')" in body
    assert "matrix=$(legs 'true')" in body
    assert "matrix=$(legs '.spends | not')" in body
    assert WHOLE_SUITE in str(workflow["run-name"])
    # And the concurrency group keys on the scenario alone for both, so two
    # dispatches differing only on the meaningless engine input supersede each
    # other instead of racing.
    assert WHOLE_SUITE in str(workflow["concurrency"]["group"])


def test_an_unqualified_dispatch_runs_the_token_free_gate_suite() -> None:
    # Model spend is a typed choice, never what a bare dispatch falls into:
    # the scenario default is the whole required suite with both engine
    # families dropped, so `-f scenario=gate` (or `all`) is the only way to
    # reach the three cells and three boot probes. What the default moves is
    # the cost of an unqualified dispatch, not what the gate accepts — an
    # `offline-gate` title is minted only by a run that really ran that
    # suite, and it stands in for `gate` only under the engine-smoke skip
    # (the freshness tests below pin that half).
    inputs = _load(WORKFLOWS / "integration-test.yml")[True]["workflow_dispatch"]["inputs"]
    assert inputs["scenario"]["default"] == "offline-gate"
    # A choice default GitHub cannot select would leave the dispatch form
    # empty; and the paid suite must stay selectable beside it, because a
    # promotion still has to be able to ask for it.
    assert inputs["scenario"]["default"] in inputs["scenario"]["options"]
    assert "gate" in inputs["scenario"]["options"]


def _case_step(
    tmp_path: Path,
    *,
    resolve: str,
    docket: str = "",
    court: str = "scotus",
    stub: str = "exit 99",
) -> tuple[subprocess.CompletedProcess[str], str, str, str | None]:
    """Replay the plan job's case step, with `uv` stubbed, and read back its files.

    Returns the completed process, the text of the step's ``$GITHUB_OUTPUT`` and
    ``$GITHUB_STEP_SUMMARY``, and the argv the stubbed `uv` was called with —
    ``None`` when it was never called at all. The default stub fails loudly, so
    a test that does not expect the resolver to run proves it two ways: the
    step still succeeds, and that argv is ``None``.
    """
    workflow = _load(WORKFLOWS / "integration-test.yml")
    (step,) = [s for s in workflow["jobs"]["plan"]["steps"] if s.get("id") == "case"]
    # A fresh subdir per call, so a caller can loop over cases without naming
    # one — and so `uv-argv` below is this call's evidence alone.
    work = Path(tempfile.mkdtemp(dir=tmp_path))
    script = work / "case.sh"
    script.write_text(str(step["run"]))
    bin_dir = work / "bin"
    bin_dir.mkdir()
    argv = work / "uv-argv"
    uv = bin_dir / "uv"
    uv.write_text(f'#!/usr/bin/env bash\nprintf \'%s\\n\' "$*" > "{argv}"\n{stub}\n')
    uv.chmod(0o755)
    output = work / "output"
    output.touch()
    summary = work / "summary"
    summary.touch()
    result = subprocess.run(
        ["bash", str(script)],
        capture_output=True,
        text=True,
        check=False,  # the fail-loud paths are exactly what is under test
        env={
            "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
            "RESOLVE_CASE": resolve,
            "COURT": court,
            "DOCKET": docket,
            "RUNNER_TEMP": str(work),
            "GITHUB_OUTPUT": str(output),
            "GITHUB_STEP_SUMMARY": str(summary),
        },
    )
    return (
        result,
        output.read_text(),
        summary.read_text(),
        argv.read_text() if argv.exists() else None,
    )


def test_a_pinned_dispatch_passes_through_without_resolving(tmp_path: Path) -> None:
    # `docket` non-empty is the override — the escape hatch for the split mode,
    # where the resolver refuses by design, and for pointing at one case. The
    # command must not run at all (the stub would exit 99), and the pinned pair
    # must reach the same two outputs the resolved path writes, so the legs
    # below have exactly one place to read from.
    result, output, _, argv = _case_step(tmp_path, resolve="false", docket="73274837")
    assert result.returncode == 0, result.stderr
    assert output.splitlines() == ["court=scotus", "docket=73274837"]
    assert argv is None


def test_a_resolving_dispatch_takes_the_pair_from_the_command(tmp_path: Path) -> None:
    # The resolve path: the command's two stdout lines become the job outputs
    # verbatim, and its stderr diagnostic reaches the summary so a run names
    # the case it ran on whatever else happens.
    stub = (
        "printf 'court=scotus\\ndocket=71234567\\n'\n"
        "printf 'resolved scotus/71234567 (candidate 1): live-polled ...\\n' >&2\n"
    )
    result, output, summary, argv = _case_step(tmp_path, resolve="true", stub=stub)
    assert result.returncode == 0, result.stderr
    assert output.splitlines() == ["court=scotus", "docket=71234567"]
    assert "resolved scotus/71234567" in summary
    # The court input narrows the search rather than naming the case, and the
    # backend is pinned: the query service serves no unresolved-first census,
    # and `ranged` is the one backend needing no pull.
    assert argv is not None
    assert argv.split() == [
        "run",
        "fedcourts",
        "corpus-integration-case",
        "--court",
        "scotus",
        "--corpus-backend",
        "ranged",
    ]


def test_nothing_resolvable_fails_the_plan_with_the_resolver_message(tmp_path: Path) -> None:
    # Fail loud, never fall back to a static case: the plan job carries the
    # whole matrix, so a corpus that cannot answer costs seconds instead of the
    # engine-smoke legs' tokens — and the reason (the command's per-reason
    # tally) has to survive into the run, not just the exit code.
    stub = "printf 'no case in scotus is shaped for the integration suite: ...\\n' >&2\nexit 2\n"
    result, output, summary, _ = _case_step(tmp_path, resolve="true", stub=stub)
    assert result.returncode == 2
    assert output == ""
    assert "no case in scotus is shaped" in summary
    assert "no case in scotus is shaped" in result.stderr


def test_a_resolution_that_is_not_a_court_docket_pair_is_refused(tmp_path: Path) -> None:
    # The two lines are appended straight to $GITHUB_OUTPUT and their values
    # come from corpus rows built out of upstream data, so the step pins their
    # shape rather than trusting them: a third line, or a value that is not a
    # court id and an integer docket, is a bug or a crafted row and neither
    # reaches the outputs.
    malformed = (
        "court=scotus\\ndocket=71234567\\nmatrix=[]\\n",  # a smuggled third output
        # The same, unterminated: a line count counts newlines, so this is the
        # shape a "there are two lines" screen waves through.
        "court=scotus\\ndocket=71234567\\nmatrix=[]",
        "court=scotus\\ndocket=not-a-docket\\n",
        "court=\\ndocket=71234567\\n",
        "docket=71234567\\ncourt=scotus\\n",  # right lines, wrong order
    )
    for stdout in malformed:
        result, output, _, _ = _case_step(tmp_path, resolve="true", stub=f"printf '{stdout}'\n")
        assert result.returncode == 1, stdout
        # Pin the reason, not just the refusal: any other exit-1 path would
        # satisfy the code alone.
        assert "did not emit a court/docket pair" in result.stdout, stdout
        assert output == "", stdout


def test_the_case_resolution_is_skipped_where_no_leg_reads_a_case() -> None:
    # The mcp-sidecar, qp-topic and engine-actions-smoke scenarios touch no
    # corpus, and each is
    # required freshness evidence in its own right — a corpus that cannot
    # answer must not redden a dispatch of theirs. So the gate is both
    # conditions: the sentinel AND a scenario some leg of which reads a case.
    workflow = _load(WORKFLOWS / "integration-test.yml")
    job = workflow["jobs"]["plan"]
    # Pinned whole, not by parts: asserting the two halves separately leaves
    # the *conjunction* free, and `||` in its place would resolve a case over
    # the top of a pinned dispatch — the escape hatch, silently gone.
    assert job["env"]["RESOLVE_CASE"] == f"${{{{ {RESOLVE_GATE} }}}}"
    corpus_reading = {
        "gate",
        "offline-gate",
        "all",
        "all-offline",
        "ranged-reads",
        "corpus-service",
        "stub-cascade",
        "engine-smoke",
    }
    # A repro-family scenario reads a case too, but names it in its own steps
    # rather than through the resolver — the pinned record is what the
    # scenario is — so it stays out of the gate for a different reason than
    # the corpus-free legs do.
    for scenario in (
        "mcp-sidecar",
        "qp-topic",
        "qp-labeler-smoke",
        "engine-actions-smoke",
        "engine-tool-smoke",
        "codex-application-repro",
    ):
        assert f'"{scenario}"' not in RESOLVE_GATE, scenario
    # Every scenario the workflow offers is either in that set or deliberately
    # out of it: a new one added to the input options and to nothing else would
    # silently dispatch with an empty case.
    options = set(workflow[True]["workflow_dispatch"]["inputs"]["scenario"]["options"])
    assert options == corpus_reading | {
        "mcp-sidecar",
        "qp-topic",
        "qp-labeler-smoke",
        "collect",
        "engine-actions-smoke",
        "engine-tool-smoke",
        "codex-application-repro",
    }
    # The step itself is unconditional — it is the single producer of the two
    # outputs, and gating it would hand every leg an empty pair on a pinned
    # dispatch, which no leg would notice until its read failed.
    (case_step,) = [step for step in job["steps"] if step.get("id") == "case"]
    assert "if" not in case_step
    # Its prerequisites do ride the gate, so a dispatch that resolves nothing
    # assumes no role and builds no environment either.
    gated = [
        step
        for step in job["steps"]
        if step.get("uses", "").startswith(
            (
                "actions/checkout",
                "./.github/actions/setup-python",
                "aws-actions/configure-aws-credentials",
            )
        )
    ]
    assert len(gated) == 3
    for step in gated:
        assert step["if"] == "${{ env.RESOLVE_CASE == 'true' }}", step


def test_every_leg_reads_the_one_settled_case() -> None:
    # One canonical pair for the whole fan-out: a leg still reading the raw
    # dispatch inputs would ignore the resolution and run on the empty
    # sentinel. The plan job publishes the pair; the scenario job reads only
    # the outputs.
    workflow = _load(WORKFLOWS / "integration-test.yml")
    outputs = workflow["jobs"]["plan"]["outputs"]
    assert outputs["court"] == "${{ steps.case.outputs.court }}"
    assert outputs["docket"] == "${{ steps.case.outputs.docket }}"
    scenario = yaml.safe_dump(workflow["jobs"]["scenario"])
    assert "inputs.court" not in scenario
    assert "inputs.docket" not in scenario
    # Four consuming legs, five steps: ranged-reads, corpus-service, the
    # cascade's provisioning guard and its cell, and engine-smoke. The engine
    # smoke reads the court once more, in the step that names its predictor.
    assert scenario.count("${{ needs.plan.outputs.court }}") == 6
    assert scenario.count("${{ needs.plan.outputs.docket }}") == 5
    # Every read passes through the environment, never into a shell.
    for step in workflow["jobs"]["scenario"]["steps"]:
        assert "needs.plan.outputs" not in str(step.get("run", ""))
    # And the sentinel is what makes resolution the default.
    assert workflow[True]["workflow_dispatch"]["inputs"]["docket"]["default"] == ""


def test_scenario_steps_key_on_the_matrix_not_the_dispatch_inputs() -> None:
    # The scenario job fans out one leg per planned {scenario, engine} pair;
    # a step condition (or engine env/secret ternary, or a job-level env)
    # still reading the dispatch inputs would run the same steps on every leg
    # of an `all` run — and hand every leg the single-dispatch engine's key.
    # The whole job minus its `if` (the collect partition legitimately reads
    # inputs.scenario there) must be input-free on these two.
    job = _load(WORKFLOWS / "integration-test.yml")["jobs"]["scenario"]
    text = yaml.safe_dump({key: value for key, value in job.items() if key != "if"})
    assert "inputs.scenario" not in text
    assert "inputs.engine" not in text
    assert "matrix.scenario" in text
    assert "matrix.engine" in text


def _required_scenario_entries() -> list[str]:
    script = GATE_SCRIPT.read_text()
    (line,) = [ln for ln in script.splitlines() if ln.startswith("REQUIRED_SCENARIOS=")]
    return line.split(":-", 1)[1].rstrip('}"').split()


def test_required_scenarios_exist_on_the_integration_workflow() -> None:
    # Every scenario — and every engine variant — the gate demands must be
    # dispatchable, or a promotion could never satisfy freshness.
    entries = _required_scenario_entries()
    required = {entry.split("/")[0] for entry in entries}
    engines = {entry.split("/", 1)[1] for entry in entries if "/" in entry}
    inputs = _load(WORKFLOWS / "integration-test.yml")[True]["workflow_dispatch"]["inputs"]
    assert required <= set(inputs["scenario"]["options"])
    assert engines <= set(inputs["engine"]["options"])


def _run_freshness(
    tmp_path: Path, titles: list[str], **env: str
) -> subprocess.CompletedProcess[str]:
    """Run the freshness stage against a canned set of green run titles.

    The stage's only outside call is one `gh api` read of the integration-test
    runs at the sha, so a stub that prints the titles is the whole world it
    needs — which lets the required-set arithmetic be tested as behaviour
    rather than as script text.
    """
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    titles_file = tmp_path / "titles.txt"
    titles_file.write_text("".join(f"{title}\n" for title in titles))
    gh = bin_dir / "gh"
    gh.write_text(f"#!/usr/bin/env bash\ncat {shlex.quote(str(titles_file))}\n")
    gh.chmod(0o755)
    return subprocess.run(
        ["bash", str(GATE_SCRIPT), "freshness", "0" * 40],
        capture_output=True,
        text=True,
        check=False,  # an unmet gate exits 1, which is the thing under test
        env={
            "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
            "GITHUB_REPOSITORY": "owner/repo",
            **env,
        },
    )


def _missing(result: subprocess.CompletedProcess[str]) -> list[str]:
    """The required entries the run reported as unmet, in the gate's own words."""
    marker = "::error::freshness: no green '"
    return [
        line.split(marker, 1)[1].split("'", 1)[0]
        for line in result.stdout.splitlines()
        if marker in line
    ]


def _per_scenario_titles(entries: list[str]) -> list[str]:
    titles = []
    for entry in entries:
        scenario, _, engine = entry.partition("/")
        titles.append(f"integration-test: {scenario} / {engine or 'claude-code'} @ staging")
    return titles


def test_the_smoke_skip_drops_exactly_the_engine_smoke_entries(tmp_path: Path) -> None:
    # The whole contract of PROMOTION_SKIP_SMOKE: the six token-spending
    # entries — both engine families — leave the required set and nothing else
    # moves. Both have to go together, because the whole-suite acceptance the
    # skip unlocks returns before the required set is looped over: keeping one
    # family required while accepting an `offline-gate` run — which ran neither
    # — would satisfy that entry without exercising it. Unsound, not stricter,
    # and the last assertion here is what shows the ordering. Per-scenario
    # evidence for the token-free scenarios only here, so those six are the
    # only thing that can be unmet.
    offline_titles = _per_scenario_titles(
        [entry for entry in _required_scenario_entries() if entry not in SMOKE_ENTRIES]
    )
    strict = _run_freshness(tmp_path, offline_titles)
    assert strict.returncode == 1
    assert _missing(strict) == SMOKE_ENTRIES
    skipped = _run_freshness(tmp_path, offline_titles, PROMOTION_SKIP_SMOKE="1")
    assert skipped.returncode == 0, skipped.stdout
    assert _missing(skipped) == []
    # The ordering itself: under the skip, one whole-suite `offline-gate` title
    # and no per-scenario evidence at all is already a clean gate. Whatever the
    # required set still held at that point was never consulted — which is why
    # a filter that dropped one engine family and kept the other would waive
    # the kept one just as completely, while looking stricter.
    shortcut = _run_freshness(
        tmp_path, ["integration-test: offline-gate @ staging"], PROMOTION_SKIP_SMOKE="1"
    )
    assert shortcut.returncode == 0, shortcut.stdout
    assert _missing(shortcut) == []


def test_the_default_required_set_is_unchanged(tmp_path: Path) -> None:
    # No environment set: every entry the script has always demanded is still
    # demanded, and the whole-suite `gate` acceptance still stands alone.
    result = _run_freshness(tmp_path, [])
    assert result.returncode == 1
    assert _missing(result) == _required_scenario_entries()
    assert _run_freshness(tmp_path, ["integration-test: gate @ staging"]).returncode == 0
    # An `offline-gate` run is NOT whole-suite evidence by default — the lever
    # is what admits it, so a dispatcher choosing the cheaper scenario cannot
    # relax the gate on their own.
    default = _run_freshness(tmp_path, ["integration-test: offline-gate @ staging"])
    assert default.returncode == 1
    assert _missing(default) == _required_scenario_entries()


def test_the_every_scenario_titles_are_never_evidence(tmp_path: Path) -> None:
    # `all` and `all-offline` contain the gate suites today, but their
    # membership follows the workflow's options, not the gate — so a green one
    # earns nothing, with or without the skip.
    for title in ("integration-test: all @ staging", "integration-test: all-offline @ staging"):
        for env in ({}, {"PROMOTION_SKIP_SMOKE": "1"}):
            result = _run_freshness(tmp_path, [title], **env)
            assert result.returncode == 1, (title, env)
            assert _missing(result), (title, env)


def test_the_skip_accepts_either_gate_run(tmp_path: Path) -> None:
    # The narrowed acceptance, and the strictly larger one: a full `gate` run
    # is always sufficient evidence for the smaller requirement.
    for title in ("integration-test: offline-gate @ staging", "integration-test: gate @ staging"):
        result = _run_freshness(tmp_path, [title], PROMOTION_SKIP_SMOKE="1")
        assert result.returncode == 0, result.stdout
    # A red run is never evidence: the gate reads only titles the API call
    # already filtered to successes, so an unmatched title fails as unmet.
    assert _run_freshness(tmp_path, ["integration-test: qp-topic / claude-code @ prod"]).returncode


def test_the_skip_fails_closed_on_anything_but_one(tmp_path: Path) -> None:
    # promote.yml sets '1' or the empty string, and nothing else may enable
    # the relaxation: a typo, a truthy-looking word, or a stray '0' all leave
    # the gate strict rather than silently dropping the smokes.
    titles = ["integration-test: offline-gate @ staging"]
    for value in ("", "0", "true", "yes", "01", " 1"):
        result = _run_freshness(tmp_path, titles, PROMOTION_SKIP_SMOKE=value)
        assert result.returncode == 1, value
        assert _missing(result) == _required_scenario_entries(), value


def test_a_local_narrowing_still_forbids_the_whole_suite_shortcut(tmp_path: Path) -> None:
    # PROMOTION_SCENARIOS is unchanged by the lever: an overridden set may
    # name something outside the `gate` matrix, so neither whole-suite title
    # can satisfy it — with or without the skip.
    titles = ["integration-test: gate @ staging", "integration-test: offline-gate @ staging"]
    for env in ({}, {"PROMOTION_SKIP_SMOKE": "1"}):
        result = _run_freshness(tmp_path, titles, PROMOTION_SCENARIOS="qp-topic", **env)
        assert result.returncode == 1
        assert _missing(result) == ["qp-topic"]
    # And the skip still filters whatever set is in force.
    narrowed = _run_freshness(
        tmp_path,
        _per_scenario_titles(["qp-topic"]),
        PROMOTION_SCENARIOS="qp-topic engine-smoke/codex",
        PROMOTION_SKIP_SMOKE="1",
    )
    assert narrowed.returncode == 0, narrowed.stdout
    # Filtering a smoke-only narrowing down to nothing must refuse, not report
    # a clean gate: an empty required set makes freshness a loop over nothing.
    empty = _run_freshness(
        tmp_path,
        [],
        PROMOTION_SCENARIOS="engine-smoke/codex",
        PROMOTION_SKIP_SMOKE="1",
    )
    assert empty.returncode == 2
    assert "would check nothing" in empty.stdout


CANDIDATE = "promote/2026-10-17"


def _run_freshness_on_runs(
    tmp_path: Path, runs: list[dict[str, Any]], *args: str
) -> subprocess.CompletedProcess[str]:
    """Run the freshness stage against canned run documents, through the
    script's own jq filter: the stub applies whatever `--jq` the script passes
    to the runs, so the head_branch pin is exercised, not just the titles."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    runs_file = tmp_path / "runs.json"
    runs_file.write_text(json.dumps({"workflow_runs": runs}))
    gh = bin_dir / "gh"
    gh.write_text(
        "#!/usr/bin/env bash\n"
        + 'filter=""\n'
        + "while [ $# -gt 0 ]; do\n"
        + '  case "$1" in --jq) filter="$2"; shift 2 ;; *) shift ;; esac\n'
        + "done\n"
        + f'jq -r "$filter" {shlex.quote(str(runs_file))}\n'
    )
    gh.chmod(0o755)
    return subprocess.run(
        ["bash", str(GATE_SCRIPT), "freshness", "0" * 40, *args],
        capture_output=True,
        text=True,
        check=False,
        env={
            "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
            "GITHUB_REPOSITORY": "owner/repo",
        },
    )


def _gate_run(branch: str, conclusion: str = "success") -> dict[str, Any]:
    return {
        "display_title": "integration-test: gate @ staging",
        "conclusion": conclusion,
        "head_branch": branch,
    }


@needs_jq
def test_freshness_pins_evidence_to_the_promotions_own_head_ref(tmp_path: Path) -> None:
    """A train candidate's `gate` run (titled `@ staging`: the candidate resolves
    the staging environment) counts for that candidate's ref only — and a run
    dispatched from staging at the same sha does not count for the candidate,
    nor the candidate's for a staging-headed promotion."""
    candidate_run = _gate_run(CANDIDATE)
    assert _run_freshness_on_runs(tmp_path, [candidate_run], CANDIDATE).returncode == 0
    assert _run_freshness_on_runs(tmp_path, [_gate_run("staging")], CANDIDATE).returncode == 1
    assert _run_freshness_on_runs(tmp_path, [candidate_run]).returncode == 1
    assert _run_freshness_on_runs(tmp_path, [_gate_run("staging")], "staging").returncode == 0
    other = _gate_run("promote/2026-10-16")
    assert _run_freshness_on_runs(tmp_path, [other], CANDIDATE).returncode == 1
    red = _gate_run(CANDIDATE, conclusion="failure")
    assert _run_freshness_on_runs(tmp_path, [red], CANDIDATE).returncode == 1


@pytest.mark.parametrize(
    "ref",
    ["feature", "promote/x", "Promote/2026-10-17", "promote/2026-10-17-1", 'staging" or true'],
)
def test_a_head_ref_outside_the_vocabulary_is_refused(tmp_path: Path, ref: str) -> None:
    """The ref reaches a jq filter, so it is validated first and refused whole."""
    result = _run_freshness(tmp_path, ["integration-test: gate @ staging"])
    assert result.returncode == 0
    refused = subprocess.run(
        ["bash", str(GATE_SCRIPT), "freshness", "0" * 40, ref],
        capture_output=True,
        text=True,
        check=False,
        env={"PATH": os.environ["PATH"], "GITHUB_REPOSITORY": "owner/repo"},
    )
    assert refused.returncode == 2
    assert "neither staging nor a promote/<date> candidate" in refused.stderr


def _git_repo(tmp_path: Path) -> tuple[Path, str, str]:
    """A repository whose origin/staging first-parent chain holds `cut`, and a
    side-branch commit `side` merged into staging as a second parent."""
    repo = tmp_path / "repo"
    repo.mkdir()

    def git(*args: str) -> str:
        return subprocess.run(
            ["git", "-C", str(repo), *args], capture_output=True, text=True, check=True
        ).stdout.strip()

    git("init", "-q", "-b", "staging")
    git("config", "user.email", "t@example.invalid")
    git("config", "user.name", "t")
    git("commit", "-q", "--allow-empty", "-m", "base")
    git("switch", "-q", "-c", "side")
    git("commit", "-q", "--allow-empty", "-m", "side")
    side = git("rev-parse", "HEAD")
    git("switch", "-q", "staging")
    git("commit", "-q", "--allow-empty", "-m", "cut here")
    cut = git("rev-parse", "HEAD")
    git("merge", "-q", "--no-ff", "--no-edit", "side")
    git("commit", "-q", "--allow-empty", "-m", "later")
    git("update-ref", "refs/remotes/origin/staging", "HEAD")
    return repo, cut, side


def _provenance(repo: Path, sha: str, ref: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bash", str(GATE_SCRIPT), "provenance", sha, ref],
        capture_output=True,
        text=True,
        check=False,
        cwd=repo,
        env={"PATH": os.environ["PATH"], "GITHUB_REPOSITORY": "owner/repo"},
    )


def test_provenance_admits_a_candidate_cut_from_stagings_first_parent_chain(
    tmp_path: Path,
) -> None:
    """A cut stays on the chain after staging moves on; a commit that reached
    staging only as a merge's second parent was never staging's tip, so a
    branch at it is not a cut of staging."""
    repo, cut, side = _git_repo(tmp_path)
    assert _provenance(repo, cut, CANDIDATE).returncode == 0
    refused = _provenance(repo, side, CANDIDATE)
    assert refused.returncode == 1
    assert "not on staging's first-parent chain" in refused.stdout
    # A staging-headed promotion is staging itself.
    assert _provenance(repo, side, "staging").returncode == 0


def test_provenance_refuses_without_staging_fetched(tmp_path: Path) -> None:
    repo, cut, _ = _git_repo(tmp_path)
    subprocess.run(
        ["git", "-C", str(repo), "update-ref", "-d", "refs/remotes/origin/staging"], check=True
    )
    result = _provenance(repo, cut, CANDIDATE)
    assert result.returncode == 1
    assert "origin/staging is not fetched" in result.stdout


def test_all_runs_provenance_before_freshness_with_the_head_ref() -> None:
    script = GATE_SCRIPT.read_text()
    all_stage = script.split("  all)", 1)[1].split(";;", 1)[0]
    order = [all_stage.index(stage) for stage in ("quiesce", "provenance ", "freshness ")]
    assert order == sorted(order)
    assert 'freshness "$2" "$ref"' in all_stage


def test_promote_threads_the_skip_to_the_freshness_step_only() -> None:
    # Two explicit acts stand between a promotion and a smoke-free gate: the
    # dispatch input here, and the `offline-gate` scenario the maintainer must
    # have dispatched. The input is a boolean defaulting to false, and the
    # expression is a truthiness test — an absent inputs context yields '',
    # never the enabling value.
    workflow = _load(WORKFLOWS / "promote.yml")
    skip = workflow[True]["workflow_dispatch"]["inputs"]["skip_engine_smoke"]
    assert skip["type"] == "boolean"
    assert skip["default"] is False
    steps = workflow["jobs"]["promote"]["steps"]
    carriers = [s for s in steps if "PROMOTION_SKIP_SMOKE" in (s.get("env") or {})]
    assert [s["name"] for s in carriers] == ["Freshness gate at the staging head"]
    assert carriers[0]["env"]["PROMOTION_SKIP_SMOKE"] == (
        "${{ inputs.skip_engine_smoke && '1' || '' }}"
    )


def test_no_workflow_ever_overrides_the_required_set() -> None:
    # PROMOTION_SCENARIOS is a local re-check narrowing and must never be set
    # on any automated surface. PROMOTION_SKIP_SMOKE is the one sanctioned
    # workflow-side relaxation, with exactly three setters: the promote
    # dispatch (narrowing one pre-flight), ci.yml's promotion-gate job
    # (narrowing what one labelled batch merges on), and the promotion train's
    # plan job (reading freshness under that same label, as the check will). A
    # fourth surface setting either is what this fails on. Assignments only:
    # naming a variable in a comment is documentation, not a setting.
    surfaces = [
        path
        for pattern in ("*.yml", "*.yaml")
        for path in list(WORKFLOWS.glob(pattern)) + list(ACTIONS.glob(f"*/{pattern}"))
    ]
    assert surfaces
    # A name followed by `:` or `=` is an assignment (a YAML env key, a shell
    # export); the `${` lookbehind lets a `${VAR:-}` read through.
    setter = re.compile(r"(?<!\$\{)\b(PROMOTION_SCENARIOS|PROMOTION_SKIP_SMOKE)\b\s*[:=]")
    found = []
    for path in sorted(surfaces):
        for line in path.read_text().splitlines():
            if line.lstrip().startswith("#"):
                continue
            match = setter.search(line)
            if match is None:
                continue
            found.append((path.name, match.group(1)))
    assert found == [
        ("ci.yml", "PROMOTION_SKIP_SMOKE"),
        ("promote.yml", "PROMOTION_SKIP_SMOKE"),
        ("promotion-prep.yml", "PROMOTION_SKIP_SMOKE"),
    ], found


def test_the_train_sets_the_skip_as_the_required_check_decides() -> None:
    """The train's setter derives from the candidate's labels, whole-line
    matched, and main's cell-reach verdict, in the order ci.yml's waiver step
    takes them: the require label, then the waiver label, then the verdict."""
    plan = _load(WORKFLOWS / "promotion-prep.yml")["jobs"]["plan"]
    text = _steps_text(plan)
    require = text.index("grep -Fqx 'promote:require-engine-smoke' <<<\"$labels\"")
    waiver = text.index("grep -Fqx 'promote:skip-engine-smoke' <<<\"$labels\"")
    verdict = text.index('[ "$reach" = reach=inert ]')
    assert require < waiver < verdict
    # main's classifier, extracted from origin/main whatever ref the run was
    # dispatched from, run isolated over the three-dot batch; only its
    # affirmative verdict waives.
    assert "git show origin/main:scripts/cell_reach.py" in text
    assert 'python3 -I -S "${RUNNER_TEMP}/cell_reach.py" --base origin/main' in text
    assert "python3 -I scripts/cell_reach.py" not in text
    assert "reach=inert) args+=(--cell-inert yes)" in text
    assert 'PROMOTION_SKIP_SMOKE="$skip" scripts/promotion-gate.sh freshness' in text
    assert "skip=1" in text


def test_promote_help_text_lists_every_required_scenario() -> None:
    # On a freshness failure promote.yml prints the dispatch commands that
    # would satisfy the gate; if that help text drifts from the script's
    # required set, the maintainer is told to dispatch the wrong runs.
    # The names ride shell for-loops, so pin each name's presence in the step
    # text rather than a fully expanded command line.
    text = _steps_text(_load(WORKFLOWS / "promote.yml")["jobs"]["promote"])
    for entry in _required_scenario_entries():
        for name in entry.split("/", 1):
            assert name in text, f"promote.yml help text is missing {name!r}"
    # The one-shot dispatch leads: a single whole-suite run satisfies the
    # freshness gate, so it is the first command the summary offers, with the
    # per-scenario dispatches kept as the fallback. Which suite it names
    # follows the skip — telling a smoke-free batch to dispatch `gate` would
    # spend exactly the tokens the lever exists to save.
    suite_command = "gh workflow run integration-test.yml --ref staging -f scenario=${suite}"
    assert suite_command in text
    assert text.index(suite_command) < text.index("-f scenario=${s}")
    assert "suite=gate\n" in text
    assert "suite=offline-gate\n" in text
    # Never the every-scenario selections: their titles are not evidence.
    assert "suite=all" not in text
    # The engine-smoke dispatches are printed only while they are required.
    assert '"$suite" = gate' in text


def test_main_base_jail_covers_every_legitimate_lane() -> None:
    # Merge routing to main rides this job's allowlist, which must track the
    # real bot lanes mechanically, or a renamed lane's PRs hit the jail.
    job = _load(WORKFLOWS / "ci.yml")["jobs"]["main-base"]
    condition = job["if"]
    assert "github.base_ref == 'main'" in condition
    assert "github.head_ref == 'staging'" in condition
    # The negation is the load-bearing structure: the job runs on everything
    # OUTSIDE the allowlist. Without the `!(` the jail inverts — it would fail
    # exactly the legitimate lanes and wave feature PRs through.
    assert "!(" in condition
    assert condition.index("!(") < condition.index("github.head_ref == 'staging'")
    # Fork heads must never match the allowlist, whatever their branch name —
    # the same-repo conjunct must sit INSIDE the negated group.
    same_repo = "github.event.pull_request.head.repo.full_name == github.repository"
    assert same_repo in condition
    assert condition.index("!(") < condition.index(same_repo)
    for role in FinalizeRole:
        assert f"startsWith(github.head_ref, '{role.value}/run-')" in condition
    # Pin the other end of the prefix coupling: the collect plan builder must
    # still construct branches under `<role>/run-`, or the jail's allowlist
    # silently stops matching what collect actually pushes. The branch name has
    # one definition, so the pin reads that rather than each call site — and the
    # real branches are what `run_branch` returns, so it is asserted on directly
    # as well as in source.
    collect_src = (ROOT / "src" / "fedcourtsai" / "collect.py").read_text()
    assert 'f"{role.value}/run-{run_id}{suffix}"' in collect_src
    for role in FinalizeRole:
        assert run_branch(role, "20260916T170237Z").startswith(f"{role.value}/run-")
    assert "startsWith(github.head_ref, 'cleanup/')" in condition
    # The promotion train's candidates are promotions too.
    assert "startsWith(github.head_ref, 'promote/')" in condition
    assert f"github.head_ref == '{metrics_refresh.REFRESH_BRANCH}'" in condition
    assert f"github.head_ref == '{metrics_refresh.BACKTEST_BRANCH}'" in condition
    # run-backtest's publish job names its other arms' review branches in the
    # workflow itself, so each one it can push is pinned from there.
    backtest = (ROOT / ".github" / "workflows" / "run-backtest.yml").read_text()
    arm_branches = re.findall(r"printf '%s' \"([^\"]+)\" > \"\$pr/branch\"", backtest)
    comparison = "metrics/backtest-comparison-"
    assert sorted(arm_branches) == [
        comparison + "${GITHUB_RUN_ID}",
        "metrics/merits-backtest",
        "metrics/salience-replay",
    ]
    for branch in arm_branches:
        if branch.startswith(comparison):
            # One branch per comparison run, so the allowlist names the prefix.
            assert f"startsWith(github.head_ref, '{comparison}')" in condition
        else:
            assert f"github.head_ref == '{branch}'" in condition, branch
    assert job["permissions"] == {}
    # The job exists only to fail: when the `if` matches, the PR must not merge.
    assert "exit 1" in _steps_text(job)


def test_the_record_fill_lane_is_routed_and_jailed_under_one_prefix() -> None:
    """`main-base` lets a `record-fill/` head through, and the `paths` jail is
    what holds it to in-place fills — and the jail's non-match path is a
    **pass**. So the prefix is one literal in three places: the routing
    allowlist, the jail's (case-folded) selector, and `RECORD_FILL_PREFIX`. A
    drift would route a record-fill PR to `main` past a jail that never ran."""
    ci = (WORKFLOWS / "ci.yml").read_text()
    condition = _load(WORKFLOWS / "ci.yml")["jobs"]["main-base"]["if"]
    assert f"startsWith(github.head_ref, '{RECORD_FILL_PREFIX}')" in condition
    assert f"\n            {RECORD_FILL_PREFIX}*) jail=record-fill ;;" in ci
    paths = _steps_text(_load(WORKFLOWS / "ci.yml")["jobs"]["paths"])
    assert 'case "${HEAD_REF,,}" in' in paths
    assert "uv run fedcourts assert-record-fill" in paths


def test_dependabot_targets_staging() -> None:
    # Dependency bumps are code/config; without an explicit target-branch
    # dependabot PRs go to main, where the main-base jail would strand them.
    config = _load(ROOT / ".github" / "dependabot.yml")
    for update in config["updates"]:
        assert update.get("target-branch") == "staging", update["package-ecosystem"]


def test_the_gate_checks_the_environment_the_staging_writer_actually_binds() -> None:
    """The gate hard-codes which environment's deployment-branch policy it
    verifies, and the refresh workflow independently declares the environment
    whose trust carries the staging write role. Rename either and the gate
    silently checks a policy on an environment the job no longer deploys to —
    pin both ends to the one name."""
    gate = GATE_SCRIPT.read_text()
    assert "environments/staging/deployment-branch-policies" in gate
    workflow = yaml.safe_load(
        (ROOT / ".github" / "workflows" / "staging-corpus-refresh.yml").read_text()
    )
    (job,) = gated_jobs(workflow).values()
    assert job["environment"] == "staging"


def test_the_gate_checks_the_auto_release_environment_run_predict_binds() -> None:
    """`review-auto` has no reviewers by design, so its narrowness is its branch
    policy (main alone) and its emptiness (no secrets, no variables). The gate
    checks exactly that environment by name; pin it to the name every
    auto-releasing lane's approval job routes to, so a rename cannot leave the
    gate checking nothing."""
    gate = GATE_SCRIPT.read_text()
    for endpoint in (
        "environments/review-auto/deployment-branch-policies",
        "environments/review-auto/secrets",
        "environments/review-auto/variables",
    ):
        assert endpoint in gate
    # A tag policy named `main` must not read as the branch.
    assert '(.type // "branch") == "branch"' in gate
    for name in ("run-predict.yml", "run-evaluate.yml", "summarize.yml"):
        workflow = _load(WORKFLOWS / name)
        environment = workflow["jobs"]["approval"]["environment"]
        assert "'review-auto'" in environment, name
        assert "'review'" in environment, name


WAIVER_LABEL = "promote:skip-engine-smoke"
REQUIRE_LABEL = "promote:require-engine-smoke"


def _promotion_gate_job() -> dict[str, Any]:
    job = _load(WORKFLOWS / "ci.yml")["jobs"]["promotion-gate"]
    assert isinstance(job, dict)
    return job


def _waiver_step() -> dict[str, Any]:
    step: dict[str, Any] = next(
        s for s in _promotion_gate_job()["steps"] if s.get("id") == "waiver"
    )
    return step


def test_the_merge_gate_waiver_is_derived_from_the_label_never_hardcoded() -> None:
    """The maintainer's dial: the promotion PR carries the waiver label, and this
    check drops the engine smokes for that batch. The value must come from the
    label read — a literal `1` here would waive every promotion silently and
    forever, which is the one thing the two-setter rule exists to prevent.
    """
    job = _promotion_gate_job()
    assert job["env"]["WAIVER_LABEL"] == WAIVER_LABEL
    (gate_step,) = [s for s in job["steps"] if "promotion-gate.sh" in str(s.get("run", ""))]
    assert gate_step["env"]["PROMOTION_SKIP_SMOKE"] == "${{ steps.waiver.outputs.skip }}"
    # One literal, in WAIVER_LABEL; everything else reads it by name. A second
    # literal is how the check and its warning start naming different labels.
    # Comments may say it as often as they need to.
    for name, label in (("WAIVER_LABEL", WAIVER_LABEL), ("REQUIRE_LABEL", REQUIRE_LABEL)):
        assert job["env"][name] == label
        literals = [
            line
            for line in (WORKFLOWS / "ci.yml").read_text().splitlines()
            if label in line and not line.lstrip().startswith("#")
        ]
        assert literals == [f"      {name}: {label}"], literals


def test_the_waiver_label_is_read_at_check_time_not_from_the_event_payload() -> None:
    """A re-run replays the original `pull_request` payload, so a payload read
    would miss a label added after the gate first failed — the usual sequence.
    Fixing that through the payload would need `labeled`/`unlabeled` on the
    trigger, re-running the whole workflow on every label edit to every PR. The
    API read is what keeps "re-run this check before merging" sufficient.
    """
    run = str(_waiver_step()["run"])
    assert "issues/${PR_NUMBER}/labels" in run
    body = (WORKFLOWS / "ci.yml").read_text()
    assert "pull_request.labels" not in body
    types = _load(WORKFLOWS / "ci.yml")[True]["pull_request"]["types"]
    for stale in ("labeled", "unlabeled"):
        assert stale not in types, "the API read exists so these are not needed"


def test_the_waiver_fails_closed_and_says_so_when_it_fires() -> None:
    """Waiving removes the only real-engine evidence a promotion has, so the
    two things that must never break are: nothing but an exact label waives,
    and a batch that waived is legible as waived from its own run record.
    """
    step = _waiver_step()
    run = str(step["run"])
    # Whole-line match: a label that merely contains this one waives nothing.
    assert "grep -Fqx" in run
    # A failed read must not read as a waiver (executed below).
    assert "if ! labels=$(gh api" in run
    assert 'echo "skip=1"' in run
    # Loud on the PR, and durable in the run record the promotion is audited
    # from.
    assert "::warning::" in run
    assert "$GITHUB_STEP_SUMMARY" in run
    # `issues: read` is what the label read needs; it is already there for
    # quiescence, but dropping it would break this silently.
    assert _promotion_gate_job()["permissions"]["issues"] == "read"


def test_the_gate_script_names_what_the_waiver_dropped(tmp_path: Path) -> None:
    """A waived run must be readable as waived from the gate's own log, without
    reconstructing which surface set the variable."""
    offline = _per_scenario_titles(
        [entry for entry in _required_scenario_entries() if entry not in SMOKE_ENTRIES]
    )
    waived = _run_freshness(tmp_path, offline, PROMOTION_SKIP_SMOKE="1")
    assert waived.returncode == 0, waived.stderr
    assert "engine scenarios waived" in waived.stdout
    # Every dropped entry by name — both families, so a log cannot read as a
    # narrower waiver than the one that happened.
    for entry in SMOKE_ENTRIES:
        assert entry in waived.stdout, entry
    # Strict runs stay silent about a waiver that did not happen.
    strict = _run_freshness(tmp_path, offline)
    assert "waived" not in strict.stdout


# --- The waiver step, executed ------------------------------------------------


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args], check=True, capture_output=True, text=True
    ).stdout.strip()


def _commit(repo: Path, files: dict[str, str]) -> str:
    for rel, text in files.items():
        path = repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "commit")
    return _git(repo, "rev-parse", "HEAD")


def _gate_repo(
    tmp_path: Path, batch: dict[str, str], *, main_classifier: bool = True
) -> tuple[Path, str]:
    """A checkout whose origin/main holds (or lacks) the classifier and whose
    head carries ``batch`` on top of it."""
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "main")
    _git(repo, "config", "user.email", "ci@example.invalid")
    _git(repo, "config", "user.name", "ci")
    _git(repo, "config", "commit.gpgsign", "false")
    base: dict[str, str] = {"docs/a.md": "a\n"}
    if main_classifier:
        base["scripts/cell_reach.py"] = (ROOT / "scripts" / "cell_reach.py").read_text()
    main = _commit(repo, base)
    _git(repo, "update-ref", "refs/remotes/origin/main", main)
    head = _commit(repo, batch)
    return repo, head


def _run_waiver_step(
    tmp_path: Path, repo: Path, head: str, labels: list[str] | None
) -> tuple[str, str, str]:
    """Run the waiver step's own shell with a stub `gh` serving ``labels``
    (None: a failed read). Returns (GITHUB_OUTPUT, stdout, step summary)."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    gh = bin_dir / "gh"
    if labels is None:
        gh.write_text("#!/bin/sh\nexit 1\n")
    else:
        # The stub serves only a read that asks for every page.
        gh.write_text(
            "#!/bin/sh\n[ \"$2\" = --paginate ] || exit 1\nprintf '%s\\n' "
            + " ".join(f"'{x}'" for x in labels)
            + "\n"
        )
    gh.chmod(0o755)
    temp = tmp_path / "runner-temp"
    temp.mkdir(exist_ok=True)
    output = tmp_path / "github-output"
    output.write_text("")
    summary = tmp_path / "summary"
    summary.write_text("")
    job_env = {k: str(v) for k, v in _promotion_gate_job()["env"].items()}
    env = {
        **job_env,
        "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
        "HOME": str(tmp_path),
        "RUNNER_TEMP": str(temp),
        "GITHUB_OUTPUT": str(output),
        "GITHUB_STEP_SUMMARY": str(summary),
        "GITHUB_REPOSITORY": "owner/repo",
        "GH_TOKEN": "unused",
        "PR_NUMBER": "7",
        "HEAD_SHA": head,
    }
    result = subprocess.run(
        ["bash", "-c", str(_waiver_step()["run"])],
        cwd=repo,
        env=env,
        check=True,
        capture_output=True,
        text=True,
    )
    return output.read_text(), result.stdout, summary.read_text()


def test_a_cell_inert_batch_is_waived_without_the_label(tmp_path: Path) -> None:
    repo, head = _gate_repo(tmp_path, {"docs/freeze-record.md": "entry\n"})
    output, stdout, summary = _run_waiver_step(tmp_path, repo, head, [])
    assert output == "skip=1\n"
    assert "::warning::promotion-gate: engine scenarios waived" in stdout
    assert "cell-inert" in summary


@pytest.mark.parametrize(
    "batch",
    [
        {"docs/freeze-record.md": "entry\n", ".github/prompts/predict.md": "p\n"},
        {"src/fedcourtsai/pricing.py": "DEFAULT_MODELS = {}\n"},
        {"AGENTS.md": "rules\n"},
    ],
)
def test_a_batch_that_can_reach_a_cell_is_strict(tmp_path: Path, batch: dict[str, str]) -> None:
    repo, head = _gate_repo(tmp_path, batch)
    output, stdout, summary = _run_waiver_step(tmp_path, repo, head, [])
    assert output == ""
    assert "waived" not in stdout
    assert summary == ""


def test_the_batchs_own_classifier_never_grades_it(tmp_path: Path) -> None:
    # main has no classifier; the batch brings one that would call anything
    # inert. The step runs main's copy only, so the gate stays strict.
    lenient = "print('reach=inert')\n"
    repo, head = _gate_repo(
        tmp_path, {"docs/a.md": "b\n", "scripts/cell_reach.py": lenient}, main_classifier=False
    )
    output, stdout, _ = _run_waiver_step(tmp_path, repo, head, [])
    assert output == ""
    assert "no cell-reach classifier" in stdout


def test_the_require_label_overrides_the_verdict_and_the_waiver(tmp_path: Path) -> None:
    repo, head = _gate_repo(tmp_path, {"docs/freeze-record.md": "entry\n"})
    for labels in ([REQUIRE_LABEL], [REQUIRE_LABEL, WAIVER_LABEL]):
        output, _, summary = _run_waiver_step(tmp_path, repo, head, labels)
        assert output == "", labels
        assert summary == "", labels


def test_the_waiver_label_still_waives_an_engine_batch(tmp_path: Path) -> None:
    repo, head = _gate_repo(tmp_path, {"src/fedcourtsai/pricing.py": "x = 1\n"})
    output, _, summary = _run_waiver_step(tmp_path, repo, head, [WAIVER_LABEL])
    assert output == "skip=1\n"
    assert WAIVER_LABEL in summary


def test_a_failed_label_read_is_strict_even_for_an_inert_batch(tmp_path: Path) -> None:
    # The require label is an override the gate must be able to see; a read
    # that could hide it waives nothing.
    repo, head = _gate_repo(tmp_path, {"docs/freeze-record.md": "entry\n"})
    output, stdout, _ = _run_waiver_step(tmp_path, repo, head, None)
    assert output == ""
    assert "could not be read" in stdout


def test_a_label_that_merely_contains_the_require_label_requires_nothing(tmp_path: Path) -> None:
    repo, head = _gate_repo(tmp_path, {"docs/freeze-record.md": "entry\n"})
    output, _, _ = _run_waiver_step(tmp_path, repo, head, [f"{REQUIRE_LABEL}-later"])
    assert output == "skip=1\n"
