# Data pipeline: ingestion & freshness

The design contract for the ingestion channels — the **pull** (CourtListener
enrichment), **live** (forward SCOTUS poll), **historical** (Term walker), and
**enrich** (opinion clusters) jobs — and for the stores they write. For the
workflow mechanics see
[pipeline.md](pipeline.md); for the store split at a glance see the *Data
model* section of the [README](../README.md).

## Scope

Two different scopes apply, and keeping them apart is what bounds the bill:

- **Ingestion scope — the full set.** The ingestion channels assemble the
  **Supreme Court and all 13 federal courts of appeals** (`scotus`, `ca1`–`ca11`,
  `cadc`, `cafc`); district courts are intentionally **out of scope** for now.
  Ingestion is deterministic script work — cheap relative to the agentic stages
  — and the whole corpus is assembled precisely so predict/evaluate can **query
  the full history** for retrieval and back-testing, even for cases they never
  predict.
- **Prediction scope — SCOTUS dockets and one committed slice.** The agentic predict/evaluate
  stages cost one to two orders of magnitude more than ingestion (see
  [budget.md](budget.md)), so they run on a deliberate subset:
  `predict.scope=scotus_docket` — only cases whose `court == "scotus"` (the
  immutable row property every scope seam reads directly). On top of the court
  predicate ride the shared exclusion rules (`corpus.OUT_OF_SCOPE_RULES`,
  applied via `out_of_scope_reason_full`): **pre-1925 mandatory-jurisdiction
  matters** (a bare, non-Term-prefixed docket number — a merits, not a
  discretionary-cert, disposition meaning), **stale still-open petitions and
  applications** docketed before the October Term `corpus.STALE_TERM_CUTOFF_YEAR`
  names (a still-open docket that old is almost always one whose outcome the
  corpus never recorded, and a forward cell on it would forecast a long-public
  decision; the cutoff is raised as Terms pass), cases whose only outcome signal is a **published
  opinion with no machine-readable disposition**, **non-substantive
  stay/emergency applications** (`22A123` — an extension or unreadable ask; a
  *substantive* application is the interim predict scope, see
  [salience.md](salience.md)) and **original-jurisdiction** matters (`22O141`),
  **pro se / in-forma-pauperis petitions** (the IFP docket serial ≥ 5001 — a
  documented scope decision so the salience gate spends the fundable slice on the
  paid cert docket; see [salience.md](salience.md)), **disbarment dockets**
  (attorney discipline, not discretionary cert), **consolidated dockets whose
  members all classify out of scope**, and a guard for
  **internally inconsistent dates**. Each gates prediction only, never ingestion.
  The two-directional scope reconcile releases any case whose exclusion stops
  matching — one latched for **staleness**, a **bare published-opinion
  import**, an undecided **disbarment** docket, a **consolidated** parent
  whose members later resolve, or an **application** whose ask a later poll
  latches as substantive. The **IFP** exclusion releases at a grant that
  opens a merits proceeding, readmitting the docket for its merits events, and
  re-latches if the docket is later re-resolved off the grant family. The
  purely **form-keyed** exclusion (original jurisdiction) is permanent by
  construction — the docket form never changes, so it never releases. Because the corpus keys a case by
  `<court>/<docket>`, a case's SCOTUS docket and its originating
  court-of-appeals docket are **separate rows**: only the SCOTUS row is
  predicted, and the lower-court link columns (`originating_court` /
  `originating_docket_number`) are retrieval context — never a scope trigger.

  **Prediction slices** widen the court predicate by name, never by court. A
  slice is a committed list of lower-court dockets, registered in
  `fedcourtsai.prediction_slices.SLICES` with the file it reads. One is
  registered, `ai-watchlist`, which reads `config/ai-watchlist.yaml` and admits
  every docket that file names, each listed case's own and its related ones. A
  slice is switched on by naming it in `predict.slices` (`config/tracking.yaml`);
  the committed list names `ai-watchlist`, so the scope is the SCOTUS docket
  and that slice's dockets. A
  switched-on slice admits exactly its dockets at the matrix backstop (the
  predict and evaluate matrices, and `predict-plan` / `evaluate-plan`, which
  rehearse them) and no other docket of their courts. The hard exclusions and
  the reconcile's `predict_excluded` latch still apply to a slice docket; the
  salience gate does not, because the list is the slice's selection. An enabled
  slice whose file is missing, a SCOTUS docket in a slice, and a docket two
  enabled slices both name are each refused rather than read. Each slice is its
  own **population** (`store.in_population`): the SCOTUS figures read the SCOTUS
  population only, so a slice's events never pool with the Court's
  ([metrics/README.md](../metrics/README.md)). Admission is only the scope half
  of a slice. Its moments, prompts, decision model, pull-side queueing and its
  own process version ([process-version.md](process-version.md)) are switched
  on with it.

  Within this prediction scope, [salience.md](salience.md) describes a live
  **salience-ordered** gate — hard eligibility filters, then a deterministic
  ranking that spends the tournament on the most salient slice up to a fundable
  capacity — plus the two pre-registered scores (deterministic salience and the
  model-produced big-case score) and the segment base rate that anchors them.

## The binding constraint: the CourtListener API budget

CourtListener's REST API is throttled per token (see
[data-sources.md](data-sources.md) for the held tier); the in-process governor
(`courtlistener/ratelimit.py`) throttles to whatever ceilings the prod
environment sets (`FEDCOURTS_COURTLISTENER_RPM` / `_RPH` / `_RPD`). At roughly
**3 requests per docket** the budget is a few hundred dockets a day at most — and the
supremecourt.gov live channel spends none of it.

Each process's governor counts only its own requests, so the lanes that spend
the account share it by a **fixed split** (`courtlistener_budget` in
`config/tracking.yaml`): every lane has a per-run request cap. A scheduled lane
also names the runs a day it is sized for; the dispatched lanes (a maintainer's
one-off runs) share a single slot, so at most one of them runs on a day. The
scheduled caps times their runs, plus the largest dispatched run, stay under
the account's daily ceiling, which the config refuses to load without. Each CLI
command that builds a client names its lane, and the client stops at that
lane's run cap (`RateBudgetExceeded`). The split holds only while those
assumptions do: a second dispatched run on the same day, or an extra run of a
scheduled lane (a dispatched `run-pull` live run runs both full-window
steps), spends past it. The agent cells' MCP server and interactive
sessions hold shares too, set aside rather than enforced, since their requests
do not pass through this client.

One lane reads CourtListener's Supreme Court rows outside every rotation
above: `document-links`, the document back-fill's link-source mode
(`backfill-documents --link-source courtlistener`), which finds a docket's
rows at `dockets/` and reads its entries at `scotus-docket-entries/` for the
addresses of its filings and nothing else (*Borrowed links below the Court's
link window* in [live-sources.md](live-sources.md)). It is a dispatched lane:
`run-repair`'s `document-backfill` pass spends it in its `handoff-lend` job
when dispatched with the `link-source` option.

The dockets `config/ai-watchlist.yaml` names are lower-court cases outside
prediction scope, most of them in courts the corpus does not track, so the
rotation leaves them out by name and `watchlist-refresh` keeps them current on
its own `watchlist` share, sized for one run a day (the day's first run-pull
pull window). It stores **facts only**: a dated snapshot when the docket changed and
the `cases` row stamped `last_pulled`, with no entry-pinned event extraction,
no Supreme Court outcome detection and no queue. The trial stage's pass
follows it over the stored district dockets and writes the event and outcome
records of every trial moment switched on by that day, which is all five from
the stage's switch-on day ([trial-stage.md](trial-stage.md)).
Each run opens with one onboard, a whole read of a docket the corpus holds no
snapshot of (the lead rotates among them by day), while the whole share is
there to cover it. It then reads incrementally every docket refreshed before:
the entries modified since its last refresh, less an overlap, merged by id
into the stored docket, about two requests for a quiet one; a long lead
onboard can leave some of these to the next run, which reads from their own
last refresh. Whole reads take what is left. Further onboards are each sized
first by upstream's count of the docket's entries (one request; the page cap
without one) and start only when the share left covers that many pages and
the docket, so the share does not cut one off. An onboard that stops part-way,
on a page that times out, a refusal or the share running out, keeps the pages it read in the content
store as the docket's `onboard/partial.json`, and the docket's next onboard
goes on from the page it stopped at: it is sized at the pages still owed and
closes with a read of the entries changed since the day the first attempt
began, less the incremental read's overlap, laid over the kept pages by id. Kept pages are working state, never a
snapshot; they are ignored once older than
`watchlist_refresh.onboard_resume_max_age_days` and emptied when the docket's
first snapshot is stored. So the list onboards a docket each run whose lead read succeeds, and
every other one whose count the rest of the share covers; a docket the count
puts past the page cap fails on the count alone. The other whole read is a
weekly re-read on
a day the docket id picks, which catches deletions and documents that did not
move an entry's modification time, taken only where the share left covers the
docket's stored length. Upstream sets the page at twenty entries and ignores a
requested size, and a page whose entries carry hundreds of documents does not
answer within the client's timeout with every document's extracted text in it.
So a whole read, an onboard (the closing read of one taken up again
included) or the weekly re-read, asks once more for a page
that times out, this time without that text (`omit=recap_documents__plain_text`),
and reads every page after it in that read the same way, at one request more
than the read was sized at, which a read sized at exactly the share left does
not have. Those entries are stored whole but for their
documents' `plain_text`: the weekly re-read keeps the text the stored docket
already holds for a document, and an incremental read, which never leaves text
out, fills it for an entry that changes; a document that first arrives on such
a page is stored without its text until its entry changes. The run prints, per
docket, how many pages were read that way. Like pull, a run stops at a wall-clock budget or a run
of transient failures and defers the rest. Corpus validation accepts these dockets'
case rows and their events outside the tracked courts by name, and no other
row of those courts. A refresh
that finds entries the stored docket lacked records the significant ones
(`fedcourtsai.ai_activity`: opinions, judgments, rulings on principal motions,
those motions, complaints, appeals, settlements and dismissals; routine business
dropped) in the committed `data/ai-cases/activity/<YYYY-MM-DD>.json`, which the
weekly AI-cases email renders. The same record lists, under `state`
(`ai-state-register-v1`), each hand-recorded register entry of a listed state
case, dated within 30 days, on the day a refresh first finds it in the
watchlist, since such an entry reaches the checkout some days after the date
it carries; the limits on docket entries below do not apply to it. An unnumbered placeholder upstream lists beside
the court's numbered entry for the same event is paired with it, and the
numbered entry is the one recorded; a placeholder with no such entry yet is
recorded as it stands, and the numbered entry that follows names it. An entry filed more than 14 days before it was
first seen is old history and is not recorded, and a docket's first refresh
records nothing. The same refresh records, under a second rule
(`ai-availability-v1`), entries the stored docket already held whose documents
became readable since: opinions, judgments, rulings and complaints; exhibits
filed with a principal motion, an opposition or reply to one, or a motion to
exclude an expert; unsealed documents and public redacted versions; and
transcripts other than of conferences, for entries filed within 60 days. An
incremental refresh sees an arrival only when upstream marks the entry
modified, so the weekly whole re-read is what guarantees it is seen.
The record carries identifiers, dates, kinds (with the principal motion an
entry names), document counts and links, never docket text.

Because pull runs headless inside a CI job, budget pressure and a degraded
upstream must **degrade a run, never hang it**. Three guards enforce that, all
tuned in `config/tracking.yaml`: the throttle raises rather than sleep out an
hour/day-scale wait, a wall-clock deadline (`pull.max_run_minutes`), and a
circuit breaker (`pull.max_consecutive_transient_failures`) for a down
upstream. However a run stops early, it defers the unreached cases (their
`last_pulled` untouched, so they stay at the front of the next window's
stalest-first rotation), records why, and still writes its updates.

That cap makes one thing non-negotiable: **the REST API cannot load history.**
So loading and forward enrichment use different sources:

| Channel        | Source                               | Spends API budget? |
|----------------|--------------------------------------|--------------------|
| **historical** | supremecourt.gov **docket JSON**     | No (~0)            |
| **live**       | supremecourt.gov **docket JSON**     | No (~0)            |
| **pull**       | CourtListener **REST API**           | Yes — owns it      |

The supremecourt.gov docket JSON serves every SCOTUS petition of the e-filing
era (OT2017+; see [live-sources.md](live-sources.md)). The channel charters:

- **Historical loading is the historical Term walker**
  (`fedcourts historical-terms`, the `run-seed` workflow) — the
  same client, identity, and ingest seams as the forward poller, landing the
  decided set for the statpack's per-Term base rates and the cert
  back-test set.
- **Pull is targeted enrichment.** The live channel owns SCOTUS freshness;
  pull's REST budget keeps the tracked set's CourtListener records current.
  **CourtListener discovery is off** (`pull.discover_new_filings: false`): the
  live channel's frontier probing onboards newly filed SCOTUS petitions —
  fresher and budget-free — and circuit discovery would onboard cases outside
  the prediction scope.
- **Resolution is deterministic-first; ambiguity is triaged, not delegated.**
  The shared cert-disposition resolver (`pipeline/cert_signals.py`) matches
  disposition orders in plain proceedings text, GVR forms included; anything it
  cannot record deterministically becomes an **unrecorded outcome** for
  maintainer triage (see *Pull* below) — no agent runs and no issue is filed.

## The planned end-state: a CourtListener database replica

Free Law Project offers **replication of the CourtListener Postgres database**
— the intended eventual upstream once funding allows: full field coverage,
current within replication lag, no request caps. The pivot swaps the
**channels**, never the **corpus**: the replica arrives as one more source
feeding the same normalized rows through the shared normalizer
(`ingest.from_bulk_row`) — note the storage projection withholds the
cluster-derived fields from bulk-sourced circuit rows (`to_corpus_row`; the
predicate keys on the channel), so a replica with a sound cluster join must
revisit that carve-out — and the bulk-cluster scrub sweep beside it, whose
stored-state predicate treats those fields as bulk-provenance marks on any
non-SCOTUS row (the only other channel that writes them is the SCOTUS-scoped
opinion enrichment, so a non-SCOTUS row's are the bulk join's; a replica
channel writes them at every court, so the sweep must be retired or re-scoped
before the replica does). Adoption also needs a terms review of the agreement;
the access-gated, no-republication stance in [data-sources.md](data-sources.md)
already matches that shape. Until then, four guardrails keep interim work from
blocking the pivot: ingestion stays channel-agnostic; the API budget governor
stays scoped to the REST client (a constraint to be deleted, not a dependency);
enrichment flows through ingestion into the corpus, never as agent-side API
calls; and bulk-shaped tooling stays thin — durable investment goes into the
normalization seam and the corpus schema, both of which survive the swap. The
replica serves the *historical* roles; the **live frontier** is a separate
track with its own source, independent of both the REST budget and the replica
timeline ([live-sources.md](live-sources.md)).

## Five writer jobs, one shared core

Three workflows carry five writer jobs over one corpus — `run-pull`'s **pull**,
**live**, and dispatch-only **enrich**, `run-seed`'s **historical** walker, and
`run-repair`'s dispatch-only **repair** bench (its corpus job, plus the
decision-record job and the application back-fill and opinion-record writer
jobs, which write the corpus on an apply only) —
differing on every axis that matters, while the shared `corpus-write` lock keeps
at most one running at a time. Five is the count of jobs that write the
*corpus*; run-repair carries two more writer jobs that write only the
ledger — the **regrade** and the **votes** job — which take the same lock (the
votes job runs on an apply only) and commit to `main` without touching a corpus row
(*[Corpus-writer coordination](#corpus-writer-coordination)*). These jobs are the **only** place *production*
corpus writes can happen: the write role is job-scoped and the pointer commit
rides the data App, neither of which any interactive session holds — so a
maintenance pass
that mutates the corpus (a backfill, a relabel, an overhang clear) is always a
step or dispatch input on one of these workflows. Its home is
`run-repair` whenever its dry-run is a triage list a maintainer must read before
an apply, which is what *[Maintenance passes](#maintenance-passes)* below
describes; a pass a scheduled window can converge toward on its own is a
standing sweep on the walker instead.

| Axis      | historical (Term walker, run-seed)      | pull (enrichment, run-pull)       | live (forward poll, run-pull)   | enrich (opinions, run-pull) | repair (maintenance bench, run-repair) |
|-----------|-----------------------------------------|-----------------------------------|---------------------------------|-----------------------------|----------------------------------------|
| Source    | supremecourt.gov JSON                   | REST API                          | supremecourt.gov JSON           | REST API (opinion clusters) | the stored corpus itself, and for the three fetching passes the filings and dockets they name (supremecourt.gov) |
| Charter   | decided history, newest Term first      | keep CourtListener records current | pending petitions & applications, granted dockets to judgment: discovery, watchlist, outcomes | granted dockets → published opinion: reporter citations and opinion body | repair what no channel corrects: re-derive, relabel, normalize, remove |
| Budget    | ~0 API (politeness caps)                | owns the CourtListener budget     | ~0 API (politeness caps)        | shares the CourtListener budget, bounded per dispatch | ~0 API; each apply bounded by a blast-radius count, or by a slice where the cost is runner minutes |
| Cadence   | **daily** (4 windows)                   | **daily** (4 windows)             | **daily** (12 windows, every 2h) | **dispatch only** (never scheduled) | **dispatch only** (never scheduled) |
| Handoffs  | none — lands already-resolved history   | predict issues                    | predict issues                  | none — enriches rows already ingested | none |

They share an **ingestion core** (`fedcourtsai.pipeline.ingest`: a
normalization layer where a CourtListener API docket, a bulk-shaped row, and a
supremecourt.gov docket JSON all become the same normalized row, then upsert
through `fedcourtsai.corpus`) plus shared dedup/cursor utilities. **Unify the
library and the data, not the job:** every job writes the same stores through
the same APIs; separate jobs only keep the budget boundary crisp.

One writer sits outside these five without contradicting the claim above: the
dispatch-only `staging-corpus-refresh` workflow holds the **staging** pair's
read-write role (`fedcourts corpus-seed-slice`), which is read-only against
production. It writes a disposable slice, never these stores — which is the
point of it, since that lets the read/write seams be exercised end to end with
nothing gaining production write access.

## Storage: one corpus, one ledger

Raw facts and derived judgments have different shapes and lifetimes, so they
live in different stores, split by **kind**:

1. **Raw facts → the corpus**, which has two halves:
   - **The index** — a small, **payload-free SQLite database**
     (`corpus/corpus.db`) carrying the scannable `cases` columns (including
     `summary` and a `has_opinion` presence bit), the events and cursors, and
     the schema itself — everything queries, scans, scope gating, and base
     rates need. The blob lives in the private S3 remote at a
     **content-addressed, add-only** key (`index/sha256/<digest>`) and only
     the small JSON pointer (`corpus/corpus.db.ref`: key, size, sha256,
     schema version) is
     committed — `fedcourts corpus-push` publishes a new immutable version,
     `corpus-pull` fetches and **checksum-verifies** what the pointer names,
     the same boto3-against-S3 pattern the content store uses. (The `metrics/`
     roll-ups are plain git-tracked files; the offline gate checks they stay
     committed.)
   - **The per-case content store** (`fedcourtsai.casestore`) — a browsable,
     **write-once**, access-gated S3 store holding the bulk payloads: dated
     point-in-time snapshots, extracted filed-document text, and opinion
     bodies, keyed to mirror the git ledger's `data/cases/<court>/<docket>/`
     shape. Write-once discipline keeps "what did a cell see?" reproducible:
     document text leaves are content-addressed, dated snapshots are immutable
     per day, and the small manifests are versioned rather than deleted —
     fitting the read-write role's no-delete posture. Only *changed* cases
     upload, so storage scales with case churn, not run count, and per-case
     objects stay **behind index pointers, never git tree entries**.

   The write seams (`upsert_rows` / `upsert_snapshot` / `upsert_documents` /
   `upsert_events`) mirror each mutated case to the store and keep the bulk
   payloads out of the blob; the payload *reads* — the writer's change
   detection and document dedup, the readers' provisioning and `cert-backtest`
   replay — are served from the store through a **payload read source**. A
   parity gate (`tests/test_corpus_split_writer.py`) proves the payload-free
   blob equals a legacy full blob run through `build-index`.
   **Configuring the store is what selects these split read/write paths**
   (`Settings.corpus_split`): under the split the payloads live *only* in the
   store, so its address is the mode rather than something a separate flag
   states beside it — which makes the two states such a flag admits
   unrepresentable, a store configured but read past and the mode on with
   nowhere to read. With no store configured (the fixture loop, offline tests) a
   dev environment reads and writes a single self-contained blob. The address
   comes from the environment's **corpus base URL**, one setting per
   environment from which `fedcourtsai.paths` derives both halves; an
   environment may also name the content store on its own. It is wired at job or
   step level across the writer lanes (`run-pull`, `run-seed`, `run-repair`), the cell
   workflows, the back-test, the integration scenarios, and the analysis
   surface. `tests/test_workflow_cell_invariants.py` pins that one spelling and
   which workflows carry it, per workflow rather than as a count,
   so a corpus-reading workflow that declares no corpus address is a deliberate
   act; mirroring is best-effort — a store failure logs, never breaking the
   SQLite write.

   **Only a writer job's writes to the corpus file reach the store.** An
   addressed store is the read seam everywhere, but a mirror *write* passes
   three more gates (`casestore.mirrors_connection`): the process runs inside a
   GitHub Actions job — the runner sets that marker in every job, so no workflow
   declares it and no dev shell, codespace or bare script carries it unless
   exported by hand — the job's workflow enabled remote writes, and the written
   database is the configured corpus file under the corpus root. The switch
   (`FEDCOURTS_REMOTE_WRITES`, `Settings.remote_writes`) is how a workflow
   says which jobs write: the
   corpus writer jobs of run-pull, run-seed and run-repair set it on their own
   `env:` (run-repair's corpus job on an apply alone, since its dry run keeps
   its local prerequisites on the runner), and a workflow test holds that exactly the jobs assuming the
   read-write role set it and nothing else names it. A predict, evaluate or
   analytics job that ran a corpus write attempts no remote write even with a
   writable credential, and `corpus-push` refuses to run in an Actions job
   without the switch, so a writer job that lost it fails rather than
   publishing a blob whose payloads were withheld. A job without the switch
   logs once that it withheld. Anywhere else writer code runs, its corpus writes stay
   local, whatever credential the environment holds: a local dry run of a writer
   pass, or a script seeding a temporary database through the write helpers,
   attempts no remote write and logs once that it withheld. The marker and the
   switch are guards against accidents, not authorizations: anything that runs
   code can set either, so the credentials are what confine writes to the
   writer jobs — only they can assume the read-write role — and the guards only
   keep every other run from attempting one. Inside a job with the split on, a
   write withheld because its database is not the corpus file logs an error
   each time, since the blob keeps no payloads and they are then stored
   nowhere. The out-of-band pointer override
   withholds mirrors too. A transport injected in code
   (`casestore.set_active_transport`, as the tests do) is the code's own choice
   of store and skips the marker and switch gates (the pointer override still
   withholds it).

   **The mode is never wired beside the address.** `Settings` still accepts an
   explicit `FEDCOURTS_CORPUS_SPLIT`, which decides in both directions, and a
   dev shell or a test uses it to pin the mode outright (`scripts/corpus-env`,
   the offline fixtures). No workflow forwards it, and a test refuses one that
   does: a falsy mode reaching a job whose store *is* addressed turns the split
   off and makes every payload read answer empty from a payload-free index —
   green, and producing nothing.
2. **Derived judgments → the git ledger** under `data/`, where the
   schema/`validate`/PR-review machinery applies (see *The ledger* below).

The rule is **pack, don't proliferate**: millions of per-case files would choke
`git` even under LFS, so raw facts go to the packed index and the access-gated
store — while the reasoning stays readable text in git, because that diff is
the explainability trail a reviewer actually reads.

### Index retention: keep every version

`corpus-push` never overwrites and never deletes. Each push writes a **new
immutable object** at `index/sha256/<digest>` under the remote's prefix, and
nothing in the system removes one. The control is the explicit `Deny` on every
delete in the read-write role ([security.md](security.md)); the shape of
`fedcourtsai.corpus_remote`'s transport mirrors it, offering upload, download,
and existence checks and no list or delete primitive to call. So the prefix
only grows. The scale: the blob is ~1.1 GB and the writers hold twenty
scheduled windows a day (`run-pull`'s four pull windows and twelve live ones,
plus `run-seed`'s four historical ones), with dispatched runs on top
and several pushes possible inside one window. A measurement taken over
four live windows a day put the committed pointer's moves at a median of
**13 a day**, on the order of 14 GB a day of new objects. Each live window
commits a pointer, so at twelve live windows the estimate is ~21 moves and
~24 GB a day until a re-measurement at the current cadence replaces it. Either figure is a floor on the accretion, not a count of it: a push
whose pointer commit never lands still leaves its object behind.

Those figures are measurements and an estimate, and they age. The push rates
were read off the pointer's own history on **2026-08-28** (621 revisions since
2026-07-13), over four live windows a day; re-measure them from `git log --follow --format=%cI -- corpus/corpus.db.ref` on
`main`, and the blob size from `fedcourts corpus-info` after a pull. The
lifecycle rule below is sized against them, so a figure that has moved is a
reason to re-read that sizing.

The accumulation is deliberate. `corpus/corpus.db.ref` is a git file, so **every
pointer any commit ever carried stays resolvable**: check out a historical
commit, `corpus-pull`, and you get byte-for-byte the index that commit's runs
read, checksum-verified against the `sha256` the pointer itself records. That is
the index half of the reproducibility contract underneath the pre-registration
record — the scannable state any commit's runs read is recoverable whole, while
the bulk payloads a cell was provisioned rest on the content store's own
write-once discipline — and it holds only for as long as no object is ever
collected. Reclaiming the tail would buy storage by making old commits
unresolvable, which is the one thing the corpus is committed against.

Cost is therefore managed by **storage class, not deletion**. Keeping every
version is the one cost line with no asymptote: the Standard-resident window is a
constant, but the Glacier IR tail grows with the archive — at today's blob size
and push rate, about three dollars a month more for each further month of
history. A bucket
lifecycle rule transitions objects under the index prefix to **S3 Glacier Instant
Retrieval** 30 days after creation:

```json
{
  "Rules": [
    {
      "ID": "corpus-index-glacier-ir",
      "Status": "Enabled",
      "Filter": { "Prefix": "<prefix>/index/sha256/" },
      "Transitions": [
        { "Days": 30, "StorageClass": "GLACIER_IR" }
      ]
    },
    {
      "ID": "corpus-index-abort-stale-multipart",
      "Status": "Enabled",
      "Filter": { "Prefix": "<prefix>/index/sha256/" },
      "AbortIncompleteMultipartUpload": { "DaysAfterInitiation": 7 }
    }
  ]
}
```

`<prefix>` is the index remote's own key prefix, ahead of the `index/sha256/`
the pointer records — the corpus base URL's prefix plus the index segment
`fedcourtsai.paths` derives, which each operator holds out of band. The rule is
the **account owner's** to apply — this
repository holds no infrastructure-as-code for the bucket, the workflow roles
grant enumerated object actions rather than `s3:*`, and the read-write role
denies lifecycle configuration outright, because a rule installed there would
expire objects under S3's own principal and so route around its delete `Deny`
([security.md](security.md)). Apply it by
*adding* the rule to whatever the bucket already carries:
`put-bucket-lifecycle-configuration` replaces the entire configuration, so read
the current one, merge, and put back the union.

**A transition, never an expiration.** A lifecycle rule is age-based, and age
cannot tell it which object the committed pointer currently names — a writer
pause long enough would eventually catch the live blob. That is survivable only
because Glacier Instant Retrieval is instant: first-byte latency in
milliseconds, the same as Standard, with no restore step — nothing in the read
path needs `s3:RestoreObject`, so the read-only role's grant is untouched by
the rule. The difference is price: a per-GB retrieval charge, and dearer GETs
for the ranged readers that issue hundreds of them. So the worst case for a
rule that does catch the current object is a costlier week, not a broken
`corpus-pull`. An expiration, or a class that *does* require a restore (Glacier
Flexible Retrieval, Deep Archive), turns that same scenario into an outage —
and would need a permission no role holds to get out of.
Glacier IR's two billing floors are both free here: the 90-day minimum billable
duration costs nothing where nothing is ever deleted, and the 128 KB minimum
billable object size is irrelevant to a ~1.1 GB blob. The read side of the
contract is the same either way — historical pulls are rare and deliberate, so
paying retrieval for one is the right trade against holding the whole tail hot.

**Why 30 days.** Across the pointer's history the median gap between revisions
is under two hours and the longest is 47 (1.6 h and 47.4 h on the same
2026-08-28 read), so an object is superseded within hours and anything past a
fortnight is noncurrent with near-certainty; a
tighter threshold would already be safe. Thirty is chosen because the
difference is a *constant, not a growth term*: the threshold fixes how much of
the prefix stays in Standard — thirty days of accretion, ~430 GB at the measured
13 pushes a day of a ~1.1 GB blob and ~700 GB at the estimated 21 — while everything older transitions under either choice. A fixed extra fortnight of
Standard storage is
what buys a month of headroom for an unusual writer pause (an expired
credential, an upstream outage, a deliberate freeze) to be noticed and resolved
before ordinary reads start paying retrieval.

**The index prefix only.** The rule names `index/sha256/` and nothing else; the
per-case content store is deliberately outside it. Its write-once leaves have no
age past which they stop being read on a hot path — a `replay` cell provisions
the dated snapshot of an event that may be a Term old, and `cert-backtest`
replays historical snapshots wholesale — so a retrieval charge there would land
on exactly the scan-heavy consumers. The store also scales with case churn
rather than run count (only *changed* cases upload), so it is not the
accumulation this rule addresses.

**The second rule is hygiene, not tiering.** A ~1.1 GB push goes up as a
managed multipart upload, and the writer role that cannot delete also cannot
abort its own parts, so a push interrupted mid-upload strands them. Orphaned
parts bill as storage and show up in no prefix-filtered view of the bucket, so
only the bucket can clean them: seven days is far past any push that will ever
complete.

**Versioning does not overlap it.** The bucket keeps versioning on and a
lifecycle rule expiring *noncurrent* versions after a recovery window. Neither
touches the other: content-addressed keys mean supersession writes a **new
key**, never a new version of an existing one, so an index object essentially
never becomes noncurrent — the noncurrent rule is there to reclaim an
accidental overwrite. That is precisely why the transition has to be age-based
on current versions.

### The ledger (case-centric)

Everything in git is keyed by `case_id` / `event_id` (always derived via
`fedcourtsai.ids`/`fedcourtsai.paths`; `run_id` is a UTC timestamp), so a
single event's story sits in one subtree — the layout is in the README's *Data
model* section. **Why case-centric:** an evaluator reads one directory to see
all predictors' outputs plus the outcome; a new prediction touches only its own
run directory. The cost is that a cross-predictor leaderboard is a glob
(`fedcourts leaderboard`) — a cheap trade.

**Per-cell sidecar files** land beside each cell's judgment. `usage.json`
records the cell's token usage and estimated USD cost (rates in
`fedcourtsai.pricing`), captured from the engine's own run log — never the
agent's word — plus the cell's pipeline provenance (`pipeline_sha`).
`flags.json` (an `AgentFlags`) is a cell's **durable feedback channel**,
written only when there is a structured note to surface; the `collect` job
rolls every cell's flags into the run PR body, the Actions summary, and one
long-lived **agent-feedback** tracking issue, so the note survives the trigger
issue's closure, and `run-ops` surfaces recent flags. A mis-shaped flag never
fails its predict or evaluate cell: the stamp normalises it before `validate`,
marked and noted (*`flags.json`* in
[predicted-artifacts.md](predicted-artifacts.md)). `tooling.json` (an
`AgentToolingFeedback`) is solicited every run — a short self-report on the
cell's tooling, scanned by `run-ops` into a tooling digest, and read per run by
`collect` for its `used_corpus_query` line alone, which is the self-reported
side of the run PR's prior-availability note — the field asks whether the cell
*used* the CLI, and the note weighs that against what capture saw rather than
reading it as a verdict on the corpus; advisory, never gating. A mis-shaped
report is normalised by the stamp too, short of supplying a `used_corpus_query`
the cell did not answer or reading a file that is not a JSON object (*`tooling.json`* in
[predicted-artifacts.md](predicted-artifacts.md)).
`retrieval_log.json` is the harness-captured tool-call transcript the
evaluators' leakage grading reads.

The judgment file itself (`prediction.json` / `evaluation.json`) also carries one
harness-written field, `process_version` — the stamp of the process that produced
the cell (prompt template + resolved registry config, hashed to a content
`digest`). Like `usage.json`, it is the harness's word, not the agent's: a
post-agent `stamp-cell` step injects it from the registry in force at run time.
Headline metrics partition on this digest so the shakedown is
excluded from the frozen board without deleting it. See
[process-version.md](process-version.md).

**Repo-level roll-ups** sit outside the per-case tree, each a deterministic,
offline function of the corpus regenerated and committed for review: the
`metrics/` artifacts (leaderboard, claim-scores, backtest, statpack, and the
court-facing docket pack) and `data/scope/scope.json`, the published
prediction-scope decision (`predict_eligible` / `predict_excluded` / reason /
`sample_weight`) for the already-public case set. All six refresh together in
the analytics workflow's `metrics-refresh` job, on its weekly schedule or on a
dispatch naming that mode. Four of the six are corpus-gated: backtest,
statpack, the docket pack, and the scope manifest run only with a corpus on
disk, because regenerating them without one would replace the real record with
an empty pack, while the leaderboard and the claim-score board read the
committed pack and the ledger and run either way. The scope manifest and the docket pack read opposite sources, so their
disclosure properties differ. The **scope manifest** (`fedcourts
scope-manifest`) is enumerated from the committed `data/cases` tree alone,
never a corpus scan, so it discloses only the already-public set and cannot
enumerate the wider ingested corpus. The `data/qp-topics/` artifacts are
**not** roll-ups, and all six carry the deliberate disclosure exception argued in
`docs/qp-topic.md`. `qp-topic-reference.json` is hand-authored judgment (the
`qp-topic-v0` measurement baseline), and so is
`qp-topic-reference-applications.json` (the `qp-topic-v1` application block)
and `qp-topic-reference-petition-dockets.json` (the `qp-topic-v2` block for
petitions with no stored questions);
each is edited only in an interactive session and only via its own reviewed staging PR —
neither the deterministic writers nor any workflow regenerates any of them. `qp-topics.json` is machine-produced and appears once a
labeling run has produced one: the per-case labels, written by
`run-analytics`'s agent-backed `qp-topic-label` mode (`fedcourts qp-topics`,
which refuses to write below the publication gate) and landed as a PR to
`main` on the fixed `qp-topics/refresh` branch, which merges unattended once its
required checks pass, the `paths` jail among them. It is an
**accumulating** artifact — the labeling frame outruns one dispatch, so each run
labels a batch derived from committed state and the file is the union of every
batch, carrying a per-batch ledger and, on each row, the batch that first
published it (`docs/qp-topic.md`). The write is still a whole-file replacement:
the accrual happens in `fedcourts qp-topics`, from the committed copy in the
run's own checkout, which is why that mode must be dispatched from the ref
carrying the newest artifact. `qp-topics-applications.json` is its
`qp-topic-v1` counterpart over the application frame, written the same way by
the `qp-topic-label-applications` mode and landed on its own fixed
`qp-topics/applications-refresh` branch.
`qp-topics-petition-dockets.json` is the `qp-topic-v2` file over the listed
petitions with no stored questions presented, written the same way by the
`qp-topic-label-petition-dockets` mode and landed on its own fixed
`qp-topics/petition-dockets-refresh` branch. The docket pack and
`fedcourts topic-cut` read all three, each as a cut of its own. The **docket
pack** (`fedcourts
docket`) aggregates the whole corpus — it publishes counts and rates over every
ingested row, never a row itself — so it moves whenever the corpus does, and the
committed copy is a point-in-time snapshot the weekly metrics refresh
regenerates (see [cli.md](cli.md)).

`data/schedule/schedule.json` is one of the two repo-level files the **live poll**
writes (the other is the term calendar below), beside the per-case outcomes and event records: after each cycle, `fedcourts live-poll` rebuilds it
from the corpus it just refreshed, and it rides that window's data commit to
`main`. It carries three dates per public docket, each read off the docket's
entries by the live poll: the conference the docket is distributed for while it
is undecided at the petition or application stage (`distributed_for_conference`,
published as `next_conference`), the day a granted case awaiting its merits
decision is set for argument (`argument_set_for`, as `argument`, until an
argument on or after that day is read), and the newest stated response deadline
while the docket is undecided and the response is still owed (`response_due`,
while `response_due_state` is `due`). A row exists when any one of them is in
play. Beside the dates, each row carries the petition's conference history
(`conference_history`, as `conferences`: every conference it was distributed
for, in docket order, each marked `relist`, `reschedule` or another move) and
`relists`, the exact relist count that history gives; both are null on an application,
whose history is not read, and on a docket the poll has not read since the
column existed. Each date is published as upcoming only while it is on or after the
schedule's `as_of`, and as null with a stale reason (`conference_passed`, or
`passed` on an argument day or deadline) once it has passed, so the public site
never shows a past date as upcoming. Like the scope manifest it is enumerated
from the committed `data/cases` tree alone. It is display data for the site's
case timeline, joined onto the big-case board as `schedule` (every upcoming
date, earliest first) and `scheduled` (its conference entry): it is not a
prediction-ledger record, since a schedule moves on every relist, reschedule and
extension, and no cell is provisioned with it. The board row carries the dates alone, not the
schedule's `as_of`, so the daily board moves only when a case's date or the Court's next
conference day does. A
failed build warns and leaves the committed file as it was (the new file is
written beside it and renamed over it); it never fails the poll. `fedcourts schedule` rebuilds it by hand from
a pulled corpus.

Beside it sits `data/schedule/term-calendar.json`, the Court's own conference
calendar, which the same poll refreshes before it rebuilds the schedule: once
a UTC day after a read succeeds, and again each window while the day's read is
refused (`fedcourtsai.term_calendar`). It is read from the
Court's *Case Distribution Schedule* PDF for the October Term the day falls in
and, once the Court publishes it, the next one: one session row per conference
day, the one the summer lists go to marked as the Term's long conference, and
every distribution row behind them, with each document's URL and SHA-256. The
schedule reads it for one field, `court_next_conference`, the Court's first
conference on or after `as_of`, set even when no public docket is distributed
for that day. The big-case board copies that field above its rows, with the
count of its rows distributed for that day so far, which is where the public site
reads it. It fails closed: a served schedule that
does not parse whole (for instance an unrecognised line, a title naming another
Term, a conference outside the Term's window, a row distributed on or after its
conference, a document over the size cap, or anything but exactly one
conference taking the summer lists) leaves the committed calendar as it
was and emits a `::warning::`, the fetch is bounded at two minutes across both
documents so it cannot hold the poll, and nothing writes a calendar without sessions.
Like the schedule it is display data and never a cell input; the
long-conference rule salience and selection key on does not read it.
`fedcourts term-calendar` refreshes it by hand.

### Credentials and access roles

The corpus remote and the content store are private S3 behind **GitHub OIDC** —
no static keys in workflows; two IAM roles split read-write (the corpus
writers) from read-only (every consumer). No config file carries credentials
or the bucket URL; each job (and each operator) supplies the corpus address out
of band — a **base URL**, one per environment, from which `fedcourtsai.paths`
derives the index remote and the content store alike, or a store named on its
own — and
boto3 takes its credentials from the environment. The full wiring — roles, the
per-workflow
access table, trust scoping, bucket posture — is single-sourced in
[security.md](security.md). The CI gate has no remote, so it runs the offline
half: `fedcourts corpus-status` checks the committed bookkeeping is internally
coherent (blob out of git, pointer well-formed, metrics committed, ranged
layout); the online pull/push stays with the corpus-writer workflows that hold
the credentials.

One address per environment is the point: the index remote and the content
store cannot then answer from different environments, the split mode follows
from whether a store is addressed at all, and a new environment costs one
setting rather than a pair that can disagree. The store layout's version
travels in the derived segment, so a format migration rides a promotion —
where the reader and the address it reads move together — instead of being a
settings edit racing one. An environment that instead names the index remote
(and, for the split, the content store) individually is accepted too: a named
half outranks the derived one, so the two forms can coexist while an
environment moves between them. The tooling also accepts `DVC_*` aliases for
the index remote so the Codespaces devcontainer secret — spelled
`DVC_REMOTE_URL` — keeps resolving; the newer names win when both are set.

### Corpus-writer coordination

`corpus/corpus.db` is one mutable SQLite blob behind one committed pointer, and
five writer jobs across three workflows mutate it. A blob has no merge, so the
pointer is last-writer-wins: concurrent or divergent-base writers would silently
drop each other's rows. Two rules prevent that: **one lock** — every writer job,
in `run-pull` (pull, live, enrich), `run-seed` (historical) and `run-repair`
(the maintenance bench), shares the
repo-level `corpus-write` concurrency group (`cancel-in-progress: false`), so
corpus writers never run simultaneously even across workflows. run-repair's
two ledger-only jobs, the re-grade and the vote writer, join the group without
touching the corpus: each commits to `main` on the same push path, so it
serializes against the pointer commits rather than racing them. The vote,
application back-fill and opinion-record writers run on an apply only, after
their parse job has finished, so the lock is never held through a fetch
campaign: the credential-free parse job that fetches and the read-only
projection job before it take no lock, since holding it for a read would queue
the scheduled windows behind it. Each writer pulls the corpus fresh inside the
lock (the vote writer reads none), applies and pushes in the same job, so
nothing pulled before the lock is ever pushed. The decision-record job joins
the group on an apply only, for the same reason: its dry run reads and pushes
nothing. Its selector-validation job is
deliberately outside the group — it holds no credential and writes nothing, so a
malformed dispatch is refused in seconds instead of queuing behind a walk to be
told about a typo — and **reset to
the live tip before mutating**: because
`actions/checkout` pins the run's *creation-time* sha, each writer job first
`git fetch`es and `git reset --hard`s to the current tip of the default branch
before `corpus-pull → mutate → corpus-push → commit the pointer`, so it
always builds on its predecessor's writes (an unrelated tip advance after the
reset rebases cleanly; a pointer conflict aborts the rebase and fails loudly).
The commit-and-push is one shared retry loop —
`.github/actions/commit-corpus-to-main/push_with_retry.sh` — that every writer
reaches: the `pull` and `live` jobs through the `commit-corpus-to-main` composite
action wrapping it (the action adds the stage/commit/no-op guard), and the
historical walk's per-chunk checkpoint and its sweeps, and every one of
run-repair's passes, by calling the script directly. It rebases onto any advance and retries a *transient* push failure (a
GitHub `commit_refs` blip, not a branch advance) with exponential backoff, long
enough to outlast a brief server hiccup; a genuine pointer divergence still fails
loudly and immediately.
The content store needs no such lock: its per-case objects are write-once and
its manifests versioned, so concurrent mirrors cannot drop each other's data.

### The ranged read backend and the blob's physical layout

`fedcourtsai.corpus_ranged` implements **ranged remote reads**: a read-only
SQLite VFS (apsw) that queries the immutable, content-addressed blob in place
on the remote, serving page reads from block-aligned S3 ranged `GET`s (fixed
256 KB blocks through a per-connection LRU; the file size comes from the
committed pointer, so the object is never `HEAD`ed). Immutability is what makes this
sound with **no consistency machinery**: the committed pointer names one exact
byte sequence, so a reader can never observe a torn write. The VFS serves the
main database only; SQLite's own scratch files, such as a sort that outgrows
the page cache, go to local temp disk through the default VFS. The blob's physical
layout is a contract with that access pattern, and the writers guarantee it:
**64 KB pages** (a B-tree descent costs a handful of round trips) and a
**non-WAL journal mode at rest** (a WAL reader needs the `-wal` sidecar, which
never ships). `corpus.connect` creates every database with this layout, each
writer command (and `corpus-push` itself) rebuilds a drifted file (`VACUUM`)
before the push, and `fedcourts corpus-status` fails on a drifted local file —
enforced, not remembered. The retrieval read paths are index-served (pinned by `EXPLAIN
QUERY PLAN` tests), keeping a ranged point lookup at KB scale.

Read-only consumers go through `corpus.connect_readonly`, which picks the
backend from the corpus-backend setting (or an explicit override): `local`
opens the pulled file through `corpus.connect_local_read`, which never changes
its bytes — a blob already at the reading code's schema is opened strictly
read-only (SQLite `mode=ro`), and an older one (a checkout whose code adds a
column the published blob predates) is read through a migrated temporary copy,
made once per process and removed at exit, so the reader still sees every
column (a process killed before exit, by SIGKILL or an unhandled SIGTERM,
leaves its `fedcourts-corpus-read-*` directory in the temporary directory to
remove by hand). Every `fedcourts` command is its own process, so in that window each
local read command pays one full copy of the blob — time and temporary disk
the size of the blob (about a gigabyte for production's) — until the next
writer publish carries the new schema; `migrate=False`, as
`corpus-info` passes, opens the blob as packed and never makes the copy. The
read-only commands that open the local file directly (validation, analytics,
the back-tests, the salience replay, the cleanup scan) use the same seam, so
a pulled blob keeps matching its pointer's sha256 until a writer or
maintenance command's `--apply` rewrites it, which `corpus-info` and
`corpus-pull` then report. A maintenance command opens the file through
`corpus.connect_maintenance`: the writer seam (`corpus.connect`) on `--apply`,
and `connect_local_read` on its default dry run, so a dry run against a blob
older than the code reads a migrated temporary copy and leaves the file alone.
In the window after a schema-adding promotion, each such dry run pays that
copy, as a read command does; once an apply in the same job (a prerequisite
pass, say) has migrated the blob, later dry runs open it read-only and copy
nothing.
`ranged` resolves the pointer the read paths honor —
the out-of-band override when set, else the committed one — against
the out-of-band remote URL; writers never use this seam. Each ranged connection
reports its `GET`s and bytes fetched to stderr — the per-query egress evidence
retrieval logging and the integration check consume — and the transport is one
callable `(key, byte range) -> bytes` (boto3-against-S3; offline tests
substitute an in-memory stand-in) — and that callable is the one place remote
flakiness is absorbed: a *transient* fault (a 5xx, a throttle, a dropped
connection) is retried a bounded number of times on a short jittered backoff,
each retry announced on stderr as a `::warning::` naming the key and range so
the flake rate is countable from a run log, while a *permanent* one (a 403
from a role that cannot read the remote, a 404 from a drifted pointer) fails
immediately and loudly rather than being smeared over a retry budget.
Credit: michalc/sqlite-s3-query and
litements/s3sqlite (both MIT) are the reference implementations; this is
in-repo so it is typed, tested, and reviewed under the same gate.

### The corpus query sidecar (the `service` backend)

The decision behind the fourth backend, recorded here because it settles the
agent retrieval contract. The ranged backend needs cloud credentials **in the
calling shell**, and the callers that matter most are agent cells processing
adversarial docket text: two engines held read-only AWS credentials as an
accepted residual, and the third (Gemini)
could not run ranged queries at all — its CLI's env sanitizer refuses to allowlist
any credential-shaped variable name, which made corpus retrieval an accident
of harness rather than a level surface. The alternatives were to accept that
asymmetry, or to hand the third engine a credentials file (levelling *down* —
three exposed shells instead of two). The decision levels *up*: corpus
retrieval becomes a **query service**, so that no agent shell holds any
credential. The cell workflows launch the sidecar with step-scoped
credentials (see the security runbook, whose cells-hold-credentials residual
this retired); the same pattern also serves the CourtListener MCP tools —
`fedcourts mcp-serve`, the tokenless MCP sidecar whose client configs carry
only a localhost URL.

`fedcourts corpus-serve` (`fedcourtsai.corpus_service`) serves `query` and
`open-events` over localhost HTTP. The process holds the one corpus connection
— and, in a cell job, the cloud credentials from *its own* step environment —
while callers set `FEDCOURTS_CORPUS_BACKEND=service` plus
`FEDCOURTS_CORPUS_SERVICE_URL` (a name the Gemini sanitizer accepts) and keep
running the identical `fedcourts query` commands. It is a transport change,
not a new surface: rows are shaped by the same `corpus.prior_payload` on both
paths (byte-identical output, pinned by tests), and each response carries the
ranged connection's per-request `GET`/byte delta, from which `query` prints
the same `ranged corpus reads:` stderr evidence line (`open-events` stays
silent on both paths, as it always has). A docket-number lookup is resolved
sidecar-side, where the corpus is, under the replay clock the request carries:
`query`'s rides its `PriorQuery`, and an `open-events` request names its case
by exactly one of the docket id and the docket number, and carries no clock:
the events it lists are the docket's current state, which no clock masks, so
a clocked request is refused and points at `query`. A warm sidecar cache honestly
reports `0 GET(s)` — the held connection keeps the ranged block cache warm
across a cell's whole query budget, so egress *drops* relative to
one-connection-per-invocation. The startup transfer is charged to whichever
request triggers the lazy open: in the workflow flow that is the launch
step's health check (visible in the sidecar log), so the agent's evidence
lines carry only its own queries' costs.

Deliberate minimalism, and its trade-offs: the server is single-threaded
stdlib `http.server` (nothing in the read stack is thread-safe; localhost
queuing is fine at a cell's query volume), the wire contract is a `/v1/` path
plus a `schema_version` literal on pydantic models with both ends always built
from the same checkout (so it is an internal protocol, deliberately not in the
exported data schemas), and a request that fails — sidecar down, backend error
— degrades exactly like a failed query today: stderr diagnosis, exit 1, the
cell continues on provisioned inputs. A hung upstream read blocks the
single-threaded server (including its health endpoint) until the transport
times out; if the sidecar is ever shared beyond one cell, a threaded server
with a connection lock is the named fallback. `full` rides the wire contract,
and the opinion-body hydration it triggers lives in the shared payload shaper,
so the service serves a full body with no client change — the sidecar is the
credentialed process, which is what lets a credential-free cell ask for one.

### Provisioning: how a cell gets its record

The predict/evaluate provisioning commands (`provision-snapshot`,
`materialize-event`) source a cell's inputs — the point-in-time snapshot and
its filed-document text into the case-level `record/`, the event definition
into `events/<event_id>/event.yaml` — from the **content store**
(`--corpus-backend casestore`, the default under the corpus-split mode, so the
whole forward fleet reads one store without per-command flags; an explicit
`--corpus-backend` still wins), proven byte-identical across backends by a
parity gate (`tests/test_provision_casestore.py`).

A third command writes into that same `record/` and reads the store a different
way: `provision-opinion` stages a decided case's majority opinion at
`record/opinion/` for an **evaluate** cell to grade a semantic claim against,
on a `run-evaluate` step that runs on every cell and stages nothing where the
corpus holds no body. The body is the Court's own opinion where the per-opinion
record stores it, read from the `opinion_texts` pointers and the content store,
and otherwise the body enrichment linked to the row (on every cell the step
also stages every writing of the decision, from the same pointers). It
does *not* take `casestore` — the presence bit and the citation it stages are
index facts and the content store exposes no rows — so it reads the row over
`local`/`ranged` while the body half routes itself through the payload read
source described below. Its own slot rather than a filed document, because an
opinion postdates every predict moment and `record/documents/` is cut by date
alone; the predict lane never invokes it, which is the guarantee on an ephemeral
runner — and `provision-snapshot` also clears the slot before writing a record,
which is the one that holds in a reused tree.

*Which* point in time the record is sourced at is the cell's declared moment,
not the corpus's newest read: where a cell names an event that declares
a moment, `provision-snapshot` places it at the day after that event opened,
cutting the snapshot's proceedings and the documents there, and records the
instant as `context.cutoff`. On the interim arrival moment that day is only the
outer bound — the snapshot stops at the docket entry that opened the event, and
`context.cut_kind` / `context.cut_anchor_index` record that boundary — and a row
whose opening entry cannot be anchored is refused rather than cut at the date.
On a moment whose trigger is one docket entry — the CVSG invitation, the
response request, the filed response — the placed snapshot must carry that
entry: a stored snapshot is taken as `dated` only where its trigger falls on
the day the event opened, and a cell no stored payload shows it on is refused.
The refusal is a membership rule as well as a placement one, and plausibly
outcome-correlated: a re-owed cell whose application is decided in the
meantime is then refused by the forward gate, so quick dispositions are
under-represented. Where the stored latest payload disagrees with the event's
date or carries degraded proceedings, the refusal never clears and the attempt
cap retires the cell; no artifact records which cells that was.
The terminal-refusal gates below run on the latest
payload first, before any cut — a disposition filed after the cutoff is exactly
what a cut would otherwise hide. See [cli.md](cli.md) for the flag, the two
provenances, the two cut kinds, and the moments the cut does not apply to.

The `casestore` backend has no query surface, so `query` / `stats` / `open-events` / scope reconcile read
the index — locally pulled or ranged in place — and `cert-backtest` replay
reads its redacted snapshots from the store through the payload read source.
The CourtListener opinion body (`cases.opinion_text`) is the payload the index
does not hold, and two readers need it: `query --full`, which hydrates each prior's body inside the shared payload
shaper so the CLI and the query service behave identically — the sidecar is the
credentialed process, which is what lets a credential-free cell ask for a body
at all — and `provision-opinion`, which stages one case's body into its
`record/` slot where the per-opinion record stores no opinion of the Court for
it. Both go through `corpus.opinion_body`, the single definition of
which half of the estate holds the text, so the two can never disagree about
that body. The hydration is gated on
`full` *and* on the row's retained `has_opinion` bit, so the default path never
leaves the index and an opinion-less prior costs no store request. It degrades
rather than fails: a case whose `case.json` was never mirrored, and a store that
cannot be read at all, both yield an empty body, because the rows are shaped and
emitted one at a time and a raised error would truncate the result stream.

Two **preconditions** gate whether a body actually comes back, and one write
satisfies both: `has_opinion` is set only from a non-empty `opinion_text` at row
construction, and `case.json` is mirrored only by `upsert_rows` — so a body that
does not arrive through the ingestion upsert reaches neither the bit nor the
store. **Opinion enrichment** (`enrich-opinions`) is the channel that supplies
it. Per case it resolves the published opinion cluster by either of two routes —
the docket's own `clusters` links (a stored REST-shaped snapshot's where there
is one, else a docket fetch's) and, where those are empty, the clusters
upstream joins to the case's court and docket number — takes the cluster's
reporter citations and `citation_count`, and takes the first sub-opinion's
`plain_text` as the body; the row then goes through the same
upsert every other channel writes through, so the presence bit derives and the
content store re-mirrors in the same step. Only the *body* is conditional: a
cluster whose opinion carries no extracted text still lands its citations,
rather than having a body scraped out of the HTML rendering.

Because `has_opinion` latches, a wrong body is permanent — the row stops
matching the pass's own predicate and no later run revisits it — so the pass
**refuses rather than guesses**: several candidate clusters are skipped
(nothing about them says which is the decision), a resolved cluster must name a
docket its route can vouch for — the one it was reached from on the docket
route, and on the number route a docket the pass fetches and finds to be in
this court carrying this number, since upstream's filter semantics are its own
and the presence bit latches — and an opinion whose upstream `type` marks it a
separate writing (a concurrence, a dissent) never becomes the case's body. Each
refusal is a counted line in the run's report.

Its **scope is its budget argument**. The pass walks the cert-granted SCOTUS
slice only — rows carrying `date_cert_granted`, which is grants and GVRs
together: ≈1,280 all-time (1,282 on the corpus blob pulled 2026-11-16) and
≈120–130 a Term — at up to four REST requests a
case resolved by docket number (docket, cluster list, the docket that cluster
names, opinion) and three by the docket route (docket, cluster, opinion),
dropping to two on the rare row whose newest snapshot is REST-shaped rather
than the live channel's, and to two on a case neither route resolves. So
≈5,100 requests bounds a sweep of the standing backlog in which every case
reaches its opinion, and ≈520 a Term bounds a
Term's new grants, against the held
Tier-4 ceiling of 1,400/day of which the four daily pull windows commit ≈360
(30 dockets × ~3 requests × 4 windows — see
[`config/tracking.yaml`](../config/tracking.yaml)). `--max-cases`
(default 50, ≈two-thirds of the 300/hr ceiling at four requests a case) bounds one
run's spend ahead of the client's own governor, so the
pace is the operator's choice rather than a race with the pull rotation — and
because the governor is per-process, not shared across runs, the pass is run
outside a pull window rather than beside one. Convergence is not monotone: a
grant that never publishes an opinion (a GVR, a DIG) is retried whenever its
turn comes round, and so is a decided grant neither route resolves — one
carrying no docket number to ask with, or one whose number upstream joins
several clusters to.

The walk's **first key is the git ledger's decided merits cases**: a case for
which `data/cases/<court>/<docket>/events/` already holds a committed merits
event **and** whose `merits_judgment` has latched goes ahead of the backlog.
Both halves are load-bearing. *On the ledger* is who the body is for — grading a
merits forecast is the only thing it is an input to — and without the key those
few dozen cases are the *last* walked, not the first: upstream mints a
current-Term grant one of the highest docket ids there is, so `case_id` order
puts the case the pipeline is waiting on dozens of capped dispatches behind
grants from a decade ago. *Decided* is whether there is a body to fetch at all,
and it is what keeps the promotion from costing more than it buys: the promoted
group is walked **in full** before anything else, so promoting a pending case —
whose opinion does not exist yet — would spend a whole dispatch's `--max-cases`
on guaranteed `no_cluster` verdicts and stop the ≈1,200-row backlog converging
until those cases are decided, which on a Term's calendar is months. A pending
ledger case therefore keeps its ordinary place in the rotation and is promoted
at the latch, which the live poll writes on a granted docket within a day of the
decision. The same arithmetic is the standing condition on the key: the backlog
advances only while the promoted group is smaller than `--max-cases`, which the
group's own convergence is what maintains — a decided case lands its body and
drops out of the predicate, where a pending one never would have. The run
reports `promoted`, the share of the cap that group took, so the condition is
read off the run rather than assumed. The ledger
read is one glob over the committed tree, with
[`pipeline/moments.py`](../src/fedcourtsai/pipeline/moments.py)'s declared
merits moments as the vocabulary.

The pass has **two production lanes**, and the second is scoped to the cases a
grading is waiting on. Every scheduled `run-pull` **live** window runs it as
`enrich-opinions --apply --awaiting-grading --max-cases 8`, right after the poll
that latches the day's judgments: the walk narrows to the cases whose committed
merits outcome records a judgment that publishes an opinion (not a DIG or an
equally divided affirmance) and resolved fewer than
`OPINION_HOLD_DAYS` (14) days ago — exactly the cases `run-evaluate`'s opinion
hold is holding or about to hold ([pipeline.md](pipeline.md#the-evaluate-queue-is-level-triggered-too)) — and
everything else stands: eligibility, the order, the cursor, the cap. The step
runs on the four full live windows a day (the `47 4,10,16,22` cron, and every
`mode=live` dispatch) and is skipped on the eight live-only ones, so the live
cadence does not multiply its spend. So a
body upstream already carries usually lands before the next daily evaluate tick,
one upstream has not published yet is retried every full live window, and a case the
hold has released is never walked from there again. Its spend is bounded the
same way the dispatch's is, at a fraction of the size: at most 32 requests a
full window (eight cases at four), 128 a day, only on a day with that many decisions still
missing a body, against the ≈360 a day the pull windows commit. It runs on the
same per-process governor and tier knobs as the pull job, in the live job's own
slot on the `corpus-write` lock, so it never stacks onto a pull window's spend.
The step is failure-tolerant by construction — `continue-on-error`, an inner
SIGINT timeout that unwinds an open transaction, and `corpus-push` settling (or
refusing) any hot journal a harder kill left before it publishes — so nothing
about the live pull depends on it, and the live summary carries the step's
outcome as a row on every window (`skipped` on a live-only one). The dispatched **enrich** job stays the lane
for the standing backlog.

`--case <court>/<docket>` (repeatable) narrows the walk to named cases, and it
is a **diagnostic rather than a second way in**: the applied lane is the
dispatched enrich job, which names no case, and a dev checkout's corpus role is
read-only, so a local `--apply` cannot be pushed anywhere. What it buys is a dry
run's answer about one case — which route reaches its cluster, whether the
cluster is ambiguous, whether the opinion carries text — without spending a
slice to find out. It narrows only: eligibility and `--max-cases` still decide,
and a named case the predicate does not admit is reported with its reason rather
than silently skipped. Getting a case walked in production is the ledger key's
job, not this flag's. A **last-attempted
cursor** then orders *within* each of those priority groups, and is what keeps
the residues from holding the head of either: an
applied run stamps `opinion_enrich_attempted_at` on every case it classifies —
enriched, no cluster, refused, 4xx on one of its records — through the same upsert the
enrichment itself writes through, and it takes never-attempted rows first (in
`case_id` order) and then the stalest stamp, so a case walked today sorts behind
everything still owed a turn. What stamps is what upstream answered *about the
case*: a 5xx, a transport failure, an unparseable body, or a 4xx on a collection
query — the question refused rather than the case — says nothing about the
docket, so such a case keeps its place — as does one the run never reached,
deferred behind a wall or left outside `--max-cases`. So the backlog
converges by re-running rather than by raising the cap past a fixed head — and
because a refused case stops before its opinion, a sweep's spend sits
below the bound above while the coverage it buys is only
the rows that reach a cluster. The
same arithmetic is why the pass is *not* pointed at the whole corpus: opinion
coverage at bulk scale is the replication channel's problem
([data-sources.md](data-sources.md)), not more REST.

Filling the bit for this slice is what makes the `--full` read path live, and it
lands bodies for exactly the population the merits forecast stream is about — so
a replay cell's prior retrieval can return full SCOTUS opinion text. The
retrieval cutoff (`decided_before`) and the mode contract are the controls that
keep that honest, and they bind wherever the bit is filled.

The **decision below** is filled by a sibling pass on the same budget,
`enrich-decision-below` (`pipeline/decision_below.py`). For a cert petition from
a federal court of appeals, not denied, it joins the lower court's docket on
CourtListener and stores the opinion on the judgment date (or the earliest
opinion filed after a judgment the court entered by order), with any amended
opinion or opinion on rehearing filed after it and before the SCOTUS docketing,
as a `decision-below`
document (an opinion's `plain_text`, or, for a cluster whose read opinions carry
none, CourtListener's `html_with_citations` copy with the markup removed) and
the docket record as a `lower-court-docket` document, both through
`upsert_documents`. Its rotation key is `decision_below_attempted_at`, stamped
with a direct column write (`stamp_decision_below_attempt`) on every case
upstream answered about, so a docket CourtListener has not ingested is asked
again after 30 days rather than every run. A case whose opinion is stored is
walked again on the same 30-day stamp, behind the never-attempted rows of its
tier, because upstream can receive a circuit docket's later entries, an amended
opinion or an order on rehearing after the first walk. Where the reader has
changed and a stored reading is known to be wrong, run-repair's
`decision-below-reread` pass clears the stamp of the cases it is named
(`fedcourts reread-decision-below`), and the fill takes each as never
attempted at its next window;
the window's case cap bounds the spend either way. The ledger's predicted cases and the salience selection
go first, because those are the cells the input is for. The `run-pull` live job
runs it as `enrich-decision-below --apply --max-cases 6` on the same four full
windows as the awaiting-grading opinion step, step-scoped and
`continue-on-error` like that step, so it spends about 24 requests a typical
window (four a case) and about a hundred a day, with its 3-minute timeout
bounding a worst-case window; `run-analytics`'s `decision-below` mode runs
the same pass as a 25-case dry run. Both kinds are staged for cert and merits
cells only (`provision.LOWER_COURT_STAGES`;
[document-provisioning.md](document-provisioning.md)). Within the selection the
newest petitions go first, so a petition docketed between two full windows is
attempted at the next one, and the predict backlog holds its cert **arrival**
cell until then (`held_decision_below`, bounded at
`pull.DECISION_BELOW_HOLD_DAYS` from the day the event opened). The provisioned
record moves by that document alone: the arrival cutoff is fixed at the day
after the event opened, so a cell minted a window later is cut to the same
information set and gains only the stored decision below.

The **Solicitor General's posted briefs** fill a gap no supremecourt.gov fetch
can: a docket the Court keeps on paper only under Rule 34.6 has no link behind
any party filing, so the selector stores nothing for it
(`pipeline/paper_only.py`). Where the United States is a party, the Office of
the Solicitor General posts its own filing, and `enrich-sg-briefs`
(`pipeline/sg_briefs.py`) stores it through `upsert_documents` under the kind a
cert cell already reads: the Office's petition as `petition`, its opposition
as `brief-in-opposition`, its cert-stage reply as `cert-reply`. Each row is
dated by the Court's own docket entry for the filing, read with the selector's
predicates: the earliest entry of its kind dated on or after the Office's
filing date (the latest, for an opposition), so it is cut against a moment no
earlier than the Court's copy would be, and a brief whose entry the stored
docket does not show yet waits. It
keeps no cursor: a docket leaves the class by holding every kind its entries
show, or by the Court lifting the rule, at which point the selector finds the
Court's own links and the freshness pass replaces these rows. The `run-pull`
live job runs it as `enrich-sg-briefs --apply --max-cases 4` on the same four
full windows as the two steps above, with no token, `continue-on-error` and a
4-minute timeout.

`provision-snapshot --refuse-terminal` (the forward predict path's guard —
`run-predict` in production, mirrored by the integration harness) refuses a
forward cell at the provisioning seam through three gates, mechanical-first:
the **record gate** asks whether the event's outcome already *exists* — a
committed `outcome.json`, the corpus event's `resolved` flag, or the row's
latched outcome for the event's stage. Under the casestore backend the
production fleet provisions from (the corpus-split default), the source
exposes events but no rows, so the row-level half consults the corpus index
through the ordinary read backend — the cell workflows' provisioning step
carries the index credentials beside the casestore URL — and when no index is
reachable the event-keyed checks still gate the cell while the skipped half
is a spoken warning. The **staleness
bound** (`--max-snapshot-age-days`, off at the default of 0; `run-predict`
arms it at 10 days, generous against the live poller's daily-ish refresh) refuses a snapshot old enough to predate a pipeline pause: such a
snapshot passes every content check by construction, because it was taken
before anything it should disclose happened, and its case may be genuinely
pending — the refusal is about the input being stale, not the case being
decided. On a trial event the age is counted from the day the corpus last
read the docket (`last_pulled`) where that is later, since an unchanged
district docket stores no new snapshot. The age it reads is the **latest** payload's, before any cut, so it
never reads a placed cell's own `snapshot_date`: a `truncated` cell's
`snapshot_date` *is* its cutoff, which dates the moment rather than the pull,
and a cell placed weeks back is not thereby a stale one — how far its frozen
placement sits behind the day it ran is a separate measurement
(`integrity.context_lag_days`, owed beside any figure over placed forward
cells; the rule is the `salience-replay.json` bullet in
[metrics/README.md](../metrics/README.md)). Only then does the **textual scan**
ask whether the snapshot discloses **its own event's** outcome. A forward
prediction on a decided event would be a mislabeled back-test. The question is
keyed on the event
(`--event`), because one docket carries several events' outcomes at once: a
granted cert docket's grant order is a disclosed *cert* outcome and is also
what opens the merits proceeding, so the entry that must refuse a cert cell
is the merits cell's own record. On the merits event the test is therefore a
parsed merits judgment (and, record-side, the latched judgment); on every
other event it is any entry reading terminal, any entry carrying a
machine-readable disposition order, or — on an application docket — a legible
interim disposal. The predict matrix applies the same forecastability
questions one seam earlier (`predict-matrix` drops a listed event the corpus
records resolved, and any listed merits moment whose row fails the selection
predicate's row arms — latched judgment or termination, a grant that no
longer opens a merits proceeding, a stale unparsed grant — wherever the scope
gate consults the corpus at all; under `predict.scope: all` neither does), so
a round whose events went stale while it waited on the review hold sheds them
at plan time instead of minting cells. For the resolved, latched-judgment, and terminated classes this guard
then re-refuses whatever slips through one by one; for the gvr-re-resolved
and stale-grant classes the plan seam is the **only** guard — the forward
record gate does not read those columns — which is why the re-check exists. A refusal
(exit 3) is a legitimate outcome, not an error — and it **short-circuits the
cell**: the workflow withholds the retrieval config, the
engine steps, and the event materialization, so a refused forward cell
produces nothing rather than a context-less prediction claiming a mode it
never had. The cell's status records `produced=false` and the collect census
warns per cell. The other non-zero provisioning exit — no snapshot in the
corpus at all — short-circuits the predict cell the same way, as does a
provisioning write that did not land complete (`assert-cell-record`, which
reads the record off disk rather than trusting the exit code): the provisioned
snapshot is every predictor's guaranteed-common input, so a cell that ran
without one would predict from priors and base rates alone while its output
claimed the shared baseline, and nothing downstream could separate the two.
An evaluate cell, whose provisioning carries no forward gate, keeps the
best-effort shape: it runs and records the gap under its prompt's headless
rule.

One trust boundary to keep in view: `record/context.json` is written by
provisioning but *lives in the agent's workspace* for the run, so the post-run
consumers that read it back — `stamp-cell` for the context block,
`record-retrieval --mode-from-context` for the log's mode — treat its
harness-written provenance as a statement about the writer, not
tamper-resistance, and accept its mode only inside the declared vocabulary
(anything else falls back to the caller's word, with a warning).

One direction under consideration — not a commitment: the cells could
eventually retrieve case records from CourtListener itself at run time instead
of a provisioned store read; the corpus would remain the system of record for
ingestion, analytics, and back-testing.

### Developer access (Codespaces and Claude cloud sessions)

Interactive data discovery belongs in a codespace or a Claude cloud session,
not a workflow. The remote
serves it in two modes, both strictly **read-only** (see
[security.md](security.md)): **ranged queries** for quick lookups
(`--corpus-backend ranged` on `query` / `open-events` / `corpus-info` —
per-query egress in KBs wherever an index serves the filter, which is every
exact-match filter and, off the partial index over the populated rows,
`--citation`. Two shapes are not lookups and should not be read as ones.
`--judge` matches on overlap with no index behind the predicate, so it visits
every row in the scope and costs it. And `corpus-info --text-coverage` walks
the documents of every live-slice case, tens of thousands of
rows, so under the split it is a content-store manifest round trip each plus a
full text body per stored document. Both belong with the scan-heavy work
rather than with the lookups) and **a deliberate full pull** for scan-heavy
exploration (`uv run fedcourts corpus-pull`). Default to ranged:
Codespaces runs on Azure and cloud sessions on Anthropic's hosts, so every full
pull from either is S3 egress.
Absent the override, either mode reads the blob the checkout's committed
pointer names, so a checkout on an old commit — or a branch off `staging`
between syncs, since data commits land on `main` only — reads an old corpus:
`corpus-info` and `corpus-pull` say so when that pointer differs from
`origin/main`'s as last fetched (read ranged with that pointer supplied as the
override before calling the vintage current). Separately,
`corpus-info` and `corpus-pull` say when a pulled blob's bytes no longer match
its pointer's sha256 because a writer or maintenance command's `--apply` ran
against it locally (the read-only commands and the maintenance dry runs never
rewrite it); a re-pull, or a ranged read, serves the published
bytes again. Such a local writer run stays local: outside an Actions job its
writes never mirror to the content store, whatever credential the shell holds
(*Only a writer job's writes to the corpus file reach the store*, above).

Credentials arrive as **user-scoped** Codespaces secrets — never repo-level,
never committed: the **maintainer** via IAM Identity Center (short-lived SSO
sessions assuming the read-only role, configured by the devcontainer's
post-create hook), **contributors** via a dedicated read-only IAM user's key
pair, provisioned on demand (see [security.md](security.md)). The hook exports
the corpus address into every shell — the base URL where one is configured, the
index remote's own URL otherwise — exactly the env contract the workflows
use; absent secrets it prints a note and succeeds — the offline fixture loop
and the full gate need no remote.

**Claude cloud sessions** (the Claude app's coding sessions, which run on
Anthropic-hosted VMs) read the corpus through a dedicated **personal cloud
environment**, chosen when the session starts, whose variables carry the same
env contract the codespace hook exports: `AWS_ACCESS_KEY_ID` and
`AWS_SECRET_ACCESS_KEY` for a dedicated read-only IAM user, `AWS_REGION`, and
`CORPUS_BASE_URL`. That user is separate from the contributor user but holds
the same production-only read policy, so both modes above work as they do in a
codespace. The environment's default network level reaches every
`*.amazonaws.com` host, which is what lets the reads through and also why the
session's egress cannot be fenced to these buckets. The key is readable by the model and by every command in
such a session, which is why it lives in that one environment rather than the
default (a session working on anything else never carries it), why it reads
production only and can write nothing, and why it is rotated and revoked by
the runbook in [security.md](security.md) (*S3 / the private stores*). A
session in that environment quotes a figure it reads with `corpus-info`'s
vintage, as any session with corpus access does. A session that has not been
started there has no corpus access; it asks the corpus-check lane
([corpus-check.md](corpus-check.md)) instead.

The **staging pair** (the lean real-slice corpus of
[security.md](security.md)'s staging-corpus runbook) is served by the same
read-only role — the maintainer's role-assumed flow; neither developer IAM
user is extended to it — and its address arrives as a further
user-scoped secret, `STAGING_CORPUS_BASE_URL` (or, for a pair named half by
half, `STAGING_CORPUS_REMOTE_URL` and `STAGING_CASESTORE_URL`, which the
switcher still accepts): the base URL is the same name the `staging` Actions
environment carries as the refresh lane's destination, deliberately, since
both hold the same value in a different config store.
`scripts/corpus-env` (invoked from the repo root) switches the whole env
contract between the environments — every accepted spelling of the base URL and
of the two halves, plus `FEDCOURTS_CORPUS_SPLIT` and the out-of-band corpus
pointer, together, because the `FEDCOURTS_`-prefixed aliases outrank the bare
names and a hand-rolled export of one spelling half-switches. Each knob is
written on every flip whether or not the target configures it, since a blank
value reads as an absent setting and is what clears the other environment's:
`scripts/corpus-env staging <command>` runs one command against staging (the
form that works from any shell, a coding agent's per-call shells included),
while `eval "$(scripts/corpus-env staging)"` flips an interactive shell and
`eval "$(scripts/corpus-env prod)"` flips it back. The pointer travels with
the pair because the staging index pointer is not committed: consumers
resolve the committed `corpus/corpus.db.ref`, whose digest names the
production blob, unless the out-of-band override (`Settings.corpus_pointer`)
names another published blob — and staging's arrives as a third user-scoped
secret, `STAGING_CORPUS_POINTER`, holding the seed run's published pointer
JSON verbatim (re-set it after each re-seed; the apply summary prints it —
the value is a delivery mechanism rather than a sensitive one: a digest and
a size, no URL or credential).
With the secret present the switch reaches **both halves** — casestore-path
reads of a seeded case's snapshots, events, and documents, and index reads: a
ranged `query`, `corpus-info --corpus-backend ranged`, `corpus-pull`. (A
staging `corpus-pull` is deliberate surgery: it overwrites the shared local
`corpus/corpus.db` with the slice, so re-pull production afterwards — prefer
the ranged backend, which touches no local file. The `local` backend never
consults the override at all; it reads whatever blob is on disk.) Absent
the secret, the content-store half still works, and a *ranged* read or
`corpus-pull` fails loudly as a missing key (the production digest against
the staging bucket).
The override passes the committed pointer's exact validation, key↔digest
binding included, so it only ever selects which already-published immutable
blob is read; writers never honor it — `corpus-push` refuses to run while it
is set, and `corpus-seed-slice` likewise refuses under it (that command's
source is pinned by its own `--source-*` options, so a flipped shell cannot
re-base what its rail refuses, nor — under the ranged backend — what it
reads; the `local` backend still reads whatever pulled blob is on disk, per
the surgery note above). The flip carries the staging store's address, which
is what puts the shell in the split mode: the slice is payload-free by
construction, so a shell reading it without the store addressed would find
every payload absent, silently.

That same silence is a standing trap on the **production** side too: a dev
shell with neither a corpus base URL nor a casestore URL set is
**casestore-blind** — a
payload living only in the content store (petition text, documents, the
snapshots the blob does not carry) reads as *absent* rather than
erroring, so a figure computed locally over payloads silently undercounts.
One surface says so on its own: `corpus-info --text-coverage` leads with a
`text source:` line naming the blob or the content store, ahead of every count
below it, and its `text frame:` line reports zero cases served where nothing
was readable. Everywhere
else there is no warning either way. Any figure derived from
petition text, documents, or content-store payloads must therefore come from
a writer-lane run or a shell `corpus-env` has pointed at a pair with the
split on — and must say which. Ledger-derived figures (`data/cases`) and
index-column reads are unaffected; they are in git and in the blob.

### Corpus schema

Each corpus row is a normalized, **labeled** record: identifiers, dates, the
realized `disposition` (making the corpus a ready-made back-testing set),
judges/panel/parties/attorneys/counsel, topic, citations, the live-parsed cert
signals, and
tracking state — defined and enforced in
[`fedcourtsai.corpus`](../src/fedcourtsai/corpus.py), with the column reference
in [corpus/README.md](../corpus/README.md). The SQLite format is internal; the
stable contract is the row schema, whose ids and `Disposition` vocabulary are
shared with the ledger models.

### Consumers of the historical corpus

- **Back-testing** — replay predictors against historical *resolved* events
  (outcome hidden at predict time): `fedcourts backtest` (the `backtest`
  stage → `metrics/backtest.json`) and the `cert-backtest` engine replay,
  which runs biweekly and spends only on a maintainer's release.
- **Base-rate aggregation** — `fedcourts stats` on demand, and the published
  **statpack** (`fedcourts statpack` → `metrics/statpack.{json,md}`, kept fresh
  by `run-analytics`'s weekly metrics-refresh job); its cert statistics count
  each live/historical-slice row once, as the one petition it is, and the
  per-Term array carries the
  cursor-derived filings census and walk-complete flags. The **docket pack**
  (`fedcourts docket` → `metrics/docket.{json,md}`) is the court-facing cut of
  the same machinery — the docket-composition sections plus a paid/IFP split and
  a pooled per-Term census, and no claim about this project's predictions.
- **Stakes reads** — the **big-case board** (`fedcourts big-cases` →
  `metrics/big-cases.{json,md}`, refreshed daily by `run-analytics`): the only
  **case-centric** published roll-up, and one whose whole input is the committed
  *predictions* ledger and the qp-topic labels artifact (for docket numbers), so
  it reads no corpus at all (`claim-scores.json` reads
  the evaluations ledger the same way). One row per predicted case, each
  predictor's current `big_case_score` and the mean over those that gave one. It
  is a panel opinion about which cases matter, never a forecast or a skill figure
  ([metrics/README.md](../metrics/README.md)).
- **Retrieval** — a handful of *relevant* priors at prediction time:
  `fedcourts query` (and `corpus.retrieve_priors`) — exact-match filters on
  court / topic / disposition plus overlap filters on judges and citations,
  ranked, defaulting to resolved cases and screening out the non-cert SCOTUS
  letter forms (`--include-applications` returns them). `--docket-number`
  looks up one docket by its normalized number instead (open or resolved,
  under the replay clock), and `open-events --docket-number` lists that
  docket's open events for an unclocked caller — the read for a companion,
  cross or held petition's state.
  Semantic / embedding similarity lands on the same query seam once embeddings
  are stored.

How much a back-test score is allowed to mean is fixed by the
**backtest-as-iteration doctrine** — forward predictions are the test set, the
back-test is the validation set, and timing rather than any retrieval wall
separates them — stated in full under *Forward vs retrospective* and *The
backtest-as-iteration doctrine* in [metrics/README.md](../metrics/README.md).

The live cells run over a `Runner` seam (`fedcourtsai.pipeline.runner`); an
offline `stub` backend writes deterministic, schema-valid artifacts with no
model call, and `fedcourts make-fixture-corpus` builds a tiny **synthetic**
corpus, so the cell mechanics are exercised in pytest with no remote, token,
or network.

## Historical — the Term walker

- **Trigger:** the `run-seed` workflow's cron windows (four slots a day, each
  sharing its hour with a live window it serializes with on the lock, or
  manual dispatch). Nothing an outside actor can file fires it: a
  `schedule` runs only from the default branch and a dispatch needs repository
  write. It shares run-pull's `corpus-write` lock, so it still serializes with
  the forward writers despite the separate schedule.
- **Each run** (deterministic, no agent, no API secret): loop
  `fedcourts historical-terms` in checkpointed chunks — walk the configured
  October Terms' docket serials newest-first from the persisted per-(Term,
  stream) cursors → ingest each decided petition through the shared
  live path, landing it already resolved (label, snapshot, baseline closed
  and marked `resolved_without_outcome`, OT2021+ documents provisioned) → push the corpus and commit the
  pointer per chunk (under the `corpus-write` lock) → write progress to the
  Actions step summary. Each window is a bounded chunk (≤40 min; the daily sweep window
  walks 25 to fund its trailing sweeps) under one App
  token, so no mid-loop token re-mint is needed. The cursors advance over every
  served serial (a 404 never advances them), so a capped or crashed run resumes
  gap-free; see [live-sources.md](live-sources.md) for the walk design.
- **What it keeps:** every decided petition, denials included. The walk must
  probe a serial before it can read the disposition, so declining to store one
  never saved a fetch — it only cost every rate computed over the result a
  denominator it had to reconstruct from weights. Corpus breadth is cheap; the
  expensive stages are predict and evaluate, which *select* from the corpus, and
  sampling belongs there because it is reversible there. Undecided petitions are
  skipped entirely (pending matters are the forward poller's charter), so the
  walker writes **no** predict/evaluate queue file, ever.
- **Re-walking:** a Term walked to its frontier is invisible to later runs, so
  run-seed's manual dispatch carries `refresh_terms` / `refresh_streams` (blank
  on every scheduled window): it runs `fedcourts refresh-historical --apply`
  after the pull and before the loop, clearing the named Terms' cursors so the
  reset and the re-walk it implies are one serialized operation under the
  `corpus-write` lock. Re-walking **adds rows** — every re-served docket upserts
  through the same latches, so no row is deleted and `case_id` never moves — but
  an unlatched column takes the fresh parse, so a tightened parser retracts a
  stale reading as well as adding a missed one (`docs/cli.md`).
  The CLI is dry-run by default; the cost is upstream traffic, not risk to the
  corpus.
- **Re-snapshotting named dockets:** re-opening a Term to refresh a known,
  enumerated set of rows pays for the whole serial range to reach a few of them,
  so run-seed's dispatch also carries `refresh_dockets` (Term-form numbers, one
  per line or space-separated): `fedcourts refresh-dockets --apply` re-serves exactly
  those and re-ingests each through the walk's own path, additive through the
  same latches. It moves **no cursor** — a targeted re-read is not a rewind — so
  it neither disturbs nor is disturbed by a walk of the same Term, and the
  walk's own rules still bound it: an undecided record is reported and skipped,
  and one whose case carries an open predicted event stays with the watchlist.
  Corpus-side on the repair case: the ingest seam records `outcome.json` only
  for an event still open, so a re-serve converges the row and leaves a
  committed ledger label to `converge-disposition-labels`. A number the corpus
  never held is onboarded outright, ledger included.
- **Maintenance sweeps:** after the loop, one window a day also runs eleven
  converging sweeps in order — `fedcourts dedupe-live-rows --apply` (merging
  live-minted duplicate rows; every committed event directory under the
  dropped id moves onto the survivor with its re-keyed row, or is retired where
  the survivor already defines that baseline in agreement, so the lane must
  stage the moved and retired `data/` paths in the same pointer commit — an
  uncommitted ledger half strands the directory under an id the corpus no
  longer carries until the next window's stranded sweep carries it), `fedcourts reconcile-scope --apply` (the
  predict-scope latch sweep), `fedcourts relabel-application-events --apply`
  (application baselines to their motion/interim identity), `fedcourts
  backfill-merits-judgments --apply` (the judgment a merits-bound grant
  received, or the termination of one that ended with nothing decided, whose
  open merits events it closes `resolved_without_outcome` with the reason
  `merits-terminated`; a bare mandate notation is left open for the parse),
  `fedcourts backfill-merits-events --apply` (the open merits
  forecast events on granted, undecided dockets — ledger `event.yaml` files
  staged in the same commit as the pointer, with the moment-column stamp
  `fedcourts backfill-event-moments --apply` riding the step first), and the
  attribution repairs (`fedcourts remove-unmintable-events --apply` then
  `fedcourts reopen-misattributed-outcomes --apply` — ledger deletions and
  rewrites staged in the one pointer commit, removal first so the entry-pinned
  case clears the reopen sweep's baseline-pair triage in the same window, each
  refusing to apply above its per-run blast-radius cap), `fedcourts
  converge-decision-dates --apply` (a denied petition's termination date, filled
  in from the row's own `date_cert_denied` — the order refusing the writ is the
  order that ends the docket, so the two name one moment; the grant side stays
  out, since a granted docket terminates at a later merits judgment no column
  holds, and two date guards decline a denial dated before its own filing or
  after the as-of day rather than propagating either into a second column. It
  converges rather than flaps only because the live channel's
  resolution parse dates a denial's termination too: `date_decided` is
  last-write-wins on upsert, so a sweep without that ingest default behind it
  would be undone by the next walk of the Term), and `fedcourts
  scrub-bulk-cluster-fields --apply` (the stored circuit slice's misjoined
  bulk cluster fields, dropped from the rows nothing re-serves — keyed on
  the fields no channel could have written to a non-SCOTUS row, the ingest
  projection's
  carve-out converged, refusing above its own blast-radius bound), and the
  three fill sweeps — `fedcourts normalize-docket-markings --sweep --apply`,
  `fedcourts backfill-response-fields --sweep --apply` and `fedcourts
  backfill-decision-record --sweep --apply` (the capital-case marking, the dated
  response signals and the merits decision record; each class is described
  with its run-repair pass under *[Maintenance passes](#maintenance-passes)*).
  The three read only the pulled blob and, for the latter two, the stored live
  snapshots in the content store; each writes a direct `UPDATE` of the index
  and commits the pointer alone. `--sweep` slices, and refuses only past a
  ceiling: at most the per-window cap in `historical.sweep_caps`
  (`config/tracking.yaml`) is written, in `case_id` order, and one ledger line
  — `would fill N; filled M; remaining R (cap C)` — goes to the run summary, so
  the remainder carries to the next window; a class found above its configured
  ceiling is written not at all and fails the step, since that size is a
  widened predicate rather than a backlog. Each
  is gated on the dedupe's success, the prerequisite run-repair holds the same
  passes to, so each reads merged rows rather than one half of a twin pair.
  Beside the walk, in three jobs of its own, the same window runs the
  **order-list vote sweep** (`fedcourts stamp-order-votes --from-plan --sweep
  --apply` in its writer), the `order-votes` pass's credential split run on a
  schedule: what it parses out of the Court's orders is written to committed
  outcomes, so the parse stays out of the job holding the read-write role, and
  it stamps settled orders onto committed outcomes
  under the `historical.sweep_caps.order_votes` cap and ceiling (see
  *[Maintenance passes](#maintenance-passes)*).
  On **every** window, not the daily one alone, three more jobs run the
  **OCR sweep** (`fedcourts ocr-recover-petitions --sweep`), the
  `ocr-recovery` pass as a standing sweep, split at the same credential
  boundary. A forward cell runs once, usually within days of the filing it
  reads, so a scan stored between two dispatches would reach its cell with no
  text; on every window a scan a live window stored waits at most one seed
  window, and the predict backlog holds the case's forward cells while it
  waits (`held_unread_scan`, bounded at `pull.SCAN_HOLD_DAYS`).
  `ocr-sweep-projection` holds the read-only role, walks the recovery class
  and writes the window's slice of at most `historical.sweep_caps.ocr`
  candidates: those a forward cell will read (an open event on an in-scope
  row that salience has not deferred, or an open merits event) stored within
  the last week first, newest first; then the older forward candidates and
  the backlog, each in class order rotated one cap further each window, so
  an unreadable head cannot take every window's cap. Above `ocr_ceiling`
  it holds the backlog and takes only the forward candidates, with a warning
  on the summary, because the walker storing older Terms' scanned filings
  grows the backlog faster than any window's cap drains it, and that backlog
  is the dispatched `ocr-recovery` pass's to drain under a maintainer's
  bound. It refuses the window only when the forward share is above
  `ocr_forward_ceiling`, which is an extractor or fetch regression rather
  than a backlog. The job is continue-on-error, so the run's `guard` keeps an
  *OCR sweep failing* pipeline-health issue for any window whose projection
  did not succeed. Its worklist carries each candidate's
  case id, kind, Court URL, page count and stored character count (how much
  text the row holds, never the text), and nothing else. `ocr-sweep-parse`
  holds no credential, installs the two OCR binaries, re-fetches and reads each
  item under a slice deadline, and writes the plan: the text it read. That
  text crosses under the OCR sweep's carve-out in
  [data-sources.md](data-sources.md) (*PII stance*). The writer, `ocr-sweep`,
  waits for the walk and downloads the plan and the projection's worklist by
  artifact id. It refuses the plan whole above the cap, off its shape, naming
  anything not on the worklist, or with a row not marked `ocr_derived`; skips
  a row whose stored document has left the class, moved its URL or changed
  its page count since the projection; writes the rest as the dispatched apply would; pushes the blob;
  and only then mints the App token for the pointer commit. The run holds the
  `corpus-write` lock until its last job ends, so with the sweep on every
  window the worst-case hold is about 115 minutes (the projection and parse
  beside the walk, then the writer).
  Dedupe
  first, so the latch pass weighs deduped rows; the event mint immediately
  after the judgment backfill, so pendency is judged on judgment columns as
  latched as the stored snapshots allow; each is idempotent, so a converged
  corpus costs seconds. All ride run-seed (gated to keep their daily cadence)
  because the corpus is already pulled and pushed there; the sweep window's
  walk budget yields time for them (25 min against the other windows' 40).
  The sweeps' step bounds still sum past what the job cap leaves after that
  loop: only a non-converged window or a stalled store pays them, and a cap
  hit cancels the run — losing the trailing sweeps and the verdict, which the
  guard job escalates.
- **What this lane does *not* carry:** a repair whose dry-run is a triage list
  a maintainer must read before an apply. Those have no scheduled moment to
  converge toward and fail by refusing as the expected answer, whereas a sweep
  above fails by not converging and refuses only on a widened predicate, so they live on the `run-repair` bench —
  see *[Maintenance passes](#maintenance-passes)*. The walker's dispatch inputs
  are therefore the walk-configuration family alone: `refresh_terms`,
  `refresh_streams`, `refresh_dockets`.

## Pull — forward freshness

- **Trigger:** an intraday cron (several windows a day), or a
  `workflow_dispatch` whose `mode` input picks the window to run. A window
  that succeeds records itself on its own Actions step summary; a failing
  window — or one cancelled mid-run (timeout, manual stop) — opens a `pull-log`
  issue for a human, which is the only issue the lane ever files.
  That write cannot start anything: no
  workflow keys on `issues: labeled`, so labeling triggers nothing — see
  [pipeline.md](pipeline.md).
- **Budget governor:** a per-run cap (`max_cases_per_run`) with
  **oldest-`last_pulled`-first rotation** and skip-closed/resolved, sized to
  the active CourtListener tier's ceilings. With `rotation_scope: live_polled`
  (the committed setting) the rotation reads two tiers of open SCOTUS dockets
  under a CourtListener docket id (a live-first docket's synthetic id cannot
  be fetched), with no general fall-through. First come the dockets the live
  channel has written, stalest first, skipping any pulled within
  `live_min_interval_days` (the backfill keeps the same spacing): the live channel keeps those current from the
  Court's own docket, so the pull is their cross-check. The slots they leave
  go to the backfill: dockets the live channel has not written, filed on or
  after `backfill_filed_since`, never-pulled first and newest filing first,
  where a refresh can find a disposition the corpus never recorded. The open
  SCOTUS rows with no filing date or an older one are left out: they are
  mostly bulk-loaded historical dockets left open for want of a recorded
  disposition. With `rotation_scope: all` the run's slots
  (`eligible_refresh_reserve`, set to the whole cap) are reserved for the
  stalest SCOTUS dockets, and the general rotation takes only slots the
  SCOTUS-open pool leaves empty. A refresh reads a docket's entries by
  following upstream's cursor (`docket-entries/` ignores a page number), at most
  `max_entry_pages_per_case` pages of twenty; a longer docket is recorded as
  failed with nothing written, so one bulk-loaded circuit docket with hundreds
  of entry pages cannot spend a window's hourly budget. A docket the corpus
  already holds is read **incrementally**: the docket, then the entries
  upstream modified since its newest stored CourtListener read less
  `entry_overlap_days`, merged into that read's entries by id (newest id
  first, upstream's order), so a long, quiet docket costs two requests rather
  than one per twenty entries. The merge base looks past a newer live-channel
  snapshot stored under the same case, a few snapshots deep. The docket is
  read whole instead once a day its id picks, one in every
  `full_read_every_days`, has passed since that read (the rotation does not
  reach a docket daily, so the day itself is usually missed). A refresh that
  comes a period or more after the last read is whole one time in
  `full_read_every_days`, drawn from a hash of the docket and the two dates,
  since the rotation's cycle can run longer than the period and the day rule
  would then read every docket whole; whole reads are then spaced about that
  many refreshes apart, with no upper bound. The whole read catches an
  entry deleted upstream or changed without moving its modification time. It
  is also read whole when its stored entries are not in upstream's order, so
  the first merge cannot read as a change, and when upstream returns a changed
  entry without an id.
  `pull-all` prints how many refreshes took each read. The one-docket `fetch`
  always reads whole.
- **Two forward jobs over the shared core:**
  1. **Refresh** active known cases (`pull_case`), routing changed cases with
     open case-baseline events onto the predict queue — a `predict_queued_at`
     stamp and a count, not a request: `run-predict` derives its own backlog on
     its own schedule from committed state and reads the stamp only for
     ordering and as proof that provisioning ran, never as a same-day hold:
     it is the only lane that mints, and such a hold would skip every case
     whose docket moved that morning. A case is
     kept off the queue if the refreshed docket already looks
     decided (its *latest* entry reads terminal, or its open events surfaced an
     unrecorded outcome). Such a case is diverted to the run's
     `predict_skipped_decided` list and surfaced on the job's Actions run log
     (the CLI's own output) instead of
     queued: a forward cell on a decided case would be a mislabeled back-test.
     The live job applies the same routing.
  2. **Detect resolution** of tracked open events → write `outcome.json`
     deterministically when the disposition is machine-readable, and record the
     owed grading on the evaluate backlog **when the ledger holds a prediction
     to score** (ground-truth recording is ungated; the evaluator fan-out is).
     No issue is filed for it — `run-evaluate` derives that backlog itself on
     its own schedule. Anything
     ambiguous lands on the runner-local **unrecorded queue**, surfaced
     per-case on the window's Actions step summary for maintainer triage; no
     issue is filed. A recorded cert **grant** that opens a merits proceeding —
     `granted` / `granted-in-part`, not a GVR or summary reversal, which
     terminate the case at the cert order — also mints the case's **open
     merits event** (`evt-order-judgment`, kind `order`, stage `merits`,
     opened on the grant date), so the granted docket stays in the live
     rotation and keeps polling toward its judgment instead of exiting the
     pipeline at the grant. On every later re-poll the
     already-attributed cert disposition is recognized as the record of the
     petition's resolution — a clean no-op, not a triage entry — until the
     judgment lands: the live ingest latches the parsed merits pair onto the
     row (`merits_judgment` / `merits_decided`, the shared
     `pipeline/judgment.py` parser the offline backfill also runs),
     detection resolves the open merits-stage
     event from those columns (`Outcome.judgment` plus the disturbed binary
     as `actual_granted`; an undated parse surfaces for triage instead of
     guessing a `resolved_at`), and the docket exits the rotation with its
     last open event. An open merits event is *usually* forecastable, but open
     is not the test: `store.forecastable_events` admits it on a row whose grant
     opened a merits proceeding, whose judgment is unlatched, whose
     proceeding is not recorded terminated, **and** whose grant is not stale
     (two Terms past with neither column latched reads as a decided docket
     the record never resolved, not a pending case — the shared bound
     `validate`'s stale-grant check reports on), so the granted docket queues
     a merits predict cell the way an application docket queues its interim
     one.
     The terminated arm is what separates the two: a case that ended with no
     disposition (a post-grant Rule 46 dismissal, a dismissal as moot, an
     abatement on the petitioner's death, a grant the Court vacated, a docket
     whose only terminal notation is the mandate) keeps its merits event open,
     because nothing
     resolves an event on a row carrying no judgment — but there is no longer a
     judgment to forecast, so the event stops earning cells and simply sits.

     Beside the merits pair the same ingest writes the **merits decision
     record** on every grant, the GVR and the summary reversal included:
     `merits_argued` (the docket's last argument on or after the grant) and
     `merits_decision_method` (argued and signed, argued per curiam, summary
     with an opinion, summary order, or DIG — `pipeline/decision_record.py`;
     [live-sources.md](live-sources.md) has the entry shapes). Nothing above
     reads them: detection, the mint, the forecastable gate and provisioning
     key on the merits pair and `merits_terminated` alone, and both columns are
     withheld from the `query` rows a cell retrieves. They are where the
     historical merits decision record lives — corpus-side, on the case row,
     with no outcome written to the git ledger for a case the pipeline never
     forecast, so the ledger holds only what was forecast — and `fedcourts decision-census` counts them per
     October Term; `backfill-decision-record` fills a stored row whose columns
     are null, applied as a standing sweep on run-seed's daily window and on
     run-repair's `decision-record` pass. The per-opinion
     half of that record — each opinion's kind, author, joiners and word count —
     is the corpus `opinions` table ([corpus/README.md](../corpus/README.md)),
     built by `backfill-opinion-record` from the Court's opinions, applied on
     run-repair's `opinion-record` pass and, for the current and previous
     Term, as a standing sweep on run-seed's daily window, and held corpus-side
     on the same terms. The same pass stores each writing's text in the
     content store, the corpus holding only its pointer (`opinion_texts`).
     So is the per-Justice vote half for a case the pipeline never forecast:
     `fedcourts merits-lineups` derives each decision's lineup from those rows
     and the pass's `opinion_benches` (who sat), read-only and never stored, by
     the rule the merits vote source stamps forecast outcomes with.
     `fedcourts justice-priors` rolls those lineups, with each case row's
     parsed judgment, into per-Justice majority, disturb and pairwise-agreement
     tallies per Term, pooled strictly before a given Term; also read-only. The
     statpack carries the per-Term tallies as its `justice_votes` section.

     An event pinned to one docket entry is never a claimant of its stage's
     disposition: it resolves on its own filing's terms, so an application
     whose submission line also names a motion ("Application for a stay and
     motion for leave to file …") extracts an interim-staged pinned event that
     neither receives the application's disposition nor takes the declared
     interim moments to triage.

     **One writer closes a declared moment.** The corpus `resolved` flag and
     the ledger `outcome.json` move together: detection's writer
     (`pipeline.outcome.record_outcomes`) is the only one that closes a stored
     declared moment, and it does so beside the outcome it writes.
     Re-extraction never derives the flag from the row's disposition; it
     carries the stored flag forward, so a moment detection declines — an
     unreadable or undated disposition, a stage it cannot attribute — stays
     open rather than closing with no ground truth. Open does not mean
     pending, so every reader that asks "is this still a live forecast" also
     asks the row: the predict fan-out's queue arms and the forward gate refuse
     an open moment whose row records its stage decided, a later moment (CVSG,
     arrival, the interim response moments) is never minted on a decided row,
     a cascade cell on one runs in `replay` mode, and the missed-forecast
     monitor counts it as decided with no outcome record. The one closure
     without an outcome is visible by construction: a baseline first minted on
     a row that is already decided (the walker's ingests, a docket discovered
     after its order) was never open for detection to see, so it lands
     resolved and marked `resolved_without_outcome` (`ingested-decided`), a
     mark the events upsert honours on an insert only. An entry-pinned event
     extraction closes on a citing order is outside this rule: it forecasts
     its own filing and carries no ledger outcome. Detection writes an outcome
     to a moment only if the moment opened on or before its `resolved_at`.

     **Re-docketed numbers.** The Clerk occasionally moves a petition to
     another number and re-enters the freed number for a different petition.
     The row keeps its id and takes on the new petition's caption and docketed
     date, so a moment opened under the earlier petition would receive the new
     one's disposition. Detection refuses it (`pipeline.redocket`), on every
     refresh channel and in both convergence passes. A SCOTUS moment's caption
     is read from its corpus event and from its committed `event.yaml`, which
     `materialize-event` never rewrites, a re-fired moment mint (a mint
     re-fires on every poll that still sees its trigger) rewrites with its
     committed title kept, and the outcome writer rewrites only beside an outcome, so it keeps
     the caption a committed prediction was made under. A
     moment is refused when either caption shares
     no party word with the row's current caption on the petitioner side, or,
     for a cert or merits moment opened before the row's current docketed date,
     on the respondent side. A side with no party word on either caption (an
     `In re` caption, a bare docket number, initials) is not compared. A refused
     moment lands on the unrecorded queue with the re-docketing reason and
     receives nothing, permanently: nothing relocates it to the petition's new
     number. Its siblings still resolve. A moved docketed date with the same
     parties is a date correction and is not refused.

     **Ledger-outcome convergence.** The poll rotations skip a decided row, so
     a moment detection declined on the poll that saw the decision is not
     tried again by the poll. The live cycle therefore ends its polls with a
     standing sweep (`pipeline.outcome.converge_ledger_outcomes`). Every
     declared moment on a salience-selected, in-scope SCOTUS row whose stage
     the row records decided, with no complete ledger pair — open, or closed
     by the corpus without an outcome; no `outcome.json`, or no `event.yaml`
     beside it, so a write interrupted between the two is finished next
     window — is re-run through the same detection beside the case's open
     events and recorded by the same writer, which validates both models
     before writing either. Its open sibling moments resolve from the same
     disposition in the same call. A recorded cert grant mints the merits
     event as the poll does only while its merits case is still pending and
     forecastable — no latched judgment, not terminated, inside the
     stale-grant bound, in scope — and never over an existing merits event
     or on a mootness basis. A gap is due when its stage was decided within
     the last 90 days (inclusive), or at any age when the case holds a
     committed prediction at that stage — an owed grade does not expire, and a
     lookback there would drop the late-fixed triage shapes, an
     outcome-correlated exclusion. The disposition basis and order markers
     are read from the **latest** stored snapshot, so they can differ from
     what the resolving poll would have written where later entries change
     the reading; a case with no stored snapshot, or whose stage carries no
     decision date, is surfaced on the unrecorded queue and never recorded on
     a guess.

     Due cases are attempted newest decision first. Per window at most 25
     cases are recorded and 100 attempted; a declined case does not spend the
     record bound, so fewer than 100 persistent declines cannot starve a
     recordable gap, and the cases left over carry to the next window. A case
     whose attempt raises (a content-store read error, say) lands on the
     window's failed list and the pass continues; if the pass itself raises it
     is skipped for that window, never taking the window's polls down with
     it. Its counts (recorded, unrecorded, failed, deferred) print on the live
     step's output. Idempotent, and routed into the same evaluate / unrecorded
     queues as a poll result, with a case the window's polls already put on
     the unrecorded queue listed once; an open moment it keeps declining is
     re-attempted, and re-listed, on each window it is reached while inside
     the lookback. Gaps older than the lookback with no prediction are the
     outcome pass's: run-repair's `lost-outcomes` runs the same detection and
     writer over every gap at any age, and marks the corpus-resolved ones it
     cannot attribute `resolved_without_outcome` with the reason
     (`no-snapshot`, `undated`, `opened-after-decision`, `redocketed`,
     `declined`; the trial stage's pass gives the same
     `opened-after-decision` mark to an event a maintainer's row dates as
     decided before it opened, [trial-stage.md](trial-stage.md)) — a
     first-mint `ingested-decided` closure it cannot attribute is re-marked
     with the pass's own reason, which says why it is still unrecorded. A
     merits event the merits backfill closed as `merits-terminated` is no gap
     while its row stays terminated, so neither pass re-marks it; a judgment
     that later parses clears the termination, and the convergence records the
     outcome over the mark. A `merits-terminated` event owes no grading, so
     the evaluate backlog leaves it out, and the missed-forecast monitor leaves
     it out too, since its question was never decided.

     **Ledger-outcome coverage.** Two populations, kept two ways. Inside the
     lookback, and at any age where the stage carries a committed prediction,
     the live poll and the standing convergence maintain it **continuously**:
     a decided declared moment on a salience-selected, in-scope SCOTUS row
     carries an `outcome.json`, or is open and listed on the unrecorded queue
     each window it is reached. Past the lookback with no prediction, coverage
     is only as current as the last `lost-outcomes` apply: that dispatch
     records every attributable gap and marks the corpus-resolved residue
     `resolved_without_outcome`, and a gap opening there afterwards waits for
     the next dispatch. So after an apply the ledger carries an outcome for
     every attributable decided declared moment on a selected row, predicted
     or not, and a decided moment there without one is either open (its
     detection declines) or closed and marked with its reason; the
     missed-forecast monitor's `no_outcome_record` lists both kinds. Outside
     that population — an unselected row, a circuit appeal, an entry-pinned
     event — an outcome is recorded only where the poll saw the event open
     when its disposition landed, so ledger outcomes there are not a census of
     decided matters. Anything that counts ledger outcomes beyond predicted
     events counts this population; the corpus, not the ledger, is the
     complete record of dispositions.

## Maintenance passes

The `run-repair` workflow is the maintainer's repair bench: the corpus and
ledger passes that fix what no channel corrects. It is `workflow_dispatch`
only — nothing schedules it — and it joins the same `corpus-write`
lock the walker and the pullers hold, so a pass can never interleave with a
window's corpus push.

**Why it is not a lane on the walker.** The two have opposite failure postures.
A standing sweep is idempotent and non-blocking: it converges toward a state a
window can reach on its own, and a hiccup must retry next window rather than
redden a walk nobody is watching; where one refuses, the refusal marks a widened
predicate, never the answer it ran for. A maintenance pass runs because a maintainer
read a dry-run ledger and decided; it fails by **refusing** — an apply without
its bound, a malformed cell id, a stamp the command declines — and a refusal is
the answer the dispatch was for. Absorbing one would report work that never
happened. Separating them also keeps the bench's growth off the production
workflow: a pass added here costs the walk neither a dispatch input nor a
`LOOP_BUDGET_SECONDS` conjunct.

Three passes are **both**: `normalize-docket-markings`, `response-backfill` and
`decision-record` write the index alone and fetch nothing — two fill null
columns only, and the third rewrites `docket_number` by the marking's exact
words, neutral to the identity join — so a window can converge them on its own,
and the walker runs their commands as standing sweeps in `--sweep` mode, sliced
at a per-window cap and refused only above a class ceiling rather than above a
maintainer's bound (*[Historical — the Term walker](#historical--the-term-walker)*). The
pass here is the route for a maintainer-read apply of a whole class in one
dispatch, under the refusing bound.

A fourth is both too, and differs in where it runs: `order-votes` fetches and
parses the Court's order documents and writes committed `outcome.json` files,
not the index, and the Court issues orders every week, so its class never stays
drained. run-seed's daily window runs it beside the walk as the same
three-job credential split this workflow uses (below), with the writer in
`--sweep` mode: at most `historical.sweep_caps.order_votes` new records a
window, oldest order date first, and a class above `order_votes_ceiling`
refused whole. The sweep never replaces a record; `replace-differing` stays a
maintainer's call on this pass.

A fifth is `opinion-record`, for the same reason: the Court issues opinions
through a Term, so the current Term's record never stays drained. run-seed's
daily window runs it as the same split over the current and previous October
Term (`backfill-opinion-record --sweep`), slicing in the parse, where the
fetches are: at most `historical.sweep_caps.opinion_record` documents a window,
two thirds newest decision first and the rest rotated through the older rows,
and a class above `opinion_record_ceiling` refused
whole by the writer. The dispatched pass stays pinned to OT2018–OT2025 under a
maintainer's bound.

A sixth is `ocr-recovery`: run-seed's window runs it as the same split
(`ocr-recover-petitions --sweep`), at most `historical.sweep_caps.ocr` documents a window,
and the dispatched pass drains the class under a maintainer's bound.

**One pass per dispatch, dry-run first.** `repair` is a single choice, so no
two passes can arm each other, which makes the documented procedure structural
rather than a convention. The procedure is two dispatches: `repair_mode: dry-run` tees the
pass's ledger to the run summary and writes nothing off the runner, the maintainer reads the
count off it, and a second dispatch applies with that count in `repair_bound`,
for the passes that take one.
An apply run's own in-run dry-run is a receipt, not a reading — nobody reads it
before the write. Eleven passes skip it: the distribution re-derivation, the
cert amicus back-fill and the sal-v5 cert-column back-fill, whose plans *are* their write sets, and the three fetching passes
(the OCR recovery, the document back-fill and the re-cut),
whose apply ledgers already state the class they found before writing; the
two vote-writer passes, the application back-fill and the opinion record, whose
every run fetches from supremecourt.gov again, so a leading dry run would double the pass's
traffic to the Court's site for a ledger the apply prints anyway; and the
decision-record back-fill, which runs in a job of its own where a receipt would
be one more full read of the content store under the read-write session. (The
response-signal back-fill, the same shape of pass, keeps its receipt because it
sits in the corpus job, where every pass leads with one.)
In each, the receipt would be bought with a whole extra full-population read of
the content store — the third, on a fetching apply, which already re-reads the
class as its own write witness — and on the document back-fill and the re-cut
it would also buy a second paced fetch for every candidate. `repair` defaults to
`none`, which
is refused outright: the form's initial state cannot start a corpus write.

**The five inputs.**

| Input | Shape | What it carries |
|---|---|---|
| `repair` | choice, default `none` | which pass to run |
| `repair_mode` | choice `dry-run`\|`apply`, default `dry-run` | write or not |
| `repair_bound` | string | the blast-radius bound: a positive integer, the count read off the dry-run ledger |
| `repair_target` | string | the pass's named subject — a parse label, a cell list, a Term, or the re-cut's case list |
| `repair_options` | string | space- or comma-separated switches from the selected pass's closed vocabulary |

`repair_bound` and `repair_target` are separate fields because they are
different kinds of thing: a bound is a count the validation checks as an
integer, a target is a subject with its own grammar. The application back-fill
is the one pass that takes both, a Term and the row count read off that Term's
ledger.
Offering either to a pass that takes neither is **refused**, not ignored — a
number left over from the previous dispatch is exactly how a bound meant for
one pass silently reaches another. `repair_options` is a closed vocabulary per
pass, and an unrecognized switch is refused loudly rather than dropped: a
silently ignored switch would have the maintainer read a ledger for one
population and apply against another.

Every refusal a step can reach is made twice. The workflow's first job after
the run gate,
`validate`, holds no credential and reaches no network; it runs the pass table
in `src/fedcourtsai/repair_passes.py` (standard library only, run by path from
a sparse checkout of that one file) over the five inputs, and every writer job
needs it, so a malformed dispatch is refused before an App token is minted, a
role assumed or the corpus-write lock taken. The step that acts on a field
refuses it again, and is the check of record; the refusals about the form alone
(`none`, an unknown pass, a bound or target offered to a pass that reads
neither) are the gate's only, since a step that never reads a field is safe
when it is set. The table holds each refusal in
the step's own words, so a mistake reads the same wherever it is caught, and
the table, the dispatch form and the jobs' gates are pinned to name the same
passes (`tests/test_repair_passes.py`). The table also holds how each corpus
pass's apply is committed (what it stages, its commit message, what it says
when nothing moved), which one step after the pass steps reads, so a pass step
ends at its write; the `documents` writer job, which lands the three fetching
passes, commits from the same record.

**What each pass accepts.**

| `repair` | Command | `repair_bound` → | `repair_target` | `repair_options` |
|---|---|---|---|---|
| `unlatch-overselected` | `unlatch-overselected` | — | — | — |
| `qp-backfill` | `backfill-questions-presented` | — | — | — |
| `rederive-distribution-parse` | `rederive-distribution-counts` | — (fixed in code) | parse label, **required in both modes** | — |
| `normalize-docket-markings` | `normalize-docket-markings` | `--max-rewrites` | — | — |
| `response-backfill` | `backfill-response-fields` | `--max-fills` | — | — |
| `ocr-recovery` | `ocr-recover-petitions` (the name is this lane's invocation string; the population is every fetched document kind, not petitions alone; split: `--emit-worklist`, `--worklist --plan-out` or `--probe-only`, `--from-plan --bind-worklist`) | `--max-cases` (a slice, not a ceiling — the parse adds its own `--deadline-seconds` — and it counts candidates, so a case holding two scanned filings spends two of it; at most 200, the most one worklist carries); the class is cut per kind in the ledger | — | — |
| `document-backfill` | `backfill-documents` (split: `--emit-worklist`, then with `link-source` the lend step `--worklist --lend-out`, then `--worklist` alone on a dry run or `--worklist --plan-out` on an apply, then `--from-plan --bind-worklist --apply` in the writer) | `--max-cases` (a slice, not a ceiling — the parse adds its own `--deadline-seconds`, and the bound is honoured on `dry-run` too; the class has two arms, a form-keyed opening document and, on a granted row whose respondent has filed on the merits, each side's merits brief, and the ledger's `merits_candidates` says how the **class** splits between them, which is not the mix a bounded slice takes — the class is in `case_id` order and the arms are not separated in it; an apply **stamps** each candidate it reads at a floor, and the class holds a stamped candidate out until its docket is polled again, so a floor costs one paced docket GET per docket version rather than one per dispatch and a bounded slice reaches the tail of the class — `standing_floors` on the ledger is that held-out balance, and `candidates + standing_floors` is the whole gap class this route can address. A floor the modern-docket alarm fired on is never stamped, so a selector regression cannot bank its own exclusions. Because the stamps are index columns, an applied slice that read any floor moves the pointer) | — | `link-source`: walk the link-source mode's class instead, the gap rows of the Terms below the Court's link window (`historical.link_source.terms`), borrowing each docket's document addresses from CourtListener in the `handoff-lend` job; every filing is still fetched from the Court. The worklist names the mode and the later jobs read it there. A `link-source` apply is refused before `historical.link_source.readmit_floors_probed_before`. Nothing keeps a dispatch without the option off those Terms: an apply without it on or after that day stamps any of their rows it reads at a floor, which hides the row from the mode until the cut-off is moved past the stamp, so drain the link-source class first or move the cut-off after ([live-sources.md](live-sources.md), *Borrowed links below the Court's link window*) |
| `recut` | `recut-documents` (split: `--emit-worklist`, `--worklist --plan-out`, `--from-plan --bind-worklist`, with `--apply` in the writer and without it in the dry-run reader) | `--max-cases` (a slice, not a ceiling — the parse adds its own `--deadline-seconds`, and the bound is honoured on `dry-run` too, since both modes re-fetch and re-cut each candidate; without it a dry run's worklist is the whole class, which the parse's deadline bounds; the class is the stored `petition`, `application` and `appendix` rows still under the plain head cut, and the ledger cuts it and each outcome by kind) | optional: the cases to re-cut, as whitespace-separated `scotus/<docket id>` ids, at most 50 — the class is then those cases' truncated rows of the three kinds with or without a cut note, which is how a row cut under an earlier reading of the cut is reached; not with `all-live` | `all-live` (walk the whole live slice rather than the predict-relevant rows; read by the projection, which writes the scope into the worklist the later jobs walk) |
| `arrival-backfill` | `backfill-arrival-stamps` | `--max-fills` | — | — |
| `merits-phantom-removal` | `remove-ungranted-merits-events` | `--max-removals` | — | `include-failed-attempts` |
| `disposition-convergence` | `converge-disposition-labels` | `--max-relabels` | — | `include-scored` |
| `lost-outcomes` | `record-lost-outcomes` | `--max-cases` (cases written, recorded and marked together: the dry run's `cases_written`) | — | — |
| `event-definition-backfill` | `backfill-event-definitions` | `--max-rewrites` (`event.yaml` files rewritten: the dry run's "would rewrite N file(s)", not the field counts) | — | — |
| `amicus-rederive` | `rederive-amicus-briefs` | `--max-changes` | — | — |
| `cert-amicus-rederive` | `rederive-cert-amicus-briefs` | `--max-changes` (rows written: the dry run's `total_changes`, fills plus raises) | — | — |
| `salience-cert-backfill` | `backfill-salience-cert-columns` | `--max-fills` (column fills across the three columns: the dry run's `total_fills`, not rows) | — | — |
| `application-reread` | `reread-applications` | `--max-changes` (column values written: the dry run's `total_changes`, fills plus moves over both columns) | — | — |
| `decision-below-reread` | `reread-decision-below` | `--max-changes` (fill stamps cleared: the dry run's `total_changes`) | required: the cases whose stored decision below the fill should read again, whitespace-separated `scotus/<docket id>`, at most 50 | — |
| `live-snapshot-restore` | `restore-replaced-live-snapshots` | `--max-restores` (case-days restored: the dry run's `total_restores`) | — | — |
| `regrade-stale` | `stamp-cell --regrade` | — | cell list, **required in both modes** | — |
| `refused-attempt-removal` | `remove-refused-attempts` | — | cell list (predict cells, one per line), **required in both modes** | — |
| `opinion-votes` | `stamp-opinion-votes` (split: `--emit-corpus-projection`, `--projection --plan-out`, `--from-plan`) | `--max-stamps` (outcomes stamped, new records and replacements together) | — | `replace-differing` |
| `order-votes` | `stamp-order-votes` (split, as above) | `--max-stamps` (outcomes stamped, new records and replacements together) | — | `replace-differing` |
| `application-backfill` | `backfill-applications` (split, as above) | `--max-rows` (rows landed, onboarded and enriched together; the dry run's count is an upper bound) | two-digit October Term, **required in both modes** | — |
| `decision-record` | `backfill-decision-record` | `--max-fills` (rows filled, not the `candidates` denominator) | — | — |
| `opinion-record` | `backfill-opinion-record` (split, as above; Terms pinned in the workflow to `--first-term 2018 --last-term 2025`) | `--max-rows` (opinion, bench and text rows inserted — the dry run's "would insert N", not the listing rows or documents read) | — | — |

A bound is required on `apply` wherever the pass takes one, and refused before
the scan runs unless it is a positive integer — blank, zero, negative, decimal
and leading-zero alike. An unbounded apply would convert a widened predicate
into a mass rewrite rather than a loud refusal, and each of these populations is
finite, so a count above the one read means the predicate widened rather than a
dirtier corpus. **Two passes' bounds mean something else**: on the OCR
recovery and the document back-fill the bound is a *slice size*, and the pass
takes the first that many candidates rather than refusing above them. What
bounds the others is blast radius, which is why exceeding the read count is a
refusal; what bounds these two is runner minutes against a politeness-paced
upstream (a re-fetch and a page-by-page recognition on the one, a docket fetch
and the filings it nominates on the other), so a backlog is meant to clear
across dispatches. The document back-fill takes its bound on `dry-run` as well,
because its dry run is not free either: running selection over a freshly served
docket payload is the whole diagnostic, and that payload is a paced round trip
per candidate. The rest of this paragraph describes the OCR recovery, and the
document back-fill is built on the same terms except where said — the exception
that matters here is its floors, which leave the class too (below). The slice is
self-advancing — a recovered row leaves the class — but only the recovered
ones do. Anything
the slice reached and could not recover (a refused URL, a failed fetch, an
unreadable scan, a recognition cut short) stays, and stays at the *head* in
`case_id` order, so the next dispatch retries it first; the ledger names each
apart, because a class whose head is permanently unreadable turns a small bound
into a no-op and nothing else would show it. The bound is therefore the *spend*
cap and not the pass's safety mechanism: what keeps a heavy slice inside the
parse step's 45-minute cap is the **slice deadline** the step passes
(`--deadline-seconds`, sized in a comment beside the invocation from everything
that must still fit inside that cap once the pass stops taking work — the work
a started candidate can run past the deadline and the plan write; the class
walk, the witness re-read, the blob push and the pointer commit are the writer
job's). Before each candidate the pass estimates that candidate's cost
from the page count the stored row already carries and, where what is left will
not hold it, takes no more; a candidate already started is finished rather than
killed. Those it declines are reported **unreached** — untouched, unwritten, and
at the head of the next slice — which is a different fact from a failure and is
named as one, because page counts across the class vary several-fold and no
fixed bound is both safe against the cap and worth dispatching. Its ledger also
carries a denominator, the stored rows of a recoverable kind the walk read at
all, and the pass refuses on it: zero candidates out of zero such rows is a blob
whose documents this process cannot read — a split-mode index with no content store configured
serves every case an empty document list — not a converged class, and the two
must not report the same way.

The **document back-fill** reads the same way with one addition its class
forces. Its candidates are live-slice rows queued for prediction or selected by
the salience gate, measured on two arms: their own docket form's opening
document — an application-form row against its `application`, a cert-form row
against its `petition` — and, on a **granted** row whose respondent has filed on
the merits, each side's merits brief. A **consolidated member**, whose merits
briefs the Court enters on the lead docket alone, costs one more paced docket GET
for that lead's JSON, and its merits kinds are selected off the lead's entries
that are the member's own ([live-sources.md](live-sources.md)), so a member
briefed on its lead is recovered or floored rather than read as a selector
regression — floored where the lead lends nothing (every entry another docket's,
or dated before the member's grant). A candidate it cannot recover falls into
one of two **floors** rather than a failure: a docket carrying an entry for a
missing kind with nothing fetchable behind it (a Rule 34.6 paper filing the
Court served nothing for, or a merits kind on a docket whose grant cannot be
dated), and one carrying no such entry at all. Neither drains, so neither is
re-walked: an **apply** stamps the candidate it read at a floor
(`document_floor_probed_at` on the row) and the class holds it out while that
stamp is no older than `last_live_polled`, the live channel's record of when it
last read the same docket — so a floor costs one paced docket GET per docket
version rather than one per dispatch, and a bounded slice reaches the tail of a
class whose recoverable head has drained. The next poll of the docket releases
the candidate; a docket that has left the live rotation is never re-polled,
which is the terminal reading for a closed docket the Court served no PDF on.
`standing_floors` is the held-out balance, reported beside `candidates` so the
whole addressable class reads off one ledger, and `floors_stamped` is what the
slice added to it. The alarm cuts
across both counts because it is per **kind**: a missing kind the selector found
no entry for on a docket modern enough to carry links is a filing shape it has
no arm for rather than a floor, and the ledger **names** those cases whichever
floor they were counted at — and that is the one floor never stamped, because
holding a case out on a reading about *this pass* would bank an exclusion over a
defect on our own side. Widening the selector recovers those candidates; they
never left the class. Its ledger
carries two denominators, not one — the predict-relevant rows the walk read at
all, which the command refuses on, and how many of them served any stored
document, which is the opposite degradation: a content store the process cannot
read makes every row in the population look like a gap.

The distribution re-derivation is the exception that proves it:
its bound is fixed in code because the population's delta was measured before
the surface existed, so moving it is a code change with the new basis stated
beside it — which is why that pass *refuses* a `repair_bound` rather than
ignoring one.

The two targets have their own grammars, both checked all-or-nothing before
anything runs. The distribution re-derivation takes a **parse label** —
lowercase, `dist-v2` in shape; whether the label is *registered* is the
command's own refusal, since that registry lives in Python. The re-grade takes a
**cell list**: one `court/docket/event/run_id/actor` per line, whitespace-separated
so spaces work as well as newlines, as in

```
scotus/1119228/evt-petition-disposition/20260624T103000Z/claude-judge
```

One re-grade per line, so a cell three judges graded is three lines — which
judge's evaluation is rewritten is not a thing to infer. A single malformed line
refuses the whole list (the input is maintainer-typed text entering a shell, and
a half-applied list is harder to reason about than a refused one), and so does
an empty one, in `dry-run` as much as in `apply`. The grammar admits no `.`, so
no field can be a `..` path segment.

Two options carry a decision rather than a flag. `include-scored` widens the
disposition sweep onto events already carrying committed predict/evaluate
output; an `evaluation.json` is stamped with a `correct` bit computed from the
outcome, so relabelling under one moves what a published standing was computed
from while the standing sits still. Setting it takes on a re-grade backlog, so
it demands `repair_bound` in **every** mode, `dry-run` included — a dry run that
widens the ledger is where that decision is actually made. `include-failed-attempts`
widens the phantom removal onto events whose only committed output is
`attempt.json` cell-failure records, deleting those records with the event: a
trade of failure history for a ledger with no dangling phantom paths. It does
**not** inherit the every-mode bound rule, because it takes on no backlog — what
it grows is the removal set, which the apply's own bound already sizes.

**Prerequisites the bench brings along.** Every pass in the corpus job is gated
on a `dedupe-live-rows --apply` prerequisite that runs first and must succeed: any
docket-number spelling that defeats the channels' identity join leaves a twin
pair, and a pass that reads a row's columns must read the merged row rather than
one half of a pair. It runs in `dry-run` dispatches too — the ledger a
maintainer reads has to describe the same deduped population the apply will act
on. `unlatch-overselected`
additionally brings `reconcile-scope --apply`, in both modes and for the same
reason: the overhang clear recomputes each pending cohort's selection, so it
must recompute over an in-scope corpus whether or not it goes on to write.

**A `dry-run` dispatch writes nothing off the runner.** The prerequisites
apply to the runner's own copy of the corpus and stop before the push, so the
pass reads the deduped, in-scope population an apply would, and the merge goes
nowhere: the dispatch holds the read-only role and no App token, its job leaves
the remote-writes switch off and takes no `corpus-write` lock, and it publishes
no validation verdict, since its blob is one nobody committed. (The job still
binds `corpus-write`, so a step could mint the read-write role; the dry run
narrows what it holds, not what it can reach — *S3 / the private stores* in
[security.md](security.md).) An apply runs
the same prerequisites to completion — each pushes the blob and commits a
pointer to `main` if it found anything — ahead of its pass. Both are idempotent
convergences the scheduled walker would have made anyway. Under the corpus
split a dry run's local merge reaches the content store's reads only for the
rows it re-keys, whose moved payloads are not mirrored, so where the dedupe
ledger in the summary names a pair, the pass's ledger for that survivor may
differ from the apply's. Unlike their twins on the walker's schedule, both fail **hard**
here: a failed prerequisite means the dispatched pass cannot be trusted to read
the right rows, and a green run that quietly did nothing is the worst outcome a
repair bench can produce.


**One pass brings a binary.** The OCR recovery renders a page with poppler's
`pdftoppm` and reads it with `tesseract`, neither a Python dependency. They are
installed by a step gated on that selector alone, from the runner image's own
Ubuntu archive — no third-party repository and no added signing key — so the
other dispatches never pay for them. They are installed in the credential-free
parse job alone, on run-repair as on the OCR sweep's parse job on run-seed, so
no job that holds a credential has them.
That gating is the same reason the extractor takes its OCR call as an injected
seam rather than importing one. The resolved versions are echoed into the run
summary rather than pinned in the install: an exact apt pin goes stale the week
the runner image rolls, and would fail the pass for a reason that has nothing to
do with the corpus, so what a recovered text was read by is recorded by the run
instead of promised by the workflow. An apply refuses where the binaries are
absent, which is what keeps a failed install from reading as a converged class.
**Least privilege per pass.** Twelve of the corpus passes run in the corpus job, holding the
read-write corpus role, the data App token and the content-store env pair.
`regrade-stale` and `refused-attempt-removal` run in a separate job with none
of those: the one recomputes graded fields out of committed artifacts and
writes `evaluation.json`, the other deletes named `attempt.json` facts, and
neither touches a corpus row, so the job holds only the App token that pushes
its `data/` commit.
Every pass that fetches and parses third-party content — `opinion-votes`,
`order-votes`, `application-backfill`, `opinion-record`, `ocr-recovery`,
`recut` and `document-backfill` — runs as a **credential split**, because a
parser fed the Court's PDFs and docket JSON is the step most likely to run code
nobody wrote. The application back-fill's
plan carries served docket JSON with party contact details, and crosses under
the narrow carve-out recorded in [data-sources.md](data-sources.md) (*PII
stance*): that one artifact, one day, never committed or printed, and refused
on both sides of the artifact if it is not shaped as the served records and the
fields parsed from them ([security.md](security.md), *S3 / the private stores*).
The OCR recovery's, the re-cut's and the document back-fill's plans carry the
text read off the filings, which for a self-represented filer holds contact
details, and each crosses under its own carve-out there on the same terms — the
re-cut's in both modes, because its dry run is judged against the stored text
in a reader job, and the back-fill's on an apply only, because its dry run is
read whole in the parse.

- `handoff-projection` holds the read-only role, pulls the corpus and writes
  the few public facts the parse needs (versioned models beside each pass, read and written through `src/fedcourtsai/handoff.py`): for the
  vote passes, each population case's docket number; for the application
  back-fill, the Term's highest stored serial and its live-owned serials; for
  the opinion record, the (Term, listing number) of each document it already
  holds whole, of each signed decision it holds without a bench row and of
  each document it holds without a text row; for the OCR recovery, the class
  ledger the dry run is read off and the worklist (each item's case id, kind,
  Court URL, page count and stored character count — on an apply the first `repair_bound` candidates in
  class order, on a dry run a spread sample to probe); for the re-cut, the
  class ledger and a worklist of each item's case id, kind, Court URL and page
  count — the first
  `repair_bound` candidates in class order in either mode, or on an unbounded
  dry run the whole class — with the scope it was cut over; for the document
  back-fill, after applying the dedupe to its own copy, the class ledger and a
  worklist of each candidate's case id, missing kinds, upstream address, Term
  and the Court URLs of the documents it already holds — the first
  `repair_bound` candidates in either mode, or on an unbounded dry run the
  whole class. It fetches nothing.
- `handoff-lend` is the document back-fill's link-source step and holds one
  credential, the CourtListener token, bound to its one reading step: no
  `id-token`, so no role and no corpus, and no App token. On a worklist that
  names the link source it fetches each item's docket JSON from the Court and
  the docket's entries from CourtListener, and writes the **link book**
  (entry dates and texts, document labels and addresses on the Court's
  host), which the parse downloads by artifact id. It fetches no filing and
  parses no PDF. On a document back-fill worklist that names no link source
  it reads the worklist and stops, with no token step and no upstream
  request, and on any other pass every step is skipped; it runs on every
  split pass because the parse needs it. The documents writer's witness
  re-reads the mode's class (`--link-source courtlistener --max-cases 0`),
  which builds no link-source client.
- `handoff-parse` holds **no credential**: no environment, no `id-token`, no
  secret, and a step asserts the AWS and OIDC variables are absent before
  anything is fetched. It fetches and parses, prints the dry-run ledger to the
  run summary, and on an apply writes the plan — the planned vote records, the
  served docket JSON verbatim, the opinion, bench and text rows with each
  writing's text, or each scanned filing's recovered text — as a run artifact.
  It restores the uv cache but never saves one. For the OCR recovery it also
  installs the two OCR binaries, and on a dry run it probes the worklist's URLs
  instead, reading nothing out of the bodies. For the re-cut it writes the plan
  in both modes: each item's re-cut text, or the outcome the served PDF alone
  settles (a failed fetch, unparseable bytes, another page count, an empty
  re-cut), under a slice deadline sized beside the invocation, and ends the
  slice the same way before its rows would outgrow the hand-off cap. For the
  document back-fill it fetches each item's docket JSON afresh, and on a
  link-source worklist lends that docket its links from the link book it
  downloaded by artifact id (`--links`; a link-source worklist with no book is
  refused); a dry run
  stops there and prints the pass's whole ledger, handing nothing on, and an
  apply fetches the filings the docket nominates too and writes the plan —
  each item's docket loss, floor or fetched documents — under the same two
  limits.
- On an apply only, a writer job downloads the plan and treats it as untrusted
  input: every row is re-validated against the reader's own invariants and the
  ledger or corpus it is about to write, as far as those reach without the
  parse's own inputs (a re-cut's text is checked against the stored filing by
  the head check alone), and the whole plan is refused on any
  departure, before anything is written. The vote writer needs no corpus and
  holds only the App token; it re-runs the ledger's own vote check on each
  record and stamps `outcome.json`. The application back-fill and
  opinion-record writers take the read-write role, pull the corpus fresh inside
  the lock, apply — the application writer re-reads ownership, resolves
  identity and applies the prediction guard against that corpus, and the
  opinion-record writer resolves each case id from it, stores each writing's
  text in the content store and inserts fill-only —
  push the blob, and mint the App token only after the push. The OCR
  recovery's writer (`documents`) does the same, binding the plan to the
  projection's own worklist, downloaded by artifact id: every planned row,
  failure and unreached item must be one of its items, each exactly once, and
  each row is written only into a stored document still empty, thin or marked
  with an unread run at the
  item's URL, and only where the reading is longer than the text stored there
  and, on a marked row, still holds it. It walks the class before it writes and re-reads it after, and requires
  the re-read to find exactly what its ledger left. It lands the re-cut's plan
  the same way, judging each row against the stored text as the pass in one
  job does (another filing of the same page count, an unchanged text, a petition's
  re-derived questions) and skipping one whose stored row has left the class
  at the item's URL and page count since the projection. The re-cut's dry run
  runs that same judgement in a reader job of its own (`documents-dry-run`),
  which holds the read-only role alone, takes no lock and writes nothing.
  It lands the document back-fill's plan after applying the dedupe under the
  lock, through the same ledger as the pass in one job — documents stored,
  floors stamped, the alarm left unstamped — and skips a reading whose
  candidate has left the class, or now misses other kinds or holds other links
  than its item recorded, since the projection. None fetches.

Both files cross as one-day run artifacts (`repair-projection-<run_id>`,
`repair-plan-<run_id>`), and because the repository is public they carry public
Court data only — the application plan's served counsel blocks under the PII
carve-out above; [security.md](security.md), *S3 / the private stores*, says
what each holds and why it is public. A job boundary, not a step's `env:`, is
what does the separating. In a job holding `id-token: write` the runner injects
the OIDC request pair into every step at run time, after the step's own `env:`,
so a step there cannot be put out of reach of minting a token for every role
its environment is trusted by — both corpus roles under `corpus-write`, which
only the writer jobs bind, and under `prod`, which the projection job binds,
the read-only role alone, since the read-write role's trust names
`corpus-write` only ([security.md](security.md),
*`corpus-write` holds the production read-write role*); a job without the permission has no pair at all. Blanking
the AWS variables in a step's `env:` does work — it overrides what the
credentials action exported — so the commit steps that hold the App token blank
and assert those. The parse job's residual is that its steps share one user and
one runner, so a hostile parse could alter what its later steps run; those hold
the job's own runtime token, which reaches this run's artifacts and the Actions
cache. A different plan is refused unless every row is one an honest parse
could have produced; the cache path is stated in
[security.md](security.md), *S3 / the private stores*.

`document-backfill` keeps the dedupe prerequisite the corpus job's passes
take: the projection applies it to its own copy before cutting the worklist, so
the class it reads is the one the writer, which applies it again under the lock
before landing the plan, walks. Its apply commits `data/` beside the pointer,
since the dedupe moves case directories, and refuses the commit where the
default branch has gained output under a case the dedupe merged away since it
ran, which the push's rebase would not conflict on.
`application-backfill` takes no dedupe prerequisite: it writes exactly as
frontier discovery does, which runs without one, and the identity join it
shares picks the lowest docket id of a twin pair deterministically, while a
twin with either half live-polled is live-owned and never read.
`decision-record` runs in one job, not the split: it fetches nothing, and the
stored snapshots it parses are private, so they could not cross a public
artifact. Its dry run reads the pulled index and each candidate's stored
snapshot from the content store with the read-only session and takes no lock.
Its apply takes the `corpus-write` lock for the whole job and the read-write role from
its write step onward, mints the App token only after that step has exited,
and blanks the AWS session's variables on the commit step that holds it. Every
step of that job can mint an OIDC token for either corpus role, since it binds
the `corpus-write` environment, which both roles' trusts name. It
takes no dedupe prerequisite: both columns fill-in latch on the upsert path the
merge writes through, so a reading landed on either half of a twin pair
survives the merge, and nothing that gates a cell reads them. The
opinion-record steps that print readings — the parse, and the writer, which
prints the plan's copy back — suspend workflow commands while the command runs
and copy only its own ledger lines to the run summary, since the readings and
the PDF reader's warnings carry text from fetched PDFs. Its Term range is
pinned in the workflow to OT2018–OT2025, not spent on a dispatch input, so
the dry run and the apply it bounds read the same Terms. Every listing row
before OT2020, and some of OT2020's, is read from a slice of its volume; the
range opens at OT2018 because OT2017's volumes are not served. The parse,
outside the lock, fetches only the documents the record does not hold whole:
about four seconds each for a document of its own, at most some 400 on an
empty record, while a volume is fetched once and every page of it read, and a
slice of it costs no request of its own. It takes no dedupe
prerequisite: it writes only its own three tables, keyed by Term and listing
number (and position, for an opinion row) rather than by case row, and the
content-store objects they point at, and nothing that gates a cell reads them. All
the writing jobs commit straight to `main` on the writers' rebase-and-backoff
push path.

**Ordering between passes is the maintainer's.** Three pairs matter. The
distribution re-derivation must precede an overhang clear, never follow it in
the same sitting: anything that weighed incumbent-parse counts is stale
afterwards, and while the scope latch self-heals next window, the overhang clear
does not — its write erases the sticky set it recomputed. And a
`disposition-convergence` apply that moved a label under a committed grade owes
a `regrade-stale` dispatch naming the affected judge lines — three per event
rather than one per evaluation. `amicus-rederive` owes the same follow-through
and for the same reason: it re-freezes an `outcome.json`'s
`interim_signals.amicus_briefs`, which the `amicus-increment` claim resolves
against, so an apply that moved a value under a committed grade owes a
`regrade-stale` dispatch naming the affected judge lines. It differs from the
relabel in *reach*, and the difference is why the debt is owed rather than opted
into: there is no `include-scored` analogue here, because the re-freeze corrects
a value the old reading got wrong rather than re-characterizing an order, so
holding scored events back would leave a known-wrong number standing under a
grade. It re-freezes every committed interim block unconditionally, and the
re-grade backlog follows. **That backlog lists only what the dispatch can
pay**, because `stamp-cell --regrade` *refuses* a cell it will not recompute
rather than skipping it, and the step dies at the first refusal without
committing anything — so a backlog that is not dispatchable whole is not
dispatchable at all. A judge's re-runs of one cell therefore collapse to the
surviving run, as every scoring surface collapses them, and the cells the
re-grade would still refuse are **reported** with their reason rather than
listed: an unstamped cell (which takes the ordinary stamp instead), an
unparseable or path-disagreeing record, and — the one arm no dispatch reaches
— a run that survives for one predictor while a later run supersedes it for
another under the same judge, since one dispatch writes every predictor under
the run. The count is of dispatchable cells, not of the grading directories
under the re-frozen events. Two consequences for the reading: a maintainer
pastes the list as printed, and after the follow-through the event holds cells
scored against two resolution values, because a reported cell's
`amicus-increment` still resolves against the superseded count and is not
comparable with its re-graded siblings. It also **presupposes the widened
amicus reading is promoted** — it corrects the rows frozen under the old one,
so it rides the same promotion batch as that reading and is not dispatched
before it. One pass per dispatch makes each follow-through a second dispatch
rather than a silent second step, which is the point: the backlog a rewrite
owes is a maintainer's to schedule.

**The interim-docket back-fill.** `application-backfill` fills one closed
Term's application docket where the live channel never polled it. Application
capture started mid-OT2024, at `24A1000`, so below that serial the corpus holds
CourtListener stubs: a number, a filing date and a court below, with no ask, no
capital marking, no referral, no disposition and no counsel. Earlier Terms are
the same shape with no live row at all. The pass is the first slice of the
interim-docket series back to OT2017, and it runs one Term per dispatch.

- **Enumeration.** It walks the Term's serials from 1 at the live client's
  pacing. The end is 10 consecutive misses past the highest serial the corpus
  already stores for the Term. A miss below that serial is a withheld number,
  listed in the ledger.
- **The live seam.** Every row goes through the live channel's own code: the
  docket-number identity join, read once per Term, and `ingest_live_payload`
  with the application form. So the row, its snapshot, its events and its
  `last_live_polled` stamp are exactly what a live poll would write, and the
  row joins the live slice.
- **Ownership.** A serial whose stored row the live channel already polled is
  counted and never fetched, so a live-polled row always wins. The parse reads
  ownership from the projection; the writer re-reads it from the corpus it
  pulled under the lock, so a row the live channel took over in between is
  counted live-owned and left alone. The ingest stamps that marker, so the
  control dry run after an apply reads zero.
- **Identity and the prediction guard are the writer's.** The parse walks
  without the corpus, so it cannot tell an onboard from an enrich or see a
  committed prediction; its ledger lists those rows as `unresolved=N`, and the
  dry run's "would land N" is an upper bound on what the apply lands.
- **Refusals.** The apply refuses above its bound, and refuses any reading that
  did not reach the Term's end (a fetch failure, a `--limit`, or the walk's own
  `--max-run-seconds` deadline), before its first write. So a cut-off reading
  lands nothing rather than half a Term.

**An apply moves a scored anchor.** Its plan crosses from the parse job to
the writer under the PII carve-out in [data-sources.md](data-sources.md)
(*PII stance*). The statpack's interim section counts every application
number once (a number stored under two case ids counts one row, as
`corpus.duplicate_application_case_ids` picks it) and pools the parsed substantive ones into the interim base rate that
interim cells anchor to and are scored against. A stub row counts as `unparsed`, so an
apply moves the Term's rows into the pool and moves the rate for every
application Term whose lookback reaches it.

**Each Term's move is registered.** Every Term inside the base-rate
lookback sits in the pool, and each earlier Term holds a thousand or more
unparsed stubs, so each Term's apply moves the rate by its own amount. The
command therefore refuses an apply for any Term outside
`REGISTERED_APPLY_TERMS` (`pipeline/application_backfill.py`), which holds
OT2015 to OT2024, each pre-registered in `docs/freeze-record.md`. A further
Term joins that set in the same change that appends a freeze-record entry
projecting its move, read off its dry run. Its dry run needs no
registration, since reading moves nothing.

**OT2015 and OT2016 read the legacy pages.** The pass reaches closed Terms
from the live floor (`live.term_floor_year`, OT2017), and below it only the
Terms in `LEGACY_HTML_TERMS`, which holds OT2015 and OT2016. supremecourt.gov
serves OT2016's application JSON for some serials, mostly from `16A1051` on,
and OT2015's for none; for most of the rest it still serves the Clerk's
record as its legacy HTML docket page (`docketfiles/<yy>a<n>.htm`); a sample
found no OT2016 serial served in both forms.
The walk opens each Term on the page and reads first the form that served the
serial before, then the other on a miss, so it stays near one fetch a serial.
`pipeline/legacy_docket.py` parses a page into the docket JSON's own keys, so
the same live mapping and resolution read it, and nothing maps a field twice. The
page carries the caption, the docketed date, the court below, a linked-case
line, the dated proceedings and the counsel blocks; the parse keeps each
block's attorney, counsel-of-record marker and party name and reads none of
its address or phone columns. It carries no capital marker, related-case list,
lower-court decision date or document links, so those stay unset on the rows
it lands. Its stored snapshot carries a
`LegacyDocketSource` key naming the page and the SHA-256 of the page without
its script elements, which change per request,
so no reader mistakes it for the Court's JSON. The plan carries the page
verbatim, and the writer parses it again, under the same whole-plan check.
The live floor itself does not move: the rotations still skip both Terms, so no
live poll re-reads a JSON the Court does not serve.

**Dispatching.** Dispatch on `main`, in a quiet slot between the scheduled
windows: `run-pull`'s live windows open at `:47` every even hour and usually
commit within ~20 minutes, its pull windows at `:17` past 01/07/13/19 and
`run-seed` at `:31` past 02/08/14/20, so from about `:15` past 03, 05, 09, 11,
15, 17, 21 and 23 the lock is usually free until the next `:47`. A *queued* repair
run can be silently evicted — GitHub keeps only the latest pending run per
concurrency group, so a scheduled window entering `corpus-write` behind the
dispatch cancels it, and a one-shot dispatch does not pick up where it left off.
The four split passes are the exception to the timing advice: their writer asks
for the lock only once the projection and the parse have run, which can be over
an hour after the dispatch, so the dispatch time does not choose when the lock
is requested. An apply evicted there is recovered by re-running its cancelled
writer job, which reads the same plan while the one-day artifact lasts, or by a
fresh dispatch, which runs the whole chain again.

```bash
# A bounded pass: dry-run, read the count off the run summary's ledger, then
# apply carrying that count — the number below stands in for what you read.
gh workflow run run-repair.yml --ref main \
  -f repair=normalize-docket-markings -f repair_mode=dry-run
gh workflow run run-repair.yml --ref main \
  -f repair=normalize-docket-markings -f repair_mode=apply -f repair_bound=214

# The OCR recovery's bound is a slice, so the number is how many candidates one
# dispatch may look at rather than the class the dry run printed. It is the
# spend cap only: the step's own slice deadline decides how many of them are
# actually started, so a bound above what a dispatch can fit costs nothing and
# the ledger reports what was attempted and what went unreached. Read the dry
# run's probe lines first: they say what supremecourt.gov served the pass's own
# fetch path, from the credential-free parse job.
gh workflow run run-repair.yml --ref main \
  -f repair=ocr-recovery -f repair_mode=dry-run
gh workflow run run-repair.yml --ref main \
  -f repair=ocr-recovery -f repair_mode=apply -f repair_bound=15

# The document back-fill's bound is a slice too, and it is one of the passes whose
# `dry-run` takes it as well — the diagnostic is a paced docket fetch per
# candidate, so an unbounded dry run reaches only what the parse step's slice
# deadline fits and reports the rest of the class unreached.
# Size the apply off the whole dry-run class rather than off its recoverable
# half: a floored candidate is stamped and leaves the class, so spending the
# bound on floors is what advances the walk to the candidates behind them. Read
# `standing_floors` beside `candidates` — the floors a previous apply already
# stamped are held out of the walk, so the dry run's `no_link` / `no_entry`
# counts describe only the floors it actually re-read.
# Read its arm split too (`merits_candidates` against `candidates`), and read
# it as a property of the whole class rather than of the next slice: the class
# is in case-id order and the two arms are not separated in it, so a bound of
# 40 does not take 40 candidates in that ratio — where the granted dockets sort
# relative to the rest is what decides a given slice's mix. The floor counts are
# pooled across both arms too, so where the split matters read the dry run's
# per-case `would fetch` lines, which name the kinds each candidate has a link
# waiting under.
gh workflow run run-repair.yml --ref main \
  -f repair=document-backfill -f repair_mode=dry-run -f repair_bound=40
gh workflow run run-repair.yml --ref main \
  -f repair=document-backfill -f repair_mode=apply -f repair_bound=15

# The link-source mode's class (the Terms below the Court's link window) is the
# same pass with one option, in both modes. Its `handoff-lend` job spends the
# `document-links` share of CourtListener requests, so size the bound to it:
# a docket costs two requests and a granted one with its lead five or more.
gh workflow run run-repair.yml --ref main \
  -f repair=document-backfill -f repair_mode=dry-run -f repair_bound=40 \
  -f repair_options=link-source
gh workflow run run-repair.yml --ref main \
  -f repair=document-backfill -f repair_mode=apply -f repair_bound=40 \
  -f repair_options=link-source

# The re-cut's bound is a slice that its `dry-run` takes too: both modes
# re-fetch each candidate's PDF and re-cut it, which is what tells a re-cut from
# a link now serving another filing (`pages-changed`). Read the dry run's
# per-kind outcome lines — in the `documents-dry-run` job's summary, which
# judges the parse's plan against the stored text — before applying, and add
# `-f repair_options=all-live` to both dispatches to walk the whole live slice
# rather than the predict-relevant rows. The apply's ledger of `<case_id>
# <kind>` re-cuts, in the `documents` job's summary, is the record of which
# stored rows it replaced.
gh workflow run run-repair.yml --ref main \
  -f repair=recut -f repair_mode=dry-run -f repair_bound=20
gh workflow run run-repair.yml --ref main \
  -f repair=recut -f repair_mode=apply -f repair_bound=50

# Named cases: the rows a change to the cut itself left stale carry a cut note,
# so no walked class holds them. Name the cases, from a census, and set the bound to at least the class the dry run's
# projection prints; the same target goes on both dispatches.
gh workflow run run-repair.yml --ref main \
  -f repair=recut -f repair_mode=dry-run \
  -f repair_target='scotus/9026000654 scotus/72483908'
gh workflow run run-repair.yml --ref main \
  -f repair=recut -f repair_mode=apply -f repair_bound=2 \
  -f repair_target='scotus/9026000654 scotus/72483908'

# The arrival back-fill's bound is an ordinary refusal threshold, so the number
# is the fill count its dry run printed — a five-figure class is expected, and
# the number below is a placeholder rather than a measurement. Read three things
# off that dry run before applying: the entries the pre-repair cut admitted and
# the rows whose own disposition was among them (the day histogram is only the
# window, not what was in it), and the resolution split of the residue, which
# says whether the correlation was removed or merely shrunk.
gh workflow run run-repair.yml --ref main \
  -f repair=arrival-backfill -f repair_mode=dry-run
gh workflow run run-repair.yml --ref main \
  -f repair=arrival-backfill -f repair_mode=apply -f repair_bound=<the dry run's fill count>

# A pass with an option. `include-scored` demands the bound in BOTH modes, so
# the dry run that decides the widening states it too.
gh workflow run run-repair.yml --ref main \
  -f repair=disposition-convergence -f repair_mode=dry-run \
  -f repair_options=include-scored -f repair_bound=31

# A pass with a target. The re-grade takes one cell per line, one per judge.
gh workflow run run-repair.yml --ref main \
  -f repair=regrade-stale -f repair_mode=dry-run \
  -f repair_target='scotus/1119228/evt-petition-disposition/20260624T103000Z/claude-judge
scotus/1119228/evt-petition-disposition/20260624T103000Z/codex-judge'

# The refused-attempt removal takes the same cell grammar, one predict cell per
# line, each read off its run log. Its dry run runs the same checks as an
# apply, so it lists what an apply would delete or the refusals that stop it.
gh workflow run run-repair.yml --ref main \
  -f repair=refused-attempt-removal -f repair_mode=dry-run \
  -f repair_target='scotus/9526000634/evt-brief-response-disposition/20261105T203825Z/claude-baseline'

# The distribution re-derivation names its parse and takes no bound. Dispatch
# the INCUMBENT parse first as a control: it must report `changed = 0`.
gh workflow run run-repair.yml --ref main \
  -f repair=rederive-distribution-parse -f repair_mode=dry-run \
  -f repair_target=dist-v1

# The amicus re-derivation is a two-store pass: it re-derives the corpus
# `amicus_briefs` column (a direct UPDATE past the max latch, since the
# end-of-day cut lowers a resolved row) AND re-freezes the committed interim
# outcomes that column was frozen onto — never a committed `context.amicus_briefs`.
# Its bound is the total change count (corpus rewrites plus re-frozen outcomes)
# read off the dry-run ledger. There is no incumbent reading to run as a control,
# since the reading is fixed in code; re-dispatching in `dry-run` after the apply
# is the control — it must report `total_changes = 0`. It re-derives under the
# reading in `pipeline.interim_signals`, so a dispatch from a ref that predates
# it re-derives under the old one (see the ordering note above).
gh workflow run run-repair.yml --ref main \
  -f repair=amicus-rederive -f repair_mode=dry-run
gh workflow run run-repair.yml --ref main \
  -f repair=amicus-rederive -f repair_mode=apply -f repair_bound=<the ledger's total_changes>

# The cert amicus back-fill fills `cert_amicus_briefs` on the cert live slice the
# poll no longer reaches, under the column's max latch: it fills a NULL and
# raises a lower count, and reports a lower recount as `latch_held` without
# writing it. Corpus only. Read `unobservable` first — a ledger where every row
# is unobservable read a blob with no content store behind it. The bound is the
# ledger's `total_changes` (fills plus raises). A row the poll reads between the
# two dispatches is written by the poll with the same count, so the apply's total
# ordinarily comes in at or below the dry run's. Re-dispatching in `dry-run`
# after the apply is the control: it must report `total_changes = 0`.
gh workflow run run-repair.yml --ref main \
  -f repair=cert-amicus-rederive -f repair_mode=dry-run
gh workflow run run-repair.yml --ref main \
  -f repair=cert-amicus-rederive -f repair_mode=apply -f repair_bound=<the ledger's total_changes>

# The sal-v5 cert-column back-fill fills `call_for_response_at`,
# `distributed_after_call` and `opening_writ` on the cert live slice the poll no
# longer reaches, re-parsing each row's newest live snapshot with the functions
# ingest calls. NULLs only, stricter than ingest's upsert (where a fresh reading
# replaces the stored one): a column already holding a value is `already_set`
# and never written, whatever the snapshot now reads, and a count whose snapshot
# dates the call differently from the stored call is `pair_mismatch`, not
# filled. Corpus only.
# Read `unobservable` first — a ledger where every fetched row is unobservable
# read a blob with no content store behind it. Per column the ledger reads
# `would_fill`, `already_set`, `no_reading` (no call, no petition entry) and
# `unparseable` (no snapshot, or no proceedings). The bound is the ledger's
# `total_fills` (column fills, not rows). Re-dispatching in `dry-run` after the
# apply is the control: it must report `total_fills = 0`.
gh workflow run run-repair.yml --ref main \
  -f repair=salience-cert-backfill -f repair_mode=dry-run
gh workflow run run-repair.yml --ref main \
  -f repair=salience-cert-backfill -f repair_mode=apply -f repair_bound=<the ledger's total_fills>

# Fill the `interim_reading` column (the finer interim reading) on the resolved
# application rows the poll no longer reaches, re-reading each row's newest live
# snapshot with the function ingest calls. A NULL is filled and a differing
# stored value overwritten (`moved`, each listed). Corpus only; no outcome moves.
# Read `unobservable` first, then `no_reading` (rows the finer pool will count
# `finer_unread`). The bound is the ledger's `total_changes`. Re-dispatching in
# `dry-run` after the apply is the control: it must report `total_changes = 0`.
gh workflow run run-repair.yml --ref main \
  -f repair=application-reread -f repair_mode=dry-run
gh workflow run run-repair.yml --ref main \
  -f repair=application-reread -f repair_mode=apply -f repair_bound=<the ledger's total_changes>

# The decision-below re-read clears the fill's stamp on the cases `repair_target`
# names, so run-pull's fill takes each as never attempted (a forecast or
# salience-selected case within a window or two, any other when the rotation
# reaches it) and stores what the reader now produces, removing no row. It asks
# CourtListener nothing and writes no document. Each named case prints as `clear`, `unstamped`, `not_walked` (cert
# denied, merits decided, or a court the fill does not join: left as it is) or
# `missing`. The bound is the ledger's `total_changes`. Re-dispatching in
# `dry-run` straight after the apply, before the fill stamps the cases again,
# is the control: it must report `total_changes = 0`. Name a case once per comparison: after the fill has
# walked it, it carries a fresh stamp, and naming it again clears that one too.
gh workflow run run-repair.yml --ref main \
  -f repair=decision-below-reread -f repair_mode=dry-run \
  -f repair_target='scotus/<docket id> scotus/<docket id>'
gh workflow run run-repair.yml --ref main \
  -f repair=decision-below-reread -f repair_mode=apply \
  -f repair_target='scotus/<docket id> scotus/<docket id>' \
  -f repair_bound=<the ledger's total_changes>

# The live-snapshot restore writes the content store alone: for each case-day
# whose key a same-day refresh stored over, it puts the newest live-shaped
# earlier version back as the current one. Both modes need a role that may
# list and read object versions. The bound is the ledger's `total_restores`.
# Re-dispatching in `dry-run` after the apply is the control: it must report
# `total_restores = 0`. A restore is only possible while the replaced body is
# still a noncurrent version, inside the bucket's recovery window.
gh workflow run run-repair.yml --ref main \
  -f repair=live-snapshot-restore -f repair_mode=dry-run
gh workflow run run-repair.yml --ref main \
  -f repair=live-snapshot-restore -f repair_mode=apply -f repair_bound=<the ledger's total_restores>

# The vote writer stamps committed outcomes from the Court's documents; each
# pass's bound is the dry run's "would stamp N", in the handoff-parse job's
# summary. It fetches from supremecourt.gov in both modes (in the parse job),
# so an apply does not run a dry run first:
# the ledger comes from the previous dispatch, and an apply whose count
# exceeds it, or whose listings could not all be read, is refused whole.
# Re-dispatching in `dry-run` after the apply is the control: every stamped
# outcome must count as already carrying its record, and `would stamp` may
# name only outcomes committed since the apply or, on `order-votes`, order
# dates that crossed the 7-day settling window since — and run-seed's daily
# sweep stamps those on its own, so a later control can read 0 with no apply
# between. `replace-differing` (in repair_options) is only for an outcome whose
# existing record the ledger lists as held back and the maintainer has read.
gh workflow run run-repair.yml --ref main \
  -f repair=order-votes -f repair_mode=dry-run
gh workflow run run-repair.yml --ref main \
  -f repair=order-votes -f repair_mode=apply -f repair_bound=<would stamp N>
gh workflow run run-repair.yml --ref main \
  -f repair=opinion-votes -f repair_mode=dry-run

# The application back-fill names its Term and fetches in both modes, so an
# apply does not run a dry run first. Its bound is the dry run's "would land N",
# an upper bound: the writer resolves identity and the prediction guard.
# The apply is post-release (see above). Re-dispatching in `dry-run` after the
# apply is the control: it must report "would land 0".
gh workflow run run-repair.yml --ref main \
  -f repair=application-backfill -f repair_mode=dry-run -f repair_target=24
gh workflow run run-repair.yml --ref main \
  -f repair=application-backfill -f repair_mode=apply -f repair_target=24 \
  -f repair_bound=<would land N>

# The decision-record back-fill's apply prints its own fill ledger and runs no
# dry run first, since a receipt would be one more full read of the content
# store under the write session. Its bound is the dry run's "would
# fill N" — the rows filled, not the candidates beside it, which include the
# pending docket. Re-dispatching in `dry-run` after the apply is the control:
# it must report "would fill 0". `fedcourts decision-census` reads the result.
gh workflow run run-repair.yml --ref main \
  -f repair=decision-record -f repair_mode=dry-run
gh workflow run run-repair.yml --ref main \
  -f repair=decision-record -f repair_mode=apply -f repair_bound=<would fill N>

# The opinion record reads OT2018–OT2025 (pinned in the workflow). Its apply
# fetches every document the record does not hold whole again — unrecorded, a
# signed decision recorded without its bench row, or a document recorded without
# its text row — and runs no dry run first, which would double the pass's traffic
# to the Court's site. Its bound is the dry run's "would insert N" — opinion,
# bench and text rows, not documents; a document re-read for its bench or its
# text counts one row for each it lacks, its stored opinion rows none. The
# readings, each refusal's reason included, are in the parse job's step log; the
# summary carries the per-Term counts, and on the apply the writer's summary
# names each re-read whose writings differ from the stored rows (it gets null
# bench and text rows). Re-dispatching in `dry-run` after the apply is the control:
# it must report "would insert 0" (it re-fetches only the refused documents).
gh workflow run run-repair.yml --ref main \
  -f repair=opinion-record -f repair_mode=dry-run
gh workflow run run-repair.yml --ref main \
  -f repair=opinion-record -f repair_mode=apply -f repair_bound=<would insert N>
```

**After a pass that removes rows**, let the run's trailing verdict step finish.
It republishes the corpus-validation verdict, which is also the next run's
monotonic row-count baseline — so a phantom removal whose run died after the
deletion but before that step leaves run-seed's next verdict reading a
deliberate removal as a corpus shrink. Re-dispatch the pass (it is idempotent
and will find nothing to remove) to republish the baseline.

There is no guard job, unlike the walker's: that one exists because a scheduled
walk fails unwatched. Every run here was started by hand a moment earlier by the
person who wants to read its ledger.

## Event definition — deterministic, corpus-driven

Defining the **predictable events** of a docket is its own stage
(`fedcourtsai.pipeline.events`), decoupled from ingestion, so it runs once over
an ingested docket regardless of channel. It is classification, not analysis:
every event is pinned to a single docket entry with a closed `kind` enum
(`motion` / `petition` / `appeal` / `order`), and every docket carries the
**baseline** event — the disposition of the appeal; at SCOTUS, of the cert
petition (`stage = cert`) on a `YY-NNNN` docket or of the application on a
`YYAnnn` interim docket (a stay/injunction application is a motion under the
interim standard, so its baseline is `kind = motion` / `stage = interim`) —
even when no entries are machine-readable. An event is
**predictable/unresolved** while no later disposing order references its entry
(with no citation the stage does not guess); an entry matching more than one
`kind` is surfaced for triage rather than classified — the default path runs
no agent.

**Dormant: the discovery frontier.** CourtListener forward discovery is off
(`pull.discover_new_filings: false`) — the live channel onboards SCOTUS
filings — but the mechanics stay correct and reactivate with the flag. It
searches each court from a per-court **discovery watermark** held in the
corpus; two rules keep the frontier gap-free (the live channel's per-Term
cursors mirror the same semantics): the watermark only moves forward (a re-run
never rewinds it), and a no-results run still advances it to a date already
searched — so a court that keeps finding nothing resumes where it left off,
and can never skip a real filing.

## Steady state

History sits in the corpus, in the historical Term set the walker keeps growing
newest-Term-first. **SCOTUS freshness is the live channel's**: frontier probing
onboards new petitions within a cycle, the watchlist refresh catches
distributions and resolutions within days of the conference (and retains a
granted docket, on its open merits event's account, until the judgment), and
the capped application rotation keeps re-polling unresolved interim
applications until
their outcomes and escalation signals land; pull's windows
spend the API budget on enrichment of the in-scope SCOTUS set. The
*prediction-relevant* slice — every pending petition and its originating docket
— is complete to within one live cycle, while circuit breadth advances only as
enrichment reaches it.

## Data validation

Two stores that must agree, an append-only remote, and a schema that is law
give the data **invariants** worth asserting on their own, distinct from
`run-ops`'s run-health analytics. Four layers:

- **Schema conformance** — every git-ledger artifact under `data/` validates
  against its model (`fedcourts validate`, in the local gate and PR CI, and on
  the schedule to catch anything that bypassed the gate).

  The path that bypasses it is the **deterministic writers**: pull, live,
  enrich, seed, and the repair bench commit to `main` directly, with no PR and
  therefore no gate.
  So a writer that lands a malformed or orphaned artifact reddens the data
  stage on *every
  open PR at once*, since each one validates the whole tree it checked out —
  the failure surfaces far from its cause and looks like the PR's own fault.
  **When a PR's data check fails for no reason you can find in its diff, check
  `main` first**: validate a clean checkout of the default branch, and if that
  fails too the fix belongs in the writer, not the PR.
- **Corpus integrity** — the committed pointer resolves, the corpus opens, its
  row count only ever **grows**, required columns are non-null, dates are
  ordered and not future-dated, coded columns hold declared vocabulary, and no
  id is duplicated (opinion-presence checks read the retained `has_opinion`
  bit; payload integrity is the content store's write-once discipline).
- **Referential integrity** — every judgment references an event and case that
  exist in the corpus, every evaluation targets a real prediction, and every
  prose document a prediction names exists beside it (so a pointer to a document
  the cell never wrote fails rather than passing as a valid record). The rule
  runs both ways: the corpus→ledger direction requires every **minted** moment
  in the corpus to carry the `event.yaml` that defines it, so a moment is
  declared in git on the day it became forecastable rather than whenever a
  cell or a resolution next touches it. Every event directory also holds only
  its `event.yaml`, `outcome.json`, `predictions/` and `evaluations/`, so cell
  output committed beside them, where no reader looks, fails rather than
  sitting there unscored.
- **Record completeness** — a row that should have resolved by now has. A cert
  grant that opens a merits proceeding and is more than two Terms old, carrying
  neither a parsed judgment nor a recorded termination, is a decided docket the
  record never captured rather than a pending case, and every row-keyed merits
  gate reads it as forecastable. Unlike the three layers above this one cannot
  fail on a well-formed corpus alone — it measures the sweeps' coverage — so it
  names the cases whose record needs mending.

The corpus-dependent layers run as `fedcourts validate-corpus`, **produced
where the corpus is already pulled** (a non-blocking trailing step on the
corpus-writer path, publishing the verdict alongside the live-frontier
readiness snapshot); `run-ops` — a corpus-free presenter — renders the
**data-health** section from the verdict and escalates a failure to a single
long-lived issue: loud, never blocking.

Not every count in the verdict is a failure. A check may **pass while counting
failures**, in which case the count is a known condition and rides on the
verdict, the command's `::warning::` lines, and `run-ops`'s _Monitored_ list —
without reddening anything. Two shapes qualify. **Baseline-gated**, where a
tolerated floor is accepted and only an excess fails (`case_dates_ordered`).
**Advisory**, where the defect is real but its remedy is a data pass rather
than a code fix, so failing would hold the verdict red for however long that
takes — and a verdict that stays red is one readers learn to ignore. A stored
docket number still carrying the Court's `*** CAPITAL CASE ***` marking is the
standing example: ingest strips it at the write site, so the population can only
shrink, and the check reports what is left. The defect there is the stored
spelling — every reader that parses a docket number strips the marking, so no
published cut is missing those rows. The shrinking is what licenses the
advisory, so it is enforced rather than assumed: each advisory carries a
**ceiling**, and a count above it is not a backlog but a write path that
stopped stripping — a code defect, and a failure like any other. Reserve the
advisory shape for exactly that — a defect no contributor's PR can clear.
Anything fixable in the code fails.

Because event definitions live in the
corpus, the predict/evaluate workflows materialize each event's `event.yaml`
into its ledger directory (`fedcourts materialize-event`) so the judgment PR
carries it — **on first touch only**: a file already present at the ledger
path is never rewritten by a cell, because data PRs are additive-only and a
corpus row that gained fields since the commit would otherwise turn every
later run PR into a jailed modification (drift is warned, not written). The
deterministic outcome writer is the asymmetry: it materializes the definition
beside every `outcome.json` it writes on its own writer lane, refusing to
write an outcome whose event the corpus does not hold — so the committed
definition converges at resolution even where cells left it at its
first-touch shape.

Which events that first-touch schedule governs is the **mint invariant**, and
it splits the event population in two. A stage's **case-level baseline** — the
cert petition's `evt-petition-disposition`, the interim application's
`evt-motion-disposition` — is derived from a docket's mere existence by the
ingest projection, so its corpus row lands at discovery and its ledger half
arrives later, at first touch or at resolution, exactly as above. Every other
declared moment (`pipeline.moments.minted_moment_ids`) is **minted**: it exists
only because a mint seam decided it does, and a mint owes both halves at once,
through `outcome.persist_moment_events` and never a bare corpus upsert. The one
writer that *moves* an existing minted row rather than creating one is the
dedupe merge's re-key onto a surviving twin, and it carries the row's committed
event directory across with it — restamping the case id inside — so the pair
stays whole through the move. So a
baseline row with no ledger file is the ordinary state of the corpus, while a
minted row with no ledger file is a defect.

The defect is not that the moment would go undefined forever — `materialize-event`
would project the corpus row at a cell's first touch just as it does for a
baseline. It is that **git is the pre-registration record**: a minted moment is
a decision that this case became forecastable on this day, so it belongs in the
committed tree at the mint, not at whatever later touch happens to occur — and
a moment that never earns a cell never gets that touch at all, since a refused
cell skips the materialization with it. `validate-corpus`'s corpus→ledger
check (`minted_moments_defined_in_ledger`) draws exactly that line; it needs
the corpus, so it runs on the scheduled verdict rather than in the offline PR
gate that `validate` carries.

An event definition also names its **stage** — the
decision standard that governs it (cert, interim, or merits) — carried from
the corpus row into `event.yaml` at that first materialization, so a cell and
its consumers read the standard from the record rather than inferring it from
the event id (a file older than the stage axis simply records none, which
reads as the null below). The field is nullable and
null means **no stage recorded**: either no Supreme Court standard governs the
event (a circuit appeal), or the writer does not classify one there yet;
consumers treat null as "no rule", never as a guess.
