#!/usr/bin/env bash
# Merge one unattended data-lane PR into `main`, or the `main` → `staging` sync
# PR, once its checks pass, pinned to the commit the job that built it pushed.
#
#   merge-when-green.sh <pr-number> <head-sha>
#
# Environment: `GH_TOKEN` (the dev App token, minted fresh by the calling step),
# `CHECKS_TOKEN` (a token with checks read for the check-run listing, and
# actions read too under `MERGE_SYNC=true` — the job's ambient `GITHUB_TOKEN`,
# so the dev App needs neither permission), `REPO`
# (owner/name). Optional: `MERGE_REQUIRED_CHECKS` (space-separated check names
# that must have reported before a refusal counts as settled; default
# `gate paths`), `MERGE_METHOD` (default `merge`), `MERGE_WAIT_SECONDS`
# (default 1200), `MERGE_POLL_SECONDS` (default 30),
# `MERGE_LATE_CHECK_GRACE_SECONDS` (default 300; how long the code scanning
# result check is waited on once nothing else is running), `MERGE_SYNC` (`true`
# admits the main → staging sync; any other value refuses a `staging` base).
#
# The merge commit's subject is the PR's title with its number, `<title> (#N)`,
# rather than the platform's `Merge pull request #N from <branch>`. The title
# is what a lane writes for `main`'s log: a run PR's title carries its run id
# and, for a round the review hold auto-released, the auto-released mark that
# the next round's `hold-decision` counts its daily cap from. The merge commit
# is dated when it lands, so that count reads the round on `main` from the
# moment it merges, however long the PR waited; for a collect PR the branch
# commit beneath it carries the same mark under the time it was built. A PR
# merged by hand takes the repository's default merge subject instead, which
# docs/security.md sets to the same PR title.
#
# Why this exists rather than `gh pr merge --auto`. `main: require approval`
# lists the dev App as a pull-request-only bypass actor, and that bypass is what
# lets the unattended lanes — the predict/evaluate `collect` PRs, the big-case
# board, the update history, the metrics refresh, the case summaries and the
# labeling runs — land without a human. Auto-merge never exercises a bypass:
# it waits until the PR satisfies every rule, approval included, so an armed
# bot PR sits blocked with every check green. A merge call made by the dev App
# itself is expected to exercise it — unverified until the first production
# run, whose merge step either reports the merge or quotes the platform's
# refusal, leaving the PR as it would have been. The call sites still arm auto-merge first, so a PR
# this script gives up on merges the moment the maintainer approves it.
#
# What still binds. The bypass is on the approval ruleset alone; `main: require
# PR`, which carries the required `gate` and `paths` checks, does not list the
# dev App, so the platform refuses this merge until those checks pass. The
# script never decides that a PR is green — it asks to merge and the ruleset
# answers. Its own refusals are all conservative:
#
# - **Pinned head.** The merge passes `sha`, so it lands only the commit the
#   calling job pushed and jailed. A push onto the branch afterwards — by any
#   identity — makes the platform refuse it, and the PR is left for the
#   maintainer's review, where `dismiss stale reviews` and the extra-approval
#   rule for unattributed changes apply.
# - **Its own lanes only.** A PR is merged only into `main`, or — when the
#   caller sets `MERGE_SYNC=true`, which only `sync-staging` does — into
#   `staging` from the head `main`: the sync, whose content is `main`'s own
#   history and which `staging: code owners` lets the dev App land past
#   code-owner review. Any other base, or a head in another repository, is
#   never merged, whatever number it was handed.
# - **Every check is heard first, and any failure stops it,** required or not:
#   the merge is asked for only once nothing is still running (but for the one
#   check the next point names), so a red CodeQL run on a data PR gets a human
#   look before it lands. Only each check's newest run
#   counts, and a cancelled one is waited on rather than failed: `ci.yml`
#   cancels a superseded run of the same ref, and the call sites' own force-push
#   and body edit fire two runs on one head.
# - **One check may be late, and only that one.** Code scanning posts its own
#   `CodeQL` check run (app `github-advanced-security`) for the processing of
#   the results the analysis job uploaded, and the platform can leave it in
#   progress for hours after that job has passed. A data PR left open that long
#   holds its cells out of later predict rounds and lets a later evaluate round
#   grade the same cells again. So once the required checks have concluded,
#   nothing has failed, and that check is the only one still queued or in
#   progress — so the analysis job, an Actions check like any other, is no
#   longer running and did not fail — the script waits `MERGE_LATE_CHECK_GRACE_SECONDS` more for it and then asks to
#   merge without it. The check reports new alerts in the code a pull request
#   changes, and the required `paths` check holds every PR a data lane hands
#   this script to artifacts no analysis reads. If it concludes in the grace
#   it is heard like any other: a failed one stops the merge. A check from any
#   other app, or an Actions job of the same name, is never late in this sense,
#   and neither is a rerun of the result check after a run of it failed, nor a
#   cancelled one: those are waited on like any other check. The sync never
#   meets the rule, since the result check is in none of the suites it reads.
# - **The sync hears its own checks.** The sync's head is `main`'s tip, and
#   every workflow that runs at that tip — a dispatched `run-repair`, `run-ops`,
#   an analytics mode — reports its jobs as check runs on the same commit, so
#   reading every check run on the head would let any unrelated failure or slow
#   job there hold the sync. With `MERGE_SYNC=true` the script reads only the
#   check suites of the Actions runs the pull request itself started (event
#   `pull_request` at the head, from this repository) — `ci.yml`'s required
#   checks and CodeQL's analysis among them. It waits on any such run still
#   queued, so a run that has not yet created its jobs is waited on rather than
#   unheard, and fails on one whose newest run of its workflow failed outright,
#   since a run that failed before creating jobs has no check run to fail. A
#   run started after the listing is not heard until the next poll, as on the
#   data path; the ruleset's own required checks still bind the merge. That
#   listing needs actions read on `CHECKS_TOKEN`. A data PR's head is a branch commit
#   nothing else runs at, so it keeps reading every check run on the head.
#
# Call sites run this file as their own job's commit holds it — copied out with
# `git show "${GITHUB_SHA}:scripts/merge-when-green.sh"` to the runner's temp
# directory — never from the working tree: by the time a collect job merges,
# its tree has held cell artifacts, and a script read from there would be
# whatever those left behind, run against a token that can merge to `main`.
#
# Every give-up path exits 0 with a warning and a line in the step summary: the
# artifact is already pushed and its PR open, which is the state a refused merge
# leaves, and the run's own work did not fail. A refusal that persists once the
# required checks have reported and nothing it waits on is still running is reported with
# the platform's own message, because that is what a missing bypass looks like.

set -euo pipefail

if [ "$#" -ne 2 ]; then
  echo "usage: merge-when-green.sh <pr-number> <head-sha>" >&2
  exit 2
fi
pr=$1
sha=$2
: "${GH_TOKEN:?GH_TOKEN must hold the dev App token}"
: "${CHECKS_TOKEN:?CHECKS_TOKEN must hold a token with checks read (and actions read for the sync)}"
: "${REPO:?REPO must name owner/repo}"
case "$pr" in
  '' | *[!0-9]*)
    echo "pr must be a number, got '${pr}'" >&2
    exit 2
    ;;
esac
case "$sha" in
  '' | *[!0-9a-f]*)
    echo "head sha must be a lowercase hex commit id, got '${sha}'" >&2
    exit 2
    ;;
esac
[ "${#sha}" -eq 40 ] || {
  echo "head sha must be 40 hex characters, got '${sha}'" >&2
  exit 2
}

method=${MERGE_METHOD:-merge}
wait_s=${MERGE_WAIT_SECONDS:-1200}
late_grace_s=${MERGE_LATE_CHECK_GRACE_SECONDS:-300}
case "$late_grace_s" in
  '' | *[!0-9]*)
    echo "MERGE_LATE_CHECK_GRACE_SECONDS must be a number of seconds, got '${late_grace_s}'" >&2
    exit 2
    ;;
esac
poll_s=${MERGE_POLL_SECONDS:-30}
read -r -a required <<<"${MERGE_REQUIRED_CHECKS:-gate paths}"
deadline=$(($(date +%s) + wait_s))
pr_url="${GITHUB_SERVER_URL:-https://github.com}/${REPO}/pull/${pr}"
fallback="it lands on the maintainer's approval if auto-merge is armed, and needs a manual merge otherwise"

report() {
  # $1 = annotation level, $2 = message. The annotation expires with the run,
  # so the summary carries it too.
  echo "::$1::$2" >&2
  if [ -n "${GITHUB_STEP_SUMMARY:-}" ]; then
    printf '%s\n' "$2" >>"$GITHUB_STEP_SUMMARY"
  fi
}

# Sleep to the next poll, or give up at the deadline. Every unanswered state
# ends here, so the wait is bounded whatever the API does.
next_poll() {
  if [ "$(date +%s)" -ge "$deadline" ]; then
    report warning "PR #${pr}: not merged within ${wait_s}s (last refusal: ${last_refusal:-none}); ${fallback} (${pr_url})."
    exit 0
  fi
  sleep "$poll_s"
}

# The answers are joined on `|`, not tabs: tab is IFS whitespace, so `read`
# would collapse an empty field and shift the ones after it. The title goes
# last, so a `|` inside it stays in the last variable rather than shifting the
# fields before it.
PULL_JQ='[.state, (.merged | tostring), .head.sha, .base.ref, (.head.repo.full_name // ""), .head.ref, .title] | join("|")'
# Newest run per app and check name, then: how many are still unsettled
# (queued, running, or cancelled) apart from a late code scanning result
# check, whether that one is late (queued or in progress, with no failed run of
# it on the head), the failed ones, and the ones that concluded.
# It reads one array of check runs, slurped from the listing below.
# shellcheck disable=SC2016 # `$latest` and `$open` are jq variables, not shell ones
CHECKS_JQ='def scanning: (.app.slug // "") == "github-advanced-security" and .name == "CodeQL";
  def bad: .status == "completed"
    and (.conclusion | IN("failure", "timed_out", "action_required", "startup_failure", "stale"));
  (map(select(scanning and bad)) | length == 0) as $clean
  | def late: $clean and scanning and (.status | IN("queued", "in_progress"));
  [group_by([(.app.slug // ""), .name])[] | max_by(.id)] as $latest
  | ($latest | map(select(.status != "completed" or .conclusion == "cancelled"))) as $open
  | [ ($open | map(select(late | not)) | length | tostring),
      ($open | map(select(late)) | length | tostring),
      ($latest | map(select(bad) | .name) | join(",")),
      ($latest | map(select(.status == "completed" and .conclusion != "cancelled") | .name) | join(",")) ]
  | join("|")'
# The sync's own runs (a fork's run at the same head is not the sync's): how
# many are not yet completed, their check suites, then the workflows whose
# newest run failed outright — last, so a `|` in a name stays in that field.
# shellcheck disable=SC2016 # `$own` is a jq variable, not a shell one
PR_RUNS_JQ='[.workflow_runs[] | select(.head_repository.full_name == .repository.full_name)] as $own
  | [ ($own | map(select(.status != "completed")) | length | tostring),
      ($own | map(.check_suite_id | tostring) | join(" ")),
      ($own | group_by(.workflow_id) | map(max_by(.id))
        | map(select(.status == "completed"
          and (.conclusion | IN("failure", "timed_out", "action_required", "startup_failure", "stale")))
          | .name | gsub(","; " ")) | join(",")) ]
  | join("|")'

# Print the check runs that judge this PR, one JSON value each, for CHECKS_JQ
# to slurp; sets `runs_pending` to the sync's own runs not yet completed and
# `runs_failed` to the workflows whose newest such run failed outright. One
# page of 100 per listing: a data PR's head carries well under a dozen check
# runs, and so does each of the sync's own suites.
read_checks() {
  runs_pending=0
  runs_failed=""
  if [ "${MERGE_SYNC:-}" != "true" ]; then
    GH_TOKEN="$CHECKS_TOKEN" timeout 30 \
      gh api "repos/${REPO}/commits/${sha}/check-runs?per_page=100" --jq '.check_runs[]'
    return
  fi
  local pr_runs suites suite
  pr_runs=$(GH_TOKEN="$CHECKS_TOKEN" timeout 30 \
    gh api "repos/${REPO}/actions/runs?head_sha=${sha}&event=pull_request&per_page=100" \
    --jq "$PR_RUNS_JQ") || return 1
  IFS='|' read -r runs_pending suites runs_failed <<<"$pr_runs"
  case "$runs_pending" in
    '' | *[!0-9]*) return 1 ;;
  esac
  for suite in $suites; do
    case "$suite" in
      '' | *[!0-9]*) return 1 ;;
    esac
    GH_TOKEN="$CHECKS_TOKEN" timeout 30 \
      gh api "repos/${REPO}/check-suites/${suite}/check-runs?per_page=100" \
      --jq '.check_runs[]' || return 1
  done
}

listing=$(mktemp)
trap 'rm -f "$listing"' EXIT
settled_refusals=0
last_refusal=""
late_since=""
while :; do
  # Each read is bounded and a failed one is retried at the next poll rather
  # than ending the step: a blip here would otherwise strand a green PR. The
  # output is assigned before it is parsed, so an empty answer can never read
  # as a closed PR.
  if ! info=$(timeout 30 gh api "repos/${REPO}/pulls/${pr}" --jq "$PULL_JQ"); then
    last_refusal="reading the pull request failed"
    next_poll
    continue
  fi
  IFS='|' read -r state merged head base head_repo head_ref title <<<"$info"
  if [ -z "$state" ]; then
    last_refusal="the pull request read came back empty"
    next_poll
    continue
  fi
  if [ "$merged" = "true" ]; then
    echo "PR #${pr} is already merged."
    exit 0
  fi
  if [ "$state" != "open" ]; then
    report warning "PR #${pr} was closed unmerged; nothing to merge (${pr_url})."
    exit 0
  fi
  if [ "$head_repo" != "$REPO" ] \
    || { [ "$base" != "main" ] && { [ "${MERGE_SYNC:-}" != "true" ] \
      || [ "$base" != "staging" ] || [ "$head_ref" != "main" ]; }; }; then
    report warning "PR #${pr} is not a ${REPO} branch into main, nor the main → staging sync (base ${base}, head ${head_repo:-unknown}:${head_ref:-unknown}); not merged (${pr_url})."
    exit 0
  fi
  if [ "$head" != "$sha" ]; then
    report warning "PR #${pr}'s head moved from ${sha} to ${head} after this job pushed it; left for the maintainer's review (${pr_url})."
    exit 0
  fi

  # Read into a file in this shell, not a command substitution, so the
  # `runs_pending` that read_checks sets survives it.
  if ! read_checks >"$listing" || ! checks=$(jq -rs "$CHECKS_JQ" "$listing"); then
    last_refusal="reading the check runs failed"
    next_poll
    continue
  fi
  IFS='|' read -r pending late failed concluded <<<"$checks"
  pending=$((pending + runs_pending))
  failed=${failed:+${failed}${runs_failed:+,}}${runs_failed}
  if [ -n "$failed" ]; then
    report warning "PR #${pr} has failed checks (${failed}); left open for a manual look (${pr_url})."
    exit 0
  fi

  # Ask only once every check has had its say: the required checks have
  # concluded and nothing — required or not — is still queued, running, or
  # waiting on a rerun, the late code scanning result check below aside.
  # Merging the moment the ruleset would accept it would
  # land a PR while a non-required check could still fail.
  reported=true
  for name in "${required[@]}"; do
    case ",${concluded}," in
      *",${name},"*) ;;
      *) reported=false ;;
    esac
  done
  if [ "$reported" != true ] || [ "$pending" != "0" ]; then
    settled_refusals=0
    late_since=""
    last_refusal="checks still running"
    next_poll
    continue
  fi

  # Only the code scanning result check is still running. Its grace is counted
  # from the first poll that saw nothing else left, so a rerun of any other
  # check starts it over.
  past_late=""
  if [ "$late" != "0" ]; then
    now=$(date +%s)
    late_since=${late_since:-$now}
    if [ $((now - late_since)) -lt "$late_grace_s" ]; then
      settled_refusals=0
      last_refusal="the code scanning result check is still running"
      next_poll
      continue
    fi
    past_late=" without the code scanning result check, still running ${late_grace_s}s after every other check concluded"
  else
    late_since=""
  fi

  if out=$(timeout 30 gh api -X PUT "repos/${REPO}/pulls/${pr}/merge" \
    -f merge_method="$method" -f sha="$sha" -f commit_title="${title} (#${pr})" \
    --jq '.sha' 2>&1); then
    echo "Merged PR #${pr} at ${sha} as ${out}${past_late}."
    if [ -n "${GITHUB_STEP_SUMMARY:-}" ]; then
      printf 'Merged %s once its checks passed%s.\n' "$pr_url" "$past_late" >>"$GITHUB_STEP_SUMMARY"
    fi
    exit 0
  fi
  last_refusal=$(printf '%s' "$out" | tr '\n' ' ' | cut -c1-300)

  # A refusal with every check it waits on concluded means the platform wants
  # something no check will supply — an approval the bypass did not cover, a conflict, a
  # moved base. Twice running, so a check that starts between two polls (a
  # rerun, a late suite) resets the count instead of ending the wait.
  settled_refusals=$((settled_refusals + 1))
  if [ "$settled_refusals" -ge 2 ]; then
    report warning "PR #${pr}: merge refused with every check concluded${past_late:+ but the code scanning result check} (${last_refusal}); ${fallback} (${pr_url})."
    exit 0
  fi
  next_poll
done
