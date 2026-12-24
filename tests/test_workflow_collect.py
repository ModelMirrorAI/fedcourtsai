"""`collect` is the single writer for a run's agent output, and it used to exist
as 250 lines duplicated verbatim in run-predict.yml and run-evaluate.yml — so a
durability fix had to land twice, and one copy could silently drift from the
other. It now lives in the `collect-run` composite action.

These tests lock that shape in. The action linters check syntax; only this checks
that both workflows still delegate, that the security posture stayed in the
caller where it is reviewable next to the trigger, and that the two call sites
differ by nothing but their role.
"""

import re
from pathlib import Path
from typing import Any

import yaml

from fedcourtsai.cli import _render_approval_report
from fedcourtsai.collect import ExpectedCell, cell_artifact_name
from fedcourtsai.finalize import FinalizeRole
from tests.workflow_gate import own_condition, own_needs

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = ROOT / ".github" / "workflows"
COLLECT_ACTION = ROOT / ".github" / "actions" / "collect-run" / "action.yml"
#: How a ready run PR arms auto-merge: a merge commit under the PR's title,
#: the subject merge-when-green.sh gives its own merge, so the auto-released
#: mark reaches `main`'s log whichever of the two lands the PR.
ARM_AUTO_MERGE = 'gh pr merge --auto --merge --subject "${title} (#${url##*/})" "$url"'

# Each fan-out workflow and the matrix job its collect job waits on.
FAN_OUTS = {"run-predict.yml": "predict", "run-evaluate.yml": "evaluate"}

# Work that must NOT reappear inline in a workflow: whoever re-adds it has
# forked the collect contract again.
COLLECT_INTERNALS = ("download-artifact", "gh pr create", "collect-plan")


def _load(path: Path) -> dict[Any, Any]:
    data = yaml.safe_load(path.read_text())
    assert isinstance(data, dict)
    return data


def _collect_job(workflow: str) -> dict[str, Any]:
    job = _load(WORKFLOWS / workflow)["jobs"]["collect"]
    assert isinstance(job, dict)
    return job


def _steps(job: dict[str, Any]) -> list[dict[str, Any]]:
    return list(job.get("steps", []))


def test_both_workflows_delegate_collect_to_the_shared_action() -> None:
    for workflow, role in FAN_OUTS.items():
        steps = _steps(_collect_job(workflow))
        delegations = [s for s in steps if s.get("uses") == "./.github/actions/collect-run"]
        assert len(delegations) == 1, f"{workflow} must delegate collect exactly once"
        assert delegations[0]["with"]["role"] == role


def test_no_workflow_reimplements_collect_inline() -> None:
    """The regression guard: re-inlining any of this forks the contract again."""
    for workflow in FAN_OUTS:
        body = (WORKFLOWS / workflow).read_text()
        collect_start = body.index("\n  collect:")
        collect_body = body[collect_start:]
        for marker in COLLECT_INTERNALS:
            assert marker not in collect_body, (
                f"{workflow}'s collect job contains {marker!r} inline; "
                "it belongs in .github/actions/collect-run"
            )


def _held_environment(environment: str) -> str:
    """The environment a held round binds: a literal, or a routed expression's
    fallback arm (`... || '<held>' }}`)."""
    routed = re.search(r"\|\|\s*'([^']+)'\s*}}$", environment)
    return routed.group(1) if routed else environment


def test_the_hold_environment_name_agrees_with_the_report_it_gates() -> None:
    """The renderer's closing line names the environment a reviewer must find
    in the Actions UI, and the promotion gate greps for the same binding — a
    rename that misses one surface points the approver at a gate that does
    not exist, exactly the drift a reader would have to catch otherwise. The
    same pass pins that every fan-out binds the one environment: a hold that
    minted its own would fork the approver's surface and escape the gate's
    reviewer check.

    A hold routed by the plan's auto-release decision is read by its held arm —
    the environment a round binds when it does wait — since that is the one an
    approver is pointed at."""
    environments = {
        name: _held_environment(_load(WORKFLOWS / name)["jobs"]["approval"]["environment"])
        for name in FAN_OUTS
    }
    assert len(set(environments.values())) == 1, (
        f"one `review` environment serves every spend hold, got {environments}"
    )
    environment = environments["run-predict.yml"]
    plan = {
        "stage": "predict",
        "run_id": "20260817T000000Z",
        "counts": {"provenance": {}, "cell_ledger": {"would_mint_cells": 0}},
        "would_mint": [],
        "spend_gate": {"enforced": False, "breached": False},
        "estimated_spend_usd": 0.0,
        "deferred_by_cap": {"cells": [], "cases": []},
        "stranded_guard": {"active": False, "degraded_reason": None, "unparsed_records": []},
    }
    report = _render_approval_report(plan, stage="predict-plan", run_url="https://run/1")
    assert f"`{environment}` deployment" in report
    gate = (ROOT / "scripts" / "promotion-gate.sh").read_text()
    assert f"environments/{environment}" in gate


def test_the_two_call_sites_differ_only_by_role() -> None:
    """Anything else that diverges is drift the composite was meant to end."""
    predict, evaluate = (_collect_job(w) for w in FAN_OUTS)

    # The matrix job each waits on is legitimately per-workflow; both carry
    # the approval hold between plan and spend. Pop outside the
    # assert: a mutating expression inside one vanishes under `python -O`.
    predict_needs = predict.pop("needs")
    evaluate_needs = evaluate.pop("needs")
    assert own_needs({"needs": predict_needs}) == ["plan", "approval", "predict"]
    assert own_needs({"needs": evaluate_needs}) == ["plan", "approval", "evaluate"]

    # Neither collect may fire on a hold that never released — without the
    # approval clause, always() would spin the writer up over a run that
    # spent nothing. The clause must appear in both, identically.
    predict_if = predict.pop("if")
    evaluate_if = evaluate.pop("if")
    assert "needs.approval.result == 'success'" in predict_if
    assert "needs.approval.result == 'success'" in evaluate_if
    # Evaluate's one extra clause: a pilot round commits nothing, so its
    # re-grades and calibration grades never reach the writer.
    pilot_clause = " && needs.plan.outputs.pilot != 'true'"
    assert pilot_clause in evaluate_if
    assert predict_if == evaluate_if.replace(pilot_clause, "", 1)

    # The delegating step differs only in `role`. Both pass the auto-released
    # mark the review hold's daily cap is counted from, from their own plan's
    # decision. Normalize the role out, then the two jobs must be byte-equal —
    # setup steps, permissions, timeout, everything.
    def _call(job: dict[str, Any]) -> dict[str, Any]:
        call = next(s for s in _steps(job) if s.get("uses", "").endswith("collect-run"))
        assert isinstance(call, dict)
        return call

    for job in (predict, evaluate):
        assert _call(job)["with"]["auto-released"] == "${{ needs.plan.outputs.auto_release }}"

    def _normalized(job: dict[str, Any]) -> dict[str, Any]:
        call = _call(job)
        call["with"] = {k: v for k, v in call["with"].items() if k != "role"}
        return job

    assert _normalized(predict) == _normalized(evaluate), (
        "the two collect jobs diverge by more than their role — that drift is "
        "exactly what the composite extraction was meant to end"
    )


def test_the_caller_keeps_the_security_posture_visible() -> None:
    """`permissions`/`environment` must stay in the workflow, not move behind a
    `uses:` — they are the trust boundary and belong next to the trigger."""
    for workflow in FAN_OUTS:
        job = _collect_job(workflow)
        assert job["environment"] == "prod"
        assert job["permissions"] == {
            "contents": "write",
            "pull-requests": "write",
            "issues": "write",
            # Read-only, and only to list/fetch this run's own cell artifacts.
            "actions": "read",
            # Read-only, and only for the merge step's check-run listing, so the
            # dev App token needs no checks permission.
            "checks": "read",
        }


def _download_step() -> dict[str, Any]:
    action = _load(COLLECT_ACTION)
    step: dict[str, Any] = next(
        s for s in action["runs"]["steps"] if s["name"] == "Download cell artifacts"
    )
    return step


def test_artifacts_are_fetched_one_at_a_time_not_as_one_fail_fast_unit() -> None:
    """The 2026-07-18 regression: `actions/download-artifact` fetches every
    artifact as a single unit, so one transient failure after its five internal
    retries discarded a whole run's 46 successful cells."""
    step = _download_step()
    assert "uses" not in step, (
        "collect is back on a bulk download action; one bad artifact would again "
        "cost the entire run's output"
    )
    body = step["run"]
    assert "gh run download" in body and "--name" in body, "fetch per artifact, by name"
    # merge-multiple would collapse every cell's data/ into one tree, destroying
    # the per-cell attribution the ready/salvage split and path jail depend on.
    assert "merge-multiple" not in body


def test_a_lost_artifact_warns_and_keeps_going_but_a_total_loss_fails_loudly() -> None:
    """Partial collection must commit what arrived; a total transfer failure must
    NOT fall through to the stall path, which tells a maintainer to re-run the
    whole matrix and would burn a full run of agent spend on a transfer bug."""
    body = _download_step()["run"]
    assert "::warning::artifact" in body, "a lost artifact must be named, not silent"
    assert "::error::" in body and "exit 1" in body, "a total transfer failure must fail the step"
    # The distinguishing guard: artifacts exist but none of them landed.
    assert '"$expected" -gt 0' in body and '"$collected" -eq 0' in body


def test_lost_artifacts_are_reported_downstream_not_just_logged() -> None:
    """A lost artifact leaves no status.json, so `collect-plan`'s cell census
    cannot see it. If the downloader's list is not threaded in, a partial
    transfer failure auto-merges a PR that presents itself as the whole run —
    turning a loud total loss into a quiet partial one."""
    body = _download_step()["run"]
    assert "missing-artifacts.txt" in body, "the downloader must record what it lost"

    action = _load(COLLECT_ACTION)
    aggregate = next(s for s in action["runs"]["steps"] if s["name"].startswith("Aggregate"))
    assert "--missing-file missing-artifacts.txt" in aggregate["run"], (
        "collect-plan must be told what failed to transfer, or the loss is invisible"
    )


def test_uncovered_cells_are_warned_in_step_not_only_in_the_pr_body() -> None:
    """The PR body is rendered under the ready PR. On a run where most cells died
    — exactly what the census exists for — there may be no ready PR at all, so a
    body-only disclosure would drop the named cells entirely."""
    aggregate = next(
        s for s in _load(COLLECT_ACTION)["runs"]["steps"] if s["name"].startswith("Aggregate")
    )
    assert ".uncovered_cells[]" in aggregate["run"], (
        "warn per uncovered cell in-step, or a no-ready-PR run reports none of them"
    )
    assert "the next scheduled round re-derives" in aggregate["run"], (
        "name the remedy, which a rerun cannot supply"
    )


def test_the_stakes_census_publishes_on_the_same_terms_as_the_flag_rollup() -> None:
    """The census names cells and predictors by the ids their own
    `prediction.json` carries, read before `validate` has held them to the
    ledger — so "harness-rendered" is true of the prose and not of the
    identifiers, and the summary is a public surface. It therefore passes the
    two gates the flag roll-up passes: nothing once a branch has tripped the
    scan (those bytes rode a PR body that was withheld), and nothing until the
    census text itself scans clean, since a run that opens no PR at all would
    otherwise publish it unscanned."""
    aggregate = next(
        s for s in _load(COLLECT_ACTION)["runs"]["steps"] if s["name"].startswith("Aggregate")
    )
    body = aggregate["run"]
    assert ".stakes_reads" in body, "the census must reach the step summary, not only the PR body"
    census = body[body.index("stakes_md=$(jq -r '.stakes_reads'") :]
    publish = census.index('printf \'\\n%s\\n\' "$stakes_md" >> "$GITHUB_STEP_SUMMARY"')
    gate = census.index("if [ -s secret-scan-issue.md ]; then")
    scan = census.index("--extra-file run-stakes.md")
    assert gate < publish and scan < publish, (
        "suppress the census on a tripped scan and scan its own text before publishing it"
    )


def test_the_union_is_add_only_never_a_wholesale_copy() -> None:
    """The union must go through `collect-union`, whose add-only contract keeps a
    cell's stale run-start tree from overwriting files the deterministic writers
    advanced on main while the matrix ran. A raw `cp` here would reintroduce the
    stale write the jail can only catch after the fact, by drafting the whole run."""
    aggregate = next(
        s for s in _load(COLLECT_ACTION)["runs"]["steps"] if s["name"].startswith("Aggregate")
    )
    assert '"$FEDCOURTS" collect-union' in aggregate["run"]
    assert 'union_args+=(--source "cell-artifacts/${dir}/data")' in aggregate["run"]
    assert '--summary-file "$GITHUB_STEP_SUMMARY"' in aggregate["run"], (
        "refusals must land on the durable step summary, not only the expiring log"
    )
    assert "cp -a" not in aggregate["run"], (
        "cell trees are unioned add-only via collect-union, never copied wholesale"
    )


def test_a_truncated_download_is_cleared_before_retry() -> None:
    """A half-written data/ subtree would otherwise be unioned into the PR as if
    it were a complete cell."""
    body = _download_step()["run"]
    assert body.count('rm -rf "cell-artifacts/${name}"') >= 2, (
        "clear the partial extraction both before a retry and after giving up"
    )


def test_the_composite_derives_every_role_dependent_string() -> None:
    """A hardcoded role in the shared body would make one workflow silently wrong."""
    body = COLLECT_ACTION.read_text()
    _, run_block = body.split("runs:", 1)
    for stray in ("--role predict", "--role evaluate", "pattern: predict-", "pattern: evaluate-"):
        assert stray not in run_block, f"{stray!r} is hardcoded; derive it from `role`"
    # The judgment noun comes off the plan, not a second mapping in shell, so the
    # warning text cannot drift from the PR title `_JUDGMENT_NOUN` names.
    assert "noun=prediction" not in run_block
    assert ".noun as $noun" in run_block


def test_the_reporting_steps_stay_job_level_so_cancellation_still_reports() -> None:
    """A cancelled or timed-out collect must still leave a trace.

    Job-level `always()` steps run on cancellation; a composite step's remaining
    inner steps are not guaranteed to. These four exist so a dead collect still
    says so somewhere a reader lands, so they belong in the caller.
    """
    posters = ("post-issue-comment", "post-withheld-alarm", "post-agent-feedback")
    for workflow in FAN_OUTS:
        steps = _steps(_collect_job(workflow))
        reporting = [s for s in steps if any(poster in s.get("run", "") for poster in posters)]
        assert len(reporting) == 4, (
            f"{workflow}: expected stall, secret-scan, withheld-alarm, and feedback steps"
        )
        for step in reporting:
            assert "always()" in step["if"]
            # Least privilege: commenting triggers nothing, so issue-write stays
            # off the contents-write App token.
            assert step["env"]["GH_TOKEN"] == "${{ github.token }}"

    action_body = COLLECT_ACTION.read_text()
    for poster in posters:
        assert poster not in action_body, (
            "a reporting step moved into the composite; it would stop firing on cancellation"
        )


def test_a_secret_scan_withhold_raises_the_withheld_round_alarm() -> None:
    """A withheld branch opens no PR and its collect concludes green, so the
    alarm issue is the only notice a maintainer is sent. The composite records
    what it withheld, and each caller raises the alarm from that ledger and the
    scan's report."""
    aggregate = _aggregate_body()
    withhold = aggregate.split("secret scan did not pass; withholding", 1)[1].split("continue", 1)[
        0
    ]
    assert ">> withheld-branches.jsonl" in withhold, (
        "the ledger is written where the scan withholds"
    )
    assert "(.artifact_dirs | length)" in withhold
    # Fail-soft: a lost count must not abort the loop before the reset below.
    assert "|| echo" in withhold and "git reset -q --hard" in withhold

    for workflow in FAN_OUTS:
        step = next(
            s for s in _steps(_collect_job(workflow)) if "post-withheld-alarm" in s.get("run", "")
        )
        run = step["run"]
        # Raised on either file: a lost ledger cannot silence a report, and a
        # scan that ended without a report cannot silence a withheld branch.
        assert "[ -s secret-scan-issue.md ] || [ -s withheld-branches.jsonl ] || exit 0" in run
        # The workflow's own name, from the runner: the two jobs stay byte-equal.
        assert '--workflow "$GITHUB_WORKFLOW"' in run
        assert "--report-file secret-scan-issue.md" in run
        assert "--withheld-file withheld-branches.jsonl" in run
        assert '--github-run-id "$GITHUB_RUN_ID"' in run
        # The job needs the issue write the alarm rides on.
        assert _collect_job(workflow)["permissions"]["issues"] == "write"


def test_the_collect_job_cap_admits_every_bounded_step() -> None:
    """The cap exceeds the sum of the bounded steps, so a degraded API at one
    report cannot take the time a later `always()` report still needs."""
    for workflow in FAN_OUTS:
        job = _collect_job(workflow)
        bounded = sum(int(s.get("timeout-minutes", 0)) for s in _steps(job))
        assert bounded < int(job["timeout-minutes"]), f"{workflow}: {bounded} bounded minutes"


def test_the_artifact_name_derivation_matches_what_the_cells_upload() -> None:
    """`cell_artifact_name` rebuilds a cell's artifact name to tell a
    transfer-lost cell from one that never uploaded. The upload name is a
    workflow expression and cannot call the helper, so the coupling is real and
    checked here rather than left to drift into a silent misclassification."""
    for workflow, role in FAN_OUTS.items():
        body = (WORKFLOWS / workflow).read_text()
        actor_key = "predictor_id" if role == "predict" else "evaluator_id"
        expected = (
            f"name: {role}-${{{{ matrix.{actor_key} }}}}-${{{{ matrix.court }}}}"
            f"-${{{{ matrix.docket }}}}-${{{{ matrix.event_id }}}}"
        )
        assert expected in body, (
            f"{workflow}'s upload name no longer matches cell_artifact_name's "
            "reconstruction; a lost cell would be misreported as never-uploaded"
        )

    # And the helper agrees with that template for both roles.
    assert (
        cell_artifact_name(
            FinalizeRole.predict,
            ExpectedCell(actor="p", court="scotus", docket=7, event_id="evt-x"),
        )
        == "predict-p-scotus-7-evt-x"
    )
    assert (
        cell_artifact_name(
            FinalizeRole.evaluate, ExpectedCell(actor="e", court="ca9", docket=3, event_id="evt-y")
        )
        == "evaluate-e-ca9-3-evt-y"
    )


def test_the_plan_matrix_is_threaded_into_collect() -> None:
    """Without it, a queued cell that uploaded nothing is indistinguishable from
    one that was never queued."""
    for workflow in FAN_OUTS:
        call = next(
            s for s in _steps(_collect_job(workflow)) if s.get("uses", "").endswith("collect-run")
        )
        assert call["with"]["matrix"] == "${{ needs.plan.outputs.matrix }}"

    aggregate = next(
        s for s in _load(COLLECT_ACTION)["runs"]["steps"] if s["name"].startswith("Aggregate")
    )
    # Via env, never interpolated into the shell body: the matrix carries ids
    # the plan derived.
    assert aggregate["env"]["PLAN_MATRIX"] == "${{ inputs.matrix }}"
    assert "${{ inputs.matrix }}" not in aggregate["run"]
    assert "--matrix-file" in aggregate["run"]


def test_the_run_pr_loop_is_safe_to_repeat() -> None:
    """`gh run rerun --failed` is the documented recovery for a transfer failure
    — A3's own PR notes tell operators to use it — so the loop that pushes and
    opens the run PR has to be repeatable. Each of these aborts the step under
    `set -euo pipefail` on a second attempt if dropped."""
    aggregate = next(
        s for s in _load(COLLECT_ACTION)["runs"]["steps"] if s["name"].startswith("Aggregate")
    )
    body = aggregate["run"]

    # A plain push non-fast-forward rejects against the prior attempt's branch.
    assert "push --force" in body
    # But force must never touch settled work, so a settled PR short-circuits.
    assert "--state all" in body
    # `gh pr create` errors on an existing open PR for the same head.
    assert "--state open" in body and "gh pr edit" in body
    # A rerun that clears an earlier gate must promote the draft, or the run's
    # output stays a draft forever and never merges.
    assert "gh pr ready" in body


def test_the_collect_reports_are_marker_deduped() -> None:
    """Each collect report is posted by a step that reruns with its
    job, so a plain comment would stack one copy per recovery attempt."""
    # Exactly two per fan-out — the stall report and the secret-scan report,
    # both inside the collect job. Neither lane has an approval-report poster:
    # every round derives its own backlog from committed state, so there is no
    # trigger issue to report to and the plan report goes to the step summary
    # the pending deployment review links.
    for workflow in FAN_OUTS:
        body = (WORKFLOWS / workflow).read_text()
        assert body.count("post-issue-comment") == 2, (
            f"{workflow}: every collect report posts through the deduped command"
        )
        assert "<!-- collect-stall: ${GITHUB_RUN_ID} -->" in body
        assert "<!-- collect-secret-scan: ${GITHUB_RUN_ID}-${digest} -->" in body
        assert "plan-report.md" in body and "GITHUB_STEP_SUMMARY" in body, (
            f"{workflow}: the plan report must still reach the approver somewhere"
        )
        # The old unconditional form must not come back.
        assert "gh issue comment" not in body


def test_a_rerun_cannot_race_the_first_attempt_on_the_same_branch() -> None:
    """Force-push turns a concurrent second attempt from a reject into a silent
    clobber, so the two are serialized. Keyed on the run, so it never blocks a
    different run's collect."""
    for workflow in FAN_OUTS:
        concurrency = _collect_job(workflow)["concurrency"]
        assert "github.run_id" in concurrency["group"]
        assert concurrency["cancel-in-progress"] is False


def test_the_settled_pr_guard_fails_closed() -> None:
    """The one check standing between `--force` and settled work is a network
    call. A command substitution inside `[ ... ]` discards its exit status, so
    testing it inline would let a 5xx read as 'nothing settled' and force-push
    over a merged or rejected PR."""
    aggregate = next(
        s for s in _load(COLLECT_ACTION)["runs"]["steps"] if s["name"].startswith("Aggregate")
    )
    body = aggregate["run"]
    assert "settled=$(gh pr list" in body, "assign it, so `set -e` sees a gh failure"
    assert '[ -n "$(gh pr list' not in body, "an inline substitution swallows the exit status"
    # Closing a run PR is how a maintainer rejects bad agent output; a rerun
    # must not resurrect it, so the query cannot be merged-only.
    assert "--state all" in body


def test_a_demoted_draft_disarms_auto_merge_and_does_not_fail_open() -> None:
    """Asymmetric on purpose: a failed *promotion* leaves a harmless draft, but a
    failed *demotion* leaves gate-tripped content ready with auto-merge possibly
    armed from an earlier clean attempt — and the block below only declines to
    enable auto-merge, it never disables it."""
    aggregate = next(
        s for s in _load(COLLECT_ACTION)["runs"]["steps"] if s["name"].startswith("Aggregate")
    )
    body = aggregate["run"]
    assert "gh pr merge --disable-auto" in body
    assert "gh pr ready --undo" in body
    assert 'gh pr ready --undo "$url" || true' not in body, "demotion must not fail open"


def test_an_empty_index_is_skipped_rather_than_aborting_the_loop() -> None:
    """If a PR merges between the settled check and the push, the union is a
    no-op and `git commit` exits non-zero — which would kill the step before the
    other kind is handled, stranding a draft."""
    aggregate = next(
        s for s in _load(COLLECT_ACTION)["runs"]["steps"] if s["name"].startswith("Aggregate")
    )
    assert "git diff --cached --quiet" in aggregate["run"]


def test_the_secret_scan_report_is_deduped_by_content_not_only_by_run() -> None:
    """A later attempt can collect a different artifact set and hit a different
    file. A run-only key would suppress that second, distinct redacted report."""
    for workflow in FAN_OUTS:
        body = (WORKFLOWS / workflow).read_text()
        assert "collect-secret-scan: ${GITHUB_RUN_ID}-${digest}" in body
        assert "sha256sum secret-scan-issue.md" in body


def _aggregate_body() -> str:
    step = next(
        s for s in _load(COLLECT_ACTION)["runs"]["steps"] if s["name"].startswith("Aggregate")
    )
    return str(step["run"])


def test_a_wholesale_failed_run_records_facts_before_the_pr_loop() -> None:
    """The facts must be written before the branch loop's `git add data/`, or the
    first pushed branch cannot pick them up. Recording is fail-soft so it never
    aborts the aggregation that carries the run's real output."""
    body = _aggregate_body()
    record = body.index("record-cell-failures")
    loop = body.index("for kind in")
    assert record < loop, "facts must be recorded before the branch loop stages data/"
    assert "could not record cell-failure facts; continuing" in body, "recording is fail-soft"


def test_the_facts_only_pr_rides_the_same_loop_as_ready_and_partial() -> None:
    """A wholesale-failed run's facts-only PR must reuse the existing branch/gate/
    push plumbing, not a parallel mechanism — so it runs the same three gates and
    force-pushes a run-scoped branch exactly like ready/partial."""
    assert "for kind in ready partial facts_only; do" in _aggregate_body(), (
        "the facts-only PR must be a third kind in the existing loop, not a fork"
    )


INTEGRATION_TEST = WORKFLOWS / "integration-test.yml"


def _collect_scenario_job() -> dict[str, Any]:
    job = _load(INTEGRATION_TEST)["jobs"]["collect-scenario"]
    assert isinstance(job, dict)
    return job


def test_the_collect_scenario_is_token_and_environment_free() -> None:
    """The integration scenario proves collect's durability contract without a
    live matrix, so it must stay runnable from any branch: no deployment
    environment, read-only permissions, and no secret anywhere in the job —
    the composite gets a placeholder token and its push is diverted to a
    runner-local scratch remote."""
    job = _collect_scenario_job()
    assert "environment" not in job, "binding an environment would gate a job that needs no role"
    assert job["permissions"] == {"contents": "read", "actions": "read"}
    assert "secrets." not in yaml.safe_dump(job), "no secret may reach the collect scenario"


def test_the_collect_scenario_reruns_the_composite_with_identical_inputs() -> None:
    """Two invocations: the second is the `gh run rerun --failed` recovery path
    the composite documents, asserted to update rather than duplicate. Any
    input drift between them would make the idempotency assertion vacuous."""
    delegations = [
        s
        for s in _steps(_collect_scenario_job())
        if s.get("uses") == "./.github/actions/collect-run"
    ]
    assert len(delegations) == 2, "the scenario must exercise a first pass and a rerun"
    assert all(d["with"]["role"] == "predict" for d in delegations)
    assert delegations[0]["with"] == delegations[1]["with"]


def test_the_collect_scenario_uploads_census_compatible_artifact_names() -> None:
    """The composite keys its download on the role prefix and the census
    rebuilds `cell_artifact_name` from matrix identities; a scenario artifact
    named off-pattern would silently fall out of both."""
    uploads = [
        s
        for s in _steps(_collect_scenario_job())
        if str(s.get("uses", "")).startswith("actions/upload-artifact")
    ]
    assert uploads, "the scenario must seed cell artifacts"
    for step in uploads:
        assert str(step["with"]["name"]).startswith("predict-")


def test_the_collect_scenario_is_partitioned_from_the_environment_bound_job() -> None:
    """The shared `scenario` job binds the deploy-environment input; running it
    for a collect dispatch would fail the run at the deployment-branch gate,
    from every branch but the environment's own, for a job that needs nothing
    the environment holds."""
    workflow = _load(INTEGRATION_TEST)
    # Both the matrix planner and the scenario job it feeds sit behind the
    # same partition, so a collect dispatch never plans or runs a matrix leg.
    # The schedule arm is named affirmatively: a cron event carries no inputs,
    # and the canary must run on the partitioned side rather than lean on
    # null-coercion making the inequality true by accident.
    for job_id in ("plan", "scenario"):
        assert own_condition(workflow["jobs"][job_id]) == (
            "github.event_name == 'schedule' || (inputs.scenario != 'collect' "
            "&& inputs.scenario != 'qp-labeler-smoke')"
        )
    assert own_needs(workflow["jobs"]["scenario"]) == ["plan"]
    # Its own dispatch, plus every whole-suite run — collect is part of the
    # promotion freshness suite under both gate selections, riding the run as
    # its own environment-free job, it belongs to every scenario `all` runs,
    # and it costs no tokens for either offline selection to drop.
    assert own_condition(_collect_scenario_job()) == (
        "inputs.scenario == 'collect'"
        " || inputs.scenario == 'gate' || inputs.scenario == 'offline-gate'"
        " || inputs.scenario == 'all' || inputs.scenario == 'all-offline'"
    )
    # `on:` parses as the YAML boolean True.
    options = workflow[True]["workflow_dispatch"]["inputs"]["scenario"]["options"]
    assert "collect" in options


def test_a_no_artifact_run_still_records_facts_via_a_matrix_derived_run_id() -> None:
    """The early no-artifact guard used to `exit 0` before any fact was written.
    It must now fall through to collect-plan + record-cell-failures, taking the
    run id from the matrix (a no-artifact run has no status.json to read it from),
    so a wholesale no-artifact run still persists its facts."""
    body = _aggregate_body()
    # The run id has a matrix fallback for the no-status.json case.
    assert "first(.include[].run_id)" in body, (
        "derive the run id from the matrix when none uploaded"
    )
    # The only early exit left is the genuinely-uncoverable tail: no run id at all
    # (no artifact AND no matrix). It must sit AFTER the run-id derivation, so the
    # no-artifact-but-has-matrix case reaches the fact recording below it.
    exit_idx = body.index("nothing to aggregate")
    assert body.index("first(.include[].run_id)") < exit_idx < body.index("record-cell-failures")
    # The old unconditional "no cell artifacts -> exit 0 immediately" must be gone.
    assert "no run id from artifacts or matrix" in body


def test_the_cli_is_pinned_to_the_checkout_not_to_the_branch_the_tree_sits_on() -> None:
    """The union loop rewrites this checkout to `origin/main` (`git checkout -B`),
    and the project is installed editable against that tree — so a bare
    `uv run fedcourts` after that line runs *main's* CLI. Identical on `main`,
    wrong everywhere else: the composite passes flags its own CLI defines, and
    the collect integration scenario runs from `staging`, so without the pin
    that scenario reports main's behavior and can never go green on a staging
    change to this contract.
    """
    steps = _load(COLLECT_ACTION)["runs"]["steps"]
    names = [str(s["name"]) for s in steps]
    pin = next(s for s in steps if s["name"].startswith("Pin the CLI"))

    # The pin is materialized before anything can consume it.
    assert names.index(pin["name"]) < names.index(
        next(n for n in names if n.startswith("Aggregate"))
    )
    # Copied out of the checkout into a directory no branch switch reaches, and
    # the lock stays the pin on what gets installed.
    assert '"${RUNNER_TEMP}/collect-cli"' in pin["run"]
    assert "--locked" in pin["run"]
    # Every file the wheel build reads, or the sync fails mid-collect instead.
    for needed in ("pyproject.toml", "uv.lock", "README.md", "src"):
        assert needed in pin["run"], f"the pinned copy must carry {needed}"

    # The consumer reads the pin's declared output, not a path convention.
    aggregate = next(s for s in steps if s["name"].startswith("Aggregate"))
    assert aggregate["env"]["FEDCOURTS"] == f"${{{{ steps.{pin['id']}.outputs.bin }}}}"

    # The tripwire: re-adding a bare `uv run fedcourts` anywhere in the
    # composite silently reintroduces the defect, since it only misbehaves off
    # `main` and only for a CLI surface that has moved since.
    body = COLLECT_ACTION.read_text()
    for line in body.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            continue  # the comments explain the rule
        assert "uv run fedcourts" not in stripped, f"call the pinned CLI, not `uv run`: {stripped}"


MERGE_SCRIPT_FROM_COMMIT = 'git show "${GITHUB_SHA}:scripts/merge-when-green.sh"'


def test_the_run_pr_is_merged_by_the_job_not_left_to_auto_merge() -> None:
    """Armed auto-merge never exercises the dev App's approval bypass, so each
    collect job ends by merging the PRs its collect step armed: a fresh token,
    the targets read from the composite's step output (never a workspace file),
    and the merge script read from the job's own commit rather than a working
    tree that has held cell artifacts."""
    for workflow in FAN_OUTS:
        steps = _steps(_collect_job(workflow))
        names = [s.get("name") for s in steps]
        collect = steps[names.index("Collect the run into one PR")]
        assert collect.get("id") == "collect"
        assert collect.get("timeout-minutes") == 50, "the collect step carries the token-life cap"
        mint, merge = steps[-2], steps[-1]
        assert mint.get("name") == "Mint merge token" and mint.get("id") == "merge-token"
        assert merge.get("name") == "Merge the run PR once its checks pass"
        # On the collect step alone, so a report step's API blip cannot strand
        # a pushed, jailed PR.
        gate = (
            "${{ !cancelled() && steps.collect.outcome == 'success' "
            + "&& steps.collect.outputs.merge-targets != '' }}"
        )
        assert mint["if"] == gate and merge["if"] == gate
        assert merge["env"]["GH_TOKEN"] == "${{ steps.merge-token.outputs.token }}"
        assert merge["env"]["CHECKS_TOKEN"] == "${{ github.token }}"
        assert merge["env"]["MERGE_TARGETS"] == "${{ steps.collect.outputs.merge-targets }}"
        assert MERGE_SCRIPT_FROM_COMMIT in merge["run"]
        # A run PR left open holds its cells out of later rounds, so its wait
        # is longer than the script's default and the step's cap clears it.
        assert 'MERGE_WAIT_SECONDS=2100 bash "$script" "$pr" "$sha" < /dev/null' in merge["run"]
        assert merge.get("timeout-minutes") == 40
        assert 'scripts/merge-when-green.sh"' not in merge["run"].replace(
            MERGE_SCRIPT_FROM_COMMIT, ""
        ), "the merge script must not be run from the working tree"


def test_the_composite_hands_merge_targets_through_a_step_output() -> None:
    action = _load(COLLECT_ACTION)
    assert (
        action["outputs"]["merge-targets"]["value"]
        == "${{ steps.aggregate.outputs.merge-targets }}"
    )
    aggregate = next(s for s in action["runs"]["steps"] if s.get("id") == "aggregate")
    assert "merge-targets<<MERGE_TARGETS_EOF" in aggregate["run"]
    # Only an armed PR is a target: the line sits inside the auto-merge branch.
    armed = aggregate["run"].split(ARM_AUTO_MERGE, 1)[1]
    assert armed.index("merge_targets+=") < armed.index("\n  fi\n")


def test_no_unattended_lane_arms_a_squash() -> None:
    # Data PRs land on `main` as merge commits under their titles; a squash
    # arm would land the same PR differently depending on who merged it.
    for path in (COLLECT_ACTION, WORKFLOWS / "run-analytics.yml", WORKFLOWS / "summarize.yml"):
        text = path.read_text()
        assert "--squash" not in text, path
    assert ARM_AUTO_MERGE in COLLECT_ACTION.read_text()
    analytics = (WORKFLOWS / "run-analytics.yml").read_text()
    # The board, the contest forecast, the update history, the metrics refresh
    # and the labeling runs.
    assert analytics.count(ARM_AUTO_MERGE.replace('"$url"', '"$url" ||')) == 5
    summarize = (WORKFLOWS / "summarize.yml").read_text()
    assert summarize.count(ARM_AUTO_MERGE.replace('"$url"', '"$url" ||')) == 1


def test_the_update_history_job_merges_its_pr_with_the_committed_script() -> None:
    job = _load(WORKFLOWS / "run-analytics.yml")["jobs"]["public-updates"]
    step = next(s for s in _steps(job) if s.get("name") == "Open or update the history PR")
    assert MERGE_SCRIPT_FROM_COMMIT in step["run"]
    assert step["env"]["CHECKS_TOKEN"] == "${{ github.token }}"


def test_the_contest_job_merges_its_pr_with_the_committed_script() -> None:
    job = _load(WORKFLOWS / "run-analytics.yml")["jobs"]["contest-forecast"]
    step = next(s for s in _steps(job) if s.get("name") == "Open or update the contest PR")
    assert MERGE_SCRIPT_FROM_COMMIT in step["run"]
    assert step["env"]["CHECKS_TOKEN"] == "${{ github.token }}"


def test_the_board_job_merges_its_pr_with_the_committed_script() -> None:
    job = _load(WORKFLOWS / "run-analytics.yml")["jobs"]["big-cases"]
    step = next(s for s in _steps(job) if s.get("name") == "Open or update the board PR")
    assert MERGE_SCRIPT_FROM_COMMIT in step["run"]
    assert step["env"]["CHECKS_TOKEN"] == "${{ github.token }}"
