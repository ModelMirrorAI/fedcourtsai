# Testing

How the project is tested, and how to exercise the parts that normally only run in
GitHub Actions. The guiding split mirrors the rest of the architecture: the
**deterministic core** is ordinary library code, tested exhaustively offline; the
**agentic stages** delegate judgment to coding agents inside workflows, and the job
of the local harness is to make everything *around* that judgment runnable without
a CI round-trip.

For where these commands fit the pipeline, see [pipeline.md](pipeline.md); for
the change workflow every contributor follows, see [AGENTS.md](../AGENTS.md).

## The local gate

The gate is the contract: "passes the local gate" and "green CI" mean the same
thing, because [`ci.yml`](../.github/workflows/ci.yml) and the local gate invoke
the same script — [`scripts/gate.sh`](../scripts/gate.sh), the single definition of
what the gate runs (stages and usage: [AGENTS.md](../AGENTS.md)). That holds for a
code change; a data-only or docs-only change runs a subset of the stages in CI
([The CI lanes](#the-ci-lanes-what-a-data-only-or-docs-only-change-runs)). It
needs nothing secret.

The `test` stage includes an offline **stub-cascade smoke** (`tests/test_cascade_smoke.py`):
it drives provision → predict → evaluate (blinded, then un-aliased) → `validate` over the fixture corpus with no
network, so a broken predict/evaluate cell fails in the gate in seconds. It covers every
predicted stage — a cert petition, and the opt-in CVSG docket whose later-moment cert
cell answers the same `cert-v3` claim set; the fixture's substantive stay application,
whose interim cell answers the four `interim-v3` binary claims and carries a Brier score but no
segment baseline; and its granted docket,
whose merits cell carries a judgment with its mandatory vote block, the one declared
`merits-v2` binary claim with its two authorship distributions, and the two declared `semantic-v1` propositions its grader answers
entirely with the availability mask (the fixture corpus holds no opinion body). Each non-cert cell lands in the leaderboard's own unranked stage block
rather than the ranked cert board, and the later-moment cert cell likewise aggregates
into its own `cert@cvsg` block. One further round drives the evaluate lane's own
**backlog derivation** rather than a named case list: it predicts with the judges
held off, derives the
matrix from the evaluate backlog (`evaluate-matrix` with no `--body-file`, as the
plan job does), grades the cells that derivation planned, and requires the
re-derivation to come back empty — the backlog drained, which is the lane's resting
state. Run them all with `uv run pytest -k cascade_smoke`.

The `test` stage runs the suite **in parallel**, one `pytest-xdist` worker per
available CPU. No test depends on state another test left behind: the process-wide
caches are reset per test by autouse fixtures in `tests/conftest.py`, and everything
else a test needs — corpus, data root, working directory, environment — it builds for
itself under `tmp_path` and `monkeypatch`. So a test may land on any worker. The stage
distributes with xdist's `loadgroup`, which spreads per test as the default `load`
does and additionally honours `@pytest.mark.xdist_group`, so a test that ever does
need to run beside its siblings on one worker can say so where it lives instead of
needing the gate changed underneath it. Coverage is unaffected: under `GATE_COV=1`
each worker measures its own slice and pytest-cov combines them into the single
`.coverage` file the CI job's summary step reads. CI measures coverage on a push
to `main` only: the figure is reported in the job summary, never gated on, so a
PR's test step runs without it. The stage measures through
Python's `sys.monitoring` (`COVERAGE_CORE=sysmon`) rather than coverage.py's
default C tracer, which cuts most of coverage's overhead for the same line-coverage
result. What sysmon cannot do on 3.12 — branch coverage, dynamic contexts,
non-thread concurrency — is not configured; configuring one makes coverage warn
and fall back to the C tracer, so the gate slows rather than fails. Set `COVERAGE_CORE` to override the core for a comparison run.

Parallel workers are the wrong shape for debugging one failure — a worker has no
terminal for `breakpoint()`, and output from several interleaves — so the worker count
is overridable, and `1` drops xdist entirely:

```bash
GATE_TEST_WORKERS=1 scripts/gate.sh test   # serial, debuggable
GATE_TEST_WORKERS=4 scripts/gate.sh test   # pin the count instead of per-core
uv run pytest tests/test_salience.py       # a bare pytest run is serial anyway
```

A test that fails only under parallelism is a test leaking state, not a reason to
serialize it: give it its own `tmp_path` root rather than a shared one. An
`xdist_group` mark is for the case isolation cannot reach — a genuinely external
shared resource — and carries the reason in a comment beside it. The suite needs
none today.

If you changed the pydantic models, the `schemas` stage regenerates the exported
schemas and fails on drift — so regenerate and commit them in the same change.

Run it all in the included devcontainer (`.devcontainer/`) or any environment with
[uv](https://docs.astral.sh/uv/).

### The CI lanes: what a data-only or docs-only change runs

CI's `gate` job does not run every stage for every change. The step after
checkout runs [`scripts/ci_lane.py`](../scripts/ci_lane.py), which classifies
the change and names a lane, and the stages that change cannot affect are
skipped:

| Lane | Every changed path is… | lint, types, test, coverage summary (push only) | lane tests | data, schemas |
| --- | --- | --- | --- | --- |
| `data` | under `data/` (but not an agent instruction file), or the corpus pointer `corpus/corpus.db.ref` | skipped | `scripts/gate.sh data-tests` | run |
| `docs` | `*.md`, `*.png` or `*.svg` under `docs/`; a top-level `*.md` **except** `SECURITY.md` and any agent instruction file; `metrics/README.md`; `corpus/README.md`; or `CITATION.cff` | skipped | `scripts/gate.sh docs-tests` | run |
| `code` | anything else — and every doubt | run | — | run |

The exceptions are not prose. `SECURITY.md` is the security policy. And a
path that names an agent instruction, context or config file or directory —
`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `MEMORY.md`, `.claude/` and the rest of
the path jail's set (`fedcourtsai.collect.AGENT_CONTEXT_FILENAMES` /
`AGENT_CONFIG_DIRS`, which `ci_lane.py` copies and a test pins equal) — is
`code` at any depth, under `data/` and `docs/` included, because coding agents
and cells read it as instructions. A change to one runs the full gate.

The lanes are allow-lists and every doubt lands on `code`: an empty diff, a
mixed diff (a data file beside a source file, or data beside prose), a path the
script does not recognise, a symlink or submodule entry, and a diff it cannot
compute. Prompts, configs, schemas, workflows, scripts, tests and source are
never data or prose, whatever their extension. The diff is the one the gate
actually tests: on a pull request, the merge ref against its first parent (the
base tip it was computed against); on a push, the pushed commit against the
prior tip, which the script accepts only when the prior tip is the commit's
first parent — a single commit or a merged PR, the shape of the writer lanes'
pushes. A multi-commit push, a branch creation, or a force push runs the full
gate.

The classifier that runs is the **base's** copy — `HEAD^1`'s
`scripts/ci_lane.py` — never the change's own, so a change cannot grade itself
into a lighter lane. An edit to the classifier is itself `code`, and so gets
the full gate under the trusted version; a base without the file, or a base
copy that fails, runs the full gate. Only the classifier is the base's: the
lane step itself is the change's own `ci.yml`, so an edit to the step is a
workflow change, which runs the full gate and waits for the maintainer.

A skipped step still lets the job conclude, so `gate` reports in every lane
and the required check is satisfied without a trigger-level `paths:` filter
(which would leave the context unproduced and hang the PR). That is also why
the lane is a step inside `gate` rather than a job before it: a job whose
prerequisite fails is *skipped*, and a skipped `gate` would pass. Every
skipping condition compares with `!=` against a named lane, so a missing
output runs the stage.

**The lane tests.** Some tests read the committed tree itself — the committed
data a test validates, a tripwire that walks the checkout. A change to those
files can fail those tests, so the `data` and `docs` lanes run the tests that
open them: each lane runs the tests carrying its own mark, `reads_data` or
`reads_docs`. The marks are kept
in step by an executed check rather than by review:
[`tests/lane_guard.py`](../tests/lane_guard.py) installs an audit hook on the
`open` and directory-listing events each test raises, and the full suite —
which every code change runs — fails any test it sees open a lane's files
without that lane's mark, and fails collection when a module reads one at
import time without every test in it marked. The file-to-lane mapping is
`ci_lane.py`'s own, imported by the guard, so the lanes and the guard cannot
disagree.

The guard has blind spots, and each one has a rule:

- **A subprocess's reads** raise no event in the test's process. A test that
  shells out to something reading a lane file marks itself by hand.
- **Existence and metadata checks** — `Path.exists()`, `is_file()`,
  `os.stat()` — raise no audit event. A test whose verdict depends on whether a
  lane file exists, rather than on its content, marks itself by hand.
- **Reads through a module- or session-scoped fixture or a cache** are charged
  to whichever test first triggers them — under xdist, a different test on
  each worker, and nondeterministically. A module whose fixture or cache reads
  a lane file marks the whole module with `pytestmark`.
- **Security tripwires over `data/`** (a test that asserts nothing dangerous is
  committed there) are marked by hand, whatever the guard sees. The agent
  instruction files they look for already make a change `code`, so the mark
  is the second line, for whatever a tripwire checks beyond those names.

```bash
python3 scripts/ci_lane.py --event pull_request   # classify a merge-ref checkout
scripts/gate.sh data-tests                          # what the data lane runs in place of test
scripts/gate.sh docs-tests                          # what the docs lane runs in place of test
```

## What's covered where

**The deterministic core** — schemas and ids/paths, the registry and matrix
builders, corpus ingestion, retrieval, validation, and the back-test harness — is
plain Python under `pytest`, using `tmp_path` and in-memory corpus seeding. This is
the bulk of the codebase and it is fully testable offline. The
[`Backtester`](data-pipeline.md) seam is the model to imitate: its reference
predictors (`ConstantBacktester`, `PriorVoteBacktester`) run with no model and no
network, so the scoring metric is real in a unit test.

**The agentic stages** — `run-predict` and `run-evaluate` —
are the gap. They invoke a coding agent (`anthropics/claude-code-action` and the
Codex equivalent) *inside the workflow*, so without a harness the only feedback on a
change to a prompt, the snapshot provisioning, or a finalize step is "open a PR,
have a maintainer dispatch the lane and release the `review` hold, wait for
Actions, read the logs" — slow, token-spending, and human-gated.

**Infra-bound integration** — the live CourtListener REST API, the corpus pull
from S3 over OIDC, the GitHub App token, issue comments — is deliberately
*not* part of the fast loop. It is exercised by dedicated paths and occasional
manual workflow dispatch, never on every iteration.

That infrastructure has a dedicated path:
[`integration-test.yml`](../.github/workflows/integration-test.yml) (manual
dispatch plus one daily canary, read-only role — collect binds no environment
and no role at all, and the labeler smoke binds an environment but assumes no
role — side-effect
free) runs one
scenario per dispatch, or one of four whole-suite selections. `scenario=gate`
is the promotion gate's whole required suite as one run (every required
scenario, with engine-smoke and engine-actions-smoke once per engine each, so
three cells' token spend plus three boot probes; collect rides the run as its
own environment-free job beside the matrix). `scenario=offline-gate` is that
suite minus the six token-spending engine legs; the jobs that remain are
identical, environment binding included, and the run is token-free end to end.
`scenario=all` is every scenario the workflow offers — `gate` plus the
dispatch-only repro leg and labeler smoke — and
`scenario=all-offline` every token-free one. Only the two gate selections are
promotion evidence; `all` and `all-offline` answer whether everything the
workflow offers still runs, and their titles satisfy nothing (the table in
*`integration-test` — the infrastructure preflight* in [pipeline.md](pipeline.md) maps all four).
**`offline-gate` is the dispatch default** — an unqualified `gh workflow run
integration-test.yml --ref staging` runs it — so spending model tokens takes a
typed `-f scenario=gate` (or `all`), which a promotion pays once per batch at
the head it will promote (*Promotion: staging → main* in
[pipeline.md](pipeline.md)). The promotion train dispatches exactly that: one
`gate` run per frozen `promote/<date>` candidate that can reach a cell
(`offline-gate` for one `main`'s `scripts/cell_reach.py` calls cell-inert),
dispatched once and never re-dispatched — a failed one is reported on the
candidate for the maintainer to re-run or close — so a candidate costs at most
one paid suite. That default is a spend
decision as much as a safety
one: a paid `scenario=gate` spends three real cells plus the boot probes,
about $1.90 a run as `fedcourts off-ledger-spend-report` measures it (an
`all` run adds an evaluate cell and the labeler's cents), and at the measured
cadence of about 1.4 paid suites a promotion batch that is roughly $80 a
month. The cadence is re-measured from `gh run list --workflow
integration-test.yml` filtered to titles beginning `integration-test: gate @`
or `integration-test: all @` (both paid suites), against `git tag -l
'promotion/*'` over the same window. The default changes what an unqualified dispatch
runs and nothing about what the gate accepts: an `offline-gate` title is minted
only by a run that really ran that suite, and it counts as whole-suite
evidence only under the engine-smoke skip.

The **canary** is the workflow's one scheduled arm (11:53 UTC daily): the three
`engine-actions-smoke` legs and nothing else, so a provider-side or action-side
flip between promotions is found by a cron rather than by the next paid round.
It runs from `main` and binds `prod`, and its run title carries no
`<scenario> / <engine>` pair — three independent reasons it can never satisfy
the promotion gate's freshness match for legs a promotion has not paid for.
GitHub cron is best-effort and drops runs under load, so a missed day is
tolerable by design: the canary shortens the window between a flip and its
discovery, and the gate, not the canary, is what stands between a broken
invocation and `main`.

The corpus-reading scenarios all run on **one case, settled once** by the
`plan` job before the matrix fans out. Left at its empty default, the `docket`
input means *resolve one*: `fedcourts corpus-integration-case` reads whichever
corpus this dispatch's environment serves and returns the first
snapshot-bearing, in-scope, still-predictable case — the shape every leg needs,
asked of the same record gate the provisioning guard applies. That is what a
static default cannot be, since each deployment environment resolves its own
corpus pair (a case in the production corpus is absent from the lean staging
one) and any case drifts out of shape as its docket resolves. The resolution is
echoed to the run summary, so a run always names its subject, and a corpus with
no usable case fails the plan job — before the engine-smoke legs spend
anything.

The primary candidate window is driven from the **blob's** snapshot index,
which is what bounds it, so a pair whose blob carries no snapshot rows leaves it
empty — a slice written *entirely* split-on is exactly that, the staging pair
included ([cli.md](cli.md)'s `corpus-integration-case` row has the full rule).
There a **second window** answers instead: the same still-predictable rows out
of the index, in the same order, with content-store snapshot presence probed per
candidate (a key listing, no payload fetch). Same screens either way, so a
staging-ref dispatch self-resolves exactly as a `main` one does, and the run
summary names which window answered. That window is not self-bounding, so it
stops at a stated candidate count and refuses loudly, naming both windows.

A non-empty `docket` pins a case instead and skips the resolver. It stays an
override, never a requirement: for aiming a dispatch at one particular case, or
for a corpus neither window can answer out of. Any refusal is immediate — the
plan job, before any leg runs.

`ranged-reads` is the tested `fedcourts corpus-integration-check`
read set — a point lookup, a priors retrieval, a snapshot provisioning —
against the real remote blob for that case, asserting every read comes back
non-empty, reporting per-read GET/byte counters to the run summary, and
exiting non-zero on a blown wall-clock budget. `corpus-service` launches the
same corpus sidecar composite the cell workflows use — with the same corpus
base URL, so the sidecar hydrates from the content store that address derives
exactly as the fleet's does — and probes it through the exact CLI
surface a cell retrieves with. `stub-cascade` first runs the production
`provision-snapshot --mode forward --refuse-terminal` command against the
settled case in an isolated data root, failing the leg on a refusal (the same
command is `continue-on-error` in run-predict, so this is where a guard
drifting to always-refuse surfaces; the case must be genuinely
open — snapshot non-terminal, corpus event unresolved, row undecided, no
committed outcome — since the guard reads the record as well as the snapshot,
which is exactly the gate the resolver asks on the dispatcher's behalf, and the
obligation a pinned case carries by hand), then runs one offline stub
`local-cascade` cell over the ranged
backend, covering provisioning end to end — under the same `--require-record`
the engine smoke passes, so the token-free leg arms the same record seam and
refusal the paid one does. `mcp-sidecar` launches the same
CourtListener MCP sidecar composite the
cell workflows use, deliberately without its optional token input, and runs
the tested `fedcourts mcp-integration-check` client against it (initialize +
tools/list, failing unless the handshake completes and tools are advertised).
The same launch starts the web search sidecar, with the search provider's key
where the run's environment holds one, and the client's second pass
(`--server websearch`) sends one search through it: the one place the request
this repository builds meets the provider before a production cell does, on
`staging` as on `prod`. That pass is red when the provider refuses the request
or returns nothing, and green with a warning, having verified nothing, when
the environment holds no key or the provider is down.
That pass also fails unless the search tool is advertised so that a headless
Codex cell runs it unasked: such a cell is refused any MCP tool it would have
to ask approval for, before the call reaches the server, so a tool that lost
its read-only mark would be offered to every Codex cell and usable by none.
`collect` exercises the `collect-run` composite — the single writer for a
predict/evaluate run's agent output — against synthetic stamped cells the job
itself builds from the fixture corpus and uploads to its own run: a `gh` shim
forces one artifact's download to fail and stubs every PR surface, and a git
URL rewrite diverts the branch push to a runner-local scratch remote, so the
scenario asserts collect's whole durability contract (a transfer loss costs
one cell and not the run; the plan names the lost artifact and the
queued-cell census the never-uploaded cell, and both withhold the
trigger-issue close; the salvage cell
rides the draft; a rerun updates in place) with no App token, no PR, and no
matrix spend. It is the one scenario whose job binds no deployment
environment at all — it needs no role variables and no secret — so it is the
one scenario no deployment-branch policy can ever refuse, and a dispatch from
any branch runs it to completion.
`qp-topic` drives the shared `qp-topic-measure` composite — the post-label
half of the paid labeling run: the no-output guard, the `fedcourts qp-topics`
publication gate, and the publish-and-validate path — over canned inputs built
from the committed reference set: a labeler that wrote nothing and one that
drifted below the agreement gate must both fail without publishing, and a
faithful one must publish an artifact covering the whole reference set.
Token-free and credential-free; the extract and the model call stay uncovered
*by this scenario* by design — the extract is a corpus read, so it is pinned in
the unit suite instead (scope, the `--all` measurement form and its flat row
ceiling, the content-store path under the split, and the batch derivation the
scoped form cuts — determinism under a shuffled frame, the reference
force-include, the stratified fill's proportions, exclusion of already-published
rows, a frame clearing over repeated dispatches without relabeling a row, and
the converged and under-coverage refusals — all over corpora and frames built in
`tmp_path`), and the model call is exactly what `run-analytics` pays for.
`engine-smoke` is the first of the four token-spending scenario classes: a single
real-engine
predictor cell (the `engine` input picks which — a `gate` or `all` dispatch ignores it
and runs one smoke per engine; one predict cell's spend
against the run's open-event case — a resolved event also replays
evaluator cells) driven through `local-cascade` with the agent's retrieval on the
service sidecar and the cascade's own provisioning reads pinned to `ranged`
via `--corpus-backend` — the full production cell posture, including each
engine's real sandbox semantics, which is exactly the layer an engine-level
integration break (a sandbox denying localhost, a CLI behavior change) hides
in. The posture includes the cell's **record**, because a cell's posture is its
inputs: the cascade provisions the snapshot placed at the event's declared
moment, the `context.json` freezing the cell's mode, band and cutoff, and the
documents cut with the snapshot and passed through the contact-detail scrubs —
through the same placement and record writer `provision-snapshot` uses for a
live cell. A regression that breaks that write reddens this leg instead of
surfacing in a paid production cell; one that changes what is written — a
wrong band or cutoff, an over-inclusive document selector, a scrub that
withholds nothing — stays green, because the ledger check skips the gitignored
`record/`, and shows only in the leg's `provisioned:` lines (the unit suite pins
those rules). The moment cut runs too wherever the settled case carries an event
whose opening date is its declared moment (a cert petition baseline's opening
date is docketing rather than its moment, so that target takes no cut).
Every predict target is placed before the first cell runs, so a target the
cascade cannot place (an interim arrival whose opening entry has no anchor) or a
document kind that cannot name a file refuses the run before any token is spent.
`--require-record` adds the one case the cascade would otherwise run through
silently — an estate holding no snapshot for the case the plan job settled — so
an unprovisioned run fails rather than certifying a posture it never ran in. The
leg's evidence for all of this is the `CascadeReport` block it appends to the
run summary, which carries a `provisioned:` line per provisioning — role,
event, mode, provenance, cutoff, document count, and the document kinds the cell
was owed but the content store does not hold (`unheld:`), so a slice seeded
before a filing was fetched shows as a gap in the summary rather than only in
the agent's flags. It also marks a cell `run-predict` would never mint: an open
event the predict fan-out would not forecast, such as a distribution cell whose
conference has sat. That cell's record is placed after its moment closed, so it
is not the production posture the leg certifies. Per provisioning rather than
per run, because the record on disk at the end is the last provisioning's: on a
case carrying a resolved event as well as an open one the evaluate half
re-provisions last, and its uncut record says nothing about how the
forecasters were placed.

The leg's cell follows the settled case's court. `scotus` runs the engine's
baseline predictor. Any other court makes the leg a **trial rehearsal**: the
dispatch pins a district docket a prediction slice lists and names one trial
event, the leg runs the engine's trial predictor (`<engine>-trial`) under
`local-cascade --rehearse-trial`, and the cascade plans that event in the run
with the watchlist pass's own reader, provisions the forward trial record
(`record/trial.json` included) and runs one predict cell on the trial prompt.
The corpus is only read, so the event exists in the runner's checkout alone.
A rehearsal is the one way a real engine runs a slice cell before the pass has
written an event. It differs from a `run-predict` trial cell in what the
paragraph below lists and in three further ways: the event is the pass's plan
for the later of today and the switch-on day rather than a stored row, and
`record/trial.json` is read as of that same day, so a briefing deadline
between today and it counts as passed; the
codex leg alone has the CourtListener MCP surface; and the cell runs without
the forward gate's ten-day bound on how long ago the docket was read or its
check for a committed outcome.

What the leg still does not reach, each covered somewhere else: the **invocation
block** (`engine-actions-smoke`'s whole subject, below), the **post-agent harness
steps** — `stamp-cell` and collect, which the local cascade path does not run
([process-version.md](process-version.md)) — the provisioning command's own
**forward gate**, which `stub-cascade` exercises directly above, its **staleness
bound**, pinned in the unit suite, and, except on the codex leg, the
**CourtListener MCP surface**.

Its codex leg additionally wires the CourtListener MCP sidecar and the
generated client config the live cells get, and uploads the cell's rollout
distilled to item shapes alone (`fedcourts codex-item-shapes` — types and key
names, never a value, with the key screen's residual and the shape cap stated
in [cli.md](cli.md), so the artifact is publishable where the transcript is
not): the retrieval parser keys on those shapes, an unrecognized one reads
exactly like a cell that called nothing, and a real transcript is the only
thing that separates the two. That distinction is why the distillation is
worth uploading at all — under code mode a manifest call is not an item but a
call written inside a freeform call's own source, so what the parser must key
on is a shape no item census would have revealed. Those code-mode literals —
the freeform `exec` tool, the `tools.` prefix, the lifted builtin names — are
codex's rather than this repository's, so a canary in `tests/test_retrieval.py`
records the codex version they were confirmed at, fails when any pin under
`.github/` names another version or a codex-action step runs unpinned, and
names what to re-check before moving it — this artifact included. Read the artifact against the environment the
dispatch bound: where that environment carries no CourtListener token the
sidecar runs token-free, the handshake and tool listing still succeed, and
tool *calls* error — the shapes are then an errored call's, which still
answers the question, but only a token-bearing dispatch also shows a settled
one. The job log's sidecar replay is the second witness either way: requests there
against a distillation carrying `custom_tool_call` items and no
`mcp_tool_call` / `mcp_call` ones is code mode working as designed — the
manifest calls are lifted from the freeform call's source, not from an
MCP-shaped item, which code mode never emits. No requests at all is the engine
never reaching the sidecar — a decline, or a sidecar that never came up, since
health is warn-only on this leg. Observation, not a gate — the leg's verdict is
still the cell's.

`engine-actions-smoke` is the second, and it answers the question the engine
smoke cannot. That leg drives the bare CLI through the tested runner seam,
while a production cell reaches its engine through an **invocation block** —
`claude-code-action` and `codex-action` at pinned shas, and for gemini the CLI
step `run-predict` writes out (that engine has no pinned action: the upstream
one `uses:` unpinned actions the org's SHA-pinning policy rejects). A refusal
raised in an action's own validation layer fires *before any model call*, so
the runner-driven smoke passes it unseen and it surfaces first in a paid
production cell. An action version bump is the live case: it changes what the
action does with inputs the cells have always sent, and nothing else in the
gate executes an action. A static comparison of the invocation surfaces cannot
see that class either — a bump moves every pin consistently, and only running
the action shows what it does with them. So this
scenario sends each engine the cell's own block on a prompt that asks for a
single word and asserts **acceptance** — that the invocation was taken and a
turn completed — never output quality.

It then runs the cells' **capture tail** over the probe's own engine log, so a
bump that changes the log's format reddens the leg (and the next morning's
canary) instead of silently costing every cell its harness-owned artifacts.
After a cell, `record-usage` and `record-retrieval` parse the engine log into
`usage.json` and `retrieval_log.json`, best-effort, so a parse that stopped
matching would ship cells without them and stay green. The leg runs the same
two commands with the cells' flags and engine-to-log mapping — claude's
execution file, codex's session rollout, gemini's telemetry log (the file the
cells read, not the CLI's JSON result) — into a scratch data root under the
runner temp dir, and fails unless usage parses to non-zero input (cache reads
and writes included) and output tokens, `record-retrieval --strict` finds the log in the shape the parsers
walk, and `validate` passes exactly the two artifacts. The probe calls no tools,
so an empty transcript is the expected one: the leg asserts the parse, never a
call count, and the strict check's screen for tool-shaped items it cannot read
has nothing to screen on this leg — what it certifies is the structural half
(the records decode, and the path each parser walks is present; see
`record-retrieval` in [cli.md](cli.md)). The step spends no model tokens, and
no GitHub token reaches either command, so claude's job-token deviation below
does not bear on it.

`engine-tool-smoke` asks the question that parse cannot: whether the engine
can still **reach** each kind of tool through the cells' invocation. It runs
the same blocks and the same capture tail on a prompt that asks for one
search through the manifest's web search server (launched for this scenario
with no date bound, since the probe forecasts nothing), one CourtListener
search and one shell command running `fedcourts query`, then fails naming any tool family the captured retrieval log holds no
call in, a call logged as an error not counting (`tool-probe-check`). A
manifest call, the search and the CourtListener one alike, is counted only
where its answer reached the log. For Codex it is read from the
engine's own record of settling the call: a call the engine refused to
dispatch is an error, and where the rollout carries no such record the call
site lifted from the program is `unobserved` and is not a reach either. The verdict is the harness's reading of the
engine log, never the model's account of what it called. It is dispatch-only
and outside the gate suite, because red is its finding; and because its agent
reads search results, its legs refuse any environment but `prod` (the
tool-probe paragraph under *The `prod` environment* in
[security.md](security.md)), so it is dispatched from `main`.

One boot probe per engine, per leg — one a
day per engine on the canary, on the order of fifteen cents an engine, so a couple
of hundred dollars a year at three engines and linear in engine count. The
probe's `usage.json` lands in that scratch root and is discarded with the
runner, so the spend sits outside the ex-post backstop and is bounded by the
cadence instead. The fidelity of the
blocks is the whole claim, so the codex one is held in lockstep with both cell
workflows' by a test, and the two deliberate deviations — the kickoff prompt,
and handing claude the job's read-capped token instead of minting the cells'
App token — are marked in the workflow where they are made. Each probe also
runs inside the cells' **engine-deadline bracket**: the same watchdog script,
armed the same way from the job's `ENGINE_DEADLINE_MINUTES` (the probe's own
13 minutes on this leg, so the watchdog fires at the probe's ten-minute
budget), with every probe step's `timeout-minutes` reading that
value. So a required leg of the promotion gate arms and disarms the deadline on
all three engines' real invocation blocks, and its step summary says so per
engine — `engine deadline armed (<engine>): …` and then `disarmed before it was
reached`, or the marker the watchdog left. The codex probe's account setup also
boots the cell's sandbox once before the turn, as the cells' own setup does
(*Engine CLI updates* in [pipeline.md](pipeline.md)).

`qp-labeler-smoke` extends the actions-smoke doctrine to the one invocation
block the engine legs cannot cover: the qp-topic labeler's, which is not a
cell's — a pinned CLI handed to the action, a bubblewrap/socat sandbox with
the subprocess env scrub, the scrub-hardened `default` permission mode with
its explicit Write/Edit grant in a checkout that is read-only
by contract, its denial by name of the shell, the delegation tools and the
web tools, and a single `--add-dir` grant. The leg sends that block, held
in lockstep with `run-analytics`'s labeling job by a workflow-shape test, a
five-row synthetic extract — invented question texts, so no stored petition
text reaches the runner — and asserts the declared output exists, parses
against the vocabulary, and joins back to the extract row for row; which
label the model picked is deliberately not read, so the leg gates the
posture and never model behaviour. It runs as its own job because the
credential shape is part of that posture (no cloud credential, and an
id-token that names only the Claude-only environment — stricter than a cell),
SPENDS MODEL TOKENS (cents at the labeler's default tier, on the dispatching
environment's own workspace), and on any surviving
outcome digests
the error tool results from the execution file into the job log — a clean
run's zero line is itself evidence, and a failing run's digest is what makes
a labeler permission regression diagnosable from one staging dispatch (the
paid lane's `qp-label-transcript` artifact stays the first read for a
production failure; the smoke is how the failure is reproduced and iterated
on without paying for batches). It also rehearses that lane's progress
capture, which is the half the transcript cannot cover: the label-line count
reaches the job summary and the labels file itself is uploaded as `qp-labels`
on any surviving outcome the containment check below passes, so a cap-killed
labeling step — which writes no execution file — still says how far it got.
The smoke publishes that file behind a containment grep for the shapes of the
federated labeler's exchanged tokens, run off a PATH pinned to root-owned
directories, rather than the paid lane's fresh-checkout scanner: building that
scanner is precisely how the paid lane avoids running the agent's own
workspace Python, so replicating it here would invert the control it exists
to be.
Of the whole-suite selections only `all` fans it out.

**The repro family** is the fourth token-spending class, and it exists
because the two engine families above share a blind spot: the resolver
applies no stage screen, but
what it settles on in practice is a cert-stage petition, so a defect keyed on
a *record shape* they never present is invisible to them however green they
run. Each member pins one record to the shape one diagnosed engine defect keys
on and runs a real cell against it, and the leg's own failure is the finding.
`codex-application-repro` is the first: one `codex-judge` evaluate cell —
`run-evaluate`'s codex step, its `with:` block held in lockstep with the cells
by the same test the actions smoke is — against an **application-lane** record,
a SCOTUS interim docket (the `YYAnnn` application-number lane) whose event trio
— motion / order-response-requested / brief-response — is committed here and
whose snapshot and application-kind document the leg provisions at run time,
staged exactly as a production judge cell is (snapshot and documents
provisioned, event materialized, candidates blinded, de-blinding surfaces
hidden). Its provisioning step asserts the application document is actually
there, so a corpus that stopped serving one fails the leg rather than letting
it certify an ordinary record — which also means the leg needs an environment
whose corpus carries the pinned docket, and reads as red when it does not.

Three properties are the family's, not this member's. The record is **pinned in
the scenario's own steps**, not taken from the `court`/`docket` inputs: the
record is what the scenario is, and a dispatcher who could re-point it could
make a red leg mean something else. The bounds are the **cells' own**: the
engine step reads the same 55-minute engine deadline the cell workflows set,
the watchdog fires the cells' margin and completion extension earlier, and the
leg's job cap is the cells' 70 — a workflow-shape test holds the deadline equal across the three, so the
leg can never certify a bound production does not run. What must stay well
inside the job cap is the watchdog, since a job that runs to its cap is
*cancelled* and GitHub drops a cancelled job's logs. The leg arms the
**completion sentinel** too, so on a reproduced hang it is the *reap* that
fires — about five minutes after the cell's last write, the quiescence grace — and its capture, a
process forest and socket table taken while the work is already done, is what
names the holder. Read the markers accordingly: `REAPED` is the defect
reproducing and being handled, while `FIRED` or `STOOD_DOWN` says the completion
set was never satisfied — work still running at the deadline, or a required file
the judge never wrote — which is a finding about the cell rather than about
teardown. `SUSPENDED` is a fourth reading and not a fourth escalation: the
watchdog lost wall clock it did not observe, so it signalled nothing and stood
down. The disarm surfaces it like the others — a warning and a summary note —
and the **bundle** is the evidence (the gaps it lost, the stand-down, and a
process forest taken at the thaw). No marker of an action was written, and none
should have been. The bundle rides the
run's artifact whichever way the leg went, and it is this leg's whole account
of a hang: the rollout stays on the runner, because item shapes are the
`engine-smoke` codex leg's instrument — what they certify is that the
retrieval parser still recognizes the shapes a real transcript carries, which
is a question about the parser rather than about the reap path this leg
presents. The leg reports **two halves separately**, because
the finding is that they can disagree: `outputs:` counts the cell's produced
files against the same `cell-outputs` list the watchdog's sentinel waits on, and
`step:` says whether it concluded on its own, was reaped by the watchdog, or did
not conclude — so a future regression is legible as which half broke. And the
family is **observational and out of the gate** while its defect is open: neither
gate selection fans it out, and it is absent from `REQUIRED_SCENARIOS`, because a
defect reproducing on cue inside `gate` would redden the run the promotion gate
matches on and block the promotion carrying the fix. `all` does run it: an
`all` title is never evidence, so a repro that reddens it blocks nothing. A member whose defect is
closed becomes the regression test that keeps it closed, and joining the
required set is the deliberate maintainer edit described two paragraphs below.

Dispatch a scenario around the changes it guards: **before and after any
change to corpus access** (the read seams, `corpus_ranged`, the sidecar
composites, the blob's physical layout) **or to a corpus-consuming workflow**,
**both engine smokes around any engine CLI version bump (a change to
`engines/<engine>/`, the one pin every cell installs), engine-smoke
around any sandbox/permission/config change, and engine-actions-smoke around
any bump to an engine action, to a cell's `with:` block, or to the codex
permission profile the cells select**,
**collect around any change to the `collect-run` composite or the collect
jobs that call it**, **qp-topic around any change to the `qp-topic-measure`
composite, the labeling job, or the `qp_topics` module — and before any paid
labeling dispatch**, **qp-labeler-smoke around any change to the labeler's
invocation block, its sandbox or CLI install steps, or the labeling prompt —
and to reproduce any labeling run that exited without writing its output,
after that run's own record has been read — its transcript where one exists,
and otherwise the label-line count and the `qp-labels` artifact, which are
what a cap-killed step leaves**, **a repro-family scenario
around any change aimed at the
defect it reproduces, and once after the promotion that carries the fix**, and
as a preflight **before a release dry run** and
**before a prediction freeze** — the moments when a silent read regression
would be most expensive.

The qp-topic scenario's clause generalizes: **a new token-spending run mode
lands its
token-free `integration-test.yml` scenario before its first paid dispatch,
never after.** (`qp-labeler-smoke` does not satisfy that requirement for the
labeling lane and is not meant to — `qp-topic` is the lane's token-free
scenario, and the smoke complements it for the one seam a token-free run
cannot reach, the invocation block itself.) The scenario exercises the
mode's plumbing — artifact hand-off,
IO staging, guards, the publication path — over canned or fixture inputs, the
way `qp-topic` and `collect` do, so plumbing bugs surface for runner minutes
instead of across paid dispatches. `integration-test.yml`'s scenario roster
above is the checklist: a new paid surface without a scenario is an incomplete
change unless it ships an equally token-free dry-run mode of itself (the
`run-backtest` replay's stub engine is that shape, and stronger evidence than
a scenario would be — on its scheduled path, where the engine is pinned to
`auto`, the token-free rehearsal is the cadence's own `plan` job, which pulls
the corpus and renders what a release would spend without running a cell), and
the scenario ships in the same batch as the mode it
guards. A scenario that joins the promotion gate's **required** set moves the
run counts below and the gate's own scenario roster with it — both
maintainer-gated surfaces, so that batch is a maintainer-merged one by
construction.

The `deploy-environment` input names which deployment environment supplies the
role and corpus base URL, and by default resolves from the dispatching branch:
`main` dispatches use `prod`, and dispatches from `staging` — or from a
promotion train candidate, `promote/<date>`, a frozen cut of staging — use the
`staging` environment, which holds the same read-only role and corpus base URL
plus its own engine keys; any other branch resolves its own name — an
unconfigured, empty environment with no role variables and no keys — and an
explicit choice (the input is a closed `auto`/`prod`/`staging` vocabulary)
still wins. Each environment stays pinned to its own branches: `prod` to
`main`, `staging` to `staging` and `promote/*`, whose rulesets let only the dev
App create a candidate and nobody move one.
That is what lets a change's read seams run against real infrastructure once it
is on `staging` and before it is promoted — the capability the trigger path
structurally cannot provide.

What those staging-bound runs read is the **staging corpus**: a lean slice of
real cases in its own bucket/prefix pair, seeded by the dispatch-only
`staging-corpus-refresh` workflow (`fedcourts corpus-seed-slice`), so
orchestration and the read/write seams get live verification for runner
minutes without anything gaining write access to production. The `staging`
environment supplies the out-of-band pointer override (*Developer access* in
[data-pipeline.md](data-pipeline.md)), so a scenario job resolves the staging
blob rather than the committed production pointer; provisioning and refreshing
the slice is the staging corpus runbook in [security.md](security.md). The
ranged-reads scenario's wall-clock budget therefore runs at slice scale, not
production's. Changed seams are validated after the
merge to `staging` rather than on the PR branch; nothing broken reaches `main`
regardless: the gate needs the twelve required integration runs — all eight
required scenarios, with engine-smoke and engine-actions-smoke counted once per
engine each, or one green
`scenario=gate` run, which covers all twelve because it succeeds only when each
of its eleven matrix legs and its collect job does — green at exactly the
head being promoted and dispatched from its own ref (`staging`, or the
candidate's `promote/<date>` branch), and `promotion-gate` is a required check
on `main`, so it is
branch-protection-enforced rather than advisory. A `promote` dispatch carrying
`skip_engine_smoke` narrows what *that pre-flight* asks for to the six
token-free scenarios, taking a green `scenario=offline-gate` run as their
whole-suite evidence — never by default. Both engine families leave together,
and must: the whole-suite acceptance the skip unlocks is decided before the
required set is read, so keeping one family required while accepting an
`offline-gate` run — which ran neither — would satisfy that requirement without
exercising it. Unsound, not stricter. It decides
nothing about the merge:
the required check waives them only for a batch `main`'s
`scripts/cell_reach.py` calls cell-inert — every changed path one no cell runs,
every doubt engine-relevant — or one carrying the `promote:skip-engine-smoke`
label, and never one carrying `promote:require-engine-smoke`. A waived batch
merges with no evidence at its head sha that a real cell runs or that its
invocation block is still accepted (*Promotion: staging → main* in
[pipeline.md](pipeline.md) carries the trade and the allow-list). For every
other batch the twelve stand between it and `main`.

> **Status.** The deterministic core and the gate above, the engine seam (with the
> offline `stub` and `replay` backends), the fixture corpus, the stub cascade that
> composes them (run in the gate as the `test_cascade_smoke.py` smoke), and the
> one-command `local-cascade` wrapper are all in place today. What remains is folding
> the rest of the workflow shell into tested CLI commands.

## Testing the agentic stages locally

Three pieces turn the agentic cells into something runnable on a laptop, keeping the
local path **byte-identical** to the workflow path so a green local run faithfully
predicts a green CI run.

**An engine seam with offline backends.** The per-engine execution lives behind a
runner interface in the library rather than in YAML. Alongside the real
`claude-code`, `codex`, and `gemini` backends sits a `stub` backend that writes
schema-valid canned artifacts with no model call and no network. The stub exercises the whole
cell mechanism — provisioning, artifact production, validation, and the code that
consumes the output — so the majority of "did I break the plumbing" regressions are
caught in `pytest`, not in CI. The stub tests the scaffolding, not the judgment;
that distinction is the point.

**A `replay` backend for the consume path.** The stub's output is *clean by
construction* (the trivial `denied`/0.0 floor), so it cannot catch a bug in the code
that **consumes** realistic agent output — the scoring metrics, the leaderboard
roll-up. The `replay` backend closes that gap: it emits a **captured real
prediction** from a committed cassette (`tests/cassettes`, pointed at by
`FEDCOURTS_REPLAY_ROOT`), keeping the recorded forecast — a real calibrated
probability and panel votes — while rebinding identity to the cell. Scoring it
reuses the stub's deterministic evaluate path, so an evaluate cell computes a
non-degenerate Brier score and vote accuracy, and the leaderboard rolls up real
numbers — all offline and token-free. `tests/test_replay.py` drives that consume
path over the cassette; capturing a fresh cassette is a record-once step (run a real
cell, copy its `prediction.json` / `reasoning.md` — and its `predicted_reasoning.md`
if the cell wrote one — under `tests/cassettes`). A cassette carrying no
`predicted_reasoning.md` replays as a prediction that names none, which is what makes
the committed cassette double as the fixture for that valid shape.

**A fixture corpus.** A tiny synthetic corpus, built deterministically by
`fedcourts make-fixture-corpus`, stands in for the S3-hosted corpus so
`provision-snapshot`, `query`, and `open-events` — and therefore the whole cascade —
run with no remote, no role assumption, and no tokens.

**A one-command cascade.** `fedcourts local-cascade --court <id> --docket <id>`
chains provision → predict → evaluate (blinded, then un-aliased) → `validate` over the fixture corpus:

```bash
# offline, token-free — the default loop
uv run fedcourts local-cascade --court ca9 --docket <id> --engine stub

# a real end-to-end run; use subscription auth locally so it doesn't bill per token
export CLAUDE_CODE_OAUTH_TOKEN=...
uv run fedcourts local-cascade --court ca9 --docket <id> --engine claude-code
```

The stub cascade is fast and offline enough to belong in the gate, and it does:
`tests/test_cascade_smoke.py` drives it over the fixture corpus on every `pytest`
run, so a broken predict/evaluate cell surfaces *before* a PR is opened. A
real-engine run is a deliberate, occasional check — it catches prompt-level
regressions the stub can't see — not the inner loop. One step earlier,
`fedcourts predict-plan` / `evaluate-plan` ([cli.md](cli.md)) report the cell
set a fan-out **would** mint, step by step and spending nothing, so a change
that claims to protect a re-run is checked by executing it rather than by
reading the diff.

## Keep the workflow a thin wrapper

The more logic lives in YAML, the less of the pipeline is testable, because YAML only
runs in Actions. The standing principle is to push logic *out* of the workflows and
into tested `fedcourts` commands, leaving the YAML as orchestration. The matrix
builders follow this (`predict-matrix` / `evaluate-matrix` are library code with unit
tests, not inline script), as do the predict/evaluate decisions: whether a cell
produced its own
output (`finalize-produced`), the path jail (`assert-paths`), and the per-run
ready/draft PR aggregation (`collect-plan`). The YAML
calls those and runs only the git/`gh` plumbing, so "test the workflow" reduces to
"test the commands, then smoke-test the wiring."

For the orchestration that genuinely must live in YAML, two static checks already
run in CI and catch most mistakes without execution:
[`lint-actions.yml`](../.github/workflows/lint-actions.yml) runs **actionlint**
(workflow syntax, `${{ }}` expressions, `needs`/matrix references, embedded shell)
and **zizmor** (the security invariants in [SECURITY.md](../SECURITY.md) — pinned
actions, least-privilege permissions). CodeQL
([`codeql.yml`](../.github/workflows/codeql.yml)) runs the `security-and-quality`
suite over the Python package on pushes and PRs to both integration branches —
including `py/implicit-string-concatenation-in-list`, the dropped-comma guard
AGENTS.md leans on — with results in the Security tab rather than a required
check. Beside them, a family of pytest
workflow-shape tests pins the YAML *contracts* the linters cannot see — the
trigger surface (`test_workflow_auth_gate`: no workflow in the directory takes a
privilege-reaching trigger an actor without repository write can fire — the
exception, `pull_request` on CI, the linters and CodeQL, is held to a shape that
makes it moot: no environment, no secret, no token mint, no role — the privileged lanes carry
nothing but the platform-gated `schedule` and `workflow_dispatch` and keep the
dispatch their recovery path depends on, every privileged job binds a deployment
environment so a dispatch cannot run it from an arbitrary ref — a job reaching
the role through a corpus composite counting as privileged, and `corpus-check`
admitted for its own workflow alone — every agent
job waits on the `review` hold, and every workflow that binds an environment
opens with the run gate — an unprivileged `authorize` job that sparse-checks-out
and runs `src/fedcourtsai/run_gate.py` by path, which every other job needs
directly and whose guard ends every other job's condition as a top-level
conjunct — and closes with the `run-gate` job that needs every job and fails a
refused re-run, with `config/dispatchers.json` never naming the agent account;
`tests/workflow_gate.py` holds the guard's text and lets the other shape tests
read a job's own condition and needs without it, and `test_run_gate` pins the
decision and that the module imports only the standard library), the cache
(`test_workflow_cache_restore`: no
job restores the uv cache unless allowed and holding nothing, no workflow
or composite restores a cache any other way, and no root `package.json` turns
on a `setup-node` cache), the corpus-check lane
(`test_workflow_corpus_check`: each job's grants, each environment and the
read-only role on its run job alone, the planned head checked out beside the
run's own ref and after the vintage read, the head's install and check run
only through the wrapper as the unprivileged account whose separation the job
proves, the auto job's complementary route, its tree the run's own commit and
no plan output but the route and the command, its provisioning step the held
job's byte for byte, no `${{ }}` in any script, no PR code in the post job;
`test_environment_checks`: each environment's reviewer, `main`-only policy
and contents, which the promotion gate's maintainer-run `contexts` stage
checks; and
`test_corpus_check_auto_surface`: every auto-allowlisted subcommand's full
option surface, none taking a path), the
bot allowlists (`test_workflow_agent_bot`), the promotion-gate couplings
(`test_workflow_promote`), the promotion train's credential split and
writes (`test_workflow_promotion_train`: the plan job holds no write
credential, only the write job holds the dev App and re-checks the merge —
every review page, quiescence, the registry — before minting, the merge is a
merge commit pinned to the head, a candidate ref is created once and never
moved, and every list read is paginated), the collect scenario's partition
(`test_workflow_collect`), the cell invariants
(`test_workflow_cell_invariants`: the qp-topics oracle fence, the predict and
evaluate cells' committed-record hide and its `skip-worktree` mark, the back-test's
ledger and big-case-board fences, the corpus base
URL, the forward leakage guard, the arm/disarm bracket, sentinel and deadline of the
engine hang watchdog — whose bracket must wrap *every* engine step with no other
step between them, whose arm-step env is pinned as an exact set, so a
`WATCHDOG_*_MATCH` slipped in later fails rather than silently re-aiming the
kill, whose completion sentinel is pinned to this cell's own role, to a bounded
resolution and to reaching the watchdog as environment rather than as a file the
agent could rewrite, whose reaped cell must reach `AGENT_OK` (or the fix would
convert destroyed work into demoted work) off a flag read from runner temp,
whose tolerated engine steps are judged by one last step that fails the job for
every ending but a success or a reap,
whose deadline is one job-env value every engine step's `timeout-minutes`
reads and the arm step derives the fire time from (held equal across both cell
workflows and the repro leg, with the escalation inside the margin, the
completion extension taken out of the fire time and handed to the watchdog, and the
setup and tail inside the job cap), whose deadline stop is recorded in
`status.json` without ever deciding readiness, and whose arm and disarm steps
hold no GitHub credential —
the run-surface retry with
its inline copies, the absence
of any step that applies a fan-out label, the 10-input `workflow_dispatch`
cap the UI enforces silently, the fail-closed shape every input gate must have
on a scheduled workflow, the word-for-word pairing between each fail-fast
validator and the step of record that re-checks it, `run-repair`'s credential
split — its parse job holding no `id-token`, environment or secret, its lend
job holding the link source's token in one step and nothing else, its
handoff artifacts one-day and named per run, its writers on an apply only,
fetching nothing and pulling the corpus fresh inside the lock, and the
application plan's PII carve-out held to its limits (the one artifact, no plan
text in any summary line, the writer's whole-plan check before it writes) — and
`test_no_job_that_guards_against_oidc_holds_id_token`, which holds every
workflow's OIDC tripwire true: a job that asserts the OIDC request pair is
absent may not hold `id-token`, since the runner hands that pair to every step
of a job holding `id-token` after the step's own `env:`, and no step may blank the pair in
its `env:` at all — covering run-repair's parse job; the jobs that call
Claude under a Claude-only environment (the labeler, the case summaries, the contest reconciliation) hold `id-token` for the federated
sign-in instead, and `test_workflow_auth_gate.py` pins their tripwire, which
mints a probe token and fails unless it names a `claude-` environment), and the predict plan job's stranded-run
guard (`test_workflow_plan_census`: the census runs before the matrix step and
feeds both it and the plan report, degrades open at each of its three grains
rather than failing the job, holds the job's read-only permission set by exact
equality, keeps the collect-PR arm's off-switch a deleted file rather than an
empty list, and lets a fully-superseded run report the recovery note instead of
a drained backlog) — so deleting a load-bearing line fails a
named test instead of passing every linter. Two of the family go further and
*run* what the YAML embeds, because a workflow string is matched against the CLI
for the first time when the job runs: `test_workflow_repair_cli_parity` reads
each of `run-repair`'s twenty-five dispatch-only maintenance passes back out of the
workflow — argv, conditional flag arrays and all, via the shared reader
`tests/workflow_argv.py` — and executes it against the fixture corpus, so a
renamed flag fails here rather than as a usage error mid-dispatch — a
credential-split pass's projection, parse and writer argv run in workflow
order through one handoff directory, each reading the file the one before
wrote (its qp
test also replays the pass's convergence re-run over a seeded corpus and
asserts the workflow's grepped literal against the summary the CLI prints —
the one coupling that lives in output wording rather than argv); and
`test_collect_issueless` executes the collect composite's own `collect-plan`
call with the sentinel it normalizes an absent issue number to, which is the
path every round takes, since no lane supplies one. `test_engine_watchdog` does
the same for the cells' hang bound: it runs `scripts/engine-watchdog.sh`
against processes whose command lines and parentage stand in for a wedged
engine, for the step that outlives its engine's death, and for the step that
never spawned one at all, because every claim about that guard is a claim about
process matching and signals on a live runner, and a wedge otherwise destroys
its own evidence. Its **completion sentinel** half is driven the same way, over
files rather than processes: a fixture cell whose required outputs are all
written has its wedged step reaped without waiting for the deadline, while a set
that is one file short, one that does not parse, one still being rewritten, and
one whose output directory does not exist yet each leave the reaper off and the
deadline as the only bound — the four ways a reap could destroy work in
progress, and the conservative direction is what each of them pins. The
**completion extension** is driven over the same fixtures: a cell complete at
the deadline with its grace still running is reaped once the grace runs out,
while one still writing through the extension, one that takes a file away
inside it and one with nothing complete at the deadline each meet the deadline. Its safety half is the part worth reading: each discovery
route is pointed, in its own test, straight at a fixture wearing
runner-infrastructure arguments, which must survive — signalling the runner's
own worker force-kills the job the watchdog exists to save — and two more pin
the ends of the window that decides *which* step is the guarded one. Every
process the suite signals is one it spawned: the discovery patterns are
fixture-scoped and asserted to be, so it cannot reach the step running it. The
discovery tally that separates a refused candidate from an empty field rides
the watchdog's own log, and its thaw guard is driven by freezing the watchdog
process itself: one that lost wall clock signals nothing, reaps nothing, and
leaves only its `SUSPENDED` marker. For a heavier
local check of the
deterministic jobs (the `plan` job, matrix generation, the collect seam),
[`nektos/act`](https://github.com/nektos/act) can run them in Docker — useful for
orchestration, though its OIDC and secret handling mean it does not cover the agent
or S3 steps.

## Fixture scale is not corpus scale

The fixture corpus is deliberately tiny, and that blinds it to two classes of bug.
**Scale blowups:** code that iterates every row — or issues a per-item query that
itself scans a whole court's slice — passes fixture-sized tests instantly and then
times out on its first run against the real corpus of millions of cases. When
writing anything that walks the corpus, budget its complexity against the full row
count, not the fixture's; prefer building an index or a single filtered query over
per-item scans. **Data-shape assumptions:** the fixture's values are clean by
construction, but a century of real docket data is not — historical numbering
formats, sparse or missing dates, and unlinked records dominate the long tail, so a
parser or scope predicate that looks total on the fixture can quietly mis-classify
at scale. The check is the same for both: before relying on new corpus-walking code
or a new predicate, exercise it against the real corpus through a read-only
analytics run and read the numbers it reports. The fixture proves the logic;
only the corpus proves it at scale.

## Investigating a real docket without credentials

Diagnosing a provisioning or document-selection bug usually looks like it needs
the remote corpus, and often it does not. Two facts make a specific docket
investigable from a checkout with no S3 access and no CourtListener token:

- **A local `corpus.db` carries `docket_number`**, so a case id
  (`scotus/<internal id>`) resolves to the Court's own `<term>-<serial>` docket
  number with a point query — no remote read.
- **The supremecourt.gov per-docket JSON is publicly fetchable**, at
  `https://www.supremecourt.gov/rss/cases/JSON/<term>-<serial>.json`
  (`supremecourt.DOCKET_JSON_URL`). That is the authoritative record the live
  channel ingests, so it answers what the pipeline *should* have seen: the
  proceedings text, the distribution history, the filed-document links.

Together those cover most "why did this cell get the wrong documents" questions
directly against the real docket. Reach for a corpus pull only when the question
is genuinely about the *stored* row rather than the upstream record — and
remember the local blob is a snapshot, so its freshness is whatever the last
pull left behind (`fedcourts corpus-info` prints those dates, and AGENTS.md
asks any corpus-dependent claim to state them).

## The boundary that remains

Even with the harness, two things stay outside the fast loop by design, and that is
correct: **model judgment** (the stub is clean by construction, so prediction
*quality* is only seen in a real run) and **secret-bound infra** (the live API, the
S3 remote, the App token). Treat both as deliberate, infrequent checks — a real
`local-cascade` run and a manual workflow dispatch — rather than gaps to close. The
goal of the harness is not to run everything locally; it is to make the *common*
change — to a prompt, a schema, a cell's plumbing, an orchestration step — fail fast
on a laptop instead of in CI.
