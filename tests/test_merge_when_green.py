"""The unattended data-lane merge, driven against a stand-in for `gh`.

`scripts/merge-when-green.sh` lands the collect, big-case-board and update-history PRs because
armed auto-merge never exercises the dev App's approval bypass. Its contract is
mostly about when it does *not* merge — a moved head, a failed check, a refusal
nothing is still running to clear, a deadline — so each of those is driven
here, along with the merge itself: pinned to the pushed commit, retried while
the platform refuses it with checks still running, and the check-run read sent
with the checks token rather than the App's.

The stand-in answers each endpoint from a per-test script of responses (the
last one repeats) and logs every call, so a test asserts both what the script
concluded and what it asked the API to do.
"""

import json
import os
import stat
import subprocess
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "merge-when-green.sh"
SHA = "a" * 40
OTHER_SHA = "b" * 40
TITLE = "predict: 3 prediction(s) (run 20261012T141200Z) [auto-released]"

FAKE_GH = r"""#!/usr/bin/env python3
import json, os, subprocess, sys
args = sys.argv[1:]
state_dir = os.environ["FAKE_GH_DIR"]
scenario = json.load(open(os.path.join(state_dir, "scenario.json")))
if args[:1] != ["api"]:
    sys.exit(f"unexpected gh call {args}")
method = args[args.index("-X") + 1] if "-X" in args else "GET"
path = next(a for a in args[1:] if a.startswith("repos/"))
if method == "PUT" and path.endswith("/merge"):
    kind = "merge"
elif "/check-suites/" in path:
    kind = "suite-" + path.split("/check-suites/")[1].split("/")[0]
elif "/check-runs" in path:
    kind = "checks"
elif "/actions/runs" in path:
    kind = "runs"
elif "/pulls/" in path:
    kind = "pull"
else:
    sys.exit(f"unexpected path {path}")
with open(os.path.join(state_dir, "calls.jsonl"), "a") as log:
    log.write(json.dumps({"kind": kind, "args": args,
                          "token": os.environ.get("GH_TOKEN", "")}) + "\n")
counter = os.path.join(state_dir, f"{kind}.n")
n = int(open(counter).read()) if os.path.exists(counter) else 0
open(counter, "w").write(str(n + 1))
responses = scenario[kind]
resp = responses[min(n, len(responses) - 1)]
if "error" in resp:
    sys.stderr.write(resp["error"] + "\n")
    sys.exit(1)
# The script's own --jq filter runs over the API's JSON, as gh would run it, so
# the classification the filters do is exercised rather than stubbed.
body = json.dumps(resp["json"])
if "--jq" in args:
    flt = args[args.index("--jq") + 1]
    out = subprocess.run(["jq", "-r", flt], input=body, capture_output=True,
                         text=True, check=True).stdout
    sys.stdout.write(out)
else:
    sys.stdout.write(body + "\n")
"""


def _pull(
    state: str = "open",
    merged: bool = False,
    head: str = SHA,
    base: str = "main",
    head_repo: str | None = "owner/repo",
    head_ref: str = "predict/run-20261012T141200Z",
    title: str = TITLE,
) -> dict[str, Any]:
    return {
        "json": {
            "title": title,
            "state": state,
            "merged": merged,
            "head": {
                "sha": head,
                "ref": head_ref,
                "repo": {"full_name": head_repo} if head_repo else None,
            },
            "base": {"ref": base},
        }
    }


def _run_of(
    name: str,
    status: str = "completed",
    conclusion: str | None = "success",
    id_: int = 1,
    app: str = "github-actions",
) -> dict[str, Any]:
    return {
        "name": name,
        "status": status,
        "conclusion": conclusion,
        "id": id_,
        "app": {"slug": app},
    }


def _scanning_result(status: str = "in_progress", conclusion: str | None = None) -> dict[str, Any]:
    """The check run code scanning posts for the processing of uploaded results."""
    return _run_of("CodeQL", status, conclusion, id_=9, app="github-advanced-security")


def _checks(*runs: dict[str, Any]) -> dict[str, Any]:
    return {"json": {"total_count": len(runs), "check_runs": list(runs)}}


def _pr_runs(*runs: tuple[int, str] | dict[str, Any]) -> dict[str, Any]:
    """The Actions runs the sync PR started at its head: (check suite, status),
    or a dict overriding the defaults of one run."""
    rows = []
    for i, run in enumerate(runs):
        row: dict[str, Any] = {
            "id": 100 + i,
            "workflow_id": 900 + i,
            "name": f"workflow {i}",
            "check_suite_id": 0,
            "status": "completed",
            "conclusion": "success",
            "event": "pull_request",
            "repository": {"full_name": "owner/repo"},
            "head_repository": {"full_name": "owner/repo"},
        }
        if isinstance(run, dict):
            row.update(run)
        else:
            row["check_suite_id"], row["status"] = run
            if row["status"] != "completed":
                row["conclusion"] = None
        rows.append(row)
    return {"json": {"total_count": len(rows), "workflow_runs": rows}}


GREEN = _checks(_run_of("gate"), _run_of("paths"), _run_of("analyze (python)"))
RUNNING = _checks(_run_of("gate", "in_progress", None), _run_of("paths"))
REFUSED = {"error": 'gh: Required status check "gate" is expected. (HTTP 405)'}
MERGED = {"json": {"sha": "c" * 40, "merged": True}}


def _run(
    tmp_path: Path,
    scenario: dict[str, list[dict[str, Any]]],
    *args: str,
    wait_s: str = "60",
    extra_env: dict[str, str] | None = None,
) -> tuple[subprocess.CompletedProcess[str], list[dict[str, Any]], str]:
    fake_dir = tmp_path / "fake"
    fake_dir.mkdir(parents=True)
    gh = fake_dir / "gh"
    gh.write_text(FAKE_GH)
    gh.chmod(gh.stat().st_mode | stat.S_IEXEC)
    (fake_dir / "scenario.json").write_text(json.dumps(scenario))
    summary = tmp_path / "summary.md"
    env = {
        "PATH": f"{fake_dir}{os.pathsep}{os.environ['PATH']}",
        "FAKE_GH_DIR": str(fake_dir),
        "GH_TOKEN": "app-token",
        "CHECKS_TOKEN": "checks-token",
        "REPO": "owner/repo",
        "MERGE_WAIT_SECONDS": wait_s,
        "MERGE_POLL_SECONDS": "0",
        "GITHUB_STEP_SUMMARY": str(summary),
        **(extra_env or {}),
    }
    proc = subprocess.run(
        ["bash", str(SCRIPT), *(args or ("17", SHA))],
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    log = fake_dir / "calls.jsonl"
    calls = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    return proc, calls, summary.read_text() if summary.exists() else ""


def _merges(calls: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [c for c in calls if c["kind"] == "merge"]


def test_merges_once_every_check_concluded_pinned_to_the_pushed_commit(tmp_path: Path) -> None:
    proc, calls, summary = _run(
        tmp_path,
        {"pull": [_pull()], "checks": [RUNNING, RUNNING, GREEN], "merge": [MERGED]},
    )
    assert proc.returncode == 0, proc.stderr
    merges = _merges(calls)
    # Not asked while a check was still running.
    assert len(merges) == 1
    assert "sha=" + SHA in merges[0]["args"]
    assert "merge_method=merge" in merges[0]["args"]
    assert merges[0]["token"] == "app-token"
    assert "Merged" in summary


def test_the_merge_commit_takes_the_pr_title_and_number_as_its_subject(tmp_path: Path) -> None:
    # The auto-released mark and run id ride the title, and the daily cap is
    # counted from `main`'s subjects; the platform's own merge subject carries
    # neither. A `|` in a title must not shift the fields read before it.
    title = "metrics: refresh | the big-case board"
    proc, calls, _ = _run(
        tmp_path, {"pull": [_pull(title=title)], "checks": [GREEN], "merge": [MERGED]}
    )
    assert proc.returncode == 0, proc.stderr
    (merge,) = _merges(calls)
    assert f"commit_title={title} (#17)" in merge["args"]
    assert "sha=" + SHA in merge["args"]


def test_a_merge_method_override_is_honoured(tmp_path: Path) -> None:
    _, calls, _ = _run(
        tmp_path,
        {"pull": [_pull()], "checks": [GREEN], "merge": [MERGED]},
        extra_env={"MERGE_METHOD": "squash"},
    )
    (merge,) = _merges(calls)
    assert "merge_method=squash" in merge["args"]
    assert f"commit_title={TITLE} (#17)" in merge["args"]


def test_a_refusal_with_every_check_green_is_retried_once(tmp_path: Path) -> None:
    proc, calls, _ = _run(
        tmp_path, {"pull": [_pull()], "checks": [GREEN], "merge": [REFUSED, MERGED]}
    )
    assert proc.returncode == 0
    assert len(_merges(calls)) == 2


def test_check_runs_are_read_with_the_checks_token(tmp_path: Path) -> None:
    _, calls, _ = _run(tmp_path, {"pull": [_pull()], "checks": [GREEN], "merge": [MERGED]})
    assert [c["token"] for c in calls if c["kind"] == "checks"] == ["checks-token"]
    assert {c["token"] for c in calls if c["kind"] != "checks"} == {"app-token"}


def test_an_already_merged_pr_is_left_alone(tmp_path: Path) -> None:
    proc, calls, _ = _run(
        tmp_path,
        {"pull": [_pull(state="closed", merged=True)], "checks": [GREEN], "merge": [MERGED]},
    )
    assert proc.returncode == 0
    assert _merges(calls) == []


def test_a_closed_unmerged_pr_is_not_merged(tmp_path: Path) -> None:
    proc, calls, summary = _run(
        tmp_path, {"pull": [_pull(state="closed")], "checks": [GREEN], "merge": [MERGED]}
    )
    assert proc.returncode == 0
    assert _merges(calls) == []
    assert "closed unmerged" in summary


def test_a_pr_into_another_base_is_never_merged(tmp_path: Path) -> None:
    for base, head_ref in (("staging", "feat/x"), ("staging", "Main"), ("release", "main")):
        sub = tmp_path / f"{base}-{head_ref}".replace("/", "_")
        sub.mkdir()
        pull = _pull(base=base, head_ref=head_ref)
        proc, calls, summary = _run(sub, {"pull": [pull], "checks": [GREEN], "merge": [MERGED]})
        assert proc.returncode == 0
        assert _merges(calls) == [], (base, head_ref)
        assert "not a owner/repo branch into main, nor the main → staging sync" in summary


def test_the_main_to_staging_sync_is_merged_only_when_the_caller_opts_in(
    tmp_path: Path,
) -> None:
    pull = _pull(base="staging", head_ref="main", title="chore: sync main into staging")
    scenario = {
        "pull": [pull],
        "checks": [GREEN],
        "runs": [_pr_runs((7, "completed"))],
        "suite-7": [GREEN],
        "merge": [MERGED],
    }
    (tmp_path / "in").mkdir()
    proc, calls, _ = _run(tmp_path / "in", scenario, extra_env={"MERGE_SYNC": "true"})
    assert proc.returncode == 0
    assert len(_merges(calls)) == 1
    (tmp_path / "out").mkdir()
    proc, calls, summary = _run(tmp_path / "out", scenario)
    assert proc.returncode == 0
    assert _merges(calls) == []
    assert "nor the main → staging sync" in summary


SYNC_PULL = _pull(base="staging", head_ref="main", title="chore: sync main into staging")
SYNC_ENV = {"MERGE_SYNC": "true"}


def test_the_sync_ignores_a_failed_run_another_workflow_left_on_mains_tip(
    tmp_path: Path,
) -> None:
    """The sync's head is `main`'s tip, where a dispatched `run-repair` that
    failed reports its job as a failed check run; only the suites the sync PR
    itself started judge it."""
    repair = _checks(_run_of("validate", conclusion="failure"), _run_of("gate"), _run_of("paths"))
    ci = _checks(_run_of("gate"), _run_of("paths"))
    codeql = _checks(_run_of("analyze (python)"))
    proc, calls, _ = _run(
        tmp_path,
        {
            "pull": [SYNC_PULL],
            "checks": [repair],
            "runs": [_pr_runs((7, "completed"), (8, "completed"))],
            "suite-7": [ci],
            "suite-8": [codeql],
            "merge": [MERGED],
        },
        extra_env=SYNC_ENV,
    )
    assert proc.returncode == 0, proc.stderr
    assert len(_merges(calls)) == 1
    assert not [c for c in calls if c["kind"] == "checks"]
    (runs,) = [c for c in calls if c["kind"] == "runs"]
    assert any(f"head_sha={SHA}&event=pull_request" in a for a in runs["args"])
    assert {c["token"] for c in calls if c["kind"] in ("runs", "suite-7", "suite-8")} == {
        "checks-token"
    }


def test_a_failed_check_in_the_syncs_own_suites_stops_it(tmp_path: Path) -> None:
    red = _checks(_run_of("gate"), _run_of("paths"), _run_of("staging-base", conclusion="failure"))
    proc, calls, summary = _run(
        tmp_path,
        {
            "pull": [SYNC_PULL],
            "runs": [_pr_runs((7, "completed"))],
            "suite-7": [red],
            "merge": [MERGED],
        },
        extra_env=SYNC_ENV,
    )
    assert proc.returncode == 0
    assert _merges(calls) == []
    assert "failed checks (staging-base)" in summary


def test_a_sync_run_still_queued_is_waited_on(tmp_path: Path) -> None:
    """A run the sync PR started that has not yet created its jobs has no check
    runs to read, so the run's own status holds the merge."""
    ci = _checks(_run_of("gate"), _run_of("paths"))
    proc, calls, summary = _run(
        tmp_path,
        {
            "pull": [SYNC_PULL],
            "runs": [_pr_runs((7, "completed"), (8, "queued"))],
            "suite-7": [ci],
            "suite-8": [_checks()],
            "merge": [MERGED],
        },
        wait_s="0",
        extra_env=SYNC_ENV,
    )
    assert proc.returncode == 0
    assert _merges(calls) == []
    assert "checks still running" in summary


def test_a_sync_run_that_failed_before_creating_jobs_stops_it(tmp_path: Path) -> None:
    """A run that failed to start has a suite with no check runs, so its own
    conclusion is the only failure there is to hear; an older failed run of a
    workflow whose newest run passed is not."""
    ci = _checks(_run_of("gate"), _run_of("paths"))
    runs = _pr_runs(
        (7, "completed"),
        {"check_suite_id": 8, "conclusion": "startup_failure", "name": "codeql"},
        {"id": 50, "workflow_id": 900, "check_suite_id": 6, "conclusion": "failure"},
    )
    proc, calls, summary = _run(
        tmp_path,
        {
            "pull": [SYNC_PULL],
            "runs": [runs],
            "suite-6": [_checks()],
            "suite-7": [ci],
            "suite-8": [_checks()],
            "merge": [MERGED],
        },
        extra_env=SYNC_ENV,
    )
    assert proc.returncode == 0
    assert _merges(calls) == []
    assert "failed checks (codeql)" in summary


def test_a_forks_run_at_the_same_head_is_not_the_syncs(tmp_path: Path) -> None:
    ci = _checks(_run_of("gate"), _run_of("paths"))
    fork = {
        "check_suite_id": 9,
        "status": "action_required",
        "conclusion": None,
        "head_repository": {"full_name": "someone/fork"},
    }
    proc, calls, _ = _run(
        tmp_path,
        {
            "pull": [SYNC_PULL],
            "runs": [_pr_runs((7, "completed"), fork)],
            "suite-7": [ci],
            "suite-9": [_checks(_run_of("gate", conclusion="failure"))],
            "merge": [MERGED],
        },
        extra_env=SYNC_ENV,
    )
    assert proc.returncode == 0, proc.stderr
    assert len(_merges(calls)) == 1
    assert not [c for c in calls if c["kind"] == "suite-9"]


def test_a_failed_sync_runs_read_is_retried(tmp_path: Path) -> None:
    ci = _checks(_run_of("gate"), _run_of("paths"))
    proc, calls, _ = _run(
        tmp_path,
        {
            "pull": [SYNC_PULL],
            "runs": [{"error": "gh: HTTP 502"}, _pr_runs((7, "completed"))],
            "suite-7": [ci],
            "merge": [MERGED],
        },
        extra_env=SYNC_ENV,
    )
    assert proc.returncode == 0, proc.stderr
    assert len(_merges(calls)) == 1


def test_a_sync_head_from_a_fork_is_never_merged(tmp_path: Path) -> None:
    pull = _pull(base="staging", head_ref="main", head_repo="someone/fork")
    scenario = {"pull": [pull], "checks": [GREEN], "merge": [MERGED]}
    proc, calls, _ = _run(tmp_path, scenario, extra_env={"MERGE_SYNC": "true"})
    assert proc.returncode == 0
    assert _merges(calls) == []


def test_a_fork_head_is_never_merged(tmp_path: Path) -> None:
    for head_repo in ("someone/fork", None):
        sub = tmp_path / str(head_repo).replace("/", "_")
        sub.mkdir()
        proc, calls, _ = _run(
            sub, {"pull": [_pull(head_repo=head_repo)], "checks": [GREEN], "merge": [MERGED]}
        )
        assert proc.returncode == 0
        assert _merges(calls) == [], head_repo


def test_a_moved_head_is_left_for_review(tmp_path: Path) -> None:
    proc, calls, summary = _run(
        tmp_path, {"pull": [_pull(head=OTHER_SHA)], "checks": [GREEN], "merge": [MERGED]}
    )
    assert proc.returncode == 0
    assert _merges(calls) == []
    assert "head moved" in summary


def test_a_failed_check_stops_the_merge_required_or_not(tmp_path: Path) -> None:
    for failing in ("gate", "analyze (python)"):
        sub = tmp_path / failing.replace(" ", "_").strip("()")
        sub.mkdir()
        runs = _checks(
            _run_of("gate", conclusion="failure" if failing == "gate" else "success"),
            _run_of("paths"),
            _run_of("analyze (python)", conclusion="failure" if failing != "gate" else "success"),
        )
        proc, calls, summary = _run(sub, {"pull": [_pull()], "checks": [runs], "merge": [MERGED]})
        assert proc.returncode == 0
        assert _merges(calls) == []
        assert f"failed checks ({failing})" in summary


GREEN_BUT_FOR_THE_SCANNING_RESULT = _checks(
    _run_of("gate"), _run_of("paths"), _run_of("analyze (python)"), _scanning_result()
)


def test_a_late_code_scanning_result_is_waited_on_for_its_grace_then_merged_past(
    tmp_path: Path,
) -> None:
    # The analysis job passed; only the platform's processing of its results is
    # still running. Inside the grace nothing is asked.
    proc, calls, _ = _run(
        tmp_path,
        {"pull": [_pull()], "checks": [GREEN_BUT_FOR_THE_SCANNING_RESULT], "merge": [MERGED]},
        wait_s="1",
        extra_env={"MERGE_LATE_CHECK_GRACE_SECONDS": "3600"},
    )
    assert proc.returncode == 0, proc.stderr
    assert not _merges(calls)
    assert "the code scanning result check is still running" in proc.stderr

    # Past it, the merge is asked for, and the summary says what it went without.
    proc, calls, summary = _run(
        tmp_path / "past",
        {"pull": [_pull()], "checks": [GREEN_BUT_FOR_THE_SCANNING_RESULT], "merge": [MERGED]},
        extra_env={"MERGE_LATE_CHECK_GRACE_SECONDS": "0"},
    )
    assert proc.returncode == 0, proc.stderr
    assert len(_merges(calls)) == 1
    assert "without the code scanning result check" in summary


def test_a_code_scanning_result_that_concludes_in_its_grace_is_heard(tmp_path: Path) -> None:
    passed = _checks(_run_of("gate"), _run_of("paths"), _scanning_result("completed", "success"))
    proc, calls, summary = _run(
        tmp_path,
        {
            "pull": [_pull()],
            "checks": [GREEN_BUT_FOR_THE_SCANNING_RESULT, passed],
            "merge": [MERGED],
        },
        extra_env={"MERGE_LATE_CHECK_GRACE_SECONDS": "3600"},
    )
    assert proc.returncode == 0, proc.stderr
    assert len(_merges(calls)) == 1
    assert "without" not in summary

    failed = _checks(_run_of("gate"), _run_of("paths"), _scanning_result("completed", "failure"))
    proc, calls, _ = _run(
        tmp_path / "failed",
        {
            "pull": [_pull()],
            "checks": [GREEN_BUT_FOR_THE_SCANNING_RESULT, failed],
            "merge": [MERGED],
        },
        extra_env={"MERGE_LATE_CHECK_GRACE_SECONDS": "3600"},
    )
    assert proc.returncode == 0, proc.stderr
    assert not _merges(calls)
    assert "failed checks (CodeQL)" in proc.stderr


def test_only_the_code_scanning_result_check_may_be_late(tmp_path: Path) -> None:
    # The grace starts only once nothing else is running, and neither an
    # Actions job of the same name nor another app's check is ever late.
    held = {
        "analysis still running": _checks(
            _run_of("gate"),
            _run_of("paths"),
            _run_of("analyze (python)", "in_progress", None),
            _scanning_result(),
        ),
        "an Actions job named CodeQL": _checks(
            _run_of("gate"), _run_of("paths"), _run_of("CodeQL", "in_progress", None)
        ),
        "another app's check": _checks(
            _run_of("gate"),
            _run_of("paths"),
            _run_of("CodeQL", "in_progress", None, app="some-other-app"),
        ),
        "another check of the scanning app": _checks(
            _run_of("gate"),
            _run_of("paths"),
            _run_of("Dependency review", "in_progress", None, app="github-advanced-security"),
        ),
        "a required check not yet reported": _checks(_run_of("gate"), _scanning_result()),
        # Grouped by app and name, so the finished result check does not stand
        # in for the Actions job of the same name.
        "an Actions job behind a finished result check of its name": _checks(
            _run_of("gate"),
            _run_of("paths"),
            _run_of("CodeQL", "in_progress", None, id_=2),
            _scanning_result("completed", "success"),
        ),
        "a rerun of a result check that failed": _checks(
            _run_of("gate"),
            _run_of("paths"),
            _run_of("CodeQL", "completed", "failure", id_=5, app="github-advanced-security"),
            _scanning_result(),
        ),
        "a cancelled result check": _checks(
            _run_of("gate"), _run_of("paths"), _scanning_result("completed", "cancelled")
        ),
    }
    for i, (case, checks) in enumerate(held.items()):
        proc, calls, _ = _run(
            tmp_path / str(i),
            {"pull": [_pull()], "checks": [checks], "merge": [MERGED]},
            wait_s="1",
            extra_env={"MERGE_LATE_CHECK_GRACE_SECONDS": "0"},
        )
        assert proc.returncode == 0, (case, proc.stderr)
        assert not _merges(calls), case
        assert "checks still running" in proc.stderr, case


def test_a_refusal_past_the_late_check_says_what_was_not_heard(tmp_path: Path) -> None:
    proc, calls, _ = _run(
        tmp_path,
        {"pull": [_pull()], "checks": [GREEN_BUT_FOR_THE_SCANNING_RESULT], "merge": [REFUSED]},
        extra_env={"MERGE_LATE_CHECK_GRACE_SECONDS": "0"},
    )
    assert proc.returncode == 0, proc.stderr
    assert len(_merges(calls)) == 2
    assert "every check concluded but the code scanning result check" in proc.stderr


def test_a_malformed_grace_is_refused_before_any_call(tmp_path: Path) -> None:
    proc, calls, _ = _run(
        tmp_path,
        {"pull": [_pull()], "checks": [GREEN_BUT_FOR_THE_SCANNING_RESULT], "merge": [MERGED]},
        extra_env={"MERGE_LATE_CHECK_GRACE_SECONDS": "soon"},
    )
    assert proc.returncode == 2
    assert not calls


def test_a_superseded_cancelled_run_is_not_a_failure(tmp_path: Path) -> None:
    """`ci.yml` cancels a superseded run of the same ref, and the call sites'
    force-push and body edit fire two runs on one head: the newest run per
    name is the one that counts."""
    runs = _checks(
        _run_of("gate", conclusion="cancelled", id_=1),
        _run_of("gate", conclusion="success", id_=2),
        _run_of("paths"),
    )
    proc, calls, _ = _run(tmp_path, {"pull": [_pull()], "checks": [runs], "merge": [MERGED]})
    assert proc.returncode == 0, proc.stderr
    assert len(_merges(calls)) == 1


def test_a_newest_cancelled_run_is_waited_on_not_failed(tmp_path: Path) -> None:
    cancelled = _checks(_run_of("gate", conclusion="cancelled"), _run_of("paths"))
    proc, calls, summary = _run(
        tmp_path,
        {"pull": [_pull()], "checks": [cancelled, cancelled, GREEN], "merge": [MERGED]},
    )
    assert proc.returncode == 0
    assert len(_merges(calls)) == 1
    assert "failed checks" not in summary


def test_no_merge_is_asked_before_the_required_checks_report(tmp_path: Path) -> None:
    """A head with no check runs yet — or only some — looks quiet, but the
    required checks are still to come."""
    early = _checks(_run_of("paths"))
    proc, calls, summary = _run(
        tmp_path,
        {"pull": [_pull()], "checks": [_checks(), early], "merge": [MERGED]},
        wait_s="0",
    )
    assert proc.returncode == 0
    assert _merges(calls) == []
    assert "checks still running" in summary


def test_a_refusal_with_every_check_concluded_gives_up_with_the_platform_message(
    tmp_path: Path,
) -> None:
    approval = {"error": "gh: At least 1 approving review is required. (HTTP 405)"}
    proc, calls, summary = _run(
        tmp_path, {"pull": [_pull()], "checks": [GREEN], "merge": [approval]}
    )
    assert proc.returncode == 0
    assert len(_merges(calls)) == 2
    assert "approving review is required" in summary
    assert "every check concluded" in summary


def test_a_settled_refusal_resets_when_a_check_starts(tmp_path: Path) -> None:
    proc, calls, _ = _run(
        tmp_path,
        {
            "pull": [_pull()],
            "checks": [GREEN, RUNNING, GREEN, GREEN],
            "merge": [REFUSED, REFUSED, MERGED],
        },
    )
    assert proc.returncode == 0
    assert len(_merges(calls)) == 3


def test_the_deadline_bounds_the_wait(tmp_path: Path) -> None:
    proc, calls, summary = _run(
        tmp_path, {"pull": [_pull()], "checks": [RUNNING], "merge": [MERGED]}, wait_s="0"
    )
    assert proc.returncode == 0
    assert _merges(calls) == []
    assert "not merged within 0s" in summary


def test_a_failed_read_is_retried_not_read_as_closed(tmp_path: Path) -> None:
    proc, calls, summary = _run(
        tmp_path,
        {"pull": [{"error": "gh: HTTP 502"}, _pull()], "checks": [GREEN], "merge": [MERGED]},
    )
    assert proc.returncode == 0, proc.stderr
    assert len(_merges(calls)) == 1
    assert "closed unmerged" not in summary


def test_bad_arguments_and_a_missing_checks_token_are_refused_before_any_call(
    tmp_path: Path,
) -> None:
    cases: list[tuple[tuple[str, ...], dict[str, str]]] = [
        (("17",), {}),
        (("pr-17", SHA), {}),
        (("17", "abc"), {}),
        (("17", SHA.upper()), {}),
        (("17", SHA), {"CHECKS_TOKEN": ""}),
    ]
    for i, (args, extra) in enumerate(cases):
        sub = tmp_path / str(i)
        sub.mkdir()
        proc, calls, _ = _run(
            sub, {"pull": [_pull()], "checks": [GREEN], "merge": [MERGED]}, *args, extra_env=extra
        )
        assert proc.returncode != 0, args
        assert calls == []
