# Security setup (operational runbook)

The concrete configuration behind the invariants in [SECURITY.md](../SECURITY.md):
the GitHub App, the Zenodo archiving integration, branch protection, the `prod`
environment, and the S3 roles.
SECURITY.md says *what* the invariants are; this says *how* they are wired, so a
maintainer can reproduce or audit the setup.

## The GitHub Apps

Commits and PRs that must start something downstream are made with a **GitHub
App installation token** (`actions/create-github-app-token`), never the default
`GITHUB_TOKEN`: events created with `GITHUB_TOKEN` do not trigger other
workflows (GitHub's loop-prevention), so an agent PR opened with it would never
start CI. The inverse is the rule for every issue write in this repository —
the run-log, data-validation and pipeline-health alarms, the daily digest, flag latching — which must
trigger nothing and so rides the ambient token instead.

The token comes from one of **three Apps in use, matched to the lane's
trust**: the data/dev split mirrors the two S3 roles, and the **dispatch App**
starts workflows and does nothing else. A fourth is installed but referenced by
no workflow (below). The split is what makes "data
writes land directly, everything agentic
lands via a PR" an *identity*-enforced invariant rather than a policy the
agent is merely instructed to follow (that a PR into `main` is *reviewed*
is enforced by `main: require approval` for every identity off its bypass
list, below; for the three on it the bound is the checks and the `paths`
jail (the dev App's unattended merges), the writer jail (the data App), or
`AGENTS.md`'s convention (the admin role)):

- **data App** — used by the deterministic writers `run-pull`, `run-seed`
  and `run-repair`, and by `promotion-record`, which tags each promotion merge
  and pushes its record commit.
  Its client id is the `DATA_APP_CLIENT_ID` variable and its private key the
  `DATA_APP_PRIVATE_KEY` secret. This App **is** a bypass actor on `main: require
  PR`, so the writers push corpus facts straight to `main`.
- **dev App** — used by the agent workflows' `collect` jobs (`run-predict` /
  `run-evaluate`; no job that runs an agent names it), the reviewed-PR openers (`run-backtest`'s publish job
  and `run-analytics`'s alignment-fit-publish job),
  the PR openers that merge their own PRs unattended (`run-analytics`'s
  big-cases, contest-forecast, public-updates, metrics-refresh and qp-topic-publish jobs — the
  last leaving a side-coding batch for review — and `summarize`'s publish job),
  `sync-staging`, and the promotion train (`promotion-prep`'s `write` job),
  which cuts each frozen `promote/<date>` candidate, opens its PR and merges
  it on the configured approver's approval of exactly its head.
  Its client id
  is the `DEV_APP_CLIENT_ID`
  variable and its private key the `DEV_APP_PRIVATE_KEY` secret. This App is
  **not** a bypass actor on any ruleset that carries a required check, so
  nothing it holds can reach `main` except through a PR that satisfies them;
  its one bypass is `main: require approval`'s, for pull requests only, which
  is what lets the unattended lanes land without a human approval, through
  the jobs' own merge call (GitHub's auto-merge does not exercise a bypass).
- **dispatch App** — used only by three jobs: the two drain-chain jobs,
  `run-pull`'s `chain-predict` and `run-predict`'s `chain`, each of which
  starts an input-less `run-predict` round on `main` (`chain-predict` also a
  `mode=pull` `run-pull` window on `main` to make up a dropped pull slot, the
  one mode whose jobs accept a bot's dispatch), and the promotion
  train's `dispatch-gate`, which starts `integration-test` `scenario=gate` at a
  promotion candidate's `promote/<date>` branch, once per head. Its client id is the
  `DISPATCH_APP_CLIENT_ID` variable and its private key the
  `DISPATCH_APP_PRIVATE_KEY` secret, both on `prod`; it must be named
  `fedcourtsai-dispatch`, because the agent steps of `run-predict`,
  `run-evaluate` and `integration-test` allow its bot login
  (`fedcourtsai-dispatch[bot]`) past their actor checks — a chained round's
  actor, and the train's gate suite's — and `config/dispatchers.json` names it
  as the one bot the run gate admits, for `run-predict`, `run-pull` and
  `integration-test`. It is its own App rather
  than a scope added to the dev App because the dev App's key sits in jobs that
  run agent cells' collect step and open PRs; a dispatch-capable token there
  would let any of those jobs start any workflow. It is an App rather than
  the job's own token because a token's dispatch is attributed to the job's
  actor and can start only what that token's workflow may, whereas the
  separate key gives a chained round a distinct, allow-listed bot login and
  keeps the dispatch grant out of every job but the three that need it. The
  two chain jobs run no agent, corpus or PR-head code (they check out `main`, for
  the tested `fedcourts chain-step`, and mint the token only after that), and
  hold nothing else; the train's `dispatch-gate` checks nothing out at all,
  confirms with the ambient token that the candidate branch still sits at the
  planned head, then mints, re-reads the runs at that head and dispatches only
  if no `gate` run exists there; `tests/test_workflow_dispatch_chain.py` pins the minters,
  their grants, their action order, their read-only API calls and their one
  dispatch, and refuses `toJSON(secrets)` or `secrets: inherit` in any
  workflow. All three jobs are skipped unless the **repository-level**
  `DISPATCH_CHAIN_ENABLED` variable is `true`: a job's `if:` is read before the
  job binds its environment, so the switch cannot live on `prod`.
- **staging App** (`fedcourtsai-staging`) — referenced by no workflow. Its
  pair (the `STAGING_APP_CLIENT_ID` variable and the `STAGING_APP_PRIVATE_KEY`
  secret, on the **staging** environment) is read by nothing, so an admin can
  delete the pair and uninstall the App without any workflow noticing.

The dev and data Apps' four credentials live on the `prod` environment (the
two client ids as variables, the two keys as secrets), and the data App's pair
also on `corpus-write`, for the corpus writer jobs that bind it. Each workflow mints a token scoped to only what it needs:

| Workflow | App | Token scope | Notes |
|----------|-----|-------------|-------|
| `run-pull` | data | contents | commit facts to `main`; publish the verdict/frontier JSONs to `ops-metrics`. Its one issue write — the failure-only run-log issue — must trigger nothing and so rides the ambient token, never this one |
| `run-seed` | data | contents (walker steps; the order-vote, OCR and opinion-record sweeps' writers); none at all on any sweep's projection and parse jobs; ambient issues + actions:read (guard) | commit historical facts to `main`; publish the verdict; the guard raises the `pipeline-health` issue on the ambient token. The daily window's sweeps also read stored live snapshots from the content store (the merits-judgment, response-signal and decision-record sweeps) and fill index columns from them; nothing parsed leaves the job but the response-signal and decision-record sweeps' ledger line and per-row report in the run summary |
| `promotion-record` (write job only) | data | contents | on a staging→main promotion merge only (a no-secret, read-only `classify` job decides that first): push the annotated `promotion/` and `prereg/` tags and the one-parent record commit that fills the placeholders the merge added and stamps its pending registrations. The job runs up to three attempts. In each, the plan, the tags, the apply, the commit, the jail and a validation of the jailed SHA run holding no write credential; only then is a token minted, and only that attempt's push and revoke steps read it, the push refusing one that is not the data App's. The push never re-plans: where `main` advanced it records the rejection, the attempt's token is revoked, and the next attempt prepares again from a fresh fetch holding no credential, running `write.sh` from the newly fetched main tip — the same trust the data App already places in main. Every token still live after the last attempt is revoked before the job ends, and the check that main holds no pending registration runs in the report job, so no repo code runs in the write job while a write token is live. The step split is a least-exposure ordering within one job, not a credential boundary: the planner's code is main's own reviewed code, and a hostile planner would need a job boundary to be contained. A tag push never replaces one, the commit is pushed with a lease on the base it was jailed against, and every push blanks any ambient header and runs no hook. The failure issue and the PR comment ride the ambient token in a separate job |
| `run-repair` | data | contents (the corpus, re-grade, vote, application back-fill, decision-record, opinion-record and document jobs); none at all on the selector-validation, `handoff-projection`, `handoff-lend`, `handoff-parse` and `documents-dry-run` jobs | commit one dispatched maintenance pass's corpus and/or ledger writes to `main`; publish the verdict. Every pass that fetches and parses the Court's content (`opinion-votes`, `order-votes`, `application-backfill`, `opinion-record`, `ocr-recovery`, `recut`, `document-backfill`) runs as a credential split: a read-only projection job, a parse job holding **no** credential (no environment, no `id-token`, no secret), and on an apply only a writer job that re-validates the parse's plan whole and applies it, fetching nothing; the re-cut's dry run reads its plan in `documents-dry-run`, which holds the read-only session alone and writes nothing. The vote writer holds the App token and nothing else — no AWS role and no `id-token` — and mints it only after the planned stamps are applied; the application back-fill, opinion-record and document (OCR recovery, re-cut and document back-fill) writers take the read-write role, pull, apply and push, and mint the App token only after the push, for a commit step that blanks the AWS session's variables and asserts it. The corpus job's dry run holds the read-only session and no App token, and pushes nothing; its apply holds the read-write role and the App token. The decision-record job is one job (it fetches nothing and parses only private stored snapshots): its dry run holds the read-only session, its apply the read-write one, and its commit step blanks and asserts the AWS session's variables. In every job here that holds `id-token: write`, each step can mint a token for every role its environment is trusted by — both corpus roles under `corpus-write` (the corpus, application back-fill, decision-record, opinion-record and document jobs), and under `prod` (`handoff-projection`, `documents-dry-run`) the read-only role alone, since the read-write role's trust names `corpus-write` only (*`corpus-write` holds the production read-write role* below) — the runner injects the OIDC request pair into every step after the step's own `env:`, so a step env cannot blank it and only a job boundary removes it; the validation, `handoff-lend`, `handoff-parse`, vote-writer and re-grade jobs hold no `id-token` |
| `run-predict`, `run-evaluate` (`collect` job only) | dev | contents, pull-requests | the cell jobs name no App credential: a Claude cell's action gets the job's own token, capped at `contents: read` by the cell job's permissions, and the codex and gemini cells get none. The workflow commits, and `collect` merges its run PR once the required checks pass with a second workflow token minted for that step alone. The engine watchdog that brackets every engine step holds no token: it reports only on the runner, through the cell's own tail |
| `run-backtest` (publish job only) | dev | contents, pull-requests | open the reviewed back-test PR. The replay job holds no App credential: it hands the arm's one report, and the run's pooled-record file where a model ran, to the publish job as a one-day artifact, and the publish job, which runs no engine and assumes no role, derives both paths for itself from the dispatch and the run id (`fedcourts backtest-handoff-plan`), checks that the hand-off holds those regular files alone, that the record file is new, that a comparison report and the record are what the run's mode writes (`fedcourts backtest-handoff-check`: rows of names and numbers, one run, the mode's arms and predictors), that the tree differs from the commit there alone, and scans the change and the PR prose for secrets, all before it mints. A merits replay also uploads its cells' scanned forecasts as the 30-day `merits-forecasts` artifact from the replay job itself, on the runtime token, with no App credential (SECURITY.md states that artifact's gate and residuals). The `cadence` guard holds no App token either, only an ambient `actions: read` over this workflow's own run history, for the overlap check that keeps a fortnight from replaying behind a run still going |
| `run-analytics` (metrics-refresh job only) | dev | contents, pull-requests | open and, once its required checks pass, merge the **unattended** metrics-refresh PR, whose diff the required `paths` check bounds independently (`assert-refresh-paths`: the artifacts the refresh regenerates, written, nothing else — `metrics/README.md` is outside it); the read-only analysis modes hold no write token. Minted on `main`-branch (prod-bound) runs only — a staging rehearsal fences the mint, identity and refresh-PR steps and publishes nothing |
| `run-analytics` (big-cases job only) | dev | contents, pull-requests | open and, once its required checks pass, merge the **unattended** big-case-board PR — one of the PR openers in this repo not reviewed by a human (with the public-updates, metrics-refresh, qp-topic-publish and summarize rows), which is why its diff is bounded independently by the required `paths` check (`assert-board-paths`: the board's two files, written, nothing else). The job assumes no role and holds no `id-token`: it reads the committed ledger and nothing else. Minted on `main`-branch (prod-bound) runs only, on the same terms as the row above |
| `run-analytics` (contest-forecast job only) | dev | contents, pull-requests | open and, once its required checks pass, merge the **unattended** contest-forecast PR, whose diff is bounded independently by the required `paths` check (`assert-contest-paths`: a written `data/contest/<contest>/contest-forecast.json` or `contest-reconciliations.json` and nothing else). The job assumes no role and holds no `id-token`: it reads the committed ledger and config, and the reconciliations file the `contest-reconcile` job handed off, which it holds to the jail, the schema and the secret scan before use. The reconcile job holds no App token. Minted on `main`-branch (prod-bound) runs only, on the same terms as the row above |
| `run-analytics` (public-updates job only) | dev | contents, pull-requests | open and, once its required checks pass, merge the **unattended** update-history PR, whose diff the required `paths` check bounds independently (`assert-update-paths`: added `metrics/updates/<YYYY-Www>.md` files, nothing else). The job assumes no role, holds no `id-token` and does not bind `website`: it reads the committed ledger and nothing else. Minted on `main`-branch (prod-bound) runs only, on the same terms as the rows above |
| `run-analytics` (qp-topic-publish job only) | dev | contents, pull-requests | open the qp-topic labels PR (on the side-coding frame, the side-codes PR on `merits-alignment/side-codes`), or a spend-record PR, and merge it once its required checks pass — **unattended**, except a PR carrying side codes, which has no reference gate and waits for the maintainer; the required `paths` check bounds each branch's diff independently (`assert-label-paths`: the frame's labels file, written, and spend records, added) — from a job that runs no agent and takes only the measured labels file, the measured block and the run's spend record from `qp-topic-label`, as a one-day artifact: the labels and the block once the gate has passed, the spend record on any outcome it was written on — a refused or incomplete run hands off the record (and a refused run its block) alone, and the job re-validates the record, holds it to this run's id and frame, and scans every handed-off file before it mints. The mint is fenced to `main`-branch (prod-bound) runs, so a rehearsal exercises the hand-off and publishes nothing. The labeling job itself holds no App token on any ref — the agent step is passed the job's own ambient token as `github_token` (the action requires one, and its OIDC fallback would mint an App installation token defaulting to contents/issues/pull-requests *write*), capped at `contents: read` by the job's permissions block |
| `run-analytics` (alignment-fit-publish job only) | dev | contents, pull-requests | open or update the reviewed frozen-fit PR on `merits-alignment/fits` (never auto-merged), after `assert-alignment-fits` holds the handed-off file to adding one Term to `main`'s. The job assumes no role and holds no `id-token`; the fit job that computed the file holds the read-only role and no App token. Minted on `main`-branch (prod-bound) runs only |
| `summarize` (publish job only) | dev | contents, pull-requests | open or update the `summaries/refresh` PR and, once its required checks pass, merge it **unattended**; the required `paths` check bounds its diff independently (`summary-paths --strict --any-withdrawal`: summary files written, case summaries deleted, nothing else). The job runs on `main` only, binds `prod`, assumes no role and holds no model key: it mints after the generate job has jailed, validated and scanned the summaries, and re-runs all three over the whole change set before the push |
| `promotion-prep` (`write` job only — the promotion train) | dev | contents, pull-requests | create a `promote/<date>` candidate branch at staging's tip (the one ref write; never an update, force push or deletion), open its draft PR into `main`, mark it ready, request the approvers' review, refresh the generated block of its body — and **merge it**, with a merge commit pinned to the head, using the dev App's `main: require approval` bypass. The merge runs only after the job re-reads, on the ambient token before minting, that the PR is open, ready and unchanged at the planned head, that an approver in `config/promotion-train.yaml` approved exactly that head with no change requested since, from every page of the reviews (`fedcourts promotion-train-approval`; a short or failed read is not approved), that no fan-out is in flight, and that the registry gate still passes; `main: require PR`'s required checks still bind the merge. The `plan` job before it decides and renders holding no write credential and no environment |
| `run-pull` (chain-predict job), `run-predict` (chain job) | dispatch | actions write; pull-requests read | start an input-less `run-predict` on `main`: after a pull window commits, when a predict slot went unserved, and after a round a cap stopped short once its collect PR merges; and, from `chain-predict` alone, a `run-pull` `mode=pull` window on `main` when the latest pull slot went unserved and no corpus writer waits for the lock. `run-pull`'s `live` and `enrich` jobs refuse a bot's dispatch, so the App starts no CourtListener enrichment or opinion walk. Before each predict dispatch, both read the open PRs into `main` and their reviews, standing down while a promotion is about to merge, and `chain` also reads its round's collect PR; the made-up pull window has no stand-down, since the promotion gate's quiescence check reads no pull window. The started round derives its own backlog and waits on the review hold unless its own plan auto-releases |
| `promotion-prep` (`dispatch-gate` job) | dispatch | actions write | start `integration-test` `scenario=gate` (`offline-gate` when `main`'s `scripts/cell_reach.py` calls the batch cell-inert or the `promote:skip-engine-smoke` label is on, never under `promote:require-engine-smoke`) at a promotion candidate's `promote/<date>` branch, only while no dispatched integration run of any title sits at that head and ref: one paid suite per candidate, never re-dispatched by the train, and at most `max_gate_dispatches_per_day` (`config/promotion-train.yaml`) a UTC day across candidates. The run resolves the `staging` environment, spends staging's engine keys with no review hold, and is side-effect free like every integration run |
| `corpus-check` (post job only) | none — the job's own token | pull-requests write | the one result comment on the PR the plan picked, its body's sha256 recorded in the job's run summary — since any workflow's comment-capable token posts as the same bot, that digest is what marks the lane's result. The ambient token, not an App's: the comment must start nothing, and the job runs no PR code, binds no environment and holds no `id-token`. The `run` job, which runs the PR's code, holds `contents: read` and `id-token` only, and runs that code as an account that can reach neither; `run-auto`, which runs `main`'s, holds the same |
| `sync-staging` | dev | contents, pull-requests | open the main→staging sync PR, arm auto-merge, and merge it once its checks pass with the dev App's `staging: code owners` bypass (`scripts/merge-when-green.sh`, pinned to the head it read, refusing any PR but a same-repository `main` head into `staging`). Deliberately the dev App, not the data App: an unattended scheduled job must not hold the one identity that bypasses `main: require PR`, and it needs no `main` write at all |

**Repository permissions each App must grant** (App settings → Permissions), at
the App level the union of what its workflows mint:

- **data App**: Contents — *read and write*. (No workflow mints an Issues or a
  Pull-requests scope from it: the deterministic writers' issue writes must
  trigger nothing and so ride the ambient `GITHUB_TOKEN`. Dropping both grants
  at the App level is a safe tightening.)
- **dev App**: Contents and Pull requests — both *read and write* (no
  workflow mints an Issues scope from it: the collect jobs post to the
  agent-feedback issue and the withheld-round alarm on the ambient token, so dropping an Issues grant at
  the App level is a safe tightening), and **no Workflows permission** — a requirement, not a tightening: with it, a
  dev App token could create or update a ref carrying a workflow file, and
  the promotion train's `promote/` candidates, which the App creates and the
  `staging` environment admits, would put that workflow's push-run in reach
  of staging's role and keys. Verify it in the App's settings when setting up
  the train, and again whenever the App's permissions change; no workflow
  mints a Workflows scope from it.
- **dispatch App**: Actions — *read and write*, and Pull requests — *read*
  (both chain jobs read the open promotion PRs and their reviews before they
  dispatch, and `chain` also waits on its round's collect PR). Nothing else.
- **staging App**: none needed — no workflow mints from it.

After changing an App permission, **re-approve the installation** on the repo — a
new permission stays pending until an owner accepts it, and the minted token is
capped at the granted set until then.

Commits and PRs are attributed to each App's own bot user (the
`configure-git-identity` action resolves `<app-slug>[bot]` from the token), so
deterministic corpus pushes and agent PRs are visibly authored by different bots.

### The agent account and the two teams

Interactive agent sessions — Claude in the Claude app, and any coding agent a
maintainer starts — are set up to act as a separate machine account,
**`modelmirror-agent`**, not as the maintainer; a session started with the
maintainer's own credentials is the exception, and for it the rules below are
`AGENTS.md`'s discipline. It holds **write** on this repository through the
**`agents`** team and nothing more: no admin role, no place on any ruleset's
bypass list, never a required reviewer on the `review` environment (whose
self-review is permitted, so a reviewer there must be a human). Its
credential is the Claude app's GitHub connection, held server-side and
reached only through the session proxy, which refuses `workflow_dispatch`,
re-runs and the admin APIs; revoking it is disconnecting GitHub in the Claude
app, or removing the account from `agents`. The repository refuses the same
starts on its own, whatever credential the account holds: the write role
permits a dispatch and a re-run, but every workflow that binds an environment
opens with the run gate, and the allow-list it reads never names the account.
A dispatch the account makes, or a re-run of any run, fails the run before
any work starts. Any other credential minted for the account — a token for a
codespace, say — should still leave Actions write out: the gate stops the
gated workflows, not a dispatch of `promote` or `run-ops`, which bind no
environment and name no secret.

#### The run gate and its allow-list

Each gated workflow opens with an `authorize` job and closes with a `run-gate`
job; every job between them needs `authorize` and ends its condition with the
same guard.

- **The decision** (`src/fedcourtsai/run_gate.py`). A `workflow_dispatch`
  proceeds only when its dispatcher (`github.actor`, which stays the
  dispatcher's at every attempt) is a human in `config/dispatchers.json`, or a
  bot that file lists for the workflow file being run. Any attempt above the
  first — a re-run, of any event — also needs its re-runner
  (`github.triggering_actor`) among the humans; no bot re-runs. A first
  attempt of `schedule`, `push` or `pull_request` passes, and every other
  event refuses, so a trigger added later is refused until the gate names it.
  A blank login, an unparseable attempt, or a missing or malformed allow-list
  refuses. Logins compare case-insensitively.
- **The allow-list** (`config/dispatchers.json`). A JSON object: `humans`, the
  GitHub user logins that may dispatch any gated workflow and re-run any run;
  `bots`, a map from workflow file name to the App bot logins
  (`<slug>[bot]`) that may dispatch that one workflow — today the dispatch App
  for `run-predict`, whose `chain` and `chain-predict` jobs start chained
  rounds, for `run-pull`, whose `chain-predict` job makes up a dropped pull
  slot, and for `integration-test`, whose `gate` suite the promotion train
  starts at each candidate. The gate reads the file from the dispatched ref, so
  the entry has to be on the candidate — a cut of `staging` — as well as on
  `main`. Unknown keys, duplicated keys, a login that is not one, and a bot
  entry without the `[bot]` suffix are refused, so a typo cannot widen the
  gate. JSON rather than YAML because the gate parses it with the standard
  library alone. The agent account is deliberately absent: an interactive
  session composes a dispatch for the maintainer rather than starting spend,
  a corpus write or a re-run of a round the gate refused, and
  `tests/test_workflow_auth_gate.py` refuses a file that lists it. Both files
  are code-owned spend authority (`AGENTS.md`).
- **Why the gate is self-contained.** On `staging` the agent account merges
  its own PRs, and the package, its dependencies and its lockfile are not
  code-owned. So the `authorize` job runs no project code: it sparse-checks-out
  the module and the allow-list alone (no persisted credential), and runs
  `python3 -I -S src/fedcourtsai/run_gate.py` with the runner image's own
  system Python in isolated mode without `site` — no site
  packages, user or system, no script directory on the path, no `PYTHON*`
  environment. The module imports only
  the standard library, which `tests/test_run_gate.py` checks.
- **Partial re-runs.** Re-running some of a run's jobs keeps the authorize
  job's earlier success and outputs instead of re-running it. So it publishes
  the attempt it judged and the humans (comma-delimited at both ends); each
  job's guard admits it at that attempt or for a re-runner on that list, and
  otherwise skips it. Skipping alone would leave the earlier attempt's
  successes standing and the run concluding `success` — evidence the
  promotion gate's freshness check reads by conclusion — so `run-gate`, which
  needs every job and therefore re-runs with any of them, fails the run under
  exactly the opposite condition. run-repair's corpus jobs, whose job-level
  group is `corpus-write` or a per-run skip group, put the guard in that
  choice, so a refused job takes its own skip group rather than displacing a
  pending writer.
- **What it leaves open.** A refused run still takes its workflow-level
  concurrency group while it fails — `corpus-write`, `run-predict`,
  integration-test's and the rest — and a job-level group outside
  run-repair's skip pattern (run-backtest's, promotion-record's, run-analytics'
  `analysis` and `tool-usage`). Where the group keeps one pending run, a
  refused run can displace a pending legitimate one, which then needs a
  re-dispatch; where it sets `cancel-in-progress` (integration-test's, and
  run-analytics' two), it can cancel a legitimate run already in progress —
  for integration-test, a promotion-freshness run. Both are availability
  only. corpus-check's workflow-level group is the gentlest case: a refused
  dispatch displaces at most a pending poll, and the next poll plans the same
  request afresh. Revoking a re-runner is removing them from `config/dispatchers.json`
  and from repository write: a re-run executes at its run's original commit,
  so the file alone does not reach runs created before the change. A
  refused run stays in the run history; a census that reads job conclusions by
  name with `filter=latest` (run-predict's stranded-run guard) sees a refused
  re-run of `collect` as uncollected. Repository-level secrets, which a job
  reaches without an environment, are assumed absent: every secret here lives
  on an environment. The partial re-run behaviour above follows GitHub's
  documented semantics and has not yet been observed on a run; on `staging`,
  the maintainer settles it with an `integration-test` dispatch
  (`gh workflow run integration-test.yml --ref staging -f scenario=collect`)
  and then a re-run of one job (`gh run rerun <run-id> --job <job-id>`): the
  maintainer's re-run proceeds and the run concludes `success`, while the same
  re-run by an unlisted write holder skips the job and the run concludes
  `failure` at `run-gate`.

The **`maintainers`** team (the maintainer alone, with direct access to the
repository) is the required reviewer on `main: require approval`, so its
membership is who can approve a change into `main`; whoever administers the
organization's teams holds that decision. The promotion train merges with the
dev App, which bypasses that rule, so for a train merge the approver is
instead whoever `config/promotion-train.yaml` lists (the maintainer); the file
is code-owned, and must never name the agent account or a bot.

What write lets the account do that no rule here refuses: publish a
Release on an existing tag, which Zenodo archives permanently (no repository
setting restricts Release creation; the tag-creation rulesets below are
expected to refuse one that would mint a new tag, which is unverified, and a
draft creates no tag until someone publishes it); prune the
deployment list the auto-release daily cap reads; and push onto an open
data-lane PR's branch — which then waits for the maintainer, since the job's
own merge is pinned to the commit it pushed and an armed auto-merge exercises
no bypass, so it needs the approval like any PR. Each is
`AGENTS.md`'s discipline for the account rather than a control.

## Zenodo archiving

The third-party integration this page covers beside the Apps above is
**Zenodo's GitHub integration**, which archives each published Release. It is
two things: an OAuth grant from the maintainer's GitHub account to Zenodo, and
the repository webhook that grant installs (a `zenodo.org` hook under the
repo's *Settings → Webhooks*). The records it creates are owned by the
project's Zenodo account — a role mailbox as its email identity, with GitHub
linked for the integration — so ownership and recovery do not rest on one
person's GitHub login.

- **What it does to this repository is narrow.** The webhook delivers release
  events; on a published Release, Zenodo downloads the repository's source
  archive at that tag and deposits it as a new version of the project's
  software record. The repository is public, so the archive holds nothing that
  is not already public. It reads no file contents through the API, pushes
  nothing, opens nothing, and no workflow reads or waits on it. The record's
  metadata comes from `CITATION.cff` in the tagged tree, so it passes through
  the ordinary PR path like any committed file.
- **The grant itself is wider than this repository.** Zenodo requests
  `user:email`, `read:org` and `admin:repo_hook`, and the last is
  account-wide: it lets the holder create, change and delete webhooks on every
  repository the maintainer administers, private ones included — and, once
  the organization approves Zenodo under *Third-party access*, on every
  organization repository the maintainer administers. A webhook carries event
  payloads (commit messages, file paths, issue and PR bodies), not file
  contents, and cannot push. The token does not expire and Zenodo holds it, so
  approving Zenodo is an organization-level trust decision, reviewable and
  revocable under the GitHub account's *Settings → Applications → Authorized
  OAuth Apps*.
- **No credential in the repo.** No workflow holds a Zenodo token and none
  calls Zenodo. The release dataset is deposited by hand on zenodo.org, as a
  separate dataset record ([release-ot2026-long-conference.md](release-ot2026-long-conference.md),
  section 8). Automating that deposit would put a Zenodo API token in a
  workflow secret, which is a new credential and a change to this page and to
  the invariant in [SECURITY.md](../SECURITY.md).
- **Publishing a Release is a maintainer step by convention, not by control.**
  No workflow creates a Release, but any credential with `contents: write` —
  the Apps' tokens, `github.token` in a job granted it, and the agent account
  interactive sessions act as — could create a tag
  and a published Release through the API. The tag-creation rulesets under
  *Branch protection* confine a new tag to the `promotion-record` writer and
  the maintainer, which is what keeps a `promotion/` or `prereg/` name from
  being planted ahead of the writer (the writer adopts only its own canonical
  name as an annotated tag carrying its plan's message, so a planted tag would
  never enter the record, but it would block the writer until a maintainer
  resolved it). A Release on an *existing* tag needs no new tag, and no
  ruleset can refuse it. GitHub's loop prevention
  suppresses workflow triggers only, so the webhook fires and Zenodo archives
  such a Release all the same. Keeping Release creation out of every workflow
  is therefore the rule this integration rests on.
- **Permanence.** The owner cannot delete a published Zenodo record; Zenodo
  can withdraw one on request, leaving a tombstone page the DOI still resolves
  to. Every Release published while the integration is on is archived,
  pre-releases included and drafts excluded, and editing or deleting the GitHub
  Release afterwards leaves the record untouched — deleting and re-creating one
  mints another version.

To disable it: switch the repository off on Zenodo's GitHub settings page,
delete the webhook, and revoke the OAuth grant. Records already published stay
published.

## Branch protection — the rulesets

The three `main` rulesets are split so each rule's bypass is correct (a ruleset's
bypass list applies to the whole ruleset); further rulesets protect the
`staging`, `ops-metrics` and `promote/**` branches, and refuse the creation of
any other casing of `main` and `staging`. Three target tags rather than
branches. `tags: protect record` blocks update and deletion on the three
record namespaces (`prereg/**`, `promotion/**`, `results/**`) with an empty
bypass list, so even an admin must edit the ruleset before a record tag can
move; the *Tags* subsection of docs/pipeline.md rests the record's
immutability on it. Two more restrict tag **creation**, split because their
bypass lists differ: **`tags: restrict record creation`** covers `promotion/**`
and `prereg/**`, with the data App (the `promotion-record` writer) and the
repository admin role (recovery) as bypass, both in mode **Always** — a tag
push is not a pull request, so a pull-request-only bypass would never apply
and the writer's first tag would be refused; **`tags: restrict creation`**
covers every other tag (`~ALL`, excluding those two), `results/**` among
them, with the admin role alone as bypass. The data App is shared with the
corpus writers (`run-pull`, `run-seed`, `run-repair`), so its bypass lets any
of those jobs mint a record tag too; none does, and a tag one planted would be
immutable at once, refused by the writer as not its own, and need a
maintainer's ruleset edit to clear. So no other identity — the dev App,
a workflow's `github.token`, the agent account — can mint a tag at all, and
in particular cannot plant a record name ahead of its writer: a planted
canonical name would block that promotion's record until a maintainer
resolved it, since the writer adopts only its own annotated tag. The promotion
gate's admin-read `contexts` stage reads every ruleset as an admin and checks
the three tag rulesets and the two review rulesets below against this
section: active, aimed at the refs named here with no carve-out, the rules
named here, and bypass lists holding exactly the actors and modes named here,
with the maintainers team and the two Apps resolved by name at run time. It
runs only when the maintainer runs it, so an edit between runs goes unseen. Every require-PR ruleset pins
`allowed_merge_methods` to **`merge`** alone: the sync and the promotion must
keep `main` and `staging` sharing history, and a squash of either one by hand
would break it, so the platform refuses a squash outright. Every other PR lands the same way, the unattended data-run PRs
included. No rebase either, because replaying commits onto either branch
would break that shared history and rewrite the pre-registration record's
commit ids. The admin-read check reads the methods on `main: require approval`
alone and accepts any non-empty subset of `merge, squash`, so it is looser than
this policy.

- **`main: require PR`** — requires a pull request plus the status checks below
  to merge. **Bypass: the data App only**, so the deterministic writer jobs
  (`run-pull`, `run-seed`, `run-repair`) push corpus facts (the corpus blob —
  rows and
  point-in-time snapshots — to the S3 corpus remote; its pointer, deterministic
  `outcome.json` and `event.yaml` records, and the writer lanes' bounded repair
  sweeps to `main`), and `promotion-record` pushes a promotion merge's record
  commit — only the two record files, byte-equal to the plan its jail
  recomputes — while all agent code changes — including
  anything the dev App holds —
  go through a PR gated on the required checks. The dev App is deliberately
  **absent** from this bypass list. Required approvals are `0` here: the
  approval requirement is its own ruleset, below, because its bypass list
  differs.
  - Required checks are exactly `gate`, `paths`, `promotion-gate`, and
    `main-base` (the latter two report `skipped` — satisfying the requirement —
    on every PR they do not gate). `main-base` is the merge-routing jail: it
    runs — and fails — only on a PR to `main` whose head
    is not a same-repo `staging` or non-feature lane, so a feature PR
    cannot ride around the promotion path by mistake. The big-case board, the
    contest forecast, the weekly update history, the metrics refresh, the case summaries and the
    labeling branches merge unattended behind the `paths` jail below; the
    back-tests, the salience replay and the frozen fit are reviewed, as is a
    side-coding batch. One reviewed lane is not a
    bot's: a `record-fill/*` PR, which the `paths` jail holds to filling, in
    place, freeze-record placeholders the base already carries (the tested
    `fedcourts assert-record-fill`), so the one route into `main` an
    interactive session opens cannot carry code, config, a new entry or a
    registration row. What a fill's one-line value says, and whether it is
    the right value, the jail cannot judge, and like every jail here it runs
    the PR's own `ci.yml`, so it deters mistakes; the maintainer's approval
    below is what holds the value and catches the rest. Rulesets cannot constrain
    a PR's source branch, which is why it is a check rather than a rule. Its
    job definition lives in `main`'s own `ci.yml`, so the context reports on
    every lane into `main`; adding a context like it goes through the *Adding
    a required status check* procedure in
    [pipeline.md](pipeline.md). `cleanup-paths` is
    deliberately **not** in the required list — a cleanup PR is never
    auto-merged, so it is review-time
    defense-in-depth. **Not** `zizmor` — it is path-filtered
    to `.github/**`, so requiring it would hang any PR that does not touch workflows.
  - What a green `gate` attests depends on the change's **lane** (*The CI
    lanes* in [testing.md](testing.md)). For a code change it is the whole
    local gate. For a data-only change — every collect PR, most writer pushes
    and most syncs — it is `validate data`, `corpus-status`, the schema-drift
    check and the tests marked `reads_data`; lint, types and the rest of the
    suite are skipped, because nothing they check changed. A docs-only change
    runs the same stages with the `reads_docs` tests instead. The lane is
    chosen by the base's copy of the classifier, never the change's own; the
    step that runs it is the change's own `ci.yml`, so an edit to that step
    is itself a `code` change and a maintainer-reviewed workflow change.
    "Nothing they check changed" is about the gate's checks: docs-lane
    prose still includes text agents are pointed at (the labeling contract
    in `docs/qp-topic.md`, the docs the cell prompts cite), which no test
    covers in any lane, so those edits are held by review.
  - `paths` is the **unattended-merge path jail**. The predict/evaluate
    collect jobs open one PR per run and merge it when green, both with the
    **dev App** token — which is *absent* from this bypass list, so its merge
    is bound by these required checks rather than skipping them. `paths` enforces
    that such a PR only *adds* files under `data/` (the tested `fedcourts
    assert-paths`): a change touching code, a workflow, config, or an existing
    artifact fails the check and cannot merge unattended. It also refuses an added agent
    instruction file or agent config directory (`AGENT_CONTEXT_FILENAMES` /
    `AGENT_CONFIG_DIRS` in `src/fedcourtsai/collect.py`): a later cell browsing
    the ledger would read such a file as standing instructions, a cross-cell
    prompt-injection channel that outlives the run. The list is a denylist, so
    an engine added to `config/predictors.yaml` or `config/evaluators.yaml`
    brings its discovery names in the same change (review-enforced, not tested).
    The same check carries the
    other unattended lanes' jails: `run-analytics`'s daily `big-cases` job opens
    its board PR on the `metrics/big-cases` branch, and there `paths` runs
    `fedcourts assert-board-paths`, which admits writes of
    `metrics/big-cases.{json,md}` and nothing else; its twice-daily
    `contest-forecast` job opens its PR on the `contest/forecast` branch, and
    there `paths` runs `fedcourts assert-contest-paths`, which admits writes of
    `data/contest/<contest>/contest-forecast.json` and `contest-reconciliations.json` and nothing else; its weekly `public-updates`
    job opens its PR on the `metrics/public-updates` branch, and there `paths`
    runs `fedcourts assert-update-paths`, which admits added
    `metrics/updates/<YYYY-Www>.md` files and nothing else; the weekly
    `metrics-refresh` job's `metrics/refresh` branch runs `fedcourts
    assert-refresh-paths` (the regenerated artifacts, written); `summarize`'s
    `summaries/refresh` branch runs `fedcourts summary-paths --strict
    --any-withdrawal` (summary files written, case summaries deleted); and the
    labeling branches `qp-topics/refresh`,
    `qp-topics/applications-refresh`, `qp-topics/petition-dockets-refresh`
    and `merits-alignment/side-codes` run `fedcourts assert-label-paths` (that
    frame's labels file, written, and spend records, added) — one bounded diff
    per lane, so no unattended merge can carry code, config or a workflow.
    Those three newer lanes publish model output a human no longer reads before
    it lands — case summaries and topic labels — so what stands in for the
    read is the lane's own producer-side gates: the summaries' mechanical
    body rules, contact scrub and secret scan, and the labeler's publication
    gate, accrual guard and secret scan. A summary's factual error, slant or a
    named individual is caught after publication and corrected by a re-run or
    a reviewed PR. The summaries jail's path rules live in
    `src/fedcourtsai/summaries.py`, outside the owned files, because that module
    imports `collect.py`; a change to them still reaches `main` only in a
    promotion the maintainer approves. It
    carries one reviewed lane's jail as well: on a `record-fill/*` branch it
    runs `fedcourts assert-record-fill` (below). It is a no-op that
    passes on every other branch, so requiring it never blocks an ordinary PR. The
    same jail runs producer-side in each collect job; requiring it here enforces
    the guarantee independently of the workflow that produced the branch. Two
    more producer-side gates run beside it there: a schema re-validation
    (failure downgrades the PR to a draft) and a secret scan (`fedcourts
    scan-diff-for-secrets`) over the run's changed files and its PR prose — a hit
    **withholds the branch** (nothing pushed, no PR; a redacted file/rule/line
    report lands on the run's Actions summary) because pushing would itself
    publish the secret. Its generic entropy heuristic is off, file by
    file, for the two files that hold what a cell's tool calls carried —
    `retrieval_log.json`, which the harness captures, and `retrieval.md`, which
    the agent writes as its account of the same calls — where a filed document's
    address and a search query both score like an opaque blob; containment and
    the credential shapes still read those two, and every other file the same
    cell writes keeps the heuristic. The residual is an opaque blob no shape
    names and no known credential matches: in `retrieval_log.json` that means
    the 40-63 character window, since capture-time redaction (below) rewrites
    both the shapes it knows and any unknown run of 64 characters or more that
    scores like credential material; in `retrieval.md`, which nothing rewrites,
    it means everything from 40 characters up. Earlier still, capture-time redaction rewrites credential-shaped
    runs in the harness-captured tool-call transcript (`retrieval_log.json`) to
    a `[redacted:…]` marker rather than withholding the run over them: that
    text is whatever a tool call carried, not something the agent chose to
    write. It names only the shapes it recognizes, and what it declines to
    rewrite it leaves byte-for-byte, so the scan reads exactly what it would
    have read had redaction never run and no finding is silenced. What it does
    not get is a backstop. The Fernet-token rule — the one prefix short enough
    to occur inside ordinary agent-authored text — therefore confirms a run's
    entropy before rewriting, and a run padded below the bar is what that same
    discriminator reads as ordinary wherever it is asked. Containment still catches the
    pipeline's own token however it is padded; for a third-party credential
    riding in a payload the confirmation is the only layer that sees it, which
    is why it scores windows and the run as a whole rather than averaging one
    span. The scan has no merge-time counterpart by design: its job is to act
    before the push, and it needs a live token env that the merge-time check —
    running on PR branches without the `prod` environment — cannot hold.
  - `cleanup-paths` is the destructive counterpart for the cleanup sweep. That
    sweep *deletes* out-of-scope predictions (the tested `fedcourts
    cleanup-out-of-scope-predictions`, run locally by a maintainer), so it is the
    one branch the append-only `paths` jail cannot cover; `cleanup-paths` instead
    requires every change on a `cleanup/*` branch to be a **delete** under a
    `data/cases/**/events/*/predictions/` subtree (the tested `fedcourts
    assert-cleanup-paths`). A cleanup PR is **never auto-merged** — a maintainer
    reviews and merges it — so this is review-time defense-in-depth. No-op on
    other branches.
- **`main: require approval`** — requires a pull request with **one
  approving review from the `maintainers` team** (the maintainer alone), with
  stale approvals dismissed on a new push, so what merges is the head the
  maintainer read. The team requirement is what makes the approval the
  maintainer's: a plain approval count would accept one from any identity
  with write, the agent account included. Most-recent-push approval is
  **off**: a hand promotion's head is `staging`, whose latest push is often the
  maintainer's own merge, which would make the one person who can approve
  ineligible to. A train candidate's only push is the dev App's ref creation,
  never the maintainer's, so the rule would not block its approval either way;
  it stays off for the hand promotions. **Bypass**, each scoped to what it lands:
  - the **dev App**, for pull requests only — the unattended lanes
    (`collect`, the big-case board, the contest forecast, the weekly update history, the metrics
    refresh, the case summaries and the labeling runs) land without a human, still bound by
    `main: require PR`'s checks and the `paths` jail, because that ruleset
    does not list it. They land by the job's own merge call
    (`scripts/merge-when-green.sh`), not by GitHub's auto-merge, which never
    exercises a bypass: an armed bot PR waits for an approval with every check
    green. That the merge call does exercise it is unverified until the first
    production run — the merge step's summary reports either the merge or the
    platform's refusal, and a refusal leaves the PR armed for approval. The
    call is pinned to the commit the job pushed, so a later push
    onto the branch leaves the PR for review; the jobs still arm auto-merge,
    so a PR the call gives up on lands on the maintainer's approval. The
    summaries and labeling lanes merge only a tree the run built from `main`
    and its own output: a branch that carries an open PR's content forward is
    left for review, because that fixed branch is unprotected and any write
    holder can push to it. Its reviewed lanes (the back-tests, the salience
    replay, the frozen fit, and a side-coding batch carrying codes) are never
    merged unattended, so a maintainer merging them is the convention that
    keeps them read. The promotion train's `write` job
    is the one dev App merge into `main` of code: it merges a promotion
    candidate only after re-reading that an approver `config/promotion-train.yaml`
    lists approved exactly the candidate's head, nothing requested since, and
    pins the merge to that head — the approval the rule asks for, checked by
    the job rather than the platform. This is also the residual: a job that
    mints the dev App token with contents write could merge any green PR into
    `main` unapproved, a promotion included. Changing what those jobs do takes
    code on `main`, which takes an approval, and none of them runs an agent: a
    job that runs one mints no App token and names no private key or the
    whole secrets context, so neither the token nor the key that mints it is
    ever delivered to a runner an agent holds
    (`tests/test_workflow_token_holder.py`);
    `promotion-prep`'s plan job holds no App token at all, and only its
    `write` job, which runs no agent, holds contents write;
  - the **data App**, always — its writer pushes are direct, and this
    ruleset's pull-request requirement would otherwise refuse them; it could
    equally merge a PR unapproved, which adds nothing to a reach that
    already skips `main: require PR`;
  - the **repository admin role**, for pull requests only — any PR an admin
    merges, which is how the maintainer's own PR lands, since GitHub does not
    let its author approve it. The merge is recorded as a bypass and is still
    bound by the checks; direct pushes stay refused. A session holding the
    maintainer's credentials holds this bypass too.

  Promotions are opened by the dev App (the promotion train), so the
  maintainer can approve one: the maintainer's approval of the frozen
  candidate head is the merge decision, and the train executes it through the
  dev App's bypass above, recorded as such; the maintainer may also merge it
  by hand, on that approval or through the admin bypass.
- **`promote: restrict creation`** and **`promote: freeze`** — two branch
  rulesets over `refs/heads/promote/**`, the promotion train's candidates
  (the pattern must be `**`: `promote/*` would leave `promote/a/b` open), and
  over `refs/heads/[Pp][Rr][Oo][Mm][Oo][Tt][Ee]/**` beside it. Ruleset
  patterns match case-sensitively — a non-admin push of `Promote/x` passes a
  ruleset over `promote/**` alone and is refused by the bracket pattern — so
  the second include covers every casing of the prefix, whatever the
  environment's `promote/*` branch policy makes of one.
  `promote: restrict creation` restricts creation, **bypass: the dev App and
  the repository admin role, both Always** — a ref creation is not a pull
  request — so only the train (or the maintainer) can cut one. `promote:
  freeze` restricts update, deletion and non-fast-forward, **bypass: the
  repository admin role only** (Always, for recovery): a candidate is never
  moved, force-pushed or deleted once cut, by the train included. They are
  separate because a ruleset's bypass list covers all its rules, and the dev
  App must create without being able to move. A candidate's integration
  evidence, its required checks and the approval are all bound to its head
  SHA, and the `staging` environment admits `promote/*`, so both rest on
  these two: a candidate anyone could create or move would carry staging's
  environment and an approval to code nobody approved. The promotion gate's
  `provenance` stage independently refuses a `promote/` head that is not on
  staging's first-parent chain, and the train acts on nothing else. The
  `contexts` stage checks both rulesets (`ruleset_checks.py`): some active
  ruleset covering every candidate restricts each of the four rules, and a
  covering ruleset that freezes admits no App bypass. It reads the
  `refs/heads/promote/**` include alone, not the bracket include; the
  `Promote/x` push below is what confirms that one. The freeze also refuses
  the repository's *Automatically delete head branches* setting on a merged
  candidate, which is intended: the branches are the train's record of which
  staging tips were cut.

  **Setup order, and why it is fixed.** Create both rulesets, then run
  `scripts/promotion-gate.sh contexts` with an admin token and see it green,
  and only then add `promote/*` to the `staging` environment's deployment
  branches. The other order opens a window: without `promote: restrict
  creation`, any write holder — the agent account included — could push a
  `promote/x` branch carrying its own `on: push` workflow, and that push-run
  would bind the `staging` environment. Confirm the rulesets by pushing
  `promote/x` and `Promote/x` from a non-admin account: both must be
  refused. **The ruleset form adds `refs/heads/` itself**: type `promote/**`
  into *Target branches*, not `refs/heads/promote/**`, which is stored as
  `refs/heads/refs/heads/promote/**` and covers no branch. The `contexts`
  stage reads the stored include and fails on that, with one
  `no active branch ruleset restricts … of promote/**` error per unrestricted
  rule.
- **`main: protect history`** — blocks force-pushes and branch deletion. **No
  bypass — neither App.** This is what guarantees the committed *history* of
  the predictions, outcomes, and evaluations under `data/` cannot be rewritten
  or dropped, even by a misbehaving writer that holds the data App's bypass
  token: a forward commit can delete a ledger record — the writer lane's
  bounded repair sweeps do, each capped per run — but the
  deletion is itself a permanent, attributable commit, visible and revertible
  rather than silent.
- **`staging: require PR`** and **`staging: code owners`** — the pre-merge
  branch every feature PR targets requires a pull request plus the required
  checks that can report on a staging-targeted PR: `gate`, `paths` and
  `staging-base`. (`main`'s other two, `promotion-gate` and `main-base`, are
  structurally always-`skipped` here — each keys on a base of `main` — so
  requiring them would add no signal.) `staging-base` is merge routing for the
  dev App: it fails any dev App PR into `staging` whose head is not this
  repository's `main`, so the one dev App PR that can merge here is the sync.
  The second ruleset requires **review from a code owner**, and **dismisses
  stale approvals when new commits are pushed**: it binds only on a PR whose
  diff touches a path `.github/CODEOWNERS` names (the maintainer owns all of
  them), and a push after the approval dismisses it, so an approved PR cannot
  be extended and merged on the old approval. Approval of the most recent
  push is **off** on both: with it on, GitHub asks one approval of every PR,
  owned path or not, which would end both the agents' self-merge lane and the
  sync's merge. Every other PR still merges on
  the checks alone, at zero approving reviews. GitHub reads `CODEOWNERS` from the PR's base, so
  the rule binds on `staging` once the file is there. It binds the dev App,
  the agent account interactive sessions act as, and any other identity
  without the admin role: an agent's owned-path PR waits for the maintainer,
  and the agent account, owning nothing, cannot satisfy the rule by approving.
  What it does not stop is the merge click once the maintainer has approved;
  leaving that merge to the maintainer is `AGENTS.md`'s convention. The
  maintainer's own owned-path PR merges through the admin bypass, which is
  visible afterwards as a bypassed merge, and so does one opened by a session
  holding the maintainer's credentials, for which the rule is discipline
  again. The sync PR's diff against `staging` is the `main` commits `staging`
  lacks: writer data commits, the unattended lanes' jailed PRs, and each
  promotion's record commit, which fills `docs/freeze-record.md` and, after a
  promotion that registers something, stamps the code-owned
  `src/fedcourtsai/process_registry.json`. All of it is `main` history the
  maintainer already approved in a promotion or a jail already bounded, so
  **`staging: code owners` lets the dev App bypass it for pull requests**, and
  `sync-staging` lands the sync with its own merge call
  (`scripts/merge-when-green.sh`, which refuses any PR but a same-repository
  `main` head into `staging` there); armed auto-merge alone would wait on the
  review, since it never exercises a bypass. The bypass is the merging
  actor's, so what confines it to the sync is the code that holds the dev App
  key: its credentials live on the `prod` environment, which only `main` may
  use, so only promoted code can mint the token, and the only such code that
  merges into `staging` is that job. The required `staging-base` check is a
  narrower second guard: it keys on the PR's author, not its merger, and fails
  any PR the dev App opens into `staging` from a head other than `main`; it
  does not stop the dev App merging a PR someone else opened, which only the
  code holding the key prevents. **`staging: require
  PR`'s bypass: the repository admin role only**, and `staging: code owners`
  adds the dev App for pull requests alone; the admin role is the escape hatch
  for a main→staging sync when the ordinary PR path is unavailable, its content
  by construction already-gated `main` history merged with already-gated
  `staging` history.
  (The GitHub Actions app is not offered as a ruleset bypass actor, and the
  `promote` workflow is deliberately read-only.) The scheduled `sync-staging`
  workflow does hold a write token to this branch, and it bypasses the
  code-owner review alone: it opens an ordinary PR that must satisfy the same
  required checks as any other, and merges it only through them. Worth being precise about what
  binds there, since the sync PR is a special shape: `paths` is a genuine no-op
  for a head that is not a data-production branch, and the head sha may already
  carry a green `gate` from its push-to-`main` run. That push-run check covered
  `main`'s own last commit in *its* lane — for a writer's data commit, the data
  lane, with no lint, types or full suite — not the sync's merged tree, and
  when `sync-staging` finds the PR already mergeable it merges on that check:
  the PR's own `gate` run, which re-validates data and schemas over the merged
  tree in every lane, then follows the merge rather than gating it.
  That is adequate for content that is by construction already-gated `main`
  history, and it is not the same as a human reading the diff.
  The sync's own merge call judges a narrower set than the platform: of all
  the check runs on `main`'s tip, which every workflow run there reports to, it
  hears only the suites of the Actions runs the sync PR itself started, so a
  failed or slow `run-repair` or `run-ops` job at that tip neither stops nor
  delays it, while the push run's `gate` does not stand in for the PR's own.
  That listing is what the job's ambient token holds `actions: read` for.
  **Neither App bypasses `staging: require PR`**, so the
  identity-enforced "everything agentic lands via a PR" invariant
  holds one hop before `main` as well: the dev App token minted in the agent
  runs has no zero-PR path onto `staging`. It can create a `promote/` ref —
  the `promote: restrict creation` bypass belongs to the App, not to the
  train's job — and that is the residual. Creating a ref with an App token
  fires `push`, and the pushed commit's own push-triggered workflows run with
  the `staging` environment admitting the ref, so every job that mints the
  dev App token holds a theoretical route to staging's role and keys: create
  `promote/x` at a commit whose workflow file binds `staging` on push. It is
  bounded where the token is: only `main`'s code mints it (`prod` admits
  `main` alone), none of that code creates a ref but the train's `write`
  job, which creates one only at a commit on staging's first-parent chain —
  code that already passed `staging`'s review — and the App holds no
  Workflows permission (above), so a commit adding a workflow file cannot be
  pushed with it at all. A candidate whose head is off staging's first-parent
  chain is one the train reports and never dispatches at, marks ready or
  merges, and one the required `promotion-gate` check fails on its
  `provenance` stage, so such a ref never reaches `main`.
- **`case variants: restrict creation`** — restricts creation of
  `refs/heads/[Mm][Aa][Ii][Nn]` and `refs/heads/[Ss][Tt][Aa][Gg][Ii][Nn][Gg]`,
  **bypass: the repository admin role only**. Every environment that admits
  `main` or `staging` by name (`prod`, `corpus-write`, `corpus-check`,
  `corpus-check-auto`, `review`, `review-auto`, `website`, `staging`) does so through a branch policy,
  and whether a policy matches case-insensitively is not documented; refusing every
  other casing of those names at creation makes the question moot, so no
  write holder can push a `Main` or `Staging` branch carrying its own
  workflow. The rule fires only on creation, so the existing `main` and
  `staging` branches are untouched; both are kept from deletion by their
  history rulesets (`main: protect history`, `staging: protect history`). The `contexts` stage does not check this ruleset;
  confirm it by pushing `Staging` from a non-admin account, which must be
  refused.
- **`ops-metrics: protect history`** — the same force-push and deletion block on the
  orphan `ops-metrics` branch, where `run-ops` appends its JSON snapshots and the
  corpus-writer path (`run-pull`, `run-seed` and `run-repair`, via the `publish-corpus-verdict`
  action) publishes
  the data-validation verdict, the live-frontier snapshot and the AI watchlist's
  corpus check for `run-ops` to present.
  `run-ops` also keeps the off-ledger spend records there, swept from
  `off-ledger-spend-*` run artifacts. Artifacts are uploaded by any run, a fork
  PR's included, so the sweep reads only those uploaded by a run of one of the
  five recording workflows from this repository on `main`, `staging` or
  `promote/*`, keeps only records that name that run, workflow and branch, and
  parses them as data in a directory of their own. The records are reported
  and gate nothing: no spend backstop or review-hold budget reads them, so a
  forged one could misstate a report and nothing more.
  Every writer only ever does a normal append push (never a force-push), so the rule
  does not impede them; it guards the metrics history from accidental or malicious
  rewrite once the repo is public. No required PR (the jobs push directly) and no
  bypass needed.

## Repository merge settings

Settings → General → Pull Requests. Seven lanes ask GitHub to merge a PR when the
required checks pass — the predict and evaluate `collect` jobs, one PR per run,
`run-analytics`'s daily big-case board, its contest forecast, its weekly update history, its metrics
refresh and its topic-label publish, and `summarize`'s publish job; `sync-staging`
arms the same auto-merge on its sync PR. These settings are what let that
happen and keep the branch list clean. To reproduce the repo (or use it as a template), set:

| Setting | Value | Why |
|---------|-------|-----|
| **Allow auto-merge** | **on** | The `collect`, `big-cases`, `contest-forecast`, `public-updates`, `metrics-refresh` and `qp-topic-publish` jobs and `summarize`'s `publish` job each run `gh pr merge --auto --merge` before merging the PR themselves, so a PR their own merge gives up on (a slow check, a refusal) still lands the moment the maintainer approves it; `sync-staging` arms it on the sync PR. With it off that call errors and each degrades gracefully (log a warning and carry on); the jobs' own merge does not depend on it. |
| **Allow squash merging** | **off** | No lane squashes. A data-run PR lands as a merge commit whose subject is the PR's title and number when its job or the armed auto-merge lands it (`scripts/merge-when-green.sh`, and the same subject on the auto-merge arm), so `main`'s first-parent log reads one line per run and carries the auto-released mark the review hold counts its daily cap from. A hand merge — a reviewed lane's PR, and a data PR whose own merge gave up or that carried an open PR's content — takes the default subject the next row sets to the same title. |
| **Default merge commit message** | **Pull request title** | A hand-merged PR's merge commit takes `<title> (#N)` as its subject, the subject the jobs' own merges set. With the platform's `Merge pull request #N from <branch>` instead, an auto-released round merged by hand keeps its mark only on the branch commit beneath, dated when it was built rather than when it landed, so a PR that waited a day under review drops out of the review hold's daily count. |
| **Automatically delete head branches** | **on** | A new `predict/run-<id>` branch is pushed every run; without this they accumulate. (It cannot touch `main`: GitHub skips the default branch, and `main: protect history` refuses deletion from anyone.) |
| **Allow merge commits** | **on** | The only method. `sync-staging` merges `main` into `staging` with `--merge`. A squash or rebase would land a commit with no parent link to `main`'s tip, so the promotion gate's ancestry check would fail and the next sync would reopen the same PR forever. |

Rebase-merge is not used by the pipeline, and every require-PR ruleset pins
`allowed_merge_methods` to `merge` — so it is refused on `main` and
`staging` regardless of the repo-level toggle. A rebase-merge of either
ancestry-critical merge would replay commits onto the target, breaking the
shared history *and* rewriting the pre-registration record's commit ids; no
lane needs it. The unattended merge does **not** weaken the gate: the jobs ask
to merge and the platform refuses until the required `gate` + `paths` checks
pass, because the dev App that opens and merges these PRs is not a bypass actor
on the ruleset that requires them (above), so the checks bind; it bypasses only
the approval requirement. A bounded diff is what makes merging unattended safe, and the `paths`
check carries one per lane: the append-only `data/` jail for agent output, and
`assert-board-paths` — the board's two files, written, nothing else — for the
big-case board, `assert-contest-paths` — a contest's forecast and its
reconciliations, written, nothing else — for the contest forecast, and `assert-update-paths` — added week files under
`metrics/updates/`, nothing else — for the weekly update history. The
reviewed record-fill lane gets the same treatment from `assert-record-fill`:
in-place fills of the freeze-record placeholders the base already holds,
nothing else.

The predict/evaluate `collect` job latches each run's rolled-up agent flags onto
one long-lived `agent-feedback` tracking issue — the durable, centralized home for
a note that must survive even a fully-failed run that opens no PR. It posts that
comment with the job's **ambient `GITHUB_TOKEN`** (job-scoped **`issues: write`**),
*not* the dev App token: latching needs no cross-workflow trigger (no workflow
in this repository keys on `issues: labeled` at all, so labeling triggers
nothing), which is the only reason a workflow here ever reaches for the App
token — so issue-write deliberately stays **off** the App token that
carries `contents: write` and opens and merges the run PR. The same job raises
the `withheld-round` alarm on the same token when its secret scan withholds a
run's output: it opens or reuses the one issue under that label and comments
the scan's redacted report (file, rule and line, never the matched text) with
harness-rendered counts and identifiers, so no artifact content reaches the
issue. This mirrors `run-ops`,
which posts its `data-validation` / `ai-watchlist` / `pipeline-health` / `daily-digest` issues with the same
ambient token, `run-analytics`' ai-candidates and ai-follow-ons jobs, which
comment the week's AI-case candidates and follow-on dockets on the long-lived
`ai-candidates` issue with it, and its merits-coverage-alarm,
order-reconcile-alarm and coverage-verdict-alarm jobs, which open, refresh
and close the one `merits-coverage`, the one `order-reconcile` and the one
`forecast-coverage` alarm issue with it —
each of those labels
non-triggering, so a reporting job opening an issue can never start a spending
run — and `run-pull`, whose failure-only
run-log issues ride the ambient token for the same reason (its App token is
reserved for the writes that must reach `main` through the
deterministic-writer bypass: the corpus commits and the published verdict).
The capability is therefore on the lower-trust token, which bypasses no
required check, scoped
to issue comments/creation only; and the agent never touches it (a Claude cell's
token is the cell job's own, capped at `contents: read`, and the agent writes
`flags.json` locally — the trusted `collect` job does the surfacing). So docket text the agent ingests cannot reach it, and the
worst a misbehaving `collect` run can do with it is post an issue comment or read
the repository's own Actions artifacts — that job also holds `actions: read`, so
it can fetch its run's cell artifacts per artifact (four at a time) instead of
as a single fail-fast batch (a transient failure of which once discarded a
whole run's output). The grant is repo-wide read, as Actions scopes cannot be run-scoped; it
is acceptable here because `collect` runs no agent code and nothing
agent-controlled steers which API it calls. A `reasoning-pilot` round skips
`collect`; its `pilot-report` job binds no environment, holds no secret and a
`contents: read` token, reads the round's artifacts through the runtime token
(the sample by artifact id), parses the agent-written evaluations as data, and
uploads one seven-day artifact of the round's own evaluations and the report.

The cells make no issue write of their own. The engine watchdog (*Graceful
degradation on limits* in [pipeline.md](pipeline.md)) brackets every engine's
cell step and holds no credential: its log, markers and shapes-only bundle stay
on the runner and leave through the cell's own tail — the disarm step's
`::warning::` and step-summary line, the `engine_deadline` field it records in
`status.json`, and the cell artifact — which runs because a watchdog that acts
*concludes* the step.

The predict/evaluate `plan` job needs **no issue write at all**: a round derives
its own backlog and holds no request open anywhere, so a matrix the scope gate
empties strands nothing to close — the plan report on the run is the whole
record. Its token is `contents: read` plus the `id-token: write` the read-only
corpus role needs. Predict's `plan` also holds **`actions: read`** and
**`pull-requests: read`**, both on the same ambient token and the same reasoning
as `collect`'s: its stranded-run guard lists recent runs and their artifact
*names* (it downloads nothing) and reads whether this lane's collect PR has
merged, to avoid re-minting cells that already ran. Evaluate's `plan` holds
**`actions: read`** too, on every round of the workflow since a grant is
job-scoped, for the `reasoning-pilot-merits` round alone to use: it lists
run-backtest's runs and downloads one artifact of them, the `merits-forecasts`
tree a successful run of that workflow file on `main`, by dispatch or schedule,
at a commit `main` still contains, uploaded, by artifact id, into the runner's
temp directory. The run is chosen by that fixed derivation, not by any input,
and the tree is agent-written, so `reasoning-pilot-merits-sample` refuses it
whole if any entry falls outside the keep layout before anything reads it, and
rebuilds each event's definition and outcome from the corpus rather than
taking them from it. The kept forecasts then reach the judges the way any
forecast does, as documents to grade under the prompt's data-not-instructions
rule. These grants are repo-wide
because neither scope can be narrowed to one run or one branch, all are reads
with no write beside them, and `plan` runs no agent code — it opens, comments on
and reviews nothing. The PR read is what `contents: read` cannot answer: the
merge state of a branch this job never fetches.

That read is the census step's one input from outside this workflow's own run
history, and it is bounded twice. It takes only PR metadata — number, head ref,
head repository, state, merge stamp — projected in the API call itself, so the
PR *bodies*, which carry rolled-up agent flag text on this lane, never reach the
job. And it counts a head only from **this** repository: the pulls listing
includes fork PRs, whose head ref is the fork's own branch name with no owner in
it, so on a public repo a branch named `predict/run-<stamp>` on anyone's fork
would otherwise read as a run's open collect PR and withhold a legitimate round.
Pushing a branch here needs write access, which is what makes a head ref this
lane's own word — the same conjunct `ci.yml`'s `main-base` jail requires before
believing a head's name. The test is applied in the fetch and again in
`read_collect_prs`, so a row from anywhere else is dropped and reported rather
than believed.

## The `prod` environment

Every secret and the production read-only S3 role ARN live on the `prod`
environment (the read-write role's ARN lives on `corpus-write`, with copies of
the few names the writer jobs read: *`corpus-write` holds the production
read-write role* below) — the dev and data Apps'
credentials (the engine keys have per-environment twins on `staging`,
recorded where those holders are described, and `staging` also still holds the
unused `fedcourtsai-staging` App pair until an admin deletes it), the three
OpenAI federation variables (provider, service account and audience, on
`staging` too: *Codex cells sign in by workload identity federation* below),
the Gemini API key,
the four Anthropic federation
variables (rule, organization, service account and workspace, on `staging`
too: *Claude cells sign in by workload identity federation* below),
the CourtListener API token (used by pull's ingestion; by the opinion
enrichment — the dispatched enrich job's step and, step-scoped, the live job's
awaiting-grading enrichment step and its decision-below fill step, the only two
steps of that job holding it; by
`run-repair`'s `handoff-lend` job, step-scoped to the step that reads the
link source for the document back-fill's link-source mode, in a job that
assumes no cloud role, mints no App token and fetches no filing; by
`run-analytics`'s order-scan job, step-scoped to its scan step, in a job that
assumes no cloud role and mints no App token; by its appeal-sample job,
step-scoped to its sample step, in a job that likewise assumes no role and
mints no App token; by its ai-candidates and
ai-follow-ons jobs, each step-scoped to its search step, in jobs that likewise
assume no role and mint no App token; by its decision-below job,
step-scoped to its dry-run step, in a job that holds the read-only role for
its corpus pull and mints no App token; by the MCP
sidecar composite's launch step — the cells', `integration-test`'s
engine-smoke **codex** leg, its engine-actions-smoke and engine-tool-smoke
legs and each repro-family leg, all of which wire the same sidecar to exercise it —
whose background `mcp-serve` process serves agent
retrieval over localhost, the cells having no REST fallback, so no agent step
carries the token and no client config file does either; unset degrades the
agents to anonymous rate limits; and by the collect jobs' secret scan, which
needs the live value to search the run's output for it), the read-only AWS
role ARN and region, and the corpus estate's base URL — `CORPUS_BASE_URL`, one per
deployment environment and the sole corpus address every lane resolves, since
both store halves and the corpus-split mode follow from it; its value is
out of band, never committed, and an environment missing it has no corpus at
all rather than half of one. Every job that needs any of
them declares an environment, and every job outside `integration-test`,
`run-analytics` and `summarize` declares `prod` — those three resolve the
environment from the dispatching ref instead (the branch-resolution paragraph
below; `summarize`'s publish job, which runs on `main` only, is the literal
`prod`), which is what makes their staging dispatches rehearsals — with seven
deliberate exceptions, by environment: the two holds below,
`corpus-check`'s `run` and `run-auto` jobs, which bind `corpus-check` and
`corpus-check-auto` (the paragraphs after them), the corpus writer jobs,
which bind `corpus-write` (the paragraph after those), `post-public-update`'s
`post`, `post-forecasts` and `post-ai-cases` jobs, which bind `website` (*The `website`
environment*), and
`staging-corpus-refresh`'s `refresh` job, which binds `staging`. The `approval` jobs of run-predict,
run-evaluate, run-backtest and summarize, and run-analytics's
`qp-topic-approval`, declare
**`review`**, an environment that exists *only* for its required reviewers.
It carries no secrets, no variables and no role, and its deployment branches
are `main` and `staging` — `staging` so that the staging rehearsals of
summarize and the topic-label lane (the two held lanes whose other jobs
resolve their environment from the ref) pass the same hold their production
runs do. A `run-predict`, `run-evaluate`, `summarize` or topic-label round its
own plan auto-released binds **`review-auto`** instead
(`run-backtest` never does): no required reviewers, on purpose — adding one
would only make it a second `review` — no secrets, no variables, no role, and
deployment branches restricted to `main`, so only a `main` run adds to the
deployment count every lane's next plan reads against the shared daily cap,
and a summarize or topic-label staging rehearsal always holds on `review`. Create it that way
before setting the caps: GitHub would otherwise create it on first reference
with no branch policy, and the promotion gate's `contexts` stage refuses a
`main` that binds it unless it is restricted to `main` and carries no secrets
or variables. The deployment count is only as good as the deployment record,
which any write holder could prune, and that includes the agent account
interactive sessions act as. So the daily cap reads a second record beside it,
the auto-released commits on `main` (collect marks a released predict or
evaluate round's ready commit, summarize's and the topic labeler's publish
steps their commits, and `main`'s history cannot be rewritten), and takes the larger count; an
unreadable record keeps the hold. A write holder could still edit an unmerged
collect PR's commit, and the summaries and labels branches are rebuilt each
run and merge only on a maintainer's review, so the committed count bounds what has landed,
not what is in flight. Before a round spends, three bounds apply: the
per-round cap and the daily count, which bound *estimated* spend, and the
trailing budget, which projects measured spend from the committed ledger plus
an in-flight allowance plus the round's estimate and must sit below the
`spend` backstop's ceiling (a budget at or above it holds every round). Both
the budget and the backstop read the committed ledger, so both lag it, and
actual spend can exceed an estimate; the backstop is the bound that stops
minting outright, and it stops the next round, never the current one. The
knobs change only by promotion, so the immediate stop for auto-release is the
environment itself: adding a required reviewer to `review-auto` makes every
round of every lane that binds it wait like a held one, from the next round
on, with no commit. The promotion gate checks only `review-auto`'s branch
policy and that it holds no secrets or variables, so the added reviewer does
not block a promotion. Setting the `DISPATCH_CHAIN_ENABLED` variable to
`false` stops only predict's chaining; a scheduled round still auto-releases
within the caps. In either
environment, each job it gates runs one echo under `permissions: {}`, so the
environment grants nothing and merely withholds the spend behind it — a
fan-out's matrix, the back-test's fortnightly replay, or a case-summary
run — until
a named reviewer releases it; one environment serves every spend hold
rather than each minting its own. It must be
created **with required reviewers configured before the gate promotes**:
GitHub auto-creates a referenced environment unprotected, and an unprotected
`review` environment is no gate at all. Leave **prevent self-review off**: the run's actor is the
maintainer on every manual `workflow_dispatch` (a chained one runs as the
dispatch App), and in a
single-maintainer org blocking self-approval would strand exactly those runs
in *Waiting* until the thirty-day expiry — the hold is a deliberateness gate
here, not two-person control, a call to revisit if a second maintainer
joins. `staging-corpus-refresh` declares **`staging`** — the same environment
the integration scenarios bind, because the staging read-write role's trust
deliberately names it (see *The staging corpus* below). And among the fan-out
workflows, on run-backtest and on summarize, the `rejected` reporters declare no environment
at all and run under
`permissions: {}`: writing "the hold did not release" to the run's Actions
summary needs no secret and no token, and the step must work even when nothing
else did. run-backtest's `cadence` guard is the one other environment-less job:
it decides whether the fortnight runs at all, holds `actions: read` on the
ambient token to read this workflow's own run history, and reaches no
credential, no corpus and no agent.

**`corpus-check` holds the read-only role for one lane, behind the
maintainer's approval.** The `run` job of `corpus-check.yml` binds it, and no
other job may (`tests/test_workflow_auth_gate.py`). It is the one environment
whose job runs code its ref did not review: the check a same-repository PR
declares, at that PR's head ([corpus-check.md](corpus-check.md)). Configure it
with:

- **required reviewers**: the maintainer alone — the login
  `config/corpus-check.yaml` names as `approver`, and no other user or team,
  since any other reviewer could release the role on their own approval. This
  is the gate: the approval releases one planned head SHA and command, named
  on the run's summary page. The workflow also opens with the run gate (*The
  run gate and its allow-list* above): the schedule passes it, a dispatch or
  a re-run proceeds only for a human `config/dispatchers.json` names, and a
  re-run of the check waits on a fresh approval besides. Leave prevent-self-review off, on the `review` environment's
  reasoning — the run's actor is the schedule or the maintainer's own
  dispatch.
- **deployment branches**: `main` alone, as a named custom policy. The lane's
  triggers run `main`'s workflow file, so this is what keeps a workflow edited
  on any other ref from binding the environment.
- **variables**: `AWS_ROLE_TO_ASSUME_READONLY`, `AWS_REGION` and
  `CORPUS_BASE_URL`, each the value `prod` holds; **no secrets** and no other
  variable. The workflow hands the check only the session the role issues
  and the corpus address, but anything the environment held would sit in a
  job running PR-head code.

**Provision in this order: protect the environment first, extend the role's
trust second.** Once the read-only role's trust names
`environment:corpus-check`, a job binding that environment holds the role —
and GitHub auto-creates a referenced environment with no reviewer and no
branch policy, so until the environment exists, protected, any write holder
can push a branch whose own workflow binds it and names the role. The
promotion gate's `contexts` stage checks the environment
(`fedcourtsai.environment_checks`, resolving the approver's user id at run
time): it exists, its required reviewers are exactly the approver — no other
user, no team — its branch policy admits exactly `main`, it holds no secret,
and its variables are among the three above. The stage runs by hand with an
admin-read token, as an optional one-off read; a promotion's
`contexts-due` line names a batch that changes the approver
(`config/corpus-check.yaml` or `corpus_check.py`) or the check itself
(*Promotion* in [pipeline.md](pipeline.md) says what the stage judges). The lane's plan job reads the environment too, with its
`actions: read` grant, and plans nothing while the reviewer or the policy is
missing; it cannot see secrets or variables, so the gate is the check that
holds.

The approval UI shows a workflow name and a ref, not a diff, which is why the
plan job's run summary names the PR, the pinned head SHA, the PR author and the
head commit's author, committer and signature state, and the command, with a
comparison link pinned to that SHA. The head's install and the check run as a
separate unprivileged account, not the runner's: what that closes, and what
the lane gives up, is [corpus-check.md](corpus-check.md).

**`corpus-check-auto` holds the same role for the lane's unapproved path,
which runs no PR code.** The `run-auto` job of `corpus-check.yml` binds it,
and no other job may. It answers only a request whose block asks for `main`'s
code (`at: main`) and names a `uv run fedcourts` subcommand on the auto
allowlist in `config/corpus-check.yaml` — read-only queries that print counts
and identifiers, whose full option surface the maintainer-owned
`tests/test_corpus_check_auto_surface.py` pins, so widening one is an owned
change — and its tree is the run's own commit of `main`: the PR head
is never checked out or fetched, and the parsed command line is all the job
takes from the PR. So the lane's invariant holds across both environments: no
PR-supplied code runs with the corpus credential without the maintainer's
approval. Configure it with:

- **required reviewers**: none. Adding one is the immediate stop for the
  unapproved path — every auto run then waits for a click — and the promotion
  gate does not object to it.
- **deployment branches**: `main` alone, as a named custom policy. With no
  reviewer this is the environment's one control: it is what keeps a
  workflow written on any other ref from binding the environment and so
  holding the read-only role.
- **variables**: the same three as `corpus-check`, each the value `prod`
  holds; **no secrets** and no other variable.

**Provision it in the same order, before the promotion that carries the
`run-auto` job**: create the environment so, then add
`repo:<owner>/<repo>:environment:corpus-check-auto` to the read-only role's
trust (*S3 / the private stores* below). The promotion gate's `contexts`
stage checks it whenever it runs (`fedcourtsai.environment_checks`): it
exists, its branch policy admits exactly `main`, it holds no secret, and its
variables are among the three — so the stage fails until it is provisioned.
The promotion carrying the `run-auto` job changes a workflow, so its
`contexts-due` line names it.
The plan job reads its existence and branch policy on every poll, and while
either is missing routes every request to the approval.

**`corpus-write` holds the production read-write role for the corpus
writers alone.** Every job that assumes the read-write role binds it —
`run-pull`'s `pull`, `live` and `enrich`, `run-seed`'s `seed`,
`ocr-sweep` and `opinion-record`, and `run-repair`'s corpus (`repair`), `applications`,
`decision-record` and `opinion-record` jobs — and no other job may:
`tests/test_workflow_corpus_write.py` holds every job naming the read-write
role to the literal `corpus-write`, and refuses the environment to every
other job, an agent job above all. The read-write role's trust names
`environment:corpus-write` and nothing else, so a job
binding `prod` — every agent cell among them, each holding
`id-token: write` — mints a token no role that writes a production store
accepts. (The environment shares its name with the writers' `corpus-write`
concurrency lock, which is a different thing: the vote writer and re-grade
jobs take the lock under `prod`, holding no role, and the corpus and
decision-record jobs' dry runs bind the environment without taking the lock.) It removes
*agents* from the write role's reach, not hostile *parsers*: the writer jobs
parse fetched third-party content while holding or able to mint the role — the pull and seed
windows' fetched dockets (*S3 / the private stores* below). Configure it with:

- **deployment branches**: `main` alone, as a named custom policy. The
  writers' triggers run `main`'s workflow file, and this policy is what
  keeps a workflow edited on any other ref from binding the environment —
  and so, through the trust, from holding the read-write role.
- **no required reviewers**: the writer windows run on schedules several
  times a day, and a reviewer would hold every one. What the environment
  admits is `main`'s reviewed code, the provenance control `prod` gives.
- **secrets and variables**: only what the writer jobs read, each the value
  `prod` holds — the data App's private key and client id, the
  CourtListener API token and `run-pull`'s rate caps, both corpus role ARNs
  (the decision-record job pulls with the read-only one, so the read-only
  role's trust names `environment:corpus-write` too), the region and the
  corpus estate's base URL. Every one is required but the three rate caps,
  which are optional: unset, `run-pull` falls back to its default rates and
  the gate does not notice, so copying them when `prod` tunes them is an
  explicit provisioning step. The list is
  `fedcourtsai.environment_checks`'s, tested against what the jobs binding
  the environment read. The data App's key and client id, the CourtListener
  token and the corpus base URL then live on both `prod` and `corpus-write`,
  so a rotation or a move updates both.

**Re-provisioning keeps this order: protect the environment and widen the
trust first, move the jobs second, narrow the trust last.** Create the
environment with the policy and names above and add
`environment:corpus-write` to both corpus roles' trusts, keeping
`environment:prod` (or whichever subject the writer jobs bind until then) on
the read-write role; promote the workflows that bind
`corpus-write`; then, once a writer window has succeeded under it, remove that
subject from the read-write role's trust. Narrowing first fails every
writer window; skipping the last step leaves a `prod` job able to mint a token
the read-write role accepts. The
promotion gate's `contexts` stage checks the environment whenever it runs
(`fedcourts assert-corpus-write-environment`): it exists,
its branch policy admits exactly `main`, it holds every name above but the
optional rate caps and nothing outside them, and no listing it reads is a
truncated page. The gate cannot read the trust statements,
which live in IAM: that the read-write role names `corpus-write` alone is
the maintainer's to keep.

**The Gemini cell env allowlist carries `_cell_env`'s identifiers, the corpus
sidecar's two non-secret names, and nothing else.** Gemini's CLI sanitizer
strips every env var from the agent's shell in CI
(strict mode is forced by `GITHUB_SHA`), so the cell workflows name the cell
contract — court/docket/event/actor/run/model ids, plus the back-test's
replay clock in both halves (`DECIDED_BEFORE`, the docket Term, and
`REPLAY_CUTOFF`, the dated cell's cutoff day), plus `FEDCOURTS_CORPUS_BACKEND` and
`FEDCOURTS_CORPUS_SERVICE_URL` (a backend name and a localhost URL: the corpus
sidecar contract, and what gives this engine the corpus retrieval the sanitizer
could never grant via AWS credentials) —
under `security.environmentVariableRedaction.allowed` in
the `.gemini/settings.json` they generate. Those are public identifiers the agent
already holds inline in its own prompt, so the allowlist adds no information; it
exists so the agent can resolve its own cell's paths the way Claude and Codex do.
**Adding a name outside that contract needs a security review**: the CLI refuses
to allowlist `/TOKEN|SECRET|KEY|AUTH|CREDENTIAL|PRIVATE|CERT/i` names and screens
a handful of credential-shaped *values*, but both are heuristics — a
secret-carrying name that dodges the keyword list (and a value that is not one of
the ~8 known shapes) would pass. Relatedly, never put anything sensitive in a
`GEMINI_CLI_*` variable: that prefix is an unconditional bypass of both screens.

**Deployment branches are restricted to `main`** — on `prod`,
`corpus-write`, `corpus-check`, `corpus-check-auto`, `review-auto` and
`website` (and to `staging` and
the promotion train's `promote/*` candidates on the `staging` environment,
whose policy is load-bearing twice over: the
read-only role's trust names it, and so does the one write-capable role
outside `corpus-write`); `review`
admits `main` and `staging` — it holds nothing a branch could take, so its
policy only decides which refs may request a spend hold, and a staging
rehearsal of a held lane must be among them. A job can read the environment's
secrets only when it runs from `main`, so a workflow authored on a PR branch runs
**without** the App keys or S3 role: a malicious or prompt-injected
workflow added in a PR cannot exfiltrate secrets on its own PR run; the change
reaches the privileged context only after it is merged to `main`, which required
review. `corpus-check` is the one job that runs a PR's *code* inside an
environment — never its workflow file — and it does so behind its own required
reviewer (above); its reviewer-less `run-auto` job runs `main`'s code only.

Every `prod` job already runs from a `main` ref for its trigger — a `schedule`
fires only from the default branch, and a production `workflow_dispatch` is
made against `main` — so the restriction breaks nothing. The two triggers
divide the trust between them: a schedule can start only what a
maintainer-approved promotion put on `main`, and a dispatch is gated twice —
by GitHub on repository write, then by the run gate on who among write
holders it is (a human `config/dispatchers.json` names, or the pipeline bot it
allows for that workflow). The run gate also refuses a re-run by anyone
else, and fails the run when it does. It lives in the workflow file, so it holds only on refs whose workflow
carries it, and this restriction is what makes that enough: a dispatch from a
branch whose workflow drops the gate binds no environment that holds
anything.

**The integration-test workflow selects its environment by input**
(`deploy-environment`, a closed choice of `auto`/`prod`/`staging` defaulting to
branch resolution: a `main` dispatch resolves `prod`, a `staging` dispatch
or one at a `promote/` candidate `staging`, and any other branch its own
name; an explicit choice still wins). A dispatch whose job *binds* `prod` from
anything but `main`, or binds `staging` from anything but `staging` or a
`promote/*` candidate, is refused
at its deployment-branch gate before any step runs; an `auto` dispatch from any
other branch resolves that branch's own name, auto-creating an unprotected,
empty environment with no role variables —
the AWS roles' trust policies pin the OIDC `sub` to the named environments, so
it can assume nothing. The refusal keys on binding, not on the input string: the
collect scenario binds no environment and so dispatches from anywhere regardless
of what its input says.

**`run-analytics` resolves its environments the same way, minus the input**:
pure branch resolution, no override, so the dispatching ref alone decides —
`main` (and the weekly schedule, which fires only there) binds `prod`,
`staging` binds `staging`, and anything else binds the empty auto-created
environment above. It binds `staging` on **dispatch only** — its one
non-dispatch trigger, the schedule, always lands on `prod` — and its
publish steps (the two dev-App mints, the git identities, the review-PR
steps) are additionally fenced to `main`-branch runs, so a staging-bound
dispatch is a read-and-spend rehearsal that can open nothing.

**`summarize` resolves its plan, stage and generate jobs the same way** — no
input override, `main` (and the daily schedule) to `prod`, `staging` to
`staging`, anything else to the empty auto-created environment — so a
staging dispatch reads the staging corpus pair and spends on staging's
Anthropic workspace, behind the same `review` hold. Its publish job is the
literal `prod` and runs only on `refs/heads/main`, so a rehearsal ends with
the summaries in a run artifact and nothing opened.

**`staging` is restricted to the `staging` branch and the `promote/*`
candidates, and carries no reviewer rule** — the same shape as `prod`, one
branch lower. Its named custom policies are `staging` and `promote/*`; the
promotion gate's admin-read `contexts` stage requires `staging` and admits
no branch but those two. Add `promote/*` only after the `promote:` rulesets
hold (*Branch protection*: the setup order). The branch policy is the
gate, and what it enforces is **code provenance**: only code that passed a pull
request plus the `gate` and `paths` checks on the `staging` ruleset can bind the
environment — a candidate is a commit already on staging, cut by the dev App
alone and frozen by the `promote:` rulesets, so admitting `promote/*` admits
no code `staging` did not already hold — with two carve-outs this document
records above: the admin bypass
on that ruleset, and the absence of `strict_required_status_checks_policy`, so a
PR may be green against a stale base. It holds without a human present at
dispatch time, and it is a property of the *code* — which a per-run approval
does not assert, since the approval UI shows a workflow name and a ref, not a
diff.

A per-run approval is the stronger control against a *second* write-access
human, who could otherwise merge to `staging` (the ruleset requires zero
approving reviews off the code-owned paths) and reach the environment without
the maintainer; the code-owner rule already stops such a collaborator changing
the workflows themselves. Such a per-run approval is
redundant against the arrangement that exists: no workflow declares
`actions: write`, the one App granted an Actions scope (the dispatch App) is
minted only by the two chain jobs, whose code starts nothing but `run-predict`
on `main`, and by the promotion train's `dispatch-gate`, whose code starts
nothing but the side-effect-free `integration-test` `gate` suite at a frozen
candidate, once per head, and the run gate refuses a dispatch or a re-run by any login
`config/dispatchers.json` does not name, the agent account among them — and
runs no code but its own owned module, so a `staging` merge cannot loosen it —
so
dispatching anything that binds `staging` is still a maintainer-only act but
for that one suite at a candidate, and with `prevent_self_review` off the approval is a
second click on the same decision by the same person. **Revisit the moment any
premise changes**: a second write-access collaborator; the first *token* that
can dispatch, whether a workflow declaring `actions: write` or any App
granted an Actions scope; the first workflow that binds `staging` on a
**non-dispatch trigger** — a `push` or `pull_request` filter naming the branch
would bind the environment on the merge itself, and agents merge their own PRs
to `staging`, which since the environment carries the staging write role's
trust would hand *write* reach on the fixture, not just read and spend, at an
agent's own merge. The second premise **has** fired with the dispatch App, and
is answered by where its key lives rather than by what its token can do: the
token could start any workflow on any ref, but the key is a `prod` secret, so
only jobs on `main` — maintainer-promoted code — can mint it, and the only
such jobs are the two chain jobs and the train's `dispatch-gate`, which hold
no agent, corpus or PR-head code. A change that adds a minter, a chain job
that dispatches anything but `run-predict` on `main`, or a train dispatch of
anything but `integration-test` `scenario=gate` at a `promote/` candidate,
reopens it. The first premise **has** fired too,
with the agent account (*The agent account and the two teams* above): a
write-access identity whose lane is merging its own PRs to `staging`. It is
answered in the repository rather than by its role or its credential path —
the write role permits `workflow_dispatch` and re-runs, and the run gate
refuses both for any login the maintainer-owned `config/dispatchers.json` does
not name, which the account never is — with the session proxy its connection
runs through refusing them as well, and by the code-owner rule, which holds
its workflow changes, that allow-list and the gate's self-contained module for
the maintainer. Adding the account to the allow-list, a gated workflow losing
its `authorize` or `run-gate` job, or the gate importing code nobody owns
reopens it. Another premise **has** fired, and this
paragraph answers the
question it was holding: the `staging` environment is repointed at the
staging corpus (the runbook's step 5), so the promotion gate's freshness
evidence is now produced against a corpus the staging write role can reach.
`staging` still carries no per-run reviewer rule, on three controls that
together keep that evidence honest without one: the only write-capable path
to the staging pair is the refresh lane's role, and its runs — like every
evidence-bearing run — begin with a maintainer-only dispatch; the
re-seed-before-evidence practice below resets the slice, so a poisoned
fixture cannot persist into a promotion's evidence; and the permission
surface that could quietly widen a staging job waits for the maintainer even
into `staging` (the code-owner rule recorded below). A per-run reviewer rule is
the escalation if any dispatch-side premise above breaks. No workflow
filters on a staging ref today; every branch filter names `main`.

What neither shape covers: the `staging` ruleset requires no workflow linter, so
a workflow change that reads a secret is caught by no *required* check.
`lint-actions` still runs zizmor and actionlint on any PR touching `.github/**`,
non-blockingly, and the branch policy forces such a change to become a PR diff
at all. The real control is that `.github/workflows/**` and
`.github/actions/**` — the permission surface, composites included, since a
composite runs inside the job and reads the same secrets — and
`engines/**`, the engine CLI pins and lockfiles every agent cell
installs and executes, wait for the maintainer even into `staging`. The `staging` ruleset enforces it for every
identity without the admin role: it requires a code owner's review, and
`.github/CODEOWNERS` names the maintainer as owner of those directories, of
this document and `SECURITY.md`, of the promotion gate and lane machinery, of
the authorization check (`src/fedcourtsai/authz.py` and its tests), of the
agent configs, of the unattended-spend authority, of the development
sessions' instructions and setup (`AGENTS.md`, `CLAUDE.md` and `.claude/`, at
any depth, the other agent context names, and `.devcontainer/`), and of the CODEOWNERS file itself. The admin role is the
exception, used by the maintainer's own PR to an owned path, since GitHub
does not let an author approve their own PR. Interactive agent sessions act
as the agent account, `modelmirror-agent`, which holds write through the
`agents` team and appears on no bypass list, so the rule binds them: an
agent's owned-path PR cannot merge until the maintainer approves its latest
push. A session that holds the maintainer's own credentials holds the admin
bypass, and could approve an owned-path PR someone else opened with an
approval that reads as the maintainer's; for such a session the rule is
`AGENTS.md`'s convention, recorded as such.

Blast radius is bounded on **integrity of production**, not on confidentiality
or spend: staging's engine keys are separate and independently revocable, and
its **read-only** AWS role has no write path to the *production* corpus — but
that role reads and lists the access-gated corpus and the per-case content
store, and the environment now also carries a role that writes the staging
pair (next paragraph). So the exposure a workflow change at the staging head
buys is corpus *read*, model *spend*, and a write to the re-seedable staging
fixture. (The environment also still carries the unused `fedcourtsai-staging`
App pair — see *The GitHub Apps*; until an admin deletes it, a workflow change
at the staging head could mint from it up to that App's grant, which is Issues
alone, and an App-authored issue write starts nothing here because no
privileged workflow keys on an `issues` or `issue_comment` trigger.)

**The staging read-write role adds a write to that radius, and it is the
kind that does not move the integrity bound.** Its trust names the `staging`
environment itself, the one every staging reader binds too. Production is
narrower by design — its read-write role's trust names `corpus-write`
alone, which only the writer jobs bind, an IAM statement the gate cannot
read and the maintainer keeps (*`corpus-write` holds the production read-write role* above) — and
staging deliberately is
not: what staging-head code can write is the disposable staging pair, so
review of what reaches the branch stays the control there, and a change that
wrongly writes from a reader job fails *visibly here*, in the testing the
maintainer reads before promotion, while in production the same write fails
its AssumeRole. What staging-head
code can now write is the staging pair: a lean slice of real cases, rebuilt
from production by one dispatch. It buys **no production write path** (the
role is read-only on the production stores by policy) and **no new read
surface** (the same slice the already-trusted read-only role can read in
full). What it does *not* dilute: the production corpus keeps exactly one
writer, and that writer is still reachable only from `main`. One control
changes weight rather than shape: the agent-env scrub (every `AWS_*` name and
every credential-shaped name stripped from the agent subprocess) was a read-
confidentiality control while staging's OIDC bought read alone; a
staging-bound job that holds `id-token: write` *and* runs an agent over
untrusted docket text (the engine-smoke legs, whose text is the Court's docket
or, on a trial rehearsal, a district docket's party-authored filings) could otherwise mint the
write role's credentials, so the scrub is now load-bearing for the staging
pair's write integrity too.

The scrub reaches only agents the **runner seam** spawns, and the workflow has
agent legs that go around it: `engine-actions-smoke` drives each engine through
its own invocation surface (two actions and a direct CLI call), so those agent
processes inherit the job environment — the OIDC request token among it — in a
job that holds `id-token: write` and can bind `staging`. What stands in the
scrub's place there is the **input**, and only the input: those legs hand the
model a fixed one-word probe and nothing else — no docket text, no corpus, no
snapshot, no retrieved document (the case resolver is deliberately not run for
them). That is the invariant, and it is the one anyone giving those legs a real
prompt would break: a probe that reads untrusted text would need the scrub the
runner seam provides, which its invocation path cannot give it. Against `prod`
the property is not new — the production claude and codex cells have exactly
the same shape against a read-only role — but against `staging` it is what
keeps an agent leg away from the only write-capable role outside production.

The **repro family** is the one class of leg that deliberately does not hold
that invariant, and it is bounded by a different one. A repro leg reproduces a
diagnosed engine defect, so it must hand the model a *real* record — provisioned
snapshot, filed-document text, blinded candidates — through the cells' own
invocation surface, which is exactly the combination the paragraph above rules
out for a probe. What makes that acceptable is not a weaker rule but an
identity: such a leg **is** a production cell, run against a record the
production fleet has already run, in a job whose grants are the cell job's.
Nothing about its reach is new: it mints no App installation token, and
everything agent-facing is unchanged — the pre-agent tripwire the cells carry (`AWS_*` absent from the agent
step's environment) rides here too, so the write-capable staging role stays as
far from this agent as it does from a production one. The line to hold is that
a repro leg may present a real record and nothing else may: a leg that wanted a
real record *and* a probe's exemption from the cell posture would be neither.

The **tool probe** (`engine-tool-smoke`) is bounded a third way, by where it
runs. It shares the boot probe's invocation blocks and so its inherited
environment, and it reads what a web search and a CourtListener search return,
which is text nobody here wrote: the fixed-input invariant cannot hold for it.
The claude and gemini blocks give the agent no separation from the job's
environment (the codex block runs a separate account), so no step-level strip
would be a boundary. The leg therefore refuses, as the job's first step and
before any engine is installed or any key read, every environment but `prod`,
on the expression the job itself binds. Under `prod` its shape is a production
cell's: an agent with the cells' tools reading retrieved text, one OIDC
exchange from the read-only role and from the model providers' federated
sign-ins, as a cell's agent is, behind the cells' own pre-agent `AWS_*`
tripwire. What it adds to a cell's reach is the off-ledger spend record its
job writes afterwards, bounded as every such record is. Under `staging` it does
not run, so the write-capable role is never in reach of an agent reading
retrieved text. What that costs is stated rather than hidden: the tool probe
cannot run against a promotion candidate, only against `main` once the
candidate has landed.

What corrupting it *costs* is a coupling worth stating rather than
discovering. With the `staging` environment pointed at the seeded pair (the
runbook's step 5, done), **the coupling is
immediate and not
hypothetical**: the staging integration runs are the promotion gate's freshness
evidence, so a staging corpus that is corrupt, empty, or subtly wrong makes
those runs fail or — worse — pass against the wrong content, and promotions
stall or proceed on evidence that did not test what it claims. That is a
denial-of-promotion and an evidence-integrity problem, not a nuisance, and it
arrives with the next change in this area rather than at some distant
contingency.

The corruption cost has a standing mitigation that keeps the evidence
honest: **re-seed before an evidence-bearing run**. The refresh lane rebuilds
the slice from production in one dispatch, so a promotion that leans on
staging results starts from a fixture the maintainer just reset — a poisoned
slice persists across runs in a way a lying workflow does not, and the
re-seed is what clears it.

The read-only role's trust names `staging`'s `sub` (the staging integration runs
assume it, so this is observed, not assumed); the **production** write role's
trust never names `staging` at all.
Restoring a lane for arbitrary branches, if one is ever wanted, means a
**separate** environment — its own keys, its own trust statement, and a required
reviewer, since arbitrary code is exactly what a human should see — not widening
this one. `corpus-check` is that shape for the one such lane that exists:
PR-head code, read-only role, a required reviewer, bound from `main` only. It needs no workflow change: `auto` resolution binds an environment
named after the dispatching branch, so provisioning the environment is itself
what opens its branch's lane — the environment's existence and contents, not
the workflow's choice list, are the control surface. The explicit
`deploy-environment` choices stay a closed vocabulary; the run title renders
the *resolved* environment (under `auto`, a branch name), and the promotion
gate's freshness match does not lean on that title being free of
dispatcher-chosen text — it pins the run's head branch to `staging` and
anchors its matches, and a ref name cannot carry the title's ` @ ` shape.

**The invariant behind the wiring order:** the environment must never be
reachable from an arbitrary branch while the read-only role's trust names it.
The trust is the standing fact, so the deployment-branch restriction is the
piece that must be in place first, and any future loosening of that branch
policy is a change to the trust statement too — not to the branch policy alone.
An environment reachable from any branch, with no gate above it, hands the
read-only role to whatever an agent last pushed.

The workflow's collect scenario binds no environment at all: its job holds no
secret and no role — the collect-run composite under test is handed a
placeholder in place of the App token, a `gh` shim stubs its PR surface, and
a git URL rewrite keyed on that placeholder diverts its branch push to a
runner-local scratch remote — so it dispatches from any branch, and there is
nothing for such a dispatch to reach. Its only
real credential is the ambient read-only token that lists and fetches the
run's own synthetic cell artifacts.

The workflow's three engine scenarios additionally — beyond the role
variables — hold one engine's credential: the Gemini API key, chosen
by expression ternary (or, on the engine-actions-smoke legs, by the step
conditions the legs are partitioned on) so the key never enters another
engine's job, or, on a Claude or a Codex leg, the federated sign-in and no
secret (*Codex cells sign in by workload identity federation* below). One further job signs in to Claude outside that
partition: the `qp-labeler-smoke` job, federated under its own resolved
Claude-only environment, and it is the one agent leg here that runs
outside the runner-seam scrub — on the labeling lane's own terms, which are
stricter than a cell's: no role, an `id-token` that reaches only the
Claude-only environment's subject, the subprocess env scrub
re-enabled in the action's settings — which hardens the permission mode to
`default`, leaving the agent a whole-tool Write/Edit grant with the shell,
delegation and web tools denied by name, where a cell runs `bypassPermissions`
— and a synthetic five-row extract as its entire input. The one file it
publishes, the labels the smoke produced, is gated on a containment check
for the shapes of the tokens the labeler held (its exchanged access token and
the OIDC token it was exchanged from), run with the image's own `grep` off a
PATH pinned to root-owned directories and failing closed on an unreadable
file; the paid lane's fresh-checkout scanner is deliberately not replicated
here, since building it is how that lane avoids running the agent's own
workspace Python. Those tokens are the credential worth a check there: the
job's own `github.token` is capped at `contents: read` and dies with the job.
A `gate` dispatch fans one engine-smoke and one engine-actions-smoke leg per
engine, so a single run reads the Gemini key and mints the Claude legs' and
the Codex legs' federated sign-ins — each confined to its own job — and spends three
cells plus three boot probes; `offline-gate`, the same suite without either
family, reads no engine key and spends nothing. An `all` dispatch reads no
further key — the labeler smoke federates under its Claude-only environment
and the repro leg holds the federated Codex sign-in, each confined to its
own job — and it
spends the repro's evaluate cell and the labeler's cents on top;
`all-offline` reads no engine key. The keys live on
the `prod`
environment and, as **separate per-environment secrets**, on `staging` — a
smoke dispatched at the staging head spends against staging's own keys
(independently revocable, isolated from tournament spend), so a promotion's
freshness runs cannot touch the tournament's budget. The staging keys have
two consumers beyond these scenario legs: the labeler smoke above, and a
`run-analytics` staging rehearsal
whose mode runs an agent (the qp-topic labeler) — each reads the same
per-environment engine secret and spends against it on the same terms. Spend is gated the same way
the read-only role is: by who may dispatch, and from which branch. A dispatch
naming an environment without the keys gets an
empty key and fails closed right alongside the role variables, independent of
step ordering.

The **scheduled canary** is the one exception to "by who may dispatch": it runs
unattended. It is also the one engine spend that lands on `prod`'s keys without
a human act, because a schedule runs from the default branch and the branch
resolution then binds `prod`. That is bounded rather than open-ended — three
boot probes a day — and it is
bounded by construction rather than by trust: the canary's legs come from the
same suite literal the promotion gate requires, it can start no other scenario,
and a schedule reaches no branch but `main`, so changing what it spends is a
promotion, reviewed like any other. A codex smoke reads one secret more — the CourtListener token,
which reaches only the MCP sidecar composite's launch step env, exactly as a
live cell's does, so the agent step and the generated client config carry a
localhost URL and no token. (For codex that generated file is the whole
`$CODEX_HOME/config.toml`, so it carries the cell's permission profile —
workspace filesystem plus network for spawned commands — beside the sidecar
URL; codex reads no other trusted configuration layer, and the file still holds
no credential.) Every engine-actions-smoke and engine-tool-smoke leg reads that same one,
for the same reason and by the same route: each drives the cell's invocation
block, which names the client config the composite's sidecar serves — and so
does each repro-family leg, which drives that same block against a real
record. Two further notes on the engine-actions-smoke legs.
They hand `claude-code-action` the job's own
token, as the cells do — the job's permissions cap it
at `contents: read`, and omitting it entirely is worse, since the action then
falls back to an OIDC exchange that mints an installation token defaulting to
write. And their codex leg runs the cells' `unprivileged-user` safety strategy
(as does the application-repro leg), so its
userns prerequisite is the live cells' prerequisite exactly, not the runner
seam's relaxation described below. That strategy is the cells' second reason to
dispatch the leg around a codex-action bump: on Linux with a prompt supplied —
the cells' shape — the action runs codex as a separate unprivileged account
(`codexcell`, provisioned by the shared setup step) rather than dropping the
runner user's own sudo, so the runner account keeps its privileges intact and
the mid-job account mutation that wedges the runner cannot occur. That account
holds no sudo and no supplementary groups, cannot read the runner user's
process environment, and cannot write any runner-owned path; a sudoers
`env_keep` pass carries only the non-secret corpus and `uv` variables across
the `sudo -u` hop, and the model credential stays behind the localhost proxy.
Host-dependent all the same (a provisioned account with a writable home and the
CODEX_HOME the action derives from it, the userns sysctl, passwordless sudo to
stand the account up), which is exactly the class only an executed leg can
report. The agent in these legs sees no docket text at all: its prompt
is a fixed one-word probe. The codex-smoke leg exists to exercise the MCP
wiring itself:
it is the one engine whose transcript shapes no committed retrieval log has
ever exhibited, and the leg distills its rollout to item types and key names
(never a value) as an uploaded artifact — written to the runner temp dir
rather than the workspace the cell could write, so the published file is the
tested command's own output. The claim that survives scrutiny is the one about
values; a key name is emitted verbatim where it is identifier-shaped, so an
object keyed by retrieved data can export a fragment of up to 64 characters
(`docs/cli.md` states the bound). **Which of two artifacts a dispatch
yields depends on the environment it binds**, and a reader must know which
they hold: the token is a `prod` secret, and an environment that carries no
copy of its own — `staging` included, unless one has been added there
alongside its engine keys — launches the sidecar **token-free**, exactly as
the `mcp-sidecar` scenario does on purpose. That is a degradation, not a
failure: warn-only health, the handshake and the tool listing still succeed,
and tool *calls* error. Both artifacts answer the question the leg is for —
what an invocation looks like in the transcript, which under code mode is not
an MCP item at all but a call inside the freeform call's own source, so the
shape the retrieval parser keys on is the one a real rollout confirms — but
only the token-bearing one also shows what a settled call looks like. A codex smoke additionally loosens
the runner kernel's
AppArmor userns restriction (codex-action's own prerequisite for the live
cells, which run codex as a separate account rather than dropping the runner's
sudo) — accepted for the same reason as in the back-test residual below:
same-user co-residency is already conceded as a non-boundary, the userns knob
is a runner-wide relaxation on a throwaway runner, and this job holds only the
read-only role, one engine credential (the Gemini key, the Claude leg's
federated sign-in, or the Codex leg's federated sign-in), and the read-only CourtListener token. Within
a run, the engine credential rides the single cascade step's env,
alongside the corpus sidecar's step-scoped read-only AWS credentials for the
cascade's own provisioning reads; the spawned agent sees neither, because the
runner seam's scrubbed base environment strips every AWS variable and every
credential-shaped name except the engine's own auth — the same posture as a
back-test replay cell.

### Claude cells sign in by workload identity federation

The Claude cells (`run-predict`'s and `run-evaluate`'s claude-code-action
step), `integration-test`'s engine-actions-smoke and engine-tool-smoke Claude
legs, which invoke the cells' action the way they do, and the Claude cells the repository drives
through the bare CLI (the back-test's replays and the engine-smoke cascade,
below) sign in to the Claude API by Anthropic
workload identity federation, and by nothing else: no workflow names an
Anthropic key. The action fetches the job's GitHub OIDC
token (audience `https://api.anthropic.com`), writes it to a file under the
runner's temp directory, rewrites it every four minutes, and points the pinned
Claude Code CLI at it; the CLI exchanges it for a short-lived Anthropic access
token and exchanges again before that token expires. The step and the CLI are
handed no static key. The one exchanged credential is cached in the same temp
directory and shared by the action's own `claude` processes, since each OIDC
token is accepted once.

Four environment **variables** carry the federation: the rule, the
organization, the service account and the workspace. They are identifiers,
not credentials, and they are set on an environment, never at repository or
organization level, where a rule would reach every environment at once. An
environment that names no rule or no organization leaves its Claude steps
with no credential, so they fail: there is no fallback sign-in.
Federation changes how a cell obtains its credential and nothing in the
request: the endpoint, model, prompt, settings, engine pin and process digest
are the same, and usage meters to the rule's workspace.

**Console setup** (an organization admin, Claude Console → *Settings →
Workload identity*; the *Connect workload → GitHub Actions* wizard creates all
three):

1. An **issuer** for `https://token.actions.githubusercontent.com`, JWKS by
   discovery. One issuer serves every rule below and the state-ags scan.
2. A **service account** per environment, a member of the workspace that
   environment's inference bills to (every service account is already a
   member of the Default Workspace).
3. A **federation rule** per environment, targeting that service account and
   that workspace, with scope `workspace:developer` (the access a workspace
   API key has) and a token lifetime of 600 seconds. Its match:
   - subject exactly `repo:ModelMirrorAI/fedcourtsai:environment:<env>`;
   - audience `https://api.anthropic.com`;
   - claim `repository_id` equal to `1279067239`, so a renamed or recreated
     repository does not inherit the rule;
   - a condition admitting only the workflows that run a federated step:
     `run-predict.yml`, `run-evaluate.yml`, `run-backtest.yml` and
     `integration-test.yml` for `prod`, and `integration-test.yml` for
     `staging` (on `workflow_ref`, each
     `ModelMirrorAI/fedcourtsai/.github/workflows/<file>@` prefix). The
     condition is optional; without it, any workflow binding the environment
     with `id-token: write` can mint a token.

The rule's subject is the environment, and each environment admits only its
own branches (`staging` also the promotion train's `promote/*` candidates), so
a PR-branch job can match neither rule. A denied exchange answers
`401 Authentication failed` with no reason; the reason is in the Console's
authentication history.

**What it changes, and what it does not.** The agent's shell can read the
OIDC token file and the cached access token; what it can carry away from
those is a token that expires within minutes. No job names an Anthropic key,
so none reaches a runner. The job's OIDC request pair, the residual SECURITY.md states for every cell job, also
reaches this rule: any job of the admitted workflows that binds the
environment and holds `id-token: write` (the plan jobs and every
`integration-test` scenario leg among them, whatever its engine) can mint a
token, which is Claude API spend on the workspace behind its spend limit, and
whatever else the workspace holds, which for these workspaces is nothing (the
pipeline stores no files or batches there).

**The Claude-only environments.** The labeler (`run-analytics`'
`qp-topic-label`, and `integration-test`'s `qp-labeler-smoke`), the
case-summary `generate` job and the contest reconciliation (`run-analytics`'
`contest-reconcile`) call Claude with no cloud credential by design: a
job that could read the corpus and call the model could send the corpus
anywhere the model's output reaches. Under `prod` or `staging`, the
`id-token: write` their exchange needs would let the agent, or anything in the
model call's path, mint the web identity the corpus roles trust. So they bind
`claude-prod` (branch policy `main`) or `claude-staging` (`staging`, and
`promote/*` for the labeler smoke, whose resolution maps a promotion candidate
to staging) instead, the `claude-` counterpart of the same branch
resolution. Those environments hold the four federation variables, a rule of
their own (subject `repo:ModelMirrorAI/fedcourtsai:environment:claude-<env>`,
the same service account and workspace as the environment they shadow, and a
condition admitting `run-analytics.yml`, `summarize.yml` and
`integration-test.yml`), and no secret. No AWS role's trust names a `claude-*`
subject, so a token those jobs mint reaches no corpus. Each job's first
privileged step is preceded by the `claude-federation` composite's
`assert-claude-only` mode, which mints a token for a probe audience and fails
the job unless its `environment` claim is a `claude-` one: an edit that binds
one of these jobs back to `prod` while it keeps `id-token: write` stops before
the agent runs or the first model call is made. `tests/test_workflow_auth_gate.py` pins which jobs bind them,
that they name no secret, and that the tripwire comes first.
The promotion gate's `contexts` stage checks both environments whenever it
runs (`fedcourts assert-claude-only-environment`): each exists, its branch
policy admits its own branches alone (`main` for `claude-prod`; `staging` and
at most `promote/*` for `claude-staging`), it holds no secret, it holds the
rule and organization identifiers and no variable but the four federation
identifiers, and no repository or organization secret shares the Anthropic
key's name. The Console rules are outside its
read and the maintainer's to keep.
The summaries and the contest reconciliation call the Messages API directly, so their exchange is the
harness's own (`fedcourtsai.claude_auth`): a fresh OIDC token per exchange, an
access token replaced three minutes before it expires, and each response
scanned for every access token the run held. The scans over what these jobs
write look for the exchanged tokens' shapes, since there is no key to look
for.

**The bare-CLI callers.** `run-backtest`'s cert and merits replays and
`integration-test`'s engine-smoke cascade run `claude` through the runner seam
(`pipeline/runner.py`), not the action, so the `claude-federation` composite
does the action's part: it fetches the OIDC token into a file under the
runner's temp directory, writes the one-line profile that turns on the CLI's
on-disk credential cache, and rewrites the token every four minutes from a
background loop (retrying a failed refresh after 20 seconds) that its stop mode
ends, removing the token and the profile directory, where the CLI keeps its
cached access token once a profile directory is named. The cache is what lets consecutive `claude` processes
share one exchanged access token rather than spend one OIDC token twice, and
it is safe only while they run one at a time: a back-test runs one lane per
engine and each lane's cells in sequence, and the cascade runs one cell. The
composite's start mode refuses to run without the rule and organization
identifiers, so a Claude cell never starts without a credential, and the
engine step is handed the federated sign-in and no key. The runner seam passes the federation variables to the Claude agent
alone, as it does each engine's key, and drops an empty key rather than hand
the CLI a credential it would try first. Both jobs already hold `id-token:
write` for the read-only AWS role; the token minted here names the Claude API
as its audience, which that role does not accept. The residual, stated: the
back-test runs the Codex and Gemini lanes in the same job, as the same user,
so a cell of another engine that looks for the token file or the cache can
read them; what it carries away expires within minutes.

### Codex cells sign in by workload identity federation

The codex-action steps (`run-predict`'s and `run-evaluate`'s Codex cells, and
`integration-test`'s engine-actions-smoke and engine-tool-smoke Codex legs and application-repro leg,
which invoke the action the way the cells do) and the Codex cells the
repository drives through the bare CLI (the back-test's replays and the
engine-smoke cascade, below) sign in to the OpenAI API by
workload identity federation, from the bound environment's three
OpenAI federation **variables**: the workload identity provider, the service
account and the audience. They are identifiers, not credentials, set on an
environment and never at repository or organization level. No workflow reads
an OpenAI key, so an environment that does not hold all three fails its
Codex steps at the sign-in.

codex-action never hands the CLI a credential: it starts a localhost proxy
that adds the credential to each Responses API request. The sign-in is the
action's own (`github-oidc`, with the three variables as its
`oidc-audience`, `identity-provider-id` and `service-account-id` inputs): the
action starts the proxy of the pinned Codex release
(`codex-responses-api-proxy --github-oidc`), and the proxy does the sign-in.
It requests the job's GitHub OIDC token under the provider's audience,
exchanges it at OpenAI's token endpoint for an access token for the mapped
service account, and exchanges again whenever that token is due. An
exchanged token never outlives the GitHub token behind it, which is minutes,
so the proxy's own renewal is what carries a cell that runs for most of an
hour. No step passes the action a key or an endpoint, and the action refuses
either beside `github-oidc`. A proxy that does not start fails the engine
step: there is no key for it to fall back to. The proxy reports a refused
exchange as a status code alone; the claims a provider and a mapping match
on are the ones the setup below names, and OpenAI's own reason comes from
making the documented exchange by hand with a token minted for that
audience.

Federation changes how the proxy obtains its credential and nothing in the
request: the endpoint, model, prompt, config, engine pin and process digest
are the same, and usage meters to the project of the mapped service account,
which is that environment's own OpenAI project.

**Console setup** (an organization owner, OpenAI Platform → *Organization
settings → Security → Workload Identity Provider*):

1. One **provider** for GitHub Actions: issuer
   `https://token.actions.githubusercontent.com`, verification by OIDC
   discovery, and the audience `https://api.openai.com/v1`. The audience is
   what keeps a token minted for this exchange from being one an AWS role
   accepts, and the reverse.
2. A **service account mapping** for `prod` and one for `staging` on that
   provider, and for no other environment (`corpus-check`,
   `corpus-check-auto` and the `claude-` environments must match no mapping),
   each to a service account of its own in that environment's own OpenAI
   project (the provider admits one mapping for each service account). Every row
   of a mapping must match:
   - `repository_id` equal to `1279067239`, so a renamed or recreated
     repository does not inherit the mapping;
   - `environment` equal to `<env>`.
   The two claims name the repository and the environment whatever shape the
   token's subject takes. A `sub` row may be added beside them, and must then
   be the subject GitHub issues for this repository, which carries the owner's
   and the repository's ids:
   `repo:ModelMirrorAI@273827419/fedcourtsai@1279067239:environment:<env>`.
   A row that does not match refuses the exchange.
   A mapping row matches a value exactly or by one trailing wildcard, so it
   cannot name several workflow files; to admit only the workflows that run a
   Codex step, give the provider an attribute transformation that is true for
   them and match it as one more row.
3. Leave the mapping's permissions unset, or narrow them to model requests;
   a mapping cannot grant more than its service account has.

The mapping is held to the environment, and each environment admits only
its own branches (`staging` also the promotion train's `promote/*`
candidates), so a PR-branch job matches neither mapping.

**What it changes, and what it does not.** No OpenAI key reaches a Codex
step, and the proxy holds no credential that outlives the job. What the proxy
holds instead is the job's OIDC request credential, on stdin and out of its
environment, as codex-action passes a key: it runs as the runner user, and
the agent runs as the separate `codexcell` account, which can call the
proxy's port (model spend) and cannot read its memory. The action starts
the proxy with its shutdown endpoint, so a process that can call the port
can also stop the proxy: that ends the sign-in of the job it runs in, whose
later model calls then fail, and reaches nothing else. The action installs the proxy and the
CLI with npm at the exact version `engines/codex/` pins, not from the
lockfile beside that pin. The job's
OIDC request pair, the residual SECURITY.md states for every cell job, also
reaches this mapping: any job that binds the environment and holds
`id-token: write` (the plan jobs, the Claude and Gemini cells and every
`integration-test` scenario leg among them, whatever its engine) can mint a
token for the mapped service account, which is OpenAI API spend on its
project behind the project's spend limit, and whatever else the mapping's
permissions leave that service account. The workflow row and narrowed
permissions of the setup above are what shrink that; without them the bound
is the environment and the spend limit. The proxy's command line names the
provider, the service account and the audience, which any account on the
runner can read: they are identifiers, and no credential is on it.

**The bare-CLI callers.** `run-backtest`'s replays and `integration-test`'s
engine-smoke cascade run `codex exec` through the runner seam
(`pipeline/runner.py`), not the action, so the action launches nothing for
them. They take the same sign-in by calling the action with no prompt, which
is its setup-only form: it starts the same proxy and stops there. The call
names a home of its own under the runner's temp directory, where the action
keeps the server-info file and the provider config it writes and which no
cell reads, and `safety-strategy: unsafe`, because a prompt-less call under
the default strategy drops the runner user's sudo for the rest of the job;
the strategy governs how the action would launch an agent, and here it
launches none. The call still runs the action's write-access check, on the
job's own token at `contents: read`, and sets the two user-namespace knobs
these jobs set for themselves. The next step reads the proxy's port from the
server-info file. The call comes ahead of the `engine-cli` install of the lockfile's
CLI, which then replaces the copy the action installed on the job's PATH, so
the cells run the hash-checked binary and only the proxy is the action's
install. The step that runs
the cells is given that port and no key, and the seam points each
`codex exec` at the port as a model provider of its own, by command-line
overrides that carry the provider table codex-action writes and no
credential; it runs no `codex login`, so no `auth.json` is written, and it
refuses a cell handed both a port and a key. The proxy's own renewal is what
carries a replay that runs for hours. A replay with no codex lane, or on
the stub, runs no sign-in, and the back-test's merits scan has no OpenAI key
to look for: an exchanged token a cell dug out is left to its shape and
entropy rules. The residual, stated: these cells
run as the runner user, which the proxy does too, so the separate-account
boundary of the codex-action cells is absent here, as it is for everything
else in those jobs (*same-user co-residency*, above). A cell that reads the
proxy's memory carries away the job's OIDC request credential, which every
step of a job that mints OIDC tokens holds, the cell's own parent process
among them, and which dies with the job. And any process on the runner can
call the proxy's port, the back-test's Claude and Gemini cells included:
that is OpenAI spend on the mapped service account, and the means to stop
the proxy, which fails that job's later Codex cells, and nothing else.

**What holds a key.** No workflow reads one, so no environment needs one. The runner seam
keeps its key path for a run outside the workflows, where a developer
supplies a key of their own (*Local iteration* in `docs/cli.md`).

### Run-time installs are refused in a cell

A predict or evaluate cell has the open network, so a package installed
mid-turn would be code no review saw, fetched from an index and run beside
the cell's outputs and the post-agent steps. Its tooling is fixed before the
engine starts instead (`fedcourts pdf-text` reads a PDF), and one prefix list,
`fedcourtsai.cell_policy.INSTALL_COMMAND_PREFIXES` (`pip install`, `uv pip`,
`uv add`, `npm install`, `npx`, `apt-get`, `sudo` and the rest), is refused in
each engine's own surface, written by `fedcourts cell-policy --engine <engine>`:

- **claude-code**: `permissions.deny` rules in the step's `settings`, which
  hold under `bypassPermissions`.
- **codex**: `forbidden` execpolicy prefix rules, copied root-owned into the
  codex account's `$CODEX_HOME/rules/` by the `codex-user-setup` action.
- **gemini**: a `deny` rule on `run_shell_command`, loaded through the
  settings' `policyPaths` at the user tier, which outranks the CLI's `--yolo`
  allow-all.

What each refuses is a command prefix the engine parses out of the command,
not an outcome: all three split `&&` and `;` chains, and gemini reads into
`bash -c`, but a script the agent writes and then runs, or an installer under
a name the list does not carry, is not seen. Where each lives differs too:
codex's rules are root-owned and the agent cannot edit them, while
claude-code's deny list and gemini's policy file sit in files the runner's own
user, the one the agent runs as, can rewrite. It closes the ordinary install
path and is not a sandbox. The back-test and local cells, launched by
`pipeline/runner.py`, do not carry it.

### The web search sidecar holds the search provider's key

The SCOTUS predictors and judges carry a second MCP server, the pipeline's own web search
(`fedcourtsai.web_search`, manifest id `websearch`, one tool); the AI-watchlist
actors and the back-test's cells carry none. Its server library is a locked
dependency group of this repository (`sidecar` in `pyproject.toml`, hashed in
`uv.lock`), so the process that holds the key runs reviewed, pinned code and
resolves nothing at launch. It runs as a
localhost sidecar on port 8379, launched by the same composite as the
CourtListener one, and it is held to the same rule as that token: the search
provider's key is an environment secret that reaches the composite's launch
step and nothing else, the background `fedcourts mcp-serve` process inherits
it, and the client configs name a localhost URL. No agent step, no config
step and no file in the workspace carries it, which
`tests/test_workflow_cell_invariants.py` holds for the workflows. The residual
is the CourtListener sidecar's own: on claude and gemini the agent's shell runs
as the user that owns the sidecar process, so nothing but the prompt contract
stands between that shell and the process's environment; the same shell could
stop the sidecar, whose pid file and log sit in the workspace, and bind its
port with a process of its own, which would change what the cell's own
searches return and nothing outside the cell. What a leaked key is
worth is searches billed to the provider account until the key is rotated,
with no ceiling: the account carries no hard limit, and the monthly warning
below does not see them, since it counts committed cells. It is not a model
key, a GitHub token or a corpus credential.

The collect jobs' secret scan knows this key by shape (`search-provider-key`
in `fedcourtsai.secretscan`, the provider's `tvly-` prefix), and the
retrieval capture redacts the same shape. The scan's literal-and-encoded
containment detector is not run for it: that detector fails a collect closed
when a named value is unset, and this key is optional in every environment.
So a base64 or otherwise encoded copy of the key in a cell's output is not
caught, where the CourtListener token's would be.

`prod` holds the key for the cells; `staging` holds its own copy for the
integration suite's `mcp-sidecar` leg, which sends one search and is the only
check of the provider a promotion gets before a production cell runs. Unset,
the tool answers every call with an error, the cell carries on with its other
tools, and that leg passes with a warning that it verified nothing.

What the sidecar adds to a cell's reach:

- **One outbound host.** The sidecar posts each query to the search provider's
  API and to nowhere else. It fetches no page: an agent that wants one uses
  the tools it already had.
- **Untrusted text, of a kind the cells already read.** A result is a title, an
  address, a publication date and a snippet capped at
  `web_search.WEB_SEARCH_SNIPPET_CHARS`, returned as tool output. The prompt
  contract's rule that retrieved text is data covers it, as it covers an
  engine's native search.
- **A spend bounded per cell, and watched per month.** One cell may make
  `web_search.WEB_SEARCH_MAX_CALLS` searches, counted in the sidecar process,
  which lives for one cell. Nothing bounds the fleet's month: the provider
  account carries no hard limit, by the maintainer's choice, and the daily
  ops run instead estimates the month's spend from the committed retrieval
  logs (`fedcourts web-search-spend`) and opens one `pipeline-health` issue
  for the month once the estimate passes
  `web_search_spend.MONTHLY_WARN_USD`. That step holds the job token it files
  the issue with and no other credential.
- **Queries leave the runner.** A query is whatever the agent typed, sent to a
  third party the pipeline did not send agent text to before: an egress
  channel in the sense the threat model uses, capped at
  `web_search.WEB_SEARCH_QUERY_CHARS` characters a query and the cell's search
  budget. Cells hold no credential to type, and the forecasts they could
  describe are of public dockets; a replay cell's record is public too.

No replay cell carries the tool: `run-predict` provisions forward cells and
the back-test's cells are given no MCP server. Where one does, its searches
are date-bounded by the sidecar from the cell's
`record/context.json`, read by the harness before the agent starts: the
provider is asked for pages published before the cell's cutoff, and a result
with no publication date, or one on or after the bound, is withheld. A replay
context with no cutoff serves no results at all, and a context that does not
read starts no sidecar. A judge's sidecar serves unbounded, since a judge is
handed the outcome it grades against and has no leakage clock, and so does
the integration suite's tool probe, which forecasts nothing and runs under
`prod` alone, and its `mcp-sidecar` leg, where no agent runs at all.

## The `website` environment

`post-public-update` creates the weekly public updates as **drafts** in
Buttondown, the service that runs the site's email list. Its `post`,
`post-forecasts`, `post-ai-cases` and `post-weekly` jobs alone bind `website`, which holds one secret, the
Buttondown API key. No other job in the repository names that environment, so
neither an agent cell nor any job that binds `prod`, `staging` or `review` can
read the key. Each job reads only committed files under `data/`, with a
read-only token.

Configure it with:

- **deployment branches**: a custom policy of exactly `main`. That policy is
  the control: it is what keeps the key from a workflow a write holder runs
  from their own branch, so long as the key lives nowhere else: a workflow's
  secret falls back to a repository or organization secret of the same name,
  which no branch policy guards. The promotion gate's maintainer-run,
  admin-read `contexts` stage checks it whenever it runs, whether or not a
workflow references it yet, together with the
  contents below (`fedcourts assert-website-environment`): exactly `main`,
  exactly the one secret and the four variables, nothing else (anything added
  here is handed to all four jobs), and no repository or organization secret
  of the key's name. Required reviewers are not checked, since the draft is
  the hold. The job's first step also refuses any ref but `main`. That
  step is a backstop for an unedited copy of the workflow on another ref, such
  as `staging`; a branch that edits the workflow can delete it.
- **one secret**: the Buttondown API key, with the permissions below.
- **four variables**: the Buttondown ids of the tags the drafts are addressed
  to, `WEEKLY_SCOTUS_TAG_ID` for the weekly Court update,
  `SCOTUS_PREDICTIONS_TAG_ID` for the weekly forecasts update and
  `AI_CASES_TAG_ID` for the AI-cases update, and `COMBINED_WEEKLY_EMAIL`, the
  switch between those three drafts and one combined draft: `true` has the
  `post-weekly` job draft a single email whose sections show by the reader's
  tags, `choices` has it draft that email narrowed to each reader's stored
  choices, and any other value keeps the three. Each job reads the switch for
  itself, so one run drafts one shape; the three drafts and the single one
  carry different subjects, so change it between weeks and start a fresh
  dispatch after a change, since a re-run of failed jobs re-reads it in those
  jobs alone. The two single shapes share a subject, so a week drafted in one
  is found by the other, never drafted twice: a draft still unsent fails the
  audience check, and one already sent is reported as present.
  Before the first `true`, send a preview of a combined draft from Buttondown
  to a test subscriber carrying one tag and confirm it shows that tag's
  section alone: the audience is chosen by tag id and each section by tag
  name, and nothing in the repository can check that an id and a name are the
  same tag, so a renamed tag or two swapped ids would address a reader whose
  section is hidden. They are not secrets; they live
  here so the jobs that use them are the only ones that read them.
- **no required reviewers**: the draft is the hold, since nothing is sent
  until the maintainer presses send in Buttondown.

The key's Buttondown permission is **emails: write**, and **none** on every
other category. Emails write is what creating a draft needs. Each draft's
audience is written into the draft as a filter, over tag ids from variables
and, for the email narrowed by choice, the names of stored choices, so the key
never lists tags or reads subscribers. Buttondown has no draft-only level, so emails write could also
send, schedule or edit an email. The guard is the code:
`fedcourtsai.buttondown` writes exactly one request, a create with the status
fixed to `draft`, and refuses an empty tag id, so no draft can default to the
whole list. It then checks that the draft Buttondown returns names that tag in
its filters, and fails the run if not, so a filter Buttondown dropped surfaces
before anyone presses send. Subscribers are never read.

The combined draft holds to the same guard for a set of tags: an empty set or
an empty id in it is refused, and the filter Buttondown returns must be
exactly those tags joined by "or", with no other rule, and the draft must
echo its archive setting as off. Its body is a template
Buttondown evaluates for each recipient, conditioned on the recipient's tags
alone, so the pipeline still writes one draft and reads no subscriber.
`fedcourtsai.weekly_email` is the only writer of that body's template syntax:
it neutralizes every template delimiter in the rendered sections, and refuses
a body that holds anything but its own closed conditions, since Buttondown
accepts a malformed template at create time and can deliver one as literal
text.

The email narrowed by choice (`choices` on the switch) is one draft under the
same guard, addressed by a filter tree rather than a set of tags.
`fedcourtsai.weekly_choices` writes each case as a block inside a flat
condition on four things Buttondown holds for the recipient: three
single-valued metadata fields, `cert_level`, `interim_level` and
`merits_level`, each `everything`, `biggest` or `none`; one multi-valued
metadata field, `topics`, holding any of the fifteen topic slugs of the labels
vocabulary; and the forecasts and AI-cases tags. Those names and values are
the option ids the subscribe form inputs must carry, exactly: a stored level
that is none of the three shows nothing of its type. A level with nothing
stored reads as `biggest`, and no topic stored means no narrowing by topic.
The unset reading holds for every subscriber whatever tags they carry, so
under `choices` a subscriber with no stored levels is addressed in any week a
biggest case had news, one who ticked only the AI-cases tag included: store
every subscriber's levels before the first `choices`. The module neutralizes
every template delimiter in its rendered blocks, as the combined email does.
The pipeline never reads a subscriber's choices: it writes the conditions, and
Buttondown evaluates them. The draft's audience is built from the same
conditions, one "and" group of rules per alternative joined by "or", so a
reader shown no block is sent nothing. A tree with a group or rule that tests
nothing is refused, the tree Buttondown returns must be that tree rule for
rule, and a block no reviewed persona is shown stops the post. The module
writes only conditions it can read back: no block inside another, and no
template syntax but its own six tests joined by "and" and "or".

Before the first `choices`, three things this repository cannot check need a
preview sent from Buttondown to test subscribers by id, since no other route
renders for a recipient: that the template engine reads this form of
condition as written ("and" before "or", an unset field as nothing); that a
value chosen on the preferences page reaches the template under these field
names, with a multi-select's choices matched whichever way Buttondown stores
them; and that the audience filter's rules on an unset field and on a
multi-valued field select the readers the template shows a block to. A
mismatch in the last can only withhold an email from a reader who would have
seen a block or deliver one with nothing in it, and the preview is what tells
which. Two more are worth reading off the same preview: that a subscriber
with no tag at all still has an empty tag list for the template to test, and
that Buttondown accepts and returns a filter tree of the size a busy week
builds, some dozens of groups.

Rotate the key in Buttondown and replace the secret; nothing else holds it. A
leaked key reaches the list's emails and tag names, not its subscribers.

## S3 / the private stores

Three IAM roles, assumed via GitHub OIDC (no static keys), cover both private
S3 stores — the corpus remote (the index blob under its content-addressed
`index/sha256/<digest>` keys) and the per-case content store — plus the staging
pair the third one writes:

- **Read-write role** (`AWS_ROLE_TO_ASSUME`, used by `run-pull`, `run-seed`,
  `run-repair`'s corpus and decision-record jobs on an apply,
  and `run-repair`'s application back-fill, opinion-record and document
  (`documents`, the OCR recovery's, the re-cut's and the document back-fill's) writer jobs,
  which run on an apply only) —
  **append-only**: it grants *enumerated object actions* — get, put, list,
  and the two version reads (list versions, get a version) —
  never `s3:*`, with an explicit `Deny` on every delete and on the two
  bucket-configuration changes that are delete-equivalent, **versioning** and
  **lifecycle configuration**. The lifecycle Deny is not redundant with the
  delete one: a lifecycle expiration is executed by S3 under its own principal,
  so a role able to install a rule could expire a whole prefix while every
  `DeleteObject` call it made was still refused. Both bucket-configuration
  knobs are the account owner's alone. The
  content-addressed `fedcourts corpus-push` only ever adds objects (an
  existing digest key is left untouched), no run garbage-collects the remote,
  and the content store's write-once objects and versioned
  manifests never need a delete; this means no run can wipe corpus data.
- **Read-only role** (`AWS_ROLE_TO_ASSUME_READONLY`, used by every corpus
  *consumer* job — read and list only, so a compromised consumer runner
  cannot write or poison the corpus). Consumers reach it through two
  composites: `corpus-sidecar` for the predict/evaluate **cell** jobs (credentials stay step-scoped: the background `corpus-serve`
  process and the deterministic provisioning steps hold them, the agent steps
  never do — see below), and `corpus-readonly` for the full-pull consumers —
  the predict/evaluate **plan** jobs, whose backlog derivation scans every open
  event, and the scan-heavy `run-analytics` / the metrics refresh and
  `run-backtest`, and `run-repair`'s `handoff-projection` job, which pulls the
  index for the vote, application back-fill, opinion-record, OCR recovery,
  re-cut and document back-fill passes and writes only the small public
  projection their parse needs, and `run-repair`'s `documents-dry-run` job, which pulls the index for
  the re-cut's dry run and reads the stored filings it judges the plan against,
  writing nothing, and
  `run-repair`'s decision-record job, whose read-only pull feeds the dry run,
  which writes nothing, and on an apply the blob the write builds on, and
  `run-repair`'s corpus job on a dry run, which assumes it directly for the
  pull and the pass's reads and pushes nothing, and
  `corpus-check`'s `run` job, whose pull serves the approved check of one PR
  head, and its `run-auto` job, whose pull serves an allowlisted query run at
  `main`'s own commit. Two operational facts ride this role. Its IAM **maximum
  session duration** must allow the sessions its callers request —
  `run-backtest`'s replay job asks for 21600 s (6 h), `run-analytics`'
  text-coverage job for 8100 s — because a
  re-provisioned role at the AWS default hour fails both at their first
  credentialed step. (`run-backtest` calls the composite twice: its cadence
  `plan` job pulls the index at the composite's default hour and reads it
  locally, which is all a plan needs.) And that replay job is the one
  `corpus-readonly` caller
  that also runs agents in the same job, so its job-wide credential export is
  the accepted exception to the agents-hold-nothing pattern; the step comment
  there states what the long session buys and costs.
- **Staging read-write role** (`AWS_ROLE_TO_ASSUME_STAGING_RW`, used by
  `staging-corpus-refresh` alone) — **read + list on the production stores**
  (the slice's source, the same access the read-only role grants) and
  **read + write on the staging corpus pair alone**. It is the only
  write-capable role outside `corpus-write`, and it can write nothing production owns,
  so the production stores keep exactly one writer. Its trust names the
  `staging` environment and nothing else — the same environment the
  integration scenarios bind, deliberately (see the runbook's provenance
  note). Provisioning it — and the
  variable above, which step 4 of *The staging corpus* below sets and the
  workflow reads — is a maintainer task; see that runbook.

Access mirrors each workflow's role in the pipeline:

| Workflow                                  | Role / access | Why                              |
|-------------------------------------------|---------------|----------------------------------|
| `run-pull` (pull + live + enrich jobs), `run-seed`, `run-repair` (corpus and decision-record jobs on an apply; application back-fill and opinion-record writers) | read-write | corpus writers (`corpus-push` + content-store mirror); each of these jobs binds `corpus-write`, the one environment the role's trust names. The live job fetches and parses upstream PDFs under this role from two hosts: supremecourt.gov (filings, argument transcripts, and the order documents whose docket numbers order the cycle's polls and write nothing), and the Office of the Solicitor General's section of www.justice.gov (`enrich-sg-briefs`, no token, the client held to that section, redirects included) |
| `run-predict`, `run-evaluate` — plan jobs  | read-only     | each derives its own backlog — a scan over every open (resolved) event, so it pulls the index rather than reading it in place |
| `run-backtest`                            | read-only     | replay: full index `corpus-pull` + redacted snapshots from the content store |
| `run-repair` — `handoff-projection` job | read-only | the credential split's first job, for the vote, application back-fill, opinion-record, OCR recovery, re-cut and document back-fill passes: a full index `corpus-pull`, then the pass's public projection (docket numbers, stored serials, recorded listing keys; for the OCR recovery and the re-cut the class walk through the content store and a worklist of case ids, kinds, Court URLs and page counts, the OCR recovery's also carrying each stored row's character count; for the document back-fill the dedupe applied to the runner's copy alone, then the class walk and a worklist of case ids, missing kinds, upstream addresses, Terms and the Court URLs of each case's stored documents) as a one-day artifact; it fetches nothing from the Court |
| `run-repair` — `documents-dry-run` job | read-only | the re-cut's dry run only: a full index `corpus-pull`, the plan and worklist downloaded by artifact id, and the class walk through the content store that judges each re-cut against the stored text; no lock, no App token, the remote-writes switch off, no push |
| `run-repair` — `handoff-lend` job | none | the document back-fill's link-source step: no `id-token: write`, no role, no corpus, no App token; binds the environment for the CourtListener token and the account's rate ceilings alone, which reach one step. That step fetches docket JSON from supremecourt.gov and entry JSON from CourtListener and writes the link book (entry dates and texts, document labels, Court addresses), a one-day artifact the parse downloads by id; it fetches no filing and parses no PDF. On a document back-fill worklist naming no link source it reads the worklist and stops, with no token step and no upstream request; on every other split pass every step is skipped, so those dispatches gain one `prod` deployment record and nothing else |
| `run-repair` — `handoff-parse` job | none | every fetch of a filing from supremecourt.gov and every parse of what it served (the lend job reads docket JSON there too, and no filing): no environment, no `id-token: write`, no secret, and a step asserts the AWS and OIDC variables are absent first; its only output is the dry-run ledger and, on an apply, the plan artifact — for the re-cut, the plan artifact in both modes, its dry-run ledger read by `documents-dry-run`; for the document back-fill, the whole dry-run ledger, with nothing handed on |
| `run-repair` — votes writer | none | on an apply only: re-validates the plan against the ledger and stamps `outcome.json`; no corpus, no role, no `id-token` — the data App token pushes the commit |
| `run-seed` — `order-votes-projection`, `order-votes-parse`, `order-votes` jobs | read-only, none, none | the order-list vote sweep: the same three-job split as run-repair's `order-votes` pass on the daily window — a projection job with the read-only role (a full index `corpus-pull`, then each population case's docket number), a parse job holding no credential (no environment, no `id-token`, no secret, and the same AWS/OIDC guard), and a writer holding only the data App token, minted after the planned stamps are applied |
| `run-seed` — `opinion-record-projection`, `opinion-record-parse`, `opinion-record` jobs | read-only, none, read-write | the opinion-record sweep: the same three-job split as run-repair's `opinion-record` pass on the daily window, over the current and previous Term — a projection job with the read-only role (the record's listing keys), a parse job holding no credential (the same AWS/OIDC guard) that reads at most the window's slice of documents, and a writer under `corpus-write` that pulls fresh, re-validates, stores each writing's text in the content store and inserts, pushes the blob, and mints the data App token only after the push |
| `run-seed` — `ocr-sweep-projection`, `ocr-sweep-parse`, `ocr-sweep` jobs | read-only, none, read-write | the OCR sweep: the same three-job split as run-repair's `ocr-recovery` pass on every window — a projection job with the read-only role (a full index `corpus-pull`, then the class walk through the content store and the window's worklist), a parse job holding no credential (no environment, no `id-token`, no App token, and the same AWS/OIDC guard) that fetches, renders and recognizes the worklist's filings, and a writer under `corpus-write` that pulls fresh, replaces at most the window's cap of stored document rows in the content store and the index, pushes the blob, and mints the data App token only after the push |
| `run-repair` — application back-fill, opinion-record and document writers | read-write | on an apply only, under the `corpus-write` lock: a fresh `corpus-pull`, the plan re-validated and applied (the opinion-record writer storing each writing's text in the content store first; the document writer, for the OCR recovery, the re-cut and the document back-fill, binding the plan to the projection's worklist by artifact id and re-reading the class as its witness, and for the back-fill applying the dedupe under the lock first), `corpus-push`, then the pointer commit — no fetch, no PDF parse |
| `run-repair` — corpus job | read-only on a dry run, read-write on an apply | a dry run pulls the index, applies the dedupe (and, for the overhang clear, the scope reconcile) to the runner's copy alone and tees the pass's ledger: no App token, no `corpus-write` lock, the remote-writes switch off, no push. An apply holds the lock, the read-write role and the App token for the whole job. The dry run narrows what is held, not what is reachable: the job still binds `corpus-write` with `id-token: write`, so any step can still mint the read-write role. No pass in it fetches or parses third-party content |
| `run-repair` — decision-record job | read-only (pull and dry run), read-write on an apply | the dry run pulls the index and reads each candidate's stored snapshot from the content store; the apply re-assumes the read-write role for the step that fills two index columns and pushes the blob. One job, not the split: it fetches nothing, and the private snapshots it parses may not cross a public artifact |
| `run-predict`, `run-evaluate` — cell jobs | read-only, **step-scoped** | record provisioning + the corpus sidecar's ranged queries; the credentials ride the sidecar/provisioning steps only, never an agent step (no pull). A forward predict cell's provisioning step also fetches its docket's current JSON from the Court (the pre-mint poll), and a post-run step holding no credential fetches it once more, both through the live poller's client, which refuses any hop off the Court's host; each payload is only scanned for the event's outcome, never stored or handed to the cell |
| `run-analytics`                           | read-only     | scan-heavy analysis / metrics refresh (full `corpus-pull`); the text-coverage mode additionally reads the content store under the split — a document-manifest round trip per live-slice case plus each stored document's text body |
| `run-analytics` — qp-topic-extract        | read-only     | the labeler's extract (full `corpus-pull`), handed to the labeling job as an artifact |
| `run-analytics` — tool-usage              | none          | rolls up the committed `data/` retrieval logs — no corpus, no network, so it binds no environment and assumes no role |
| `run-analytics` — big-cases               | none          | rolls the committed `data/` predictions into the big-case board — no corpus, no network, no `id-token`. It binds the branch-resolved environment (unlike tool-usage) because it publishes, and mints the PR token there; it assumes no role |
| `run-analytics` — contest-forecast        | none          | combines the committed `data/` merits predictions into the contest forecast under `config/contest.yaml` — no corpus, no network, no `id-token`. It binds the branch-resolved environment because it publishes, and mints the PR token there; it assumes no role |
| `run-analytics` — contest-reconcile       | none          | reads committed `data/` forecasts against `config/contest.yaml`'s questions, one tool-less Messages API request each: no corpus, no agent, no App token. It assumes no role, and its `id-token: write` serves the Claude sign-in under the Claude-only environment, whose subject no AWS role trusts; steps assert before the first call that the AWS variables are absent and that a token it mints names a `claude-` environment |
| `run-analytics` — public-updates          | none          | adds the committed `data/` ledger's missing weeks to the update history — no corpus, no network, no `id-token`. It binds the branch-resolved environment, never `website`, because it publishes, and mints the PR token there; it assumes no role |
| `run-analytics` — order-scan              | none          | reads CourtListener's REST API only — no corpus, no `id-token`, no App token. It binds the branch-resolved environment for the CourtListener token, scoped to its scan step. Its runtime token adds `actions: read`, to fetch the previous run's report artifact the scan resumes |
| `run-analytics` — appeal-sample           | none          | reads CourtListener's docket search, dockets and docket entries only — no corpus, no `id-token`, no App token. It binds the branch-resolved environment for the CourtListener token, scoped to its sample step; its runtime token is `contents: read` alone, and it uploads no artifact |
| `run-analytics` — ai-candidates          | none          | reads CourtListener's search index only — no corpus, no `id-token`, no App token. It binds the branch-resolved environment for the CourtListener token, scoped to its search step; its runtime token adds `issues: write`, on the steps that read the `ai-candidates` issue's raised set and post the week's comment, which only a `main`-ref run does |
| `run-analytics` — ai-follow-ons          | none          | reads CourtListener's search index and, once per new circuit hit, that docket's own fields — no corpus, no `id-token`, no App token. It binds the branch-resolved environment for the CourtListener token, scoped to its search step; its runtime token adds `issues: write`, on the steps that read the `ai-candidates` issue's raised set and post the week's comment, which only a `main`-ref run does |
| `run-analytics` — merits-coverage        | read-only     | the grants and merits events the coverage check classifies (full `corpus-pull`), with the committed predictions and the Court's Granted & Noted list off supremecourt.gov; the job fetches and parses those PDFs while holding the role, as `run-pull`'s live job parses upstream PDFs under its own, and what it could reach through it is the read side only; it writes no corpus, mints no App token, holds no issue write, and hands the check and its report (counts, docket numbers, case ids, statuses and dates) to the alarm job as a one-day artifact |
| `run-analytics` — merits-coverage-alarm  | none          | reads that artifact only — no corpus, no `id-token`, no App token, no environment. Its runtime token adds `issues: write`, on the one step that opens, refreshes or closes the `merits-coverage` alarm issue, which only a `main`-ref run does |
| `run-analytics` — order-reconcile        | read-only     | the rows the order-list reconciliation looks each listed docket up among (full `corpus-pull`), the content store's snapshot key listing for each listed application (no payload), the committed predictions and outcomes, and the Court's order lists, miscellaneous orders and opinions relating to orders off supremecourt.gov; the job fetches and parses those PDFs while holding the role, as the merits-coverage job does, and what it could reach through it is the read side only; it writes no corpus, mints no App token, holds no issue write, and hands its report (counts, docket numbers, case ids, headings, dispositions and dates) to the alarm job as a one-day artifact |
| `run-analytics` — order-reconcile-alarm  | none          | reads that artifact only — no corpus, no `id-token`, no App token, no environment. Its runtime token adds `issues: write`, on the one step that opens, refreshes or closes the `order-reconcile` alarm issue, which only a `main`-ref run does |
| `run-analytics` — coverage-verdict       | read-only     | the rows and events the forecast-coverage checks classify (full `corpus-pull`) and the committed predictions and outcomes; its one request off the estate is an unauthenticated GET of the Solicitor General's posted cert petitions on `www.justice.gov`, which carries nothing of the corpus and from which only docket numbers and filing dates are kept; the job fetches and parses that page while holding the role, as the merits-coverage job does, and what it could reach through it is the read side only; it writes no corpus, mints no App token, holds no issue write, and hands its verdict (counts, case ids, event ids, docket numbers, bands, reasons and dates) to the alarm job as a one-day artifact |
| `run-analytics` — coverage-verdict-alarm | none          | reads that artifact only — no corpus, no `id-token`, no App token, no environment. Its runtime token adds `issues: write`, on the one step that opens, refreshes, comments on or closes the `forecast-coverage` alarm issue, which only a `main`-ref run does |
| `run-analytics` — decision-below          | read-only     | the fill's rotation (full `corpus-pull`, then each case's newest snapshot from the content store), then CourtListener's REST API; a dry run, it writes nothing. It binds the branch-resolved environment for the CourtListener token, scoped to its dry-run step, and mints no App token |
| `run-analytics` — alignment-fit           | read-only     | the merits judgments and lineups the fit reads (full `corpus-pull`); it writes no corpus, mints no App token, and hands the fits file to the publish job, which assumes no role, as a one-day artifact |
| `run-analytics` — qp-topic-label          | none          | the agent job assumes no role, and its `id-token: write` serves the Claude sign-in under the Claude-only environment, whose subject no AWS role trusts: its whole *evidentiary* input is that artifact, and steps assert before the agent runs that the AWS variables are absent and that a token it mints names a `claude-` environment |
| `summarize` — plan, stage                 | read-only     | the case-summary plan (full `corpus-pull`, then each predicted case's newest snapshot and document texts from the content store) and the staging of each planned case's record with `provision-snapshot`, handed to the generate job as a one-day artifact |
| `summarize` — generate, publish           | none          | generate holds the Claude sign-in under the Claude-only environment (federated), assumes no role, and asserts first that the AWS variables are absent and that a token it mints names a `claude-` environment; publish holds the dev App token on `main` only |
| `integration-test`                        | read-only     | infrastructure preflight scenarios (role assumed directly or via the sidecar composite; no pull) |
| `integration-test` — qp-labeler-smoke     | none          | the labeler-smoke job replicates the labeling job's credential shape: no role, the Claude-only environment for its `id-token: write`, and the same pre-agent assertions. What leaves it is one artifact of invented question texts — the labels the smoke produced — published only past a containment check for the exchanged tokens' shapes |
| `staging-corpus-refresh`                  | **staging read-write** (read-only on production) | seeds the staging pair from a production slice; the only write-capable role outside `corpus-write`, and it can write nothing production owns |
| `corpus-check` — run                      | read-only     | the approved check of one PR head: a full index `corpus-pull` at `main`'s committed pointer, then the head's install and command as an unprivileged account holding only the session and the corpus address, which may read the content store too. The one job that runs PR-head code with a role — the approval, the account separation and this environment's trust (read-only role alone) are what bound it |
| `corpus-check` — run-auto                 | read-only     | an allowlisted read-only `fedcourts` subcommand a PR asked to run at `main`, unapproved: the same pull and the same unprivileged account as `run`, but the tree is the run's own commit of `main` — no PR code is checked out — and the summary is the command's stdout. Its `corpus-check-auto` environment has no reviewer; its `main`-only branch policy and the read-only trust bound it |
| `corpus-check` — plan, post               | none          | the plan reads the PR list, comments, head commits and both environments' protection; the post job writes one comment and records its sha256; neither binds an environment or holds `id-token` |
| `run-ops`                                 | none          | the report reads GitHub state only |
| `ci`                                      | none          | gate stays offline/fast          |

What the decision-below fill stores reaches every cert and merits predict cell
as `record/documents/decision-below.txt` and `lower-court-docket.txt`. The
residual: a wrong docket-number match, a wrong match of a consolidated
appeal's opinion by its docket number or caption, or poisoned CourtListener text misleads a
cert or merits forecast, read under the cells' data-not-instructions guard, and the
cell's output rides to `collect` as an artifact like every cell's.

The split is deliberate: a cell touches KBs of one case's data, so it reads the
immutable index in place through its own sidecar and moves no full blob; the
backlog derivations and the whole-corpus scanners (`run-analytics` and
`run-backtest`) are scans across every case, so they take the full pull.

Both production workflow roles also hold `s3:ListBucketVersions` and
`s3:GetObjectVersion`. One caller needs them: `run-repair`'s
`live-snapshot-restore` pass, whose dry run (read-only role) and apply
(read-write role) list a snapshot key's versions and read an earlier one. The
grant's reach is the role's, not the pass's: every job that assumes either
role can read a noncurrent version of any object the role can read, for as
long as the bucket's lifecycle rule keeps it. That adds no write and no
delete, and it reaches only bodies the role could read while they were
current, but it does mean a body stored over on purpose stays readable to
those jobs until it expires. A restore that must not leave the earlier body
readable is a version delete, which is the maintainer's by hand.

Developer access is separate from the workflow roles: the maintainer uses IAM
Identity Center SSO, a contributor gets an on-demand IAM user scoped
read-only to the production stores, and Claude cloud sessions get a second,
separate IAM user. Those users' keys are the system's only static AWS
credentials. Both hold one customer-managed policy, `fedcourtsai-corpus-read-prod`:
`s3:ListBucket` and `s3:GetObject` on the two production stores (and
`kms:Decrypt` where the stores use a KMS key), plus an explicit deny on object
writes and deletes and on bucket policy and lifecycle changes, which backs the
missing grant. Each is its own principal so it is revoked, rotated and
audited (CloudTrail names the user) without touching the other.

The cloud-session user's runbook (maintainer):

- **Provision.** An IAM user with no console password and nothing attached but
  that policy; one access key of type "application running outside AWS",
  entered as the variables of one personal Claude cloud environment kept for
  corpus work alone, never the default environment or an organization-shared
  one. The environment's variables are readable by the model and every
  command in its sessions, so the key is treated as exposed to them.
- **Rotate every 90 days.** Create a second key, replace the environment's
  variables, start a session there and run `fedcourts corpus-info --corpus-backend
  ranged`, then deactivate and delete the old key.
- **Watch.** The key's last-used date in IAM, and CloudTrail's S3 data events
  for the user where they are enabled.
- **Revoke.** Deactivate the key in IAM; nothing else depends on it.

The code holds the same line without relying on the credential. A corpus
write mirrors to the content store only inside a GitHub Actions job (a marker
the runner sets in every job), only in a job whose workflow enables remote
writes, and only from the configured corpus file. The corpus writer jobs set
the switch on their own `env:`, where their permissions are reviewed, a
workflow test holds that exactly the jobs assuming the read-write role set it,
and `corpus-push` refuses an Actions job without it. So a predict, evaluate or
analytics job that held a writable credential by mistake still attempts no
store write and publishes no blob, and a writer pass run locally, or a script
that seeds a temporary database through the corpus write helpers, never
attempts one even where the environment names production's store. The switch
and the runner marker are guards against accidents, not authorizations:
anything that can run code in a job can set either, so the role scoping above
is still what confines writes to the writer jobs, inside Actions and out. The mechanism is *Only a
writer job's writes to the corpus file reach the store* in
[data-pipeline.md](data-pipeline.md).

Every role's OIDC trust is scoped to named environments of this repo
(`...:sub` like `repo:<owner>/<repo>:environment:corpus-write`), so only a job
binding one of those environments can assume it. The production read-write
role names `corpus-write` alone, the environment only the corpus writer
jobs bind — an IAM statement the gate cannot read, which the maintainer keeps
(*`corpus-write` holds the production read-write role* above) — so no job
that runs an agent can mint a token it accepts; the read-only role names `prod`, `corpus-write` (the
decision-record job's pull), `staging`, which is
what lets the integration scenarios — and `run-analytics`'s staging
rehearsals, whose environments resolve from the dispatching branch on the
same terms — read the corpus from the staging branch, `corpus-check` and
`corpus-check-auto`, the PR corpus-check lane's approved and unapproved
environments; and the staging read-write role names
`staging` alone. The statements live in IAM, which nothing in this
repository reads: the promotion gate checks the environments they name, and
the maintainer keeps the statements themselves, confirming that no
write-capable role's `sub` condition matches `environment:prod`, a wildcard
such as `repo:<owner>/<repo>:*` included. `corpus-check` is the trust that
matters most to keep narrow: its job runs PR-head code and holds
`id-token: write`, and the runner injects the OIDC request pair into every
step. The PR's code itself runs as a separate unprivileged account that cannot
read that pair, the runtime token or the runner's files — and that separation,
not the job's grants, is also what keeps it from the Claude GitHub App, which
is installed on this repository and exchanges a job's OIDC token for an App
installation token (the exchange `claude-code-action` falls back to above;
the residual it leaves is stated below).
Should the separation fail, every relying party that accepts the
environment's OIDC subject is reachable, so: **no role but the read-only one,
in any AWS account or other cloud, and no other OIDC exchange may accept a
token whose subject is `environment:corpus-check`**. Add
`repo:<owner>/<repo>:environment:corpus-check` to the read-only role's trust
and to no other role's — after the environment is protected (above) — and
confirm no other role's `sub` condition matches it, a wildcard such as
`repo:<owner>/<repo>:*` included. The same holds for
`environment:corpus-check-auto`, whose job runs only `main`'s code but holds
`id-token: write` too: add `repo:<owner>/<repo>:environment:corpus-check-auto`
to the read-only role's trust alone, after that environment exists restricted
to `main` (above), and confirm nothing else accepts it. The trusts stay disjoint on
the write side by construction — no environment names two write-capable roles,
and no write-capable role names two environments — so "who can write which
store" is answerable from the trust statements without reading a policy.

**The Claude GitHub App's token exchange is an accepted residual.** The App
is installed on this repository and exchanges an OIDC token minted in any of
the repository's jobs that holds `id-token: write`, whatever the job's
environment, for an installation token carrying the App's grant — contents, issues and
pull-request write by default. No environment scoping closes that — which is
why the `corpus-check` job's PR code runs as an account that cannot read the
OIDC request pair at all (above), and the "no other OIDC exchange" rule there
rests on that separation — and the agent cells hold `id-token: write` for the read-only role, so a
prompt-injected cell with a shell could request a token and exchange it. The
App stays installed because it also serves Claude Code's own GitHub access
to this repository, interactive sessions included, and no workflow uses the
exchange: every `claude-code-action` step passes the job's own
`github.token`, so nothing reaches the exchange but a process that requests
the token itself. What such a token could do is wider than this repo's
workflows grant anywhere, and the installation's actual grant is the
maintainer's to confirm. With the default grant:

- **`main`**: nothing direct. The App is not among the rulesets' bypass
  actors, so it reaches `main` only through a pull request the required
  checks and the maintainer's approval admit.
- **`staging`**: an unreviewed merge. A pull request into `staging` that
  touches no code-owned path needs no approval, so the token could open one
  and merge it once the checks pass. That code then runs in the
  `staging`-bound jobs, which hold the staging read-write role and
  staging's engine keys, and reaches `main` only through the maintainer's
  promotion review.
- **The gate's live reads and the PR record**: it could set or remove a
  label the gate reads at check time — add `promote:skip-engine-smoke`, or
  remove a `promote:require-engine-smoke` that held a cell-inert batch to the
  engine smokes — and edit a pull request's body, which re-fires `ci.yml`.
- **Branches**: it could push to any branch no ruleset protects. A push
  that changes a workflow file needs the `workflows` permission as well,
  presumed absent from the grant; the maintainer should verify it is.
- **Publication**: it could post issue or pull-request text publicly, which
  is a republication exposure for the access-gated snapshot text a cell
  reads, and publish a Release on an existing tag, which Zenodo would
  archive.

The run gate refuses a dispatch or re-run by its bot login, and no
privileged workflow keys on an `issues` or `issue_comment` trigger, so an
issue write starts nothing. The maintainer accepts this residual; closing
it needs a setting on the App side, not a change here.

**Pipeline agent shells hold no cloud credential; the residual is a localhost
query surface.** (An interactive Claude cloud session in the dedicated corpus
environment is the one agent shell that holds a read key, by design; its
bounds are in [SECURITY.md](../SECURITY.md)'s developer-access bullet and the
cloud-session user's runbook above.) A predict/evaluate cell runs an agent over third-party snapshot
text — prompt injection in a docket must be assumed — but the read-only role's
credentials never enter an agent step's environment: the `corpus-sidecar`
composite takes them as masked step *outputs* (`output-credentials`, with the
job-env export disabled) and they appear only pre-agent — in the composite's
launch step, whose env the background `corpus-serve` process inherits, and in
the deterministic provisioning steps' step-scoped env. A guard step fails the job if any `AWS_*` credential is
visible in the job env when the agent steps begin, and this also levels the
engines: the Gemini sanitizer could never allowlist a credential, so every
engine queries the same credential-free surface rather than whichever one its
harness happens to let credentials reach. The residual it leaves: the sidecar is
an **unauthenticated localhost HTTP surface**, so any process on the runner —
including the injected agent itself, which is the *intended* client — can
query the corpus and spend ranged-read egress through it. That is the same
read surface the cell is handed on purpose (public court data, KB-scale
lookups, no bucket enumeration or presigned URLs — the wire accepts a
structured query, not S3 operations), the role still cannot write or delete
(append-only remote, explicit deny, versioning on), the cell's GitHub token
cannot push code (the collect job owns git with its own token), and a billing
alarm bounds the egress-spend abuse case. On-runner step-scoping is a strict
improvement, not hard isolation: processes of the same runner user are not a
security boundary against a determined co-resident process; the boundary this
buys is that no agent's env, config file, or casual file read ever contains a
credential. The **qp-topic labeler** is the third agent surface and takes the
strictest form of the same line, because it needs no corpus access at all while
it runs: the credentialed half is a separate job, and the labeling job assumes
no role, declares no `id-token: write`, launches no sidecar, and is passed no
MCP config — so its whole evidentiary input is one downloaded extract, and its
guard step asserts both the `AWS_*` and the OIDC request variables are absent
before the agent starts. Its tool surface is narrowed on the same principle,
and by the only mechanism that narrows one: the agent holds a whole-tool
Write/Edit grant, and the invocation *denies by name* the shell, the
delegation tools and the web tools — the three ways a labeling session reaches
past reading its extract and writing its one file. A grant list cannot stand
in for that, because it pre-approves and refuses nothing: a tool left out of
`--allowedTools` is still callable, since reads, delegation and a sandboxed
shell command are not permission-gated at all. It also holds no
write-capable GitHub token while it runs: the App token is minted only after
the agent finishes and the publication
gate passes. The merits side coder (`run-analytics` `alignment-side-code`)
runs on these same jobs as the lane's third frame, under the same grant and
denials, with two additions its input calls for: the committed record
(`data/`, `metrics/`) is out of every labeling agent's tree while it runs,
since a grant it codes may already carry a committed outcome (prose under
`docs/` and the test fixtures stay, and the prompt's no-recall rule is the
only fence there, which is why every replay code carries the
contamination-risk flag), and the
sidecar naming which of its cases are decided reaches the job only after the
agent has exited, and the publish job stamps the fields that sidecar decides
on its own runner, from the coder's lines alone, so nothing the coding
runner computed reaches the PR but those lines and the spend record. The cert back-test's replay cells hold the same line at a
different seam: their workflow process legitimately keeps the read-only
credentials job-wide (`corpus-readonly` — the replay needs a full local pull,
and under the corpus-split mode mid-replay content-store reads), so the shared
runner seam spawns each agent CLI from a scrubbed base environment instead —
every `AWS_*` variable except the region names is dropped, along with every
credential-shaped name (token/secret/password/credential/api-key/auth) that is
not the running engine's own declared auth, so the posture holds for names
nobody enumerated (a dev shell's GitHub token, an SSH agent socket). The
result matches the live cells — no agent process env carries a cloud
credential or another provider's key, enforced in one tested seam that also
covers the local cascade — with one residual stated plainly: unlike a live
cell, the credentialed process here is the agent's own concurrently-running
parent, so the same-user non-boundary above is more direct in this job. A
merits replay publishes from that same job: the cells' forecasts, scanned by
a scanner run from the tree the cells held, which that non-boundary is why
SECURITY.md accepts rather than closes.
(Codex's API-key auth, which only a run outside the workflows uses, writes
one file: the pinned CLI
only accepts a key via `codex login`, so the runner seam logs in to a
run-scoped temp `CODEX_HOME` whose `auth.json` holds codex's own key for the
rest of the run. The workflows' federated lanes write no such file. The temp home is what the seam picks when the caller names none; a caller
that pins `CODEX_HOME` keeps it, and the engine-smoke codex leg does pin it —
to the workspace `.codex`, because that bare-CLI leg runs codex as the runner
user, so codex reads the MCP config written there and writes its session
rollout under it where the shape distillation finds it. (The live action-path
cells differ: codex runs as a separate account under a `CODEX_HOME` the action
derives in that account's home, and the workspace `.codex` is only where their
config is emitted and where the disarm step surfaces the rollout back for the
runner-user tail.) That trades the temp dir for a gitignored workspace dir on
the same runner, under the same same-user non-boundary, and the job commits
nothing.) Running codex here also requires loosening the runner kernel's AppArmor
restriction on unprivileged user namespaces — the same sysctl prerequisite
codex-action applies for the live cells — and unlike the cells'
`unprivileged-user` codex-action, the runner-seam jobs run codex as the runner
user rather than as a separate account: accepted out loud, because the
same-user parent-process residual above already dominates what reachable
sudo adds, and the other engines have always run unsandboxed in these jobs.

**The corpus-split mode constrains the read-only role's policy.**
The mode is on wherever the per-case content store is addressed
(`Settings.corpus_split`) — as it is in every environment, since each names
one base URL and the store is a fixed segment beneath it: the entire forward
predict/evaluate fleet provisions from the casestore path (it overrides the
env-configured `ranged` backend; an explicit
per-command `--corpus-backend` is the only thing that still wins), and the
casestore read path *does* list (`s3:ListBucket`) — a latest-snapshot-style
read lists a case's `snapshots/` to find the newest (`provision-snapshot`, the
writer's own change detection, the signal backfill, and the
`distribution-census` command, which takes one such read per frame case — one
listing each, and a get per snapshot it walks past to reach the newest
live-shaped one), while
pure `GetObject` reads (`materialize-event`'s event/document reads, document
leaves) do not.
The read-only role therefore keeps `s3:ListBucket`, and by decision it stays.
A `GetObject`-only narrowing was considered and not pursued: the casestore path
genuinely needs the list while the split is on, so dropping it is not an IAM
change but a code change (a per-case snapshot pointer to resolve the newest
snapshot as a deterministic key the reader can `GetObject` without listing) for
a marginal gain — and the index side already never lists (ranged reads resolve
the key from the committed pointer). The residual this leaves is bounded and
understood: on a bucket of only public court-derived objects, `ListBucket` lets
a holder *enumerate* the ingested-set extent — the compilation extent, the same
boundary `data/scope/scope.json` withholds from the committed public surface
(it can enumerate keys for ingested-but-unpublished dockets). The stated,
bounded exception to that boundary covers exactly nine committed artifacts,
all argued and accepted in `docs/qp-topic.md` and nowhere else: the three
emergency-docket analytics references under `src/fedcourtsai/` (the
policy-area labels, the policy keys, and the scope rule's hand reading), which
name application dockets beside a hand judgment and no text; and the
hand-labeled qp-topic reference set; the accrued per-case qp-topic labels file
over the QP-bearing rows *in the labeling scope* — the live-slice modern
discretionary-cert frame; its `qp-topic-v1` counterpart, the accrued
application labels file over the live slice's non-extension application
dockets; the hand-labeled application reference block, a stratified
sample of those applications whose membership is outcome-conditioned by its
disposition strata and complete only for the applications pending at the draw
and those with a stored application document; and the `qp-topic-v2`
docket-only petition reference block, a hash-drawn sample of decided
petitions with no stored questions presented, every one of which already has
a directory under `data/cases`, and the accrued `qp-topic-v2` labels file over
the listed petitions with no stored questions presented, whose measure command
publishes a row only for a case that has such a directory.
Each labels file's extent is bounded by its **frame**, not by
the extract ceiling: a labels file accumulates one batch a dispatch and
converges on the whole frame, so it tracks corpus growth in that scope and the
committed file at any commit is the union of every batch landed so far. The
ceiling bounds one extract — the non-committed channel below — and nothing else.
That is a real widening over a single capped cut, and it is accepted on the
ground already argued in `docs/qp-topic.md`: the frames' *contents* are public
dockets, named on the Court's own site, and no QP or application text is
republished — while their *membership* (which of those dockets this pipeline
holds a QP text for; holds at all, for the application frame; or, among the
listed petitions, holds no QP text for) is
the compilation extent, derivable from no public source, and disclosing exactly
that is what the compilation-extent exception buys. Nothing further comes from history-differencing
here, because the file's own accrual makes the union readable at HEAD. Each but
the docket-only petition pair, its block and its labels file, names
ingested-but-unpublished dockets by public docket number; the reference set's
membership is outcome-conditioned (presence predicts a cert grant), the labels
file's is fetch- **and scope-**conditioned (a questions-presented document is
stored for that case, and the case sits in that frame — a more grant-correlated
population than fetch alone), and because the two are committed together the
pair reconstructs that frame's QP-bearing non-grants by difference. The
application block's membership is outcome-conditioned too, and complete for
two classes: every application with a stored application document, and every
application pending at the draw. So, against the application labels file,
absence from the block says an application was decided at the draw (a
fact the Court's docket page states), and nothing finer, since its granted
applications are sampled. The docket-only petition block's membership is
fetch-conditioned and not outcome-conditioned: it says a petition's questions
were not stored at the draw, for dockets the ledger already names. The
docket-only petition labels file says the same of each listed petition when
its batch was cut; since stored questions are grant-enriched, a row there is
weakly non-grant-correlated, which is the petition labels file's signal read
from the other side. The three
analytics references are
population-conditioned, not outcome-conditioned: differenced against the
application labels file, they reveal at most which applications are
federal-side. That composition is the thing argued in
`docs/qp-topic.md`, alongside the non-git channel the labeling run adds — three
artifacts under the same one-day window, publicly downloadable on this
repository: its extract, riding between the mode's two jobs (stored petition
text on the petition frame; on the application frame each application's
caption, court below, pre-disposition docket entries and stored application
text, and on the docket-only petition frame each listed petition's caption,
court below and pre-disposition docket entries, both argued with the
application extract in `docs/qp-topic.md`); the
labeler's scanned turn-by-turn transcript, which embeds the same text plus the
agent's own turns; and the scanned labels the run wrote, which
republish no petition text and name the same population the committed
artifacts do, but unvalidated — they are uploaded before `qp-topics` reads them, so
they travel on the runs the publication gate refuses and the runs it passes
alike. The labeler's reach is what bounds that third one: it can read the
extract this same run already published under the same window, and the public
checkout, and nothing else. Because every batch re-carries the reference
rows, intersecting two extracts recovers the in-frame reference membership
within their windows — `docs/qp-topic.md` carries that reading and its bound.
Two step summaries are durable public surfaces beside them, both deliberately
counts-only: the extract job's (batch sizes, stratum keys, the seed name — no
case id, no text), whose property holds for today's messages rather than by a
stripping mechanism, since the summary tees the command's stderr verbatim; and
the labeling job's label-line count, which is arithmetic computed from the
file rather than anything read out of it, and is therefore the one record that
needs no scan ahead of it. A third summary is durable and is not counts-only:
the `appeal-sample` job's, which carries its whole report, because the hand
check of the reader works from its rows; the sample step's log prints the same
report. It names appellate dockets the corpus does not hold, drawn at random
from CourtListener, by court, docket id and number, with the numbers of the
entries the reader cited, the reader's fixed reason strings and counts. It copies no caption, party, case type or entry
text; what it adds to public court records is which dockets a seeded draw
selected, and nothing in it is conditioned on this project's selection or
forecasts. A fourth run artifact rides the same one-day
window: the `text-coverage` report,
which also republishes no document text — counts, kinds, and three untruncated
case-id ledgers, the empty-text documents (fetch-conditioned membership whose
extent tracks corpus growth), the queued cert-form cases holding no petition row
(membership conditioned on the salience gate's selection, the same
grant-correlated cut argued above) and the queued application-form cases holding
no application document (membership conditioned on the interim lane's own
predict-queue decision, which turns on the ask being substantive rather than on
any grant-correlated cut, and is the weaker of the two) — re-derivable on a
re-dispatch over the blob its own vintage lines name. A fifth rides the same
window: the `order-scan` report, which names district dockets the corpus does
not hold, by court, docket id, number and filing date, with the numbers and
dates of the entries a RECAP search matched and the order kinds read from them.
It copies no caption, since a district caption can name an individual party (a
noncitizen in an immigration suit, say), no entry text and no CourtListener
value-add field such as nature of suit; what it adds to records CourtListener
serves to anyone is the compilation (which dockets the configured queries
select), re-derivable on a re-dispatch at the cost of its CourtListener spend.
Its job holds the CourtListener token and, on the runtime token, `actions:
read`, used only to fetch the previous run's report so the scan resumes: the
fetch takes the newest unexpired `order-scan` artifact from the same ref,
checks that its run is a dispatch of `run-analytics`, and extracts the one
report file by name. A sixth rides it too: the `decision-below` report,
which names, for each cert petition the dry run walked, the identifiers and dates its
stored supremecourt.gov docket carries (the SCOTUS number, the lower court's
name and case numbers, the judgment and rehearing-denied dates), the lower
court's CourtListener
docket (id, number and caption, the court of appeals' public caption for the
case), its opinion clusters with their panels and authors, and the numbers
and dates of the docket entries the rehearing reading rests on, with no opinion
or entry text; re-derivable on a re-dispatch at the cost of its CourtListener
spend. But it
widens
discovery, not reach: the role can already `GetObject` that content by key, and
the no-republication posture is license/content-based (see
[data-sources.md](data-sources.md)), not identity-based, so enumeration reads
out nothing the role could not already read given the keys. `ListBucket` is also
useful for console/Codespaces inspection and future read-side work. The
least-privilege line that carries the threat model is the one the role already
holds: **no write or delete** (append-only remote, explicit deny, versioning
on), the cell-blast-radius bound stated above.

The case-summary lane adds two run artifacts to the same public channel,
argued in [case-summaries.md](case-summaries.md). `summary-stage`, one day,
carries each planned case's staged record between the stage and generate
jobs — the newest snapshot and every stored document's text, after the
contact-detail scrub. The lane plans only cases whose newest snapshot is the
Court's own docket JSON, so what it carries is supremecourt.gov content, on
the footing the qp-topic extract is argued on: the plan refuses a
CourtListener REST snapshot, and the stage job re-checks what it staged and
removes, before the upload, any case whose tree is not exactly what
provisioning writes — the planned day's Court docket JSON, `context.json`, and
manifest-listed supremecourt.gov documents (`summary-stage-check`) — so a
snapshot that changed after the plan never crosses; `summarize` refuses one as
well. The same check withholds any staged document whose manifest row records
a contact-scrub residual (`contact_residuals` above zero), so a contact detail
the scrub missed on a filing's opening or closing does not cross either. It
widens that footing in one way the extract does not: the extract carries one
section of each petition, while this carries every stored filing of each
planned case — whole appendices, cert-stage replies, the Solicitor General's
invited briefs and the responses and replies on an application among them. `case-summaries`, seven days, carries the generated summaries
after the jail and the secret scan and before any human review — on a staging
rehearsal, the only place those summaries go.

`run-repair`'s credential split adds two run artifacts to the same public
channel, each one day and named per run, handing one file between its jobs.
run-seed's order-vote sweep runs the same split and passes the vote passes'
same two files under its own names, `order-votes-projection-<run_id>` and
`order-votes-plan-<run_id>`; the plan crosses on every run there, since the
sweep always applies.
run-seed's OCR sweep runs the split too, with its own two files:
`ocr-worklist-<run_id>`, one window's slice of the recovery class as case
ids, document kinds, the Court's URLs, page counts and a count of the
characters each stored row holds (a number, never the text), and
`ocr-plan-<run_id>`, the text the credential-free parse read off those
filings, which crosses under the OCR sweep's carve-out in
[data-sources.md](data-sources.md) (*PII stance*) on the same terms as the
application back-fill's: the Court's own public filings, nothing from our
stores, one artifact, one day, never committed and never printed. On this
public repository any signed-in user can download either artifact while it
exists, four windows a day; deleting the plan once the writer has read it
would need `actions: write` on the writer, a trade left to the maintainer.
`run-repair`'s `ocr-recovery` pass carries the same text across its own split,
in `repair-projection-<run_id>` (the dispatch's worklist, same fields) and
`repair-plan-<run_id>` (the plan, same shape), under the same carve-out, on
each applied dispatch; its writer reads the worklist back by artifact id,
from the projection job's output, so the parse cannot stand another in.
Its `recut` pass carries the same kind of text across the same two files —
a worklist of case ids, kinds, Court URLs and stored page counts, and a plan
of each item's re-cut text or the outcome the served PDF alone settled —
under its own carve-out there, and on every dispatch rather than an applied
one: its dry run is judged against the stored text by a read-only reader
job, which reads both files back by artifact id as the writer does. The
re-cut's skip lines take a closed shape, the pass's own outcome strings, so a
forged one is refused on read. Its reader holds no PDF to re-cut, so a row's
text is checked against the stored filing only by the pass's own head check:
a hostile parse could still hand in text that opens as the stored filing does
and departs from it after, for a row of the slice the worklist names.
Its `document-backfill` pass carries a worklist of public facts — case ids,
missing kinds, the upstream docket address and Term, and the Court URLs of the
documents each case already holds — and, on an applied dispatch only, a plan
of each reached item's docket loss, floor or fetched documents, the filings'
text among them, under its own carve-out there; its dry run is read whole in
the parse and hands nothing on. The writer reads both back by artifact id,
refuses a reading of more than one shape, an alarm no floor on a modern docket
can carry, a document of another case, a second of one kind, a text above the
cap, or a filing at the URL its item already holds it at (which the fetch never
re-fetches), and writes nothing for a candidate whose gap has changed since the
projection. It holds no docket and no PDF, so what it cannot check is what the
Court served: a hostile parse could hand in text of its own at a Court URL for
an item of the slice, or a floor that stamps the candidate out of the class
until the live channel next polls its docket. The stamp is a fill-in latch no
writer clears, so on a docket the live rotation has left, a forged floor holds
its candidate out for good; the slice bound caps how many one dispatch can
stamp. That is the same trust model as the OCR split: the parse holds no
credential, and what it can still forge is bounded by the worklist and the
writer's checks.
The recovered text also meets the contact scrub, whose shapes OCR output does
not always match. The residual detector records such a document as not
scrubbed and keeps it out of the summary stage, but the cell is still staged
it (*PII stance* in [data-sources.md](data-sources.md)).
The writer reads both files as untrusted input. Every identifier in them is
pattern-checked on read (a SCOTUS case id, a recoverable kind, a single
https Court link, a failure reason from a closed set), so a forged file is
refused before any write and puts nothing in the step summary but
validated keys and counts. The refusal itself names only pydantic's error
type and list positions (`fedcourtsai.handoff.read_handoff`, for every
hand-off reader): an extra field's name or a dict key is the file's own
text, so no name, message or value from a refused file is printed. It refuses the plan whole above the window's
cap, if any row, failure or unreached key is not an item of the worklist,
or if a row is not marked `ocr_derived`, and writes a row only into a
stored document still in the recovery class at the same URL (empty,
holding thin text under 200 characters a page, or marked with an unread run)
and only where the reading is
longer than the text stored there and, on a marked row, still holds that
text in order. Both files are downloaded by
artifact id, read from the producing job's outputs. Within one run, any job
holding the runtime token can upload an artifact under another job's name —
so either parse in a run-seed run (the vote sweep's or this one) could
replace the other's plan by name — but none can change another job's
outputs, and a replaced artifact gets a new id, so a writer's download
fails rather than reading a substitute. Both run-seed writers — the OCR
sweep's and the vote sweep's — download their plan by the id their own
parse published, and start only when that id is non-empty, since an empty
`artifact-ids` would download every artifact of the run. Each writer then
checks that the download unpacked exactly the expected files and changed no
tracked or untracked path in the checkout. It does not see a gitignored
path (`.venv/` already exists there, so `--ignored` would always report
one); that a download cannot write outside its target directory rests on
`@actions/artifact`'s own refusal of an entry whose path escapes it.
Neither carries a corpus row, a snapshot or a stored document: each is a
pydantic model (`extra="forbid"`, a literal format name and version) whose
docstring states why its fields are public — the application back-fill's
plan, which carries served counsel blocks, under the carve-out in
[data-sources.md](data-sources.md). `repair-projection-<run_id>`
carries, for the vote passes, each population case's ledger case id and the
Court's docket number for it — the same pair the qp-topic artifacts and the
release dataset publish; for the application back-fill, the Term's highest
stored application serial and its live-owned serials, which say how far the
corpus's rows reach and which of them the live channel polls; for the
opinion record, the (Term, listing number) of each document it already holds
whole, of each signed decision it holds without a bench row and of each
document it holds without a text row, the row key of the Court's own opinions
listing. Each says something about the
compilation extent — which public dockets the pipeline holds — on the footing
argued above, and nothing about their contents. `repair-plan-<run_id>`, on an
apply only, carries what the parse read: for the vote passes, each planned
record (votes, provenance, writing roles — the fields the writer commits to
public git anyway); for the opinion record, each document's opinion rows read
off the Court's listing and PDF (kind, author, joiners, word counts, the
printed header sentence, each writing's text as the Court published it) and
the bench and non-participation its syllabus prints, with the case id left
for the writer to resolve. The
application back-fill's plan carries each served docket JSON verbatim —
party contact blocks included, a self-represented applicant's address,
telephone and prisoner number among them — with the ledger's structured
fields parsed from it. It crosses under the one carve-out *PII stance* in
[data-sources.md](data-sources.md) records, and only as narrowly as that
says: supremecourt.gov's own public docket record, nothing read from the
corpus, the content store or a stored snapshot; this one artifact, one day,
downloaded by the applications writer in the same run; never committed and
never printed — the parse and writer steps tee only the command's own output
to the summary: its ledger (counts, and each row's parsed fields with a
counsel *count*) and any refusal line, whose upstream text is truncated and
repr-escaped. That nothing in it comes from our
stores rests on the credential split: the job that writes it holds no corpus
credential, and its projection carries serial numbers only. Its shape is
checked on both sides of the artifact — by the parse before the file is
written, so a plan that fails is never uploaded, and by the writer as
untrusted input before its first write: the whole plan is refused if a served
record carries a top-level key outside a supremecourt.gov docket's own or
lacks the docket's `CaseNumber` or proceedings list, if a planned row's fields
are not exactly what the live mapping reads from its record, or if a note is
one a written plan never carries (a fetch failure, or a held reason other than
the served-number check's). It is a check of shape, not of values: a forged
plan could still put any text inside a served docket's own keys, which is the
parse-job residual below. Tests pin the artifact's name and retention, the
plan's absence from every summary line, and each refusal. The dry run uploads
no plan.

The split's residuals, stated plainly. The writer treats the plan as untrusted
input — it re-validates every row against the reader's own invariants and the
ledger or corpus it is about to write, and refuses the whole plan on any
departure — so the writer limits how many rows land (the bound the maintainer
read off the dry run) and what shape they take, not whether they are true. A
compromised parse could still hand over rows an honest parse could have
produced but that the Court never printed — an invented vote record, opinion
row, or application docket JSON that matches its Term and serial — up to the
bound. The bound itself is read off a separate dry-run dispatch's parse, so
one compromised parse in the apply run cannot also choose it. run-seed's
order-vote sweep has no separate dry run and no maintainer's bound: the
window's cap (`historical.sweep_caps.order_votes`, 200 records a window) and
ceiling (`order_votes_ceiling`, 1500) stand in for it, so a compromised parse
there could land up to the cap of invented order-list records each window.
That is accepted because the orders source's records are banked, never
scored — vote scoring reads only a complete merits record — and each is a
committed, reviewable `outcome.json` change. run-seed's OCR sweep is the
same shape with a weaker review: a compromised parse could write up to the
window's cap (`historical.sweep_caps.ocr`, 50) of arbitrary text, each up to
the document cap (150,000 characters), into the empty, thin or marked rows of
that window's worklist, marked `ocr_derived`. On a thin row the write replaces
text rather than filling a blank: what a forged row can destroy is bounded at
under 200 characters a page of the row's stored text, the thin layer itself,
and the only test it must pass is being longer than that text. A row marked
with an unread run is a filing that mostly extracted, so its stored text is
real and long, and length alone would let a forged row put any text in its
place. There the writer also holds the reading to the stored text
(`ocr_recovery.keeps_stored_text`). The stored text is cut at its notes and
into pieces of 200 ASCII letters and digits, and each piece is looked for in
the reading after the one before; at least one must be found, and the misses
may number one a note and a tenth of the pieces, never more than a quarter.
What the reading holds beyond the pieces it kept may come to no more than
4,000 letters and digits for each page of the row's runs and for one page in
ten of the filing besides. A reading may end before the stored text does only
if it is marked truncated and is as long as the document cap, and then by no
more than it added. What a forged row can still do to a marked row is
therefore this: insert text anywhere in it, up to that page allowance; replace
up to the allowed share of pieces, which need not be the run's own pages;
change punctuation, spacing and non-ASCII characters, which are not compared;
and, by adding enough to reach the cap, push as much of the stored text off
its end. On a long run the allowance is large: a thirty-page run in a
hundred-page filing admits at least 160,000 letters and digits, a whole row
(the one page in ten is never fewer than two, and each allowed miss and
each stretch adds 200 more). Beyond the allowed misses it cannot reorder the filing or
drop any part of it ahead of that cut, and a stored text too short to make one piece is held to
length alone. No standing
lane restores either kind of row, since the fetch lanes do not re-read an unchanged link; the
writer's summary marks each such write `replaced=<characters>`, which is the
trace. Those rows go to the content store,
not git, so no diff review sees them, and forward cells, the case-summary
lane and the questions-presented re-derivation read them. Its reach as a
prompt-injection vector is bounded by the cells' data-not-instructions
guard and by the binding to the worklist; it is **pending the maintainer's
acceptance**, which merging the sweep's jobs gives, with the carve-out it
rides on. run-seed's opinion-record sweep has no dry run and no bound either:
its slice (`historical.sweep_caps.opinion_record`, 15 documents a window) and
a row bound of twenty a document of the slice stand in for them, so a
compromised parse could insert up to 300 invented rows each window, each
passing the reader's own checks (roster names, consistent counts, the Court's
own URL). The ceiling (`opinion_record_ceiling`, 200) is no control against
such a parse, which writes the class count it is weighed on; it stops an
honest parse whose class has widened. Those rows go to the corpus index, not git, so no diff
review sees them, and the record is fill-only, so a forged row stays until a
pass built to replace rows exists. A predict or evaluate cell reads the table
only through the committed statpack, whose authorship and per-Justice votes
sections roll it up per Term, so a forged row moves a published count a cell
may anchor on, in the diff of the metrics-refresh PR that carries it, and the
section reader does not repeat the write-time roster check. Its other readers
are the analytic `merits-lineups` and `authorship-tally`, and `provision-opinion --writings`,
which uses it only to pick an evaluate cell's decisions and stages kind and
author from the digest-checked text object, not from the row. The same plan carries each writing's text, which the
writer stores in the content store under `scotus/opinions/`, each writing's
body and footnotes up to 1,000,000 characters apiece within the plan's 64 MB
handoff cap. The one check on it, that it recounts to the word counts, is
no control against a forged plan, which writes those counts too, so a
compromised parse could store arbitrary text there, kept, like the rows,
until a replacing pass exists. Every evaluate cell reads it
(`provision-opinion --writings`): the grader reads it under the cells'
data-not-instructions guard, the step takes an object only where its bytes
match the row's digest, and the worst a forged text can do is mislead the
committed grades that read it — the forecast document's
`predicted_reasoning_quality`, which enters no score and no rank key and which
the `forecast-document-grades` board rolls up as a graded, unranked figure, the
semantic grades, which enter no score either and are formed on the opinion of
the Court among those writings where it fills the majority slot, and the leakage and `reasoning_quality` readings of a cell
whose grader takes the forged text as the Court's. That residual is likewise **pending the maintainer's
acceptance**, which merging the sweep's jobs gives; the text half of it is
added by the change that stores the text, and waits on the same acceptance. The plan is the
Court's word only as far as the parse job can be trusted; what the split
removes is that job's reach to any credential. The parse job's steps run as
one user on one runner, so a parse that
ran hostile code could alter the action code its later steps execute (the
artifact upload among them), which hold that job's runtime token — the one the
artifact and cache actions use. Through it a hostile parse could upload a
different plan, which the writer refuses unless every row is one an honest
parse could have produced, or save an entry to the Actions cache. The job never
saves the uv cache itself (`save-cache: "false"` on `setup-python-env`), and a
cache key already saved is immutable, but with the runtime token a hostile
parse could save entries in the run's branch scope under keys nobody has saved
yet — including one it can predict, such as the uv key of a lockfile already
visible on `staging` — and any job that later restores a cache under such a key — and run-repair is
dispatched on the default branch, whose cache scope every branch restores from,
so that is any job on any branch, in any workflow — would restore what it wrote (`uv sync
--locked` does not re-hash an archive already in the cache). The restore side
is where that path is closed: every job passes `restore-cache: "false"` to
`setup-python-env`, which turns the uv cache off for the job entirely (no
restore of any key, no save) so it installs from the index as the lockfile
pins, unless `tests/test_workflow_cache_restore.py` allows it to restore —
run-seed's scheduled order-vote sweep included, whose parse runs on the default
branch every 02:31 window. The
allow-list is short and pinned rather than the opt-out list, because a job can
be worth poisoning for reasons its credentials do not show: `ci.yml`'s `gate`,
`paths` and `cleanup-paths` hold no credential, but their verdicts are required
checks — the path jail among them gates every data PR's unattended merge to `main` —
and `integration-test`'s `collect-scenario` produces the freshness evidence the
promotion gate reads, so a poisoned cache in any of them could forge a passing
result. So a new job opts out until someone allows it with the reason it is
safe, and each allowed job is checked to hold no credential or secret: no
write-permission App token, no role but a read-only one, no write grant on its
own token or inherited from its workflow, no secret but the runtime token, no
deployment environment and no reusable-workflow call. Two jobs restore:
`run-repair`'s `handoff-parse`, the parse of third-party documents itself,
which holds no credential by design and hands a plan its writer re-validates;
and `run-analytics`'s `tool-usage`, a read-only report over committed
retrieval logs that opens no PR and feeds no check. A poisoned entry there runs
beside nothing worth taking: the job's own read-scoped runtime token, which the
attacker already held to save the entry, and an output nothing trusts.
And in every job that holds `id-token: write` — the projection, the re-cut's
dry-run reader, the three corpus writers, the decision-record and corpus jobs —
every step can mint a token for every role its environment is trusted by —
under `prod` (the projection and the dry-run reader) the read-only role alone, since the read-write role's trust
names `corpus-write` only (*`corpus-write` holds the production read-write role*), and both
corpus roles under `corpus-write` (the rest): the runner injects the OIDC
request pair into each step after the step's own `env:`, so blanking it there
is a no-op, and only a job without the permission is out of its reach. A
step's `env:` does override the AWS variables the credentials action exported,
which is why the commit steps that hold the App token blank and assert those.

On the bucket: **Versioning on** (recover from any accidental overwrite/delete),
a **lifecycle rule** expiring noncurrent versions after a recovery window, an
age-based **storage-class transition** on the index prefix, and **Block Public
Access on**. The transition is a cost measure and not a retention one — nothing
under that prefix is ever deleted, and the contract it serves (why the prefix
keeps every version it has ever held, and why moving old objects to an
instant-retrieval class cannot break a pull) is *Index retention: keep every
version* in [data-pipeline.md](data-pipeline.md). Lifecycle configuration is set
bucket-side by the account owner, and stays there: the roles grant enumerated
object actions rather than `s3:*`, and the read-write role denies lifecycle
configuration outright for the reason given above, so the posture — append-only,
explicit delete deny — is unchanged by the rule's existence and out of reach of
any workflow that might want to edit it.

## The staging corpus (provisioning runbook)

The production corpus is single-writer by construction — the write credentials
exist only inside `run-pull`, `run-seed` and `run-repair` — which is exactly why no
orchestration change can be rehearsed against a real corpus before it is
promoted. The **staging corpus** is the surface that closes that gap: a lean
slice of real cases, in its **own bucket/prefix pair**, with the same two-store
shape the split-mode production system has, seeded by
`fedcourts corpus-seed-slice` from the dispatch-only
`staging-corpus-refresh` workflow.

**What does not change.** Production keeps its single-writer discipline
untouched: the production read-write role's trust names no staging
environment and no new job assumes it (it names `corpus-write` alone,
per *`corpus-write` holds the production read-write role*). **The guarantee is IAM** — the staging role's policy is
read-only on the production stores, so nothing in this lane can reach the
production write path whatever it is pointed at. The seeder's own rail, which
refuses a destination that *is, or is inside*, either store of its **pinned
source**, is the second line: it turns a misconfiguration into a local refusal
before anything is read. The source is pinned on the command line — dedicated
production-source variables in the workflow, explicit options in a shell —
never resolved from the ambient environment, so repointing the environment's
corpus variables moves neither what the seeder reads nor what its rail
compares against. Developer access stays read-only: against production for
all three developer flows (two from Codespaces, one from Claude cloud
sessions), and against the staging pair for the maintainer's role-assumed
flow alone, whose read-only role's policy also reads it (see
[data-pipeline.md](data-pipeline.md)'s *Developer access* for the
`scripts/corpus-env` switch). A dev checkout can dry-run the seeder against
the read-only role, and its write half exists nowhere but the workflow below.
The pin makes the dry run shell-proof for the ranged read and the rail alike:
a staging-flipped shell cannot re-base what the rail refuses, and one carrying
the staging pointer override is refused outright. The one residual is the
`local` backend, which reads whatever pulled blob is on disk — the pin
governs the content store, the rail, and the ranged read — so dry-run ranged,
or re-pull production first.

Provisioning is AWS-and-environment work only the maintainer can do. **Steps
1-4 are the whole of what the refresh lane needs**, and they are ordered: each
is a prerequisite of the next, and until all four are done a dispatch fails
closed (an unset role variable resolves empty and the assume-role step
refuses). Do those four and the lane works — you can seed the staging corpus,
and step 6's first half is its acceptance.

**Step 5 and step 6's second half repoint the staging binders** at the seeded
pair — the integration scenarios and `run-analytics`'s rehearsals, and
nothing else. Step 5 hands the `staging` environment both
corpus variables at once, the pointer among them (see *How a consumer
resolves the staging index* below for why the pointer cannot be committed).
The refresh lane's source is pinned to its own production-source variable,
which this step never touches, so re-seeding stays available before and after
the repoint. Read step 5's two ordering notes before doing either.

1. **Create the staging bucket/prefix pair.** Two destinations, named by role
   rather than by literal here as everywhere in this document: a *staging
   corpus remote* (the content-addressed index blobs) and a *staging content
   store* (the per-case objects). Same bucket posture as production —
   versioning on, a noncurrent-version lifecycle rule, Block Public Access on —
   because it holds the same court-derived content, just less of it. The
   index-prefix storage-class transition is production's alone: the staging
   slice is refreshed by dispatch, so its index prefix accretes a handful of
   objects rather than a daily tide, and there is nothing to tier. Separate
   from the production bucket, not a prefix inside it: the point is that a role
   able to write staging is unable to **write** production at all — it reads
   and lists there, which is where the slice comes from (step 3), and that is
   the whole of its production reach. The seeder's rail enforces the separation
   from the other side, refusing any destination sharing a bucket with its
   pinned source — production, in this lane. The licence travels with the
   slice: it is CourtListener content
   under the same CC BY-ND no-republication posture
   ([data-sources.md](data-sources.md)), so the staging pair is access-gated on
   the same terms — **no wider read principal than production's**, nothing
   published from it, and it does not become a convenient place to stage a
   public extract.
2. **Verify the `staging` environment restricts deployments with a custom
   branch policy naming `staging`** — the named-policy mode, not "protected
   branches only": the gate's check reads the named policies, and the other
   mode reads as a missing policy. No new environment is created; the write
   role's trust
   deliberately names the environment the integration scenarios already bind
   (production's read-write role's trust names the writer-only
   `corpus-write` environment instead; on staging, what a wrongly-writing change reaches is
   the disposable pair, so review of what reaches the branch is the control,
   and such a change fails visibly here before promotion). The branch policy is the gate, and what it enforces is code
   provenance: only code that passed a pull request and the `staging`
   ruleset's checks can bind the environment and reach the role. It predates
   this role, but from the moment the trust statement below names the
   environment it is load-bearing for write provenance, and it must be in
   place *before* that trust exists, or the role is handed to whatever an
   agent last pushed.
   Because this policy is the load-bearing part, two other places check it
   rather than trusting it. The
   promotion gate's **admin-read `contexts` stage**, which the maintainer runs
   with their own token, verifies the environment's deployment-branch policy
   names `staging` — the same shape as its `review`-environment reviewer
   check, but **regardless of references**, where that one waits until main's
   workflows reference the environment. The trust exists from the moment the role is
   provisioned on the AWS side, before any workflow that binds it reaches main,
   and the branch policy predates the role (the integration runs need it too),
   so there is no state in which checking it early is wrong — and an arming key
   would leave a silent window over exactly the interval between provisioning
   and promotion. It is
   deliberately **not** part of any automatic gate: reading environment and
   ruleset settings needs admin-level access that ci.yml's promotion-gate job
   does not hold, so a required check would 403 (see the rationale in
   `scripts/promotion-gate.sh`). It reports; it does not block. The
   **workflow itself** refuses a dispatch whose ref is not `staging` in its
   first step, so the lane never rests solely on a setting the job cannot read
   — that one *does* stop a run, and it is the only one of the three that runs
   automatically. Neither check replaces the policy: a job that binds the
   environment has already been let in by it, and the in-job check runs after
   that. They exist so a *misprovisioned* environment is loud instead of
   silent.
3. **Create the staging read-write role**, assumed via OIDC (no static keys),
   with two halves and no third: **read + list on the production stores** (what
   the seeder reads its slice from — the same access the read-only role already
   grants) and **read + write on the staging pair alone**. Its trust names
   **only** the `staging` environment — the same `...:sub` shape the other
   roles use, `repo:<owner>/<repo>:environment:staging` — so any staging-bound
   job may ask for it and nothing on any other ref can, and production's
   writer trust is untouched. Keep
   the production half explicitly read-only: this role must be unable to write
   the production corpus by policy, not merely by the command's refusal.
4. **Set the variables on the `staging` environment** — the destination
   `STAGING_CORPUS_BASE_URL`, the pinned source `PROD_CORPUS_BASE_URL` (the
   production estate, by value — the refresh lane reads its slice from it and
   its rail compares destinations against it, so it is a dedicated name step 5
   never touches), and the role
   `AWS_ROLE_TO_ASSUME_STAGING_RW`. `AWS_REGION` is already there and the
   seeder does use it, for the role assume; the scenario variable
   `CORPUS_BASE_URL` is already there too, at its production value for the
   integration runs, and the seeder deliberately reads *that* one never — its
   estate comes from the two pins alone. One address per
   side: both store halves are fixed segments beneath it
   (`fedcourtsai.paths`), so a side cannot pair one estate's index with
   another's content store.
   Values stay out of git, as the production ones do. The source pin lives on
   the environment rather than the repository because environment values are
   the one slot nothing can shadow — and it joins any store-rotation
   checklist: a rotation that moves the production estate must move this pin
   with it, or the lane seeds from whatever the old bucket still resolves to
   — the census's source-blob line (step 6) is where that staleness shows.
   Type it carefully: the pin is also what the rail refuses to write to,
   so a mis-set pin re-bases the local check with it — IAM, read-only on
   production, is what keeps a typo harmless rather than the rail.
5. **Point the `staging` environment at the staging corpus.** Set its
   `CORPUS_BASE_URL` to the staging estate and `FEDCOURTS_CORPUS_POINTER` to
   the pointer JSON the seed's apply run published — the block its step
   summary prints (step 6), copied verbatim. The first names both stores at
   once, and the corpus-split mode follows from the content store it derives
   rather than from a separate switch; the second is what makes the *index*
   half resolvable. A
   consumer otherwise resolves the committed `corpus/corpus.db.ref`, whose
   digest names the production blob, and content addressing means a lean
   slice can never publish under that digest. With both set, the
   integration scenarios and the `run-analytics` and `summarize` rehearsals
   dispatched from `staging` run split-on against the
   staging corpus rather than production's (the two lanes' corpus jobs
   forward the pointer fenced off `main`, so for them a stray wider-scoped
   value is inert on `prod`-bound runs by construction; the warning below
   still binds for the scenarios).

   **Set both on the `staging` environment only** — never repository- or
   organization-wide. `vars` resolves environment first and falls back to the
   repository and organization, and the scenario job's environment is
   branch-resolved, so a repository-level pointer reaches `prod`-bound
   dispatches too. Most such mistakes are loud (a staging digest against the
   production bucket is a missing key), but one is silent: a pointer naming a
   *stale production* digest resolves cleanly, because the remote is add-only
   and still holds it — every production scenario would then certify the
   seams against an old corpus and pass.

   **Only these names are read.** Every corpus-reading job addresses its
   estate with the base URL alone, and the mode is a consequence of the
   content store that address derives — no workflow forwards a per-half store
   address or a split-mode variable, so a variable of either kind sitting on
   an environment is inert: `Settings` never sees it. Removing one is
   housekeeping, not a functional step.

   **The refresh lane never receives the pointer, and the command enforces
   it.** Its source is production's index, which is exactly what the
   committed pointer names, so `staging-corpus-refresh` forwards no pointer
   and `corpus-seed-slice` refuses to run while the pointer override is set
   anywhere in its environment. An override asks the index read for another
   blob than the pin's committed pointer — against the pinned production
   remote a staging pointer is a missing key, not a mis-read — and a command
   whose correctness depends on which blob it saw does not run under one;
   the refusal names the cause where the missing key would not.

   **Order this after the override is live on the ref the scenarios run
   from.** An environment carrying the pointer variable while the running
   code ignores it has repointed the store address without repointing the
   pointer — exactly the failing state the variable exists to prevent. A
   dispatch runs the dispatched ref's own code, and only `staging`-ref
   dispatches bind this environment, so the condition is that `staging`
   carries the override — not that it has been promoted. (Requiring a
   promotion would invert the order the gate itself depends on: staging
   integration runs are the freshness evidence a promotion is granted on.)
   Confirm rather than assume:

   ```bash
   git fetch origin staging
   git grep -q corpus_pointer origin/staging -- src/fedcourtsai/config.py \
     && echo "override live on staging"
   ```

   The reverse order is safe: the override is inert until a variable sets it,
   so the code may land arbitrarily far ahead of this step.

   **Re-set the pointer variable after every re-seed.** The published digest
   changes with the slice's contents, and a stale pointer names a blob the
   remote still holds (the remote is add-only), so the scenarios would go on
   reading the *previous* slice — green, and wrong. The apply run's summary
   prints the value to copy — the JSON object inside the fenced block, not
   the fence. It is pretty-printed: paste it whole, newlines included.
   Nothing interpolates it into a shell — it travels as an environment
   mapping and as a composite input — so its shape is inert, and a compacted
   single line resolves identically if that is easier to handle.

   **The developer shell needs the same re-set.** Its half of the pointer is
   a user-scoped Codespaces secret rather than an environment variable
   ([data-pipeline.md](data-pipeline.md)'s *Developer access*), and it goes
   stale on a re-seed for the identical reason — reading the previous slice,
   green and wrong.

   Two further consequences to accept deliberately: the production
   **read-only** role that the `staging` environment binds must be able
   to read and list the staging pair (the read-side extension below, which may
   land at any time and is already absorbed if it landed early), and a
   staging-head preflight from then on certifies
   the seams against a real but *small* corpus — real shapes, not production's
   volume.
6. **Accept it.** The first half is runnable as soon as steps 1-4 are done; the
   second waits on step 5.

   *Runnable today.* Dispatch the refresh **from the `staging` ref** — the
   environment accepts no other, so a dispatch from `main` is refused at its
   deployment-branch gate before any step runs:

   ```bash
   gh workflow run staging-corpus-refresh.yml --ref staging \
     -f dockets="$(printf 'scotus/74112233\nscotus/74112234\n')"
   # read the census off the run summary, then:
   gh workflow run staging-corpus-refresh.yml --ref staging \
     -f dockets="$(printf 'scotus/74112233\nscotus/74112234\n')" -f apply=true
   ```

   **The observable is the apply run's step summary**: a per-case census (rows,
   events, snapshots, documents, objects, and the source index blob's
   resolved key and size — the pin's value at this run, which is where a
   stale source pin shows) plus the published-pointer JSON
   block. Both present, with the case counts you asked for, is the acceptance
   available today — it proves the role, the environment, the variables, and
   both destination stores are provisioned and writable.

   *After step 5.* Then:

   ```bash
   gh workflow run integration-test.yml --ref staging -f scenario=stub-cascade
   ```

   **`docket` stays empty.** The dispatch resolves its own case at run time, on
   this pair as on production. The resolver's primary candidate window is driven
   from the blob's snapshot index, which a slice seeded split-on does not have —
   its snapshots live in the content store — so a second, explicitly bounded
   window answers there instead: the still-predictable cases the index does
   carry, with content-store snapshot presence probed per candidate. The screens
   are the same ones the primary window applies, so the case it hands over
   already meets the contract (an open event, a snapshot in the store, and a
   genuinely undisposed posture for the provisioning guard), and the plan job
   echoes it to the run summary.

   Pinning stays available as an override — `-f court=scotus -f
   docket=<slice member>` — for aiming a dispatch at one particular case. A
   pinned case must meet that contract by hand; the apply run's per-case census
   lists the slice's cases with their row/event/snapshot/document counts, so it
   narrows the field to cases carrying events and snapshots, and whether one is
   *open* and *undisposed* is a `fedcourts query` against the pair.

   Green there is the full acceptance — provision → predict → validate over a
   real, split-on corpus that no production credential was involved in writing.

**One read-side extension sits outside the lane's ordering**: extend the
**read-only** role's policy — the role Codespaces assumes and the integration
scenarios bind — with the same read + list statements on the staging pair,
mirrored from its production statements (where the explicit write/delete deny
names resources, the staging pair joins that list too). The refresh lane does
not need it; two consumers do. It serves the maintainer's developer reads of
the pair from Codespaces ([data-pipeline.md](data-pipeline.md)'s *Developer
access*; neither developer IAM user is extended, so the system's static AWS
credentials stay scoped to production), and step 5
requires it for the repointed scenarios — landing it early turns a step-5
prerequisite into a done item. It stays inside step 1's "no wider read
principal than production's": the widening lands on production's existing
reader principal, not a new one. And no trust statement changes, only the
permission policy — Codespaces reaches the role by STS from the Identity
Center profile, and the CI readers bind it through the OIDC trust that
already names `prod` and `staging`.

**How a consumer resolves the staging index.** A corpus consumer resolves the
**committed** `corpus/corpus.db.ref` pointer, which carries the digest and size
of the *production* blob — content addressing means a lean slice can never
publish under the same key, so a consumer pointed at the staging remote alone
would resolve a key that bucket does not hold. The pointer is therefore
supplied **out of band**, the way the remote URL already is: an environment
variable carrying the published pointer JSON verbatim, which read paths prefer
over the committed file. `integration-test.yml` forwards it job-wide beside the
estate's base URL — and explicitly into the corpus sidecar,
whose separate process resolves its own connection — so the environment a
dispatch resolves supplies both halves of the read configuration;
`scripts/corpus-env` does the same for a developer shell
([data-pipeline.md](data-pipeline.md)'s *Developer access*). The seeder renders
the pointer it published into the apply run's summary, which is the value both
consumers take.

Three properties make this safe to prefer over a committed file. It passes the
committed pointer's exact validation, the key↔digest binding included, so it
can only ever select an already-published immutable blob and never route a
reader to bytes its checksum does not vouch for. It is read-only: writers never
honor it, and `corpus-push` refuses to run while it is set, so the committed
pointer stays the sole pre-registration record and `main` carries exactly one
corpus digest. And unset — the production lane — reads as "the committed
pointer, unchanged", so the default path is untouched.
