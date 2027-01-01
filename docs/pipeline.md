# Pipeline & triggers

Every workflow in the table below enters one of two ways: a **schedule**, or a
**`workflow_dispatch`**. Nothing is started by filing or labeling an issue, and
no stage hands work to the next by creating one — each stage derives what it
owes from committed state, so a round that failed, was declined, or never fired
is simply re-derived next cycle. That is the pipeline's level-triggered spine:
what a lane does is a function of the ledger, never of a request someone made.
One lane is deliberately outside it: `run-backtest`'s fortnightly replay is a
sampled measurement rather than a backlog, so a fortnight nobody released is a
sample not taken — the next cadence draws a fresh one instead of re-deriving
that one. And one lane answers requests rather than a ledger: `corpus-check`
runs the check a pull request's description declares — still level-triggered,
since each poll derives the unanswered requests from the open PRs and their
result comments, and still started only by a schedule or a dispatch.

The trigger surface is therefore the trust boundary†, and the platform holds it:
a `schedule` fires only from the **default branch**, so a cron can run only what
a maintainer-approved promotion put on `main`; a `workflow_dispatch` is refused by
GitHub to anyone without repository write, and by the run gate to any write
holder `config/dispatchers.json` does not name; and every privileged job binds a
deployment environment whose branch policy pins the ref it may run from (`prod`
to `main`, `staging` to `staging` and the promotion train's `promote/*`
candidates, `corpus-write` — the corpus writer jobs' alone, the one environment
the production read-write role trusts — and `corpus-check` and
`corpus-check-auto` to `main`) — a job naming one
as a literal is refused at
the deployment gate from any other ref before a step runs, and the three
branch-resolving workflows (`integration-test`, `run-analytics`, `summarize`) resolve an
off-list ref to an auto-created empty environment holding no role variables and
no keys, failing closed at the first credential instead (the carve-out is in
[security.md](security.md)). The trigger decides only
*when* a round derives — never what it spends on, which is the `review` hold's.
(CI, the workflow linters and CodeQL do take `pull_request`, which any fork
contributor fires; none of them binds an environment, names a secret, or mints a
token or role, so privilege and outside reachability stay disjoint — see
[SECURITY.md](../SECURITY.md).)

| Workflow         | Trigger(s)                          | Engine(s)            |
|------------------|-------------------------------------|----------------------|
| `run-pull`       | daily schedules (4 pull windows, 12 live windows every 2h), manual dispatch (+ dispatch-only `enrich-opinions` mode) | script (no agent)    |
| `run-seed`       | daily schedules (4 windows), manual | script (no agent)    |
| `run-repair`     | manual dispatch only (one maintenance pass per dispatch, dry-run by default) | script (no agent)    |
| `run-predict`    | daily schedules (14:12 and 17:32 UTC), input-less dispatch (manual, or the dispatch App's chain jobs) | Claude Code + Codex + Gemini |
| `run-evaluate`   | daily schedule (15:39 UTC), manual dispatch whose one input picks the derivation: the backlog, the `reasoning-pilot` round of the `predicted_reasoning_quality` grade (a re-grade of a fixed sample under the registered prompt), or its `reasoning-pilot-merits` round over the replay merits calibration cells (the newest merits back-test's kept forecasts), each always held for review and committing nothing | Claude Code + Codex + Gemini |
| `run-backtest`   | biweekly schedule (even ISO weeks, Sat 06:23 UTC — pinned cert parameters over the paid population, spends only on the manual `review` release), manual dispatch (replay/engine/limit/terms params; `replay: merits` replays the predictors over decided argued cases at the merits grant and briefed moments instead, dispatch only; `replay: cert-compare` / `merits-compare` replay one predictor against the model `candidate` names, dispatch only; `replay: salience-gate` runs the token-free gate replay instead of the predictors) | Claude Code + Codex + Gemini (replay) |
| `run-ops`        | daily schedule (ops report, weekly performance digest on the run summary, public status snapshot, prediction-reading digest), manual | script (no agent)    |
| `post-public-update` | weekly schedule (Mon 12:57 UTC), manual dispatch (`week`; re-dispatching a missed week is safe, since the post is idempotent per week) | script (no agent); creates up to three Buttondown drafts (the Court update, the forecasts update and the AI-cases update), or, while the `website` environment's switch is on, one combined draft whose sections show by the reader's tags (there a quiet AI-cases week drops its section instead of posting a note, and a missing tag id fails the job), or, while the switch reads `choices`, that one draft narrowed to each reader's stored choices, a condition per case, addressed to the readers shown at least one block (its ranking and topics follow the ledger as it stands, so a re-dispatch after new forecasts or labels can find the week's unsent draft addressed differently and fail, naming it); the switch is read per run, so change it between weeks and follow a change with a fresh dispatch, not a re-run of failed jobs; never sends |
| `run-analytics`  | manual dispatch + weekly schedule (metrics refresh, Mon 05:41 UTC) + daily schedule (big-case board, 04:36 UTC) + weekly schedule (update history, Mon 12:59 UTC) + weekly schedules (topic labeling: petitions Sat 09:08 UTC, applications Sun 09:04 UTC, merits side coding Thu 09:14 UTC, behind the `review` hold) + weekly schedule (AI-case candidates, Fri 21:11 UTC) + weekly schedule (follow-on dockets of listed AI cases, Tue 21:21 UTC) + weekly schedule (merits coverage check, Wed 09:22 UTC) + daily schedule (order-list reconciliation, 15:33 UTC) + daily schedule (forecast-coverage verdict, 16:09 UTC) + twice-daily schedule (contest forecast, 05:24 and 20:24 UTC, whose reconcile job makes one tool-less Messages API call per reading owed, behind no hold) | script; the `qp-topic-label`, `qp-topic-label-applications`, `qp-topic-label-petition-dockets`, `qp-topic-replicate`, `qp-topic-replicate-applications` and `alignment-side-code` modes each run one Claude Code labeler |
| `summarize`      | daily schedule (03:43 UTC), manual dispatch (`limit`); every run spends only on the `review` release, or on auto-release within the trailing spend budget (*Auto-release*) | script; one Messages API call per case (two when a rejected response is retried), no tools and no agent |
| `integration-test` | manual dispatch + daily canary  | script; engine-smoke runs one real agent cell, engine-actions-smoke one boot probe per engine (the canary), engine-tool-smoke one tool probe per engine, each repro-family scenario one real cell against its pinned record, and qp-labeler-smoke one labeling agent over a synthetic extract |
| `corpus-check`   | schedule every 30 minutes (:19, :49), input-less manual dispatch; a check of PR code runs only on the maintainer's `corpus-check` approval, an allowlisted `at: main` query unapproved under `corpus-check-auto` | script — the PR's own declared command, or `main`'s code for an `at: main` query (no agent) |
| `staging-corpus-refresh` | manual dispatch (dry-run by default) | script (no agent)    |
| `promote`        | manual dispatch                     | script (no agent)    |
| `sync-staging`   | daily schedule + manual dispatch    | script (no agent)    |
| `promotion-prep` (the promotion train) | manual dispatch (the only trigger that cuts a candidate) + hourly schedule (:26), which carries an open candidate to the merge | script (no agent); its `gate` dispatch runs integration-test's paid suite once per candidate |

† Two gates hold it, both pinned by `tests/test_workflow_auth_gate.py`. The
**trigger** is one: the test sweeps the whole workflow directory for any trigger
class an actor without repository write could fire (`issues`, `issue_comment`,
`pull_request_target`, `workflow_run` and their kin), pins the five privileged
lanes to the platform-gated two, requires every job that mints a token, assumes
the S3 role, or runs an agent to bind one of the branch-policied environments,
and holds the `pull_request` workflows to a shape with nothing in it to reach.
So a workflow added later inherits the boundary rather than having to remember
it; one that genuinely needs an outside-reachable trigger fails that sweep and
has to bring a fail-closed sender check (`fedcourts authorize-trigger`) with
it. The **starter** is the other, because repository write is wider than the
people who should start spend — the agent account interactive sessions act as
holds it. Every workflow that binds an environment (every row above but
`promote` and `run-ops`, which bind none and name no secret) opens with an
`authorize` job that runs the self-contained, code-owned
`src/fedcourtsai/run_gate.py` by path from a sparse checkout of itself and its
allow-list: a dispatch proceeds only for a human `config/dispatchers.json`
names, or for the pipeline bot it allows for that workflow (the dispatch App,
for `run-predict`, `run-pull` and `integration-test`); a re-run of any run, scheduled ones included, only
for such a human; a first attempt only for a dispatch, `schedule`, `push` or
`pull_request`. Every other job needs that job and ends its condition with the
same guard, which also re-checks a re-run of *some* jobs — that keeps the
authorize job's earlier success instead of re-running it — against the attempt
it judged and the re-runner list it published, and a closing `run-gate` job
that needs every job fails the run when the guard refused. A refused run fails
at its first job and starts nothing else; a partial re-run by an unlisted login
skips every job it re-runs and fails at `run-gate`, so it never reads as a
green run. A refused run still holds its workflow-level concurrency group
while it fails, and can displace a pending run queued on the same group
(*The run gate and its allow-list* in [security.md](security.md) carries
the residuals). The reasoning, and what the environment restriction buys beneath both,
is the *Trigger surface* bullet in [SECURITY.md](../SECURITY.md).

## `run-ops` — the daily operational roll-up

`run-ops` produces nothing the pipeline consumes: it is a read-only daily roll-up of
operational analytics, consolidated so it reads as a summary — pipeline health
(the Actions run history — the newest 200 runs of the ordinary workflows plus
the newest day of `corpus-check`'s half-hourly polls, whose replaced pending
runs end `cancelled` by design and count as neither success nor failure —
dormant workflows folded into one line), **substance**
(is the machine producing: scored cells by stratum with deltas against the
week-old snapshot when one exists — else the newest,
replay calibration vs the modern-cert deny base rate with the sample size beside
every number, per-predictor evaluation-score distributions, and live-frontier
readiness — each sub-block shown only once its feed exists), **spend & cost**
(the `usage.json` ledger + Actions minutes from run durations, and, as
`measured_spend`, the spend backstop's own trailing-window total by source: agent
cells, summaries and topic-labeler runs. The snapshot's `spend` block is
cumulative and holds the agent cells alone, so a figure read against the
auto-release budget or the backstop's ceiling is `measured_spend.total_usd`,
never a difference between two snapshots' `spend` totals), **agent signals**
(the committed `flags.json` / `tooling.json` and evaluator leakage gradings,
scoped to a recent window so old, fixed flags age out of the summary — the
`agent-feedback` issue and the raw ledger still keep every flag; the flags
table is the per-run roll-up's grouped table, with tracked themes as counts,
and a provenance line counts the harness-written flags and the cells whose
malformed `flags.json` was normalised), and **stale
fan-out labels** (open issues wearing a `run:*` label, oldest first — markers
left behind rather than queued work, since nothing keys on a label and each
stage derives its own backlog, so the section says to clear them; deleting the
two labels from the repository retires the section for good) — rendered by
`fedcourts ops-report`. It renders the current view onto its own **Actions run
summary** and appends each JSON snapshot to a dedicated **`ops-metrics` branch**
(an orphan time-series that never merges to `main`, so the default branch stays
clean and a prior snapshot backs the substance deltas). The report is a
per-run artifact rather than a standing body edited in place: what a maintainer
reads is the weekly performance digest appended to the same run summary, the
public status page, and the daily digest issue below, and what alarms is the
issue-as-alarm channel. It triggers
nothing and touches neither `main` nor the corpus. It reports the **promoted**
state: scheduled runs execute from the default branch, so the report describes
the tree that is actually running rather than the one staged for the next batch —
and the lag is confined to code and config, since the substance and spend
sections read `data/` and `metrics/`, which the writers commit to `main`
directly. One reading note the report carries itself: `promote` is
level-triggered, so its failures are unsatisfied-gate reports rather than
incidents, and its success rate counts promotion attempts.

The same job keeps the **test and staging spend** record. Every leg that
spends tokens and commits nothing — the integration suite's engine legs (the
promotion gate among them), the staging labeling and summary rehearsals, the
real-engine replays and the reasoning-pilot rounds — uploads one priced
`off-ledger-spend-*` artifact through the `off-ledger-spend` composite. A
sweep step lists a fortnight of those artifacts, keeps only the ones uploaded
by a run of those five workflows from this repository on `main`, `staging` or
`promote/*`, and stores each record that names that run, workflow and branch
(`fedcourts off-ledger-spend-ingest`) under `off-ledger-spend/` on the
`ops-metrics` branch; `fedcourts off-ledger-spend-report` then renders it onto
the run summary. The figure is reported apart and counted in no budget
([budget.md](budget.md), *Test and staging spend, reported separately*).

It is also the **presenter** of the published corpus-side artifacts (see *Data
validation* in [data-pipeline.md](data-pipeline.md)): the corpus-writer path
produces a correctness verdict and the live-frontier readiness snapshot where
the corpus is already pulled, and `run-ops`
renders them as the **data-health** section and the substance section's
watchlist view, escalating a failing verdict to one
long-lived issue. The readiness snapshot also carries the discovery frontier
check's verdict (*The discovery frontier check* in
[live-sources.md](live-sources.md)): the substance section prints one line per
numbering stream, and an alarm on any stream opens or refreshes the latched
**Discovery frontier behind** issue under `pipeline-health`, which closes
itself when every stream is clean and is left as it is when no verdict was
published — so the report surfaces run-health, data-health, and
substance while staying a read-only presenter that never touches the corpus.
The same job runs the tool reach check (`fedcourts tool-reach --check`, in
[cli.md](cli.md)) over the committed retrieval logs of predictor cells,
appends its tables to the run summary, and on `main` latches one more issue
under `pipeline-health`, **Tool reach: an actor stopped reaching a tool**,
while any actor's cells of the last four weeks got no answered call in a tool
family its earlier cells reached, or the engine marked at least half of an
actor's calls in a family over the last two weeks failed; the first run that finds no such pair closes it,
and a run with no verdict (too few cells in the window, or a check that did
not run) leaves it as it is. It also estimates the calendar month's web search
sidecar spend from the same logs (`fedcourts web-search-spend`), appends it to
the run summary, and on `main` opens one `pipeline-health` issue for the month
once the estimate passes its warning level; the level limits nothing, and the
issue is the maintainer's to close.

### Schedule delivery

The report's **schedule delivery** section reads every schedule-event run
GitHub created on `main` over the last eight days (one listing per workflow
that declares a cron, because the run-list API returns at most 1,000 runs for
a filtered query) and sets them against the slots each workflow's crons
promise (`ops-report --schedule-runs`, `fedcourtsai.schedule_delivery`). Per
workflow, over the last 24 hours and 7 days, it counts the slots, the
delivered and the dropped, and the median and largest lateness of the
delivered, measured from the slot to the run's creation time, so it measures
the scheduler rather than runner queueing. A run is matched to the newest slot
at or before it, so a backlog reads as dropped slots plus lateness no longer
than the gap between two slots. A workflow's crons are read as one stream of
slots, so `run-pull`'s pull and live windows, which interleave 30 to 90
minutes apart, are one stream there: a pull tick later than the next live slot
reads as that slot's delivery. A slot younger than two hours is not counted
yet. A workflow is flagged when its newest counted slot went undelivered with
no scheduled run in the last 24 hours, or when fewer than half its slots in the
last 24 hours were delivered. The listing step is best-effort and capped at six
minutes: when it fails, the section and the status page's slot counts drop,
and nothing else does. Unlike the lane state below, a dispatched or chained
run never stands in for a dropped tick here.

### The public status snapshot

The same job writes `status.json` (`ops-report --status-out`, a `PublicStatus`)
and pushes it to the `ops-metrics` branch beside the ops snapshot. The public
site reads it at its daily build and renders the status page from it as it
stands. Four sections:

- **Lanes**: one row per scheduled pipeline lane (`site_status.LANES`), judged
  against the crons that workflow file declares, so a schedule change moves the
  judgement with it. A lane is **late** when no run of it on `main` started
  since its most recent schedule tick, taken two hours before the snapshot
  because GitHub starts scheduled runs late. It is **failing** when its newest
  conclusive run failed, timed out or failed to start. A cancelled run is not
  conclusive, because the corpus writers share one concurrency group and a
  superseded queued run ends cancelled with nothing wrong. Late wins over
  failing. **No runs** means the listing the job reads (the newest 1,200 runs
  across every workflow, a few days) holds none of the lane. A dispatch counts
  as a start, so one made just before a tick with nothing after it reads late.
  Each lane also carries the day's `slots_24h`, `delivered_24h` and
  `lateness_p50_min` from the schedule-delivery section, null when that
  section's feed was not read.
- **Production**: the cell census over the trailing 7 days, 30 days and Term to
  date, the same windows as the weekly digest, without its spend.
- **Coverage**: the public ledger's size and the live watchlist's document
  readiness, from the published live-frontier snapshot.
- **Back-tests**: each landed back-test's headline table with its artifact, its
  vintage and the reading rule that travels with it.

It carries counts, dates and committed headlines only: no spend figure and no
agent-written text, because the page is public. Only a run on `main` publishes
it, and a snapshot that cannot be built is skipped with a warning rather than
failing the job, so the ops snapshot and the data-validation and AI-watchlist
escalations still land.

### The weekly performance digest

Every run renders the **weekly performance digest** and appends it to its own
Actions run summary, under the ops report. It is the maintainer's view of the
same production windows the public status page shows, with the measured spend
the page leaves out. Its first line, `<!-- weekly-digest: YYYY-Www -->`, names
the ISO week it covers.

Five blocks, in the order a reader needs them:

- **Produced this week** — cells landed by role and stage, how many events they
  covered, and the week's measured spend, all over one window and one set of
  `usage.json` records. The window's bounds are in the heading, because the
  census covers the seven days before the run rather than a calendar week.
- **Produced this month** — the same shape over the trailing window the ex-post
  spend backstop is configured with, closing with that backstop's own verdict
  and how much of its ceiling the period has consumed. The window is the
  backstop's own precisely so the census and the verdict beside it cannot
  describe different periods. An unenforced ceiling says so instead of reporting
  a fraction of a budget that does not exist.
- **Produced this term** — the same shape again over the October Term to date,
  from the 1 October that Term opened to the day the digest is generated. The
  cutoff is pinned to that instant rather than counted back in days, or a
  mid-morning render would cut the Term's own first morning out of its census.
  It closes with the forward cells scored under the process in force. That
  count is cumulative over the whole ledger, not the Term's, with a delta
  against the prior ops-metrics snapshot (a week when the dated snapshot
  exists, shorter when the job fell back to the latest one); it sits in the
  Term block because a forward cell is minted once at its event and never
  again, so the Term is the period it is worth reading beside. A frozen scope
  with nothing scored in either stratum is named as the shakedown state rather
  than shown as a bare zero.
- **Forward performance** — the scored forward record, off the committed
  `metrics/leaderboard.json` with its vintage. The rows are the ranked cert
  board's **paired** figure — every engine over the same events, which is what
  its ranks are read off — never an entry's own forward stratum, which spans
  events no other engine shares; a predictor outside the paired events is named
  as unranked. The block states the paired event count and the realized
  grant-family outcomes among them; per predictor, accuracy per event against
  the always-deny floor over the same events, the lift in points and in events
  (at a handful of realized grants one call moves it by whole points), and,
  grading-weighted, the mean Brier and the Brier skill against the
  strictly-prior segment base rate beside its grading count — the figure to
  read; and, per event, the engine's own forecast grant count (its summed
  P(granted)) beside the grants that realized on the binary target and the
  events both are over, a gap that reads as over- or under-forecasting only
  once the cohort's relisted and held petitions have resolved. One line under
  the table reads the board's `engine_mean` reference, the mean of the engines'
  probabilities, against the best engine's own per-event Brier, as a reference
  and never a ranked row. A second line reads the board's `amicus_line`
  reference, the band rate split on a cert-stage amicus brief, against the
  frozen band anchor and each engine on the line's own events, once any paired
  event carries one. Under them, the gradings the build dropped for
  suspected leakage (by predictor) or set aside from the default figures,
  counted across every stage and so not subtractable from the cert figures. It
  leads the scored
  blocks because it is the program's output; the back-tests after it are
  iteration instruments.
- **Movement since the previous board** — under the forward block, each
  predictor's pooled forward series on the committed board against the board
  it replaced, read from the checkout's own history of
  `metrics/leaderboard.json`. Only a series that gained or lost events or trips
  a flag is printed (`rescored`, `events-removed`, and from ten events
  `at-or-below-floor` and `negative-skill`), a flagged series that did not
  move as one line. These are each predictor's own record, not the paired
  figure above, with the floor beside each accuracy; an operational check,
  not a finding. Omitted where the history is unreadable or holds no earlier board.
- **Forward misses** — under the forward block, counts off the committed
  `metrics/miss-review.json` with its vintage: the forward events holding a
  miss, how many every predictor reviewed there shares, and the same per
  stage. Per event, never per predictor, and never a rate. Where the artifact
  has not landed the block says so.
- **Forecast-document grade** — after the misses, off the committed
  `metrics/forecast-document-grades.json` with its vintage: one row per
  predictor per stage with its cells graded by every judge (and those null by
  every judge, and split), and each judge's mean grade of that predictor's
  forecast documents beside the cells it is over, a dash under the minimum.
  One line per stage gives each judge's leave-one-out agreement with the rest
  of the panel. Graded, not scored, and never averaged across judges. Where
  the artifact has not landed the block says so.
- **Backtest results** — the historical replay **per court**, with each row's
  own always-deny floor beside its accuracy and the pooled row labelled as the
  mixture it is (`granted` means cert on a SCOTUS row and a motion granted on a
  court-of-appeals docket, and the pooled floor mixes a high one with near-zero
  ones, so a pooled lift can be bought entirely on a docket this pipeline never
  predicts). The SCOTUS row is printed by docket class — cert petitions,
  applications, other dockets — because one SCOTUS slice mixes the same two
  vocabularies: an application's `granted` is the relief asked, applications
  are mostly granted while cert petitions are mostly denied, and an application
  back-fill would otherwise move the floor with nothing about a predictor
  changed. The cert row is the floor over every modern cert petition, IFP
  included; the salience-gated population the cert stage predicts is the cert
  back-test's. Then the salience-gate replay with the scorer version that
  produced it named (a per-band figure means something only under the function that
  assigned the band, so an older version's numbers are history rather than a
  current reading); and the cert back-test, which says plainly that **no report
  has landed** where none has — `metrics/cert-backtest.json` is not regenerated
  by the weekly metrics refresh, because a real-engine replay spends tokens: it
  appears only once a maintainer has released a fortnight's hold or dispatched
  a run. Where one has landed, that same bullet carries what the figure cannot
  be read without: the split between engine predictors and offline reference
  baselines, the grant-family count beside the floor (the floor is the
  **denied** share and a dismissal is neither, so `1 - floor` would not give
  it), its `retrospective` stratum and the iteration-instrument caveat, the
  dispatch that chose the population and routed the backends (`engine` first,
  since predictor ids are identical under every one of them and a `stub`
  rehearsal writes entries named for real predictors, then `scope`, `limit`,
  `spread` and any `skip_engines` opt-out — or that a report without provenance
  leaves the dispatch unknown), the provisioning mix of blind, truncated and
  dated petitions, and any predictors dropped or cells lost — all in the bullet
  the number is in, because a caveat one bullet away does not travel when the
  line is quoted. A board with no entries says so and prints no floor.

**In the back-test block, every figure carries the vintage of the artifact it
came from.** None of those artifacts is refreshed on this schedule — a board is
byte-stable, and the cert back-test moves only when a maintainer dispatches one —
so a figure without its vintage would silently claim to be this week's. The
production blocks need no vintage: they are computed from the committed ledger at
render time. The vintage
is the commit that last wrote the file, and a **shallow** checkout yields none:
in a depth-1 clone the one grafted commit matches every path, so a pathspec'd
`git log` would stamp every board with today's date — the exact misreading the
vintage exists to prevent. The renderer refuses to read a shallow history and
says the vintage is unknown; the `ops` job checks out full history so the dates
are real ones.

Week-over-week deltas read the `ops-metrics` orphan-branch snapshots, which is
what makes the substance section's `(+n)` figures mean anything.

### The daily prediction-reading digest

A second job opens the **prediction-reading digest**: one predicted event with
every predictor side by side — the case/event header, each cell's probability
and claims, its `predicted_reasoning.md` and `reasoning.md` inline, its flags,
and links to the committed cell paths — on its own issue under the
non-triggering `daily-digest` label. The ops report answers whether the machine
is producing; this answers *what it said* — a reading the big-case board
(`metrics/big-cases.{json,md}`, which the site renders) also carries in summary
form, which is why the job can be **parked rather than removed**: the
repository variable `DAILY_DIGEST_PAUSED` set to `true` skips the job on every
trigger, a manual dispatch included, while the `ops` job keeps running; unset
or any value other than `true` (compared case-insensitively) runs it, so a pause is always an explicit act, and clearing
the variable resumes it on the next tick. Setting it is the maintainer's act —
an interactive session's token is refused on variable administration — at
Settings → Secrets and variables → Actions → Variables, or `gh variable set
DAILY_DIGEST_PAUSED --body true` / `gh variable delete DAILY_DIGEST_PAUSED`.
It is repository-scoped where every other variable here is environment-scoped
because a job-level `if` is evaluated before any environment resolves, and this
job binds none. Open digest issues are unaffected either way — close them as
read.

The maintainer **closes the issue once read**, so the open `daily-digest` issues
are the unread backlog and no reading-state store exists. Two HTML markers in
the body's leading lines are the whole of the state, read back by the same
substring idempotency the `agent-feedback` latch uses. The **event** marker
(`<!-- daily-digest-event: <court>/<docket>/<event> -->`) says which event a
digest featured: selection takes the newest event no prior body carries, and
rotates to the least-recently-featured one on a day nothing new landed. The
**day** marker (`<!-- daily-digest-day: <YYYY-MM-DD> -->`) is what the issue
create is idempotent on, and it has to be a separate key: guarded on the event
marker, a rotated re-read would find its own past issue and post nothing,
killing the rotation on the one path it exists for. Guarded on the day, a
re-dispatch of a day already digested is a no-op and a re-read still opens
today's issue. Both tests read only those leading lines — everything below them
is text the harness did not write, and a whole-body test would let a prediction
that quoted a marker retire an event from the queue for good. As a second,
independent control the whole body below the markers has its HTML-comment
openers defused in one pass, so a quoted marker is shown as written rather than
acting as one, and a field added to the digest later cannot miss the treatment.
The lookup reads the newest 200 digest issues, so the featured window is roughly
six months; an event that scrolls out of it re-reads as never featured, which
repeats a reading rather than skipping one.

The body is bounded by construction (one event, each document capped) and then
clamped under GitHub's issue-body limit, which is refused with a 422 rather than
truncated; a truncated document links its committed file. An empty ledger writes
no body and exits 0, and so does a run whose day was already digested — the
rendered body is written last, after the post, so what the file holds is what was
published rather than what selection happened to pick.

Everything under a `##` heading in the body is agent-authored and untrusted: the
predictors' own prose, verbatim. It is presented, not vouched for, and it can
spell markdown of its own — including headings that look like the digest's.

Unless parked, the job runs on every trigger the workflow has, a manual
dispatch included: the day marker, not a schedule filter, is what makes it once
a day. That is deliberate — a `schedule` filter is fail-open on any cron it does
not name, and a dispatch after a failed or missed run makes up the day without
posting twice.

Selection, rendering, and the once-a-day issue create are all
`fedcourts daily-digest`, so the workflow step is a thin wrapper with no `gh` of
its own and the bounded retry is the tested Python seam's
(`fedcourtsai.agent_feedback`). The job is separate from the `ops` job
because permissions are per-job and its needs are narrower: `contents: read`
plus `issues: write`, the ambient `GITHUB_TOKEN`, no corpus credential, no model
call, no branch write.

## `run-analytics` — corpus analysis & derived metrics

`run-analytics` is the **corpus analysis & derived metrics** surface, also outside
the cascade: every task that reads the corpus and answers a question or refreshes a
derived artifact is a mode here (dispatch `mode` input, or one of its
schedules, each gated
on which cron fired rather than on the event class),
each as its own least-privilege job holding only the credentials its mode needs.

Every environment-binding job resolves its environment from the dispatching
branch — the branch-resolving tail of `integration-test`'s expression, with
no override input: a `main`-ref dispatch — and the schedules, which
run only there — bind `prod`, while
`gh workflow run run-analytics.yml --ref staging -f mode=<mode>` binds the
`staging` environment and reads the staging corpus pair (each corpus job
forwards the out-of-band index pointer off `main`, since the committed
pointer names the production blob; any other ref resolves its own name,
which names no configured environment and binds nothing — fail-closed). The
four publishing jobs' App-token mint, git-identity and PR steps are
fenced to `main`-branch runs, so a staging dispatch is a **rehearsal**: it
runs a mode as far as the staging pair's contents support — the labeling
mode's extract enforces its reference-coverage floor against that corpus, so
a slice not carrying the reference texts stops there, itself a rehearsal
observation — and publishes nothing, stating the fence in its step summary.
A new mode's, or a changed mode's, first run belongs on a staging ref. Each
mode's concurrency group carries the ref, so a rehearsal never cancels or
queues behind the production run of the same mode. The modes:

- **`corpus-stats`** (dispatch) assumes the read-only S3 role, pulls the
  corpus (`fedcourts corpus-pull`), and runs `fedcourts stats` to aggregate disposition base-rates (overall,
  filtered to one SCOTUS Term via the `term` input, or grouped by court / topic /
  judge / SCOTUS Term / disposition / originating circuit / decade era, with a
  cert-stage cut restricted to modern discretionary-cert dockets). Read-only: results go
  to the Actions step summary and run log, nothing else.
- **`text-coverage`** (dispatch) assumes the same read-only role and pull, then
  runs `fedcourts corpus-info --text-coverage` — where the document text
  actually lives and for which cases it is missing, the enumeration whose
  store-side half only this job can produce (the content store is wired here
  and not on a dev checkout; the report's own `text source:` line names which
  side served it). The full report — the three untruncated case-id ledgers
  included, since a repair is a per-case question and a count names no case —
  is uploaded as a run artifact on the **one-day** retention every analytics
  run artifact rides — this repository is public, so one is downloadable by any
  logged-in user for as long as it exists, and the compilation-extent inventory
  in [security.md](security.md) bounds each the same way; the step summary
  carries only the part above the ledgers. It carries by far the largest budget
  of the read-only modes (a store round trip per live-slice case), and what
  bounds it is the read-only role's credential session rather than the wall
  clock: `role-duration-seconds: 8100`, a 110-minute step cap inside a
  125-minute job, so a walk too long for its credentials fails legibly inside
  them instead of dying on an expired token. Raising the ceiling further is
  that composite input again, within the role's IAM maximum session duration.
  It holds its own never-cancelled concurrency group so a sibling dispatch
  cannot take the artifact with it.
- **`order-scan`** (dispatch) runs `fedcourts order-scan`: a bounded RECAP
  search for district orders against federal executive action, the candidate
  generation the adverse-order pool is hand-coded from
  (`config/order-scan.yaml` holds the queries, the entry-date windows, one per
  administration, the run's request cap and the gold set its recall is
  measured against). It is the one analysis mode that reads CourtListener
  rather than the corpus, so it holds the CourtListener token, scoped to its
  scan step, and no cloud role. The token's rate limits are the account's,
  shared with `run-pull`, and each process's governor counts only its own
  requests, so the config's cap (150) is sized to fit beside a pull window and
  a live window's enrichment step inside the hourly ceiling; the step runs the
  governor with that cap as its hourly limit, so retries count against it too,
  and at 8 requests a minute, because CourtListener throttles its search
  endpoint below the tier's per-minute rate. Dispatch it in the quiet odd hours
  `run-pull`'s enrich job names. A scan is larger than one run's cap, so each
  run resumes the last: the job holds `actions: read` to fetch the newest
  unexpired `order-scan` artifact a dispatch of this workflow on the same ref
  uploaded, and hands it to `--resume`. That artifact's one-day retention makes
  a day the longest gap between a scan's runs; a longer gap starts a fresh
  scan, as does a change to the config's queries, windows or page cap. A report
  that cannot be fetched or read is not resumed either: the run starts fresh,
  with a warning. `--plan`
  prints how many runs the committed config takes at most. The report
  (court-record identifiers and order readings; no caption, entry text or
  nature of suit) is uploaded on the same one-day retention as text-coverage's,
  failed runs included, and the step summary carries the scan's progress, the
  per-search counts, the spend and the gold recall. The run fails when the credential is refused
  or every search fails, so neither reads as an empty result. Its own
  never-cancelled, ref-suffixed concurrency group keeps two scans of one ref
  from overlapping but not from sharing an hour (a second dispatch starts when
  the first ends), and nothing keeps a staging scan off a production one,
  though both spend the same account: space dispatches an hour apart. The
  staging environment holds no CourtListener token today, so a staging
  dispatch stops at the scan's no-token refusal; the first scan that reads
  upstream is a production one.
- **`ai-candidates`** (weekly, Friday 21:11 UTC, or dispatch) runs the AI-case
  candidate check: `fedcourts ai-candidates-issue` finds or opens the
  long-lived `ai-candidates` issue and reads which dockets earlier runs raised
  there; `fedcourts ai-candidates` runs the saved searches in
  `config/ai-candidates.yaml` over the last three weeks' federal filings, drops
  the watchlist's dockets and the raised ones, and writes a comment for the
  rest, which `post-issue-comment` posts on the issue. A quiet week posts
  nothing, and a docket is raised once. The maintainer reads each candidate
  against the rule in `config/ai-watchlist.yaml` and adds a case by a PR, or
  leaves it; nothing in the job changes the watchlist. It reads
  CourtListener's search index only, within the `ai-candidates` lane share (40
  requests, about a dozen in a typical week), at the search endpoint's 8 a
  minute with the cap as the governor's hourly limit, as `order-scan` does;
  the slot is a quiet odd hour clear of the pull windows. The CourtListener
  token rides the search step alone, and the ambient token, with job-scoped
  `issues: write`, the steps that read the raised set and post; the raised set
  trusts only comments that token wrote. Only a run on the `main` branch ref
  reads the raised set and posts: a staging dispatch searches against an empty
  raised set and puts the comment it would post in the step summary, so a
  rehearsal never marks a docket raised (and, with no CourtListener token on
  `staging` today, stops at the no-token refusal). The run fails when the
  credential is refused, the run stopped before its first request, or every
  search failed; the step summary carries the per-search counts and the
  spend.
- **`appeal-sample`** (dispatch) runs `fedcourts appeal-sample` for the court
  of appeals the `court` input names (`ca2`, `ca3`, `ca9` or `cadc`): the
  measurement of the appeal stage's disposition reader on a draw of civil
  appeals ([appeal-stage.md](appeal-stage.md), *Measuring the reader*). One
  court a run, and the four runs together are the measurement. Like
  `order-scan` it reads CourtListener and not the corpus, holds the
  CourtListener token on its one sample step and no cloud role, and runs the
  governor with its lane's share (150) as the hourly limit, at 10 requests a
  minute. It is one of the dispatched lanes that share a day's slot, so run
  one court a day, in the quiet odd hours `run-pull`'s enrich job names. It
  writes nothing and uploads no artifact: the report (court-record
  identifiers, counts and the reader's reason strings) goes on the run's
  summary page and in the sample step's log. A staging dispatch runs the
  same read against the same account where the staging environment holds a
  token, and refuses before any request where it does not.
- **`ai-follow-ons`** (weekly, Tuesday 21:21 UTC, or dispatch) runs the
  follow-on check: `fedcourts ai-candidates-issue` reads the same raised set,
  and `fedcourts ai-follow-ons` searches the courts of appeals and the JPML
  for dockets filed in the last 45 days that carry a listed district docket's
  number, reads each new circuit hit once for its originating case, drops the
  watchlist's dockets and the raised ones, and writes a comment for the rest,
  which `post-issue-comment` posts on the `ai-candidates` issue. Each row
  names the listed case it is related to; the maintainer adds it as a
  `related` row by a PR, or leaves it. A quiet week posts nothing, and a
  docket is raised once across both checks. It spends the `ai-candidates`
  lane share (40 requests; one a listed district docket and one a new circuit
  hit), which reserves one run a day, so its cron is three days from the
  candidate check's and a dispatch belongs on a day that check does not run.
  Credentials, the `main`-only posting fence and the rehearsal behaviour
  match the candidate job's. The run fails when the credential is refused, the run
  stopped before any search answered, or no search answered. The searches
  take at most 35 of the 40 requests, so the reads of new circuit hits keep
  five; the search order advances that many dockets each calendar week, so
  a list longer than one run's share is searched across weeks rather than
  losing one tail to every run. The command starts no request after six and
  a half minutes of wall clock; a request started just inside that can still
  take a pacing wait and a full retry cycle, about three minutes, which the
  search step's ten-minute cap leaves. Searches a run did not reach are
  deferred to a later week's run, and hits it did not read are counted unread
  in the step summary; both are still inside the 45-day window then.
- **`order-reconcile`** (daily, 15:33 UTC, or dispatch) reconciles the corpus
  with the Court's order lists. Its first job runs `fedcourts order-reconcile`
  over today and the 14 days before it: every docket an order list, a
  miscellaneous order or an opinion relating to orders names must have a
  corpus row, the row must record the disposition and date the list states,
  and a selected or predicted event of that stage must have its outcome
  record. It alarms on a listed docket with no row 48 hours after its list, a
  mismatch 12 hours on, an outcome record missing three days on, and a
  document the reader could not read whole; entries it took no disposition
  from and applications first stored after their order's day are counted and
  never alarm. The job's summary carries the verdict and one line per order
  document (entries read, matched, mismatched, with no row, unparsed). That
  job holds the read-only role and no issue write, fetches and parses the
  Court's PDFs under it, and leaves its report as a one-day artifact (every
  count, and only the entries that need a look); the command's exit 3 (an
  alarm) is not a failed job, and any other failure uploads nothing. A second
  job, with the ambient token's `issues: write` and no environment, role or
  corpus, runs `fedcourts order-reconcile-alarm` on that artifact: an alarm
  opens the issue "Order-list reconciliation failing" under the
  `order-reconcile` label or rewrites its body in place, naming each alarm by
  list date and docket number, and a clean report closes it. A reconciliation
  that could not run leaves the issue as it stood. A finding leaves the
  report when its list leaves the window, so an alarm nobody acted on clears,
  and its issue closes, once the list is more than 14 days old. Only a run on
  the `main` branch ref writes the issue; a staging dispatch reads the staging
  corpus pair and reports in the step summary. The readout is monitoring and
  enters no board, base rate or release figure.
- **`coverage-verdict`** (daily, 16:09 UTC, or dispatch) reads every
  forecast-coverage check as one verdict. Its first job runs `fedcourts
  coverage-verdict`: the missed-forecast monitor over 35 days, the grants and
  application rulings of the last 14 days that had no forecast, and the
  federal-label cross-check on pending petitions, read with `--sg-list`
  against the Solicitor General's posted cert petitions, together with the
  cells the predict attempt cap has given up on while their event is open
  (*The missed-forecast guards*, below, says what each alarms on). The job's summary carries the
  verdict. That job holds the read-only role and no issue write and leaves the
  verdict and its issue body as a one-day artifact; the command's exit 3 (an
  alarm) is not a failed job, and any other failure uploads nothing. A second
  job, with the ambient token's `issues: write` and no environment, role or
  corpus, runs `fedcourts coverage-verdict-alarm` on that artifact: an alarm
  opens the issue "Forecast coverage failing" under the `forecast-coverage`
  label or rewrites its body in place, and a clean verdict closes it. A
  verdict that was never reached leaves the issue as it stood. A missed
  forecast cannot be repaired once its event has resolved, so it stays in the
  verdict until it is 35 days old and, unread, holds the issue open that
  long. Once the maintainer has read one, an entry in
  `config/coverage-acknowledged.yaml` naming the event, the predictors it was
  missing, the day it was read and the reason moves it under the body's "Acknowledged" heading,
  where it is still named and counted and raises no alarm; an event later
  missing a predictor its entry does not list alarms again. A
  body rewrite notifies no one, so a refresh that brings an alarm the issue
  did not already name also comments, naming the new ones. The body lists at
  most 150 alarms by name and counts the rest. Only a run on the
  `main` branch ref writes the issue; a staging dispatch reads the staging
  corpus pair and the staging ledger and reports in the step summary. The
  verdict is monitoring and enters no board, base rate or release figure.
- **`merits-coverage`** (weekly, Wednesday 09:22 UTC, or dispatch) checks that
  every case the Court has set for argument is in the merits stream. Its
  first job runs `fedcourts merits-coverage-check`: the coverage census for
  the Term and the one before it, set against the Court's Granted & Noted
  list for the Term (and the next Term's, where the Court has opened it),
  which the pipeline did not produce. A listed docket alarms when, 7 days
  after its grant, it has no corpus row, no grant opening a merits proceeding
  or no merits event (an entry printing no readable grant date is
  treated as past that period); when the census reads it `no_event` or
  `not_forecastable`; when its argument is within 14 days with no forecast;
  when it was argued 7 or more days ago with no forecast at the argued moment;
  and when it was decided with no forecast dated before the decision. The
  grace period after a grant covers the census holes too. A case on two
  Terms' lists (held over for reargument) is read once, from the later one. A
  consolidated set meets the argument and decision checks through any of its
  dockets. A finding on a case decided more than 28 days ago can no longer be
  repaired and is carried as a standing miss, reported and not alarmed; the
  exception is a decision the list prints and the corpus row still lacks 7
  days on, a corpus fault that alarms until the row carries it.
  Original-jurisdiction cases and applications set for argument are listed
  apart. A census grant without a prediction that no list read names is held
  to the same census and decision rules, since the census also covers the
  grants of the Term before. That job holds the read-only role and no issue write, and leaves the
  check and its report as a one-day artifact; the command's exit 3 (an alarm)
  is not a failed job, and any other failure uploads nothing. A second job,
  with the ambient token's `issues: write` and no environment, role or corpus,
  runs `fedcourts merits-coverage-alarm` on that artifact: an alarm opens the
  issue "Merits coverage failing" under the `merits-coverage` label or
  rewrites its body in place, and a clean check closes it. A check that could
  not run leaves the issue as it stood. Only a run on the `main` branch ref
  writes the issue; a staging dispatch reads the staging corpus pair and
  reports in the step summary. The readout is monitoring: every figure in it
  is selected on what has already happened to a case, so none enters a board,
  a base rate or a release figure.
- **`decision-below`** (dispatch) runs `fedcourts enrich-decision-below
  --max-cases 25`, the decision-below fill's dry run: for the next 25 cases of
  its rotation, whether CourtListener holds the lower court's docket and the
  opinion on the judgment date or a later one, what its entries say about rehearing en banc,
  and which `decision-below` and `lower-court-docket` rows an applied window
  would store. It is the bounded reading a maintainer takes before a writer
  step applies the fill, and its match count is the rate on the petitions the
  pipeline forecasts. It writes nothing. It reads the corpus (a full pull, for
  the rotation, then each case's newest snapshot from the content store) and
  CourtListener, so it holds the read-only role and the CourtListener token,
  the token on its dry-run step alone, and buys nothing (no RECAP Fetch). About four requests a case, sixteen at worst:
  the step runs the governor at 10 a minute with order-scan's 150 as its hourly
  limit, the cap that fits beside a pull window and a live window's enrichment,
  so a walk that would pass it stops with the rest reported deferred, and the
  walk is sized to fit it. A refused credential fails the run. Dispatch it in
  the quiet odd hours `run-pull`'s enrich job names. The counts, per status and
  per stored kind, go on the step summary; the report (court-record
  identifiers, captions, panels and docket entry numbers and dates, no opinion
  text) is uploaded on the same one-day retention as text-coverage's. Its own
  never-cancelled, ref-suffixed concurrency group keeps two runs of one ref
  from overlapping. As with `order-scan`, a staging dispatch stops at the
  no-token refusal, after pulling the staging pair.
- **`alignment-fit`** (dispatch) freezes the current October Term's
  score-baseline fit (`fedcourts alignment-fit`, *The frozen fits* in
  [merits-alignment-baseline.md](merits-alignment-baseline.md)) and lands it
  in `data/merits-alignment/alignment-fits.json` as a reviewed PR on the fixed
  branch `merits-alignment/fits`, never auto-merged. The `alignment-fit` job
  pulls the corpus with the read-only role and holds no write credential; the
  `alignment-fit-publish` job, with the App token and no corpus role, refuses
  a file that does more than add that one Term (`fedcourts
  assert-alignment-fits`). The fit is stamped with the day the job runs, and
  the board reads a decision under it only when the decision is dated after
  that day, so it is dispatched once a Term, after 1 October and before the
  Term's first merits decision, and its PR merged before that decision; a
  dispatch before 1 October reads the Term still under way, which is already
  fitted. A Term already fitted publishes nothing, and while its fit PR is
  open a second dispatch is refused rather than replacing the fit the
  maintainer is reading. A staging dispatch fits against the staging pair and
  stops at the publish fence.
- **`metrics-refresh`** (weekly schedule, or dispatch) keeps the committed metrics
  artifacts from drifting stale: `metrics/claim-scores.json`,
  `metrics/miss-review.json` and `metrics/forecast-document-grades.json` (input: the `data/` evaluations ledger), `metrics/leaderboard.json` (the same ledger plus the
  committed `metrics/statpack.json`, which its realized-Term skill column is
  scored against — so it regenerates *after* the pack),
  `metrics/big-cases.{json,md}` (the same ledger again — the daily `big-cases`
  job below owns it, and the weekly tick regenerates it too so one refresh is a
  self-consistent tree state),
  and `metrics/backtest.json` / `metrics/statpack.{json,md}` /
  `metrics/amicus-line.json` (the amicus-adjusted reference line's fit, written
  by the statpack command from the same corpus read) /
  `metrics/merits-cuts.json` (the merits reference lines' fit, written the
  same way) /
  `metrics/docket.{json,md}` (the docket pack, regenerated after the statpack it
  reads, with the committed topic labels) / `data/scope/scope.json`
  (input: the corpus) are deterministic stage commands that otherwise change
  only when someone reruns them locally. It reruns those tested
  `fedcourts` commands and — only when an artifact actually changed (they are
  byte-stable, so a no-op refresh diffs empty) — opens a PR rendered by the
  tested `metrics-refresh-plan` command, never a direct commit to `main`, and
  merges it itself once its required checks pass (`scripts/merge-when-green.sh`,
  as `big-cases` below does). The required `paths` check holds that PR to the
  artifacts listed here, written (`assert-refresh-paths`); `gate` re-runs the
  regenerating commands' tests. It mints the dev App token to do so;
  `big-cases`, `public-updates` and `qp-topic-publish` below are the only
  other jobs here that do. The branch is fixed
  (`metrics/refresh`) and force-pushed, so an unmerged refresh PR is updated in
  place by the next tick rather than stacking. It gates on the weekly cron by
  name (`github.event.schedule`), not on the event class, because a `schedule`
  gate is fail-open on every other cron the workflow declares. Because the daily
  board lane rewrites the same two files, a refresh PR left open across a day the
  ledger moved goes **un-mergeable** on them — GitHub refuses the conflict rather
  than taking the older copy; a `mode=metrics-refresh` dispatch re-cuts the branch
  from the current `main` and clears it without waiting a week.
- **`big-cases`** (daily schedule 04:36 UTC, or dispatch) regenerates the
  case-centric big-case board — `metrics/big-cases.{json,md}`, one row per
  predicted case with each predictor's current `big_case_score` and the mean
  across the predictors that gave one — and lands any change as a PR to `main`
  on the fixed, force-pushed `metrics/big-cases` branch. It reads `data/` only,
  like `tool-usage`: no corpus, no cloud role, no `id-token`, so it waits on no
  pull window, which is what lets it run daily. Daily rather than weekly because
  a public site renders this board off `main`, and a weekly cadence publishes a
  stale one six days in seven. What each figure may and may not be read as is
  [metrics/README.md](../metrics/README.md)'s section for the board; the short
  version is that a stakes read is neither scored nor ranked.
  It is one of the **PR lanes here that merge unattended** (with
  `contest-forecast` and `public-updates` below), and the argument is about the
  artifact rather than the cadence. The board is a byte-stable pure function of
  the committed ledger and the committed schedule (whose rows carry no build
  day, so it moves only when a case's date does), so a day that changed
  nothing opens nothing; a day that
  changed something re-rolls committed cells by a tested command that the PR's
  own required checks rerun; and the diff is bounded to the board's two files by
  the required `paths` check, which runs the tested `assert-board-paths` jail on
  this branch exactly as it runs the data jail on a run branch. There is no
  judgement in such a diff for a reviewer to exercise, while a queue of unread
  daily PRs is how a published surface goes stale. The gate still decides: the
  dev App bypasses no required check — only `main`'s approval requirement — so
  the job's own merge (`scripts/merge-when-green.sh`, pinned to the commit it
  pushed) waits on the same required checks a reviewed PR faces. GitHub's
  auto-merge would not do: it never exercises a bypass, so an armed bot PR
  waits for an approval. (That the job's own call does exercise it is
  unverified until its first production run; its summary says which.) The job arms it anyway, so where its own merge gives
  up the PR stays open and lands on the maintainer's approval.
- **`contest-forecast`** (schedule 05:24 and 20:24 UTC, or dispatch) rebuilds
  the contest forecast, `data/contest/<contest>/contest-forecast.json`
  ([contest.md](contest.md)), and lands any change as a PR to `main` on the
  fixed, force-pushed `contest/forecast` branch, whose body is the refresh
  note: the numbers that moved, the committed numbers not yet entered by hand,
  and participation against the contest's eligibility floor. The same note
  goes to the run summary on every run. It runs as two jobs.
  `contest-reconcile` binds the Claude-only environment and makes the
  readings that are owed (`fedcourts contest-reconcile`): one tool-less model
  call per predictor's forecast behind an approximately matched question,
  behind no hold and bounded by a per-run cap and time budget, written to
  `data/contest/<contest>/contest-reconciliations.json` and handed off as a
  run artifact. `contest-forecast` reads `config/` and `data/` only, like
  `big-cases`, holds that file to the jail, the schema and the secret scan
  again, and builds the numbers; it runs whenever the reconcile job did,
  failed or not, on the committed readings where nothing was handed off. The
  PR merges unattended: the forecast is a byte-stable function of the
  committed ledger, the reviewed mapping and the reconciliations, each
  reconciliation is two probabilities and a short rationale the harness wrote
  only after checking it keeps Yes likelier on the reviewed side, and the diff is
  bounded by the `paths` check's `assert-contest-paths` jail to the two
  contest files and nothing else. The evening slot follows the day's predict rounds, so a
  new forecast of a contest case reaches the committed number the same day.
  Entry on the contest site is by hand and nothing here reaches it.
- **`public-updates`** (weekly schedule Mon 12:59 UTC, or dispatch) adds each
  missing week's forecasts update to the site's running history,
  `metrics/updates/<YYYY-Www>.md`, with `fedcourts archive-public-updates`, and
  lands it as a PR to `main` on the fixed, force-pushed `metrics/public-updates`
  branch. Each file is the full `public-update` render, with its title as a
  heading; the forecasts email draft carries the same render trimmed to the ten biggest
  cases per section, linking this page for the rest. `post-public-update`
  drafts at 12:57, so the page and the draft read the same `main` unless a
  commit lands between the two runs, and the draft's link resolves once this
  PR has merged and the site has rebuilt. The
  history starts at the first week the list was sent and is write-once once
  merged: a week on `main` is never re-rendered, not even for a later void or
  set-aside (a correction is a reviewed PR), while a week whose PR has not
  merged is rendered again by the next run. A week with nothing to show gets no
  file and is looked at again each run, so a missed week, or one that later
  gains a dated entry, is written when a run first finds it non-empty, rendered
  from the ledger as it then stands. It reads `data/` only, like `big-cases`, and does not bind
  `website`. It merges unattended on the board's argument, with a narrower
  bound: the required `paths` check runs the tested `assert-update-paths` jail
  on this branch, which admits added week files under `metrics/updates/` and
  nothing else, no modify and no delete. A draft the maintainer edits before
  sending, or never sends, is still archived as rendered.
- **`tool-usage`** (dispatch) rolls every committed `retrieval_log.json` into an
  **offered-vs-called** report: which configured MCP tools were never called,
  which are used by some engines and not others, and call counts per tool /
  engine / actor. The same walk adds per-engine result observability (whether an
  engine's transcript captures the answer side at all), how often the upstream
  quota turned a manifest-tool call away (denominated on the calls whose result
  condition was legible, so a capture-blind engine reads as unobserved rather
  than as throttle-free, and cut per engine only descriptively — one quota is
  consumed run-wide), cuts by mode / role /
  actor, calls beside each cell's estimated cost, and call volume against the
  evaluators' Brier scores — that last one scoped to blessed processes like any
  grade-bearing surface, and a denominator table with an under-powered verdict
  until a population clears the cell floor its module pre-declares. The dispatch
  takes the default scope, so while no committed cell is inside the freeze the
  usefulness section renders as empty and says so; the diagnostic read over every
  process version is `fedcourts tool-usage --all-versions`, run locally. It reads
  `data/` only — no corpus, no network — so it binds no
  environment and assumes no role, and the same `fedcourts tool-usage` runs
  locally and in the gate. Results go to the step summary; it commits nothing.
- **`qp-topic-label`** (dispatch, or the weekly Saturday cron) runs the `qp-topic-v0` topic labeler over the
  scoped extract of questions-presented texts (`fedcourts qp-corpus`, whose
  population, row ceiling, and batching rule are in [qp-topic.md](qp-topic.md))
  and lands the
  measured per-case labels file
  (`data/qp-topics/qp-topics.json`) as a PR to `main` on the fixed, force-pushed
  branch `qp-topics/refresh`, which the publish job merges once its required
  checks pass. The required `paths` check holds the PR to the frame's labels
  file, written, and added spend records (`assert-label-paths`); the batch got
  there only past the measure step's publication gate and the publish job's
  accrual guard. A run that publishes nothing lands its spend record the same
  way. A branch that carries an open PR's labels or spend records
  forward is left for the maintainer, since that fixed branch takes any write
  holder's push. The side coder's codes PR (`merits-alignment/side-codes`) is the one
  labeling PR left for the maintainer: the codes have no reference gate, so
  reading the coder's notes is the check; its spend-record-only PRs merge
  unattended. The frame outruns
  one run, so each run labels a batch derived from committed state and the
  artifact **accrues**: the weekly cron works the frame down a batch at a time,
  and a dispatch adds one — dispatch it **from the ref carrying the newest
  artifact** — the extract job reads the
  committed labels file from the dispatch ref while the PR is cut from
  `origin/main`, so a dispatch on a stale ref re-derives a stale batch (the PR
  step refuses to push one whose ledger is not an extension of main's). Two
  states stop the run in the extract job, before any model spend: a frame with
  nothing left to label outside the reference set, and one holding too little of
  the reference set to clear the publication gate's coverage floor. On the
  schedule the first is a clean **stand-down** (`qp-corpus --converged-ok`: no
  extract, exit 0, every later job skipped); a dispatch keeps it as a refusal.
  A first job, `qp-topic-resolve`, reads the mode, frame, labels file and model
  off the dispatch or the cron that fired, so a scheduled run takes the
  dispatch defaults. **Every round waits on the `review` hold** before the
  labeler spends: the extract job prices the batch (`fedcourts qp-label-plan`,
  its rows at the model's per-row planning rate) and on `main` decides with
  `hold-decision --seam label` (*Auto-release*, below); `qp-topic-approval`
  binds `review` or `review-auto` accordingly, and `qp-topic-rejected` reports a
  declined round. Each labeling attempt that leaves an engine execution file
  writes a **spend record** (`fedcourts qp-topic-spend`, from the scanner's
  isolated environment) with its outcome and gate figures, which the publish
  job lands as `data/qp-topics/spend/<run_id>-<run_attempt>.json`: beside the
  labels file on a published run, alone on the same fixed branch in a PR titled
  as a spend record on a refused, short or replicate one — onto the open labels PR where
  there is one; either PR must be merged, not closed, or its records leave the
  measured total. Nothing retries a refused batch, and a scheduled run stands
  down while the frame's open labels PR holds an unmerged published batch
  ([qp-topic.md](qp-topic.md)). The three label jobs queue in per-frame
  concurrency groups, so one frame's run never displaces another's.
  The labeling modes are the only ones that run an agent, and therefore the only ones **split
  across jobs**.
  The PR is opened by a later job, `qp-topic-publish`, which runs no agent and
  takes only the measured labels file, the measured block and the spend record,
  as a one-day artifact: the dev App token that opens the PR also carries the App's bypass
  of `main`'s approval rule, and a process the labeler left behind could read
  any later step's environment in its own job. The first split is
  there because `corpus-readonly` exports the assumed role's credentials job-wide:
  `qp-topic-extract` holds the read-only S3 role and writes the extract
  (`fedcourts qp-corpus`, under `$RUNNER_TEMP` — the command refuses an `--out`
  inside the checkout) to a one-day Actions artifact; `qp-topic-label` assumes
  no role at all, downloads that artifact, and runs the labeler with no cloud
  credential in its environment and no MCP config (on every frame the extract
  is the agent's entire evidentiary input). On every frame four things cross
  the split: that artifact, and three job outputs, two integers and the
  extract's digest (which the side-coding frame below checks before it
  stamps); the side-coding frame's modes sidecar crosses besides. The
  size of the QP-bearing frame the extract cut the batch from goes to the
  post-label measure step's `qp-topics --frame-rows`, so the labels artifact
  records each batch's frame ([qp-topic.md](qp-topic.md)). The size of the batch
  itself is the denominator of the publication gate — the job measures and opens
  its PR when the label lines the run left behind equal it — and it comes from
  the extract job rather than being counted on the labeling runner, because the
  extract file lands in the one directory the agent holds a Write grant over.
  The `.batch.json` sidecar both are read from stays on the extract runner: the
  values are population counts, the file is the shape of the draw. Its tools are Write, Edit and free reads; the
  shell, the delegation tools and the web tools are denied by name in the
  invocation, because a grant list
  pre-approves without withholding anything. The labeling run is a single
  headless session, so a delegated subagent would die with it leaving the
  batch part-labeled and the run refused short of the ceiling; labels
  have to come from the agent reading each text rather than from a command
  it runs; and a fetch is either redundant with the extract or later than the
  petition, and the later kind has to stay out of a label for the label to be
  replay-safe. Its
  turn-by-turn transcript is scanned and published as a second one-day
  artifact, `qp-label-transcript` — the thing to open when a run reports
  success but writes no labels — and the rows it did write are scanned and
  published as a third, `qp-labels`, beside a job-summary line stating their
  count. That artifact and that line are what a step killed at its cap leaves,
  since the action writes its execution log at exit and there is then no
  transcript to read (disclosure argued in [qp-topic.md](qp-topic.md)). The
  partial file is captured for reading, never for publication: a labels file
  short of the batch is refused out loud, so a wasted run is red, and the
  measure step and the review PR run on the complete count alone — never on
  the action's own verdict, which it can issue after the last row is written —
  though its spend record still lands. It applies the same
  structural prohibition the cell workflows do — `data/qp-topics/` is moved out
  of the tree for the duration of the agent step, since reading the reference
  set would not improve the labels, only destroy the measurement, and the rest
  of `data/` and `metrics/` go with it, since no frame reads the committed
  record and for the side coder it holds outcomes — and restores both from the
  commit afterwards, then asserts the tree is otherwise untouched (the gate
  constants live in the checkout too). After the agent, the
  tested `fedcourts qp-topics` measures the labels against the hand reference
  set and enforces the agreement/coverage gate — below it, nothing is written,
  the measured block still reaches the step summary, the gate figures go into
  the run's spend record, and the job fails. The `label_model` dispatch input
  picks the labeler's model, and a scheduled run takes its default,
  `claude-opus-5-5`, measured at $10.01 for a ceiling-sized batch;
  `claude-fable-5` stays offered.
  See [qp-topic.md](qp-topic.md).
- **`qp-topic-label-applications`** (dispatch, or the weekly Sunday cron) is
  the same jobs over the
  emergency-application frame under `qp-topic-v1`: the extract is `qp-corpus
  --frame applications`, the measurement is against the application reference
  block, and the PR lands `data/qp-topics/qp-topics-applications.json` on its
  own fixed branch, `qp-topics/applications-refresh`. The jobs read the frame
  and the labels file's name off `qp-topic-resolve`'s outputs, so every fence
  above holds unchanged; its spend records share `data/qp-topics/spend/`, each
  naming its frame. A mode value rather than a dispatch input,
  because the inputs are near GitHub's cap. Its first run belongs on a
  `staging` ref, where the publish job is fenced as for the petition mode.
- **`qp-topic-label-petition-dockets`** (dispatch only) is the same jobs over
  the docket-only petition frame under `qp-topic-v2`: the extract is
  `qp-corpus --frame petition-dockets`, the listed petitions with no stored
  questions presented, cut newest Term first; the measurement is against the
  docket-only petition reference block; and the PR lands
  `data/qp-topics/qp-topics-petition-dockets.json` on its own fixed branch,
  `qp-topics/petition-dockets-refresh`. Its first run belongs on a `staging`
  ref, where the publish job is fenced as for the petition mode.
- **`qp-topic-replicate`** and **`qp-topic-replicate-applications`**
  (dispatch only) are one reference-only replicate of the petition or
  application labeler ([qp-topic.md](qp-topic.md), *Replicates: how far one
  labeler moves between runs*): the same
  jobs, hold and spend ledger, with `qp-topic-resolve`'s `replicate` output
  set. The extract cuts the frame's reference rows alone (`qp-corpus
  --reference-only`), the measure step records the run with `qp-topics
  --replicate-out` and writes no labels file, and the publish job lands the
  run's spend record alone (outcome `replicate`) on the frame's fixed branch,
  where it must be merged like any spend-record PR. Each dispatch is one
  replicate, priced at the in-frame reference rows, and is held like any label
  round, so while the frame's last gated run stands refused a replicate waits
  for a maintainer too. Dispatch replicates **one at a time**: the extract,
  label and publish jobs each take a per-frame concurrency group, which keeps
  one pending run, so a third dispatch while one runs and one waits cancels the
  waiting one. `fedcourts qp-topic-replicates` pools them. A replicate neither
  clears nor sets the hold's refusal.
- **`alignment-side-code`** (dispatch, or the weekly Thursday cron) is the
  same jobs over a third frame, `alignment-sides`: the merits side coder of
  [merits-alignment-baseline.md](merits-alignment-baseline.md). The extract is
  `fedcourts alignment-side-extract` (every uncoded merits grant's grant-time
  text, at most 400 rows, earliest grants first), the agent reads
  `.github/prompts/alignment-side-code.md`, which `qp-topic-resolve` names
  beside the frame, and the artifact is
  `data/merits-alignment/alignment-side-codes.json`, landed on its own fixed
  branch, `merits-alignment/side-codes`, which `main-base` admits. Three things
  differ from a topic frame. There is **no reference gate**: where the measure
  step would run, `fedcourts alignment-side-codes` stamps a complete code file
  into the append-only artifact (it refuses a code for a case already coded),
  and its spend record is `published` or `incomplete`, never `refused`. Each
  row's **mode** (replay or forward) is cut beside the extract into a sidecar
  that crosses as its own one-day artifact, `alignment-modes`, which the coding
  job downloads only after its agent step and outside the agent's granted
  directory, so the coder cannot read which of its cases are decided. The
  coding job's stamp is the publication gate and a preview only: it runs
  beside the agent, so `qp-topic-publish` stamps the codes again from the
  coder's lines, the modes sidecar and the extract (checked against the digest
  the extract job recorded, since the agent could write the coding job's
  copy), on a runner no agent held, and publishes that file and its counts. And
  the round is priced at the side coder's own provisional per-row rate
  (`planning_rates.SIDE_CODE_RATES_USD_PER_ROW`), three times the topic
  labeler's for the same model until a measured run re-anchors it. The publish
  job's push guard holds the codes file to containment (every code `main`
  holds, byte-identical, and more of them); spend records share
  `data/qp-topics/spend/`, naming their frame, so the hold, the pending-batch
  stand-down and the measured spend read them unchanged. A week with no new
  grant stands down at the extract, on either trigger.

## `summarize` — plain-language case summaries

`summarize` writes the committed plain-language account of each predicted case
(`data/cases/<court>/<docket>/summaries/<day>.md`) the site shows beside the
forecasts. It is level-triggered like the other lanes: `fedcourts
summarize-plan` derives the owed cases from committed state — a case with a
committed prediction whose newest corpus record differs, by content digest,
from the one its newest summary was written from — so a run that was declined
or never fired is simply re-derived by the next. Every run holds on `review`
before it spends, unless a `main` run's plan is within the auto-release caps
and budget (*Auto-release*, below). The corpus role and the Claude sign-in never share
a job; on `main` the result lands as one PR from the fixed branch
`summaries/refresh`, which the publish job merges once its required checks pass,
the `paths` jail among them; a PR left open is updated in place by later runs
until it merges. A `staging` dispatch is a rehearsal whose summaries stay in the run
artifact. The contract, selection rule, credential split and residuals are in
[case-summaries.md](case-summaries.md).

## `integration-test` — the infrastructure preflight

`integration-test` is the infrastructure preflight, also outside the cascade:
a side-effect-free scenario runner — manual dispatch, plus one
scheduled canary — over the **corpus
read backends, the two sidecars, cascade cells, the engines' own invocation
blocks, the collect writer, and the
qp-topic measure path**,
against the real corpus remote for every scenario but collect, qp-topic,
and qp-labeler-smoke —
the tested `fedcourts corpus-integration-check` read set, a
cell's-eye probe of the service sidecar, the tokenless CourtListener MCP
sidecar and the web search sidecar under the tested `mcp-integration-check`
client (the second with one real search where the environment holds the
search key), a stub
`local-cascade` cell, the `collect-run` composite over synthetic cell
artifacts (corpus-free and environment-free; every write surface stubbed or
diverted on the runner), the `qp-topic-measure` composite over canned labels
built from the committed reference set (token-free and credential-free), or
(the token-spending scenarios) a single real-engine cell over the service
sidecar (on a pinned district docket of a prediction slice, the slice's actor
on a trial event rehearsed in the run; *Rehearsing a slice cell* below), a boot probe of each engine's own invocation block, the qp-topic
labeler's own invocation block over a five-row synthetic extract, one
**repro-family** cell — a real cell run against a record pinned to the shape a
diagnosed engine defect keys on — dispatched around changes to corpus access, the sidecars, engine
CLIs or engine actions, the collect contract, or the corpus-consuming
workflows and before
releases — from main, or via the `staging` deployment environment (collect
binds none; qp-topic binds one it never reads; the labeler smoke binds one
and reads exactly its federation rule) from the `staging` branch or a promotion
train candidate (`promote/<date>`), the only branches that environment accepts
(those runs are the promotion gate's freshness evidence; see *Promotion:
staging → main* below). The deployment environment resolves from
the dispatching branch by default — `main` gets `prod`, `staging` and a
`promote/` candidate get `staging`, any other branch an empty environment
holding no role variables and no keys. Concurrency groups are keyed on the
dispatching ref as well, so a `gate` dispatched at `staging` cannot cancel the
train's paid `gate` run at a candidate. Four whole-suite selections answer two questions:

| `scenario=` | runs | promotion-gate evidence |
| --- | --- | --- |
| `gate` | the gate's whole required suite — every required scenario, collect riding the run as its own environment-free job, engine-smoke and engine-actions-smoke once per engine each, so three cells' token spend plus three boot probes | yes: a green `integration-test: gate @ staging` at the promoted sha satisfies every required scenario |
| `offline-gate` | `gate` with all six token-spending engine legs dropped: token-free end to end | only under the engine-smoke skip (*The engine-smoke skip* under *Promotion: staging → main* below) |
| `all` | every scenario the workflow offers: `gate`'s legs plus the dispatch-only `codex-application-repro`, `engine-tool-smoke` (three legs, which refuse outside `prod`) and `qp-labeler-smoke` — `gate`'s spend plus an evaluate cell, three short tool turns where they run, and the labeler's cents, and the repro leg runs a whole evaluate cell under the cells' engine deadline | never |
| `all-offline` | every token-free scenario (today the same set as `offline-gate`) | never |

The gate reads only its two titles. `all` contains `gate` and `all-offline`
contains `offline-gate`, but their membership is "everything the workflow
offers", which a workflow edit may move — a repro red by design while its
defect is open, a diagnostic added or retired — without that edit
being a change to the gate; so a green `all` is not promotion evidence, and a
red one, from a dispatch-only leg, blocks nothing. The repro-family scenarios
stay out of `gate` for the same reason in reverse: an open defect reproducing
inside the gate suite would redden the run the gate matches on and block the
promotion carrying the fix. `offline-gate` is the dispatch **default**, so an
unqualified dispatch runs every required scenario but the six engine legs and
spends nothing; `gate`
is reached only by typing it, which is what a promotion-bound suite does once
per batch (step 4 of the operator's path below), and `all` is what a
maintainer types to find out whether everything the workflow offers still
runs — before a batch that bumps an action the labeler or the repro leg
uses, say.

The **daily canary** is the schedule: the three `engine-actions-smoke` legs
alone, at 11:53 UTC, catching a provider-side or action-side flip between
promotions rather than waiting for the next paid round. It runs from `main`,
binds `prod`, and titles itself so that it satisfies no freshness match — a
canary must never stand in for evidence a promotion has not paid for. GitHub
cron is best-effort, so a missed day is expected and tolerable; the gate, not
the canary, is the thing that blocks.

The **tool probe** is `engine-tool-smoke`, dispatched per engine and never
part of `gate`. It drives the same invocation blocks as the boot probe with a
prompt that asks for one call of each kind of tool a cell is offered (a
search through the manifest's web search server, a CourtListener search, a
shell command running `fedcourts query`), then reads the retrieval log the cells' capture writes
from the engine's log and fails naming any tool family with no call
(`fedcourts tool-probe-check`). It is the direct form of the question the
daily tool-reach alarm answers by inference over weeks of cells: a cell that
lost a tool still forecasts, validates and scores, so nothing else notices.
Red is its finding, as on a repro leg, which is why it stays out of the gate
suite. Its agent reads search results, so its legs refuse any environment but
`prod` (the tool-probe paragraph under *The `prod` environment* in
`docs/security.md`): dispatch
it from `main`, once per engine.

```bash
gh workflow run integration-test.yml --ref main -f scenario=engine-tool-smoke -f engine=<engine>
```

**How a red canary reaches anyone.** Through GitHub's own scheduled-workflow
failure notification and the workflow's run history — nothing else. It opens no
issue and posts no comment, because the workflow's
side-effect-free invariant is what lets it dispatch and run unattended at all,
and an alarm that writes is a write. So the canary is a *shortened discovery window*, not an alerting
system: what it guarantees is that the breakage is already in the run history
when someone next looks, rather than being discovered by a paid round. Check it
alongside the ops digest, and read a red one the way the run summary states it —
the leg names which engine's invocation was refused.

**Rehearsing a slice cell.** `engine-smoke` reads the settled case's court to
choose its cell. `scotus` runs the engine's baseline predictor. Any other
court runs the engine's trial predictor (`claude-trial`, `codex-trial`,
`gemini-trial`) with `local-cascade --rehearse-trial`, which plans the pinned
docket's trial events in the run and forecasts the one `event` names
([trial-stage.md](trial-stage.md), *Rehearsing the stage*). Such a dispatch
pins all three of `court`, `docket` and `event`: the case resolver screens for
no slice, and the cascade refuses a rehearsal that names no event, an event
the pass would hold, and a docket no slice lists, each before any token is
spent. It is one predict cell's spend per dispatch and adds no dispatch
input. A `gate` or `all` dispatch at the default court never rehearses, and
the leg refuses a district docket under any selection but `engine-smoke`: a
`gate` run is the promotion gate's evidence about the Court's cells, and one
pinned to a district docket would have run none. The offline stub cascade
does not rehearse either; a pinned district docket is for the engine smoke
alone.

A rehearsal's transcript is withheld from the run log, because a district
cell reads party-authored filings and the agent's stream can quote them. The
log and the run summary carry the report block on success, the cascade's own
refusal line when it refuses before a cell runs, and a fixed line on any other
failure, which is then reproduced with the same `local-cascade` command where
the corpus is pulled. The leg runs under a 70-minute cap, the cell jobs' own,
since a district record is several times a petition-stage one. The
concurrency group of a single-scenario dispatch names its engine, so the three
engines' rehearsals at one ref run side by side, and a second dispatch of the
same engine there cancels the first.

```bash
gh workflow run integration-test.yml --ref staging -f scenario=engine-smoke \
  -f engine=<engine> -f court=<district court> -f docket=<docket id> \
  -f event=<trial event id>
```

The docket has to be in the corpus the dispatch's environment reads. The
staging pair is a slice seeded docket by docket (`staging-corpus-refresh`
below), so a rehearsal at `staging` follows a refresh that names the district
docket, and its lead docket where it is a member, alongside the dockets the
pair already holds: a refresh rebuilds the index from the list it is given. A
rehearsal of a docket the corpus lacks is refused before any token is spent.
`fedcourts trial-events`
surveys each listed docket's motions and the day each would open.

See *Infra-bound integration* in [testing.md](testing.md).

## `corpus-check` — the check a PR asks for

A pull request whose figure depends on the corpus declares the command that
produces it in a fenced `corpus-check` block in its description; the lane runs
it at the PR's head against the production corpus, read-only, and posts the
result back as a comment naming the commit, the command and the corpus
vintage. It answers ready (non-draft) same-repository PRs whose author is on
`config/corpus-check.yaml` and commands of two forms (`uv run fedcourts …`,
`uv run python scripts/checks/<name>.py …`), one head SHA once. A block that
opens with `at: main` and names a `fedcourts` subcommand on the config's auto
allowlist runs instead at `main`'s own commit, with no PR code and no
approval, once per head and command. How to write a check, what the comment
carries, and what the lane gives up: [corpus-check.md](corpus-check.md).

Four jobs. `plan` (no credential, `main` only) stops after one listing when
no open PR mentions a block, plans nothing while the `corpus-check`
environment lacks its reviewer or its `main`-only policy, routes each
`at: main` request auto or held (held unless the subcommand is allowlisted and
the `corpus-check-auto` environment admits `main` alone), and picks the
oldest unanswered auto request, else the oldest unanswered held one, pinning
its head SHA, command and route and rendering them to the run summary with a
comparison pinned to that SHA and the head commit's author, committer and
signature.
`run` binds the `corpus-check` environment — the maintainer's approval —
assumes the read-only role, pulls the corpus at `main`'s committed pointer and
reads its vintage, then runs the head's `uv sync --locked` (8 minutes) and the
command (30 minutes) as a separate unprivileged account holding only the
read-only session, without a shell, output kept off the public log.
`run-auto` binds the reviewer-less `corpus-check-auto` environment for an auto
request and does the same with one difference: its tree is the run's own
commit of `main`, never the PR head, and the command's stdout is the summary.
`post` (no environment, no PR code) posts one comment whatever became of the
run, so the request is not planned again, and records the comment's sha256 in its run
summary — what tells the lane's result from a comment any write holder's
workflow could post as the same bot.

**Operating it.** A request waits for the next poll (`:19` or `:49` UTC) or a
manual dispatch on `main`. The approver reads the plan job's summary — PR,
head SHA, author, command — on the run page before approving. One check runs
at a time: the workflow's single concurrency group holds a run waiting on
approval and keeps at most one pending run behind it, the newest poll
replacing the pending one; each run plans afresh when it starts, so the
replacements lose nothing and no head is answered twice, and the run history
shows the replaced polls as cancelled; `run-ops`' health table counts neither
those nor runs past the newest day of polls. An approval left pending holds
the queue; rejecting it posts `not run` and lets the next request through.
Every push to a PR still carrying the block asks again, so the requester
removes the block once answered; to re-run an unchanged head, push a commit.
A comment that cannot be posted (a locked conversation) leaves its head to be
planned again every poll. The environment and the read-only
role's trust are provisioned once, the environment first
([security.md](security.md)); the promotion gate's maintainer-run `contexts`
stage checks the environment (*Promotion: staging → main*).

## `staging-corpus-refresh` — the staging corpus

`staging-corpus-refresh` builds what those staging-bound runs are meant to read:
the **staging corpus**, a lean slice of real cases in its own bucket/prefix
pair (`fedcourts corpus-seed-slice`), so orchestration and the read/write seams
get live end-to-end verification without anything gaining write access to the
production corpus. Its own workflow file on the risk-class rule below, like
every other corpus writer: it is the one reviewed asker of the staging
read-write role, whose trust names the `staging` environment itself — the
prod-fidelity call, so a wrongly-writing change fails visibly against the
disposable pair before promotion rather than first in production.
Dispatch-only, from the `staging` ref alone — the environment's branch policy is the gate, the
job's own first step refuses any other ref, and the promotion gate's
maintainer-run `contexts` stage reports whether that policy is actually set
(admin-read, advisory, not part of any automatic gate) — and **dry-run by
default**: the per-case census is the reading an apply is dispatched on, so the
procedure is two dispatches. What keeps it off production is IAM: the role is
read-only there. The seeder's own rail is the second line, refusing any
destination that is, or sits inside the bucket of, either store of its pinned
source — dedicated production-source variables the staging repoint never
touches. **One repointing is still outstanding**: a consumer resolves the committed
`corpus/corpus.db.ref` — whose digest names the production blob — unless the
out-of-band pointer override names the staging blob instead (*Developer
access* in [data-pipeline.md](data-pipeline.md)), and the scenarios read
production's pair until the staging environment's store variables — the
URLs and that pointer — are repointed. Provisioning the stores, the environment, and the role — and
that repointing — is the maintainer runbook in [security.md](security.md).

## `run-seed`, `run-pull` and `run-repair` — the corpus writers

**run-seed** runs the **historical Term walker** (supremecourt.gov, budget-free),
accumulating resolved outcomes reverse-chronologically by Term for the statpack's
per-Term base rates and the cert back-test set. It is a corpus writer split out
of run-pull so the backfill runs on a denser schedule (four windows a day, at
`:31` past 02/08/14/20); it shares the `corpus-write` concurrency group, so it
still serializes with run-pull's forward writers — each of its windows shares
its hour with a live window, and whichever fires second waits on the lock for
the first, with two hours before the next scheduled writer can supersede it. **run-pull**'s **pull** job does targeted
CourtListener enrichment from the rate-limited **REST API** (the live job owns
SCOTUS freshness for free). The opinion enrichment pass
(`fedcourts enrich-opinions`; scope, walk order and arithmetic in
[data-pipeline.md](data-pipeline.md)) shares that REST budget, in two lanes.
**run-pull**'s dispatch-only **enrich** job (`mode=enrich-opinions`, sized by
the `max_cases` input) walks the granted SCOTUS backlog to its published
opinion clusters and lands the reporter citations and opinion bodies. It is
never scheduled, and is dispatched into a quiet slot — from about `:15` past an
odd hour without a pull window (03, 05, 09, 11, 15, 17, 21, 23) — so it neither
queues on the corpus-write lock nor stacks API spend onto a pull window's. The job carries `max_cases` and nothing else: the walk orders itself
ledger-first, so the cases the pipeline is waiting on reach the head without a
dispatch naming them, and the CLI's `--case` targeting stays a local
maintenance tool rather than a dispatch input. The **live** job runs the second
lane on its four full windows a day (the `47 4,10,16,22` cron and every
dispatch; the eight live-only windows skip it, so the two-hourly cadence never
multiplies the spend), one bounded step after the poll: `enrich-opinions
--awaiting-grading --max-cases 8` walks only the merits cases decided within
the evaluate lane's opinion-hold window, so a just-decided case's body usually
lands before the next evaluate tick (*The evaluate queue is level-triggered
too*, below). A second step on the same windows, `enrich-decision-below
--apply --max-cases 6`, stores the decision below for up to six pending cert
petitions from the federal courts of appeals, staged for cert and merits cells
([document-provisioning.md](document-provisioning.md)). A third,
`enrich-sg-briefs --apply --max-cases 4`, stores the Solicitor General's own
posted briefs for up to four dockets the Court keeps on paper only (Rule
34.6), read from the Office's pages on www.justice.gov; it holds no token.
The first two steps alone in
the live job hold the CourtListener token, and all three are
`continue-on-error`: a failed or slow enrichment never fails the live pull, whose facts the push and
commit carry either way. The **pull** job runs one more CourtListener step after
`pull-all`, `watchlist-refresh --once-a-day`: the AI watchlist's lower-court
dockets, facts only, on their own share, taken by the day's first pull window
that runs (later windows and same-day dispatches skip it). It is
`continue-on-error` with a step timeout, so a failed or slow refresh never costs
the window what `pull-all` wrote, and the window's summary carries the step's
outcome and the dockets refreshed, failed and deferred. The same command then
runs the trial stage's pass over the stored district dockets
([trial-stage.md](trial-stage.md)), whose event and outcome records, from
the trial moments' switch-on day, ride the window's commit like any other the pull
writes. run-seed also runs eleven
maintenance sweeps, each gated to one window a day and each converging rather
than one-shot — a re-run over an unchanged corpus does nothing. In order: the
**live-duplicate dedupe** (`fedcourts dedupe-live-rows`), which merges and drops
any SCOTUS petition carrying both a CourtListener-keyed row and a live-minted
reserved-range row — the pair shape a docket-number spelling leaves when it
defeats the channels' identity join, with any caption-only CourtListener row
for the number set aside and left in place — moving every committed event
directory under the dropped id with its re-keyed row (or retiring a baseline the
survivor already defines in agreement), and carrying any directory an earlier
merge stranded under a dropped id, staged in the one pointer commit; the
**predict-scope reconcile**
(`fedcourts reconcile-scope`), which latches out-of-scope cases (the
shared exclusion rules — era, staleness, docket form, date consistency, and the
snapshot-aware bare opinion-import profile) in the corpus so they leave the
predictable set at the source; the **application-baseline relabel**
(`fedcourts relabel-application-events`), which converges application dockets
whose baseline event predates the motion/interim minting rule; the
**merits-judgment backfill** (`fedcourts backfill-merits-judgments`), which
parses each merits-bound grant's stored snapshot for the judgment entered,
feeding the statpack's merits section; the **merits-event backfill**
(`fedcourts backfill-merits-events`, preceded in the same step by the
moment-column stamp `fedcourts backfill-event-moments`), which mints the open
merits forecast events — corpus rows plus their ledger `event.yaml` files,
staged in the one pointer commit — onto granted, undecided dockets the live
mint never opened; and the **attribution repairs** (`fedcourts
remove-unmintable-events` then `fedcourts reopen-misattributed-outcomes`),
which converge the misattribution shape an earlier single-open-event
attribution shortcut wrote and its cause — removal first, clearing the
entry-pinned case of the reopen sweep's baseline-pair triage in the same
window, each bounded by a per-run blast-radius cap; the **decision-date
convergence** (`fedcourts converge-decision-dates`), which fills a denied
petition's `date_decided` from its own `date_cert_denied` — the order refusing
the writ is the order that ends the docket, so the two name one moment, while
the grant side stays out because a granted docket terminates at a later merits
judgment no column holds; the
**bulk-cluster scrub** (`fedcourts scrub-bulk-cluster-fields`), which
converges the stored circuit slice onto the ingest projection's carve-out —
the bulk export's misjoined cluster fields are withheld from a re-served
bulk row, and the scrub drops them from the rows nothing re-serves, keyed
on the fields no channel could have written to a non-SCOTUS row (the only
other writer, the opinion enrichment, is SCOTUS-scoped) and bounded by its
own blast-radius cap; and the three **fill sweeps**, which converge index
columns no channel revisits from what the window already holds — the
**docket-marking convergence** (`fedcourts normalize-docket-markings`), the
**response-signal back-fill** (`fedcourts backfill-response-fields`) and the
**decision-record back-fill** (`fedcourts backfill-decision-record`), each
described with its run-repair pass below. They run in `--sweep` mode, which
slices and refuses only past a ceiling: a window writes at most its per-window
cap (`historical.sweep_caps` in `config/tracking.yaml`) of the class, in
`case_id` order, and tees one ledger line to the run summary — `would fill N;
filled M; remaining R (cap C)` — so the rest carries to the next window; a class
found above its configured ceiling is a widened predicate, so the window writes
none of it and the step fails with an error annotation. Two of the three only
fill null columns; the marking convergence rewrites `docket_number`, selected
by the marking's exact words and neutral to the identity join. Each writes the
index alone, so each commits the pointer alone, and
each is gated on the dedupe's success as well as the daily cadence — the
prerequisite run-repair holds the same passes to, so each reads merged rows
rather than one half of a twin pair. The two snapshot sweeps read their
candidates on every window, since those include the pending granted docket,
which never drains; the slice bounds the writes, not the reads. The dedupe runs
first so the
latch pass weighs deduped rows, and the event mint runs immediately after the
judgment backfill so pendency is judged on judgment columns as latched as the
stored snapshots allow; each then pushes the blob and commits the pointer like
any other corpus write.

The same daily window runs one sweep outside the `seed` job: the **order-list
vote sweep** (`fedcourts stamp-order-votes`), which stamps the Court's
per-Justice notations onto committed cert and interim outcomes once their order
is seven days settled. It writes what it parses out of the Court's order
documents into committed outcomes, so it
runs as run-repair's `order-votes` credential split — a read-only projection
job, a parse job holding no credential of any kind, and a writer — in three
jobs of its own beside the walk rather than inside the job holding the
read-write corpus role. The writer waits for the walk, applies the plan with
`--from-plan --sweep --apply` (at most `historical.sweep_caps.order_votes` new
records, oldest order date first, a class above `order_votes_ceiling` refused
whole, one ledger line to the run summary), and only then mints the App token
that pushes its `outcome.json` commit. All three jobs are continue-on-error, so
a fetch hiccup converges next window; the sweep never replaces a record.

**Every** window, not the daily one alone, runs a second split sweep beside
the walk: the **OCR sweep** (`fedcourts ocr-recover-petitions --sweep`), the
`ocr-recovery` pass on a schedule. A forward cell runs once, usually within
days of the filing it reads, so a scanned filing waiting for a dispatch reaches
its cell with no text. `ocr-sweep-projection` holds the read-only role and
writes the window's worklist: at most `historical.sweep_caps.ocr` candidates,
those a forward cell will read and stored in the last week first, then the
rest rotated one cap per window. `ocr-sweep-parse` holds no credential, is the
only scheduled job that installs `tesseract` and `pdftoppm`, and fetches and
reads each item under a slice deadline. `ocr-sweep` waits for the walk,
downloads the plan and the worklist by artifact id, refuses a plan naming
anything off the worklist, writes the rest, pushes the blob, and only then
mints the App token for the pointer commit. The plan carries filing text, so it
crosses under the OCR sweep's carve-out in [data-sources.md](data-sources.md)
(*PII stance*). The run's `corpus-write` lock is held until its last job ends,
which with this sweep is at worst about 200 minutes: the projection (40) and
parse (125) beside the walk (55), then the writer (30). A window that fires in
that time waits in the group.

The daily window runs a third split sweep: the **opinion-record sweep**
(`fedcourts backfill-opinion-record --sweep`), run-repair's `opinion-record`
pass on a schedule over the current and previous October Term, so each opinion
the Court issues reaches the per-opinion record within a day, rather than only
when a maintainer dispatches the pass, which is pinned to the Terms the record
began with. `opinion-record-projection` holds the read-only role and writes the
listing keys the record holds whole, and those it holds without a bench or a
text row. `opinion-record-parse` holds no credential,
reads both Terms' listings and at most `historical.sweep_caps.opinion_record`
fetched documents (two thirds newest decision first, the last third rotated
through the older rows a window at a time), deferring the rest to the next
window; a volume-linked or decree row is skipped unfetched and costs no slot.
`opinion-record` starts only when the parse read a document, waits for the
walk, then re-validates the plan against a fresh pull, refuses a plan above the
slice, above twenty rows a document of it, or with a class above
`opinion_record_ceiling`, stores each writing's text in the content store,
inserts fill-only, pushes the blob and only then mints the App token for the pointer commit. `ocr-sweep` waits for it, since
both push the one corpus pointer and the run's lock orders no jobs within the
run; its chain ends before the OCR sweep's parse can, so the lock's worst-case
hold is unchanged. A row the reader refuses stays unrecorded and is offered
again each window, so the class never falls below the count of such rows; the
newest-first share keeps one from holding back a later decision, and the
rotated share keeps a run of them from holding back an older one.
Each job reads the Terms off its own day, so a run straddling midnight UTC on
30 September refuses its plan and the next window converges.

Two further writer steps sit **ahead of the loop** on a dispatch-only footing —
the `refresh_terms` cursor reset and the `refresh_dockets` targeted re-serve —
where they precede the walk they change. With `refresh_streams` beside them,
those three are run-seed's whole dispatch surface; the maintenance passes live
on **run-repair**.

**run-repair** is the maintainer's repair bench — `workflow_dispatch` only, no
schedule, one pass per dispatch, dry-run by default, and on an apply
joined to the same `corpus-write` lock so a pass can never interleave with a
window's corpus push. It carries a generic selector: `repair` names the pass,
`repair_mode` is `dry-run` or `apply`, `repair_bound` carries the blast-radius
count, `repair_target` the pass's named subject, and `repair_options` its closed
vocabulary of switches. `dry-run` writes nothing off the runner: the
prerequisites each pass is gated on apply to the runner's copy alone, under the
read-only role, with no App token and no lock.
[data-pipeline.md](data-pipeline.md#maintenance-passes) is the contract — what
each pass accepts, every refusal, the `dedupe-live-rows` prerequisite each
pass in the corpus job is gated on, and the dispatch commands.

It is a separate workflow because its failure posture is the opposite of the
walker's. A standing sweep fails by *not converging*, and the next window
retries for free, which is what earns it `continue-on-error`. A pass fails by
*refusing* — an apply without its bound, a malformed cell id, a stamp the
command declines — and a refusal is the answer the dispatch asked for, so it
reddens the run rather than being absorbed. Splitting them also keeps the
bench's growth off the walker: a pass added here costs run-seed neither a
dispatch input nor a `LOOP_BUDGET_SECONDS` conjunct. There is no `guard` job on
run-repair, unlike run-seed, because every run was started by hand a moment
earlier by the person waiting to read its ledger.

What each pass is for:

`unlatch-overselected` clears the pre-resize `salience_selected` overhang a
capacity change leaves behind (`docs/salience.md`) — the latch's one `1 → 0`
writer, a deliberate act rather than a converging sweep. It brings the
predict-scope reconcile along with the dedupe prerequisite, because it
recomputes each pending cohort's selection and must recompute over an in-scope
corpus.

`qp-backfill` re-derives the stored questions-presented rows under the current
extractor. A `dry-run` prints the reason-class triage ledger to the run summary
and writes nothing; an `apply` rewrites the safe classes, verifies its own
convergence by re-running the dry-run — under the corpus split the durable write
is the content store's, so the pointer alone cannot witness it — and pushes. The
refusal guard holds either way: a stored full-length question the extractor can
no longer derive is reported, never emptied.

`rederive-distribution-parse` re-derives the corpus `distribution_count` column
under the registered parse named in `repair_target` — the first of the three
pieces of work that activate a new parse (`docs/salience.md`). Its write is a
direct `UPDATE` that bypasses the column's max latch, because the upsert path
would reject a narrower reading's every row and report success; a row whose
latest live-shaped snapshot discloses no proceedings entries is counted and left
untouched instead, which is as much of the latch's guard as a single pass can
carry. The rest is procedure: the **first** dispatch names the *incumbent* parse
and must report `changed = 0`, since anything the incumbent reading moves is
stored-column drift rather than a parse effect and would otherwise be folded
into the candidate's count. One pass in either mode — the plan the dry run
prints is exactly the write set, and a separate dry run ahead of an apply would
only repeat a full-population read of the content store — so the two-dispatch
procedure is a maintainer's reading of the first run, not a re-scan. The label
is refused up front and again in the step unless it is a lowercase parse label;
whether the label is *registered* is the command's own refusal. Its blast-radius
bound is fixed in code rather than dispatched, so the pass refuses a
`repair_bound` rather than ignoring one.

`normalize-docket-markings` converges stored docket numbers on their
marking-free spelling, draining the population the
`docket_numbers_carry_no_capital_marking` corpus check reports: the ingest write
site strips the Court's capital-case marking and raises `capital_case` beside
it, so a row outside the live slice converges only under a re-read aimed at it,
and this is the sweep that needs none. It can neither create nor resolve a
duplicate pair, since both channels reconcile identity on a key that already
strips the marking by shape; and having no ledger surface — its write is a
direct `UPDATE` of the index — it commits the pointer alone. The walker's daily
window converges the same class as a standing sweep, sliced at its per-window
cap; the pass is the route for a maintainer-read apply of the whole class in
one dispatch, under a refusing bound.

`response-backfill` re-derives the dated interim/merits signals from each row's
newest stored live-shaped snapshot, which under the corpus split lives in the
content store rather than the blob; it therefore reads through the job's
corpus base URL like the merits-judgment sweep, counts a row with no stored
snapshot rather than failing on it, and writes a direct `UPDATE` of the index,
so the pointer is its own witness. Its bound counts the rows actually filled,
not the `candidates` denominator beside them, which rises with every new cert
grant that has not yet drawn a respondent brief — so a rise there is the
ordinary docket rather than a widened predicate. Like the marking convergence,
it also runs as a standing sweep on the walker's daily window, sliced at its
per-window cap.

`ocr-recovery` reads the scanned filings off their page images. A filing
submitted on paper reaches the corpus with no text layer, or with one holding
only a letterhead or page stamps, so nothing or next to nothing was
extracted for it and every cell minted over that case reads it that way — for as
long as the docket serves the same URL, since the poller and the Term walker
re-fetch a kind only when its link changes. Its population is every stored kind
a cell reads that was fetched as a PDF, not the petition alone: a scanned brief
in opposition costs a cert cell the respondent's whole argument, which is the
half of the case a forecast is least able to guess. The one shape left out is a
multi-respondent opposition, stored as a single row whose URL is the canonical
join of every brief fetched into it — a set key, not a link to re-fetch. Its
per-brief headings are themselves text, so such a row is not empty by the
coverage report's per-kind test either: it reads as covered there while
carrying no argument, so the report sizes it on a line of its own. It runs as
the credential split below: the projection walks the class and writes the
worklist, the credential-free parse re-fetches and recognizes each item, and a
writer job of its own (`documents`) lands the plan. It is the only pass here
that installs a binary dependency, in a gated step of the parse job alone
(`tesseract` and poppler's `pdftoppm`, from the runner image's own archive),
and one of the three whose bound is a **slice size** rather than a refusal
threshold: each case costs a re-fetch and a page-by-page recognition, and runner
minutes are the whole cost. On an apply the projection takes the first
`repair_bound` candidates in class order as the worklist. That makes the bound
a *spend* cap, so the parse step is handed a wall-clock deadline as well —
sized under its own cap by everything that must still fit there once the pass
stops taking work — and the parse stops taking new candidates once what is left
will not hold the next one's estimated cost, which it reads off the stored page
count. The ledger cuts the class, and what an apply wrote, by document
kind, so a slice's blast radius is legible before it is spent and after. A
recovered row leaves the class, so successive dispatches drain it — but only the
recovered ones leave, and what a slice could not recover, or never started,
stays at its head to be retried first, which the ledger names one by one. Its `dry-run`
carries a second reading beside the projection's class count — a small spread
sample of the population re-fetched by the parse through the fetching lanes'
own client, reporting what supremecourt.gov serves the pass rather than what a
cell's retrieval reported. The apply writes documents, which under the corpus
split live in the content store rather than the blob, so the pointer cannot
witness it: the writer walks the class before it writes, re-reads it after, and
requires exactly what its ledger said it would leave behind. It commits from
the pass table's record, as the corpus job's persist step does.

`document-backfill` provisions the queued cases that hold a document gap.
A case reaches prediction with the filing that opens it — the petition on a
cert-form docket, the application on an interim one — because provisioning runs
at the transition that queues it; a case whose provisioning ran before the
selector had an arm for its filing type kept nothing. The live channel's
document-freshness pass repairs that for every predict-relevant case its
rotations still poll; this pass reaches the ones they no longer do — decided or
settled cases the rotation has left — and the ones the freshness cap has not yet
reached, and it floor-probes what neither can fetch. It re-keys each candidate off its stored docket
number and fetches that docket's JSON **fresh** rather than reading the stored
snapshot, because the question is whether the link is served now, then runs the
same selection and fetch the live poller runs — so a recovered case is
provisioned on exactly the terms a case provisioned at its trigger was, opposition
briefs and derived questions-presented row included. Its population is scoped to
rows that can still mint a cell, not to the wide distributed stock, which is
overwhelmingly legacy rows carrying no document links at all, and each such row
is measured on two arms: its own docket form's opening document, and — on a
granted row whose respondent has filed on the merits — each side's merits brief.
A consolidated member missing a merits kind, whose merits briefs are entered on
its lead docket alone, has that lead's JSON fetched beside its own (one more
paced GET, in either mode) and its merits kinds selected off the lead's entries
that are the member's own, so a member briefed on its lead is recovered or
floored rather than named by the selector-regression alarm; a lead the fetch did
not return is counted as a docket loss. It is the second slice-bounded pass, and one of the two whose `dry-run`
is bounded too: that dry run fetches each candidate's docket JSON, which is the
whole diagnostic — it is what separates a case with a link waiting for it from
one at a floor — and it is a paced round trip per candidate. Two floors are
reported apart from the failures, because neither drains and reading them as
failures reports a converged class as a permanent defect: a docket carrying an
entry for a missing kind with nothing fetchable behind it, and one carrying no
such entry at all. A missing kind the selector found no entry for on a *modern*
docket is not a floor but a selector regression, and those cases are named
whichever floor their candidate was counted at. Unlike the OCR recovery, it does
not re-walk its floors: an apply **stamps** each candidate it reads at one
(`document_floor_probed_at`), and the class holds a stamped candidate out until
its docket is next polled, so a floor costs one paced docket GET per docket
version rather than one per dispatch and a bounded slice reaches the tail of the
class. `standing_floors` on the ledger is that held-out balance, beside
`candidates`; a floor the selector-regression alarm fired on is never stamped.
Like the OCR recovery it writes documents,
which under the corpus split live in the content store, so the writer re-walks the
class afterwards — an empty slice, which costs no round trip — and requires
exactly what the apply's ledger said it would leave behind. The stamps are its
one index write, so an applied slice that read any floor also moves the
pointer. It runs as a credential split (below): the dry run is read whole in the
parse, which fetches each docket and hands nothing on, and an apply's parse
fetches the filings too and writes the plan the `documents` writer lands, after
applying the dedupe prerequisite under the lock.

`recut` re-cuts the petitions, applications and appendices stored under the
plain head cut. Those three kinds are cut the appendix-aware way at ingest —
the filing's body kept whole, each appendix item's opening kept, a `[pipeline
note: …]` line at every cut — but fetching is idempotent per kind and URL, so a
row stored before that cut keeps a head cut for as long as its link is
unchanged: the cap lands inside the appendix, and nothing in the text says so.
Its class is every such row that is truncated, not OCR-derived (an
OCR-recovered row is head-cut by design), carries no cut note and has one Court
URL, over the predict-relevant live-slice rows, or the whole live slice with the
`all-live` option. Each candidate is re-fetched by its stored URL and re-cut by
the fetching lanes' own extractor; a link now serving a PDF of another page
count, or a re-cut that no longer opens like the stored text, is another filing
and is skipped (`pages-changed`, `head-changed`), an unchanged or empty
re-cut writes nothing, and a re-cut petition rewrites its questions-presented row
only where the re-cut moves the section. It is the third slice-bounded pass and
the second whose `dry-run` is bounded too, since both modes fetch and re-cut
every candidate in the slice — the dry run's per-kind outcome counts are what an
apply is read off. It runs on the credential split below: the parse fetches and
re-cuts, and settles what the served PDF alone shows; the head and unchanged
checks and the questions re-derivation read the stored text, so they run on the
corpus side — on an apply in the writer, on a dry run in a read-only reader job
of its own (`documents-dry-run`), which is why the re-cut's plan crosses in both
modes. Like the other two it writes documents, so the writer re-walks the class
on an empty slice afterwards and requires exactly what the apply's ledger said
it would leave behind.

`arrival-backfill` re-derives the interim baseline's arrival stamp — the day an
application was submitted to a Justice, which is the moment that event declares
and the day provisioning cuts on. What it repairs is a stamp rule **correlated
with the outcome**: the live poller serves the unresolved slice, so a decided
application has left the rotation and is never re-polled, and an event last
polled before the arrival read existed keeps the docketing date or nothing at
all. Resolution status therefore decides which reading a row carries, and any
retrospective interim population drawn from these events inherits that
conditioning. A forward cell is unaffected *once its row has been re-polled* —
not by construction: a queued row that has not been polled since the arrival read
shipped still carries the docketing stamp, and closing that gap is part of what
this pass is for. It is deliberately *not* predicated on resolution — repairing
only the decided half would condition the class all over again. Route and shape
are the response back-fill's: re-parse each row's newest stored live-shaped
snapshot with the same pure parsers ingest uses, with no upstream fetch, and
write a direct `UPDATE` of the index, so the pointer is its own witness. Direction is the
safety property. The cut keeps everything filed strictly before the day after
the stamp, so an earlier stamp admits less docket and a later one admits more,
and docketing is systematically the later of the two readings — the pass
therefore only ever moves a stamp earlier or supplies a missing one, and a parse
that would move one later is refused and named. Its ledger states how many stamps
moved and by how much, as a day-delta histogram — but that is the *window*, an
upper bound on what could have been admitted rather than what was, so beside it
the ledger counts the **entries** a cell provisioned today under the pre-repair
stamp would admit, and names the rows whose own **disposition** is among them. A
one-day move on a docket disposed of that day admits the outcome; a month over a
quiet docket admits nothing, and only the second reading tells them apart. Those
exposure figures are **counterfactuals over the corpus at the ledger's
`corpus_vintage`**, read with no date bound, so they bound what the rule still
exposes rather than measuring what any committed cell saw — over-counting
against a cell provisioned when the docket was shorter, under-counting where the
stored snapshot predates later filings. The intersection with events carrying
committed predict output is reported beside them, as the subset where the
question is worth asking of a grading. It also measures the **residue** on the
same terms — the unrepaired rows whose surviving stamp still admits their own
disposition, which is where conditioning persists — and splits the class, the
repairs and the residue by **resolution**, because what it removes is the
correlation on the slice carrying a readable snapshot: every other arm keeps the
pre-repair stamp, and a residue that is entirely decided rows is a correlation
shrunk rather than removed. Its denominators are stated matched (baseline events
the predicate could select) and live-slice-blind (every baseline event in the
blob), so the prevalence is readable and the arm no dispatch reaches is visible. It writes events rather
than a `cases` column, so unlike the response back-fill it re-mirrors the
touched cases — provisioning reads events back through the content store, and a
stale mirror would hand a cell the very stamp the pass replaced.

`merits-phantom-removal` drops open merits events whose docket carries no cert
grant — the shape a live re-poll leaves when it stops reading a grant out of the
proceedings and overwrites the stored date with NULL. Nothing re-mints one and
nothing ever closes it, so it parks permanently on the listed-unforecastable
triage surface. It has a ledger half: the corpus row and the
committed event directory under `data/` are staged in the step's one pointer
commit, the attribution repairs' shape, because an uncommitted ledger half
strands a directory under an id the corpus no longer carries. It needs no
ordering against run-seed's merits-event mint — the mint writes only where the
grant column is non-NULL and this removes only where it is NULL, so neither can
touch the other's population. The `include-failed-attempts` option widens it
onto phantoms whose only committed output is `attempt.json` cell-failure
records, deleting those records with the event; it is off by default because it
is a trade rather than a cleanup — those records document real spend on an event
the docket never supported — and it rides the dry-run and the apply together so
the ledger read and the removal cover one population. Unlike `include-scored` it
does not also demand a bound in `dry-run`: it takes on no re-grade backlog, and
what it widens is the removal set the apply's bound already sizes.

`disposition-convergence` converges stored disposition labels onto the current
classifier, writing `outcome.json` under `data/` alongside the pointer in the
step's one commit. Its ledger names **which of its three arms** each relabel came
from, and the reading a maintainer owes them differs: `gvr` sharpens a label
whose grant binary does not move, while `disowned-grant` withdraws a grant the
classifier no longer reads at all — moving `actual_granted` 1 → 0 and re-dating
the resolution — and `restored-grant` restores one a refused exit hid (a stay
order's termination conditional, a Rule 46 dismissal "only as to" one party),
moving it 0 → 1 and re-dating the resolution to the grant. Those two counts are
the ones that shift realized grant rates and every figure keyed on a resolution
date (`docs/cli.md` carries each arm's warrant). `restored-grant` admits only
outcomes whose corpus row already records the grant, so its dockets are
re-read first — by the live poll, or by `run-seed`'s `refresh_dockets` for a
row no rotation revisits — and the convergence dry run follows. By default it converges the population carrying **no committed predict
or evaluate output**: rewriting the label under a cell that has already been
graded would move what a published standing was computed from while the standing
sat still, so any event whose directory holds agent output is reported in the
dry-run ledger rather than rewritten. Closing that backlog is a maintainer's
decision, and the `include-scored` option is where it is taken: it passes
`--include-scored` to both the dry-run and the apply, so the ledger read and the
rewrite cover the same population, and it demands `repair_bound` in `dry-run` as
much as in `apply`, unlike the bare bound, because what the number states there
is a decision to take on a re-grade backlog rather than a write bound. The two
readings are different: the plain dry-run's held-back lines size the *decision to
widen* (they are candidates the sweep never parsed, so most will not be
relabeled — only a candidate one of the arms claims writes), while the bound
an `apply` is checked against is the widened dry-run's own relabel count, which
spans the scored and unscored confirmations together. On `apply` the step still
runs the dry-run into the step summary first, as a receipt of what the rewrite
acted on.

`lost-outcomes` records the ledger outcome of every decided declared moment on
a selected row that has none, with no lookback: the live cycle's ledger-outcome
convergence with its 90-day floor removed, the same detection and the same
writer. It writes `outcome.json` and `event.yaml` under `data/` (and a minted
merits event's `event.yaml`) alongside the pointer in the step's one commit.
A recorded cert grant mints its merits event only where the merits case is
still pending and forecastable, and each one it mints is a new forward merits
cell for the predict lane — new spend on a case selected long before, read off
the dry run's merits line before the apply. A case whose attempt raises is a
`::warning::` in the step, not a failure, so the rest of an apply still
commits.
What it cannot attribute and the corpus already records resolved it marks
`resolved_without_outcome` with its reason; an open gap it cannot attribute
stays open. It holds back any case whose gap stage carries a committed
prediction, which the live convergence reaches at any age and routes to
evaluate, so the pass moves no grade. Its bound is the dry run's
`cases_written`. *Ledger-outcome coverage* in
[data-pipeline.md](data-pipeline.md) states what the ledger then holds.

`event-definition-backfill` carries the corpus event row's `stage`, `moment` and
`opened_at` onto committed `event.yaml` files, the migration `materialize-event`'s
drift warning names: a cell never rewrites a committed definition, so a file
written before the moment axis existed keeps no `stage` or `moment` until the
outcome writer rewrites it at resolution, and one resolved by a lane that never
rewrote it keeps none for good. It reads the corpus and writes only `event.yaml`
under `data/`, staged with the pointer in the step's one commit. What it moves is
bounded so that nothing scored and no cut moves. `stage` and `moment` are
fill-only, a recorded value that differs is reported as a conflict, and a fill
that would change the stage and moment the scored joins already read for a
missing value (a petition baseline with neither reads as `cert@distribution`) is
held back on any case carrying a committed evaluation. `opened_at` moves only on
resolved events of cases with no committed evaluation. An open event is held,
because its cut is computed from the corpus row, never from this file, and the
outcome writer rewrites the definition at resolution. A scored case is held,
because the claim set-aside reads a committed `opened_at`. Where the two sides
differ on an interim arrival, the corpus is the right one: it carries the
submission-entry date the arrival moment is registered on, where the committed
file carries the docketing date. The summary carries the ledger: the counts,
each fill shape with its count, every `opened_at` rewrite and every held field.
The per-file list is in the step log. Its bound is the dry run's file count.

Every pass that fetches and parses the Court's content — `opinion-votes`,
`order-votes`, `application-backfill`, `opinion-record`, `ocr-recovery`,
`recut` and `document-backfill` — runs as a **credential split** of three jobs, four with the link-source option
(run-seed's OCR sweep is the split, scheduled route to the OCR recovery). `handoff-projection` holds the read-only
role, pulls the corpus and writes the few public facts the parse needs;
`handoff-parse` holds no credential at all (no environment, no `id-token`, no
secret), fetches and parses, prints the dry-run ledger, and on an apply writes
the plan; and on an apply only, a writer job takes `corpus-write`, re-validates
the plan whole as untrusted input and applies it, fetching nothing. The
document back-fill's `link-source` option adds a fourth, `handoff-lend`,
between the first two: it holds the CourtListener token and nothing else,
reads docket JSON from the Court and entries from CourtListener, and hands
the parse a link book of public docket facts; it fetches no filing, and on
any other pass its steps do nothing. The OCR
recovery's, the re-cut's and the document back-fill's writer (`documents`) also binds the plan to the
projection's own worklist, which it downloads by artifact id, as does the
re-cut's dry-run reader, which holds the read-only role and writes nothing. The
two files cross as one-day run artifacts carrying public Court data only
([security.md](security.md), *S3 / the private stores*); the application, OCR,
re-cut and document back-fill plans each cross under their own PII carve-out
([data-sources.md](data-sources.md), *PII stance*). A job boundary is
what does the separating: in a job holding `id-token: write` the runner hands
every step the OIDC request pair after the step's own `env:`, so no step there
can be put out of reach of minting a token.

`opinion-votes` and `order-votes` are the vote writer: they stamp `votes`,
`vote_provenance`, `writing_roles` and, on a merits outcome, `merits_author`
onto committed outcomes from the Court's
own documents — merits outcomes from their opinion's syllabus lineup, cert and
interim outcomes from the notations and writing headers of the order that
disposed of them ([data-sources.md](data-sources.md), *The vote writer*). They
write only `outcome.json`, and their writer job holds no corpus role at all.
Each run fetches from supremecourt.gov, so an apply dispatch does not lead with
a dry run; the bound is read off the previous dry-run dispatch, and a
re-dispatched dry run after the apply is the control.
An outcome carrying a different record is held back unless `replace-differing`
is set. The order-list records are banked, never scored. The orders writer also
runs on a schedule: run-seed's daily window carries the same split as a
standing sweep that stamps each settled order list without a dispatch (above),
so this pass is for a whole-class apply under a bound and for
`replace-differing`.

`application-backfill` lands one closed Term's interim applications that the
live channel never polled (`fedcourts backfill-applications`). OT2024 below
`24A1000` is the first slice, and earlier Terms follow one dispatch each. It
enumerates the Term's serials upstream and writes each row the live channel does
not already own through the live channel's own ingest seam, so a back-filled
row is the row a live poll would have written and joins the live slice. A
live-polled row is never fetched or overwritten. The parse walks without the
corpus, so identity, the ownership re-read and the prediction guard are the
writer's, against the corpus it pulls under the lock: the dry run's count
(`unresolved=N` in its ledger) is an upper bound on what the apply lands. Each
run fetches from supremecourt.gov, so an apply does not lead with a dry run,
and a re-dispatched dry run after the apply is the control. Its plan carries
the served dockets' party contact details (for OT2015 and OT2016, the served
legacy pages of the serials that serve no JSON) to the writer under the narrow
carve-out in [data-sources.md](data-sources.md) (*PII stance*): one artifact,
one day, never committed or printed. **Each Term's apply is pre-registered**:
it moves that Term's unparsed rows into the population the pooled interim base
rate is computed over, so it has its own entry in
[freeze-record.md](freeze-record.md). OT2015 to OT2024 are registered: an
apply for any other Term is refused until a freeze-record entry projects its
move and it has a place in `REGISTERED_APPLY_TERMS`.

`decision-record` fills the merits decision record — `merits_argued` and
`merits_decision_method` — on stored granted rows whose method is still null
(`fedcourts backfill-decision-record`). It re-reads each candidate's newest
stored live snapshot through the reader the live poll uses at ingest, never
overwrites a stored reading, and writes the two columns by a direct `UPDATE` of
the index, so its commit is the corpus pointer alone. It runs in one job of its
own, not the credential split: it fetches nothing, and the stored snapshots it
parses are private, so they could not cross a public artifact. The dry run
holds the read-only role (the snapshots live in the content store) and takes
no lock, and the apply takes `corpus-write`, the read-write role from its write
step onward, and the App token only after that step. The bound is the dry run's fill count, and a
re-dispatched dry run after the apply is the control. The walker's daily
window runs the same command as a standing sweep, sliced at its per-window cap
in the window's own job, which already holds the read-write role and the content
store's address. `fedcourts decision-census` reads the result. Nothing a cell
sees moves: both columns are
withheld from the `query` rows, and no gate, mint or outcome reads them.

`opinion-record` builds the per-opinion record — each opinion's kind, author,
joiners and word count — into the corpus `opinions` table, with who sat on each
signed decision in `opinion_benches` and each writing's text in the content
store, pointed at from `opinion_texts` (`fedcourts
backfill-opinion-record`), for OT2018–OT2025, a range pinned in the workflow rather
than taken as an input (a row linked into a whole volume, every one before
OT2020 and some of OT2020's, is read from a slice of its volume; OT2017's
volumes are not served). It fetches each document the Court's opinions listing links that the
record does not yet hold whole — unrecorded, a signed decision recorded
without its bench row, or a document recorded without its text row — from supremecourt.gov at about one request a second and
inserts fill-only, and
it writes nothing under `data/`, so its commit is the corpus pointer alone. The
PDFs are fetched and parsed in the credential-free parse job; the writer pulls
the corpus fresh under the lock, re-validates the readings, resolves each case
id, stores each text, inserts and pushes, and mints the App token only after
the push. The bound is the dry run's "would insert N": opinion, bench and text
rows together. Each run fetches again, so an apply does not lead
with a dry run, and a re-dispatched dry run after the apply is the control.
The tables reach cells only through the statpack, whose authorship and
per-Justice votes sections roll them up; the stored texts are no part of a
`query` row, and no gate, mint, outcome or score reads either.

`amicus-rederive` writes both stores, and what is distinctive is *which* two: a
corpus column and the committed `outcome.json` field that column was frozen onto,
which are the two halves of one correction. The interim amicus count is parsed out
of docket-entry text, so which entries a reading admits — and where it stops
counting — is part of what a stored count means; the widened reading counts every
entry in the accepted form as the retired one did, **plus** each distinct lead
filer whose brief the docket shows as submitted and not yet accepted, and cuts the
count at the end of the disposition day. Reading only upward over a fixed cut is
what keeps it compatible with the column's latch. It is live for every application
frozen after it merged, which leaves the rows frozen under the retired reading to
this pass. The corpus half
re-derives the `amicus_briefs` column on **resolved** applications — those whose
latest live-shaped snapshot carries a readable disposition date — through a direct
`UPDATE` bypassing the column's **max** latch, because the end-of-day cut lowers a
resolved row and the same value through the upsert path would be discarded
silently. An open application is left alone: it has no disposition day to cut at,
and the live channel already polls it under this reading. The ledger half then
re-freezes each committed interim `outcome.json`'s
`interim_signals.amicus_briefs` from that same recount, which is why this pass
stages `data/` beside the pointer in one commit. **A committed
`context.amicus_briefs` is never re-derived** — it is the prediction-time
snapshot, frozen by design, so the two ends of the `amicus-increment` claim move
at different times and the pass opens no `prediction.json` at all. Its population
and expected motion are pre-registered in
[freeze-record.md](freeze-record.md), and its dry-run ledger — which reports the
frozen-count distribution across the committed worklist — is read against that
entry. There is no incumbent-reading control to dispatch, the reading being fixed
in code rather than selected per dispatch; re-dispatching the pass in `dry-run`
after the apply is the control, and must report no changes. Two preconditions are
the maintainer's: it presupposes the widened reading is **promoted**, since it
corrects rows frozen under the old one, and because it moves a scored claim's
resolution end its apply owes a `regrade-stale` follow-through.

`cert-amicus-rederive` is corpus-only: it fills the cert-stage
`cert_amicus_briefs` column on the cert live slice the poll no longer reaches
(`fedcourts rederive-cert-amicus-briefs`), counting each row from its latest
live-shaped snapshot exactly as ingest's cert branch counts it, open petitions
included. Unlike `amicus-rederive` it keeps the column's max latch, filling a
NULL and raising a lower count but never lowering one: this column has had one
reading since its first write, so a recount below the stored value reads a
snapshot that lost entries, and it is reported rather than written. Nothing
committed carries the count, so its commit is the corpus pointer alone. It is
a dispatched pass rather than a standing sweep because its class does not
regrow: every poll writes the column on the row it reads, so once the history is
filled there is nothing for a window to converge, and a sweep would re-read the
whole slice from the content store each window to find that. The stat pack's
amicus cut reads the column, so before the pass has applied that cut is almost
all `(unknown)`.

`salience-cert-backfill` is corpus-only too: it fills the three withheld cert columns `sal-v5` reads —
`call_for_response_at`, `distributed_after_call` and `opening_writ` — on the
cert live slice the poll no longer reaches (`fedcourts
backfill-salience-cert-columns`), re-parsing each row's newest live-shaped
snapshot with the functions ingest's cert branch calls. Only a NULL is filled; a
stored value is never compared or overwritten, which is stricter than ingest's
upsert, where a fresh reading replaces it. A NULL count whose snapshot dates the
call differently from the stored `call_for_response_at` is reported as
`pair_mismatch` and left NULL. It is dispatched rather than
swept for the same reason: every poll writes the three columns on the row it
reads, so the class does not regrow once the history is filled.

`decision-below-reread` is corpus-only too, and writes one index column: it
clears the decision-below fill's `decision_below_attempted_at` stamp on the
cases `repair_target` names (`fedcourts reread-decision-below`), so `run-pull`'s
fill takes each as never attempted and stores the decision below and the lower
court's docket record as the reader now produces them. A case the ledger
forecasts or the salience selection holds is walked within a window or two, at
six cases a window; any other waits its turn in the rotation. The walk
replaces the rows it builds and removes none, so a reading the reader no
longer produces is not taken out by this route. It is
for a stored reading a reader change is known to move, which would otherwise
stand until its 30-day stamp went stale. The pass makes no CourtListener
request and stores no document, so the repair job holds no CourtListener token
for it. A named case the fill no longer walks (cert denied, the merits
decided, or a lower court the fill does not join) is listed `not_walked` and
left as it is. It is dispatched rather than swept because which stored
readings a change moves is known only by reading the lower court's entries
again, so the cases come from a comparison a maintainer has read.

`application-reread` is corpus-only as well: it fills the `application_kind_wide`
column (the ask under the widened vocabulary the OT2027 interim pool counts on)
and the `interim_reading` column, the finer interim reading the live application branch stores beside the
registered `disposition` (`fedcourts reread-applications`), on the resolved
application rows the live rotation no longer polls. Each row is re-read from its
newest live-shaped snapshot with the function ingest calls; a NULL is filled,
and a stored value that differs is overwritten and listed in the ledger, since
the same function reading the same snapshot can only differ by a corrected
reading. The registered `disposition` is never written, and no committed
`outcome.json` moves. The statpack's finer interim counts read the column, and
the finer interim pool refuses a rate over any Term with a resolved row left
unread (`finer_unread`), so the apply is what gives a cell scored on the finer
reading its baseline. Dispatched rather than swept for the reason the cert
amicus back-fill is: every poll writes the column on the row it reads, so the
class regrows only where a channel other than the live application branch
resolves a row, and a re-run fills that.

`live-snapshot-restore` writes the content store alone (`fedcourts
restore-replaced-live-snapshots`). A case has one snapshot key per day, shared
by the live channel and the CourtListener refresh; the refresh leaves a stored
live snapshot of the day in place, and this pass recovers a day on which a
refresh's read is the key's current version and the Court's docket is an
earlier one. It lists the versions of every dated snapshot key of each row both
channels have read, and writes the newest live-shaped earlier version back as
the current one; the displaced body becomes a noncurrent version. No index row
and no committed artifact moves. It can only reach a body the bucket still
holds, so it is run inside the noncurrent-version recovery window, and both
modes need a role that may list and read object versions. Dispatched rather
than swept: the refresh leaves a stored live snapshot in place, so the class
does not grow. Each restore takes a CourtListener read off its day's key, so a
case restored on many consecutive days can fall past the refresh's merge-base
lookback and take one whole-docket read on its next refresh.

A scored relabel is half a repair: the labels move there, and the grades taken
under the old label catch up through `regrade-stale`, which recomputes an
evaluator cell's graded fields under the cell's original stamp and rewrites
`evaluation.json`. It exists because the bench's passes rewrite and reopen
outcomes without consulting who has already graded them, so a cell's committed
outcome can move under a committed grade. The write is ledger-only — no blob
push, no pointer move — which is why it runs in its own job holding neither the
corpus role nor the content-store env: a pass that cannot reach the corpus
should not hold the credentials that reach it. What the scoring surfaces make of
the result is the command's contract, not the workflow's: per
[metrics/README.md](../metrics/README.md), a standing moves honestly only
through a grading the supersede-collapse counts, and a bare re-stamp of an
existing `evaluation.json` moves it with a trace only in the ledger's own
revision history. The cells are named in `repair_target`, one
`court/docket/event/run_id/actor` per
line (whitespace-separated, so spaces work as well as newlines), one invocation
per line — a cell three judges graded is three lines, since which judge's
evaluation is rewritten is not a thing to infer. A `dry-run` echoes each command
without invoking it. Every line is matched against the id grammar before
anything runs and a single malformed line refuses the whole list — the input is
maintainer-typed text entering a shell, and a half-applied list is harder to
reason about than a refused one; an empty list is refused too, in `dry-run` as
much as in `apply`. Because one pass runs per dispatch, the follow-through is a
second dispatch rather than a silent second step — which is the point: the
backlog a relabel owes is a maintainer's to schedule.

The full
design — sources, budget boundary, the
corpus/ledger storage split, and the historical corpus — is in
[data-pipeline.md](data-pipeline.md).

A Term walked to its frontier is invisible to every later run, so run-seed's
**manual dispatch** carries `refresh_terms` (blank by default, and blank on every
scheduled window) to re-open past Terms when the pipeline learns to read
something the walk did not capture. It runs `fedcourts refresh-historical
--apply` after the pull and before the loop, so the reset and the re-walk it
implies are one serialized operation under the `corpus-write` lock rather than a
local corpus edit racing a cron window. The reset reaches the remote only through
the loop's checkpoint push, so a failure before the first checkpoint leaves the
upstream cursors untouched. `refresh_streams` picks the numbering sequence: IFP
is ~70% of the probe cost and feeds no scored segment, so the paid stream is the
default.

`refresh_dockets` is the targeted instrument beside it, for when the rows
needing a fresh read are known and enumerated: Term-form docket numbers, one
per line or space-separated (`22-451 23-1234`), re-served and re-ingested
through the walk's own path by `fedcourts refresh-dockets --apply`. Re-opening
a Term to reach a handful of dockets pays for its entire serial range at
~1 req/s; this pays for what was named. It runs in the same slot as the Term
re-open, after the pull and before the loop under the `corpus-write` lock.
**No cursor moves** — a targeted
re-read is not a rewind — so the two inputs are independent and dispatching both
together is coherent: they write the same rows through the same latches, and
neither can undo the other. The numbers are grammar-checked all-or-nothing
before anything runs and the list is capped at 50 — the workflow's own cap,
tighter than the command's `historical.max_probes_per_run`, and sized well
inside what the step's 15-minute bound can serve at that rate, so an oversized
list is refused loudly rather than cancelling the run on a timeout; a list that
large wants `refresh_terms` instead. Like every other writer step here it
pushes its own blob and commits its own pointer, rather than leaving rows it
paid upstream requests for to a walk chunk that may fail before its first
checkpoint.

## Cascade

Every arrow below is a **schedule**, and two are also a **dispatch**, with a
third, the catch-up, that makes up dropped ticks; none is a handoff. No stage tells the next one what to do; each reads committed state and
derives what it owes. That is what makes the whole cascade level-triggered: a
window that failed, a round that was declined, a cron GitHub silently dropped —
each is re-derived next cycle, and nothing has to be re-filed for it.

The two dispatches only move *when* a predict round derives, never what it
works on. A `run-pull` window whose commit added or changed an event record,
or moved the scope manifest (`fedcourts window-forecast-relevance`), starts a
round (`chain-predict`), so a newly opened moment is planned within the hour
rather than at the next fixed slot — and forecast then too when the round
auto-releases, or once a maintainer releases its hold. Every window commits a
corpus pointer, so a window that moved only that, or recorded outcomes,
starts nothing; a change the relevance read misses waits for the schedule. A round
that a cap stopped short of the backlog starts the next one once its own
collect PR has merged (`chain`, which waits up to 40 minutes and gives up
quietly on a draft, an unmerged close or no PR at all), so a backlog drains in
consecutive rounds instead of one per slot. Both are the same input-less
dispatch a maintainer would send, on `main`, with the dispatch App
([security.md](security.md)); both stand down while a promotion PR is ready
— a promotion train candidate or a hand-opened `staging` → `main` PR —
(`fedcourts chain-step`, since the promotion gate's quiescence check fails on
any queued, running or waiting predict round); both are off until the
repository-level `DISPATCH_CHAIN_ENABLED` variable is `true`; and
`run-predict`'s schedule stays as the backstop for a dispatch that never
arrives. `run-evaluate` is not chained: a grading round needs the predictions
it grades to have merged, and its daily slot already follows predict's.

GitHub's scheduler drops and delays ticks under load, so the same
`chain-predict` job also **makes up** a dropped slot (`fedcourts catch-up`,
`fedcourtsai.catch_up`). Every `run-pull` window, whatever started it, asks
about two slots. When the latest pull slot is 40 minutes old and no pull-mode
run of `run-pull` was created since it, the job dispatches `run-pull`
`mode=pull` on `main`, unless the next pull tick is under two hours away (that
window serves it, and two windows within the hour would stack against the
hourly CourtListener ceiling) or a corpus writer waits for the shared lock,
which a dispatch would evict (GitHub keeps one pending run per concurrency
group).
When the latest predict slot is an hour old and no `run-predict` run of any
event was created since it, the job sends the same predict dispatch a relevant
window does, under the same promotion stand-down. A made-up run is created
after its slot, so it serves the slot and no later window dispatches it again.
A late tick that then arrives for a slot already made up skips its pull (the
`slot` job, `fedcourts slot-served`), so a slot costs one window's
CourtListener share. A run's mode is in its title (`run-pull pull`,
`run-pull live`, set by the workflow's `run-name`); a title without a mode is
read as a pull, so an unreadable history makes up nothing. The job lists 26
hours of runs, longer than the widest gap between two predict slots plus its
grace, so the run that served the latest slot is always in view. A waiting
corpus writer is any `run-pull` or `run-seed` run queued for the lock, or any
unfinished `run-repair` run, since run-repair takes the lock per job. The
dispatch App starts `run-pull` for this alone: the `live` and `enrich` jobs
refuse a bot's dispatch. The catch-up depends on some `run-pull` tick
arriving, so it shortens an outage rather than replacing the scheduler; the
schedule-delivery section above is where a total stall shows.

```
daily ×4 → run-seed → walk Terms newest-first, ingest every decided petition
                              └─ checkpointed: corpus-push + pointer commit per chunk
   daily ×4 → run-pull (pull job) → push fresh facts to the corpus
                                 ├─ refresh active cases (oldest-first, budget-capped)
                                 ├─ detect resolution → write outcome.json when the
                                 │  disposition is machine-readable (git ledger);
                                 │  else queue an unrecorded outcome, surfaced
                                 │  per-case on the window's step summary
                                 ├─ route the predict queue (stamp predict_queued_at on
                                 │  a changed case with open forecastable events, unless
                                 │  the docket already looks decided — skipped + surfaced)
                                 └─ derive the evaluate backlog (owed gradings,
                                    beside this cycle's fresh resolutions; both are
                                    reported as counts, and nothing is handed on)
   daily ×12 → run-pull (live job) → push fresh facts to the corpus
                                 ├─ probe supremecourt.gov docket-number frontier
                                 │  → onboard new petitions + applications
                                 │    (per-(Term, stream) cursors)
                                 ├─ re-poll the live cert watchlist (overdue first,
                                 │    then distributed, then recent Terms)
                                 ├─ re-poll unresolved interim applications (capped;
                                 │    substantive + changed + in scope → predict queue)
                                 ├─ detect resolution from the proceedings text
                                 │  → write outcome.json (git ledger); else queue an
                                 │    unrecorded outcome, surfaced per-case on the
                                 │    window's step summary
                                 ├─ route the predict queue (as above)
                                 ├─ derive the evaluate backlog (as above)
                                 ├─ refresh data/schedule/term-calendar.json
                                 │    (once a UTC day after a good read; display
                                 │    only; a refusal keeps the last good file,
                                 │    warns, and is retried next window)
                                 └─ rebuild data/schedule/schedule.json
                                      (display only; a failure warns)
   daily ×2 → run-predict → plan (derive the predict backlog from committed state,
                                 │       build the matrix, render the plan report)
                                 → approval (the review hold: required
                                 │           reviewers release the spend)
                                 → predict[matrix] (artifact per cell)
                                 └─ collect → one PR per run, merged when green (+ a draft for partials;
                                              a facts-only PR when a run lands nothing)
   daily    → run-evaluate → plan (derive the evaluate backlog from committed state,
                                 │       build the matrix, render the plan report)
                                 → approval (the same review hold)
                                 → evaluate[matrix] (artifact per cell)
                                 └─ collect → one auto-merged PR per run (+ a draft for partials;
                                              a facts-only PR when a run lands nothing)
```

Run logging opens no issue on the happy path. A `run-pull` window that ends in
success or failure lands its record on its own **Actions step summary** — the
window × queue counts and the per-case unrecorded-outcome triage list — and the
run history behind it is the reference view of recent windows. A window that
fails or is stopped mid-run (timeout or a human's cancel — the shared lock never
cancels an in-flight run) *also* opens (or reuses, for the same day) a
`pull-log` / `live-log` issue and leaves it open for a human — so an open
run-log issue means exactly "a window broke".

**An open issue is one of exactly three things, and the reader can tell which
from its label.** An **alarm** — `pull-log`, `live-log`, `data-validation`,
`pipeline-health`, `ai-watchlist`, `merits-coverage`, `order-reconcile`, `forecast-coverage`, `withheld-round` — is filed only by a failure, so an open one
always means something needs attention. A run-log alarm is closed by a human
once triaged, and so is the `withheld-round` alarm, which a predict or
evaluate `collect` opens when its secret scan withholds a run's output
(*secret scan did not pass* in the collect recovery table, below); the latched alarms, `data-validation`, `pipeline-health`,
`ai-watchlist`, `merits-coverage`, `order-reconcile` and `forecast-coverage`, also close
themselves when their check is green again, and each closes only the issue it
filed, matched by its fixed title and the workflow bot as author. The
`ai-watchlist` alarm is `run-ops` reading the AI watchlist's corpus check
(`fedcourts ai-watchlist-check`), which the corpus-writer path publishes to
`ops-metrics` beside the validation verdict: it is open while a Supreme Court
docket in the corpus arises from a listed case and is not on the check's
linked list, a listed docket
has gone seven days without a refresh, or the last published reading is more
than two days old; the check's one line is on every ops run's summary.
Nothing supplies a linked list, since no relation ties a Supreme Court docket
to the watchlist, so every such docket alarms and stays open. A check that
has never published does not alarm: the corpus-writer step warns when it
produces no reading. Alarm
labels are reserved for these jobs: a hand-filed issue takes a category
label instead. A **digest** —
`daily-digest` — is filed on the happy path and closed once
read, so the open ones are the unread backlog and nothing more. The
**`agent-feedback` tracker** is the one standing body a job writes to on a
healthy run, by comment rather than by rewrite, and it stays open by design (its
own body says so). Nothing else is an issue: a run's own record is a per-run
artifact — the step summaries, the ops report on its run summary — never a
long-lived body a job rewrites in place. Only the data-validation,
ai-watchlist, discovery-frontier, merits-coverage, order-reconcile and forecast-coverage alarms edit a body, and
each only its own, so that a recurring failure latches onto one thread
instead of spamming new ones. That split is what keeps an open issue worth
reacting to, and it is why an alarm never depends on a later window firing to
stay honest.

To run the predict → evaluate → validate cascade for one case **locally** — off
Actions, over the fixture corpus, offline by default — use `fedcourts
local-cascade` (see [cli.md](cli.md)). It reuses the same engine-runner seam,
registries and record-provisioning seam, so a green local run mirrors a green CI
run.

## ⚠️ The App-token gotcha

Events created with the default `GITHUB_TOKEN` **do not trigger other workflows**
(GitHub's loop-prevention). So every PR that must trigger CI — the collect jobs'
run PRs, the metrics and back-test review PRs — is opened with a **GitHub App
installation token** (`actions/create-github-app-token`), not `GITHUB_TOKEN`.
The rule cuts the other way too, and that is what keeps the operational issues
safe: the run-log alarms, the data-validation and AI-watchlist escalations, the merits-coverage, order-reconcile, forecast-coverage and withheld-round alarms, and the daily digest must
fire nothing, so they ride
the ambient `GITHUB_TOKEN` and never the App's. See `docs/security.md` for the
one-time App setup.

## Authoring or changing a workflow

**Prefer a job or mode on an existing surface over a new workflow file.** GitHub
scopes permissions, secrets, and minted tokens per **job**, so a new job on an
existing workflow is exactly as least-privilege as a new file — a new file adds
surface area without adding isolation. A task earns its own workflow only when it
needs a different *trigger class* (a schedule the repo does not already run on
that cadence, or a dispatch surface of its own) or a different *risk class* (the
agentic fan-outs, the corpus writers). Everything else — a new analysis, a new derived
artifact, a new maintenance sweep — should land as a mode/job on `run-analytics`
(or the closest existing surface), reusing the shared composite actions
(`setup-python-env`, `corpus-readonly`, `corpus-ranged`, `corpus-sidecar`,
`mcp-sidecar`, `configure-git-identity`). A new mode also inherits — and must
preserve — the lane's rehearsability: a branch-resolved environment, any
publish step fenced to `main`-branch runs, and the fenced staging-pointer
forward on any corpus job (the invariants are pinned in
`tests/test_workflow_cell_invariants.py`), so the mode's first run can be a
staging rehearsal rather than its production run.

**Every job runs on the pinned runner image, `ubuntu-26.04`, never a moving alias
such as `ubuntu-latest`.** The image sits under every cell, writer and gate but is
no input to the process digest, so a label GitHub re-points changes the harness
under unchanged digests, and during a phased migration two runs of one workflow
can land on different images. Moving to a new image is a deliberate change: every
job and `PINNED_RUNNER` in `tests/test_workflow_cell_invariants.py` together, an
`integration-test` run on `staging` on the new image, and a freeze-record note.
`test_every_workflow_job_runs_on_the_pinned_runner_image` pins it repo-wide.
Where the pinned actionlint does not yet know the image's label,
`.github/actionlint.yaml` declares that one label, so the linter's runner-label
rule still refuses any other.

**A new job on a workflow that binds an environment waits on the run gate.**
It lists `authorize` in its own `needs` and ends its `if:` with the gate's
guard — `needs.authorize.result == 'success'` and the attempt check — as a
top-level conjunct, parenthesizing its own condition where that disjoins, and
the closing `run-gate` job gains it in its `needs`. The direct need and the
conjunct are both required, not just an ancestry: a condition holding
`always()`, `!cancelled()` or `failure()` runs past a refused gate, and a
re-run of that job alone does not re-run the gate. A job-level concurrency
group that chooses between a shared group and a per-run skip group puts the
guard in that choice, since a group is taken before `if:` is read. A workflow
that gains its first environment gains both gate jobs. `tests/workflow_gate.py`
holds the guard's exact text, and `tests/test_workflow_auth_gate.py` refuses a
job without it.

**A job that runs an agent names no App credential at all.** Every secret a
job names is delivered to its runner when the job starts, whatever a step's
`if:` says, and a process an agent leaves behind lives until the job ends, as
the same user as every later step: it can recover the key, or read a later
step's environment out of `/proc`. The dev App's token carries its bypass of
`main`'s approval rule, so with contents write it could merge any green PR,
and its key mints that token. So an agent job mints no App token of any
scope, names no secret holding `PRIVATE_KEY`, and never hands over the whole
secrets context. A Claude step that needs a GitHub token gets the job's own,
capped by the job's `permissions` block. A lane whose agent output ends in a
PR opens it from a separate job that runs no agent and takes the output as an
artifact: the cell lanes' `collect`, `run-backtest`'s `publish`,
`run-analytics`'s `qp-topic-publish`. Read the agent's bytes, and check them,
before that job mints. `tests/test_workflow_token_holder.py` refuses any other
shape, counting the engine-CLI install, the claude-code and codex actions and
the codex user setup as agent steps.

**A `workflow_dispatch` may declare at most 10 inputs, and the "Run workflow"
form is where the limit bites** — inputs past it are reachable by API but the
UI silently stops rendering them, so a maintainer dispatching by hand cannot
set them at all and a documented input becomes undispatchable with no error
anywhere. Budget the slots: give a family of related operations **one generic
selector** (a choice naming the operation, plus a small number of shared
parameter fields) rather than a bespoke input per operation, which is the shape
`run-repair` carries for the maintenance passes. Validate the combinations up
front and refuse a field the selected operation does not take, so consolidating
costs no strictness. `test_no_workflow_declares_more_dispatch_inputs_than_the_ui_can_render`
pins the cap repo-wide.

**On a workflow that has a `schedule:`, an input gate must be false when the
`inputs` context is empty.** A schedule supplies no inputs, and GitHub compares
the resulting null numerically: `inputs.mode != 'none'` is **TRUE** on every
scheduled window (both sides coerce to `NaN`, and `NaN != NaN`), so a
dispatch-only step gated that way fires on the schedule it was meant to skip.
Two shapes are safe — conjoin `github.event_name == 'workflow_dispatch'`, or
compare against `''`, which null equals under the same coercion. Prefer naming
the value affirmatively (`inputs.mode == 'x'`, or an allow-list membership
test), which is false under an empty context by construction; that also matters
at *job* level, where the gate is what grants the job's credentials.
`test_every_input_gated_step_on_a_scheduled_workflow_is_fail_closed` pins it.

When you add a new `run-*` workflow or edit one, the existing workflows are the
canonical reference — each handles these cross-cutting traps inline, so copy the
pattern rather than rediscovering it:

- **Concurrency is evaluated before the job `if`.** The group is assigned before
  any job condition runs, so a workflow whose runs do not all perform its work
  would put a to-be-skipped run into a shared group and let it evict a real one
  from the group's single pending slot. Every run of the corpus writers performs
  exactly one writer job, which is why they can take the bare `corpus-write`
  group; a workflow that gains an event class it sometimes skips has to give
  those runs a throwaway group instead. Keep every run of a shared-lock workflow
  one that does the work, and the question does not arise.
- **The event payload is frozen; the checkout is live.** A `pull_request` job
  checks out the merge ref — the PR merged into the base's *current* tip —
  while `github.event.pull_request.base.sha` stays pinned at PR creation, so
  diffing the two attributes every commit the base gained since to the PR.
  Diff `origin/<base ref>...HEAD` instead (the `paths` / `cleanup-paths` jobs
  in `ci.yml`); the promotion gate reads its label from the API at check time
  for the same frozen-payload reason.
- **A required check skips with an `if:`, never with a trigger filter.** A
  `paths:` / `paths-ignore:` filter on a trigger leaves the context
  unproduced, and a required context nothing produces keeps the PR pending
  forever — the unattended collect PRs first. A job-level `if:` reports the
  context `skipped`; a step-level `if:` skips the step and lets the job
  conclude `success`; either satisfies the requirement. The corollary is that a
  wrong skip passes silently, so the condition has to fail closed: `ci.yml`'s
  lanes compute the skip in a step *inside* `gate` (a job `gate` depended on
  would, on failing, skip `gate` — and pass it), and each skipping condition is
  a `!=` against a named lane, so a missing output runs the stage (*The CI
  lanes* in [testing.md](testing.md)). That is the same rule as the input-gate
  advice above, applied the other way round: a condition that *grants* (a
  credential, a dispatch-only step) names its value with `==`, so an empty
  context grants nothing; a condition that *skips a check* names its value with
  `!=`, so an empty context skips nothing.
- **`git add data/` aborts when `data/` is absent.** No `outcome.json` is written
  on most runs, so `data/` often does not exist; under `set -euo pipefail` the add
  fails the step before the no-op guard. Stage the always-present pointer
  unconditionally and guard the rest with `if [ -d data ]; then git add data/; fi`
  (see `run-pull.yml`). The same shape lives in run-predict/evaluate.
- **Long-running jobs outlive their credentials.** A GitHub App installation token
  has a hard 1h life and an AWS OIDC session defaults to 1h. A corpus-writer loop
  must therefore stay within that hour, or re-mint the App token before it ages
  out and raise `role-duration-seconds` to cover the run. `run-seed`'s walk takes
  the first path: each window is a bounded chunk (≤40 min; the daily sweep window walks 25
  to fund its trailing sweeps) under one token, so it
  needs no re-mint — a deliberate simplification over a longer walk that would.
  `run-repair`'s OCR pass takes the second: it sits behind other capped steps and
  runs long enough that the opening grants can expire under it, so a fresh App
  token and AWS session are minted immediately before its step, and the trailing
  verdict rides whichever token is newest.
- **The runner is ephemeral, so fixed per-run costs are re-paid every run.** Build
  expensive shared state once per job and reuse it across a loop's chunks rather
  than per chunk.
- **A step that calls a cloud provider can hang far longer than it can fail.**
  `aws-actions/configure-aws-credentials` retries a failed AssumeRole 12 times by
  default, and an unreachable STS endpoint fails each attempt on a multi-minute
  TCP connect timeout rather than promptly — so the default policy outlasts every
  job budget here and the job is killed mid-retry instead of returning an error.
  A window is then spent entirely on hanging, and a `cancelled` result gets
  attributed to whatever the job was *supposed* to be doing. Every call site
  passes `action-timeout-s`; note that a composite action cannot put
  `timeout-minutes` on its own steps, so the action's own timeout input is the
  only bound available inside one. The same question is worth asking of any step
  that talks to an external service: what is its worst case, and is it shorter
  than the job budget?
- **A step-level `timeout-minutes` does not guarantee the step ends.** The
  runner asks a timed-out step to stop; a process tree that ignores the request
  keeps the step `in_progress` until the *job* cap cancels the runner — which
  skips the salvage tail and leaves GitHub no logs to serve, so the failure
  erases its own evidence and spends the whole budget. Where the wedged process
  sits inside a third-party action with no timeout input of its own, the bound
  is a **runner-level watchdog**: a detached shell armed immediately before the
  guarded steps and killed immediately after them (the cells' arm/disarm pair
  around `scripts/engine-watchdog.sh`), which ends the step's own process tree
  — as soon as the cell's required outputs are complete and quiescent, and
  failing that at a deadline, having first captured the runner's state and
  killed the wedged process. Either way a job-cap cancellation becomes an
  ordinary concluded step the salvage path already handles. Ending the step
  means signalling what the runner is waiting on, so the target is found by
  parentage (the runner starts each step as a child of its per-job worker) and
  never by name alone; the worker and listener themselves are refused, since
  signalling those force-kills the job the watchdog exists to save. A
  background process launched in one step survives into the later
  ones — the sidecars rely on the same property — so the disarm half is what
  keeps the killer from outliving its window. And a detached guard can be
  *suspended* by what it guards, so it also has to ask whether the time it
  measured is time it was awake for: a pass that lands long after the one before
  it means the deadline expired unobserved, and a guard in that state reports
  rather than signals (the thaw guard, under *Graceful degradation on limits*).
- **A guard's account rides the step it concludes, so the guard must fire
  first.** A job-cap cancellation destroys every channel that lives on the
  runner: the diagnostics bundle, the disarm step that publishes it, the step
  summary, and the job log GitHub drops. The engine watchdog needs no channel
  off the runner because it acts *before* that cancellation — its fire time
  sits a margin and the completion extension under the engine step's own `timeout-minutes`, which sits under
  the job cap — and acting concludes the step, so the tail that turns its
  marker into a warning, a summary line and a `status.json` field runs. Any
  guard against a cancellation wants the same ordering: guard < step bound <
  job cap, with each gap wide enough for what runs inside it.
- **The CI uv pin and the lockfile format are coupled.** `setup-python-env`
  installs with `uv sync --locked`, which refuses a lock it cannot read as
  current — so a lock written by a *newer* uv than the action's pin fails every
  job that installs dependencies, including the scheduled data runs, and the
  trigger is a local tooling upgrade rather than any dependency edit. The
  devcontainer's uv is not pinned to the same version, so relock with the pinned
  uv, or bump the pin in the same change. `scripts/gate.sh lock` catches the
  drift half of this locally; the version half only shows up in CI.
- **A branch built during a long job must be based on a freshly fetched remote
  tip, not the job's own checkout.** The deterministic writers commit to `main`
  throughout, so a matrix that runs for an hour finishes holding a stale local
  `main`; a branch cut from it carries commits that are no longer on the remote —
  including any merged `.github/workflows/*` change — into the push pack, and a
  token without `workflows` permission has the whole push rejected. `collect-run`
  carries the worked reasoning and the fetch-then-branch shape; copy it in any
  job that pushes a branch it built while other jobs were writing.
- **That branch switch also swaps the source the job is running.** `git checkout
  -B <branch> origin/main` rewrites every tracked file in the working tree,
  `src/fedcourtsai/` included, and `uv sync` installs the project *editable*
  against that tree — so every `uv run fedcourts` after that line executes
  `origin/main`'s CLI, not the ref the workflow was dispatched at. On `main` the
  two are the same file and nothing shows. Off it they are not, and the failure
  is silent in the worse direction: a step passing a flag its own CLI defines
  dies against an older `main`, and the integration scenario that exists to
  catch that reports `main`'s behavior instead — so a `staging` change to the
  contract can never go green, and the promotion freshness gate wants exactly
  that scenario green. Any job that runs the CLI after switching branches must
  pin it first: `collect-run`'s `Pin the CLI to this checkout` step copies
  `pyproject.toml`, `uv.lock`, `README.md`, and `src/` to `$RUNNER_TEMP`, syncs
  there, and exports the absolute path the rest of the step calls. A shape test
  fails on a bare `uv run fedcourts` reappearing in that composite.
- **A GitHub API call has no retry unless you give it one.** The calls that
  route through `gh_retry` are the ones that keep the run *record* — the ops
  report's collection calls, the data-validation and AI-watchlist escalations,
  run-backtest's result comment,
  the per-day `pull-log` / `live-log` alarms, the seed guard. They are
  bookkeeping about a run rather than the work, which is what makes a lost one
  hard to notice. Outside that list a bare call is fine and a repo-wide rule
  would be one nobody could keep — the collect jobs' own PR plumbing and
  ci.yml's label read are not on this surface. A transient 5xx costs something
  the run never earned, and what it costs depends on the site, so read yours: on
  the run-ops steps and the guard's clear-the-incident path a blip reddens a run
  that did its work; on the alarms
  (which only fire on an already-failed window) and the back-test comment
  (`continue-on-error`) nothing turns red and the
  *record* is what goes missing.
  `gh` also sets no client-side request timeout, so a stalled connect hangs to
  the job's kill with nothing written.
  Wrap each call in `gh_retry` (`scripts/gh_retry.sh`, sourced where a checkout
  exists and no agent has run in it; copied inline — a test pins the copies
  identical — wherever sourcing is unavailable or unsafe, which here means the
  steps that must fire even when the checkout failed), and give the step a
  `timeout-minutes` that admits
  the retries — three attempts at `timeout 30` plus backoff is 105s per call.
  A call that routes through `agent_feedback.py`'s runner carries the bound
  already: that module's default `GhRunner` applies the same three attempts at
  the same 30s cap to every `gh` call it makes, so the `post-issue-comment`,
  `post-agent-feedback`, `post-withheld-alarm`, `merits-coverage-alarm`, `order-reconcile-alarm`, `coverage-verdict-alarm`, and `daily-digest --post`
  commands — the plan report each non-empty
  predict/evaluate round posts before the review hold, the collect job's stall
  and secret-scan reports and its withheld-round alarm, the flag roll-up latch itself, and the daily digest's
  issue creates — are covered at
  the seam, and a new caller of it inherits the bound rather than adding a copy.
  `authz.py`'s collaborator-permission lookup carries the same bound in its own
  default lookup, because a fail-closed decision makes an unretried call worse
  than a lost record: a blip at check time reads as `"none"` and refuses a
  legitimate actor, and an unbounded stall hangs the caller. That is
  the seams' coverage, not Python's: a `gh` call made anywhere else in the
  package is as bare as an unwrapped shell one. Budget for it the same way —
  105s per call, against whatever cap the calling step or job carries.
  Retrying never changes what a failure *means*: exhaustion returns non-zero
  (raises, on the Python side; at the authorization lookup, the fail-closed
  `"none"` any error yields, on which the command still exits non-zero — a
  sustained outage still refuses), so a record that never lands still
  fails its run loudly, exactly as an unretried call would. What the retry
  buys is that a blip does not decide it.
- **Shape a retried lookup so its failure cannot read as an empty result.**
  Most of these lookups feed a find-or-create, so an empty `num` reads as "no
  issue yet" and opens a duplicate thread for the same broken day.
  Never let
  a retried call be a non-final element of a pipeline: filter with `gh`'s own
  `--jq` inside the same command, or assign the output and filter the variable.
  Either way `set -e` stops the step on the command itself. Note the limit of
  that — it narrows the dependence from errexit *and* pipefail to errexit
  alone; with `set -e` off the empty result still reaches the branch.

Validate any `.github/` change locally with the linters CI enforces (see the
local gate in [AGENTS.md](../AGENTS.md)), and run the **`workflow-reviewer`**
subagent (`.claude/agents/workflow-reviewer.md`) on the diff before pushing — it
runs those linters and reviews for what they miss (the security model and the
logic-in-tested-Python convention above).

## Promotion: staging → main

Code and config land on `staging`; `main` is the official pre-registration
record and takes code only in reviewed **promotion batches**. Data never waits
on promotion: the deterministic writers (pull, seed, live) and the data-run
collect PRs land on `main` directly. The one non-data change that skips a
promotion is a record fill, a reviewed `record-fill/…` PR that fills
freeze-record placeholders `main` already holds; like a promotion's record
commit, it makes the next cut wait for the sync, and a candidate already cut
may conflict with it (*Pending registrations* in
[process-version.md](process-version.md)).

Why the indirection: two classes of bug are invisible to per-PR CI but caught
by an integration pass over real infrastructure — a workflow that is never
invoked, and a workflow-file change that reaches `main` mid-matrix and changes
what a running fan-out's later jobs execute (the collect-recovery section
below describes the damage). The promotion gates target exactly those two.

The mechanics:

- **Feature PRs target `staging`** (AGENTS.md), and the routing is enforced:
  `main`'s required checks are exactly `gate`, `paths`, `promotion-gate`, and
  **`main-base`**. `main-base` is the merge-routing jail — it runs, and fails,
  only on a PR to `main` whose head is not `staging`, a promotion train
  candidate (`promote/…`), or a non-feature
  lane (the collect run branches, the maintainer's cleanup sweep, the
  metrics-refresh, cert-backtest, merits-backtest and salience-replay PRs,
  the qp-topic labeling runs' `qp-topics/refresh`,
  `qp-topics/applications-refresh` and `qp-topics/petition-dockets-refresh`
  PRs, the side coder's
  `merits-alignment/side-codes` PR and the frozen fit's
  `merits-alignment/fits` PR, the case-summary lane's
  `summaries/refresh` PR, the big-case board's
  `metrics/big-cases` PR, the contest forecast's `contest/forecast` PR and the
  update history's `metrics/public-updates`
  PR), or a `record-fill/…` PR, which the `paths` jail holds to in-place fills
  of freeze-record placeholders `main` already carries (*Pending
  registrations* in [process-version.md](process-version.md)); on those
  legitimate lanes it reports `skipped`, which satisfies the requirement. Its
  definition lives in `main`'s own ci.yml, so the context reports on every
  lane into `main` (docs/security.md inventories this).
  Rulesets cannot constrain a PR's source branch, which is why the routing
  lives as a check at all, and why the check deters mistakes while the human
  merge is what catches sabotage: a PR that edits ci.yml runs the edited
  definition. Dependabot targets `staging` for the same reason. The `staging`
  rulesets require a pull request plus the status checks that can report
  on a staging-targeted PR — `gate`, `paths` and `staging-base`, which holds
  any dev App PR into `staging` to the head `main`; `main`'s other two,
  `promotion-gate` and `main-base`, key on a base of `main` and are always
  `skipped` here — and, in `staging: code owners`, a code owner's review, with
  stale approvals dismissed on a new push, on a PR touching a path
  `.github/CODEOWNERS` names, which the dev App bypasses for pull requests so
  the sync lands unattended; `staging: require PR` has the
  **repository admin
  role as its sole bypass actor** — a
  required-checks rule blocks direct pushes of commits that carry no passing
  check runs, so the admin role is the only identity that can push to it
  directly — a role the agent account does not hold; `AGENTS.md` carries
  the discipline rule for a session that holds the maintainer's credentials
  instead. Neither GitHub App bypasses `staging`'s required checks: the
  scheduled `sync-staging` workflow holds a write token to it but opens an
  ordinary PR that must satisfy them, passing only the code-owner review by
  the dev App's bypass, and `promote` itself performs no write at all.
- **Scheduled sync.** `staging` never owns data, so it falls behind `main`
  as the writers and bot lanes commit there. The `sync-staging` workflow
  merges `main` into `staging` daily by opening a PR and merging it, with the
  dev App's own merge call, once the staging checks pass — gated like any
  other change; the code-owner review, which a sync carrying a registering
  promotion's registry stamp would otherwise wait on, is the one rule it
  passes by bypass (docs/security.md). Syncing on a schedule rather than at batch time is what keeps the
  cost off the promotion path: the same merge done at promotion moves
  `staging`'s head, and integration freshness is per-SHA, so every scenario
  would have to be re-dispatched for a merge whose content is
  already-gated main history joined with already-gated staging history.
  `promote` still checks the ancestry, and still prints the manual
  merge-and-push commands for the maintainer's admin bypass — the escape
  hatch for a conflicting sync the schedule could not land on its own. A
  promotion train candidate never holds the sync back: its head is a frozen
  branch, so a sync cannot move it, and staging keeps taking `main` while the
  candidate waits for review. Only a hand-opened `staging` → `main` PR, once
  ready for review, defers the sync, since there the head *is* `staging`.
  After a promotion merges, `main` holds a merge commit `staging` lacks; the
  next sync brings it over, and a dispatch of the train cuts the next
  candidate only once it has — when `main` holds nothing staging lacks beyond
  the writer lanes' own commits (`data/`, `metrics/`, the corpus pointer), which arrive every
  few hours and never ride staging. **Ordering:** `schedule` and
  `workflow_dispatch` both read the file from `main`, and the `prod`
  environment is `main`-only, so an edit to `sync-staging` takes effect only
  once it promotes.
- **Two gates, one definition.** `scripts/promotion-gate.sh` checks
  *quiescence* (no run-predict / run-evaluate / run-backtest fan-out in
  flight — no unfinished run of any of the three, a round parked on the review
  hold included), *provenance* (a `promote/` head must sit on staging's
  first-parent chain — a cut of staging, which is also what
  `promotion-record` requires of the merge's second parent) and *freshness* (every
  required integration scenario green at exactly the head being
  promoted, dispatched from that head's own ref — one green `scenario=gate`
  run, which succeeds only when every
  matrix leg and its collect job does, satisfies all twelve required runs at
  once, engine-smoke and engine-actions-smoke counted once per engine each),
  and the *process registry* (Step 0 of a process move, on every batch: the
  head's registry must exist and load; a batch carrying anything pending
  needs `main` to declare merge-stamped instants; no digest the batch holds
  pending may already stamp a committed cell on `main`; every enabled actor's
  digest at the head must be registered, under a label of the actor's own
  population; each predictor keeps at most one
  open window, a pending close counting as a close; the batch carries at most
  one label new to `main`, with no `prereg/` tag yet; no boundary name may
  repeat; nothing may already sit pending on `main`; and no row `main` has
  stamped may change, go or move, nor any evaluator digest's blessing labels
  lose `main`'s prefix, save a pending close on a window no live predictor
  computes, a blessing that left the fleet, and a revocation of a closed
  window dated at or after the head — `fedcourts
  registry-gate`, read from git alone, so both call sites check out full
  history with tags).
  The `promote` dispatch runs
  it as pre-flight, the registry stage before freshness since it needs no
  dispatch; the promotion train reads each stage live on every tick; ci.yml's
  `promotion-gate` job runs it as a required check on the promotion PR, with
  the PR's head ref (`staging` or the candidate's `promote/<date>`; the script
  refuses any other name).
  Re-run that check right before merging — quiescence is point-in-time (the
  train re-fires it by a body edit when it alone stands red). `all` then
  prints what the batch changes for the optional admin-read `contexts` stage,
  an informational line that never fails it (next).
- **The admin-read `contexts` stage is optional, always.** `contexts`
  (*Adding a required status check*, below) needs an admin-read token no CI
  job holds, so it runs by hand, as a one-off read when the maintainer wants
  one. No promotion requires it, no owed list carries it, and no promotion
  waits on its result; the one-time setup procedures that name it still do.
  What it guards drifts when a setting is changed by hand, which is when a
  one-off read is most useful, or when a batch changes what the settings are judged against: a workflow
  (the required jobs, and every environment a job names, which GitHub creates
  unprotected), the gate script, `required_checks.py`, `ruleset_checks.py`,
  `environment_checks.py`, or the corpus-check approver it checks against
  (`config/corpus-check.yaml` and `corpus_check.py`, which parses it).
  `promotion-gate.sh all` ends with a `contexts-due` line naming any such
  path (`fedcourts contexts-due`), and the promotion PR's generated block
  repeats it. The line is a path match, not a finding, and asks for no run:
  most batches touch a workflow, and a workflow edit that changes only
  steps moves nothing the stage judges. In a workflow file it judges two
  things. The first is the contexts `main` requires: on a workflow that
  produces one, a change that renames, deletes or fails to parse the file,
  changes its `on:` trigger or filters, or changes a required job's id or
  `name:`, gives it a matrix or an expression-valued name, or removes it (a
  required context nothing reports hangs every PR into `main`, the
  unattended collect PRs first). The second is the first reference on `main`
  to the `review` or `review-auto` environment, which the stage checks only
  once a workflow names it; the other environments it judges are checked on
  every run, and an environment it does not know is not judged at all. A
  one-off run is `scripts/promotion-gate.sh contexts` with your own token: before a merge
  for what it reads from the checkout, and once the promotion has merged
  for workflow changes, since it reads `main`'s own workflows; the line
  says which applies.
- **The engine-smoke skip, and how far it reaches.** Waiving the six
  token-spending engine runs costs every piece of evidence that real engines
  still run at the sha being promoted: that a cell completes in the production
  posture (engine-smoke), and that each engine's own invocation block is still
  accepted by the surface receiving it (engine-actions-smoke) — the second
  being the class an action version bump breaks, silently, on the very
  promotion that carries the bump. Both families leave together, and must: the
  whole-suite acceptance the skip unlocks is decided before the required set is
  read, so keeping one family required while accepting an `offline-gate` run —
  which ran neither — would satisfy that requirement without exercising it.
  Unsound, not stricter. What dispatching costs by default changes nothing
  about what the gate asks for: every gate surface starts from the full
  required set, and only the three acts below narrow it.
  - **A batch that cannot reach a cell waives itself.** ci.yml's
    `promotion-gate` job — the required check — classifies the batch, the
    three-dot diff of the head over `main`, with `main`'s copy of
    `scripts/cell_reach.py`, never the batch's own. The verdict is *inert*
    only when every changed path is on its allow-list of paths no cell runs:
    prose (the docs lane's), `data/`, `metrics/`, `tests/`, the gate and lane
    scripts, the configs of the train and the corpus-check lane, and the
    `src/` modules no cell path imports — the promotion gate
    and train, the settings checks, the metrics and public-update writers and
    the predict chain's dispatch decision (a test pins that nothing in the
    package but `cli.py` and the other listed modules imports one, and that no
    script or workflow names one; the cell workflows' own commands reach
    none). Everything else is *engine*: the
    workflows and composites under `.github/`, the pinned engine CLIs under
    `engines/`, the prompts, `config/predictors.yaml` and `config/evaluators.yaml`,
    `pyproject.toml` and `uv.lock`, the schemas, every other `src/` module
    (`pricing.py`'s default models, provisioning, retrieval, the MCP code,
    the round planners' spend arithmetic and `cli.py` among them), every other script, any agent instruction or config
    path at any depth, and any path new to the tree. So does every doubt — an
    empty diff, a symlink, a diff git cannot compute, a `main` with no
    classifier. An inert verdict drops the six for that batch, and the
    promotion train dispatches `offline-gate` for it rather than `gate`.
  - the **`promote:skip-engine-smoke` label** on the promotion PR drops them
    from the required check for that batch whatever the classifier says —
    the maintainer's risk call on a batch the allow-list does not cover, such
    as a head that moved after a green `gate` run where what the move added
    cannot reach a cell (*When the head moves after a green `gate`* in the
    operator's path below). The **`promote:require-engine-smoke` label**
    demands them whatever the classifier says, and wins over the skip label
    too. `main`'s ruleset still has no bypass for the check itself (the data
    App's deterministic writers are its only bypass actor), so the labels and
    `main`'s classifier are the whole of the discretion: every other gate
    stays strict, and only a promotion changes what the classifier waives.
  - `promote`'s **`skip_engine_smoke` input** drops all six from that
    dispatch's freshness check and accepts a token-free `scenario=offline-gate`
    run as whole-suite evidence. It buys a cheap answer to *is anything else
    missing* before paying for them, and decides nothing about the merge.

  The labels are read from the API when the check runs, not from the event
  payload, so the documented practice — re-run `promotion-gate` immediately
  before merging — picks them up without `labeled`/`unlabeled` on ci.yml's
  trigger, which would re-run the whole suite on every label edit to every PR;
  a label read that fails leaves the check strict, since it could hide the
  require label. A waived run says so three ways: the gate script names the
  dropped entries in its log, and the check annotates the PR and writes why
  it waived — the label, or the classifier's verdict — and what was traded
  away into its run summary, so a batch that merged without real-engine
  evidence is legible as such from the promotion's own record.
- **The promotion train.** `promotion-prep` runs on the maintainer's
  dispatch, which alone cuts, and hourly (:26), and takes one step per tick, decided by the tested `fedcourts
  promotion-train-step` (`src/fedcourtsai/promotion_train.py`), from a
  **frozen candidate** rather than from `staging` itself: a branch
  `promote/<UTC date>` (`-2`, `-3` … when the date is taken) cut at staging's
  tip and never moved again, with a PR from it into `main`. Staging keeps
  taking merges and syncs while the maintainer reads the batch, and neither the
  integration evidence nor the approval — both bound to one SHA — is
  invalidated by them. **Only a dispatch cuts**: the maintainer closes a batch
  by running `gh workflow run promotion-prep.yml --ref main`, and the schedule
  carries the candidate from there. With none open, a scheduled tick reports
  in its run summary whether a batch is ready to cut and cuts nothing. A
  dispatch whose cut cannot happen yet — a candidate already open, the last
  promotion not yet synced, nothing to promote — takes the step a scheduled
  tick would and names the reason; the request is not remembered, so dispatch
  again once it clears. A re-run of a dispatched run is a dispatch too, and
  cuts at staging's tip as it is then. GitHub keeps one pending run per
  concurrency group, so a dispatch queued behind a running tick is cancelled
  if the schedule queues after it: a dispatch that shows as cancelled cut
  nothing, and is sent again. The steps, at most one per tick:

  | step | when | does |
  | --- | --- | --- |
  | cut | the tick is a dispatch; no promotion PR open; staging holds `main`'s last promotion merge, and since their merge-base `main` changed nothing outside the writer lanes' paths (`data/`, `metrics/`, the corpus pointer) — so staging is synced with every promotion and its record — while staging changed something; no `promote/` branch already sits at staging's tip | create the branch at the tip (dev App) and open a **draft** PR into `main`, the batch in its body |
  | dispatch the gate | no dispatched integration run of any title at the head and ref yet (queued, running or concluded), the registry gate passes, and the train is under its daily dispatch cap | `integration-test` `scenario=gate` at the branch — `offline-gate` when `main`'s classifier calls the batch cell-inert or the `promote:skip-engine-smoke` label is on, never under `promote:require-engine-smoke` (*The engine-smoke skip* above) — (dispatch App), **once per head** |
  | mark ready | green evidence at the head: the `gate` run succeeded (with the smokes waived, an `offline-gate` run), or the promotion gate's freshness stage passes there — per-scenario runs a maintainer dispatched count | mark the PR ready, request the approvers' review, refresh the body — the edit re-fires `promotion-gate` |
  | re-fire | approved, quiescent, registry clean, freshness passing, every other required check green, `promotion-gate` red or missing — at most three times after the approval, then report | refresh the body, which re-runs `promotion-gate` |
  | merge | an approver in `config/promotion-train.yaml` approved **exactly this head**, no change requested since (every page of the reviews), GitHub reports the PR mergeable, every required check green, the registry gate clean and no fan-out in flight, read live | merge with a **merge commit**, pinned to the head (dev App), after re-reading the PR, the reviews, quiescence and the registry just before the call |
  | wait / report | anything else: the gate running, checks pending, mergeability not yet computed, a fan-out in flight, approval pending; or a human must act — the gate failed, an integration run the train does not recognise sits at the head, the candidate conflicts with `main`, changes requested, the registry refuses, the daily cap is reached | refresh the body's status line |

  The body is the batch as before — the feature PRs and syncs, each feature
  PR's effect-check handover note (`fedcourts promotion-body`), any commit
  that reached staging with no PR, the freeze-record placeholders the merge
  owes — plus the gate's stages at the head and the train's latest step. The
  train owns the block between the markers and rewrites it only when its
  content moves (every body edit re-runs CI); prose outside the markers is
  the maintainer's. **The maintainer's approval of the frozen head is the
  merge decision; the train executes it.** Merging by hand at any point is
  still fine (merge commit). Requesting changes stops it at that head;
  returning the PR to draft after the train marked it ready parks it there;
  closing it stops it at that staging tip — the branch is never deleted, so a
  branch already at the tip means the tip was cut (reopen the PR, or open one
  from the branch, to put it back on the train), and the next candidate waits
  for staging to move and a dispatch. A hand-opened `staging` → `main` PR
  makes the train stand aside until it merges or closes; so do two candidates at once
  or a `promote/` PR whose name the train would not have cut.

  **Cost.** One paid `gate` suite per candidate — three engine-smoke cells
  plus three boot probes, about $1.90 of staging's engine keys as measured
  ([budget.md](budget.md)), with no review
  hold and outside the auto-release budget. The dispatch is refused while
  *any* dispatched integration run sits at the head, whatever its title, so a
  title the candidate's workflow renders differently can never read as "no
  run yet"; a failed, cancelled or unrecognised run is reported in the body
  and **never re-dispatched**: re-run it (`gh run rerun <id> --failed`, which
  turns the same run green in place), dispatch the per-scenario runs the
  freshness stage accepts, or close the candidate. Across candidates the
  train starts at most `max_gate_dispatches_per_day` suites a UTC day
  (`config/promotion-train.yaml`, code-owned spend authority like the review
  hold's caps); at the cap it reports and names the command. With the
  repository-level `DISPATCH_CHAIN_ENABLED` switch off, the train dispatches
  nothing and the body names the `gh workflow run integration-test.yml --ref
  promote/<date> -f scenario=gate` command instead.
- **By hand.** `promote` remains the read-only pre-flight for promoting
  `staging` itself: dispatch it; it gates and prints exactly what is still
  needed — the sync commands when staging is behind, the scenario dispatch
  commands when freshness is unmet, or, when green, the `gh pr create` command
  for a hand-opened promotion PR. The workflow performs no write itself. Merge
  promotions with a
  **merge commit**, never squash — `staging` and `main` must share history or
  every later sync re-merges rewritten commits.

The full path of a change, operator's view:

1. Branch off `staging`, work, run the relevant gate stages and reviewers,
   open the PR against `staging`; review and merge. The change is now staged
   but **not live** — production jobs execute from `main`.
2. When the batch is what you want to promote, dispatch the train: `gh
   workflow run promotion-prep.yml --ref main`. That tick cuts a
   `promote/<date>` candidate at staging's tip and opens its draft PR; the
   hourly ticks then dispatch the integration `gate` at it and, once that is
   green, mark it ready and request your review. After a promotion, dispatch
   once the sync has landed — before then the dispatch reports that it waits
   for the sync and cuts nothing. Leave `docket` empty on any dispatch of
   your own: the run-time case resolver self-resolves on the seeded staging
   slice as it does on production (the staging-corpus runbook in
   [security.md](security.md) says which cases the slice holds).

   **The dispatch chain stands down by itself.** Quiescence fails on any
   queued, running or waiting `run-predict`, and a chained round can start at
   any pull window. Both chain jobs dispatch nothing while a promotion is
   about to merge — a candidate that is ready *and* approved at its head, or
   a hand-opened `staging` → `main` PR that is ready — so a candidate waiting
   days for review does not stop the chain, and once approved the train finds
   a gap between scheduled rounds and merges in it. For a longer
   quiet window, set the `DISPATCH_CHAIN_ENABLED` variable to `false` — which
   also stops the train dispatching its `gate` — and restore it after the
   merge.
3. Read the candidate PR: the batch, its stated effect checks, the gate's
   stages. Approve it to promote; request changes or close it to stop. The
   train picks the suite itself at the first tick after the cut: the
   token-free `offline-gate` for a batch `main`'s classifier calls
   cell-inert, the paid `gate` otherwise (the dispatch's line in the body
   says which, and why). The labels (*The engine-smoke skip* above) do two
   different things depending on when they land. On the draft before that
   tick — the cut's tick opens it, the next one dispatches —
   `promote:skip-engine-smoke` makes the train dispatch `offline-gate` for a
   batch the classifier calls engine-relevant, and
   `promote:require-engine-smoke` makes it dispatch `gate` for one it calls
   inert. After a paid `gate` failed for an engine-side reason on a batch you
   judge cell-inert, the skip label lets you dispatch `offline-gate` at the
   candidate yourself (`gh workflow run integration-test.yml --ref
   promote/<date> -f scenario=offline-gate`); the train and the required
   check both accept that run under the label.
4. The train merges at the next tick on which everything holds (or merge it
   yourself, with a merge commit). Its body says what it waits for.

   **Promoting `staging` by hand instead.** Dispatch `promote`; if it asks,
   run the sync — dispatch `sync-staging` and let its PR land, or, if that PR
   conflicts, run the printed commands (your admin-bypass push) — then
   re-dispatch. **Mark the promotion PR ready before any integration
   dispatch**: open it (`gh pr create --base main --head staging --draft …`)
   and mark it **ready for review**, which stops the syncs that would
   otherwise move the head under the per-SHA evidence the next step pays for —
   a sync PR already open and armed still auto-merges, so let it land (or
   close it) first. Then dispatch `gh workflow run integration-test.yml --ref
   staging -f scenario=gate` at the post-sync head — **once per batch, at the
   head the batch will actually promote**, since freshness is per-SHA and a
   head that moves afterwards discards the evidence and not the spend — and
   re-dispatch `promote`. An `all` run is not evidence, however green.
   Everyday dispatches want the default instead: `gh workflow run
   integration-test.yml --ref staging` with no `scenario` runs the token-free
   `offline-gate` suite.

   **When the head moves after a green `gate`** (a hand promotion only — a
   candidate's head never moves). The gate's rule is
   mechanical and does not read the delta: the green `gate` run sits at the
   old sha, so at the new one nothing satisfies the twelve, and the choice is
   to re-dispatch `gate` or to dispatch `offline-gate` at the new head. Where
   the whole batch is cell-inert the required check accepts the second on
   the classifier's verdict alone; otherwise it takes the skip's **two acts**
   — `promote -f skip_engine_smoke=true` for the pre-flight, the
   `promote:skip-engine-smoke` label on the promotion PR for the required
   check. The second course is
   a risk call, not a shortcut, and it is the maintainer's to make on the
   delta the head move introduced: where that delta cannot reach a cell — a
   data commit the sync brought over, docs, analytics — the engine evidence
   from the earlier sha is the maintainer's inference, which the gate does
   not check and the label is the record of. Where the delta touches cells,
   engine CLIs, engine actions or the invocation path, re-dispatch `gate`:
   that is precisely the evidence the skip trades away, and an action version
   bump is the class it breaks silently (*The engine-smoke skip* above).
5. On the promotion PR, now ready, its `promotion-gate` check re-verifies
   quiescence, provenance and freshness. The body already lists the batch's
   **stated effect checks** — what should be true once it is live and the
   command that shows it — gathered from the feature PRs' handover notes
   (AGENTS.md asks each for one), and names any PR that left none, and names
   what the batch changes for the optional admin-read `contexts` stage;
   write the missing checks, and any narrative, outside the generated block. On a hand
   promotion, edit the body once after the integration run is green to
   re-fire `promotion-gate`, re-run the check right before merging, and merge
   with a **merge commit**; the train does both for its candidates. The
   `promotion-record` workflow then tags the merge commit
   `promotion/<YYYY-MM-DD>` (`-2` for a same-day second batch — the *Tags*
   subsection below), stamps any process registration the batch carried —
   the label's counting instant, its bless moments and window edges, at the
   merge's committer time, with `prereg/<label>` on the merge
   (docs/process-version.md, *Freezing*) — fills the closed-key placeholders
   the merge added, and comments on the PR with whatever it left for a maintainer — free-text
   placeholders, and stale ones an earlier merge carried. A merge it refuses
   (a hand-written fill that rewrapped the prose around a landed
   placeholder, say) opens a `promotion-record-log` issue. If that merge carried a registration, its
   rows stay pending — never stamp them by hand: fix the cause and re-dispatch
   `gh workflow run promotion-record.yml --ref main -f merge=<merge SHA>`.
   Until the stamp lands, Step 0's pending-on-`main` check refuses every later
   promotion. With no registration carried, the tag and fills are the
   maintainer's by hand. A run that failed after pushing its tags — `main`
   advanced under all three attempts, or the job was cancelled — leaves the
   tags on the merge with no record commit; re-dispatch it with
   `gh workflow run promotion-record.yml --ref main -f merge=<merge SHA>`,
   which adopts the tags and pushes the record. Live on the next workflow
   run.
6. Run that stated effect check and record what it printed. A promotion
   changes code, not state, so until something executes the check a batch that
   changed nothing is indistinguishable from one that worked. Mind the timing:
   an effect visible only in produced output cannot be checked until the next
   run of the job that produces it, so a check that comes back empty before
   then reads *not yet*, not *didn't work* — say which you saw. A check that
   has to wait days for that run is handed to a scheduled routine that runs
   it on the day, comments the result on its issue and closes it on the
   stated criteria, rather than held open by a session (AGENTS.md, *A check
   that has to wait*).

One-time setup (maintainer): create the branch from main (`git push origin
main:staging`); add the `staging: require PR` ruleset — require a pull
request plus the checks that can report on a staging-targeted PR (`gate`,
`paths` and `staging-base`), leave approval of the most recent push off (it
asks an approval of every PR), **repository admin role as the only bypass
actor** — and the `staging: code owners` ruleset — require review from code
owners and dismiss stale approvals on new commits, most-recent-push approval
off, bypass the admin role always and the dev App for pull requests
(docs/security.md inventories both); add the `main: require approval` ruleset, whose one approval
comes from the `maintainers` team and whose bypass is the dev App and admin
role for pull requests and the data App always (docs/security.md, *Branch
protection*); and add `promotion-gate` — and, once the *Adding a required
status check* procedure below clears it, `main-base` — to `main`'s required
checks alongside `gate` and `paths`. Each reports `skipped`, which satisfies
the requirement, on every PR it does not gate; requiring a context before its
producing job reaches `main` strands every unattended collect PR, which is
what the procedure's ordering prevents. For the promotion train, **in this
order**: (1) the two `promote:` branch rulesets over `promote/**` and every
casing of the prefix (creation by the dev App alone; no update, force-push or
deletion but by the admin role), the `case variants: restrict creation`
ruleset, and
`scripts/promotion-gate.sh contexts` green with an admin token; (2) only then
`promote/*` added to the `staging` environment's deployment branches —
before the creation ruleset holds, any write holder could push a
`promote/x` branch whose own `on: push` workflow binds `staging`; (3) the
dev App checked to hold no Workflows permission, the dispatch App's Actions
write (already granted), and `config/promotion-train.yaml` naming the
approver and the daily dispatch cap (docs/security.md carries each, and the
non-admin push checks that confirm the rulesets). Close any draft `staging` →
`main` PR left open, or the train stands aside behind it.

The `staging` *deployment environment* the freshness runs deploy to
(deployment branches restricted to `staging` and `promote/*`, the read-only and staging
read-write role trusts, per-environment engine keys) is separate wiring,
described in docs/security.md.

### Tags

Tags on `main` record the project's public reference points, in three
namespaces. What makes the record trustworthy is the ruleset's
update/deletion block on these namespaces, not the tag's object type — so
for `promotion/` and `results/` an annotated tag is preferred (for the
message and date it carries) and a lightweight one is acceptable. A
`prereg/` tag is annotated, and not merely by preference: the
`promotion-record` writer writes the pre-registration record into the tag
message, from the message its plan computes (docs/process-version.md), so the
message is load-bearing there.

- **`prereg/<label>`** — a label's pre-registration point: the promotion
  merge that carried its registration, which also fixes the label's instants,
  tagged by the `promotion-record` workflow with the message its plan
  computes (docs/process-version.md carries the procedure). The tags of labels
  frozen by hand under the earlier rule sit on their freeze commits, and the
  freeze record in docs/freeze-record.md states each placement:
  `prereg/proc-v4` sits on the promotion merge that carried its freeze commit,
  and `prereg/proc-v8` on a correction commit, because that label has two
  freeze commits and neither one's tree states the blessed digests and the
  instant together. The namespace blocks moving any of them.
- **`promotion/<YYYY-MM-DD>`** — a staging→main promotion merge commit,
  named by the merge's **UTC** date; a `-2` suffix distinguishes a second
  batch merged on the same UTC date. The `promotion-record` workflow creates
  it as an annotated tag under the data App right after the merge
  (docs/process-version.md, *Pending registrations*), with the message its
  plan computes, and refuses to replace a tag another object already holds.
- **`results/<term>-<milestone>`** — a `main` commit whose tree carries a
  published metrics refresh and the write-ups quoting it, e.g.
  `results/ot2026-longconf`.

`promotion/` tags, and the `prereg/` tag of a label the merge stamps, are
created by the `promotion-record` workflow; a `results/` tag and any tag the
workflow refused to write are the maintainer's. Three tag rulesets hold the
record (docs/security.md, *Branch protection*): one blocks update and
deletion on all three namespaces — a movable pre-registration marker defeats
its purpose — and two restrict creation, `promotion/**` and `prereg/**` to the
data App and the admin role, every other tag to the admin role alone, so no
other credential can plant a canonical name ahead of the workflow. The
promotion gate's `contexts` stage checks all three are present and active.

**The release manifest.** `docs/releases.json` lists every results release,
newest first, one entry per `results/` tag: its `slug` (the site's
`/results/<slug>` path), `label`, `tag`, `published` date, a one-line `covers`
description for a lay reader, the repository paths of its public `summary` and
its `audit` write-up, and the DOIs of its Zenodo dataset record (`data_doi`)
and of the code it cites (`code_doi`), each null until it exists. fedcourts.ai
reads the manifest from `main` and each release's summary from that release's
own tag, so tagging a release is all it takes for the site to publish it, and a
published page stays fixed to its tagged text while the list grows. An entry
whose tag does not exist yet is shown there as upcoming, so add one only once
announcing the release is intended.

The manifest is a reviewed file like the documents it lists, not data: it rides
`staging` and reaches `main` in a promotion, never by a writer. So a release's
entry goes in **the release's own pull request**, beside its filled documents,
and is promoted with them before the tag is pushed; the tag then sits on a
commit whose manifest already names it. `ReleaseManifest` in
`fedcourtsai.schemas` holds its rules — URL-safe, unique slugs; each tag
`results/<slug>`, so a page's address and the tag its text is read at name the
same release; unique labels; newest first; Markdown paths under `docs/`; DOIs
written bare — and `tests/test_release_manifest.py` checks the committed file
against them, and that each entry's summary and audit write-up exist at its tag
where the checkout has the tag, or in the working tree where it does not (CI's
shallow checkout fetches no tags).

### Engine CLI updates

The engine CLIs every cell, smoke and labeler runs — Claude Code, Codex and the
Gemini CLI — are pinned once each, in `engines/<engine>/` (an exact
version and its lockfile), and installed from there by the `engine-cli` action
with `npm ci` into a prefix outside the checkout. The claude cells hand
`claude-code-action` that binary (`path_to_claude_code_executable`) and
`codex-action` takes its `codex-version` from the same pin (it installs that
version with npm itself, CLI and sign-in proxy, outside the lockfile:
*Codex cells sign in by workload identity federation* in `docs/security.md`), so an engine
action's own bump changes the wrapper and never the engine a cell runs. One
skew follows from that: a Claude Code bump can run ahead of the agent SDK the
pinned `claude-code-action` bundles until the action itself is bumped, and the
`engine-actions-smoke` leg is what catches a combination that breaks.

The pins sit at the repository root rather than beside the composites that
install them because Dependabot can open a pull request that changes a file
under `.github/` only for its `github-actions` ecosystem: an `npm` update
there resolves, and then has its pull request refused ("The request contains
invalid or unauthorized changes"), so the job fails daily and proposes
nothing. A test holds the pins outside `.github/`.

Dependabot checks the engines daily and proposes each release as its own PR
against `staging` about three days after it ships (its `cooldown`): prompt
enough that updates land rather than accumulate, late enough that a hijacked or
withdrawn publish is usually caught upstream first. One PR per
engine keeps each change legible in the record: under an unchanged process
digest an engine update is **composition**, not a series break, and every
cell's `usage.json` carries the `engine_version` its binary reported, so a
reading can cut by it. A **model** change is different — it moves the digest
and is a new label.

An engine bump is smoked on `staging`, after it merges there and before the
next promotion candidate is cut. The bump's own branch cannot run a smoke: an
engine leg binds an environment by ref, and only `main`, `staging` and
`promote/*` resolve to one that carries the corpus settings and an engine
sign-in; naming an environment on the dispatch does not help, since each
environment admits only its own branches. A pin is an owned path, so the maintainer merges the bump; then run
both smokes for that engine, since one drives the CLI directly and the other
drives it through the action the cells use (`<engine>` is `claude-code`,
`codex` or `gemini`):

```bash
gh workflow run integration-test.yml --ref staging -f scenario=engine-smoke -f engine=<engine>
gh workflow run integration-test.yml --ref staging -f scenario=engine-actions-smoke -f engine=<engine>
```

For codex the action smoke is also the first run of the sandbox in the cell's
posture on the new CLI. `codex-user-setup` ends by running one no-op through `codex sandbox`
as the cell account, from the read-only checkout root, under the cell's
permission profile and with the pinned CLI. It does so in the predict and
evaluate cells exactly as in the smoke, so a release whose sandbox no longer
starts in that posture (one that protects a path the action does not
pre-create, say, or that moves the native binary inside its package) fails the
smoke at that step, and a cell it reaches anyway fails there too, before its
turn spends anything.

A bump that fails either smoke is reverted on `staging`, or fixed there,
before a candidate is cut. Skipping the dispatch loses the early warning and
not the check: a pin is an engine path to the cell-reach classifier, so the
candidate that carries a bump owes the full `gate` suite, which runs both
smokes for all three engines. That is the evidence the
`promote:skip-engine-smoke` label trades away, so a batch carrying a bump does
not take the label.

A pin that falls weeks behind is a failure of this lane, not a quiet state:
a model newer than the pinned CLI is refused when a cell asks for it.
The lane's health is the `npm_and_yarn` run under the repository's *Dependabot
Updates* workflow in the Actions tab; a red run there means no engine bump is
being proposed.

### Adding a required status check

The ordering is forced, and getting it wrong stops data production rather than
failing loudly: a context nothing on `main` produces leaves every PR into
`main` pending forever, and the unattended collect PRs hang first.

```bash
scripts/promotion-gate.sh contexts <candidate>   # the context you want to require
```

It reads `main: require PR`'s live required contexts and `main`'s own workflow
files, fails if anything already required has no producing job, and reports each
candidate as ready or not-yet. The same stage reads every ruleset whole, as an
admin (it refuses any other token, since only an admin sees bypass lists), and
fails if a control docs/security.md records is missing or weaker (`fedcourts
assert-rulesets`): `main: require approval`'s approval from the maintainers
team, stale-approval dismissal, merge methods and bypass list; `staging:
require PR`'s code-owner review, with most-recent-push approval off; the three
record tag namespaces' update, deletion and creation rules; the promotion
train's `promote/**` creation, update, deletion and force-push rules, with only
the dev App (and the admin role) able to create a candidate and no App able to
move one; and each of those rulesets' targets and bypass lists. It also checks
that the `staging` environment admits `staging` and no branch but `promote/*`. It is **not** part
of `promotion-gate.sh all`: reading a ruleset
needs repository-administration read, which `GITHUB_TOKEN` cannot hold at all,
so automating it would mean handing a CI job the repo's most powerful scope to
report an advisory fact. Run it with your own token.

1. Land the job on `staging` and let it promote to `main` in an ordinary batch.
2. `scripts/promotion-gate.sh contexts <candidate>` — proceed only on *ready to
   require*.
3. Confirm a real PR of the kind you are gating reports the context. For a
   context that must report on the bot lanes, that means watching one of their
   PRs, since those merge unattended and are what a mistake strands.
4. Add the context to the ruleset. Re-run step 2 afterwards: it now checks the
   context you just added.
5. Update the surfaces that record the required set — the pinned list in
   `tests/test_required_checks.py`, which is the only part of this that runs
   unattended, plus the inventories in docs/security.md and the promotion
   section above. If the pinned list lags the ruleset, a later promotion that
   renames the newly-required job hangs collect PRs with nothing red to show
   for it.

The same ordering applies to `staging`'s ruleset, which gates the unattended
`main`→`staging` sync PR. The stage above reads `main`'s required contexts;
check `staging`'s by hand until there is a reason to parameterize it (its
review settings are checked, above).

## The predict/evaluate matrix

`plan` runs `fedcourts predict-matrix` / `evaluate-matrix`, which expands the
**registry × cases × events** into a GitHub Actions matrix. The cases come from
the matrix command itself: given no case list, `predict-matrix` derives the
predict backlog (`pipeline.pull.derive_predict_backlog`, described in
[cli.md](cli.md)) and `evaluate-matrix` the evaluate backlog, each from committed
state, with the enabled prediction slices' own dockets beside it
(`pipeline.slice_backlog`). That derivation is version-blind in one direction only: a case is owed
cells for an event **some** enabled predictor has not covered, and — under the
**pre-freeze re-predict rule** — for an event whose committed cohort is
de-counted (outside every counting window, or in a revoked one). A supersession
closes windows and de-counts nothing, so it re-owes nothing. The second arm
exists because without it a de-count silently empties the board it defines: an
event forecast only as de-counted cells reads as covered, resolves, is graded, and every
result is dropped from the frozen partition. So it is re-owed a cell while it
is still genuinely forward (nothing in the ledger or the corpus records its
stage decided) and its declared moment is still open (`REPREDICT_MOMENTS` —
cert distribution and CVSG plus the interim arrival and response-requested
moments; cert arrival and the
merits moments are held out, and a distribution is refused once the conference
it was distributed for has considered the petition — the first-time fan-out's
own bound, `store.distribution_conference_considered`, so the two paths refuse
one population: the conference day counts as sat, and a petition a call for
response or a reschedule took off that conference stays open). The two arms overlap per event and are disjoint per
cell: an engine with no cell is the first arm's, an engine whose cells are all
out of frozen scope is the second's, and an event carrying both — what a
quota-failed engine leaves behind — is re-owed on both, so a run can never
mint one blessed cell beside de-counted rivals.

The first arm takes the same conference bound. A distribution-moment event is
forecastable (`store.forecastable_event_ids`) from the petition's first
distribution until the conference it is distributed for has considered it, and
not after: a petition that enters the backlog between its conference and the
order list — newly selected, say — is never first-minted a cell for a
conference whose grant list has already issued. The row's
`distributed_for_conference` decides while it is still ahead of the day; once
it is not, the case's latest live payload does
(`cert_signals.considering_conference`), and the event stays open only where a
call for response or a reschedule entered between the distribution and the
conference took the petition off it. An unreadable payload refuses, so a plan
whose content store is unreachable mints no such cell rather than guessing.


The rule also **widens the funding gate**, and that is the one place it reaches
work the salience round declined. A case neither selection nor the merits bypass
funds reaches the derivation only on the cohort-completion ground, whose
narrowing keeps the events a claimable board already counts. That narrowing
governs the never-predicted arm alone: the re-predict rule is asked over the
case's **whole** forecastable set, so an event whose cohort is de-counted
is re-owed on a declined case as on a funded one. The reason is the
comparability argument the narrowing itself rests on: what it refuses is a
*partial* completion, one blessed cell beside siblings that will never be
counted, and a wholly de-counted cohort is re-minted for every engine at once.
Without this a de-count re-predicts only the funded half of the forward cohort,
and the rest is graded on resolution and dropped from the frozen board — the
state the rule exists to repair, left standing on the larger half.

The widening is bounded by the rule and reaches no further. An event no
predictor has forecast is not re-owed, so no *event* the funding gate declined
is opened and the selection itself does not move
([salience.md](salience.md) carries both bounds). At the **cell** grain a
re-owed event does complete: an engine holding nothing on it is minted a first
cell, since the already-predicted skip never drops such an engine — that is the
completeness the rule is justified by, and it changes no priority, because a
declined case admitted only by the rule still sorts behind every
never-predicted one. The same fact is stated as an `or`-arm at the
`predict-matrix`/`predict-plan` scope backstop, which cannot ask the corpus
itself and so reads the deriver's own `reopen_events` — a case list parsed from
a trigger body carries none, so a hand-written body cannot reach it. The live
channel's **selection sweep** is not widened — it has no channel for that
licence either (*Holding predict is lossless* below) — so these cells arrive on
the scheduled round.

Old cells are never edited:
provisioning stages the newest run per predictor, so a re-predict **supersedes**
the earlier cell rather than replacing or removing it, and re-owed work is
ordered after never-predicted work so it cannot starve the ordinary backlog
under the cycle cap. [cli.md](cli.md) carries the predicates; `predict-plan`
reports the re-owed cells in their own `reowed_pre_freeze_cells` bucket, which
is what a maintainer reads at the hold before any spend.

Two guards keep owed work from going unforecast in silence, one on each side
of resolution, and both reach the `plan` job as `::warning::` annotations from
the matrix step every round runs. Before resolution, the predict derivation
**reconciles at case grain**: it computes the universe of in-scope, funded
cases with an open forecastable event apart from its own admission walk, and
names any such case the walk filed in no bucket (derived, held, or dropped with
a reason) — the shape of a filter that drops owed work without saying so.
After resolution, the evaluate derivation runs the **missed-forecast monitor**
over the week's resolutions, driven from the corpus rather than the ledger so a
case that never reached the ledger is still seen: an event a predictor owed
never forecast is either declined by design (out of scope, not a forecastable
moment, not funded, the predictor not yet producing forecasts, resolved
before a scheduled round could run, or open across rounds none of which fell
inside the moment's own window: after its cells were first admitted and, for
an sg-brief moment, before the conference
that next considered the petition) or **missed**, and each miss is annotated
by name — as is a decided event with no outcome record on a selected row (resolved
in the corpus, or a declared moment left open on a row that records its stage
decided),
which evaluate can never grade. `predict-plan` carries the reconciliation in
its JSON (`counts.case_reconciliation`) and `evaluate-plan` the monitor
(`counts.predictionless_resolutions`); `evaluate-plan --missed-since`
backfills the monitor over a longer window. The blocks are described in
[cli.md](cli.md).

Both guards measure delivery against what selection funded, so neither sees a
selection gap: a grant on a petition the salience pass left unselected is
declined `not_funded`, by design. `fedcourts unforecast-outcomes` is the
readout for that side. It starts from the outcome (every grant-family paid
petition, and every application referred to the Court or read substantive,
resolved in a window), lists the ones no committed forecast preceded with the
reason and band, reports the share of grants a forecast preceded for the
window and the Term to date, and exits 3 on an alarm: an unforecast grant in
the `federal` band, one a looser reading than the caption rule places federal,
or Term-to-date recall under its floor. The figures are outcome-selected and
describe selection, never a predictor; [cli.md](cli.md) has the rules.

`fedcourts federal-label-check` asks the same question before the outcome
rather than after it. Over the pending paid docket it lists every petition
outside the `federal` band that a reading looser than the caption rule places
federal, so a mislabeled federal petitioner is seen while its conference is
still ahead. It reads pending rows only and selects nothing; a confirmed miss
is evidence for the next registered caption version. With `--sg-list` it also
reads an outside list that shares nothing with the caption grammar: the
Office of the Solicitor General's own cert petitions, as posted on its briefs
listing ([data-sources.md](data-sources.md)). A pending petition on that
listing outside the `federal` band is an alarm whatever its selection, and so
is a listing that could not be read, since a check that stopped reading its
source would otherwise pass for a quiet one. A docket's listing alarm stands
until the petition resolves or a registered caption version bands it
`federal`, and the verdict files it under `sg_petition_list`.

`fedcourts coverage-verdict` folds the three into one answer: the
missed-forecast monitor read over 35 days, and the two censuses, as a single
`ok` with the alarms named by check, a flat block of counts to keep as a
series, and a rendered issue body. It adds one alarm of its own,
`attempt_capped`: a cell of an enabled predictor that has reached
`predict.max_attempts_per_cell` recorded failures with no committed
prediction, on an event with no `outcome.json` that the corpus still holds
unresolved and in predict scope. The sweep no longer re-queues
such a cell, so its forecast is owed and can still be made, and the monitor
would report it only once the event had resolved. The round's own `::warning::` lines expire
with the run log; the verdict is the form the same findings take when they
are to outlive it. A missed forecast listed in
`config/coverage-acknowledged.yaml` with every predictor it is missing is
reported under `acknowledged` and is no alarm: the list is the maintainer's
record of having read a miss that can no longer be repaired, and no other
check's alarm can be entered in it. `run-analytics`' `coverage-verdict` mode runs it daily and
latches its alarms onto the one `forecast-coverage` issue; `unforecast-outcomes`
and `federal-label-check` run on their own only when a maintainer or a session
reads one by hand.

Every check above starts from the corpus, so none can see a ruling the
corpus never recorded. `fedcourts order-reconcile` starts from the Court's side: it
reads the order lists and miscellaneous orders `supremecourt.gov` lists for a
window, one entry per docket, and checks that each number has a corpus row,
that the row records the disposition and date the list states, that a
selected or predicted event of that stage has its outcome record, and that an
application was first stored no later than the day it was ruled on
(`pipeline/order_reconcile.py`). It alarms, by exit code 3, on a listed
docket with no row 48 hours after its list, a mismatch 12 hours on, an
outcome record missing three days on, and any document it could not read
whole; it counts, and never alarms on, the entries it took no disposition from and
the applications first stored after their order's day. It is a monitoring
readout and feeds no scored figure.

`run-analytics`' `order-reconcile` mode runs it daily over its default
window, today and the 14 days before it; the mode's entry under that workflow
says what each of its two jobs holds and how the **Order-list reconciliation
failing** issue is latched from the report.

That is the shape both workflows invoke, on every round. The commands
still accept an explicit case list — a ` ```json ``` ` block by `--body-file`, or
`--court`/`--docket` — which is what a local dry run of one case uses; no
workflow passes one, because a case list a round did not derive is a case list
nothing authenticated. When prediction scope is gated
(`predict.scope=scotus_docket`) the builder reads each case's corpus row (only a
SCOTUS docket is in scope, minus the shared exclusion reasons, plus the dockets
of any prediction slice `predict.slices` switches on, which is `ai-watchlist`; see the
*Scope* section of [data-pipeline.md](data-pipeline.md)), so `plan` first
pulls the corpus; with the gate on
and no corpus on disk the build fails loud rather than emit an empty matrix.
`fedcourts predict-plan` / `evaluate-plan` are the read-only rehearsal of this
same builder — every step below, reported as a JSON document with its per-step
drop counts and nothing minted; with `--approval-report` it writes only that one
report file, the bounded markdown a hold gate posts ([cli.md](cli.md)). Each
matrix cell routes to Claude Code, Codex, or Gemini by the entry's `engine`. The
agent writes files only. The workflow's `strategy.max-parallel` throttles the
whole fan-out, however many cases it spans, and GitHub starts the matrix's
entries in list order (observed in run timings rather than a documented
guarantee) — so list order is start order, and with it how much of the shared
retrieval quota is left and how fresh the docket is when a cell runs. Both
builders therefore lay the list out **case-major** (each case's cells
together, cases in the order derived), which is what removes the engine bias:
where a (case, event) carries every engine, its cells sit within a few slots of
each other, so no engine is systematically early or late across the run. A
run that re-mints one engine's missing cells has single-engine groups, which
the layout cannot balance, but nothing places one engine ahead of another
there either. Within each (case, event) the engines are ordered by a keyed
shuffle of the run id, case and event (`matrix.fanout_order`), so which engine
takes the first or last of those few slots is random rather than fixed, on the
predict side and the judge side alike. The order is deterministic —
re-planning under the same run id, as the run's report step does, reproduces
it — and it decides nothing about which cells exist. After scope filtering the
builder
also applies a **salience-independent volume cap**
(`predict.max_predict_cells_per_run`, default 240): a hard backstop on the number
of cells queued into one matrix, below GitHub's 256-job ceiling, that holds even
if salience selection fails open. Overflow cases are deferred **whole** (never
splitting a case's engines) in a deterministic case-id order, with the deferred
count surfaced as a `::warning::` and in the plan's step summary; a deferred case
stays in the predict queue and re-runs next cycle, so the cap defers rather than
drops. This is the numeric backstop, distinct from the **review hold** — the
per-run gate between plan and spend on both fan-outs and on the back-test's
scheduled fortnight, and the only *judgement*
in the pipeline about whether a round should spend; the caps and the ex-post
backstop below are mechanical. Each plan job renders its report
to the run's step summary and the matrix waits on a required reviewer approving
the `review` deployment in the Actions UI; one environment serves every hold, so
the reviewer approves in the same place whichever stage is asking, though the
evaluate report's spend line carries the weaker basis its plan states: a scaled
pre-freeze anchor until an evaluate fan-out under the currently blessed grading
digests measures the cert stage. The summary is the page the pending deployment
review links to, which is where the approver reads it. A run sitting in
*Waiting* is a request for that decision, not a stall. A hold that does not
release (rejected, cancelled, or expired) records that on the run's summary, with
the plan report beside it as what was declined; nothing has to be re-filed,
because the backlog the round declined to work is re-derived on the next tick.
Approve one held run at a time, and treat a hold older than a day as a
stale plan to reject and let re-derive rather than release: the plan-time gates —
predict's already-predicted gate and stranded-run guard, evaluate's
predictionless and already-graded drops and its opinion hold — were all evaluated when the plan
was minted, so a long
hold un-anchors them — two simultaneously held plans over overlapping
events were each minted before the other spent, and releasing both
double-spends the overlap. The two plan reports make the overlap visible
before either release, each on its own run's step summary.

**Auto-release.** A predict, evaluate, summarize or topic-label round can skip the wait;
the back-test cannot. Its plan job (for a label round, the extract job) runs `fedcourts
hold-decision --seam <lane>` over the plan document the report renders, the
matrix the round minted (predict and evaluate; a summarize or label run has
none, because its generate or label job runs the plan itself) and the
committed spend ledger in its checkout. A round
auto-releases, binding the reviewer-less `review-auto` environment instead of
`review`, when four things hold:
- the matrix holds exactly the plan's would-mint cells, so the price is the
  price of what runs (predict and evaluate);
- the round's price is within `auto_release_usd_per_round`
  (`config/review-hold.yaml`): the larger of the plan's estimate and the
  matrix's own cells at the planning rates for that seam, or a summarize or
  label plan's upper estimate (`estimated_cost_usd_high`);
- fewer than `auto_release_rounds_per_day` rounds, across the lanes
  together, were auto-released in the trailing 24 hours;
- measured spend over the `spend` backstop's trailing window, plus the
  in-flight bound, plus this round's price, is within
  `auto_release_budget_usd`. Measured spend is every committed `usage.json`,
  the usage each committed case summary's front matter records, and every
  topic-labeler run's spend record under `data/qp-topics/spend/` — the same
  total the `spend` backstop sums; the
  in-flight bound is the rounds auto-released in the last 24 hours times the
  per-round cap, standing in for released spend whose collect PR has not
  landed yet. The run's summary prints the sum term by term.

A label round has two more conditions. It never auto-releases while the newest
gated run of its frame (published or refused, by its spend record, including
those the frame's open labels PR adds under a GitHub App's bot identity) was
refused at the reference gate, or while a record of the frame is dated after
the round's plan; and it never auto-releases while that open PR holds an
unmerged published batch, which a scheduled round stands down on instead
(`fedcourts qp-topic-pending`). The summary names the reason, and the round
waits for a maintainer's release.

The daily count is the larger of two records: the round's deployment to
`review-auto`, which the lanes share, and its commit on `main`, which
carries the `[auto-released]` mark: collect marks a predict or evaluate
round's ready commit, and summarize's and the labeler's publish steps mark
their commits, whose subjects name the Actions run. A write holder could prune the first or edit an
unmerged PR, but not `main`'s history. The summaries branch is rebuilt each
run and its PR merges only on a maintainer's review, as is the labeler's, so
for those lanes the committed record lags and the deployment count is what binds.

The budget is a projection over a ledger that lags, so it is a floor on
spend, not a live figure: a round a maintainer released by hand and whose
collect PR has not landed, an auto-released round whose collect PR is still
open more than 24 hours on, a summaries PR still open (except to the summarize
plan, which carries that PR's summaries and counts them), a rejected
summary response's tokens, every call of the contest reconciliation, and an unmerged labels or spend-record PR (except to
that frame's next label round, whose extract job carries its spend records in)
are all invisible to it. That is why the budget must sit
below the `spend` backstop's ceiling (`tracking.yaml`): the backstop stops
minting outright, and the budget stops only the *unattended* release, leaving
the gap between the two for rounds a maintainer chooses to release. A budget at
or above the ceiling, or a backstop at 0, keeps every round on the hold with
that reason named rather than adopting the budget. Any knob at 0 disables
auto-release, and the decision fails closed: an unreadable count or ledger, a
missing or mismatched matrix, or a plan with no estimate keeps the hold. The
knobs, the planning rates and the decision code are maintainer-owned. Lowering
a knob rides a promotion, so the emergency stop is a required reviewer on the
`review-auto` environment: it takes effect at the next round of every lane,
without a commit, and every round then waits as if held. The
`DISPATCH_CHAIN_ENABLED` variable is no substitute, because `false` stops only
predict's chaining and a scheduled round still auto-releases. The staleness
rule above does not bite on this path, because the plan is released minutes
after it is minted; what keeps a following predict round from re-planning this
one's cells is the stranded-run guard and the `chain` job's wait for the
collect PR to merge, and what keeps evaluate and summarize from re-planning
theirs is their own serializing group and plan-time gates. The plan report and
a *Hold* block on the run's summary (*Hold and drain* on predict) record what
was released and why, so an auto-released round reads like a held one
afterwards. The back-test has no auto-release; every one of its rounds waits on
the hold. A
rejected hold is an unsatisfied-gate report, not an incident — but unlike
`promote`, whose failures the ops report annotates as gate reports, the
report cannot distinguish a rejected hold from a real fan-out failure,
so a depressed run-predict or run-evaluate success rate during shakedown
reads against this note rather than against the fleet.

The back-test's fortnightly hold is the same environment and a different
decision, so two of the rules above invert for it. A stale plan is not a
double-spend risk — the replay writes no ledger and lands only a metrics report
— so a fortnight held past its Saturday costs a fresher corpus read, not
correctness. And declining is an ordinary outcome rather than an exception: the
series is a sample with declared gaps, and the digest states the standing
report's vintage either way. What does argue for resolving it promptly is the
promotion gate: quiescence counts a `waiting` run of `run-backtest` as
in-flight, so a fortnight left parked blocks every promotion until it is
released or rejected. Reject it rather than leaving it pending when a batch is
waiting.

What a release costs is a campaign's worth of paid cells — roughly $90 at the
cron's pinned `--limit` of ten petitions across three engines, on the order of
$2.3K a year at 26 releases. The ex-post spend backstop sees none of it: the
back-test's **scratch-tree** replay writes no `usage.json`, so the ledger the
ceiling reads stays flat while the campaign spends — unlike a committed replay
cell, which lands on that ledger like any other. What bounds this lane is the
fortnightly cadence, that pinned `--limit`, the manual hold, and the job's
`timeout-minutes` — not `spend.ceiling_usd`.

What a release replays is a **random draw**, pinned by rule rather than by
hand. The cron's `--spread` ranks every paid petition by a salted SHA-256 of
its case id, keyed by the corpus vintage the run pulled, and walks that order,
passing over any petition it cannot replay, until it holds ten. Nothing about
an outcome, a decision date or a conference feeds the rank, so the set's
expected grant mix is the replayable population's and that population's
conferences and Terms (only the recent Terms the snapshots reach) fall in
proportion to their size; the same blob draws the same set while its
snapshot coverage holds still, and a
fortnight on a newer blob draws afresh. The report records the rule, its salt
and key, and how many petitions the walk passed over (`provenance.draw`), and
[metrics/README.md](../metrics/README.md) carries the reading rule — chiefly
that the replayable population's floor, not the statpack's, is what a set's
floor estimates.

The campaign runs its cells in **engine lanes**. Every petition's case tree is
provisioned first, serially, under each lane's own sub-root of the work root
(`<work-dir>/<engine>/`, the same inputs byte for byte); then one worker per
engine walks every petition's cells for that engine in the dispatched order,
and the lanes — three on the cron path — run at once. The sub-roots are what
keep cell placement independent of timing: lanes finish petitions at different
speeds, so in one shared tree which other engines' forecasts sat beside a cell
would depend on which lane was ahead. They are placement rather than a wall —
the sub-roots are siblings, and an engine that reads outside its own can still
see another's cells.
An engine's own cells never overlap — codex logs in per cell into one
per-process auth home, which two concurrent cells would race on — and each
provider still sees one cell at a time, so the concurrency costs no provider
more than a serial walk did. A spent quota or a missing binary is a fact only
its own lane reads, and the lanes' results are merged after all of them finish
and sorted, so the report's bookkeeping is the one a serial walk writes
whichever lane finishes first. The wall clock is the slowest lane's rather than the sum. The
measured serial rates: on the first 25-petition campaign (2026-09-20, all 75
cells in series, 300 minutes) codex took a median 2.3 minutes a cell and each
gemini cell with the claude cell after it about 9, claude about 3 of that; on
the 2026-09-21 validation dispatch, with gemini's file tools admitted to the
work root, gemini took 15 cells in 57 minutes, about 3.8 a cell. So the gemini
lane sets the wall clock: on that one 15-cell dispatch the cron's ten
petitions should take about 40 minutes and a 25-petition dispatch about 95,
or about 60 and 150 if gemini runs at the roughly 6 a cell the first campaign
implies — against the job's 330-minute cap, which stays sized for a hung
engine rather than for the expected run. Those are serial rates carried over,
not yet a lane measurement: three engines sharing one runner may each run a
little slower, and a lane absorbs its engine's retry backoff. A hung engine is still the
cap's to end — its lane never finishes, and the report waits on every lane.
Every line the harness and each engine's agent run write to the log carries
the engine as a prefix, since the lanes interleave; codex's one-line login
confirmation is the exception.

Such a campaign accounts for its losses rather than ending on one, so a report
always lands. An engine whose CLI binary is missing drops that predictor whole.
A cell whose engine failed — a non-zero exit, or a zero-exit Gemini turn
whose result reported a fault and left no output — and a cell that left no
readable `prediction.json` where the runner reads it, are each a loss for that
(petition, predictor) pair alone. An engine that reports its own allowance
exhausted — a fault the runner classifies as terminal rather than retrying it
through the backoff budget — has its remaining cells recorded as lost without
being attempted: the engine is finished for this campaign, so every further
invocation is a paid-for certainty of the same failure. That is where it parts
company with a missing binary, which also drops its predictor for the rest of
the run but skips the remaining cells **silently** — an engine that was never
installed had no cells to lose, while one that ran out did, so those cells are
named. A lane that raises something no engine fault explains stops the same
way and for a kindred reason — the cause is unknown and may repeat, and every
attempt costs — so that cell and the engine's remaining ones are recorded lost
as `harness-error` without being attempted, while the other lanes run on. All of
them are printed to the run log and all ride `metrics/cert-backtest.json` — the
whole-predictor ones in `provenance.dropped_predictors`, the per-cell ones in
`provenance.lost_cells` with the reason (`missing`, `invalid`,
`wrote-outside-work-root`, `engine-failed`, `quota-exhausted`, or
`harness-error`) — because the
run log expires and the artifact does not, and the review PR body names the
per-cell losses outright. An engine whose quota ran out is never reported as an
unavailable binary: the two are different facts about the run. A predictor
short some cells stays on the board scored over the petitions that came back,
which is why the losses have to be readable beside its numbers; one short
*every* cell leaves the board and is dropped. The
engine cells are told their output directory absolutely whenever it is not the
repository's `data/`: the kickoff the runner composes overrides the prompt
template's repo-relative output path for every engine, so an engine has one
path to follow rather than two readings of the same instruction — which makes
`wrote-outside-work-root` a diagnosis of an engine ignoring its kickoff rather
than of an ambiguous one.

What a replay cell says about itself outlives the work root the same way. The
campaign reads every attempted cell's `flags.json` back from the work root
beside its `prediction.json` and records it on the report as
`provenance.disclosures` (category, severity, and a text rule's
exposure-candidate reading per note) with a per-predictor tally, and prints
each note's text to the run log with credential-shaped runs redacted. The text
itself stays out of the committed report, since `metrics/` sits beside later
replay cells and a note about outcome-revealing material names the case it saw
it for. Nothing there excludes a cell: the back-test runs no evaluator, so the
reading rules state the direction instead (`metrics/README.md`), and the review
PR names every exposure-candidate cell, scored or lost, and every unreadable
note.

The replay's leakage fence reaches past the snapshot to the checkout the cells
sit in. A replayed petition is decided, so its committed ledger directory can
hold the `outcome.json` the cell is being asked to forecast, or a merits event
whose existence alone discloses the grant — and the three engines read that
tree on unequal terms, with the harness watching only for stray *writes*. The
kickoff already tells every off-ledger cell not to read or write under `data/`
at all; `run-backtest` makes that structural by deleting `data/cases` before
the cells run and restoring it **from the commit** afterwards, asserting the
path pristine. The restore lands before the salience-gate arm, which runs in
the same checkout, and before the report is handed off. Only the arm's one
report crosses to the `publish` job, as a regular file in a one-day artifact;
`publish` overlays it on its own checkout, requires the tree to differ from
the commit at that path alone, and scans the change and the PR prose for
secrets before it mints the token that opens the review PR. The measurement
loses nothing by it: the
population, the snapshots and the outcomes the replay scores against all come
from the corpus, and every cell is provisioned under `--work-dir`. The
misplaced-write probe is unaffected — an engine following the prompt template's
`data/cases/...` path recreates the directory the probe looks for.

The merits arm (`replay: merits`) runs in the same checkout under the same
removals and restores, with its own report, `metrics/merits-backtest.json`, the
one file that crosses to `publish`. It adds two things of its own. Its cells
run one moment at a time (`fedcourts merits-backtest`), so a grant cell never
has its case's briefed record on disk, and the forecasts kept for upload are
held in memory until both moments have run, so a briefed cell never has a
grant forecast there either. And each cell's forecast files and event
definition, an allowlist the harness applies (`kept_forecasts`) and never its
provisioned `record/`, leave the runner as the run's `merits-forecasts`
artifact, after a secret scan and kept 30 days, which is what the
forecast-document grading pilot reads (run-evaluate's `reasoning-pilot-merits`
round; a stub round's artifact is `merits-forecasts-stub`, so a free rehearsal
never shadows a real round's). A scan hit withholds the artifact and
the report still lands. The dispatch draws 1 to 20 cases: the arm has no
`review` hold, and a larger draw would outlast the job's timeout, which lands
neither the report nor the forecasts. What the removals do not reach is accepted on the arm's
own terms: committed prose that names a decided judgment (the freeze record
does), the full-depth history, and the web, which a replay cell may search
under the replay contract. The report is retrospective for exactly that
reason, and every cell's `flags.json` disclosures are counted beside its
scores.

The fence reaches the priors a cell retrieves as well. Every `fedcourts query`
on a dated or truncated cell runs under its replay clock, as does every query a
blind cell makes with `--decided-before`; the clock drops the priors that do not
provably precede it and, on the ones it admits, withholds the last-pull
state that cannot prove it came first: the merits pair unless
`merits_decided` is dated before the clock; the opinion cluster (citations,
summary, precedential status, the opinion and its presence bit) unless every
decision date the row carries (`date_decided`, `merits_decided`) is; the termination
date, the merits-brief date and the conference-distribution date unless each
is, and always `merits_terminated`, the citing count, the pipeline's tracking
stamps (`last_pulled`, `last_live_polled`, `opinion_enrich_attempted_at`,
`document_floor_probed_at`, `decision_below_attempted_at`, `predict_queued_at`,
`evaluate_queued_at`) and the
`counsel`, `parties` and `attorneys` lists, which accrue after a grant and
carry no date to test. Which priors return, and in what order, does not move,
except that a `--citation` filter matches only the cites a prior comes back
with.
It is not a full as-at-clock view of a prior: the caption and identity fields,
the cert-stage dates and disposition, the bench (`judges`, `panel`, which the
`--judge` filter keys on), the other live-channel signals (the distribution
count, CVSG date, response request and filing, referral, amicus count) and the
derived salience and scope fields come back as stored at the last pull. The
full rule, column by column, is the `query` row in [cli.md](cli.md).

The big-case board, `metrics/big-cases.json` and `metrics/big-cases.md`,
leaves the tree with the ledger on the same terms. Its decided cases are among
the petitions the replay can draw, and it names them beside their outcomes:
each resolved event in the JSON carries `actual_disposition`, and in both
files a case's moment names its newest predicted event, where a merits moment
discloses the grant the way a merits event in the ledger does. Nothing the
replay runs reads either file. The salience-gate arm writes under `metrics/`
in the same checkout, so the board comes back from the commit, asserted
pristine, before that arm runs; and since only the arm's own report crosses
to `publish`, its removal never reaches what the PR commits. The weekly public
update history, `metrics/updates/`, leaves and comes back with the board on the
same terms, because each week's resolved section names decided events beside
their outcomes. The standing `metrics/cert-backtest.json` is withheld by
`cert-backtest` itself (see the `cert-backtest` row in [cli.md](cli.md)), as
are the pooled back-test record `metrics/backtest-record/` and the comparison
reports `metrics/backtest-comparisons/`, by `cert-backtest`, `merits-backtest`
and the two comparison commands alike.

The comparison arms (`replay: cert-compare`, `replay: merits-compare`) run in
the same checkout under the same removals and restores. `candidate` is
`<predictor>=<model>`, checked against that shape by
`fedcourts backtest-handoff-plan` before it reaches a command line or a path,
and the one predictor it names is replayed twice
(`fedcourts cert-backtest-compare` / `merits-backtest-compare`), the
candidate's campaign first. The draw is capped at 20 petitions or 10 cases,
40 cells of one engine either way, since a dispatch has no `review` hold. The
report, `metrics/backtest-comparisons/<kind>-<predictor>-<run id>.json`,
lands on its own `metrics/backtest-comparison-<run id>` branch, so one
unmerged comparison is never overwritten by the next. An `engine: stub`
dispatch is the lane's free rehearsal: its pull request shows the `publish` job
working end to end and is closed unmerged, and a test fails any committed
comparison report whose dispatch or arms ran the stub, so that pull request
cannot pass the gate. A prompt candidate is
not dispatchable, its template having to be in the commit's tree: that
comparison runs by command where the corpus is pulled.

Every arm that runs a model also passes `--record`, so the run's scored cells
are written to `metrics/backtest-record/<kind>-<run id>.jsonl` and cross to
`publish` beside the report. Both jobs take the two paths from
`fedcourts backtest-handoff-plan`, which derives them from the dispatch and
the run id and never from what is on disk. `publish` refuses a hand-off
holding anything else or a record file the tree already has, and before it
mints runs `fedcourts backtest-handoff-check`: a comparison report must parse
as one, of this kind and predictor, and the record must be one run's rows of
this kind, of the arms and predictors this mode writes, each row names and
numbers with no field that holds prose. A fault while a standing replay
appends its record is annotated and does not fail the command, and a record
file that is not a regular file is left behind by the hand-off, so in both
cases the paid-for report still lands and the run's cells are missing from
the pool. The roll-up `metrics/backtest-pooled.json` is not committed
by the lane, since two open PRs each carrying a copy would conflict on it:
`fedcourts backtest-pooled` computes it from the record on `main`. A fixed
review branch that a later run force-pushes drops an unmerged earlier run's
record file with its report.

Two residuals ride that fence, and both are the reason it is described as
structural rather than as a wall. The checkout is full-depth, so the ledger
stays one `git show HEAD:data/cases/...` away, and a tidy agent running `git
checkout -- data/cases` would undo the deletion unnoticed — so what the fence
stops is the *incidental* read, a cell opening what sits in front of it. And
nothing at run time would catch a deliberate one: this job writes no retrieval
log and uploads no transcript, so an agent's own stdout in the expiring run log
is the only record a tool call leaves. The same two hold for the `data/qp-topics`
oracle the job deletes beside it and for the big-case board, which carries a
third: it is published, and a cell's web tools can reach the public repository.
`run-backtest` removes `metrics/merits-cuts.json` from its replay tree on the
same terms: the fit lists every merits-opening docket, which discloses a
replayed petition's grant, and its thinnest class counts can state a
judgment.

A predict cell refuses to run for four reasons, all landing on the same gate in
`run-predict` (`refused=true`, which skips the event materialization, the MCP
sidecar, the comment-token mint, and every engine step). One is the
**provisioning gate**: `provision-snapshot --refuse-terminal` exits 3 when the
record or the snapshot shows the event is not open, when the snapshot is
older than the forward staleness bound, or when the **pre-mint poll** finds the
outcome. The stored snapshot can be days behind the docket, and a disposition's
date has no time of day, so a cell minted from a snapshot that predates the
day's order could run after the order is public with nothing to say which came
first. Just before writing the record, `run-predict` passes `--pre-mint-poll`:
provisioning fetches the docket's current JSON from the Court through a bounded
client (short timeouts, one retry, a total deadline, no politeness pause) and runs the same outcome
scan on it. A disposed event refuses the cell. A trial event, which the
Court's docket does not carry, is not polled, and its staleness is counted
from the day its docket was last read ([trial-stage.md](trial-stage.md)).
Otherwise the poll's result
(`polled_at`, the docket number, `open` or `unavailable`, and why, with the
record-only `signals` reading of each increment signal the cell's claims
forecast) reaches the cell's `usage.json` as `pre_mint_poll`, through a step
output fixed before any agent runs. The payload itself is read and discarded,
never the cell's input. After the engine step ends, a second poll (`poll-docket`) records
`post_run_poll` the same way, against the docket number the first poll named;
it is record-only and never refuses or removes a cell. `open` means the docket
JSON as served carried no disposition the scan recognises at that moment, not
that the event was undecided: the JSON can lag the order or come from a cache,
the scan's recall is imperfect, and a disposition can land after the poll. So a
pre-mint `open` bounds the cell's exposure to the window from its `polled_at` to
the end of the run; ordering inside that window stays unresolvable, and leakage
there is judged from the retrieval log's content. Both polls `open` says the
whole run ended before the served docket showed a decision — not that the
order was unpublished, since an order list or a press account can precede the
docket JSON, so leakage is still judged from the retrieval log. A poll that cannot
answer (no docket served, a body that is not JSON, a timeout, any error) records
`unavailable`, and the cell proceeds on the stored-snapshot gates. A refused cell
writes no usage record. When the gate refused because the event is already
resolved — the record holds its outcome (`record`), the snapshot text shows it
(`snapshot`), or the poll does (`poll`) — `--refusal-out` writes the gate, its
time and its reason, and the status step copies that into the cell's
`status.json` as `forward_refusal`. `collect` rolls those up per engine in the
run PR body and the agent-feedback comment, as designed refusals rather than
no-output failures against the attempt cap, and keeps them out of the
missing-engine and stall checks. A cell the staleness bound refused records no
`forward_refusal`, because a stale snapshot says the pipeline is behind rather
than that the event is over, so `collect` books it as an ordinary no-output
cell. A round makes up to four GETs to the Court per forward cell that runs — a poll
before minting and one after, each a fetch and at most one retry — with at most six cells in
flight. The fresh payload is evidence for the gate only; the cell still reads
the stored snapshot. A second is the **arrival anchor**: an
interim arrival cell whose opening entry cannot be located in its snapshot exits
4, since the moment's information set cannot be identified and cutting at the
date instead would restore the conditioning that bound replaces. A third is a
**trigger absent**: a `cvsg`, interim `response-requested` or `response-filed` cell whose
trigger entry no stored payload carries exits 5, since a cell placed before its
own trigger is forecast from the previous moment under this one's name. A later
round owes it again once a pull stores the entry; unlike a resolved-event refusal it
is not rolled up as a designed refusal, so `collect` records it as a no-output
cell against the attempt cap. The fourth is an
**unprovisioned record**: provisioning wrote nothing (exit 1 — usually a corpus with no
snapshot for the case, but a failed corpus read lands there too), or
`assert-cell-record` finds the provisioning write did not land complete — no
`record/context.json`, one that does not parse, or no readable snapshot at the
date that context names. That last check parses the snapshot rather than
counting its bytes: the provisioning write is not atomic, so a half-landed one
leaves a truncated file a size check would pass.
The provisioned snapshot is every predictor's guaranteed-common input, so a cell
that ran without one would forecast from base rates alone while its output
claimed the shared baseline, and no reader of the ledger could tell the two
apart. Refusing costs a cell; running one costs the comparison. Which cause
fired is a `::warning::` annotation on the refusing step, so a fleet of skipped
cells is attributable from the Actions UI — and the unprovisioned arm ends its
step red under `continue-on-error` on purpose, since it is an anomaly worth a
visible mark where the forward gate's refusal is a designed outcome.

That gate stops a cell **running** without a snapshot. Its post-agent twin
catches the other shape: a cell that was handed one and reports not having
opened it. The predictor stamp copies the provisioned conditioning onto
`prediction.json`, which reads as an assertion that the forecast was formed from
that snapshot, and the cell's own `input_snapshot` is the only record of whether
it was — so `stamp-cell` compares the two, both sides normalized to the
provisioned file's day so the several spellings the field carries all read as
agreement. Disagreement is **recorded, not masked and not refused**:
`context.snapshot_uptake` is stamped `unread` and nothing else about the block
moves, so the cell stays `ready`, committed and fully scoreable while the record
now says plainly what the artifact used to hide. The stamp also appends a
`warning` to the cell's `flags.json`, so the disagreement rides the artifact
into the run PR body, the Actions summary, and the agent-feedback issue rather
than living only in the artifact — unless the run's secret scan hits, which
withholds the whole flag roll-up. It is a harness-authored note in a channel
that is otherwise the agent's, marked `source: harness` for the roll-up, and its
`Harness tripwire:` prefix is what separates the two by eye — a reading aid,
not a signature. `flags.json` is the cell's own file, so an agent can write
that `source` and open a flag with those words too, and the job log is
unauthenticated stdout that carries whatever a step printed. The one surface here that is the harness's word and
no agent's is `context.snapshot_uptake` on the committed `prediction.json`,
which the stamp overwrites from the provisioned file. What the `::warning::`
annotation adds is not provenance but timing: it is emitted before the note is
written and whatever the note says, so a cell cannot bury the finding by
pre-writing a flag that the dedupe then matches.

The note carries the diagnosis the field cannot. `unread` is one value for two
different faults — a cell that named another day's file, and a cell that named
no file at all — and from a run PR body the second is indistinguishable from the
provisioning outage that would be a pipeline failure rather than a cell's. It is
not one: the gate above refuses an unprovisioned cell before any engine starts,
so a prediction that exists had its record. The note therefore says which miss
this was — read off the shape of the string the cell wrote, and so erring
toward the arm that claims less. It names the provisioned snapshot either way;
what the second arm adds beside it is the event-level `record/` path a cell
resolving the record one directory too deep would have probed, a path nothing
provisions and nothing creates, since `record/` is case-level.

Neither alternative earns its cost. Degrading the block — nulling the band, or
the payload signals — would price a forward cell against the `terminal` basis
(the band re-derived at evaluation) or let a predictor decline its way into the
availability mask, both of which move a scored number to punish a reporting gap.
And refusing the stamp buys nothing: a non-zero exit here reddens the cell job
but changes no recorded outcome — `Record cell status` still runs, `validate`
requires no stamp, and the cell lands `ready` regardless — while landing it
*unstamped*, which is the one state in which an agent-authored `context` block
survives.

The predict prompt still tells a forward cell it may find itself without a
provisioned snapshot and should then predict from priors and base rates with a
`flags.json` note. That branch is unreachable — the workflow refuses such a cell
before any engine step — and the sentence stands until the next re-blessing,
because the prompt's bytes are a `process_version` digest input
([process-version.md](process-version.md)): editing it would partition the
frozen headline across a line no cell can reach.

One interaction to know: a refused cell produces no output either way, so
collect records a failure fact that counts toward
`predict.max_attempts_per_cell`. For a record-gate refusal that terminal state
is right — a decided event must never re-queue (and the plan-time
forecastability re-check drops it anyway). For a *staleness* or *unprovisioned*
refusal it means a stalled poller, or a case the corpus never carried, quietly
retires those cells after five predict cycles; the recovery is to fix the
upstream gap and let the next round re-derive the cell, or clear the
committed attempt facts in a reviewed PR where the cap itself was the problem.
Distinguishing refusal kinds in the failure fact so a non-terminal refusal never
burns the cap is open follow-up work.

On `run-predict`, `plan` also refuses to re-mint a cell that already ran. A cell
spends its tokens before `collect`, the run's single durability step, and the
already-predicted gate reads *committed* state as the round checked it out —
so every run between "the cells spent their tokens" and "the collect PR's merge
is in this round's checkout" is invisible to that gate, and the next round
re-derives the same events and re-spends the whole run. Four ways a run sits in
that gap, each with its own remedy:

| what the run looks like | where its output is | remedy |
|---|---|---|
| `collect` did not conclude success | the cell artifacts | `gh run rerun <id> --failed` |
| `collect` succeeded, its PR is open | the collect branch | merge that PR |
| `collect` succeeded, no branch pushed | the cell artifacts, for their retention window | salvage by hand (the secret-scan row of the collect-recovery table below) |
| `collect` succeeded, its PR merged after the commit this round reads | `main`, ahead of this round's checkout | none — the next round reads it |

The last row is a round that waited in the serializing group. A run checks out
the commit it was **created** at, and the group starts a queued round the
moment the round ahead of it ends, so the queued round plans on a ledger from
before that round's collect PR merged, however long it waited. The census asks
the compare API, once per collect PR merged inside the window, whether the
checkout holds the merge commit, and hands the answer to `predict-matrix` as it
came. Only an established "no" withholds: a comparison the census could not make
releases the run with a `::warning::`.

Before building the matrix, `plan` lists the cell artifacts of this workflow's
other runs from the last 48 hours, together with each run's `collect`
conclusion and this lane's collect PRs to `main`, and **withholds** any cell
already sitting in a run that has not landed — naming the run, its PR where
there is one, and that row's remedy per cell. The match is per predictor × case
× event and keys on the artifact's *existence*, not on whether that cell
produced anything — a cell that spent its tokens and delivered nothing is
withheld too, because landing the run is how anyone learns which of the two it
was, and the event re-queues normally once the ledger is honest. A cell with no
artifact — never queued, or dead before upload — still runs.

A run is joined to its collect PR by the pipeline run id in the PR's head ref
(`predict/run-<run_id>`, suffix and hand salvage included): that stamp is minted
by the run's own `plan` job, so it necessarily falls inside the run's window —
which opens at the run's *creation*, not at the latest attempt's start, because
a re-run resets the start and rerunning `collect` is this guard's own remedy.
Nothing else the runs or artifacts API returns carries that stamp. The run
listing carries no status filter: a listing narrowed to completed runs does not
hold a run that completed seconds earlier, and the serializing group starts a
queued round exactly then, so the filter would hide the round ahead of it. Only
the planning run itself is left out, by id; `collect`'s conclusion comes from
each run's own jobs, never from the listing's status, and a run the listing
does not show as completed has its window closed at the time of the listing. A
head counts
only from this repository: the pulls listing includes fork PRs, whose head ref
is the fork's own branch name, and believing one would let an outsider withhold
a legitimate round.

**Any open match withholds.** A run is released only when every match is
settled — merged into the commit this round reads, which is when the ledger it
plans from holds the predictions, or closed
unmerged, which abandons them and makes re-minting the recovery. One run can
hold a merged ready PR beside an open draft, and that run is still waiting.
The containment is sound rather than exact — a run queued while another ran has
a window wide enough to hold the other's stamp too — and the inexactness is
bounded by that rule plus the census window. A *collected* run the census cannot
describe, having no window to match on, is released untouched; an uncollected
one is withheld whatever its timestamps say, since no PR can carry output a
failed collect never pushed.

The census step fetches and filters only: every decision is in `fedcourts
predict-matrix` (`--stranded-file`, `--collect-prs-file`), and it degrades open
at four grains rather than blocking a legitimate run, since the failure this
guard prevents is expensive rather than dangerous — a run it cannot read after
three attempts drops out of the census with a `::warning::`, a PR listing it
cannot read (or one that does not reach back past the window) disarms the
collect-PR half alone and leaves the uncollected half armed, a merged PR whose
comparison with the checkout went unanswered reads as landed, and a failure
leaving nothing usable empties the census altogether. The collect-PR file's
*absence* is what disarms that half, never an empty list: an empty list is a
claim that this lane has no collect PR, and a plan believing it would read every
collected run as having pushed nothing and withhold every cell it ever produced.
The guard also releases itself: a run stops being withheld once its collect PR
settles and, where it merged, a round reads a commit holding the merge, and ages out of the census window regardless. A maintainer who wants a fresh run *sooner* makes that
an explicit act — delete the stranded run's cell artifacts (`gh
api -X DELETE repos/<owner>/<repo>/actions/artifacts/<artifact_id>`), then
dispatch a round.

The three files the guard decided from — the run listing, the cell-artifact
census and the collect-PR listing — are kept for seven days as the run's
`plan-census-<attempt>` artifact, so a cell the guard did not withhold can be explained
afterwards. They hold run and PR metadata only — run ids, windows and
statuses, artifact names, and PR numbers, head refs and states — and no PR
body.

If the matrix comes back **empty**, the `predict`/`evaluate` and `collect` jobs
are skipped and the run ends cleanly, having spent nothing. That is the ordinary
resting state of a drained backlog rather than an exception, so the `plan` job
says which it is on the run's step summary instead of leaving a bare zero. The
usual cause is a drained backlog — nothing in scope is missing a forecast or a
grading. Note the volume cap above can also empty the matrix (when it defers
*every* case);
so can the ex-post spend backstop (`spend.ceiling_usd` in `config/tracking.yaml`
— armed) when the trailing window's measured spend
reaches the ceiling; and so can the plan-time forecastability re-check, when no
derived event is still forecastable — each has resolved since it was queued, or
is a merits moment on a grant gone stale unparsed. The summary line cannot tell
any of those from a drained backlog, so it reads the same for all four. On
run-predict the stranded-run guard is
the one exception: when it withholds *every* cell, `predict-matrix` writes its
own note (`--stranded-note-file`) and the summary carries that instead, so a
fully-superseded run says land the run it is waiting on — naming that run, its
PR and the remedy, or saying that nothing needs landing where every cell is
already predicted on a `main` newer than the round's checkout — rather than
reading as a drained backlog. Below the
all-withheld threshold the same facts ride in the plan report the hold is judged
on, as a *Withheld: waiting on a run to land* section (headed *Withheld: already
predicted on `main`* where no withheld run has anything left to land), so a
narrowed fan-out is never read as a short one. Each surfaces its own escalated
`::error::` for correct attribution (the guard a `::notice::` instead where
nothing is left to land), and ending the round is safe in each case for its own reason: a cap-
or spend-deferred case stays in its queue and re-derives next cycle, an
unforecastable event needs something other than another round (a grade for a
resolved one, a corpus fix for a stale grant), and a withheld event
re-derives on a later cycle for as long as no prediction is committed for it. A
spend-breach deferral clears on its own when the window rolls past the burst
that tripped it (or when the maintainer raises `spend.ceiling_usd`). A breach
driven by a sustained *rate* rather than a burst — a capacity knob left
non-binding, running above the ceiling — does not clear that way: it re-trips
each cycle, and the fix is the capacity knob or the ceiling, not waiting. The
shipped ceiling sits above the auto-release budget in
`config/review-hold.yaml` (`config/tracking.yaml`'s `spend` section says by
how much and why), so a regression running between the two does not trip it
at all; that budget is what stops it running unattended.

On predict, `plan` also builds the round's **same-question lists**
(`fedcourts same-question-lists`), one per cert-stage cell of the minted matrix,
and keeps them as the run's `same-question-lists` artifact, which each cell job
fetches and hands `provision-snapshot`. The match weighs every petition's
questions presented, so it is one read of the whole QP frame per round, which
the plan job's pulled index serves and a cell's ranged read could not. A failed
build starts the round anyway, each cell provisioned without its list, and
each cell job deletes the round's file once provisioning has read it, so an
agent reads only what was staged for it.
A forward cert cell gets its own list as `record/same-question.json`; the
harness boundary `cert-same-question-list` dates the cells that read it.
The same file carries each merits-stage cell's **similar-question list** of
decided cases, read from the same month's index as the cert lists
(`same_question.round_lists`) and staged for a forward merits cell as
`record/similar-questions.json`; the harness boundary `similar-question-list`
dates the cells that read it. `provision.SIMILAR_QUESTION_WITHHELD` holds the
list back where set: the plan then builds none and no cell is given one.

### The evaluate cell grades blind

An evaluate cell brackets its agent with two deterministic harness steps
(`fedcourtsai.blinding`, and *Semantic claims* in
[outcome-decomposition.md](outcome-decomposition.md)): `fedcourts
provision-blinded-predictions` stages each predictor's latest prediction under an
opaque alias with its identity masked, and `fedcourts unblind-evaluations`
renames the evaluator's alias-keyed output back onto the real predictor ids. The
staging area lives under the case's gitignored `record/`, which stays on the
runner — neither committed nor uploaded, since the cell artifact carries only
the cell's own event directory — and so never reaches the ledger.

That same `record/` carries the cell's one evaluate-only input: `fedcourts
provision-opinion` stages the case's majority opinion at `record/opinion/` for
the semantic grades to be formed against, on a best-effort step that runs before
the agent on every cell. The body is the Court's own opinion where the
per-opinion record stores it, and otherwise the body enrichment linked to the
row. It stages nothing where the corpus holds neither,
which is most cases, so an **absent** slot is the ordinary state and the grader
masks. When a round's semantic claims all mask, read that step's outcome first:
a failed staging and genuine non-coverage leave the same empty slot, and the
step annotates the run summary where it failed. On every cell the same step
also stages every writing of the decision under `record/opinion/writings/`,
from the per-writing texts the per-opinion record stores, for the grade of
`predicted_reasoning.md` (`predicted_reasoning_quality`) to check against.

A second pair of steps keeps the aliases worth having. The committed `predictions/` and
`evaluations/` trees name every predictor elsewhere in the same case tree, at
`events/<event_id>/predictions/<predictor_id>/`, so a routine `ls` de-blinds a
judge before it has read the contract that forbids that tree; `fedcourts
hide-cell-record` moves both out of the working tree after the staging step and
`fedcourts restore-cell-record` moves them back the moment the agent stops,
ahead of every step that reads them. A predict cell runs the same pair around
its agent, after provisioning, for a different reason: the trees hold every
other predictor's forecasts, the same case's earlier moments included, and a
predictor that reads one is no longer the independent forecaster a cross-engine
comparison assumes. Both cells first mark every tracked path under the two
trees and `data/qp-topics/` `skip-worktree`, so the removal leaves `git status`
clean and a tidying `git restore .`, `git checkout -- .` or `git reset --hard`
cannot write them back. It narrows the accidental route only — the checkout
carries full history, so the bytes stay one `git show` away — and nothing a cell
hides or fails to restore can reach the run PR as a deletion: the collect job unions each
cell's `data/` *add-only* onto a freshly fetched clean `origin/main` checkout —
a file the checkout already carries is never overwritten, and a differing copy
is refused with the checkout's kept — and `assert-paths` rejects any
non-addition that slips past.

A predict cell's writes are held to its own run directory by the tree as well
as by its prompt. After the hide, `fedcourts record-write-baseline` records
every entry under `data/` and copies its files to the runner temp directory;
the first step after the watchdog's disarm, ahead of the restore, is `fedcourts
confine-cell-writes`, which removes what the agent added and restores what it
changed or deleted anywhere under `data/` outside
`predictions/<predictor_id>/<run_id>/`, and notes it in the cell's `flags.json`
([predicted-artifacts.md](predicted-artifacts.md)). The cell artifact uploads
the whole event directory and the collect union adds any file `main` lacks, so
without it a stray file beside the run directory, or an edited `event.yaml` for
an event first materialized this run, would reach the run PR. It runs under
`!cancelled()`, like the restore, and fails the step when a path cannot be put
back. The scope is `data/` alone: the engine state, sidecar logs and watchdog
bundle the harness writes at the workspace root are outside it.

One stray is the cell's whole output. A predictor that names its run directory
as one joined component, `predictions/<predictor_id>__<run_id>/` (underscores,
hyphens or dots between the two ids), has written every file it owes one level
too high, where the confinement would remove them and the cell would land
nothing. Before the comparison the step renames that directory onto
`predictions/<predictor_id>/<run_id>/`, contents untouched, and leaves an
`info` harness note in the cell's `flags.json`. It does so only for exactly one
such directory the baseline did not hold, a real directory with a
`prediction.json`, with the run directory absent or empty and no link on the
way; anything else is put back as any other stray is.

The same step in both cells, and a step of its own in every other job that
starts an engine in a checkout (the back-test, the qp-topic labeler and the
integration-test jobs), takes `AGENTS.md`, `CLAUDE.md` and `.claude/` out of
the tree, skip-worktree first, before the first engine step. They are the development
instructions, which Claude Code and Codex load from the tree unasked, and no
process digest hashes them; a cell's prompt template is its whole contract
([process-version.md](process-version.md)). They are not restored: nothing
after the agent reads them. The cells' engine configuration also carries the
run-time install refusal (`fedcourts cell-policy`,
[security.md](security.md)): the claude step's settings, the codex rules file
the "Configure agent retrieval" step writes beside `.codex/config.toml`, which
`codex-user-setup` copies root-owned into the codex account's home, and the
gemini policy file that step names in `.gemini/settings.json`.

**Gemini keeps a whole prompt template in context.** gemini-cli cuts every tool
result older than the latest one to `tools.truncateToolOutputThreshold`
characters, keeping the first fifth and the last four fifths. The default
(40,000) is under half the predict template, so a gemini cell that reads its
template whole loses the middle of its contract once its next call lands. Every
workflow that writes `.gemini/settings.json` (the predict, evaluate and
back-test cells, and the integration smokes that mirror them) sets the threshold
to 250,000, which is at least twice the largest cell template. The CLI also caps it
at its own estimate of the context the model has left. A test holds every
writer to that floor, so growing a template past half the threshold fails CI
instead of silently truncating the cells.

**The un-aliasing runs before the stamp, and the ordering is load-bearing.**
`stamp-cell --role evaluator` joins each evaluation to the prediction it scored
on the `predictor_id` field; under an alias the join misses and the cell's
`claim_scores` block is *silently* absent rather than wrong (so is
`base_rate_salience_version`, unless the evaluation records a `risk_set` basis,
which fails the stamp instead, and so is an interim cell's harness-stamped
`segment_base_rate`, which reads the application Term off that same
prediction). `validate`'s
evaluation-target check resolves the same join and does fail loudly, so it is the
backstop rather than the detector. The cell's order is therefore: blind → hide
the committed trees → agent → restore them → capture usage → capture retrieval
log → **un-alias** → stamp → validate.
Wiring the un-aliasing and the stamp anywhere else in that sequence produces a
run that looks green and quietly drops a scoring block.

**A judge that keys its candidate directories in the wrong order still lands.**
The contract path is `evaluations/<evaluator>/<alias>/<run_id>/`. A judge
sometimes writes the same three components as
`evaluations/<evaluator>/<run_id>/<alias>/` or as
`evaluations/<alias>/<evaluator>/<run_id>/`: every file the cell owes exists,
under a path nothing downstream reads, so the cell would land nothing and be
owed again at full cost. `unblind-evaluations` first renames such directories
onto the contract path, contents untouched, and leaves a `harness` note in the
cell's `flags.json` naming the ordering it found. It does so only for a whole
reordering: every misplaced directory under the same one of those two shapes,
each holding an `evaluation.json`, none also present at the contract path, no
link on the way, and nothing that would be left behind. Anything short of that
is left exactly as written and the cell fails or lands nothing as it would have.
A third shape is flat: one `evaluations/<evaluator>/<run_id>/<alias>.json` per
candidate and a single `evaluation.md` for all of them beside those files. The
step renames each file to that candidate's `evaluation.json` at the contract
path and copies the shared write-up beside each one, on the same terms: no
candidate written as a directory anywhere, the shared `evaluation.md` present,
and no other alias-named entry in the cell's directory. Moving a file does not
make it valid, so a grade that does not fit the schema still fails `validate`.
When the step un-aliases nothing, or fails, it prints the untracked files under
the event directory (paths only), so the log says where a cell that landed
nothing put its output.

How a cell's output becomes a PR is the same across **run-predict** and
**run-evaluate**: each cell validates its own output and
uploads it (plus a status file) as an artifact rather than opening a PR, and a
final **`collect`** job unions the run's artifacts into **one PR** — merged by
the job itself once `gate` + `paths` are green (`scripts/merge-when-green.sh`,
pinned to the commit it pushed; armed auto-merge alone would wait for an
approval, since it exercises no bypass; the merge hears every check on the
head and waits up to 35 minutes for them, except that code scanning's own
`CodeQL` result check, which the platform can leave in progress long after the
analysis job has passed, is waited on for five minutes once nothing else is
running and then merged past, because a run PR left open holds its cells out
of the rounds that follow) — with
any salvageable partial output split into a single companion **draft** PR. So a
fan-out of dozens of cells yields one (or two) PRs for the run, not one per cell.
The append-only `data/` path jail (`fedcourts assert-paths`) is enforced in
`collect` before the commit and again as the required `paths` check, so an
unattended PR can only add artifacts under `data/`, and never an agent
instruction file or config directory (`CLAUDE.md`, `AGENTS.md`, `.claude/` and
the like) a later cell would load from the ledger as instructions; a schema re-validation and a
secret scan (`fedcourts scan-diff-for-secrets`) run beside it producer-side —
a validation failure downgrades the PR to a draft, while a secret-scan hit
**withholds the branch entirely** (nothing pushed; a redacted report lands on
the run's step summary) since the push itself would publish the secret (see
[security.md](security.md)). A withhold is the scan working, so the collect
job still concludes green, and what tells a maintainer is the
**`withheld-round` alarm**: the job's `post-withheld-alarm` step finds the
open issue "Run output withheld by the secret scan" under that label, opening
it when none is open, and adds one comment per withholding report with the
workflow, the run, the number of cells withheld and the same redacted report.
It is raised too when the scan fires only on the run's roll-up text, which is
then left unpublished while the run's PRs land (the comment says no branch was
recorded), and when the scan ends without writing a report at all. Only an
issue the workflow token opened under that title counts as the alarm, and only
that token's comments count as posted.
A maintainer closes the issue once each run on it is settled; no later run
can tell whether a withheld run was salvaged, deleted or left to a re-spend,
so nothing closes it for them.

For both fan-outs, `collect` also rolls up any
agent feedback (`flags.json`) the run surfaced and posts it three ways — each
gated on the run's secret scan, since flag messages are agent free text — the run PR
body, the Actions summary, and one long-lived **agent-feedback** tracking issue (the
single latched-issue pattern of `data-validation` / `pipeline-health`) — so a note
reaches a durable, centralized home even when a fully-failed run opens no PR.
The roll-up groups flags by case, event, source and theme, one row per group
naming every actor who raised it. The theme is the tracked theme a flag
matches in `src/fedcourtsai/flag_themes.json`, and otherwise its category. An
agent flag on a tracked theme is counted against its issue rather than listed;
a `blocker` or `normalised` flag is always listed, and a harness note is never
counted as tracked. Nothing checks that a mapped issue is still open, so a
theme is retired from the map when its issue closes. A flag file that does not
validate is normalised, not skipped, and the tally counts its cell (*`flags.json`*
in [predicted-artifacts.md](predicted-artifacts.md)).
It also reads the run's own harness-captured `retrieval_log.json` files and, if
any cell's manifest-tool results came back rate-limited, warns in the same PR
body that the shared upstream quota starved this run's retrieval — how many
legible results were throttled, across how many cells, and how many further
cells captured nothing and could not be observed either way. Where *no* cell
could have shown a throttle it says that instead, because capture-blind and
throttle-free must not read alike; a genuinely clean run prints nothing. The
note is harness-rendered from the logs rather than agent free text, so it rides
even the facts-only PR of a wholesale-failed run, where starvation is a live
candidate cause. It is the only per-run record there is: the 429 payload itself
is digested away at capture, so without the marker a starved run and a well-fed
one look identical afterwards. Beside it, the run's `usage.json` records name
every cell whose engine log says it ran on a model other than the one requested
(`served_models`), and a run where every legible log matched prints nothing.

The same walk asks the corpus-side version of that question and writes a second
harness-rendered note beside it: which cells ran a `fedcourts` corpus query
(`query` / `open-events`) and reported not having used the corpus. A query that
times out against the corpus index fails no cell — it finishes and predicts from
whatever else it had — so without a run-level count the only trace is one line
in one cell's report. What the note prints is a **disagreement between two
channels, not a diagnosis**: the *attempt* is harness-captured (a row in the
cell's own log that a command could have been run from — a shell call, or one
lifted out of a code-mode program's source — screened so a `--help` or a `grep`
of the CLI's name is not read as a query, since declining to use a tool is not
the tool failing), while the *service* is the cell's own `tooling.json` line. A
failed query leaves that shape and is the reason it is worth printing, but so
does a cell that queried, got rows, and answered the field on another reading —
and on a code-mode cell so does a call site in a branch the program never took,
since the attempt there is read out of program *text* rather than observed
running. The rows separate none of them, so the note names its cells
(`case/event/actor`, walk order) for a reader to check rather than asserting a
cause. Its denominator
is the cells whose attempt was **legible**, printed against the run's legible
cell logs, because what capture can read of a cell's commands differs by engine
— a code-mode cell's are visible only as far as the lift matched its program —
which is also why the counts are not comparable across engines, nor across runs
whenever capture itself has moved between them. Like the throttle note that
warning stays silent where every attempt was served, and rides whichever PR the
run opens. A cell whose answer cannot be read at all gets its own line rather
than the warning's, because unknown and starved are different claims.

A third line reads the corpus **sidecar's own request log** rather than the
transcript or the cell's report: for each actor, how many of its cells' sidecars
logged no `/v1/query` at all, over the cells whose retrieval log carries that
count (`corpus_service` in [predicted-artifacts.md](predicted-artifacts.md)).
The sidecar answers every engine's `fedcourts query` alike, so this is the one
corpus-use reading that is the same for every engine, and its denominator
does not depend on what capture could read of a cell's commands. A quiet cell sent nothing the service received, whether it had no
need to query, never tried, or its command failed before reaching the service;
the cell's own `retrieval.md` and `tooling.json` say which. It stays silent where every
counted cell queried.

A **capture tripwire** prints beside those — and, unlike them, *also on a
fully-served run*, since it reports on what could be seen rather than on what
happened, and an unseen attempt is least suspected exactly where nothing looks
wrong. It carries its own denominator: cells that called the freeform `exec`
builtin and hold no **manifest** row from inside its program (neither a call
site lifted out of its source nor the engine's record of a settled call), over the cells that
called it at all. Three readings, none separable from the rows — the program
called no manifest tool worth a row, the lift no longer matches the engine's
manifest calling idiom, or the call was an ordinary shell call spelled the same
way (the parser tells those apart by the transcript item's type, which no row
records). It watches the manifest half because capture lifts two idioms out of a
program and each fails on its own: builtin call sites outnumber manifest ones
several times over, so a tripwire that counted them would go quiet exactly where
the manifest spelling drifted. The attempt counts above do read such a cell,
through the other half: a command run from inside a program is lifted into a
row naming the *builtin*, and a lifted row counts where it carries the lift
marker (`call_source` in
[predicted-artifacts.md](predicted-artifacts.md)) **and** names one of the two
builtins that run a command — the patch and plan builtins are lifted too, and
their argument text is prose the program wrote, so a plan step naming the
command would otherwise be counted as the invocation it describes. That path is
additional to the shell one, not a replacement: the code-mode parent row is
itself shell-classed, so a command inside its truncated head slice still counts
on its own. The two halves therefore watch different idioms, which is why the
tripwire is **correlated with** the attempt counts' coverage rather than a bound
on it — a drift on the builtin side would empty those counts for every code-mode
cell while this ratio stayed silent, and only the capture rate climbing back
toward 1.0 would show it. The ratio is there because this is a standing
condition rather than a per-run event.

The same walk writes a third note, and this one is about the **guaranteed-common
input** rather than about a channel: which of the run's cells **reached outside**
the provisioned `record/documents/` set for a court filing, how many such calls
the run carries in all, and — against each actor's own legible-cell denominator
— how many of that actor's cells did it. The provisioned document set is
what every predictor in a fan-out is guaranteed to share, so where it is short a
brief, a cell that reaches past the record and pulls the document and a cell
that does not have not formed their numbers over the same information — and the
fan-out that puts those numbers side by side still reads as one comparison. The
fetch marks the cell's retrieval log and nothing else, so without the note the
split disappears with the run. It is a **record, not a finding**: retrieval is
not fenced, a forward cell may retrieve without restriction, and a predictor
that recovers a brief the pipeline failed to provision is doing the work well —
what moves is comparability, which is why the note splits the cells by actor —
each against its own denominator, in actor order rather than sorted by count,
since this is the one cut that must not read as a ranking — and stops at the
observation. It is a **reach, not an acquisition**: the row is the call, and
whether anything came back is `result_status`'s business, so a refused fetch
counts and moved no information set. Nothing scores or stratifies
on it. Like the throttle and prior-availability notes it stays silent where no cell
fetched, and unlike them it stays off the facts-only PR of a wholesale-failed run, which produced no
predictions for a comparability record to qualify. Read the counts as an
**engine-shaped floor** with four known holes: a call that left no row, a filing
URL past a row's query cut, a hosted web search carrying a bare URL (not counted,
since a search is not a fetch), and, on a log captured before the slice rule
the freeze record dates, a fetch tool called with a prompt beside its URL, whose
slice there holds the prompt alone. The fourth applies only to such logs: under
the rule a call carrying both a `url` and a `prompt` keeps the URL ahead of the
prompt. The holes do not share a sign, so the split between actors is not a
behavioural difference between engines. A log of this run that could not be parsed at all is carried as its own
count rather than read as a cell that reached for nothing
(`self_provisioned_fetches` in [predicted-artifacts.md](predicted-artifacts.md)).

A further note — on **predict** rounds only, since an evaluation carries no
such field — turns the same lens on the run's **own output**: how many of this
round's predictions landed with no `big_case_score`, and whose. The stakes read
is graded by agreement with the evaluators' own reads rather than against a
ground truth, and no figure *imputes* a null — none of them reads it as a zero.
What a null does instead is take the `(predictor, case)` point out of that
predictor's `big_case` tau-b, so its `cases` denominator falls and the
coefficient is recomputed over a smaller set ([metrics/README.md](../metrics/README.md));
the replay's big-case coverage figure and the daily digest's per-case line drop
it the same way, and the **evaluator** panel — which is read from the
evaluations — is untouched. So a cell that never placed the stakes fails
nothing, trips no gate, and narrows the population its own predictor is scored
over, in silence. That is why the note prints each predictor's misses against
that predictor's own cells rather than a single total: the set each one is
scored over is *selected*, and two predictors at unequal coverage rank over
different populations. The denominator is what the run put on the collector —
every prediction of the run in the collected artifacts, salvage cells included,
with a cell that produced nothing outside both counts — so it is a within-run
reading and the note says so. The census counts the two missing shapes apart,
because they are different answers: an explicit `null` carrying a one-line
`big_case_rationale` is the prompt's null branch taken as written, while a null
with no rationale is the contract missed and, on a stamped record,
indistinguishable from a field the cell never wrote (see
[predicted-artifacts.md](predicted-artifacts.md)). It is silent on a round where
every cell answered, and it does not ride the facts-only PR, whose body is
deliberately free of anything an agent wrote. `stamp-cell` says the same thing
per cell as it stamps, one `::warning::` in the cell's own log; this is the
run-level roll-up of it.

Unlike the three retrieval notes above, the census also reaches the collect job's
Actions summary, because a round that dropped its reads is otherwise legible
only by opening cells — and it gets there on the **same terms as the flag
roll-up**, not on weaker ones. Its prose is harness-rendered, but the cells and
predictors it names are named by the ids their own `prediction.json` carries,
read before `validate` has held them to the ledger. So it is bounded and escaped
where it is built, suppressed once anything else has tripped the run's secret
scan (a withheld branch carried the same bytes in its PR body), and otherwise
published only once the census text itself scans clean — which is what covers
the run that opens no PR at all.

The `run-seed` historical walker has its own instance of the latched-issue
pattern: a `guard`
job raises one long-lived **pipeline-health** issue if the checkpointed walk is
ever cancelled or fails (e.g. a chunk overran the job's hard timeout), and clears
that issue, and only that one, when a later walk finishes clean — so a silent, PR-less writer failure still
reaches a durable home. The same job keeps a second one, *OCR sweep failing*,
for a window whose OCR sweep projection did not succeed: that job is
continue-on-error, so its failure leaves the run green, and a sweep that reads
nothing lets forward cells mint on empty scans once their hold lapses.
Separately, every cell may also write a `tooling.json` self-report on its
environment/tooling, committed with the cell's output; only its
`used_corpus_query` line is read per run (it is the served side of the
prior-availability note above), while the report as a whole is scanned across
runs by the `run-ops` report into a tooling-feedback digest. See the
`flags.json` and `tooling.json` channels in
[data-pipeline.md](data-pipeline.md).

A round never names its cases — it derives them. The matrix and plan commands
still take an explicit case list, though, and that is the shape a local dry run
uses: `--body-file` reads a file whose contents are one object,

    ```json
    {"court": "ca9", "docket": 64512345, "events": ["evt-motion-stay"]}
    ```

or a JSON array of the same objects for many (a whole SCOTUS long-conference
list of petitions, say):

    ```json
    [
      {"court": "scotus", "docket": 24001, "events": ["evt-petition-cert"]},
      {"court": "scotus", "docket": 24002, "events": ["evt-petition-cert"]}
    ]
    ```

`events` is optional per case: omit it (or pass `[]`) to target the case's
default events — its **open** events on the predict side, its **resolved**
events on the evaluate side, so already-resolved events are skipped. Every
listed case is multiplied by the registry and its events to produce one matrix
cell per predictor/evaluator × case × event — the same expansion a derived round
performs, which is what makes a `--body-file` plan a faithful rehearsal of one.

`predictors` is also optional per case and narrows the predict fan-out to
the named registry ids:

    ```json
    {"court": "scotus", "docket": 24001, "predictors": ["codex-baseline"]}
    ```

This is the **engine backfill** reading: when one engine's cells failed (a quota
or provider outage) while the others delivered, it prices the engines a recovery
would cost. It is not what stops the healthy engines re-running — the plan's
already-predicted gate is per `(predictor, event)` in its own right
(`event_has_predictions(predictor_id=...)` in `matrix.py`, the same grain the
live channel's selection sweep uses), so a scheduled round over the full registry
drops every engine that already committed a prediction for the event and mints
only the missing ones — which is why a failed engine's cells come back on the
next cycle with no intervention at all. That gate has exactly one standing
exception, and it runs at the same grain: an engine whose every committed cell
on a **reopened** event is out of frozen scope is not dropped, because the
pre-freeze re-predict rule owes it a cell under the blessed process (the
derivation above, and `matrix.reopened_for`). So a backfill whose event is also
reopened mints the failed engine *and* re-mints the ones whose cells are
de-counted, which is what keeps the recovered cohort comparable rather than
leaving one counted cell among de-counted rivals. `predictors` **narrows** the fan-out; it
does not deduplicate it — what it buys is a plan (and a cost) confined to the
engines asked for. Naming an id that is not an enabled predictor fails the plan
rather than silently skipping the engine. The evaluate side ignores the field: an
evaluator always scores every committed prediction for its event.

## Unrecorded outcomes: what pull's outcome detection leaves behind

`run-pull` records `outcome.json` itself only when a decided docket is
unambiguous (a machine-readable disposition, a decision date, and a single open
event). Everything else — an unreadable/absent disposition, no decision date, a
case-level disposition that cannot be attributed across several open events, or
a moment detection refuses to attribute to (one opened after the decision, or
one opened under another petition than its re-docketed number now carries) —
becomes an **unrecorded outcome** (it does not guess): the case lands on the
runner-local unrecorded queue (`unrecorded-queue.json`, the `UnrecordedOutcome`
detection in the library) instead of the git ledger. No issue is filed for
these. Both the pull and live jobs surface each one on the window's Actions step
summary — the count in the roll-up table and a per-case triage list
("court/docket — reason") beneath it — for maintainer triage, because recording
nothing beats a guess.

## A corrected outcome: re-grading the event's evaluations

Correcting a committed `outcome.json` — a disposition relabelled, a judgment
fixed — leaves every evaluation that graded against the old one carrying a
stale `correct`, claim block, and skill record, and `correct` is the
leaderboard's first rank key. The remedy is `fedcourts stamp-cell --regrade`
over **every evaluator on the event**: it recomputes exactly the harness-owned
fields and preserves each record's existing process stamp, because a correction
changes the record's inputs and not the process that judged it. Read
[process-version.md](process-version.md) before running it; the trade (no
`superseded_gradings` trace, so `data/`'s git history is the only record that
the numbers moved) is in [metrics/README.md](../metrics/README.md).

This is a *recompute*, not the re-grade the leaderboard's collapse counts. A
changed rubric or prompt wants the other route — a fresh evaluator run minting
a second `evaluation.json`, which is what `evaluate-matrix --force` re-mints —
and that route is wrong for a corrected outcome, which produced no second
judgment to record.

**Who runs it.** The edited files land under `data/`, so the same ownership as
every other data mutation applies: a dev checkout can run the command and read
the resulting working-tree diff, but nothing it writes can reach `main` — the
commit credentials live only in the writer lane's jobs, and a re-grade is not a
promotion-batch change. That route is `run-repair`'s `regrade-stale` pass, which
executes the command for each named cell and commits the changed
`evaluation.json` files. An agent that finds the correction composes the
dispatch and leaves it where the maintainer will see it (`gh workflow run` is
refused for a session token) — one line per judge in `repair_target`:

```bash
gh workflow run run-repair.yml --ref main \
  -f repair=regrade-stale -f repair_mode=dry-run \
  -f repair_target='scotus/1119228/evt-petition-disposition/20260624T103000Z/claude-judge
scotus/1119228/evt-petition-disposition/20260624T103000Z/codex-judge'
```

The `dry-run` echoes each `stamp-cell` command it would run; re-dispatch with
`repair_mode=apply` to write. Two disciplines the runbook
carries rather than the code: re-grade the whole event, or `validate`'s
`evaluation_correct_agrees` fails the ledger on the half-corrected state; and
re-grade a whole cohort against one committed statpack, since the recomputed
pools are read at re-grade time.

## Recovering a run whose `collect` failed

`collect` is the single writer for a run's agent output, so an all-or-nothing
failure would discard the whole run — one transient artifact download can carry
dozens of successful cells with it. It therefore degrades per artifact, and
what it could not collect is named rather than silently dropped. Three gaps,
three remedies:

| the PR body / run log says | what happened | fix |
|---|---|---|
| *artifact did not transfer* | the cell likely succeeded; its output still exists | **re-run the `collect` job** |
| *no cell output at all* | the cell died before it could report | **let the next round re-derive the cell** — no rerun helps |
| *secret scan did not pass; withholding &lt;branch&gt;* (log), with a redacted report on the run's step summary and on the open `withheld-round` alarm issue | that branch was withheld — its cells' output sits only in the run's cell artifacts | **review the flagged content, then salvage by hand or accept a re-spend** — see below |
| *add-only union refused &lt;path&gt;* (log annotation + step summary) | the cell's artifact carried a different version of a file the branch base already has — normally its run-start copy of a file a deterministic writer advanced mid-run; the checkout's authoritative copy was kept | **usually none** — investigate only if the refused path is inside the run's own cell output, which would mean two writers claimed the same path |

A secret-scan withhold starts with a judgment call the other two rows do not
need. Locate the flagged content first: the scan runs per PR kind, so a hit
withholds only the branch it fired on (the ready branch can merge while the
draft is withheld, or the reverse), and its report names file and line but
never the match. A finding in a cell's file is reviewable in that cell's
artifact — and one in its `retrieval_log.json` or `retrieval.md` names a
live credential, a credential shape, or a keyword assignment rather than the
generic entropy guess, since that heuristic does not read the two files whose
content is the addresses and queries the cell's tool calls carried; a finding in the rendered `pr-body.md` or `run-flags.md` points
back at the cells' `flags.json` free text, which the roll-up quotes; and the
*misconfigured-scan* report is its own case — nothing was judged, so repair
the configuration rather than reviewing content. Read the reported line
*locally, without quoting it anywhere*. A real secret means the output must
not be collected: delete the run's cell artifacts (`gh api -X DELETE
repos/<owner>/<repo>/actions/artifacts/<artifact_id>`) and rotate whatever
leaked. A false positive cannot be released by re-running `collect`: a re-run
executes the ref the run was dispatched at — the scanner it ran included —
so it re-trips the same rule regardless of what has landed since. The
remedies are to **salvage by hand** — extract each withheld cell's run-scoped
output from the artifacts into a data PR before the artifacts' 7-day
retention lapses (the maintainer merges it: no lane merges a hand-built data
PR) — or to **let a later round re-derive the cells and accept the
re-spend**. On **predict** the stranded-run guard holds that decision open for
the case where the withhold left the run with **no branch at all**: matching no
collect PR is what the guard reads as a withheld collect, so it withholds that
run's cells for the census window and says so on the plan, naming the run and
this section. That buys the 48 hours to decide rather than having the next round
decide by spending.

A **partial** withhold — the scan firing on one branch while another is pushed —
is outside it, and knowingly so: the run has a matching PR, so the guard reports
whatever that PR is doing. If it merged, the run is released and the withheld
cells re-derive and re-spend on a later cycle; if it is open, the plan says to
merge it, which lands the other branch and then releases the run without ever
landing the withheld cells. Nothing covers that case, so a partial withhold is a
decision to make while the artifacts are still there.

To salvage by hand and have the guard notice, push the branch to **this
repository**, base it on `main`, and name it `predict/run-<run_id>` with any
suffix (`-salvage` reads fine): the guard matches a head on that shape, so
merging it releases the run the way a writer's own branch would. A branch named
anything else still recovers the output — it simply leaves the guard withholding
until the window ages out. On **evaluate** there is no such guard at all, so a
withheld collect there is re-spent by the next round that derives the same
gradings.

None of the three gaps needs anything held open to be recoverable, which is what
makes an omitted cell safe: an omitted cell is a forecast or a grading still
missing from committed state, so the next derivation finds it again. That is the
property to lean on — not a run PR's appearance of completeness, which is why
`collect` names what it could not collect in the body and the run log.

A **wholesale-failed run** — every cell died, so no ready or partial PR opens —
still records one `attempt.json` fact per failed cell via a small unattended
**facts-only PR** (`<role>/run-<run_id>-facts`, carrying facts alone and closing
nothing). That is what lets the per-cell attempt cap advance
for a persistently-failing cell even when the run itself produced nothing.

**Re-running collect is safe and repeatable.** `gh run rerun --failed`
re-executes only the failed job; the artifact listing is per-run, so it re-lists
and re-fetches the original attempt's uploads. The loop force-pushes its
run-scoped branch, finds-or-updates the PR (reconciling draft state), and
marker-dedupes its reports, so nothing stacks or aborts on a
second pass. A kind whose PR already merged is skipped.

Three caveats:

- **Cell artifacts are retained 7 days.** After that a transfer-lost cell is
  gone and only a fresh round recovers it.
- **`--failed` also re-runs failed *cells*,** and `upload-artifact` rejects a
  duplicate artifact name within a run, so those re-run cells fail at upload.
  `--failed` is the recovery for a *collect-only* failure; when cells failed
  too, land `collect` first and let the next round pick the rest up.
- **On run-predict, land the run first — another round will not stand in for
  it.** The stranded-run guard above withholds every cell that uploaded an
  artifact to a run that has not landed, so a round dispatched inside its
  48-hour window derives nothing and says so on its step summary. Rerun
  `collect` (or merge its PR, or salvage a withheld branch), which commits what
  the cells produced; the guard then releases that run, and any event still
  holding no prediction — including a cell that ran and delivered nothing — is
  re-derived on a later cycle. That costs one round trip where dispatching first
  would cost a whole fan-out's tokens to reach the same ledger.

A rerun discards hand-edits to an unmerged draft branch — it is rebuilt from the
artifacts. Finish a draft by merging it, not by editing and then re-running.

## Graceful degradation on limits

Agent steps (predict, evaluate) are bounded by one **engine deadline**, the
same for all three engines: a cell job sets it once as job env
(`ENGINE_DEADLINE_MINUTES`, 55) and every engine step — claude's action step,
codex's action step, gemini's CLI step — reads it as its `timeout-minutes`. It
sits below the job cap (70), so a run that overruns trips the *step* — not the
job. A step timeout (or a max-turns stop) fails only that step and leaves the
runner alive, so the salvage step still runs (`if: !cancelled()`) and the
agent's partial work survives instead of being discarded with the cancelled job.
Every engine step is `continue-on-error`, and the job's conclusion is decided
by its last step before the log replay, *Conclude the cell*: it fails the job
for any engine step that did not succeed, with one exception, a step the
watchdog reaped (below). So a timeout or a max-turns stop still concludes the
job red, after the tail has run.

The value is measured, not guessed. Across every completed engine step of
`run-predict` and `run-evaluate` on `main` from 2026-08-01 to 2026-10-06 — 1,548
steps — the longest took 13.9 minutes (a predict claude cell), and per engine
the p99 is 11.6 (claude), 9.4 (codex) and 7.6 (gemini) minutes; no step passed
14. The watchdog ends a cell that has completed nothing just under 47 minutes
in, over 3x the longest cell in that window, so a cell that
reaches it with nothing complete is an anomaly worth ending rather than slow work; the rest of the 55
is the completion extension and the escalation margin (below). The jobs that did
run past fifty minutes were the codex runner wedge on an application record,
not work: production predict cells on that docket cancelled at the job cap,
and the integration suite's application-repro leg ran 52–64 minutes on every
dispatch whose codex ran under `drop-sudo`, each with the runner dying before
the engine step recorded a conclusion — while its dispatches under the cells'
`unprivileged-user` codex concluded their engine step in 0.6 and 2.9 minutes. The job cap holds
the deadline plus the setup ahead of the engine step (at most 5.4 minutes
observed) and the capture tail behind it (at most 1.3), with room. A wider
claim — that a cell of some shape legitimately runs past that fire time — would move
this one number, in the three places a workflow-shape test holds equal (both
cell jobs and the integration suite's application-repro leg).

**Gemini's in-step retry** spends part of that deadline on purpose. gemini-cli
ends a turn whose model stream went bad — after its own mid-stream retries —
with a zero exit and an `INVALID_STREAM` error inside its JSON result, seconds
into a cell while sibling cells on the same model complete. A connection the
API closes while a response is streaming is a serving fault of the same kind,
ending the turn on a failing exit whose report says only `terminated`. Left
alone, either cell lands no output and waits for a later scheduled run, by which time a
fast-moving event may have resolved and the cell turned retrospective. So both
cell workflows' gemini step runs `scripts/gemini-cell.sh`, which takes up to
three turns, each a fresh CLI process, under four rules the script states and
`tests/test_gemini_cell.py` drives against a stub engine. Each attempt is
classified by `fedcourts engine-attempt-class` — the local runner's own
classifier over its own signature sets — and only a `transient` verdict
retries: a content-filter or context-length fault, a spent quota, or anything
unrecognized ends the step on that attempt. A failing exit is classified on
the error the engine itself reported, in its result or as the same object on
stderr, and not on the rest of stderr, so a model call the CLI retried and
recovered from does not buy a retry for the client error the turn ended on;
only where the engine reported nothing is the whole of stderr read. A retry
starts only while 25
minutes of the deadline would remain after its backoff (the backoff is 15
seconds per attempt so far, plus up to 15 of jitter): past the watchdog's
three-minute margin and the completion extension by more than the longest cell
observed, so a retry is a
whole fresh chance and not a cell the deadline then kills. It runs inside the
same step, under the same `timeout-minutes` and the same watchdog bracket, so
no retry can carry the step past the deadline. Before the first attempt the
cell's output root is snapshotted (`cell-output-snapshot`), and before each
retry everything an attempt added under it is removed (`cell-output-reset`),
so a half-written file from a failed turn is never read as the cell's output;
an attempt that already wrote the cell's judgment artifact is not retried while
that artifact holds to its schema (`finalize-validates`), since the retry would
discard finished work; one whose `prediction.json` or `evaluation.json` its own
model refuses is retried, since the cell's tail would refuse that output and
the cell would otherwise wait for a later round. The check is the artifact's
model alone, so a cell that is valid but incomplete is kept as it is. Nor is an
attempt retried that wrote the cell's `flags.json` — a disclosure (in a replay
cell, of outcome-revealing material) that a fresh session would know nothing
of, so the reset declines rather than discard it. Files an attempt leaves
outside the output root are not reset; the cell contract writes nothing there.
The telemetry log stays in place across attempts — gemini-cli opens it for
append — so `usage.json` and `retrieval_log.json` count every attempt's tokens
and tool calls, failed turns included. The step's exit status is its last
attempt's, with one exception: a last attempt that exited non-zero on a fault
the engine itself reported, after the cell's work was whole, concludes the
step clean. Reported means the error object in the engine's result or on its
stderr (`engine-attempt-reported`), under a `transient` or `permanent`
verdict; a turn ended from outside (the deadline's signal, a crash) leaves no
such object and stays failed, as does a spent quota, an unclassified fault,
and any step the watchdog has acted on. Whole
means every file the cell owes is present, non-empty and, where JSON, parsing
(`finalize-complete`, the completion sentinel's own test) and every judgment
artifact holds to its schema (`finalize-validates`); the fault then cost the
cell nothing, a zero-exit fault over the same output already ends the step
clean, and the cell's tail still validates what it lands. Each
non-`ok` attempt leaves a `::warning::` naming the cell, the
verdict and, where the engine reported one, its fault in one screened line
after `engine said:` (`fedcourts engine-attempt-fault`): the result's error,
else the error object a failed exit leaves on stderr, else stderr's last
non-frame line. A cell that
still lands nothing is named by its record step in a `::warning::` too, beside
the failure fact the collect job records against its attempt cap (`no_output`,
or `quota` when the whole engine produced nothing); the job stays green, as
collect needs it to. The
claude and codex steps have no equivalent: they are pinned actions, which a
step cannot loop, and each of those CLIs retries transient API faults itself.
The back-test's own Gemini runner (`GeminiRunner`, which `run-backtest` drives
with a real engine) meets the same fault under the same rules, in Python. The
lane's executor keeps each turn's stdout as well as its stderr while writing
both, lane-prefixed, to the log live; the runner classifies every attempt with
the same classifier, retries only a `transient` one under its own attempt cap
(the `runner:` section of `config/tracking.yaml`), and resets the cell's
output root to its pre-attempt snapshot before each retry, never past a
written judgment artifact that validates, or a `flags.json`. The reset covers
only that root: scratch an attempt wrote elsewhere under the work root
survives a retry, as it does in the cells' in-place retry. These rules hold
for a non-zero exit too, so unlike claude and codex — which retry a transient
non-zero exit in place, without a reset — a Gemini cell that already wrote its
judgment is not retried, and its non-zero exit is an `engine-failed` lost cell
unless the engine itself reported the fault and the cell's output was already
complete and valid, which keeps the output as the cell step does. A zero-exit turn that is
not retried keeps whatever it produced; one
that produced nothing is a classified failure — an `engine-failed` lost cell,
or a spent quota that finishes the engine for the campaign — rather than a
cell that silently wrote nothing. Two things differ from the cell step: the
wait before a retry is the runner's exponential backoff (2 seconds doubling,
capped at 30, under full jitter), shorter than the step's 15 seconds per
attempt so far, and there is no deadline floor, since a back-test cell runs
under the job's cap rather than a per-step engine deadline.

Agent steps need more than that bound, because a step can stay `in_progress`
straight through its own timeout until the *job* cap cancels the runner — and a
cancelled job runs none of the salvage tail and has its logs dropped by GitHub,
so the hang erases its own evidence while spending the whole budget. The pinned
engine actions carry no timeout input of their own, so every cell's engine steps
are bracketed by an **arm/disarm pair** around a runner-level watchdog
(`scripts/engine-watchdog.sh`): armed once before the first of them — under the
cell's refusal gate where it has one, which on predict is the whole of its
condition, and ungated on evaluate, which has none — and disarmed the moment the
last ends however it ended. The arm step derives the watchdog's fire time from
the same engine deadline, a three-minute margin and the completion extension
(below) under it: the watchdog's own escalation
(three graces of 30 seconds, each plus up to one 10-second poll) takes two
minutes at worst, so a step it ends has concluded before the runner's own step
timeout would act, and the deadline is one number rather than one per engine.
Every engine is bracketed, not only the one whose hangs have been observed —
both of the watchdog's triggers read the step and the cell's files rather than
anything engine-specific, so the guard is engine-agnostic by construction.

**The completion sentinel** is the trigger that saves work, and it exists
because of what the hang actually looks like: the agent writes every output file
its contract names, self-validates them, prints its closing token count — and
then the step's *teardown* never concludes, so the job cap deletes finished,
valid work. The arm step therefore resolves the cell's required outputs up front
(`fedcourts cell-outputs`). The set is the **prompt contract's**, resolved
through `fedcourtsai.paths` so nothing spells a filename: for a predict cell
`prediction.json` — the artifact `finalize-produced` probes — plus
`reasoning.md`, `predicted_reasoning.md`, `retrieval.md` and `tooling.json`; for
an evaluate cell one `evaluation.json` + `evaluation.md` per candidate staged
under `record/blinded/`, named by staging **alias** because the un-aliasing runs
in the cell's tail long after the sentinel must recognize them, plus the judge's
own `retrieval.md` and `tooling.json`. The filenames are fixed rather than read
back from the pointers inside `prediction.json`, since the sentinel has to
resolve them before anything has parsed that file. `flags.json` is excluded —
written only when there is something to flag, so requiring it would leave the
sentinel unable to fire on an ordinary cell — as are `usage.json` and
`retrieval_log.json`, which the harness writes after the step this reaps.

The list reaches the watchdog as environment — never as a file, since the agent
owns the output files such a list would name (its own subtree, whatever its uid)
and a list it could rewrite is a list it could satisfy without doing the work. The watchdog polls for all of them to exist, be non-empty and
(for JSON) parse, and then for the output directory to go **quiescent** for five
minutes, so an agent revising a draft is never cut off — the committed retrieval
logs show a predict cell going 104 seconds between completing its file set and
its next write to one of them, so the grace is set clear of the observed
distribution rather than at its edge. On complete and quiet it
captures the runner's state — a process forest and socket table taken *after* the
agent finished, which is the one reading that can name whatever holds a finished
step open — and ends the step's process tree. It records the reap only when it
actually found a tree to end: a step that concluded on its own in the meantime
leaves nothing to signal, and a marker written before that discovery would tell
the tail "the watchdog ended this step" about a cell it never touched. Where no list could be resolved, or
where the runner has no `python3` to parse with, the sentinel stands down and
says so, leaving the deadline as the only bound. The step concludes, the tail runs, `status.json` records
produced+validated, and `collect` picks the cell up as **ready** — a reaped step
is counted as an agent that finished, because the watchdog only ever reaps one
that did. The job concludes green on the same reading: *Conclude the cell*
excuses a reaped engine step, so a run whose every cell landed its work does
not report a failed lane for the manner of one step's ending, and the reap
stays visible on the run as the disarm step's warning annotation and its
section of the job summary, with the `REAPED` marker in the cell artifact for
as long as the artifact is retained. Nothing committed records a reap, so a
count of reaps over time is a read of run annotations. The parse is deliberately all the sentinel asks: schema truth is the
tail's `validate`, which routes a malformed cell to the draft PR, and that is
strictly better than the job cap destroying it.

**The completion extension** is what a cell gets when the fire time arrives
with its outputs complete but its five quiet minutes not yet run out. That is
not the wedge that completes nothing; it is the reaper's own case met late,
seen where a Gemini cell lost the front of its budget to a retried attempt,
wrote and validated every file, and its engine then sat retrying its closing
model call — with the fire time falling five seconds before the grace would
have reaped it. So the watchdog defers the deadline once, by the extension the
arm step hands it (`COMPLETION_EXTENSION_S`, 320 seconds: the grace plus two
polls, so a last write made at the fire time can still be seen quiet), and goes
on asking the reaper's question. The standard does not move: the cell is reaped
only when complete and quiet for the full five minutes since its last write,
and its `REAPED` marker carries `deadline_extended_s`. A cell still writing
through the extension, or one that takes a required file away during it, meets
the deadline; a cell with nothing complete at the fire time is never extended.
The arm step takes the extension out of the fire time as it does the margin, so
the latest moment the escalation can start still leaves it the whole margin
inside the step's timeout.

**The deadline** is the second line, for a wedge that completes nothing. At the
fire time above it captures the runner user's process tree, the socket table
and a listing of the codex home — first, so the evidence exists whatever the
kills then do. Under the cells' `unprivileged-user` codex two of those are
thinner: the agent's own processes run under the separate account, outside a
runner-uid process listing, and the codex home it lists is the workspace one
(config only) until the disarm step surfaces the rollout into it. It then kills the engine, which fails the *step* and hands the cell back to the salvage path
above — which is also what makes the sidecar-log step run, so those logs land in
a job log that now survives. (The engine pattern names codex's invocation; on
any other engine it matches nothing and the escalation goes straight to the
step's tree, the same path a never-spawned engine takes.)

Killing the engine only ends the step when the wedge is *in* the engine. A
wedge in the action's node wrapper, or in a phase that runs before the engine
spawns, leaves the step `in_progress` with nothing engine-shaped to match — so
after a short grace the watchdog ends the step's own process tree, and does so
immediately when no engine matched at all. It finds that tree by **parentage**:
the runner starts each step as a child of its per-job worker process and runs
one step at a time, and one job owns the whole hosted machine, so the worker's
live children are the step, whatever the pinned action's command line happens
to look like.

Under the cells' `unprivileged-user` codex the agent process belongs to a
separate account, not the runner user, so it never appears in the runner-user
process tree and a runner-user `kill` cannot signal it directly; the watchdog
reaches the action's runner-user wrapper and, by parentage, the step tree that
roots it. That makes the deadline defence-in-depth here rather than a
load-bearing bound: `unprivileged-user` removes the mid-job account mutation
that produces the teardown-hang wedge in the first place, and the step's own
`timeout-minutes` is the hard backstop — not because the runner can signal the
separate account (it runs at the watchdog's own uid and cannot) but because it
*concludes the step itself* when the deadline passes, whatever is still alive
under the other account. The sentinel's early-conclude reads the cell's output
files in place to decide completion — they are codexcell-owned but world-readable
at their default mode, and the chown-back to the runner does not run until the
disarm step, after the watchdog is stood down — then ends the step by the same
wrapper-and-parentage path. Because a concluded-but-not-killed codex process can
orphan under the separate account and keep writing, the disarm step (and the
integration legs' teardown) `pkill`s that account before it surfaces the rollout
and chowns the output back, so no orphan races the handoff — the one place the
runner's retained sudo reaches across the uid boundary, and it reaches it to
*stop* the account, not to read it.

**The thaw guard** sits over both triggers, and it is the one condition under
which neither of them ever signals. An engine sandbox can suspend the watchdog
process wholesale — SIGSTOP, or a cgroup freeze — for as long as the agent runs,
and the sandbox's exit at the agent's finish resumes it. The deadline is
measured against the wall clock rather than counted in polls, so that a slow
pass can never delay a fire; the same property means a resumed process reads
an expired deadline the instant it thaws, and the tree it would end is the
step's *teardown*, which is exactly where the sandbox's exit has just left it.
So the loop also reads the wall clock **between its own passes**: a pass that
arrives more than a threshold after the one before it is time this process slept
through, and from there on the watchdog observes rather than acts. The reading
is taken wherever it is about to act, not once per pass — at the top of the
loop, at the reaper's door, and at the deadline before anything is signalled —
because a freeze can land in the middle of a pass as easily as in its sleep, and
a thaw would otherwise resume straight into the action it interrupted. No engine
kill, no tree kill, no reap, and none of the three markers the disarm step reads
as an action — because none was taken. The rule is absolute rather than
conditional on how finished the outputs look at the thaw: complete output on
resume is the *expected* reading of a suspension, so a reap keyed on it would
fire on every suspended run, and the time the watchdog slept through is the time
the step spent doing the very thing the kill interacts with. What it does
instead is record the lost seconds in a `SUSPENDED` marker, capture the runner's
state read-only — a process forest from inside a window the escalation would
otherwise have ended — and exit. The disarm step reads that marker like the
acting ones, so the run summary carries the note and the bundle rides the
artifact. The cost is stated in the same breath: that cell has no watchdog for
the rest of its run, so a genuine wedge following a suspension is bounded by
the engine step's own `timeout-minutes` — the same engine deadline, three
minutes later — rather than by the watchdog: the safe direction while the kill
is the act the deaths follow, and the reason the threshold is set where no
ordinary latency can reach it. A run that is never suspended detects nothing
and both triggers behave exactly as above.

Two questions decide what is signalled, and the refusals that answer them are
what make a kill on a live runner safe. The first is asked of **every** target.
*May this be signalled at all?* — the worker is read as an anchor and never
signalled, since killing it force-kills the job, the exact outcome being
prevented; three independent refusals enforce it, the anchor's own pids, any
process whose arguments name runner infrastructure (or whose arguments cannot
be read at all), and the watchdog's own ancestors. The engine's own pattern
match passes through them too, so a mis-set pattern cannot reach past the
processes it was meant to name.

The second is asked only of the **root** of the tree. *Is this the step the
watchdog was armed for?* — because parentage alone would also name whichever
step is running *later*, and the tail steps that salvage the cell are children
of the same worker. It is answered by start time: the guarded step began just
after the watchdog was armed and has been running ever since, so a candidate
older than the watchdog itself is refused (a sidecar, the model proxy, an
orphan of an earlier step) and so is one younger than the trigger's own
reference moment. At the deadline that moment is half the deadline ago, which a
tail step — seconds old when the deadline lands — falls under. At a sentinel it
is sharper: the step that wrote the output began before the output was complete,
and a tail step cannot have, so the sentinel's own timestamp is the ceiling.
That is what lets a reap end a step the deadline's floor would have refused for
being younger than a deadline it never reached. Descendants are
deliberately never asked it — they are the guarded step by parentage, and most
of what holds a wedged step open is spawned during the step's run, so testing a
descendant's age would refuse exactly what the tree kill exists to reach. What
is ended is the tree recorded at that moment, re-verified by pid and arguments
before each signal so a recycled pid cannot be hit, plus whatever that tree has
spawned since. The bundle rides the cell's
artifact under `engine-watchdog/`, which every logged-in GitHub user can
download for its retention window, so it carries shapes and metadata only: the
session rollout stays on the runner and the disarm step distils its item shapes
(`codex-item-shapes`) in its place, and a gemini cell's client-error report —
the request a model call was refused over, which is the cell's prompt, record
text and retrievals — stays there too, with the refused request's shape
(`gemini-error-shapes`: turn order, part kinds and sizes, function names, HTTP
codes and status names) joining the bundle as `gemini-error-shapes.json`
whenever a report or a telemetry `api_error` record exists. Now that the bracket is every engine's, the
bundle's exposure is too — a claude or gemini cell uploads the watchdog's own log always,
and the process forest whenever the watchdog acts. It is the same class of
publication the codex cells already accepted, widened from one engine to three:
argv and kernel state for this runner user, never a file's contents, and a
maintainer weighing it should read it as three cells' worth rather than one. The `collect` job commits `data/` alone, so
none of it reaches the ledger.

**What a firing looks like.** Every account the watchdog leaves is on the
runner — its log, the marker it writes when it acts, and the bundle — and that
is enough because acting concludes the step, so the tail that publishes them
runs. The disarm step turns a marker into a `::warning::` annotation naming the
cell and a step-summary section quoting the marker; it brings the bundle into
the cell artifact; and on `FIRED` or `STOOD_DOWN` — the two deadline outcomes —
it publishes `deadline=true`, which the status step records in the cell's
`status.json` as `engine_deadline`. That field never makes a cell ready (a
deadline stop is not a clean finish, so `agent_ok` stays false); it names the
cause, and the `collect` job renders it into the draft PR's reason column as
*engine deadline reached* in place of *agent stopped early* — or, for a cell
that wrote nothing, as *no output (engine deadline reached)* in the run's
failure facts — which is the record that outlives the run's annotations. A reaped cell's `REAPED` marker
reads the other way, as the success its work was. The disarm step reads every
marker from the runner-temp copy the watchdog wrote, not the workspace copy; an
engine that runs as the runner user could still plant one there, which
*SECURITY.md* states as a residual.

What salvage looks like is uniform across **run-predict** and
**run-evaluate**: each cell records its status and uploads its output
(`if: !cancelled()`); the `collect` job then routes a cell that did not finish
cleanly — or whose output failed schema validation — into the run's **draft** PR
(never the unattended ready one), and a cell that produced nothing is warned
about rather than committed. A run that finished cleanly is
unaffected: the draft path only triggers when the agent stopped early.

## Pausing the tournament without pausing ingestion

`seed`/`pull`/`live` (cheap, API-budgeted) and `predict`/`evaluate` (the model
spend) can be run independently. Both fan-outs are held the same way, because
both have the same shape — a schedule and a hold, and no seam between stages to
withhold:

| Lever | Scope | Effect |
|---|---|---|
| **decline the `review` hold** | one round | the plan is recorded on the run's summary and no cell spends; the lane keeps deriving |
| **disable the workflow** (`gh workflow disable run-predict.yml` / `run-evaluate.yml`) | the lane | every trigger stops — schedule and dispatch alike; no round is planned |

The hold is the per-round lever and needs no configuration at all: a plan that
should not spend is rejected in the Actions UI, and the next cycle derives the
backlog again. The disable is the standing lever, for a lane that should stop
until someone re-enables it. Ingestion is untouched by either — the corpus keeps
refreshing and outcomes keep being recorded, so a pause costs prediction/grading
coverage for that window, never data. A full tournament pause needs both lanes
disabled, and neither implies the other.

Both are lossless for the same reason: the backlog is a condition on committed
state, re-derived from scratch on the next cycle, so nothing has to be replayed
when the lane comes back.

**Holding predict is lossless, and resuming needs no backfill.** The predict
queue lives in the corpus, and every round reads it fresh. A **selected** case stays queueable for as long as any
enabled predictor still *owes* an open event, and the live channel's selection
sweep re-polls that set each cycle — plus the cohort-completion candidates
below (`pipeline/live.py`, gated per
`(predictor, event)` on `event_has_predictions(predictor_id=...)` from
`matrix.py`), debounced to daily by `predict_queued_at`. Owed is per cell, so a
case where two of three engines committed a prediction and one quota-failed is
still swept for the missing engine — the same grain the `predict-matrix` plan
gate uses to re-mint only the not-yet-predicted engines. So a held window costs
that cycle's coverage and nothing else.

The drain is paced, not instant: the sweep is capped at
`salience.sweep_cases_per_cycle` (25 in `config/tracking.yaml`) and works stalest
first, so a backlog larger than the cap spreads over the following cycles — the
same behaviour [salience.md](salience.md) describes. A case **latched out of
scope** (`predict_excluded`) is never queued again at all. A case that is merely
**unselected** re-enters the sweep on two grounds — the merits bypass (the Court
granted it, so the cert funding question no longer applies) and **cohort
completion**: an event of it already carries a committed prediction, that cohort
is one a claimable board will count once the event resolves and is graded, and some enabled engine is missing from it, so
the sweep re-admits the case and queues *only those events*. Selection decides
which petitions earn a forecast, and a case selected when its run fired can drift
below the line before every engine landed, leaving a partial cohort with no path
back — the distribution transition has already passed and the funding gate
refuses it. Finishing that cohort buys the missing engines on a case the project
already paid to predict. The narrowing carries two bounds on that ground: queueing
the case's *other* open events would buy new cells on a case the gate declined,
and completing an event whose cohort sits wholly outside the frozen process scope
would hand the board an event scored on the completing engine alone. A deferred
case the ledger holds nothing for is not even a candidate. The second of those
bounds has one exception, and it lives at the **scheduled** predict backlog's
seam rather than this one: the pre-freeze re-predict rule re-owes a wholly
de-counted cohort, because it is re-minted for every engine at once and so
completes rather than manufactures a comparison (*The predict/evaluate matrix*
above). This sweep does not apply it, and the reason is a channel rather than
a capability: the rule's licence travels as the backlog deriver's own
`reopen_events`, which this seam neither reads nor writes. So a de-count's
re-predicts arrive on the scheduled round, not on the live cycle. What a number off a
completed cohort does and does not support is in
[salience.md](salience.md). The per-cell owed check also
honors `predict.max_attempts_per_cell` via the ledger-derived failure facts
(described below for evaluate), so one `(predictor, event)` cell that fails every
attempt cannot re-queue forever while a sibling engine still owed the same event
is swept normally.

Held windows are marked **held** on the run
log and the step summary rather than reported as dispatched, so a growing
backlog is legible as a paused channel and not misread as a stalled fan-out.

### The evaluate queue is level-triggered too

Resolution latches closed: `upsert_events` never re-emits an event a poll already
reported as resolved. So an evaluate round that fails, is declined, or never runs
cannot be recovered by waiting for the resolution to come round again — the corpus
push and the outcome commit both landed already, and the outcomes and predictions
would sit there with nothing left to grade them.

The **evaluate backlog deriver** (`pipeline.pull.derive_evaluate_backlog`) is what
makes that impossible. It asks a question about committed state — which resolved
events have a prediction and are missing at least one enabled evaluator's
evaluation, or hold a grading made before the event's opinion landed (below) — so the answer reconstructs itself from the ledger every time it is
asked, and a lost round is simply re-derived.

Two callers ask it, with different authority (see [cli.md](cli.md) for the
command-level contract):

- **`run-evaluate`'s own schedule**, at plan time, is what the fan-out actually
  runs on: `evaluate-matrix` with no `--body-file` derives the backlog and fans
  out over it. It reads only — the corpus of record is writable from the writer
  jobs alone — so it writes no `evaluate_queued_at` stamp and needs none. The
  plan's already-graded gate is the idempotency: re-deriving an unchanged backlog
  re-mints nothing once the gradings are committed, while a cell that was *not*
  graded is work still owed and should re-mint.
- **Each `pull-all` / `live-poll` cycle**, whose `pipeline.pull.evaluate_backlog`
  appends the derived cases to the same evaluate queue the fresh-resolution path
  feeds and reports the queue's size on the run log. It hands the work to no
  one and writes no `evaluate_queued_at` stamp: the scheduled lane holds off a case
  stamped today, and it is the only actor that grades what this scan finds, so
  a pull-window stamp (five of the eight daily windows precede the evaluate
  slot) would rotate owed gradings away from the one lane that can clear them.

It mirrors the predict selection sweep, with one deliberate difference and one
deliberate similarity:

- **Different:** it is purely local (git ledger + corpus, no network), so its
  `evaluate.backlog_cases_per_cycle` cap bounds model spend and PR volume, not
  request rate. On the scheduled lane that cap and the cron's cadence are the
  whole of the pacing.
- **Same:** the `evaluate_queued_at` corpus column keeps the sweep's ordering
  semantics — stalest stamp first, a case stamped today held to tomorrow. No
  standing lane writes it: the scheduled lane is read-only and the pull lane
  deliberately leaves it alone, so the hold is vacuous in practice and the
  deriver orders on a key it never advances (rows never stamped sort by case
  id). The trade is deliberate: above the per-cycle cap the ordering no longer
  rotates, so a stuck head — planned but never graded, recording no failure
  fact — is cleared only by a grading landing or the per-cell attempt cap,
  where the retired stamp would have rotated past it (and, worse, past every
  owed case daily). That column is scheduling metadata — the backlog itself is
  re-derivable from git — so losing it costs at most a duplicate round, never a
  grading.

**A decided merits event waits for its opinion body — for a bounded time.** The
live poll writes a merits `outcome.json` the day the judgment latches, so the
next daily tick would otherwise grade the event before the opinion reaches the
corpus, and every semantic claim would mask on `not-ingested` — a grade about
the pipeline's coverage, not the opinion. So `evaluate-matrix` **holds** a
decided merits event (a declared merits moment whose committed outcome records a
judgment) while its case has no majority body to stage, for up to
`OPINION_HOLD_DAYS` (14) days after the outcome's `resolved_at`
(`matrix.opinion_hold`). A body is there once the per-opinion record stores the
Court's own opinion deciding the case, which its daily read of the Court's
opinions listing usually does the day after the decision, or once the row
carries an enriched body (`matrix.body_presence`). It waits only for a body that
can arrive: a DIG or an equally divided affirmance publishes no majority opinion
(`matrix.BODILESS_JUDGMENTS`), so neither is held. The moment the body lands it is graded on the next
tick; on the release day it is graded regardless, masking on `not-ingested` if
the body never came. A body that lands after such a grading puts the event back
on the backlog once: every judge that graded it under a single run, in or
before the newest run carrying the mask, grades it again, so all of them read
the same full slot, and a judge holding a second run is settled whatever that
run says
(`matrix.owes_grading_with_body`). The second grading supersedes the first on
every board and deletes nothing; `evaluate-plan` lists those cells under
`second_gradings_opinion_landed` and counts them in
`counts.cell_ledger.second_grading_cells`, inside `would_mint_cells`. The hold, and the backlog derivation under it, are counted
on the run id's day, so the plan report re-derives exactly the cases and held
cells the matrix step derived; `--force` does
not lift it, since a re-grade inside the window would read the same empty slot;
and a row the plan cannot read is not held, so a read fault grades as before
rather than delaying. `evaluate-plan` lists every held cell under
`held_awaiting_opinion`, each with a `held: awaiting opinion` reason naming the
resolution date and the release day, and counts them in
`counts.cell_ledger.held_awaiting_opinion_cells`. The deriver lists a case whose
every owed event is held but gives it no `backlog_cases_per_cycle` slot — it
mints nothing that cycle, and since the stamp-free deriver re-derives the same
head every cycle, counting it would starve every other owed grading for the
whole window. What usually ends a hold early is the live job's scoped
enrichment step (`enrich-opinions --awaiting-grading`, above), which fetches the
body within hours of the latch and retries each full live window (four a day)
until it lands. The hold
moves *when* a decided merits event is first graded, never what it is graded
against; its pre-registration standing is a dated entry in
[freeze-record.md](freeze-record.md).

Because the gate reads *committed* state, it cannot see a round whose collect PR
has not merged. What bounds a second derivation there is `run-evaluate`'s
concurrency group, which serializes every backlog round of the workflow
regardless of trigger — not the gate. A pilot round, of either kind, takes a group
of its own, since it commits nothing for a backlog round to overlap. Note what
a group does and does not buy: it keeps two rounds from overlapping, but the
next round plans the moment it releases, which can be well before the previous round's collect PR merges. Predict closes that
remaining window with its stranded-run guard; evaluate has no equivalent.

The neighbouring window evaluate does close. A run checks out the commit it was
**created** at, so a round that waited in the group plans on a ledger from
before the round ahead of it merged, however long it waited, and the gate would
read every cell that round graded as still owed. Before the matrix step, `plan`
fetches `main` and lists the files it holds under `data/cases` that the checkout
lacks (`git diff --name-only --diff-filter=A`, tree to tree, so the shallow
checkout is enough and nothing from the newer commit is checked out).
`evaluate-matrix` reads the listing (`--graded-on-main-file`) and withholds each
cell it names a committed grading for, with a `::notice::` and a section on the
run's summary; the plan report counts the same cells as
`withheld_graded_on_main`. Nothing is left to land for such a cell: the next
round reads a commit that holds the grading. The listing fails open: where the
fetch or the comparison did not answer, no listing is written, the step warns,
and the round is planned on its checkout alone. A pilot round skips the step.
The backlog derivation itself still reads the checkout, so a queued round can
spend its `backlog_cases_per_cycle` cap on cases the listing then withholds and
mint nothing while gradings beyond the cap are still owed; the next round
derives them.
What stays uncovered is a round whose output has not reached `main` at all (a
failed `collect`, or a collect PR still open) when the next round plans.

The cron's cadence and `backlog_cases_per_cycle` pace re-queuing but have no
ceiling, so a cell that fails *every* attempt (a persistent quota wall, a
malformed record) would re-queue forever. The **ledger-derived failure facts** are the backstop: the corpus-blind
`collect` job writes one committed `attempt.json` per failed cell into the git
ledger, and the deriver counts them (`matrix.cell_failure_count`). Once a cell
reaches the `evaluate.max_attempts_per_cell` cap the deriver stops re-deriving it.
The count keys on **cell identity** (actor + event at a seam), not process
version, so a cell retried under a newer version still counts against the same
cap; and it is keyed per (evaluator, event), so one exhausted cell never
suppresses a sibling evaluator still owed the same event. The facts live in the
git ledger, not the corpus, so ingestion never touches them; a wholesale run
failure that opens no PR commits no facts (that tail is left to the loud stall
comment) — losing a would-be fact costs at most a duplicate trigger, never a
grading.

Re-queueing costs nothing but latency: the scoring surfaces count one grading per
(case, event, predictor, evaluator) — newest by harness clock — so a re-queued
grading supersedes rather than double-counts (a fresh `evaluation.json` the
collapse counts, not the in-place recompute a `regrade-stale` repair dispatches), and the
`evaluate-matrix` plan gate drops a
cell whose judge has already graded the event (per evaluator) so a re-derivation
spends model tokens only on the *missing* judges. The one grading the gate lets
through twice is a decided merits event's, graded on the `not-ingested` mask
before its opinion body landed (above). The gate works at (evaluator,
event) grain, which carries one accepted limitation: a prediction committed
*after* a judge graded the event is not re-scored by that judge, short of that
second grading. What the coarse
grain buys is the spend, and what it costs is a coverage gap that falls
differentially — an engine whose cells backfill late accumulates fewer scored
events than one that ran on time. The leaderboard publishes that gap rather than
leaving it to a ledger scan: every entry carries its own `events_scored` against
the board's union, and `fedcourts leaderboard` warns when they are unequal
(`metrics/README.md`).

Pausing evaluate costs latency alone, for the same reason: a cycle that never
ran re-derives on the next tick rather than being lost. Its levers are the same
two predict's are (see *Pausing the tournament* above), and a full pause of both
lanes needs each lane's own disable.

### Recovering from a manual disable

A workflow paused with a disable (`disabled_manually` in `gh workflow list
--all` — the bare listing hides disabled workflows, and the ops report
gives the state no distinct marker, so the `--all` listing is the one
surface that shows it) comes back in two steps, and neither of them is a
backfill:

1. **Re-enable — the maintainer's act.** `gh workflow enable <workflow>` (or
   the Actions UI); an interactive session's token is refused on it, like every
   workflow-administration call, so an agent session composes the command and
   continues with what does not depend on it. Nothing accumulated while the
   workflow was disabled, because nothing was ever handed to it: the scheduled
   events GitHub dropped named no work, and the work itself sat in committed
   state the whole time.
2. **Wait a tick, or dispatch one.** The next scheduled round derives the
   backlog that grew during the pause and plans it; `workflow_dispatch` runs
   one immediately if the wait is too long. That first round back is where the
   pause's cost shows up and clears — subject to the per-cycle caps, so a long
   pause drains over several rounds rather than one.

**The hold, not the enable, is the spend gate.** A resuming round starts
at the plan job, which renders a fresh plan report, and the matrix waits behind
the approval job on the `review` environment's required reviewers — or, for a
predict, evaluate, summarize or topic-label round within the auto-release caps and budget,
binds `review-auto` at once. So a
recovery cannot leak spend past the hold or those caps, and the fresh plan re-anchors the
already-predicted gate and the stranded-run guard exactly as the review-hold
rules above require. Two outcomes of that first round back are the machinery
working, not the recovery failing: with cells sitting in an uncollected run's
artifacts, or sitting on a collect PR that has not merged, the stranded-run
guard withholds them for its 48-hour window and the plan says so on its step
summary (*Recovering a run whose `collect` failed*, above); and an event that
resolved during the pause is dropped by the forecastability re-check, working
across the gap.

## Snapshot sequencing

`run-pull` pushes factual snapshots **to the corpus** — the per-case content
store plus the `corpus-push` of the index — before it stamps the predict queue,
and each predict round's schedule sits after an ingestion window's cap, so
`run-predict` — a read-only corpus consumer (its plan job pulls the index for the
backlog scan; its cells provision from the content store and query the index
through the credential-holding corpus sidecar) — sees the
snapshot it must predict from. Raw facts never go through PRs (they are
CourtListener data, not agent output); agent outputs (predictions, evaluations)
always do.
