# Salience: which cases we predict, and the scores we pre-register

The design contract for **salience-ordered prediction scope** — the gate that
decides *which* eligible cert petitions are worth the expensive three-engine
tournament — and for the two **pre-registered scores** the program commits before
a term plays out: the deterministic **salience score** (which cases to forecast,
ranked) and the model-produced **big-case score** (how big we called them). For
the ingestion/prediction scope split this refines see the *Scope* section of
[data-pipeline.md](data-pipeline.md); for the cost argument it hangs on see
[budget.md](budget.md); for where the board lands on the roadmap see
[milestones.md](milestones.md).

This doc fixes the vocabulary and the seams and describes the gate as it runs;
its knobs are the `salience:` block of `config/tracking.yaml`. Where a piece is
still ahead of the implementation, it says so in place.

**One predicted stream sits outside this gate entirely.** A cert grant opens a
merits event, and that event is forecastable on its own terms — no salience
score, no rank, and no reserve, because the Court itself selected the case and
the grant cohort is self-limiting at the Court's own volume. The gate below
governs which *petitions* and which *applications* earn cells; the merits cell
rides the grant — an in-forma-pauperis grant's included, since the Tier-0 IFP
rule below stops at the grant. Its per-cell cost rides the same rate table as a
cert cell's, which conditions on seam and engine rather than on the moment — the
~+$1.2-an-event merits separation sits in that table's caveats
(`src/fedcourtsai/cli.py`) — and its scoring contract is in
[decision-model.md](decision-model.md).

**A prediction slice sits outside the gate too.** A slice
(`fedcourtsai.prediction_slices`; the *Scope* section of
[data-pipeline.md](data-pipeline.md)) is a committed list of lower-court
dockets, and the list is its selection: the matrix backstop never drops a slice
docket as salience-deferred, and no salience score is computed for one. Its
events are a population of their own, so nothing here — the score, the cap or
the segment base rate — is read over them.

## Why salience

The agentic stages cost one to two orders of magnitude more than ingestion, so
running the tournament over the whole cert denominator would spend that budget
on thousands of petitions denied as a matter of course. Prediction scope is
therefore **salience-ordered**: the hard eligibility filters run first, then a
cheap deterministic score **ranks** the surviving petitions and the
predict/evaluate tournament runs only on the most salient slice, up to a
fundable **capacity `N`**.

The gate is live. The selection pass runs inside every live-channel cycle, its
decision is carried by the `salience_selected` corpus latch, and both the
predict matrix and the pull queue read that latch (*Selection* below).

Two scores fall out, and they are deliberately distinct:

- The **salience score** is *deterministic and pre-conference* — the pipeline's own
  cheap opinion of which petitions are worth forecasting, computed from features
  already in the corpus, published as a ranking before the conference sits.
- The **big-case score** is *model-produced and pre-registered* — each predictor's
  opinion of a case's stakes, committed with the grant/deny forecast and judged
  later by the evaluator panel's agreement rather than against a ground truth. It is a
  direct answer to the "bigness is only ever assigned in hindsight" critique: the
  git timestamp proves the stakes call preceded the term.

## The three tiers

Selection is a funnel, cheap filters first:

- **Tier 0 — hard eligibility (deterministic, at the row).**
  `corpus.OUT_OF_SCOPE_RULES`, evaluated through `out_of_scope_reason_full`,
  including the rule excluding **pro se / in-forma-pauperis** petitions. Fee
  class is derivable — IFP serials start at `IFP_SERIAL_BASE` (`5001`) in the
  SCOTUS docket number (`supremecourt.parse_scotus_docket_number`), so the rule
  is a row-only predicate needing no new column. This is a **documented scope
  decision** — a named rule in `OUT_OF_SCOPE_RULES` carrying its own reason
  string, not a silent drop: IFP grants are rare but non-zero (Gideon arrived
  IFP), so excluding them is a deliberate, recorded choice, not a claim that
  IFP cases never matter. The rule is a cert-stage funding decision and holds
  only up to the grant (`corpus.is_ungranted_ifp_petition`): a grant that opens
  a merits proceeding readmits the docket, whose merits events are then
  forecast like any paid grant's, while a GVR or summary reversal stays
  excluded. The grant resolves the petition, so readmission owes no cert cell.
  A Tier-0 exclusion means *never predict, and prune any
  prediction already committed* — the same destructive-on-purpose semantics
  every hard-scope rule already carries.
- **Tier 1 — salience scoring (cheap, over all eligible).** A deterministic score
  over every Tier-0 survivor, from features the corpus already carries. This is a
  *scoring* pass, **not** a cheap *prediction* of every case — the whole point is to
  avoid spending tournament budget on the denominator.
- **Tier 2 — the tournament (expensive, over the salient slice).** The existing
  three-engine, cross-evaluated predict/evaluate, unchanged, run only on the
  selected cases. This is where the big-case score is produced and where the
  segment base rate (below) becomes the agent's prior and the evaluator's baseline.

## The salience score

A **frozen, versioned** function — `SALIENCE_VERSION` names the active one in
code (`pipeline.salience`), first release `sal-v1` — a
weighted combination of Tier-1 features. It is reproducible from committed corpus
inputs; a scoring-function change is a **new version**, never an in-place edit, so
a skeptic can replay any past ranking against the version that produced it.

`sal-v1`'s weights are **fit to the empirical per-bucket grant rates**, not
hand-tuned: a case's score approximates `P(grant | its relist / CVSG / circuit
cell)` read off the committed statpack, so the ranking is directly
interpretable — a higher score means a historically higher grant rate for cases
like this — and calibrated to reality rather than to arbitrary coefficients. The
exact coefficients are pinned and documented in the implementing change against
the statpack numbers in force.

`sal-v1` uses only features that exist today and are available **pre-conference**:

- **Relist count** — `distribution_count − 1`, floored at 0 (a petition
  distributed once has not been relisted). The strongest cheap signal: the tier
  rates the constants were fitted to run from ~0.8% at relist-0 to ~39.4% at
  relist-2+, a ~50× spread. Those constants are **frozen at their fitted
  values**, and the spread the corpus actually carries is smaller — 19.7×
  granted-only, 21.4× on the grant family, under `dist-v2`. See *The relist
  tiers, re-measured* below, the standing mis-fit finding rather than a
  correction. `NULL` `distribution_count` (never live-parsed) scores as unknown, not 0.
- **CVSG present** — `cvsg_date IS NOT NULL`. A Call for the Views of the Solicitor
  General is the Court's own signal of stakes; CVSG petitions grant ~28% vs ~3%
  without.
- **Originating circuit** — `originating_court`. Circuits vary in grant rate; a
  documented per-circuit weight.

Fee class (paid vs IFP) deliberately does **not** enter the score: IFP petitions
are Tier-0-excluded, and the selection pass skips the granted IFP dockets that
rule readmits for their merits events, leaving the scored set paid-only.

Deferred, each with a stated reason:

- **Below-decision division** (a dissent or en-banc split in the court below) is a
  strong salience signal but is **not recoverable** from the corpus today — no
  column, and not cheaply derivable from stored text. A later-version feature
  once the below-court signal is extracted.
- **Amicus-brief count** is arguably the strongest pre-decision salience proxy,
  and it is **readable**: `pipeline.interim_signals.amicus_briefs` counts the
  docket entries naming amicus or amici curiae, plus the distinct lead filers
  whose briefs are docketed as submitted and not yet accepted. The as-of
  projection counts them on a cert docket too
  (`pipeline.asof`). What is deferred is the rest of
  the feature — the persisted `amicus_briefs` column is the live application
  branch's alone, so no cert-branch count is stored, and no weight for one has
  been fitted. A later-version enrichment; neither shipped scorer depends on
  it.
- **Cheap-model QP enrichment** — an optional model pass over the questions
  presented to sharpen the deterministic score — is **default off** for the first
  release, so `sal-v1` is fully deterministic and free.

### `sal-v2`: two cohorts, never pooled

`sal-v1`'s features are docket-acquired — relists and CVSG accumulate over a
petition's life — so at arrival every observable petition scores `baseline` and the gate
is structurally inert at the one moment a truly prospective selection would
have to act: no cohort forms, no band stratifies, recall over realized grants
is zero by construction (the gate replay measures exactly this). `sal-v2`
opens that moment — at the draw rate plus one measured class, not full
coverage — with **two cohorts, never pooled**:

- **The arrival cohort** — selected at docketing by two named rules (the
  active carve-out predicate also applies there, but no trajectory score can
  clear the floor at zero distributions, so in effect the two rules are the
  cohort): a **random slice** (a keyed-hash draw over the case id under a
  registration-fixed key — the literal inside `pipeline.salience.arrival_draw`,
  deliberately not `SALIENCE_VERSION` — at
  `salience.arrival_sample_rate: 0.05`, effectively frozen once the cohort
  runs, over petitions filed on or before the registration-fixed
  `ARRIVAL_SLICE_UNTIL`, 2026-12-31) plus the **federal-petitioner carve-in**
  below, which that bound does not limit. The bound is on the filing date, so
  a petition filed inside the window and first seen after it is still drawn,
  and the slice is a rate-0.05 sample of the paid petitions filed in the
  first half of the OT2026 docket year: a figure from it names that window
  and its n. The cohort begins at
  the registration-fixed `ARRIVAL_COHORT_SINCE` (the OT2026 docket-year roll)
  and fills forward: a case filed earlier — including the standing
  never-resolved backlog whose distribution count was simply never parsed —
  is not at its arrival moment and never enters this cohort, though it still
  earns escalation selection as signals accrue. Moving that bound changes the
  arrival population and is a new pre-registered population, never a quiet
  widening. The two rules select
  populations with grant rates an order of magnitude apart, so they report
  separately, always: the **random-slice subcohort's** baseline is exactly the
  unconditional paid-arrival grant rate, no selection rule can game it, and it
  alone is the subcohort whose skill numbers transfer to live prospective use;
  the **carve-in subcohort** is a selected class with its own baseline, and
  any figure pooling the two (the leaderboard's `cert@arrival` block pools
  them mechanically) is not claimable without the per-rule cut
  (`metrics/README.md`).
- **The escalation cohort** — re-selected as relist / CVSG / response signals
  accumulate: `sal-v1`'s scoring, carried into `sal-v2` unchanged, which
  remains the right way to
  spend tournament budget on cases that have become interesting. It reports
  against its own risk-set baselines and never against — or blended with —
  the arrival cohort's.

**The caption class is the arrival feature's committed form.** The
petitioner's caption is the one party signal fixed at filing, and
`pipeline.caption` holds the registered rules: federal / state / private, read
from the structured `petitioner_title` column (else the caption's pre-` v. `
half), with the fixtures as the specification. Their census
(`fedcourts caption-census`) is the artifact any caption-keyed **selection**
constant must be frozen from — and only from a statistically reviewed run of
it under the rule version it names. That review of record has run for
`caption-v1`: the **federal carve-in predicate** (`classify_petitioner ==
"federal"` — the predicate, deliberately not the concept "government
petitioner", whose recall gap `caption-v2` below is what answers) is frozen
into `sal-v2` on a verified census replicating in all eight complete Terms
(OT2017–OT2024, lift 8.1–16.4×, intervals fully separated; OT2025 is
right-censored and counted as supportive, never held-out). The **state**
class never enters selection — per-Term unstable, its below-cap
slice underperforming the arrival population — though it is a *band* under
the caption-banded versions (placed above `elevated` from the class
marginal, and the band's own realized rate, net of its strongest members
leaving for `high`, does not settle that placement). Five Terms clear the
30-row realized floor — OT2017 n=39, OT2018 n=31, OT2019 n=42, OT2020 n=37,
OT2021 n=53 (`metrics/statpack.json`, refreshed 2026-09-14) —
and what decides nothing is not the spread alone but the **sign flip** inside
it: on the `sal-v4` segments the pack is rendered against, state lands *below*
`elevated`'s terminal rate in two of the five (9.7% vs 10.0%, 7.1% vs 10.5%)
and above it in the other three (10.3% vs 7.8%, 32.4% vs 11.2%, 28.3% vs
13.0%). Pooled over those same five Terms state runs 18.3% (37/202) against
`elevated`'s 10.5% (139/1330), which would weakly support the
registered placement — but the five were selected on sample size out of nine,
and the floor is a *per-Term* rule, so that pooled cut is a post-hoc read the
registration does not authorize and it is not claimed. The ordering rests on
the registration, frozen per version, rather than on a measurement. The gate replay still
cannot validate any caption feature, because the replay's reconstruction
carries the terminal caption: a declared gap, never papered over with a
replay number.

**`caption-v2` is the widened read, registered beside `caption-v1`, never over
it.** `caption-v1`'s census verification measured a federal recall gap:
genuinely federal petitioners its patterns classify `private`, in five shapes —
the `Office of the United States <office>` word order and the United States
Trustee; agencies and offices whose caption name leads with neither `United
States` nor `Federal`; the spelled-out form of an agency v1 carries only as an
initialism; the military departments as an officer's qualifier and the
deputy / under / assistant ranks of a federal office; and the sovereign behind
an `In re` caption. `caption-v2` reads those shapes, keeping v1's three
classes, its role-suffix stripping, and qui tam's precedence over every federal
read — the `In re` prefix reaching the relator pattern as well as the
sovereign's. Both rules are registered predicates in
`pipeline.caption.CAPTION_RULES`, and `fedcourts caption-census
--rule-version` cuts the same frame under either, so a widening is reviewable
as a per-class, per-Term delta rather than as an unlabeled re-run. It is
one-directional **by construction**, because `caption-v2` runs `caption-v1`
first and keeps any non-`private` answer: no caption can lose a `federal` or
`state` read it had under v1, so the delta is drawn from the `private` cell
only, which is what makes the two censuses comparable cell by cell. A caption
rule reaches **selection** only through a salience version that names it,
because a frozen constant names the predicate it was frozen from: `caption-v1`
through `sal-v2`, `caption-v2` through `sal-v3` and `sal-v4`.

A caption-banded version's activation sequences deliberately: the promotion
carrying the flip, then a metrics refresh, then prediction. A cell minted
under a version before that version's first refreshed statpack has **no
published baseline** — the version-pinned pool's designed `None`, never a
blend — so its skill column is legitimately empty and supports no claim; the
refresh, not the flip, is what opens the scored window.

Three constraints carry over from the versioning discipline. `sal-v2` is a
**new frozen version, never an in-place edit** — `sal-v1` rankings must replay
under `sal-v1` forever, which the scorer registry below is what enforces, and
`sal-v2` keeps `sal-v1`'s score function byte-for-byte: what it adds is the
caption dimension (two bands, one carve-in predicate) and the arrival draw,
never a refit of the escalation ranking. Any *fitted* arrival-time scoring
remains a later version's question — arrival-time signals live in small
subgroups, and the candidate's bar is the arrival population's own weighted
grant rate at comparable recall, measured against the denial-complete corpus,
not quoted from the census. And the
carve-out/band alignment is pinned by test: the always-include floor and the
carved bands' cutpoints are separate constants in separate files, and the
identity between "carved in" and "the expected strongest-band prefix" —
`(high,)` for `sal-v1`, `(federal, high)` for every caption-banded version — is
checked exhaustively over the achievable score lattice (relist count x CVSG x
originating circuit x petitioner class, the class axis carrying a caption each
registered rule reads differently), so a refit cannot open a silent gap
between carve and band, and a version keying on a feature outside that
enumeration must extend it or say here that its coverage is partial.

### `sal-v3`: the same scorer, reading `caption-v2`

`sal-v3` is `sal-v2` with the caption predicate swapped to `caption-v2` — the
same `sal-v1` ranking score, the same five bands in the same order, the same
carve-in shape, the same arrival selection. Only recall of the frozen thing
moves: `sal-v2` carves in `classify_petitioner == "federal"` under
`caption-v1`, `sal-v3` the same predicate under `caption-v2`, so `sal-v3`
carves in every petition `sal-v2` does plus the federal captions v1's patterns
miss. Those captions move in the **band** dimension too, from their trajectory
tier into `federal`, which is what makes `sal-v3`'s per-band base rates a
different published pool from `sal-v2`'s rather than a relabeling of one. That
is why it is a **new registered version and not an edit**: the
`sal-v2` carve-in is frozen on a reviewed `caption-v1` census, and a rule
widening under the old label would re-point a published constant at a
population it was never measured on.

`sal-v3` is a **frozen, superseded** scorer: `sal-v4` below is `sal-v3` read
under a second distribution parse, and the active version is `sal-v10`. Everything in
this section is `sal-v3`'s own record — the caption widening it registered, the
review that licensed it, and the pools its frozen predictions still replay
against — and none of it moved when the pointer did. Registration and activation are separate
steps, and the gap between them is where the review sits: a version is
registered while `SALIENCE_VERSION` still names its predecessor, so nothing
the live pass selects, latches, or stamps changes until the flip. The
registration order does not matter to scoring, because the statpack build
emits every registered version's bands in every Term — the active version's
in `segments`, each other's in `alt_segments` — so whichever version is
active at render time, every registered version's pool is in the
next-rendered pack. The refresh is still what opens the scored window: a
committed pack rendered before a version was registered carries no block for
it, so a `sal-v3` cell minted before the first post-registration refresh has
the version-pinned pool's designed `None` — legitimately empty, supporting no
claim, exactly as a pre-refresh `sal-v2` cell did. The bar the flip cleared is the same one
`sal-v2` cleared: a statistically reviewed `caption-v2` census, per Term and
pooled on the same frame as `caption-v1`'s, showing the widened class
replicating rather than diluting — with the evidential weight on the migrated
captions' outcome-free precision and the pre-registered replication shape,
never on the pooled-rate rise (the recovered captions were surfaced partly by
a grant-ranked residual scan, so any recall-gain figure is outcome-selected).
That selection also reaches the published number itself, in a known
direction, so it is stated where the number is read: the migrated rows enter
the `federal` pool with an outcome-selected grant record, sitting the pooled
`federal` rate roughly two to three points above an unbiased forward
estimate, and the trajectory bands they drained about a point low — on the
skill denominator a relative effect of a few tenths of a percent, far inside
a band that runs 11–41 resolved rows per complete Term on the census frame
(the statpack band, whose denominators the realized floor reads, runs 9–39
under `caption-v1`). Only an out-of-sample
re-census under `caption-v2`, once frozen-window Terms accrue, can estimate
the incremental class's forward rate; the activation review is not a
substitute for it. The sequencing holds as it did for `sal-v2`: the promotion
carrying the flip, then a metrics refresh, then prediction. On the realized
column, the flip only relieves pressure: under
`REALIZED_BAND_RATE_MIN_RESOLVED = 30` the `federal` band clears the floor in
one complete Term under either rule (OT2020 — 39 rows under `caption-v1`, 41
under `caption-v2`, with OT2023 moving from 22 to 29), so the other Terms'
realized-Term suppression is the designed answer for a thin pool, not a
consequence of the flip.

Two things the extra registered version does **not** license. The gate replay
scores `sal-v3` as it scores every registered version, but `sal-v2` and
`sal-v3` differ in nothing except a caption feature, and the replay's
reconstruction carries the terminal caption — so a `sal-v2` / `sal-v3` replay
comparison is exactly the measurement this artifact declares it cannot make,
and no precision or recall delta between them may be read from it (the two are
not run at a matched operating point either, and `sal-v3` carves in strictly
more, so its raw precision reads lower mechanically). And the two carve-in
subcohorts are **different arrival populations**, one selected by each rule's
predicate, so their outcomes never pool — the same rule that keeps the random
slice and the carve-in apart.

### The scorer registry

A salience version is not a function but five things that decide together what
a band label means: the score function, the band function, the band *names*,
the always-include rule, and the **distribution parse** the ranking's primary
feature is read under (below). A sixth belongs with them and deliberately does
not travel on the record: the always-include **floor** the carve-out compares
against is `config/tracking.yaml`'s single shared `salience.floor`, so it is
config rather than code and every registered version is held to the same value.
That is a real cost, stated rather than hidden — a replay run today reproduces
a past ranking only if the floor has not moved since, and a candidate scorer
cannot choose its own carve-out threshold without moving the shared one.
`pipeline.salience.SCORERS` holds each version as
one `SalienceScorer` record, and `SALIENCE_VERSION` names the **active** one —
the version the live pass scores with and stamps onto the corpus and onto every
prediction's frozen context. A refit registers a new record beside the old
rather than editing it, and `scorer(version)` raises on an unregistered label
rather than falling back, so no consumer can silently receive output banded
under a version it did not ask for. A version may also narrow the **segment** it
scores (`SalienceScorer.admits`, read through `in_segment`): `sal-v5`,
`sal-v6` and `sal-v7` leave Rule 20 writs out. Every reader of a version's bands — the
selection pass, the frozen cell band, the gate replay, the statpack's
per-version slices, the distribution census — applies it, so a row outside it
is in none of that version's cohorts or pools.

Three consequences are worth stating, because each is a place the discipline
could otherwise leak:

- **The corpus is single-version by design.** `salience_score` and
  `salience_version` are one column each, holding the active scorer's view. What
  makes history safe is not the corpus but the band and version frozen onto each
  committed prediction, so re-pointing the active version can never retroactively
  re-band a prediction **that carries a frozen band**. A prediction written
  before that block existed has its band re-derived from the row by the active
  scorer, and is re-baselined by a version switch; `base_rate_salience_version`
  on the evaluation is what makes that visible after the fact.
- **`statpack.json` publishes every version.** A base-rate pool is pinned to the
  scorer that assigned the band it quotes, so a prediction frozen at a retired
  version would lose its baseline the day the live pass moved on. Each Term
  carries the active version's `segments` plus an `alt_segments` block per other
  registered version, so every registered scorer's bands are published whether
  or not it is the live one. The **Markdown** pack renders the active version
  only, so a reader of `statpack.md` is reading one version of several. One
  qualification the parse adds, and it is a live one: the pack bands every
  version off the corpus's single `distribution_count` column, so a version
  whose declared parse is not the column's is published under the pool the
  *column's* reading built rather than its own, and the block carries no parse
  field to say so. Which version that is today, and why nothing consumes the
  mislabeled block, is in the parse section below.
- **The gate replay is a three-axis report.** Cells span Term x policy x
  version, and each (Term, policy, distribution parse) is projected once and
  scored by every registered version pinning that parse, so two versions cannot
  differ in the dockets they saw except where one deliberately reads them
  differently.
  They are not compared at a matched operating point, though: the floor and the
  capacity are shared, so a scorer with a different score scale selects a
  differently sized set. Read a cross-version comparison at matched **recall** —
  the bar pre-registered above — never as a bare precision delta
  (`metrics/README.md`).

### The distribution parse

The relist bucket is the score's primary signal, and it is derived — not
observed. A petition's distribution count is *parsed* out of free docket-entry
text, so which entries the reading admits is as much a part of the band as the
cutpoints are. `pipeline.cert_signals.DISTRIBUTION_PARSES` registers each
reading under a label, every `SalienceScorer` pins the one it was fitted on, and
a parse is added to the registry rather than edited — the same discipline the
scorer registry itself keeps, for the same reason: a reading that changed under
a stable label would silently redefine every band derived from it.

Three readings are registered. **`dist-v1`** matches the conference phrase
anywhere in an entry. **`dist-v2`** matches it only at the start of the entry,
which excludes a distribution belonging to some paper other than the petition:
a motion, an application, or a suggestion of mootness going to conference always
names that paper first (`Motion (25M82) DISTRIBUTED for Conference of …`), while
the petition's own distribution opens its entry with the word. Under `dist-v1`
that ancillary traffic counts toward the petition's trajectory, which reads a
petition as relisted on the strength of a motion's trip to conference.
**`dist-v3`** is `dist-v2` that also leaves out an entry dated before the
docket's docketed date (the payload's `DocketedDate`). A petition filed with a
motion for leave (to file under seal, out of time, or as a veteran), or behind
an application referred to the Court, waits on that paper's docket, and the
Clerk sends the *paper* to conference. Once the petition is docketed under its
own number the paid docket carries that history with it, and the paper's
distribution arrives as a bare entry-initial `DISTRIBUTED for Conference of …`
naming no paper, which `dist-v2` reads as the petition's. Its date is what
marks it: the Court cannot have distributed a petition it had not docketed. An
entry dated on the docketed date counts, and where the entry or the docket has
no fully specified date the entry is read as `dist-v2` reads it
(`cert_signals.distribution_match`).

The parses share the rest of the machinery — the same capture group, the same
date parse, the same distinct-conference-date dedupe — so two counts of one
docket differ by exactly which entries were read. The parse governs the
trajectory **count** only: `distributed_for_conference`, the cohort key, stays
unversioned, because an ancillary paper is distributed for the conference the
petition is on and a case must sit in one cohort rather than one per parse.

`sal-v1` through `sal-v3` pin `dist-v1`; `sal-v4` pins `dist-v2` (below), and
so do `sal-v5`, `sal-v6`, `sal-v7`, `sal-v8` and `sal-v9`. The **active**
`sal-v10` pins `dist-v3` ([below](#sal-v10-sal-v9-reading-dist-v3)), which is
also the reading the corpus's `distribution_count` column holds. The readers
of the petition's own conferences that carry no parse argument (the relist
trigger, the conference history, the count after a call for response, and the
conference that considered the petition) read the default parse
(`cert_signals.DEFAULT_DISTRIBUTION_PARSE`), so they mean the entries the
column counts and move with it. The active scorer's parse and the column's therefore agree, which is the
alignment that is load-bearing beyond banding: the relist-increment
claim reads its prediction-time count from the frozen context (which follows the
active scorer's parse) and its resolution-time count from the corpus column
(which is at the default), and the claim's "the count never falls" premise holds
across that pair only while the two readings agree. A `dist-v2` version made
active before the column was re-derived would have broken that premise
**upward** — a narrower prediction-time count against a wider resolution-time
one — which is why the column re-derivation orders first in the activation steps
below, and why the flip moves `SALIENCE_VERSION` and the parse registry's
default in one commit rather than two. The three frozen `dist-v1` versions keep
that pin **after** the flip: a prediction frozen at `sal-v3` replays against the
reading its band was derived from, whatever the column now holds. The
relist-increment resolver enforces the alignment cell by cell, off the
committed pair alone: the outcome's signals block stamps the parse the column
declared at resolution, and where that label differs from the one the frozen
`salience_version` pins, the claim resolves unavailable rather than comparing
across the parse boundary (`pipeline/claims.py`) — a pair straddling an
activation is masked, never mis-graded, and a pair aligned on either side of
one keeps resolving.

The evidence a new parse would be argued from is the **`distribution-census`**
artifact ([cli.md](cli.md)): two parses counted over one frame — the gate's scored
segment with pending rows kept, since the count is a banding input read long
before a petition resolves — banded by one scorer, reporting changed counts, the
band-transition matrix, a per-Term rollup split by docket maturity, a per-band
rollup keyed on the baseline parse's band, and every changed case id. Both
counts come off each case's latest **live-shaped** snapshot, because the
entry-initial rule is a claim about the live channel's entry conventions, and
counting a REST payload under it would report a channel artifact as a parse
delta.

Three things about the artifact's shape decide what may be read off it:

- **Every cut carries its own denominator.** `cases` is the rows whose latest
  **live-shaped** snapshot disclosed a proceedings list, not the frame: a case
  with no live-shaped snapshot at all — a REST-only docket among them, whose
  entries the entry-initial rule may not be read against — counts `unobservable`
  instead, and the frame is `cases + unobservable`. The banner prints the
  coverage fraction, so a census that read a tenth of its frame cannot announce
  itself like one that read all of it. Maturity likewise has two denominators,
  at both levels: `frame_pending` (census-wide and per Term) counts pending
  across the whole frame, while the per-Term `pending` counts it among the
  observable rows only. Which way the two diverge is itself a finding — maturity
  is a property of the docket and readability a property of the pull, so neither
  count may stand in for the other.
- **The transition matrix is the full band-by-band square, zero-filled.** An
  omitted cell and an observed zero are different findings. Which half of the
  square a parse pair can occupy at all is a property of the pair, not of the
  artifact: where the candidate's matches are a subset of the baseline's — the
  entry-anchored reading against the entry-anywhere one — the count can only
  fall, and every registered band function is monotone in it (pinned by a test
  over the registry), so no case can move to a stronger band. `count_increased`
  is the frame-level check on the nesting; the zero-filled strengthening cells
  are the conclusion, measured. The empty half is an identity, not a finding,
  and reversing the two parse arguments moves it — which is why the banner
  counts occupied cells rather than reporting a density over the whole square.
- **The per-band cut is keyed on the baseline band** — the incumbent *reading*
  of the same snapshot, which is not necessarily the label the case carries in
  the corpus (that comes off the max-latched `distribution_count` column, which
  no side of this census reads). So "what share of `elevated` would move" is
  answerable from the artifact rather than only by joining the changed ids back
  against the corpus. It partitions the observable rows: an unobservable case
  has no count and so no band, and the per-band `cases` sum to `cases`, never to
  the frame. Each band carries its own `pending`, because the bands are built
  from the conference count and a pending docket has had fewer conferences —
  band and maturity are correlated by construction.

It is produced by running the command where the corpus is pulled, read-only
(a dev checkout or the corpus environment), with the content store wired: a
checkout without it observes a few percent of the frame, as the replay note
below measures. A full census is a walk of up to two hours, so it does not fit
the corpus-check lane's 30-minute check limit. The review is conducted over the JSON, which carries a `corpus_sha256`, so it
says which corpus state it is re-derivable against. Both parse labels are
arguments, so once a further reading is registered it is argued with no code
change. The band function defaults to the active scorer, and `--version` names
another.

On the command, only the **incumbent** parse defaults. `--baseline-parse`
follows `DEFAULT_DISTRIBUTION_PARSE` because the registry names the incumbent;
`--candidate-parse` is required, as it is on the library function, because the
challenger is whatever a caller is arguing for and the registry cannot know it.
Defaulting the challenger to a label would also mean that the commit activating
that label quietly turns a bare invocation into a parse-against-itself census,
reporting no movement on every row.

**Activating a parse is three pieces of work, not one.** The census is the
*input-level* cut and its matrix is conditional on the first of them:

1. **Re-derive the corpus `distribution_count` column** under the new parse, on
   a writer job — `fedcourts rederive-distribution-counts --parse <label>`
   ([cli.md](cli.md)), dispatched as run-repair's `rederive-distribution-parse`
   pass, naming the label in `repair_target` (`dry-run`, read, then `apply`;
   [pipeline.md](pipeline.md)). Its write
   bypasses the max latch (a direct `UPDATE`, the shape the bulk scrubs use),
   because the latch lives in the upsert path
   itself: a narrower reading routed through `upsert_rows` is a silent no-op
   that reads as convergence. Until the column is genuinely re-derived, every
   downstream consumer is still reading the outgoing parse's counts. Three properties of
   that command decide what the step can honestly claim.

   Its frame is the **live slice**, wider than this census's scored segment,
   because the column is the corpus's and one left mixed-parse outside the
   gate's segment would mean different things on different rows — so its
   changed count can exceed the census's, and only its census-frame sub-count
   is the figure this artifact measured.

   What it compares is **the stored column against the candidate reading**, not
   two readings of one snapshot as the census does. Those coincide only where
   the stored column is a faithful incumbent reading, which is why the command
   is run **twice**: once under the incumbent parse, which must report `changed
   = 0`, and then under the candidate. A non-zero control run is stored-column
   drift — a degraded payload, a dedupe merge-max, a backfill gap — and until
   it is triaged the candidate's count is a sum of the parse and that drift,
   with no way to tell which is which.

   And a row whose latest live-shaped snapshot discloses no proceedings
   **entries** is reported `unobservable` and left as it is, never written to
   0. That is narrower than the max latch it replaces, which rejected any
   regression whatever its cause: an empty or absent entry list is caught, a
   merely truncated one is not. The control run above is what stands in for the
   rest.

   The re-derivation is durable only as far as the ingest default is. The live
   channel re-polls pending petitions and open merits proceedings and upserts a
   count read under `cert_signals.DEFAULT_DISTRIBUTION_PARSE`, which the latch
   takes wherever it is higher — so a re-polled row reverts to the incumbent
   reading unless that default moves to the same parse, and on exactly the rows
   the parse moved. The standing poll is not the only channel: `refresh-dockets`
   and the Term walker's re-serve run **resolved** rows through the same upsert,
   so the revert set is "whatever is re-served", not "whatever is pending"
   (`backfill-live-signals` is the exception — it fills nulls and touches
   nothing else). The sweep converges the column; moving the default is what
   keeps it converged, and the two belong in one batch rather than two.2. **Rebuild the statpack**, so each band's published base rate is measured over
   a population banded under the same parse. A band whose membership moved but
   whose quoted rate did not is a mislabeled baseline. Expect the rebuild to
   move a *rate*, not merely to relabel members: on the `dist-v1` → `dist-v2`
   census of record ([freeze-record.md](freeze-record.md)) `elevated` shed 118
   of its 2,364 rows, 5.0% of the band, and the rebuild moved its published
   rates accordingly — a rebuild that leaves the expected band's rate where it
   was is evidence the rebuild did not happen.
   The rebuild also **re-bases every other registered version's
   `alt_segments`**, and that half is consumed: the pack bands all versions off
   the one column, so once the column reads the new parse the `sal-v1` /
   `sal-v2` / `sal-v3` blocks are measured on populations *their* declared parse
   never defined, and a prediction frozen at the outgoing active version silently
   re-baselines against one. The block carries no parse field to make that
   visible, unlike a replay cell. So the rebuild is not a mechanical step: it
   needs a decision, taken at activation, either to record the parse on the block
   or to state that the outgoing version's frozen predictions re-baseline.
3. **Re-measure the relist-tier grant rates** the cutpoints sit between. The
   tiers are empirical rates for "0 relists", "1 relist", "2+"; re-reading which
   entries count as a relist re-populates those buckets, so the cutpoints are
   fitted to the old populations until they are re-measured.

Step 1's position is an **invariant, not an ordering preference**: a narrower
version must never be made active before the column is re-derived. Frozen
contexts would then carry the narrow counts while the corpus column still held
the wide ones, and the relist-increment claim's "the count never falls" premise
would break upward — a resolution-time count exceeding a prediction-time count
by the ancillary lines the narrower reading dropped, which would read as docket
movement that never happened. The test suite pins only the **label** here (the
active scorer's parse equals the registry's default), which a commit moving both
together would satisfy with the stored column untouched. So the invariant is
settled by a data check rather than a test.

**The check is the writer's own report, not a census.** `distribution-census`
takes *neither* side off the column — both counts come off the latest live-shaped
snapshot, deliberately, because the column holds one parse's answer max-latched
and so could not supply either side on equal terms. So a census run after the
re-derivation compares the incoming parse against itself and its zero is a
tautology about the label. What settles the invariant is the re-derivation
dispatch's own applied-row count, plus a `query` spot check on named rows whose
stored count must have fallen to the narrow reading's value. That fails loudly if
the writer's latch bypass did not bite.

**And the window does not close at the merge — it closes at the promotion.**
`run-pull`'s `live` mode is a scheduled workflow, so it runs from the **default
branch**, where the outgoing default parse is still in force until the flip is
promoted. Every live poll in that window re-derives the wide count for the rows
it touches and writes it through `upsert_rows`, whose `distribution_count` latch
is a `MAX` — so the re-inflation is **permanent**, and no later narrow write can
lower it again. Once the flip is live that is exactly the upward break the
invariant exists to prevent, on whichever pending rows the poll happened to
reach. So the re-derivation is run **again after the promotion lands**, or the
live writers are held across the window; the spot check is taken on the far side
of it, never before.

And the census answers the *input* question only. Who the gate would actually
fund is a rank-and-cap question — a band move also moves a petition's cohort
rank, and a band move out of the strongest band moves it out of the
always-include carve-out into the rank contest — so that is read from
`salience-replay` with the candidate version registered, never from the
transition matrix. The replay does that for a version that is registered but
**not active**: it scores every registered scorer, and builds one reconstruction
per (Term, policy, distribution parse), so a candidate pinning a second parse is
projected under its own reading and each cell records its own
`distribution_parse` — which is what lets a cross-version comparison say whether
two cells saw one reading.

### `sal-v4`: the same scorer, reading `dist-v2`

`sal-v4` is `sal-v3` with the pinned distribution parse changed to `dist-v2` and
nothing else — the same `sal-v1` ranking score, the same `caption-v2` band rule,
the same five bands in the same order, the same carve-in shape, the same
reachable ladders, the same arrival selection. In the registry it reuses
`sal-v3`'s callables rather than copies of them, so the two versions cannot drift
apart in anything but the parse. What moves is not how a docket is scored but
what the score's primary feature is read off: `dist-v1` counts an ancillary
paper's trip to conference toward the petition's relist trajectory, `dist-v2`
counts only the petition's own distributions. Because `dist-v2`'s matches are a
subset of `dist-v1`'s and every registered band function is monotone in the
count, a row's `sal-v4` band is its `sal-v3` band **or weaker, never stronger**.

That direction is what makes this a new registered version and not an edit, on
the same argument `sal-v3` rests on: `sal-v3`'s per-band rates are frozen on
populations counted under `dist-v1`, and re-reading the count under a stable
label would re-point a published constant at a population it was never measured
on.

`sal-v4` was activated with `DEFAULT_DISTRIBUTION_PARSE` naming `dist-v2` beside
it, and is superseded by [`sal-v6`](#sal-v6-sal-v5-read-through-caption-v2),
which pins the same parse, so that activation moved the version pointer alone.
Wherever an activation changes the pinned parse, the two constants move in
**one commit**, never two: the relist-increment claim reads its
prediction-time count from the frozen context (the active scorer's parse) and
its resolution-time count from the corpus column (the default parse), so a
commit that moved one and left the other would break that claim's monotonicity
premise for as long as the split stood. What licensed the *registration* was the
`dist-v1` → `dist-v2` distribution census recorded in
[freeze-record.md](freeze-record.md), scoped to a `sal-v4` that is `sal-v3` with
the pinned parse changed and nothing else; it explicitly did not license
activation. What licensed activation is the three steps listed above, taken in
that order, with the sequencing invariant settled by its own data check — the
activation record, with the decision step 2 asks for and the tier re-measure
step 3 asks for, is in [freeze-record.md](freeze-record.md).

**The scored window opens at the first post-promotion metrics refresh, not at
the flip** — the same sequencing `sal-v2` and `sal-v3` took, and it is stated
here rather than only in their sections because it is an operator's constraint
on the next predict dispatch after any future flip: a cell minted under a
version the committed pack does not yet render reads the version-pinned pool's
designed `None` — legitimately empty, supporting no claim — and a whole round
minted before the refresh has no skill column. For `sal-v4` that refresh has
run: the committed pack's Terms stamp the active version, `sal-v4` sits in its
`alt_segments` beside the other superseded versions, and `elevated`'s published rates moved with the
re-derived column (the falsification check the activation registered — a
rebuild leaving them unmoved would have been evidence it did not happen).

One maintenance command is worth naming beside that, because the flip changes
what it would do. `unlatch-overselected` recomputes each pending cohort under
the **current** scorer and clears the rows the recomputation would not pick — so
run after the flip it would de-select pending petitions the parse demoted, the
41 rows that leave `high` on the census frame among them. That is a selection
change, and the replay run of record has close to no power to license it. It is
not part of activation; do not fold it in.

Two of those steps left a decision rather than a number, and both are settled
here so a reader of the committed artifacts is not left to infer them.

**The outgoing version's frozen predictions re-baseline; the block does not
record its parse.** `statpack.json` bands **every** registered version off the
corpus's single `distribution_count` column, so once that column reads `dist-v2`
the `sal-v1` / `sal-v2` / `sal-v3` `alt_segments` blocks are measured on
populations *their* declared parse never defined — and a prediction frozen at
`sal-v3` reads one of them. Step 2 offers two ways out: record the parse on the
block, or state that the re-baselining happens. The second is taken. Recording
the parse would be a schema change on the committed pack, which is its own
review and its own drift check, and it would not repair the frozen prediction —
it would only label the substitution. Stating it does the work the label would:
a `sal-v3` cell's published baseline after the rebuild is `sal-v3`'s band rule
over `dist-v2` counts, which is `sal-v4`'s pool wearing `sal-v3`'s name, and the
difference is bounded by the census delta — 159 changed bands on 13,839
observable rows, 1.149% pooled, but the bound that matters is per band, since the
movement concentrates: `elevated` 118 of 2,364 (**5.0%**) and `high` 41 of 1,023
(**4.0%**), four to five times the pooled figure, and `high` is the always-include
tier. (Those are the registration census's figures, taken on blob `b16b856f…`,
not this section's `c6b43484…`.) Any cross-parse comparison of a `sal-v3` cell's
skill against a `sal-v4` cell's is reading through that substitution and must
say so.

**The relist-tier cutpoints do not move, and the re-measure that would have
moved them is published instead** — the next subsection. The cutpoints stay at
`sal-v3`'s: moving a fitted constant under a stable version label is the exact
edit the registry exists to forbid, and a refit is a new registered version,
argued from the re-measure as the census argued `sal-v4`.

#### The relist tiers, re-measured

Activation step 3. The tiers `sal-v1`'s ranking score is fitted to — the
empirical grant rates for "0 relists", "1 relist", "2+" — are re-populated by
the parse, because which entries count as a relist decides who is in each
bucket. Measured over the **same frame the distribution census reads**
(live-slice, paid, modern-cert SCOTUS petitions with a parseable Term), on the
**resolved** rows, with both counts taken snapshot-side off each case's latest
live-shaped snapshot so the two readings are compared on identical rows.

The basis, stated because a rate without one is not a measurement:
**snapshot-side recount, not a column read** — the corpus column still held
`dist-v1` counts when this was taken, so the `dist-v2` column-side confirmation
lands with the post-apply statpack rebuild. Corpus blob
`c6b43484cab17ac7495d23d1c81f01ad686be098914d88cbe6d9b9cb7085e085`, latest pull
`2026-08-28`, latest stored snapshot `2026-07-13`, store-served. Frame 13,840
rows, 13,839 observable, 1 unobservable, 13,341 resolved.

This is a **fit diagnostic for a ranking constant, not a scoring baseline.** It
pools the whole walked range with no own-Term exclusion and no
`base_rate_lookback_terms` cut, so none of these numbers is the per-Term,
prior-Terms-only band rate an evaluator scores Brier skill against (*Base rates
& baselines for the predicted segment*, below). Quoting one as a forecast anchor
would break the leakage guard registered there.

**Two outcome vocabularies, and the reading depends on which.** The pipeline has
two granted-side membership tests, and both include GVR:
`GRANTED_DISPOSITIONS` (the binary target `actual_granted` projects onto) and
`GRANT_FAMILY_DISPOSITIONS` (what the statpack's published `est_grant_rate`
counts). They coincide on this frame, whose only resolved dispositions are
granted, GVR, denied and dismissed. A granted-only cut that drops GVR is a
*third* vocabulary the pipeline neither scores nor publishes — so it is reported
here beside the grant family rather than instead of it, because the mis-fit below
lands in different tiers under each.

| relist tier | resolved (`dist-v1` / `dist-v2`) | granted-only (`dist-v1` / `dist-v2`) | grant family (`dist-v1` / `dist-v2`) | fitted constant |
| --- | --: | --: | --: | --: |
| 0 | 9,768 / 9,892 | 1.188% / **1.284%** | 1.730% / **1.820%** | 0.8% |
| 1 | 2,566 / 2,486 | 8.262% / **8.407%** | 13.016% / **13.475%** | 7.8% |
| 2+ | 1,007 / 963 | 24.926% / **25.234%** | 38.431% / **38.941%** | 39.4% |

Pending rows sit outside those denominators and are censored unevenly across the
tiers — 449, 42 and 7 under `dist-v2`, which is 4.3%, 1.7% and 0.7% of each
tier's observable rows. The censoring cuts toward conservatism at relist-0, where
it is largest.

Two findings, and they point in different directions.

**The parse itself barely moves the tiers, and does not sharpen them.** All three
rates rise, by 0.096, 0.145 and 0.308 percentage points. All three rising is a
**mixture shift, not a uniform improvement**: the overall grant rate is fixed at
579/13,341 = 4.340% under either reading, so the rates can only all rise because
mass moved into the low-rate tier. Two of the flows are exact rather than
inferred, because relist-2+ is the ceiling of a count that can only fall (pure
outflow) and relist-0 its floor (pure inflow): **44 resolved rows carrying 8
grants left 2+** (18.2%, below 2+'s own 24.9%, so 2+'s rate rises), and **124
resolved rows carrying 11 grants entered 0** (8.87%, far above 0's own 1.19%, so
0's rate rises too).

That second number is the informative one. The petitions `dist-v2` demotes grant
at roughly the relist-1 level, so they are *not* indistinguishable from genuine
relist-0 petitions, and demoting them costs a little top-to-bottom separation:
the 2+-to-0 rate ratio falls from **20.99× to 19.65×**, and on the grant family
from 22.21× to 21.40×, so the direction does not depend on the vocabulary.
Whether that ~4–6% loss is real or sampling noise is not settled by 11 grants on
124 rows, and it is not
what the parse was argued for — `dist-v2` is a correctness claim about what the
DISTRIBUTED phrase means, not a discrimination improvement. It is recorded here
so a refit starts from it rather than from the assumption that a
narrower reading is a cleaner one. It inherits one caveat from how the re-measure
was taken: the tier here is read off each case's **latest** live snapshot, its
final count, while the score applies these constants to the count **as at
prediction** — the same final-versus-as-at gap
[outcome-decomposition.md](outcome-decomposition.md) names for its 37% bound. A
refit taking these numbers at face value would fit final-count tier rates for
prospective use on systematically lower as-at-prediction tiers. Nothing in any of
it moves a cutpoint.

**The standing constants mis-fit the corpus, and which tier mis-fits depends on
the vocabulary.** Against **granted-only**, the 2+ constant is the outlier: 0.394
against 25.234% is 1.56×, +14.2 points, while relist-0 and relist-1 sit *below*
their measured rates at 0.62× and 0.93×. Against the **grant family** — the
vocabulary the statpack publishes in and `salience.py` names as the constants'
source — it inverts: 0.394 against 38.941% is **1.01×, +0.46 points**, essentially
exact, and the mis-fit moves to relist-0 (0.44×) and relist-1 (0.58×). One
constant is nearly right in each reading and never the same one. So the three
constants are not all estimating the same quantity on this frame; which of them
is wrong is not answerable from the measurement, only from the fitting frame they
were taken from, which is not recoverable here.

Two things the measurement *does* establish. The divergence is **invariant to the
parse** — 1.56× at `dist-v2` and 1.58× at `dist-v1` granted-only, 1.01× and 1.03×
on the grant family — so whatever causes it, the parse does not. And corpus drift
does not cause it either, at least at 2+: the fresh `dist-v1` reading (24.926%)
agrees with the committed statpack's own 2+ pooling (≈24.89%) to within four
hundredths of a point, so a corpus that had drifted 14 points under the constant
would have had to drift the published pack with it, and it did not. The cause is
unidentified and is stated as unidentified.

**This is recorded, not corrected.** The mis-fit is a refit's question and it
cannot be closed by editing one constant, because the always-include **floor**
is entangled with it — and entangled *differently* under each vocabulary, which
is the sharpest reason the refit has to be a registered version rather than an
edit. `salience.floor` is 0.28, set to sit at the relist-2 / CVSG grant-rate
band. Substituting the **granted-only** 0.25234 for 0.394 leaves the band alone —
every 2+ petition still clears the `high` cutpoint of 0.20 — but drops it out of
the carve-out for every originating circuit except `cadc`, the only nudge large
enough to reach 0.28: 0.2980, against `ca5`'s 0.2780, `ca9`'s 0.2691 and an
unlinked petition's 0.2573. Substituting the **grant-family** 0.38941 instead
changes nothing at all, since it sits above the floor already. So one refit
silently strips the always-include tier of almost every 2+ petition and the other
is a no-op, and the choice between them is a vocabulary decision nobody has taken
on the record. A refit therefore has to re-decide the floor and the vocabulary in
the same version, which is exactly why it is a new registration and not a
constant edit.

Because the floor consequence turns on it, note what the floor's own comment
means today: `config/tracking.yaml` describes 0.28 as "the relist-2 / CVSG
grant-rate band", and on this measurement that description is true of CVSG
(0.283) and, on the grant family, of relist-2+ (0.38941 — above it), but not of
relist-2+ read granted-only (0.25234 — below it).

Three consequences of the parse change, each measured on the census of record
rather than assumed. The figures are dated evidence and live in
[freeze-record.md](freeze-record.md); what they are quoted for here is what they
mean for the activation now taken.

- **Five cases read never-distributed under `dist-v2`** — four falling 1 → 0 and
  one, `scotus/68076851`, 3 → 0 on three motion lines. The four are relist-0
  under both readings (relists are `max(0, count − 1)`), so their bands do not
  move; the fifth crosses two cutpoints and bands `high` → `baseline`, which puts
  it among the 41 `high`-leavers rather than beside the other four. All five are
  a declared divergence from the cohort key either way:
  `distributed_for_conference` is deliberately unversioned, so they stay in the
  conference cohort their ancillary paper was distributed for while carrying a
  zero count. That is the designed behaviour of an unversioned cohort key, not a
  defect, and it is on the record so a later reader does not rediscover it as
  one.
- **41 cases leave `high`**, the always-include tier — a real selection
  consequence, since leaving `high` means leaving the carve-out and entering the
  rank contest. Whether such a case is still funded is a rank-and-cap question,
  which is `salience-replay`'s to answer and not the census's.
- **118 cases leave `elevated` for `baseline`**, 5.0% of that band, which is why
  the statpack rebuild should be expected to move `elevated`'s published rate.

The **selection** question those consequences raise is answered by
`salience-replay` — the replay scores every registered scorer, so registration
alone was enough to ask it, and `sal-v3` stays askable beside `sal-v4` for the
same reason. The run taken at the registration commit, with its
numbers and its vintage, is in [freeze-record.md](freeze-record.md), and its
standing is the part that belongs here: it is **provisional and carries almost
no power**. It settled nothing about the activation, and the activation does not
close it — the question of what the rank contest does with a demoted petition is
still open, and the instrument that would settle it is named at the end of this
section.

Two facts about that run, either of which would be enough on its own. Only four
of its nine (Term, policy) cells select anything at all — the three OT2022 cells
and both `arrival` cells select nothing under either scorer — so "the two
scorers agree" rests on four comparisons, not nine. And the rows it could
reconstruct are not a sample of the frame but the *granted* end of it: on this
blob the reconstructable rows carry grant-family rates of 42.1% (OT2023) and
40.0% (OT2024) against 3.2% and 0.09% on the rows it could not read, and hold 90
of OT2024's 91 grants. No rate, band mix, precision or recall from such a run
transfers to the frame.

The cause is data availability rather than the replay's method, and it is worth
naming precisely because `corpus_sha256` invites the opposite reading: that hash
identifies the SQLite **index**, while the snapshot payloads the replay
reconstructs from live in the per-case content store. A checkout without the
store wired reads only the snapshots the blob itself carries — the same census
re-run in that state observes a few percent of the frame where the store-wired
census of record reached 99.993%. On so small a read almost no conference cohort is
capacity-bound, so the rank contest has hardly any opportunity to drop a demoted
petition and an observed zero disruption is consistent with any amount of it at
full coverage. The instrument that would settle the question is the same replay
run where the store is wired, which is `run-backtest`'s salience-gate replay
([metrics/README.md](../metrics/README.md)) — a dispatch, not a local command.

### `sal-v5`: `caption-v3`, a call-for-response relist count, and Rule 20 writs out

`sal-v5` is `sal-v4` with three changes and nothing else — the same `sal-v1`
ranking constants, the same band cutpoints, the same five bands in the same
order, the same `dist-v2` parse pin, the same carve-in shape and the same
arrival draw. Each change is a new **input**, not a re-fitted constant, which is
why the relist-tier mis-fit above stays a later version's question.

`sal-v5` is **registered and never activated**: the live pass never scored,
latched or stamped under it, and no cell's frozen context carries a `sal-v5`
band. Registration puts `sal-v5` everywhere a registered version is read: its bands in
every rendered pack's `alt_segments`, its cells in every `salience-replay`, and
its frame in the distribution census. It stays registered so that whatever was
published under its label replays, but its `caption-v3` reading carries
post-outcome information on resolved rows (below), so the candidate for the
flip is [`sal-v6`](#sal-v6-sal-v5-read-through-caption-v2), which keeps the
other two changes and reads the petitioner class through `caption-v2`.

**1. `caption-v3`.** The band and the carve-in read the petitioner class through
`caption-v3` (`pipeline.caption.petitioner_class_v3`), registered in
`CAPTION_RULES` beside `caption-v1` and `caption-v2`, which are unchanged. It is
`caption-v2` with one check run first, ahead of every caption pattern: a
petition whose petitioner-side counsel is the Solicitor General's office —
`sg-office-v1`'s petitioner reading is `yes` (`pipeline.counsel`, its dated
roster, read over the whole row with no cut) — reads `federal`. Because the
check precedes the sub-national officer fallback, a Warden's or Sheriff's
caption the office files for is federal, not state; because it precedes the
qualified state markers too, it moves a state-officer caption the office appears
for on the petitioner side, which is the predicate the census measured. A row it
does not fire on reads exactly as `caption-v2` reads it, so the rule can only move
a `private` or `state` read to `federal`. `CAPTION_RULES` registers every rule as
a predicate on a **row**, since this one reads more than the caption string;
`caption-census --rule-version caption-v3` cuts the same frame as the other two.

What the counsel reading admits, and why it disqualifies `sal-v5`. Only the
petitioner side is read, and `sg-office-v1` never reads `other` (amici, invited
briefs, intervenors). That guard does not keep amici out: the Clerk lists a
United States amicus supporting petitioners under "Petitioner", so a post-grant
amicus brief reads as the office on the petitioner side. A resolved row's list
is its terminal one, and the index dates no entry, so on a historical pool the
`federal` class `caption-v3` adds can be the outcome itself, written after the
grant: a supporting amicus, or a consolidation with a government petition in the
grant order. Of the 16 resolved rows `caption-v3` moves, at least 5 (all granted) carry
that kind of post-outcome information (19-1257 and 25-840 by a supporting
amicus, 18-1587, 24-20 and 24-422 by consolidation at the grant), and no stored
snapshot of a historical row predates its grant to date the rest. The figures
and their vintage are in the 2026-10-30 entry of
[freeze-record.md](freeze-record.md).

**2. The relist count allows for a call for response.** A call for response
takes the petition off the conference it was distributed for, so the
distribution after the response is the conference the call deferred it to, not
a relist — on the complete Terms OT2017–OT2024 a second distribution after a
call grants at 4% (1,026 rows) against 23% (1,257 rows) without one, the
single-distribution level rather than the relist level. `sal-v5` counts relists
as

> `relists = max(0, distribution_count − 1 − s)`, where `s = 1` exactly when
> `distributed_after_call ≥ 1` and `distribution_count − distributed_after_call
> ≥ 1`, and `s = 0` otherwise (`distributed_after_call` `NULL` included).
> `distribution_count` `NULL` stays the never-parsed sentinel.

(`pipeline.salience.call_for_response_superseded`.) `distributed_after_call` is
a withheld corpus column the live poll latches at ingest
(`cert_signals.distributions_after_call`): the distinct conference dates named
by petition distributions (the `dist-v3` reading `distribution_count` holds)
filed strictly after the first call for response, less any conference that a
distribution filed on or before the call, or undated, also names. `NULL` means
the docket shows no dated call. So `s = 1` says the petition was distributed
before the call and again after it, and the discount removes exactly the
distribution that followed the call.

The rule is **monotone over a petition's life**, the premise the statpack's
risk sets rest on (a band only strengthens). A call that arrives after the
petition's distributions has no distribution after it yet, so it leaves every
relist the petition already had — a reschedule's, a relist's — counted. The
discount turns on only when a distribution after the call adds a conference,
and that conference enters `distribution_count` in the same poll, so the count
the discount is taken from never falls. A test walks every sequence of up to
four events from {reschedule, call, redistribution, relist} and pins that no
prefix's band is stronger than a later one's. A call before any
distribution supersedes nothing (`distribution_count −
distributed_after_call` is 0). The ranking constants and the cutpoints are
unchanged; only the bucket a petition's count lands in moves.

**3. Rule 20 writs leave the scored segment.** A petition whose opening entry is
a petition for a writ of mandamus, prohibition or habeas corpus (and/or one of
them), naming no certiorari, is outside `sal-v5`'s segment
(`SalienceScorer.admits`, `corpus.is_rule_20_writ`): it is not scored, not
cohorted, not carved in, and enters none of `sal-v5`'s statpack slices, replay
cells or census frame. A petition for a writ of certiorari — certiorari before
judgment included — stays in, and so does an `ambiguous` entry naming both writs
and a row whose writ was never read. The census counts 250 paid writs in the
graded cert population with one grant-family outcome in 244 resolved (17-801,
the government's own mandamus, a GVR).

The classification is the opening entry's text, never the caption: a Rule 20
petition is captioned "In re …", and so is a sealed certiorari petition (the
census finds six, 21-1397 among them, granted). The entry lives in the snapshot
payload, not in any index column, so the live poll latches it at ingest into a
withheld column, `opening_writ` (`cert_signals.opening_writ`: `certiorari`,
`rule-20`, `ambiguous` or `other`, off the first "Petition for a writ of … filed"
entry, read past an extension application), fill-in latched and kept off the
`query` retrieval rows exactly as `call_for_response_at` is
(`corpus.RETRIEVAL_WITHHELD_COLUMNS`). The release's sensitivity line reads the
same entry through the same reader, so the two never disagree about which
dockets are writs. The scope is `sal-v5`'s and `sal-v6`'s, not Tier 0: a writ
stays in predict scope, and under the active `sal-v10`, whose segment is `sal-v6`'s, it is neither scored nor
selected. The live pass stamps it with the active version and no score, so the
gate reads it as deferred, not as a row no pass has reached, which the gate's
fail-open would fund; a writ latched under `sal-v4` keeps its latch, since the
latch is one-way.

**What is owed before the statpack can publish `sal-v5` honestly.** Both row
inputs the two new rules read are latched by the live poll at ingest, and a row
the rotation no longer polls keeps `NULL` in each column it predates:

- `distributed_after_call` — empty on every decided row polled before the
  column existed, which is almost every historical call for response;
- `opening_writ` — empty on every row polled before it existed, decided or not,
  until its next poll.

Each is filled by run-repair's **`salience-cert-backfill`** pass (`fedcourts
backfill-salience-cert-columns`, `pipeline.salience_cert_backfill`), which reads
each cert-form live-slice row's newest stored live snapshot through the ingest
parser (`cert_signals.call_for_response_date`,
`cert_signals.distributions_after_call`, `cert_signals.opening_writ`) and writes
each reading into a NULL only, leaving a stored value alone (stricter than
ingest's upsert, where a fresh reading replaces it); a count whose snapshot dates
the call differently from the stored `call_for_response_at` is reported as
`pair_mismatch` and not filled. It fills
`call_for_response_at` on the same rows, the call the relist rule's supersession
is dated by. The pass is a value on the maintainer-owned `run-repair` selector
(`src/fedcourtsai/repair_passes.py`), applied only after its dry run is read:

```bash
gh workflow run run-repair.yml --ref main \
  -f repair=salience-cert-backfill -f repair_mode=dry-run
gh workflow run run-repair.yml --ref main \
  -f repair=salience-cert-backfill -f repair_mode=apply -f repair_bound=<the ledger's total_fills>
```

Read the dry run's `unobservable` first (a blob with no content store behind it
reads every fetched row there), then each column's `would_fill`; a `dry-run`
re-dispatch after the apply is the control and must report `total_fills = 0`.

Until it lands, read `sal-v5`'s `alt_segments` over past Terms as **not
`sal-v5`'s pool**. On a row with both columns empty `sal-v5` reads exactly as
`sal-v4` reads, apart from `caption-v3`, which needs no back-fill because counsel
is already stored: no call supersedes anything, so the call-for-response rows sit
in `elevated` with their sal-v4 relist count; and no writ is excluded, so the 250
paid writs (almost all denied) stay in the pools. Rows the live poll has read
since each column existed do carry the readings, so a past-Term pool mixes two
readings in proportions set by poll history rather than by any rule. A `sal-v5`
pool from that pack is therefore neither the registered rule nor `sal-v4`, and
nothing may quote it; `sal-v5` is inactive, so no cell does. The pack rendered
after the back-fill is the first whose `sal-v5` block measures the registered
rule.

The census figures in this section are on blob `251805e6…a982ef` (newest pull
2026-10-29).

### `sal-v6`: `sal-v5` read through `caption-v2`

`sal-v6` is `sal-v5` without `caption-v3`: the call-for-response relist count
(change 2 above) and the Rule 20 writ scope (change 3) as `sal-v5`'s own
callables, over `sal-v3`'s `caption-v2` band, carve-in and reachable ladder, with
the same `dist-v2` parse pin, cutpoints, band vocabulary and arrival draw. On a
row with no call for response and no Rule 20 entry it scores, bands and carves
exactly as `sal-v4` does, counsel or none. Its petitioner class is read off the
caption, so it is fixed at filing and the reachable-ladder premise the
statpack's risk sets rest on holds, as under `sal-v3` and `sal-v4`.

`sal-v6` is a **frozen, superseded** scorer: `sal-v7` below is `sal-v6` read
through `caption-v4`, and its bands stay published in `alt_segments` for the
cells that froze them. It
pins `dist-v2`, the default parse at its activation, so the
flip moved one constant. It was registered inactive first, on the pattern
`sal-v5` set, and the back-fill state above reads the same for it: a past-Term
`sal-v6` pool measures the registered rule only on a pack rendered after the
`salience-cert-backfill` apply. The activation record is in
[freeze-record.md](freeze-record.md).

**What the flip moves.** On a row with no call for response and no Rule 20
entry, nothing. A petition distributed again after a call for response loses
the relist that distribution read as, so it scores, bands and ranks lower; on
the post-back-fill pack that thins `elevated` and `high` and raises
`elevated`'s rate (the 2026-10-31 entry of [freeze-record.md](freeze-record.md)
quotes the pooled figures). A Rule 20 writ leaves the scored segment: the live
pass neither scores nor latches it, stamping it deferred, and a cell placed on
one freezes no band. The first pass under the flip also latches each pending
conference cohort's `sal-v6` top-N beside the latches `sal-v4` already placed
there, because a cohort's capacity counts no existing latch; that pass funds
more petitions in the conferences then pending than either version alone
would. The sequencing is every earlier flip's: the promotion carrying the
flip, then a metrics refresh, then prediction. Nothing enforces that order, so
a scheduled predict run that falls between the promotion and the refresh
mints its cells against the old table. The committed `statpack.json` already
carries a `sal-v6` block in `alt_segments`, so a cell minted before that
refresh does get a pooled anchor, but `statpack.md` still renders `sal-v4`'s
table, which the predict prompt reads as a version mismatch, sending the cell
to its caption-class floor and a flag.

**The activation prerequisites,** stated here so the flip does not rediscover
them, with where each stands:

- the frozen cell band and scope, which hold. `cell_context` bands a cell off
  the cell's own payload, and the as-of projection behind it re-derives
  `distributed_after_call` from that payload, so the relist rule is
  reproducible from what the cell can read. The base row reads its
  `opening_writ` off the payload too (`cert_signals.opening_writ`, the reader
  ingest and the back-fill use, on the cert form only), and the band freeze
  refuses a row outside the active version's segment (`in_segment`), freezing a
  null band with the signals still frozen, so a cell on a Rule 20 writ freezes
  no `sal-v6` band. Under a version whose segment narrows nothing (every
  version through `sal-v4`) the freeze never refuses. The class is read off
  the payload's caption, which every cell can read;
- the rule against the census's reading, measured. The census classified a
  call as superseding from each snapshot's dated `petition_distributions`; the
  rule reads `distributed_after_call`. Over the complete Terms OT2017–OT2024,
  after the back-fill, the two agree on `s` on 1,465 of the 1,470 rows with a
  call for response (99.66%), and every disagreement is definitional (a call
  dated after the first conference sat, or one following a relist or a
  reschedule), with the rule reading `s = 1` on each. The per-Term table and
  the case ids are in the 2026-10-30 entry of [freeze-record.md](freeze-record.md),
  on blob `d6086761…aa18703a` (newest pull 2026-10-30);
- a statpack refresh rendered after the back-fill, under the same statistical
  bar `sal-v3`'s activation cleared, read at matched recall against `sal-v4`.
  The refresh is the metrics refresh on blob `ffc504df…`, which descends from
  the back-fill's `d6086761…`; its per-band pools are quoted in the activation
  entry. The matched-recall reading is `salience-replay`'s, from the
  salience-gate replay over OT2017–OT2024 the activation entry quotes: the
  petitions `sal-v4` selects beyond `sal-v6` at `resolution` grant at the
  eligible frame's own rate, and `distribution-1` selects the same petitions
  under both;
- a refused band carries its own stamp. A cell outside the active version's
  segment freezes `band = null` with `signals_observable = true` and
  `band_refused = "outside-segment"`, so a reader tells it apart from an
  unobservable docket and from an application docket without inferring it
  from the flag. The field joins what every cell reads, so it is registered as
  the harness boundary `context-band-refused`.

### `sal-v7`: `sal-v6` read through `caption-v4`

`sal-v7` is `sal-v6` with the petitioner class read through `caption-v4`: the
call-for-response relist count, the Rule 20 writ scope, the `dist-v2` parse pin,
the cutpoints, the band vocabulary and the arrival draw are `sal-v6`'s, as the
same callables, and the band, the carve-in and the reachable ladder read the
class through `caption-v4` exactly as `sal-v6` reads it through `caption-v2`.

`sal-v7` is a **frozen, superseded** scorer: `sal-v8` below is `sal-v7` read
through `caption-v5`, and its bands stay published in `alt_segments` for the
cells that froze them. It pins `dist-v2`, the default parse at its activation,
so its flip moved one constant. It was registered inactive
first, which put its bands in every rendered pack's `alt_segments`, its cells
in every `salience-replay` and its frame in the distribution census before any
selection read it. The activation record is in
[freeze-record.md](freeze-record.md).

**`caption-v4`.** `caption-v4` (`pipeline.caption.petitioner_class_v4`,
registered in `CAPTION_RULES` beside the three earlier rules, which are
unchanged) is `caption-v2` with one check run first, ahead of every caption
pattern: a petition whose **captioned petitioner** has the Solicitor General's
office as **counsel of record** reads `federal`. The check reads the row's
petitioner-side counsel entries, keeps one only where it is marked counsel of
record, `sg-office-v1`'s roster places its attorney in the office on the
docket's filing date (`pipeline.counsel.office_entries_at_filing`), and its
party names the petitioner the caption names
(`caption.names_captioned_petitioner`). The party match is lead against lead:
each name up to its first comma or semicolon, the role suffix and "et al."
dropped, case- and space-folded, the shorter lead's words the longer's trailing
words. The counsel block abbreviates the caption's officer title and drops a
given name ("Baltazar, Warden, et al." for "Juan Baltazar, Warden, et al."), but
keeps the surname and the agency's own name, and the lead is the part both
renderings keep. Because the check precedes the sub-national officer fallback, a
Warden's caption the office files for is federal, not state; because it precedes
the qualified state markers too, so is an ICE field-office director's caption
the state markers misread ("Director of the New York Field Office"). A row the
check does not fire on reads exactly as `caption-v2` reads it, so the rule can
only move a `private` or `state` read to `federal`, and every row it moves
`caption-v3` moves too. A bare sovereign party ("United States") matches only
a caption that is the sovereign itself, never one whose name merely ends in it.

The roster test is at the filing date, narrower than the annotation's own
per-entry reading, which places a name anywhere in the docket's life and admits
a successor's late write on a federal party. The entry the rule reads is the one
the petition's filing writes, so its attorney is either in the office the day
the docket opens or in private practice: a private petition filed while its
counsel of record was in private practice stays private after that attorney
becomes Solicitor General, and a successor the office substitutes on a pending
federal petition does not move the class either.

The rule's recall gaps, declared: an office entry whose party is generic
("Federal Parties") names no captioned petitioner, so it moves nothing (the
caption-v2 patterns read 26-104, whose office entry is listed so, and
`caption-v6` reads it where the office is the block's only counsel of
record, the `sal-v9` section); and
`sg-office-v1`'s roster names the office's leadership and one career deputy,
so a petition whose counsel of record is another Assistant to the Solicitor
General is missed without trace.

**Why the party match removes `caption-v3`'s leak.** Both post-outcome shapes
that set `sal-v5` aside enter the petitioner block under a party other than the
captioned petitioner: a supporting amicus as "United States", and a government
petition consolidated at the grant under the government's own name. On the
census frame `caption-v3` moves 21 live-slice scored-segment rows off their
`caption-v2` class and `caption-v4` moves 15. Of the 6 it does not, 5 are
exactly the rows the 2026-10-30 entry of [freeze-record.md](freeze-record.md)
names as carrying post-outcome information (19-1257, 25-840, 18-1587, 24-20,
24-422); the sixth, 19-546, lists the office for its captioned petitioner only
under an acting Solicitor General who took office after the docket was filed,
a successor's entry the filing-date roster test leaves out.

**When the reading exists.** The entry `caption-v4` reads is the one the
petition's own filing writes: the block for the captioned petitioner is set at
docketing from the petition's cover, so on a pending row the class is what the
docket showed at filing. The stored snapshots say so where they can: the entry
is on the earliest stored snapshot of all 5 pending moved rows and of the 2
resolved moved rows that have a snapshot from before their outcome (25-1103,
26-48). The other 8 resolved moved rows have no stored snapshot from before
their outcome, so their entry cannot be dated. The residual those 9 carry is
the office **substituting** for a captioned petitioner after the grant, such as
a federal officer represented privately at the cert stage, by an attorney
already in the office when the docket was filed. No stored record of a
historical row can separate that from an entry written at filing, so it is a
declared gap rather than a measured zero. The same premise is what the reachable
ladder needs: the class is fixed at filing apart from that residual.

**The census.** `caption-census --rule-version caption-v4` against
`caption-v2`, pooled over the complete Terms OT2018–OT2024 (the census pools
only Terms with no unresolved row):

| class | `caption-v2` | `caption-v4` |
| --- | --: | --: |
| federal | 75.76% (125/165) | 75.29% (128/170) |
| state | 23.24% (79/340) | 23.24% (79/340) |
| private | 5.27% (524/9,947) | 5.24% (521/9,942) |

Five complete-Term rows migrate, all from `private` (19-71, 20-1044, 20-1478,
23-411, 24-1246), three of them grant-family. The evidential weight is
on the migrated rows' outcome-free precision, not on that rate: 12 of the 15
moved rows' captions name a federal agency or an officer's title, and the other
3 (19-71, 25-952, 26-111) carry a personal name only, read `federal` by
the office's appearance alone. The shapes were surfaced by forecasts flagged on
petitions that went on to be granted, so the migrated rows' grant record is
partly outcome-selected, in the direction that lifts the `federal` pool. On five
rows of 170 that effect is small, but it is the reason no recall gain may be
quoted from this table.

**What `sal-v7` moves.** Every moved row moves into `federal`. Of the 15,
5 are pending: 25-952 (from `elevated`), 26-111 and 26-145 (from `baseline`),
and 26-146 and 26-379 (from `state`). 25-952, 26-145 and 26-146 are already
selected; 26-111 and 26-379 are not. The 10 resolved moves are 6 from
`baseline`, 2 from `elevated` and 2 from `high`.
`uv run python scripts/checks/caption_v4_band_census.py` lists them, with the
corpus vintage. The census and band figures in this section are on blob
`f6beb2e3…4d502` (newest pull 2026-11-01, newest stored snapshot row
2026-07-13); the snapshot dating under *When the reading exists* was read on
blob `3ddb381f…c41a05` (newest pull 2026-10-31) with the per-case content
store read the same day.

**The frozen cell band and the replay projection.** Every reader that bands a
projected row rather than a stored one — the frozen cell band
(`cell_context.build`) and the gate replay's projection (`asof.project_row`) —
reads `caption-v4` through exactly one counsel fact: whether the captioned
petitioner's counsel of record is the Solicitor General's office. The projected
row is a `caption.CutRow`, which carries that boolean and refuses any counsel
entry, party or attorney list, so nothing else about counsel reaches the band or
the cell, and the cell's `context.json` gains no field. The fact is read by one
function, `caption.sg_counsel_of_record_at_cut`, off the payload **as served,
before any redaction**, for forward and replay cells alike: a forward cell's
payload is read as it is placed, and the replay and back-test provisioners
(`cert_backtest`, `merits_backtest`, `salience_replay`) read it off the snapshot
they are about to redact, then redact the snapshot as before. So under
`caption-v4` forward and replay cells band on one rule. The function reads the `Petitioner` block only,
an entry only where it is marked counsel of record and its party names the
captioned petitioner, and an attorney only where `sg-office-v1`'s roster places
them in the office on the payload's `DocketedDate`
(`counsel.office_entries_at_filing`), the roster test a stored row is read
under too.

The fact is **knowable at the cut** by two guarantees, both enforced in that
function. It is read only off a payload the docket served by the cut: a forward
cell's stored snapshot (`as-stored`) or a stored snapshot from before the cutoff
(`dated`). A `truncated` payload is a later pull cut down by date, whose counsel
blocks are undated and so are the later pull's, and a `blind` one is the same
pull with its proceedings removed; neither is the record at the cut, so on either
the fact is false and the class is `caption-v2`'s. And the roster test admits no
one who was not in the office on the filing date, which precedes the cut, so no
one who took office after the cut either: `sg-office-v1`'s late-write reading (a
successor's name on a federal party) is never applied. The cost is declared: a
replay or back-test cell reconstructed by truncation bands as `sal-v6` would on
the class, so a `sal-v7` replay reading measures `caption-v4` on its `dated`
cells only, and the provenance mix each replay cell reports says how many
those are. The same refusal binds a **forward** cell rebuilt by truncation,
and that is most forward cells placed at a moment: a petition is usually first
pulled after its docketing day, so its arrival cut precedes every stored
snapshot. On the ledger at `main` `96544a9c9` (blob `7fd93dcc…`, newest pull
2026-11-06), 38 of the 55 forward arrival cells (one per case and cutoff;
126 of the 180 prediction files across predictors and runs) are `truncated`, and an
office-filed petition among them, such as 26-111's arrival cell, freezes its
`caption-v2` band while its record carries the office's entry. `sal-v8` below
reads the fact there. Under `sal-v6` and every earlier version nothing reads
the fact.

**Two readings of one rule.** The census, the band census script and the
statpack's `sal-v7` block band **stored** rows, so they read the row's whole
counsel list as of its last write; a cell and the gate replay's projection read
the list the docket **served by the cut**. Both apply the same three tests (the
`Petitioner` side, counsel of record, the captioned party) and the same
filing-date roster test, so they differ only in the list. The stored list can
hold an entry for the captioned petitioner written after a cut — the
substitution residual above — and a cell on a `truncated` or `blind` payload
reads the fact as false whatever the stored list holds (under `caption-v4`;
`caption-v5` reads a forward cell's `truncated` payload, the `sal-v8`
section). So a stored-row figure
in this section, and the statpack's `sal-v7` rates, can read a row `federal`
that a cell cut on the same docket would not; the replay's `dated` cells are
the reading a cell actually makes.

**The activation readings.** The census above, re-run on the activation's
blob, finds the same 15 moves. The first pack carrying a `sal-v7` block (the
metrics refresh `12f759dc9`, on blob `2adbff38…9cfc`) pools `federal` at
75.54% (139/184) over OT2017–OT2024 against `sal-v6`'s 75.98% (136/179), the
five moved complete-Term rows leaving the other bands all but unchanged; those
pools band stored rows, so they carry the substitution residual above. The gate replay over OT2017–OT2024 reads `sal-v7`'s cells equal to
`sal-v6`'s in every Term and policy, because no cell in that frame has a
`dated` projection, so the replay cannot see `caption-v4` there: the
matched-recall reading over the `dated` provenance runs over zero rows. That
registered leg is unmet, and the activation departs from the registration on
it, proceeding on the bar `sal-v3`'s activation cleared alone: the census and
its outcome-free precision.
The 2026-11-04 entry of [freeze-record.md](freeze-record.md) carries the
tables and the dry run's size.

### `sal-v8`: `sal-v7` read through `caption-v5`

`sal-v8` is `sal-v7` with the petitioner class read through `caption-v5`: the
score, the relist count, the writ scope, the `dist-v2` parse pin, the
cutpoints, the band vocabulary and the arrival draw are `sal-v7`'s, as the same
callables, and the band, the carve-in and the reachable ladder read the class
through `caption-v5` exactly as `sal-v7` reads it through `caption-v4`.

`sal-v8` is a **frozen, superseded** scorer: `sal-v9` below is `sal-v8` read
through `caption-v6`, and its bands stay published in `alt_segments` for the
cells that froze them. On stored rows it bands as `sal-v7` does, so the live
pass, the latches and the pack's pools did not move at its flip; only a forward
cell's frozen band could. It pins `dist-v2`, so its flip moved one constant. It
was registered inactive first, which put its bands in every rendered pack's
`alt_segments` and its cells in every `salience-replay` before any cell froze a
`sal-v8` band. The registration and activation records are in
[freeze-record.md](freeze-record.md).

**`caption-v5`.** `caption-v5` (`pipeline.caption.petitioner_class_v5`,
registered in `CAPTION_RULES` beside the four earlier rules, which are
unchanged) is `caption-v4` with one wider admission for the cut fact. On a
stored row it is `caption-v4` exactly: the same counsel-of-record check, the
same party match, the same filing-date roster test, over the row's whole
counsel list. On a projected row it reads the fact
`caption.sg_counsel_of_record_on_forward_cut` produced, which applies the same
tests to the same `Petitioner` block and differs from
`caption.sg_counsel_of_record_at_cut` in one place: on a cell whose mode is
`forward`, a `truncated` payload is read too. On a replay or back-test cell it
is `caption-v4`'s fact, and a `blind` payload, a replay provenance, is never
read. The projected row (`caption.CutRow`) carries each reading as its own
boolean (`caption-v6`'s is a third, the `sal-v9` section) and still refuses every counsel entry, party and attorney, so the
cell's `context.json` gains no field.

**Why a forward truncated payload is read.** `caption-v4` refuses a
`truncated` payload because its counsel blocks are undated, so they are the
later pull's, not the record at the cut. On a replay cell that matters: the
later pull may postdate the outcome, and the substitution residual under
*When the reading exists* is outcome-adjacent. On a forward cell neither
holds. The case is pending (the predict lane provisions with
`--refuse-terminal`), so no pull of it can record an outcome, and the forward
cell's record keeps the counsel blocks (the back-test and gate-replay
provisioners redact them; a forward provisioning does not), so the engine already reads the office's entry the band would
ignore. The band then reads what the cell reads, and the same list its anchor
pools: the statpack bands stored rows, which read the whole counsel list, so a
`sal-v8` forward truncated cell bands in line with its anchor pool. The residual is the office
substituting for the captioned petitioner between the cut and the pull the
cell was rebuilt from; the roster test still bounds it to an attorney in the
office on the filing date, and on an arrival cell the gap is the days between
docketing and the first pull.

**Two readings, one forward and one replay.** `sal-v8`'s forward cell and its
replay cell on the same truncated docket can freeze different bands, which
`sal-v7`'s never do. That is the forward cell's information set showing
through: a back-test or gate-replay cell is blind to counsel identity by
construction (`provision.redact_snapshot`), a forward cell is not, and
`caption-v5` keys on the cell's mode, so a replay cell provisioned without
the redaction still reads `caption-v4`'s fact. So a `sal-v8` replay
reading measures `caption-v5` exactly as a `sal-v7` one measures `caption-v4`,
on the `dated` cells alone, and it says nothing about the forward truncated
cells `sal-v8` moves.

**What `sal-v8` moves.** On stored rows, nothing: the live pass, the latches,
the census and the statpack's bands read `sal-v8` as `sal-v7`, so its
`alt_segments` block equals `sal-v7`'s segments row for row. On frozen cell
bands, only a forward cell placed on a `truncated` payload whose `Petitioner`
block names the office as counsel of record for the captioned party, which
moves into `federal`. `uv run python scripts/checks/sal_v8_forward_cells.py`
re-places the ledger's banded forward cells that way and lists the cells that
would freeze another band under `sal-v8`; no frozen band changes.
On the ledger at `main` `96544a9c9` (blob `7fd93dcc…`, newest pull
2026-11-06, newest stored snapshot row 2026-07-13) it finds 457 banded forward
cells, one per case, event and cutoff, across every moment (300 `as-stored`,
37 `dated`, 120 `truncated`); of the 120, 3 would freeze `federal`:
26-111's arrival cell (`baseline` → `federal`), and the call-for-response
cells of 26-145 (`baseline` → `federal`) and 26-146 (`state` → `federal`).
The re-placement reads each case's newest stored snapshot, not the pull the
cell was placed on, so it is a reading of the rule over today's counsel
blocks rather than a replay of the cells. Of the 120, 6 were frozen under
`sal-v7` (26-111's arrival cell among them); the rest under `sal-v3`, `sal-v4`
or `sal-v6`, and 26-145's and 26-146's under `sal-v4`. The re-placement's
`sal-v7` band reproduces the frozen band on all 6. On stored rows `sal-v8`
also latches as `sal-v7`: the activation dry run
(`scripts/checks/salience_activation_dry_run.py`) with either version active
plans 0 new latches and refuses the same 257 rows.

**The activation prerequisites,** stated here so the flip does not rediscover
them, with where each stands; the activation entry of
[freeze-record.md](freeze-record.md) carries the readings:

- the first metrics refresh after the promotion carrying the registration,
  so the committed pack's `alt_segments` holds the `sal-v8` block a cell
  minted under the flip pools its anchor from. Met: the refresh merged to
  `main` as `47838bb39`;
- the committed pack's `sal-v8` block equal to its `sal-v7` segments, which
  `jq '[.terms[] | .segments == (.alt_segments[] | select(.salience_version
  == "sal-v8") | .segments)] | all' metrics/statpack.json` prints as `true`.
  Met on that pack, and `segment-anchors` pools the two versions to the same
  anchors;
- the activation dry run under `sal-v8`, planning no latch `sal-v7` does not.
  Met: both plan 0 new latches and refuse the same 257 rows;
- the forward re-placement above, re-run on the activation's blob, as the
  activation's evidence. Met: the same 3 cells. No outcome-clean reading
  exists for the move: every moved cell is pending, and the replay cannot see
  a forward truncated cell at all. The bar is the one `sal-v7`'s activation cleared, the rule's
  outcome-free precision: each moved cell's caption and counsel entry are
  read, and all 3 cells the registration's re-placement finds are among the
  15 rows the `caption-v4` census moves on stored rows (blob `f6beb2e3…`,
  re-confirmed at `sal-v7`'s activation).

### `sal-v9`: `sal-v8` read through `caption-v6`

`sal-v9` is `sal-v8` with the petitioner class read through `caption-v6`: the
score, the relist count, the writ scope, the `dist-v2` parse pin, the
cutpoints, the band vocabulary and the arrival draw are `sal-v8`'s, as the same
callables, and the band, the carve-in and the reachable ladder read the class
through `caption-v6` exactly as `sal-v8` reads it through `caption-v5`.

`sal-v9` was the active scorer until [`sal-v10`](#sal-v10-sal-v9-reading-dist-v3)
superseded it, and its bands are in the pack's `alt_segments`. It bands every
stored row as `sal-v8` does but the rows `caption-v6` moves, which were
pending at its flip, so the pack's resolved pools did not move there. It pins
`dist-v2`, the default at the time, so its flip moved one constant. It was registered inactive
first, which put its bands in every pack rendered after the registration and
its cells in every `salience-replay`. The registration and activation records
are in [freeze-record.md](freeze-record.md).

**`caption-v6`.** `caption-v6` (`pipeline.caption.petitioner_class_v6`,
registered in `CAPTION_RULES` beside the five earlier rules, which are
unchanged) is `caption-v5` with one more reading of the petitioner-side counsel
entries, run where `caption-v5`'s check does not fire: a petition whose
petitioner side has **no counsel of record but the Solicitor General's
office** reads `federal`. The test (`caption._office_is_sole_counsel_of_record`)
takes every petitioner-side entry marked counsel of record and holds where
there is at least one, `sg-office-v1`'s roster places every one's attorney in
the office on the docket's filing date
(`pipeline.counsel.office_entries_at_filing`, the roster test `caption-v4`
applies), and at least one names a party whose label is neither empty nor
opens on the sovereign's name ("United States", "The United States", "United
States as amicus curiae"). The party need not name the captioned petitioner.
A row neither check fires on reads its `caption-v2` class, so the rule can only
move a `private` or `state` read to `federal`, and it moves every row
`caption-v5` moves.

**The shape it reads.** `caption-v4`'s party match has a declared recall gap:
the Clerk sometimes lists the office's entry under a label the caption does not
carry. 26-630 is captioned for officers under personal names ("Antone Moniz,
et al."), with nothing federal in the lead, and its one petitioner-side entry
is the Solicitor General as counsel of record for "Federal Respondents", the
parties' role in the court below. That label names no captioned petitioner, so
`caption-v5` reads the caption alone, as `private`, and
`federal-label-check` flags it under `sal-v8`.

**Why the two post-outcome shapes fail the test.** Both post-outcome shapes
that set `sal-v5` aside add the office to a petitioner block that already holds
the private petitioner's own counsel of record: a supporting amicus, and a
government petition consolidated at the grant. The sole-counsel test fails on
both, since an entry of record there is not the office's. The sovereign
exclusion covers a block whose only listed entry is the amicus's because the
index never held the petitioner's counsel; a petition the sovereign itself
files is captioned for the sovereign, which `caption-v4`'s match reads. Over
the 13,993 live-slice scored-segment rows `sal-v8` admits (13,553 resolved,
440 pending), 26 carry an office entry of record at filing on the petitioner
side that `caption-v4`'s match does not read. The office is the only counsel of
record on 23 of them: 22 already read `federal` through the caption patterns,
and the 23rd is 26-630. The other 3 share the block with another party's
counsel of record: 24-416, `federal` by its caption, and 18-1587 and 25-840,
two of the five rows the 2026-10-30 entry of
[freeze-record.md](freeze-record.md) names as carrying post-outcome
information, which stay `private`. In this frame no resolved row passes the
test without already reading `federal` by its caption; that is an absence in
13,553 resolved rows, not a proof for later ones. The band census script
prints these counts beside the moves.

**What `sal-v9` moves.** One stored row, pending: 26-630, from `baseline` to
`federal`, not selected under `sal-v8`. No resolved row moves, so
`caption-census --rule-version caption-v6` equals `caption-v5`'s in every Term
and class, and a statpack rendered on the same blob carries a `sal-v9` block
equal to its `sal-v8` segments in every Term apart from `ingested`, which
counts pending rows (OT2026: `federal` 23 against 22, `baseline` 563 against
564).
`uv run python scripts/checks/caption_v6_band_census.py` lists the moves with
the corpus vintage. Under `sal-v9`, `federal-label-check` reads 20 of the 433
pending paid petitions in predict scope `federal` (that check's frame, not
the scored segment's 440) and flags none, against 19 and one alarm under
`sal-v8`. The move has no outcome-clean reading: no resolved row is read
`federal` by the sole-counsel test alone, so the `federal` anchor a cell
banded by it is scored against is the caption-read pool's. These figures are on blob `524ad095…ecc46` (newest pull 2026-11-15,
newest stored snapshot row 2026-07-13); 26-630's own row was last polled
2026-11-13, its docketing day.

**When the reading exists, and its residual.** The entry is the one the
petition's filing writes, as under `caption-v4`. The sole-counsel test adds a
dependence on what the block does not hold, so a stored row read long after
filing can pass it where the block at filing would not have: the office
substituting for a privately represented petitioner after a grant, by an
attorney already in the office at the filing, with the earlier counsel's entry
dropped. That is `caption-v4`'s substitution residual with a wider party
label, and no stored record of a historical row can date it. The same holds
wherever the block lacks the private petitioner's entry of record for any
other reason (a petitioner with no counsel of record, an entry the index never
held) and the office's entry names a party other than the sovereign, such as
a consolidated government petition listed under an agency's name; the
sovereign exclusion covers only the amicus's label. No resolved row
in the frame moves, so no pool carries it today; a resolved row that later
passes the test enters the `federal` pool with that residual, and a re-run of
the band census names it.

**Frozen cell bands and the replay.** The projected row (`caption.CutRow`)
carries the reading as a third boolean, `sg_office_petition`
(`caption.sg_office_petition_on_forward_cut`), and still refuses every counsel
entry, party and attorney, so the cell's `context.json` gains no field. On a
**forward** cell the fact is `caption-v5`'s or the sole-counsel test over the
payload's `Petitioner` block, on every provenance a forward cell is placed on,
under the roster test on the payload's `DocketedDate`. On a **replay or
back-test** cell it is `caption-v4`'s fact, as under `caption-v5`: the
sole-counsel test turns on the absence of other entries, and it is read only
where the block is the cell's own unredacted record of a pending case. So a
`sal-v9` replay reading equals `sal-v8`'s, measures nothing about the
sole-counsel reading, and a forward cell and a replay cell on one docket can
freeze different bands, as under `sal-v8`.

**The activation prerequisites,** stated here so the flip does not rediscover
them, with where each stands; the activation entry of
[freeze-record.md](freeze-record.md) carries the readings:

- the first metrics refresh after the promotion carrying the registration, so
  the committed pack's `alt_segments` holds the `sal-v9` block a cell minted
  under the flip pools its anchor from; a cell banded under a version the
  pack does not publish freezes an anchor with a null rate. Met: the refresh
  merged to `main` as `50244479f`;
- that block present in every Term and equal to the pack's `sal-v8` segments on
  everything but `ingested`: `jq '[.terms[] | [.alt_segments[] |
  select(.salience_version == "sal-v9") | .segments | map(del(.ingested))] ==
  [.segments | map(del(.ingested))]] | all' metrics/statpack.json` prints
  `true` on a pack rendered while `sal-v8` is active. The comparison is of
  one-element lists, so a pack with no `sal-v9` block prints `false`. Met on
  that pack, and `segment-anchors` pools the two versions to the same
  anchors;
- the band census re-run on the activation's blob, each moved row's caption
  and counsel entry read, since the bar is the rule's outcome-free precision.
  Met: one move, pending 26-630, its caption and its one counsel entry as the
  registration read them;
- the activation dry run (`scripts/checks/salience_activation_dry_run.py`)
  under `sal-v9`, whose new latches are the moved pending rows and no others.
  Met: 1 new latch, 26-630's arrival, where `sal-v8` plans 0, and both refuse
  the same 258 rows.

### `sal-v10`: `sal-v9` reading `dist-v3`

`sal-v10` is `sal-v9` with the pinned distribution parse changed to `dist-v3`
and nothing else: the score, the relist count, the writ scope, the cutpoints,
the band vocabulary, the carve-in, the reachable ladder and the arrival draw
are `sal-v9`'s, as the same callables. What moves is the input the relist
count is read off. `dist-v3`'s matches are a subset of `dist-v2`'s and every
registered band function is monotone in the count, so a row's `sal-v10` band
is its `sal-v9` band or weaker, never stronger.

`sal-v10` is the **active** scorer: `SALIENCE_VERSION` names it and
`DEFAULT_DISTRIBUTION_PARSE` names `dist-v3`, moved in one commit, so the live
pass scores, latches and stamps under it, ingest writes the stored column
under `dist-v3`, every band and count a cell freezes is a `sal-v10` reading,
and the pack's `segments` are its bands from the first refresh after the
promotion that carries the flip, with `sal-v9`'s in `alt_segments`. It was
registered inactive first, which put its cells in every `salience-replay`.
The registration and activation records are in
[freeze-record.md](freeze-record.md). A replay cell is a `dist-v3` reading
only where its reconstruction keeps the docketed date: a payload cut on or
before the docketing day has had `DocketedDate` cut with its other dated
fields, and reads there as `dist-v2`.

**What the parse moves.** The listing
(`scripts/checks/docketed_bound_distribution_census.py`, over the frame and the
read `rederive-distribution-counts` uses) and the rows it names are in
[freeze-record.md](freeze-record.md): 52 rows of the live slice, each one
conference lower, 23 of them in the gate's scored segment. The re-derivation
rewrote 54: those 52 and two OT2018 rows outside the scored segment whose
stored count was still a `dist-v1` one. Each moved row's
entries were read: on every one the distribution left out is a motion's or an
application's, entered before the petition was docketed.

**What the activation settled.** The pieces of work
[above](#the-distribution-parse), in that order, with one substitution: the
`distribution-census` matrix was not read to completion, and the listing with
the repair pass's own census-frame count (23 counts change, 20 rows change
band) stands in for its changed-row figures, nothing for its per-Term
maturity:

- the stored column re-derived under `dist-v3` on run-repair's
  `rederive-distribution-parse` pass, after the control pass under `dist-v2`
  was read, and run again once the flip is live, since until the default moved
  a re-polled row was written back under `dist-v2`. A metrics refresh on
  `main` came between the first apply and the flip's promotion, so the
  committed pack published a `sal-v10` block before a cell froze under it;
- **the outgoing version's frozen predictions re-baseline; the block does not
  record its parse**, the decision `sal-v4`'s activation took. The pack bands
  every version off the one stored column, so after the rebuild a `sal-v9`
  cell's published baseline is `sal-v9`'s band rule over `dist-v3` counts,
  which is `sal-v10`'s pool under `sal-v9`'s name, as the `dist-v2` versions
  before it. The difference is bounded by the rows that change band in the
  scored segment: 20 of its 1,360 `elevated` rows, 1.5% of the band, which
  `baseline` gains. The `elevated` anchor an OT2026 docket pools moves from
  24.81% to 25.01%; `baseline`'s, a risk-set rate, does not move, and no
  other band's does;
- **the relist-tier cutpoints do not move**, and the re-measure is published
  in the activation record: 18 resolved rows leave the one-relist tier for
  the no-relist tier, none of them granted, and the two-or-more tier is
  untouched.

The flip also moved the readers of the petition's conferences, since they
follow the default: the relist trigger, the conference history, the count
after a call for response and the conference that considered the petition,
and with them the admission guard, the missed-forecast bound and the
set-aside census. What each reads differently on the moved rows is counted in
the activation record.

**The declared residual.** Three stored columns those readers feed are
fill-in latched and are not re-derived: `conference_history` keeps a step for
the left-out conference on a row polled before the flip, `relisted_at` keeps
a date on a resolved row whose first distribution followed a motion's
conference closely, and `distributed_after_call` keeps its count. So on such a
row the history can list one conference more than `distribution_count`
counts. A row first polled after the flip carries none of it.

## Selection — deterministic rank-and-cap, sticky per conference

Selection ranks the scored set and caps it to `N` — and, where the active
scorer selects arrivals (`selects_arrivals` — true of every caption-banded version), the same write pass runs
a second, cohort-less arm: every undistributed pending petition the keyed draw
or the carve-in predicate picks is latched with no rank and no capacity, and
its owed `evt-petition-arrival-disposition` event is minted in the same pass —
**both halves**, the corpus row and the ledger `event.yaml`, through the shared
mint seam (`outcome.persist_moment_events`), because a declared moment's two
halves are one write. Idempotently, and keyed on the pair: a crash between
latch and mint, or between the two halves, heals on the next pass while the
pick still reads as an arrival (undistributed, baseline open), since the
mint is state-driven off what is missing and never off the draw recomputed. The
arrival arm rides beside `N`, never inside it, and the freshness guard on the
mint (`outcome.arrival_event_for`) refuses a case any distribution has already
reached — an arrival cell exists only where the forecast genuinely precedes
the docket's first move. Everything below describes the rank-and-cap arm.
**The enforcement mechanism is
the load-bearing decision here, because the obvious one is wrong.**

**Why below-cap is not a scope exclusion.** The shared reason evaluator
`out_of_scope_reason_full` is consumed by several seams, and one of them —
`cleanup.find_out_of_scope_predictions` — **deletes committed prediction
artifacts** (`shutil.rmtree`) for any case it flags. That deletion is correct for a Tier-0 hard
exclusion (a pre-1925 mandatory case should never carry a prediction). It is
**fatal** for below-cap selection: a petition legitimately predicted early, whose
salience later drifts below the cap as fresher petitions distribute, must **keep**
its committed forward forecast — deleting it would destroy exactly the
pre-registered prediction the whole thesis rests on and corrupt the leaderboard's
forward stratum. So below-cap selection **must not** route through
`out_of_scope_reason_full` / `predict_excluded` / cleanup.

**The mechanism: a separate, sticky latch.** A case-level corpus column
`salience_selected` (with `salience_score` and `salience_version` alongside),
written only by the deterministic selection pass — applied inside every live
cycle, with `reconcile-salience-selection` as its manual entry point,
structurally analogous to the scope reconcile — carries the decision:

1. **Cohort key = `distributed_for_conference`.** Capacity is a *per-conference*
   fundable slice, not a global one. This is what makes replay tractable: "why this
   case and not that one" is always answered within one conference's candidate pool
   at a fixed score version.
2. **Score** every Tier-0-eligible SCOTUS row in the cohort (`salience_score`,
   `salience_version`) — including an already-**decided** petition, so its
   historical row still carries a band. A decided petition never enters cohort
   selection, though: it has no open event left to predict, and latching it
   would muddy "`salience_selected` = tournament spend" with cases the gate
   never actually funds.
3. **Always-include carve-outs**, unconditionally selected **above** the `N`
   budget: CVSG petitions (`cvsg_date IS NOT NULL`) and anything at or above a
   documented **salience floor** — set at the grant-rate level of clearly
   cert-worthy cases, ≈ the relist-2 / CVSG band (~25%+ historical grant rate). A
   major case can never fall below the capacity line.
4. **Rank the remainder** by score and fill to `N`. The **interim reserve**
   is a quota of its own beside `N`: a live substantive application's slot
   takes no cohort's pick (see *The interim docket* below).
   **Additive-above-N**: carve-outs and sticky latches may push the realized
   count above `N`. This is the simplest policy and never destructive.
5. **Latch `salience_selected = 1`** for the union. The latch is **one-way
   (`0 → 1`, never `1 → 0`) for every pass**: once selected, a case stays
   selected for its lifetime unless the maintainer runs the one sanctioned
   reconcile below. The score recomputes every pass on fresh features, and
   ranking uses the fresh scores to *fill remaining capacity* — but the pass
   itself never de-commits.

This resolves the temporal dynamics of a live conference cleanly: a case selected
early and later out-ranked **stays selected** (its committed prediction is safe,
cleanup never touches it, no thrash); a high-salience petition appearing mid-cycle
is picked up on the next pass if capacity or a carve-out admits it. Because
the passes are additive-only and scores are versioned, the selected set at any
time is reconstructable from committed columns *and the record of any
maintainer reconcile below* — the pre-registration replay is unaffected either
way, since it deliberately re-derives selection rather than reading the latch.

The additive latch has one structural consequence a **capacity resize** exposes:
petitions latched under a larger cap stay latched under a smaller one — a
standing overhang the live pass can never shrink, spending cells the resized
envelope never budgeted. The sanctioned answer is `fedcourts
unlatch-overselected`, a deliberate, maintainer-run, dry-run-default reconcile
(never scheduled): it recomputes each **pending** cohort's selection from
scratch under the current config and clears the latch on pending petitions that
recomputation would not pick, touching neither decided rows (their latch is the
historical record of selection), interim applications, nor any committed
prediction — which also stays **graded**: the evaluate matrix reads the scope
filter without the salience skip, so a cleared case's prediction still scores
when its event resolves. It is the latch's one `1 → 0` writer, its result
carries the full cleared-id ledger (the write erases the corpus's own record
of the pre-resize sticky set, so the run output is that record — note the
pre-apply `corpus.db.ref` beside it), and running it is a recorded operational
decision, not part of the pass: run `dedupe-live-rows --apply` first (a merge
takes the latch stickily from either twin), and disclose the cleared set in
any write-up whose cohort it reshapes. Because the corpus is written only by
the writer lane, the `--apply` runs there rather than from a checkout: dispatch
**`run-repair` with `repair=unlatch-overselected`**, which runs the
`dedupe-live-rows` sweep and the scope reconcile ahead of the clear in the same
run — so the "dedupe first" prerequisite is satisfied by ordering, and the clear
is gated on both succeeding — then commits the pointer to `main` like every
other corpus write. The bench never shares a job with the walk, so the clear
(several minutes, with the ~1GB push) never competes with a walk loop for the
job's wall-clock cap. Read the count and the cleared-id set before the write:
either from a read-only checkout (`fedcourts unlatch-overselected`, the
default), or by dispatching the pass with `repair_mode=dry-run`, which prints
the same ledger to the run summary and clears nothing. That dispatch still runs
the clear's two prerequisites — the dedupe and the scope reconcile — as applies,
since the ledger has to be computed over the corpus the write would act on; both
are convergences a scheduled window makes anyway.

**Enforcement wiring** is small but real (it is not free):

- `predict-matrix`'s scope filter carries one skip branch — a hard-in-scope SCOTUS
  docket with `salience_selected == 0` is dropped from the tournament matrix with a
  distinct "not selected this salience round" note (read-time, non-destructive),
  except where **cohort completion** keeps it narrowed to its already-predicted
  events (below).
  The **evaluate** matrix reads the same filter *without* that branch: selection
  decides which cases earn new cells, never whether a committed prediction is
  scored, so a cleared or below-cap case's prediction still grades on resolution.
- The pull queue declines to enqueue unselected cases, with the same
  cohort-completion exception at the sweep seam.
- **Cleanup stays keyed to hard-scope only.** It never consults `salience_selected`;
  a below-cap-but-hard-in-scope case keeps its committed predictions and simply
  gets no *new* ones.
- **Fail-open**: a legacy row with `salience_selected` unset is treated as
  *selected*, so nothing already committed is ever stranded.

**Production wiring — the live cycle.** The write pass runs inside every
live-channel cycle (`live-poll`), after the polls have ingested the day's
distribution transitions and before the workflow pushes the corpus, so the
committed pointer carries the **post-pass** latch state: every sweep pick is
either selected at the pointer the predict matrix gate reads, or a
cohort-completion pick that gate keeps narrowed rather than admits whole, and a fail-open queue
entry (a never-scored petition queued at transition time) that the same
cycle's pass scores-and-defers is dropped by that read-time gate,
non-destructively. Ordering is the load-bearing detail: the queue-time
deferral check reads
the *pre-pass* latch, so transition routing alone would silently drop a petition
whose first transition and first selection land in the same cycle. The cycle
therefore ends with a **selection sweep**: every selected petition with an open
case-baseline (petition/appeal-kind) event still *owed* a prediction is
re-polled, provisioned, and queued — stalest
first, capped by `salience.sweep_cases_per_cycle` in `config/tracking.yaml`. Owed
is per `(predictor, event)` cell — mirroring the evaluate backlog deriver — so a
case where two of three engines landed and one quota-failed is still swept for
the missing engine, and the per-cell attempt cap `predict.max_attempts_per_cell`
keeps one cell that fails every attempt from re-queuing forever without
suppressing a sibling engine still owed the same event.

**Cohort completion** is the one salience-gate ground on which a *deferred* case
re-enters that sweep. (The sweep admits an unselected case on one other ground,
outside this gate's frame: a granted docket's open merits event, where the Court
has already made the selection this gate exists to make — see
[pipeline.md](pipeline.md).) A petition selected when its run fired can drift below the
capacity line before every engine landed, leaving an open event with a partial
predictor cohort and no path back: its distribution transition has already
passed, and the deferral check refuses it at queue time. So a case the ledger
holds any committed prediction for is admitted as a sweep candidate — admission
only, and deliberately the cheaper question — and on that ground the queue is narrowed to the events that pass **both**
bounds below. The `predict-matrix` scope backstop applies the same two bounds
to a deferred case's *listed* events, so a queued cell and a planned cell answer
to the same test — with one ground the backstop has and this seam does not,
because the lane it serves is the one that owns the rule: the pre-freeze
re-predict rule's licence travels on the backlog deriver's own case list
(`reopen_events`), which this sweep neither reads nor writes. The two seams are not identical at the edges, and both
divergences refuse rather than admit: the plan seam reads
`corpus.is_salience_deferred`, which treats an unscored row as fail-open
selected and so keeps it whole, where the sweep's own predicate counts it
unselected and narrows it; and a request listing *no* events is dropped outright
at the plan seam rather than narrowed, since an unlisted request asks for
defaults, which is a request for new cells. A deferred case with no prediction at all is never a candidate, and the
per-cell owed check and attempt cap apply unchanged — so a complete or
poison-pilled cohort is not swept either.

The **spend bound** is the first: only the case's already-predicted events are
queued. Finishing a cohort buys the missing engines on a case the project already
funded, while the case's *untouched* open events would be new cells on a case the
gate declined. "Missing" spans two readings at the engine grain: an engine with
no cell on the event, and — where its cells are de-counted (outside every
counting window, or in a revoked one) — an engine owed a re-forecast under the
process in force, which the predict backlog's pre-freeze re-predict rule
(*The predict/evaluate matrix* in [pipeline.md](pipeline.md)) derives. The
second reading is the one place the spend bound admits work the first would not:
an event whose whole cohort is de-counted is re-owed, so **a
salience-declined case is predicted again** where the rule reaches it. The
widening is bounded by the rule and by nothing else — an event no predictor has
forecast is not re-owed, so a declined case still earns no cells on its
untouched events, and the selection itself does not move. At the cell grain a
re-owed event does complete — an engine holding no cell on it is minted a first
one, which is the completeness the rule is justified by — and such a case still
sorts behind every case owed a never-predicted cell. It does change the
**predicted population's band mix**, since a declined case is a lower-band one by
construction; the composition of the cohort the current rule derives, and the
reading rules that follow from it, are registered in
[freeze-record.md](freeze-record.md)'s entry for 2026-09-15.

This half mirrors the evaluate backlog's reading of the same gate
(a prediction on a since-deferred case must still be graded): selection funds
forecasts, and it does not un-fund one already made. The mirror reaches the
funding question and stops there — grading scores a fixed artifact, while cohort
completion mints a new forecast at a new information set, which is what the
second bound answers.

The **comparability bound** is the second: an event qualifies only if its
existing cohort is one a claimable board will count once the event resolves and
is graded — at least one committed prediction on it in the **frozen process
scope** ([process-version.md](process-version.md)),
keyed per predictor on the latest run, the same rule the boards' scope gate
joins on. Without it the carve-out would defeat its own purpose.

Both bounds govern the **never-predicted** arm, and the exemption below belongs
to the **backlog** seam — this sweep does not apply the re-predict rule at all,
having no channel for its licence. There, the pre-freeze re-predict rule
is not narrowed by them, and that exemption turns on the comparability bound's
own reasoning rather than waiving it: what the bound refuses is a *partial*
completion, where the completing cell lands in the frozen partition beside
siblings that never will, and a wholly de-counted cohort is not that shape —
every engine is re-owed at once, so what the board gains is a complete frozen
cohort. An event the rule does **not** re-owe — its moment closed, its stage
already decided — is refused exactly as before. The completing
cell is stamped with a blessed digest at a post-freeze instant — so long as the
running process's digest is blessed, which a re-bless window briefly suspends —
and so lands inside the frozen partition; if every sibling on the event sits outside it —
an unstamped pre-freeze run, say — the board does not gain a completed cohort at
all. It gains an event on which one engine is scored and its rivals are
structurally excluded: the differential-coverage shape
[../metrics/README.md](../metrics/README.md) refuses to license a cross-engine
claim over, manufactured rather than inherited. An event no board counts is
better left uncounted than half-counted.

**What completing a cohort still costs in comparability.** Passing both bounds
does not make the completed cohort a like-for-like comparison; it makes it one
worth having. Three residues remain, and a number read off a completed cohort
carries all three.

- **Information asymmetry.** The completing cell is minted later than its
  siblings, the cert petition baseline is the one moment that is *not*
  cutoff-placed (it reads the latest snapshot), and the sweep re-polls the docket
  immediately before queueing. So the late engine forecasts from a strictly
  fresher docket — at unequal information, **in a direction the record does not
  establish**: fresher is not monotonically better, and nothing here measures the
  sign. The ordinary missing-engine retry has the same asymmetry, and it is not
  bounded either: the scheduled predict rounds bound the retry's *cadence*,
  never the age of the skew, and the per-cell attempt cap counts
  committed `attempt.json` facts, so a whole-engine gap that recorded none never
  reaches it at all. What separates the two is when they start. The ordinary
  retry begins within a day of the gap appearing; cohort completion is the path
  that reaches a gap already weeks old, which is where the skew is widest.
- **Band and base-rate divergence.** `PredictionContext` is derived from the
  provisioned snapshot payload and the salience band only ever strengthens, so a
  cell provisioned from a fresher payload can freeze a stronger band than its
  siblings. Its `brier_skill_score` is then scored against a different
  `segment_base_rate`, possibly under a different basis. Nothing prevents this:
  the base-rate section below enforces the *intra-cell* pairing (a basis that
  carries its version, a band that matches the cell), and the cross-cell rule —
  that a figure is only comparable within one basis — lives in
  [../metrics/README.md](../metrics/README.md). Two siblings on one event
  carrying different bands is exactly the case neither guard covers, which is
  why it is a residue rather than an error.
- **It is only identifiable where every cell carries `context`.** The honest key
  to "this is a completed cohort" is the spread of `context.snapshot_date` within
  the event's cohort; run-id spread is not the key, since ordinary cohorts
  already span run ids within hours. Cells written before the harness wrote a
  `context` block carry no such date, so for those the asymmetry is not
  recoverable from the artifact at all — which is a further reason the
  comparability bound refuses them.

The same sweep is the catch-up for petitions whose transitions all predate the
first applied pass, and the retry for a selected petition whose queued run left a
cell without a committed prediction; the `predict_queued_at` stamp the routing writes with every
queue entry debounces the sweep's re-queue to daily. The queue mints nothing: the
scheduled predict backlog mints the missing cell, and its stranded-run guard is
what keeps an open-but-unmerged run from being re-spent. Document provisioning follows the same gate: a deferred
petition's transition fetches nothing, and its documents are provisioned by the
sweep — when it is latched, or when cohort completion admits it.

**The relist requeue cooldown.** A **relist** — a distribution transition on a
petition already distributed before in its own right (an ancillary paper's
earlier distribution does not count), as opposed to its first distribution — inside
`salience.relist_requeue_cooldown_days` (default 1) of the case's last
prediction is treated as administrative churn rather than a
materially different posture, and is not requeued: the divert is surfaced on
`predict_skipped_relist_cooldown` for triage, never silently dropped, and it
re-stamps `predict_queued_at` (anchoring the next cooldown check and keeping
the same-cycle sweep from immediately re-queuing what was just suppressed). The
default suppresses only a same-day repeat — a petition re-tournamented hours
after its first prediction, the observed failure mode — while a relist the
next day or later queues normally. Only applies under the gated scope with a
salience config in force (capacity actually enforced); `0` disables it.

**Last prediction** is read over both minting lanes, because neither record
sees all of them. The pull/live lane stamps `predict_queued_at` when it queues
a case; the scheduled predict backlog writes no stamp at all — the corpus of
record is writable only from the writer jobs — and leaves its mark only as the
prediction it eventually commits. So the anchor is the **later** of that stamp
and the newest committed prediction run for the case
(`matrix.last_predicted_dates`, dated off the run id). On the stamp alone, a
backlog-minted case would leave the cooldown unarmed and its next relist would
read as a first queue days after the tokens were spent; on the ledger alone, a
case queued but not yet collected would.

## Replaying the gate

Because `sal-v1` scoring is a pure function of a row's features — and
selection a pure function of a cohort's — the frozen gate can be **replayed
over past Terms at reconstructed moments**: `fedcourts salience-replay`
projects each of a named Term's resolved, live-slice, paid modern-cert
petitions to the state its docket disclosed at a chosen cutoff
— petition **arrival**, the **first distribution**, or the **last
pre-resolution distribution** — and runs the same selection core the live pass
runs (`plan_cohorts`) over the projection, into `metrics/salience-replay.json`.
The replay reads no stored snapshots and projects no applications; the
interim reserve takes nothing from a cohort's fill, so the replayed cert
selection does not depend on it.

The projection layer (`fedcourtsai.pipeline.asof`) is the honesty mechanism:
time-invariant identity (docket number, fee class, originating court, sampling
weight) is copied from the row, the docket-acquired signals (relists, CVSG,
the conference cohort) are re-derived from a point-in-time payload via the
same parsers the predict cell's conditioning context uses, and every outcome
and latch field is nulled. A payload that discloses no proceedings projects as
**unobservable** — unknown posture, never banded, never selected — and the
reconstruction reuses the cert back-test's leakage machinery (redaction,
date-keyed truncation, the dated-snapshot preference, the fail-closed
disposition scan), so the two replays share one definition of a
point-in-time docket.

What the report shows, per (Term, policy, salience version): the would-have-been selection
split into carve-outs and rank fill, where capacity actually bit, the band and
provenance mix, and sample-weighted precision/recall of the selection against
the realized grant-family outcomes. The arrival cells quantify the gate's
structural degeneracy — the primary signals the score turns on are
docket-acquired (the circuit rides only as a bounded nudge that can never move
a band or clear the floor), so at arrival every observable projection reads
baseline and nothing is selected — and the
resolution cells bound what the carve-outs would have caught. The same
population frame and cutoffs are what a full predict/evaluate backtest over a
past Term inherits. What the numbers may and may not be read as:
`metrics/README.md`.

## Capacity `N` — the funding knob

`N` is the parameter that scales *how many events* are forecast, and the mechanism
the budget's "more funding = more cases" equation and the milestones' scaling
plan both hang on. It is one of two dials on inference cost — the registry
size `P` sets what one event costs, and takes over once `N` reaches full
paid-gate coverage ([budget.md](budget.md)). It is a **per-conference** config
value, and raising it **deepens the
salience-ranked slice rather than changing the ranking**. The **OT2026 default** is
sized to the **bootstrapping** budget — the flagship three-engine release, with the
active scorer's arrival cohort included, fits inside that scenario's $36K/yr
model-spend envelope at its basis of about $16 per fully predicted event
([budget.md](budget.md)) — **4 per regular conference and 8
for the long conference** (double, because that one cohort clears the summer
backlog at once). The caps are sized to **bind**. The gate replay's figures
below (`metrics/salience-replay.json`, sal-v1, OT2022–24) were measured at
three times those caps, **12 and 24**, and none has been re-measured at 4 and 8.
A smaller rank fill selects a subset of a larger one's picks in each replayed
cohort and leaves the carve-outs as they are, so at 4 and 8 the selected
count, the rank fill, the selected grants and the recall are at most the
figures below, the carve-out count is the same, the number of cohorts the cap
binds is at least the figure below, and the grant rate among the selected is
not bounded either way. At the `distribution-1` cutoff each Term's observable rows average ~36–39
to a first-distribution cohort (the long conference's cohort included) against
a cap of 12, and the cap binds **29 of each Term's 34–36 reconstructable
first-distribution cohorts**; that early every observable row still reads
baseline, so no carve-out fires and the selection is 380–387 petitions a Term
carrying 0.37–0.50 of its grant-family outcomes. At the `resolution` cutoff, the latest and most
favourable moment, the measured yield is **501–529 selected petitions a
Term** — rank fill 398–413 plus floor/CVSG carve-outs of 103–122, riding
above `N` uncapped — carrying **0.76–0.80 of the Term's
replay-reconstructable grant-family outcomes** (grant denominators 92/109/96
for OT2022/23/24, GVRs and summary reversals included), with the carve-outs
supplying most of the grant coverage. Of each Term's rows, 10–11 are blind —
no reconstructable selection moment, so no gate could select a grant sitting
on one. The report does not count the grants on those rows, so recall of the
*selectable* outcomes is at least the figure above and is not stated more
closely, and what a larger or a smaller `N` would select is not measured by
the committed replay, which states one pair of caps only. A per-conference cap
matches the Court's cadence and scopes replay to one conference's candidate pool;
the long conference carries a larger `N` so a flat cap does not under-serve it. At
the top of the same dial, `N` = "every eligible event" makes salience purely the
public ranking rather than a spend control. `budget.md` works the `N → funding`
math; this doc owns the default and the knob's semantics.

## The big-case score (a pre-registered stakes opinion)

A field on `prediction.json` — `big_case_score` (0–1, or an explicit `null`),
with a one-line `big_case_rationale` beside it wherever the score is null —
capturing the predictor's view of the case's **stakes / importance /
newsworthiness, decoupled from grant likelihood**. Define it as
*significance if decided*: a case can be denied yet high-stakes and closely
watched, or granted yet narrow and technical, so the score carries information
beyond `probability` rather than shadowing it.

The predict prompt contracts an **answer**, not necessarily a score: the number,
or an explicit `null` whose rationale says why the cell could not place the
stakes. The separation that buys is carried by the **rationale**, not by the
null — `stamp-cell` rewrites the record through the model, so an omitted score
and a declared null land as the same bytes, and every figure here skips a null
either way. What the contract changes is coverage of the number branch, and it
makes a no-view legible where it was previously indistinguishable from a cell
that never took the question up. The schema keeps the field nullable and
optional so records written before the contract still validate, which leaves
the separation the prompt's to hold rather than validation's — and the
harness's to **report**: `stamp-cell` warns per cell when a prediction lands
with no score, saying whether the null carried its rationale, and `collect`
censuses the run's coverage per predictor onto the run PR and the Actions
summary ([pipeline.md](pipeline.md)). Neither fails a cell. A missing score
imputes nothing; it takes that `(predictor, case)` point out of the predictor's
own rank-agreement, so what the census is really reporting is *whose* scored set
is shrinking.

It is **judged by an evaluator, not against a ground truth**. At evaluation the
evaluator forms its **own** read of how big the case is, and the grade is the
*agreement* between the predictor's pre-registered score and the evaluator's
read:

- The evaluator grades the prediction as written and the blinded view does not
  mask the score (`fedcourtsai.blinding.mask_prediction`), so the number is in
  front of it. The prompt says so, and asks it to form its read from the case
  itself and not to anchor on the predictors' numbers; nothing enforces that. Any
  anchoring makes the agreement partly circular, so a stakes agreement is read
  as an upper bound (the `big_case` reading rule in
  [metrics/README.md](../metrics/README.md)).
- Under cross-evaluation this yields a **panel** of reads per case; aggregate
  against the panel to damp single-judge noise.
- The evaluator is a **judge, not a forecaster**: it may use post-decision context
  available at evaluation time (the outcome, the immediate reaction). This is the
  mirror of the leakage rule — press coverage is the classic post-hoc salience
  proxy, forbidden as a *predictor* input but fair as *evaluator* context.

Both scores are 0–1 absolute, but the meaningful signal is **ordering across the
cohort** ("big relative to this term's docket"), so leaderboard aggregation uses
**rank-agreement** across the evaluated set, not only per-case absolute deltas.

## Base rates & baselines for the predicted segment

Salience gating makes the predicted population a **biased subsample** — high-relist
and CVSG petitions dominate the selected slice and grant far above the ~1–3%
whole-docket cert rate. So the docket-wide base rate is the wrong anchor for both
consumers that need one: the **prediction agent** (its prior) and the **evaluator**
(the naive baseline a real forecast must beat). Both need a base rate conditioned
on **the segment we predict on**.

**The leakage constraint is the crux.** The statpack is a pure function of the
whole committed corpus — it has no clock. Leakage-safety comes solely from the
**per-Term self-selection surface**: a replay/back-test cell restricts itself to
Term rows strictly preceding its anchoring clock, and that clock is
`record/context.json`'s `decided_before` — the cell's own **docket-number**
Term, which is what `DECIDED_BEFORE` carries. It has to be the docket Term,
because that is what these rows are keyed on: a cell's own Term row already
contains its disposition, so a Term derived from the cell's cutoff date — which
for a petition held over past its Term falls in a *later* Term — would hand the
cell its own row. Nothing derives one. Retrieval is masked on the same Term,
narrowed by the cutoff day the dated cells carry in `REPLAY_CUTOFF`, which
`fedcourts query` reads for itself and which can only remove priors the Term
admitted. Today that per-Term
surface carries only *overall + per-fee-class* grant rates; the relist/CVSG cuts
are **pack-wide marginals blended across all Terms** and would leak the current
term's outcomes if a replay cell read them. Therefore the segment base rate **must
live in the per-Term surface**, keyed by a deterministic salience-score band, so it
inherits the per-Term self-selection contract. A pack-wide segment section may also
be published for the current-term human board, but only the per-Term cut is
replay-safe.

The base rate then flows to both consumers on the same footing as the grant/deny
prediction's timing contract:

- **Predictor** — reads the committed statpack (no per-case provisioning) and
  anchors on the selected-segment per-Term rate, adjusting from the case's own
  relist/CVSG/circuit/fee-class detail.
- **Evaluator** — scores a **Brier skill score / lift vs the segment base rate**,
  so a prediction that merely parrots the base rate earns ~zero skill and a genuine
  edge shows as positive lift. The leaderboard carries the aggregated
  skill-vs-baseline column, **per stratum** — so a forward cell's skill lands
  there, aggregated as a population ratio of summed Briers rather than a mean of
  per-cell ratios. Beside it the board publishes a second, deliberately **ex-post**
  column: the same band scored against the rate the case's *own* Term realized,
  leave-one-out, which nets out level-knowledge and leaves discrimination. It is
  a board-only figure — no cell records it, no predictor could have known it,
  and it never ranks — with its claim contract in
  [metrics/README.md](../metrics/README.md). The ops report carries the selected segment's size and its base grant
  rate, and compares predictions to that baseline **for the replay stratum
  only**: its calibration block filters to retrospective cells before averaging,
  so no volume of forward grading ever fills that line. Replay cells come from
  the cert back-test, not the evaluate channel.

**The lookback window is a stated choice, not a default.** The band rate is pooled
over prior Terms — but *how many* prior Terms is a real parameter, and it moves the
anchor. Per-Term high-band grant rates over the Terms carrying a resolved
high-band row (OT2017–OT2025), on the **`sal-v4`** segments the committed pack
is rendered against, run
**25.5%–42.7%**, a ~1.67× spread. The pack's `sal-v1`/`sal-v2` alternative
segments give materially different high pools, while its `sal-v3` block is
`sal-v4`'s pool wearing `sal-v3`'s name — the pack bands every registered
version off the single stored `distribution_count` column, so an alternative
block cannot exhibit a parse effect. Read the version before the number,
know the block does not record its parse, and read every figure here against
the pack's own vintage. Nothing
reachable sits above `high`, so that is its **risk-set** range as well as its
terminal one; elevated runs 13.5%–20.5% on the risk-set rate a
forecast is scored against (6.9%–13.1% on the terminal rate the same table shows
in the lead column — see below). Those risk-set figures are what the
reachable-ladder pooling produces. Anchored at an OT2026
petition, the high band reads roughly **35.5% (n=966)** pooling every prior Term,
**36.2% (n=531)** over the last five, and **≈43%** over the last one — a Term
still resolving (68 of OT2025's 84 high-band petitions resolved), so the
shortest window's anchor is censored as well as thin — recompute from the
statpack's per-Term band table rather than quoting these. That is a
~7-point spread in the number a forecast's Brier skill is scored against, and in
the prior a cell is told to start from, turning on a parameter — and the
per-Term range above is wider still, so the parameter is stated rather than
left to a default.

**Two rates per band, and which one is scored depends on how the band was
obtained.** A band only ever strengthens — the distribution count is max-latched
and a CVSG date, once set, stays set — so a band re-derived at evaluation is the
band a petition *ended* at, while the band frozen on the prediction is the one
the cell faced. The statpack publishes both rates against each band: the terminal
one over petitions that ended there, and the **risk-set** one over every petition
that ever reached it. A cell carrying a frozen band **under a resolvable
salience version** is scored against the risk-set rate, because that is the
population it belonged to; a cell that froze no band at all
falls back to the terminal band and the terminal rate, which at least agree with
each other. The version is the operative key rather than the band, because a
band name means something only under the version that assigned it — a frozen
band whose version is absent or unmatched yields **no** baseline, never a
terminal relabel (see the version pin below). Reading either rate against the other kind of band is the error the
pairing exists to prevent — the risk-set rate against a terminal band overstates
the baseline for exactly the petitions whose band moved, and the terminal rate
against a frozen band understates it several-fold in the weak bands.

**A risk set walks the petition's reachable ladder, not the band order.** The
caption-banded versions read two features of different kinds: `federal` and
`state` come off the caption, which is fixed at filing, while the relist/CVSG
tier only ever rises. So the class *partitions* the band vocabulary rather than
sitting inside it, and each class walks its own ladder — `federal` alone;
`state` → `high`; `baseline` → `elevated` → `high`. A federal petition is
therefore in no weaker band's risk set (it was `federal` on day one and no
trajectory could have taken it elsewhere), a state one is in none of `federal`'s,
`elevated`'s or `baseline`'s, and a private one is in neither caption band's. Each class's
weakest reachable band carries that whole class, so the three floors — `federal`,
`state`, `baseline` — partition the scored segment instead of nesting into one
another, and a band with nothing reachable above it has its two rates coinciding
exactly: `federal`, and `high`, which is the ceiling of both the state and the
private ladder. Pooling the band order's prefix instead would price a private
petitioner's forecast against a population containing every federal petition —
the class with the highest grant rate on the docket. The ladder is registered
with the band rule it belongs to (`SalienceScorer.reachable`, read through
`reachable_bands`), so a version that bands on one monotone score alone — `sal-v1`
— keeps the whole vocabulary reachable and its risk sets stay the plain
cumulative prefix.

**The pool is version-pinned, and a lagging statpack yields no baseline rather
than a blended one.** A band name is meaningful only under the salience version
that assigned it — a `sal-v2 high` and a `sal-v1 high` are
different populations that happen to share a label. So every band-rate entry
point pins the version — the two scored baselines
(`fedcourtsai.pipeline.evaluate.segment_base_rate` and
`fedcourtsai.pipeline.base_rates.prediction_base_rate`, through the pooler they
share), and the board's ex-post
`realized_band_rate`, which pins identically on its single Term. They read
**only** the statpack
Terms whose `salience_version` matches the version that produced the band
(the frozen `PredictionContext.salience_version` on the risk-set path; the
live scorer's version on the terminal path), and when no Term matches, the
baseline is `None` — the same contracted no-baseline answer as a case with no
prior-Term data. On a statpack that lags the band's version both paths are
version-starved, so `brier_skill_score` is omitted rather than computed
against a number no version ever defined; and in the mirror case — a pack
already re-rendered under a newer version while an old frozen-band cell is
scored — the risk-set path yields `None` and **that is the whole answer**. The
cell records no `segment_base_rate` and no skill (and, under `proc-v8` and
earlier labels, flags the mismatch). It
does **not** fall back to the terminal band: `terminal` is the basis for a
prediction that froze no band at all, and relabelling a frozen band's cell as
terminal would pair a risk-set population with a terminal rate — the several-fold
mispairing the two bases exist to keep apart — while stamping the *live*
scorer's version onto a cell banded under an older one. Under `proc-v8`
and earlier labels the evaluator prompt carried the agent-side half of the same
rule, in the same terms: the rendered band table's heading names its salience
version, and where that did not match the prediction's frozen
`context.salience_version` — or the prediction froze a band with no version
beside it — the agent omitted the baseline and flagged it rather than pooling
from a table another version rendered. From `proc-v9` the stamp's
version-pinned pool replaces that rule on a frozen band: the judge records no
cert anchor there, no flag is raised, and the cleared fields are the record. The
harness holds the same line from the other side, and it is worth being
exact about which parts: a recorded `risk_set` basis whose version resolves to
**nothing** fails the cell at the stamp, so a versionless frozen band cannot
pass as a scored cell — and a recorded `terminal` basis while the prediction
froze a band **at all** fails the same way, so the relabel is machine-refused
rather than merely forbidden, whether or not the band's version resolves.
`validate`'s `base_rate_basis_carries_version` holds both refusals over the
merged ledger, so neither shape rides a green cell into `main`. A version that
resolves but does not *match* the pack's rendered one passes both — there the
omission is prompt discipline rather than an enforced rule, and the
discipline is what this paragraph registers. From `proc-v9` on it is enforced
for a cert grading whose prediction froze a band: the stamp pools that band
through the version-pinned risk-set pooler itself, and a version no prior Term
carries pools nothing, so rate, basis, version and skill are cleared together. The
operational consequence is deliberate: after a salience version ships, forward
cells scored under it have no skill baseline until the statpack re-renders
under the same version, and that gap is visible instead of silently papered
over. From `proc-v15` the anchor is pooled when a cert cell is placed
(`context.cert_anchor`) and the grading copies it, so the gap is fixed at
placement: a cell placed before the re-render keeps its empty pool through a
grading stamped after it, rather than taking a baseline from a pack that did
not exist when it forecast.

The tension is bias against variance, and it has no free answer. Per-Term
high-band samples are small (68–140 weighted-resolved petitions), so a short
window is noisy: two Terms gives n=184. Pooling every prior Term buys n=966 and a
stable estimate, but assumes the Court's grant behaviour is stationary across the
whole range — and the spread above cannot adjudicate that either way: at 68–140
petitions a Term the widest per-Term deviation is about 2.2 standard errors over
nine looks, which is what a constant rate produces as often as a drifting one.
The window is therefore stated rather than defaulted, and no skill claim rests
on which of the two is true. Two second-order effects push the same way. The bands are frozen per version, and each per-Term entry
carries its own `salience_version` — the field the version pin above reads, so
cross-version pooling is impossible at any window length and the window carries
no versioning duty. And the pooling weights are
`weighted_resolved`, not `resolved` — identical on every segment of the current
pack, whose walked Terms are denial-complete censuses, but they diverge wherever
a Term's walk was sampled, so a long window compounds Terms whose walk coverage
differs.

So the window is **config, not a constant**: `salience.base_rate_lookback_terms`
in `config/tracking.yaml`, where `0` would mean every prior Term. It is set to
**10**, matching `statpack.markdown_terms`, so the scored baseline and the band
table the agents anchor on share one window by construction and cannot silently
diverge as walked Terms accumulate; with ten Terms in the pack the bound excludes
nothing, so every published skill number is what the unbounded pool produced.
The choice is on the record and a change to it is
a reviewable diff rather than an invisible shift in every published
skill number. It is counted in Term *years*, not statpack rows: a Term absent from
the pack, or present only as a zero-row cursor entry, shortens the sample rather
than pulling an older Term in to refill the slot, so the window cannot move as the
walker's coverage changes.

**The scored baseline and the anchor an agent reads share the window by
configuration, not by mechanism.** The
baseline is computed in code
(`fedcourtsai.pipeline.evaluate.segment_base_rate`) and honours
`salience.base_rate_lookback_terms`. No agent runs that code: every agent that
needs a prior — the forward predictor and evaluator, and the cert back-test's
replayed predictors, which run the same prompt — reads the band table in
`metrics/statpack.md`, so its window is whatever that table renders, capped by
`statpack.markdown_terms` (default 10). The bound is conventional, not a capability
limit: `statpack.json` sits in the same checkout and carries every Term, and the
prompts are what direct anchoring at the table.

With OT2017–OT2026 in the pack — nine walked Terms plus the open one the live
channel fills — it holds ten Terms, nothing is
truncated, and the two windows **coincide** — and because both knobs read `10`,
they keep coinciding when the pack passes ten Terms, instead of parting inside a
single back-test run where a replayed agent would be scored against a Term it
was never shown. Both knobs are stated so the pair is moved — or deliberately
split — as one decision rather than two accidents. Both per-Term captions in
`statpack.md` state the rendered window, so a truncation is visible to the agent
reading the table rather than silent.

The ops report's segment rate is a **third, different number**: pack-wide,
blended across every Term and unmasked by any clock (`fedcourtsai.ops`). It is an
operational statistic for human reading, never the scored baseline, so neither
knob applies to it.

### Scope: SCOTUS cert only, deliberately

The segment baseline is **not** generalised to other courts, and that is a
decision rather than an omission. Circuit rows are ingested for retrieval context
and never predicted; when they enter prediction scope they will need a skill
baseline, and this one does not translate. Three of its four load-bearing parts
are SCOTUS-cert-shaped by construction:

- **The Term is the leakage control**, not a label. Pooling Terms strictly before
  the case's own is what makes the anchor replay-safe, and `segment_base_rate`
  returns `None` without one. A circuit docket has no Term, so an equivalent
  guard has to be built from something else — a rolling window on the decision
  date is the nearest candidate, and a calendar year is not a natural unit of
  appellate practice the way a Term is for the Court.
- **The trajectory bands do not generalise at all.** Relist count, CVSG presence
  and originating circuit have no circuit analogues — there is no relist, no
  CVSG, no court below in the same sense, and no IFP serial convention to read
  the Tier-0 fee-class exclusion from. A circuit band function is a new scorer over
  different features, not a re-parameterisation.
- **The outcome is a different act.** `granted` means cert was granted on a
  SCOTUS row and a motion was granted on a circuit one. A circuit baseline has to
  choose which binary it estimates before it can estimate a rate, and the useful
  one is probably affirm/reverse — which no column carries cleanly today.

What *does* generalise is the **per-court always-deny floor**, which
`metrics/backtest.json` already reports per court. That is the reason the cut is
per-court rather than SCOTUS-only: a circuit predictor gets an interpretable
floor the day it runs, with no new machinery.

So the near-term position is that circuits are covered by the floor and by
nothing else. Publishing a cross-court "segment base rate" would produce a number
that looks comparable between courts and is not, which is worse than reporting
none — the same reasoning the generic back-test applies in declining a segment
baseline of its own.

## GVR as a first-class label

A grant/vacate/remand — and especially a Munsingwear vacatur, where the Court
grants and vacates because a case became moot — conflates *cert-worthiness* with
*vacatur practice*: the disposition tracks the Court's housekeeping wording, not
whether the question was worth deciding. The prediction vocabulary makes GVR a
**first-class predictable label** so an agent can forecast a GVR specifically
rather than folding it into an undifferentiated "granted."

- The realized-outcome vocabulary gains a **`gvr`** disposition. The Munsingwear
  *mootness* sub-type stays encoded by the existing `Outcome.disposition_basis`
  (`gvr` + `mootness` = a Munsingwear vacatur, segmented into the procedural
  leaderboard stratum; `gvr` + `standard` = a merits GVR). There is no separate
  `vacated-moot` label — the basis attribute already carries that distinction.
- **A GVR still counts as a grant on the binary axis** (`gvr` joins the granted set
  for `actual_granted`), so `probability` (P(granted)) and the Brier score remain
  **fully comparable across all history** — the binary axis is the comparability
  anchor; only the disposition-label axis gains the new value.
- **Migration is a forward-convention change, not a retroactive relabel.** New
  resolutions label a GVR `gvr`; outcomes recorded before the label keep `granted`,
  because retroactively flipping a decided outcome would penalize a past
  `granted` prediction for using the *then-current* vocabulary. `correct` is no
  defence there: it is stamped from the outcome, so a re-stamp after a relabel
  would recompute it — what protects the past cell is that the relabel does not
  happen, not that its bit could not move. The one exception a one-time
  deterministic backfill *can* fix
  from committed data alone is the **identifiable Munsingwear vacatur** (`granted`
  + `mootness` basis → `gvr`), which is already in the non-ranked procedural
  stratum and unranked whatever its bit says, so no published metric moves —
  and nothing re-stamps it in any case. A plain-`granted` **merits** GVR in history is an
  accepted residual — indistinguishable post-hoc without re-resolving the source
  docket text (the `outcome.json` does not carry it), and immaterial on the binary
  axis.
- **A mislabel is not a vocabulary artifact, and the separation between them is
  drawn in code — by a date where nothing better exists, and by the docket's own
  order text where it does.** The residual above is what the convention
  protects: a cert
  label normalized from the upstream record's own fields, which never passed
  through the disposition parser at all, so `granted` there is a faithful record
  of what the older vocabulary could say. It does not cover a resolution the
  parser itself recorded by reading the docket's order text and got wrong. Three
  shapes do that. The **prose GVR** names the lower court between the grant and
  the vacatur, and fell to the cert-before-judgment grant row until
  `cert_signals._gvr_tail_sentence` closed the gap. The **ancillary-order grant**
  is read off text that decides nothing about the petition, in any of the three
  shapes `cert_signals._is_non_order_sentence` refuses: an order *about* the
  petition rather than one on it — an extension of time to respond, a delayed
  distribution, an unsealing — a conditional on the petition's fate (a stay
  order's "In the event the petition ... is granted"), or a docketing recital, whose disposition word is
  quoted or conditional inside a sentence ending "filed". The **refused exit**
  is its mirror on a recorded `denied` or `dismissed`: the exit was read off
  text that names the petition's fate without deciding it — the termination
  conditional a stay order pending certiorari ends with ("Should the petition
  ... be denied, this stay shall terminate automatically"), which
  `cert_signals._is_non_order_sentence` refuses, or a Rule 46 dismissal scoped
  "only as to" one petitioner, which the partial-scope veto refuses on the exit
  rows — while the docket went on to its grant. All three disagree with their own
  order text rather than with a superseded convention, and one order can sit
  behind more than one label, so leaving them makes the ledger contradict itself
  about a single day's work. `converge-disposition-labels` converges them,
  re-resolving the stored docket text and rewriting only what the parser
  confirms.

  The separation is enforced in its predicate, not left to which snapshots
  happen to be stored, and each shape meets it on its own terms. For the prose
  GVR the boundary is the date: outcomes resolved before
  `disposition_convergence.PARSED_ORDER_TEXT_SINCE` are reported and never
  rewritten, so widening snapshot coverage cannot reach the protected residual.
  The ancillary-order grant carries its own proof of provenance instead — an
  entry *dated the recorded resolution* carries a grant-shaped sentence today's
  parser refuses (`cert_signals.refused_grant_sentence`), and nothing anywhere
  on the docket parses as a grant any more, so an order sat there and the label
  was read out of a sentence the parser will not stand behind — which is a
  parse gap with a date on it rather than a vocabulary flip, and is correctable
  however old it is. Requiring that refused sentence, rather than merely an
  entry on the day, is what keeps the warrant honest: a real grant whose order
  text the payload does not carry would otherwise be withdrawn on any unrelated
  entry sharing its date. The warrant fails two ways, each reported as the one
  it was: the docket still parses a grant somewhere, or the label's provenance
  cannot be established at all — no entry on the recorded date, or entries with
  nothing a grant could have been read from. The refused exit carries the same
  kind of proof, scoped to its own day: an entry dated the recorded resolution
  carries an exit-shaped sentence the parser refuses
  (`cert_signals.refused_exit_sentence`), nothing that day still parses as an
  exit, and the confirming entry is a grant. A refused exit whose docket ends in
  a different exit (a partial dismissal followed by the real denial) moves no
  binary and is reported rather than relabeled. Each warrant is its
  arm's whole licence, so a fuller snapshot store buys text to judge and never a
  way past it. The penalization worry does not reach any of the three
  classes — their labels were the parser's reading of an order, not the best word
  an earlier vocabulary offered — and any candidate already carrying committed
  predict *or* evaluate output is held back by default, since an evaluation's
  `correct` bit was stamped from the label being corrected; `--include-scored`
  opts in and reports the re-grade the relabel creates.
- **Routing.** "Is this a likely GVR / mootness-prone case" is a genuine routing
  signal, but deterministic **pre-decision** detection does not exist today (a
  strategically-mooted case reveals itself only through docket text that no
  extractor parses). So the near-term fold-in is the **model-produced** call — the
  predictor forecasts `gvr` when it reads the posture that way, and the big-case
  score captures the stakes — with deterministic mootness-proneness deferred to a
  possible later scorer version.

## The interim docket (predicted, quota'd; its estimator registered and wired)

The cert program above selects petitions. The interim docket — stays,
injunctions, vacaturs pending certiorari — needs its own, because no
trajectory feature exists there: an application is not distributed for
conference, and a CVSG is a cert-stage act. (The caption class *does* exist
on an application, but every band's base rate is a cert-petition population,
so banding an application on caption alone would be the same mismatch.)
Reusing the band would be the
conditioning mismatch this document spends its length warning about.

**Most of the docket is not the thing predicted.** Over the 2,128 parsed
application dockets — every walked Term pooled, though 23 of the 26
contribute none and OT2025 alone is 69% of the total — **79.5%** are requests
to extend the time to file: granted
by a single Justice as a matter of course, with nothing about the case moving
the answer. **16.5%** are substantive and **4.0%** carry an ask the parser
cannot read. The cohort accumulates with every walk, so recompute these from
the statpack's `interim` section rather than quoting them. Admitting the whole docket would hand a
predictor a base rate it beats by answering "granted" every time — the IFP
problem in a sharper form. `interim_signals.is_predictable_application` keeps only
the substantive ones, and excludes an unreadable ask with them: that is a parser
gap, and shrinking coverage visibly is better than admitting a matter of unknown
character into a scored population.

**The escalation ladder is the salience structure.** Three signals are readable
from the proceedings before an application resolves:

| signal | what it is |
| --- | --- |
| the Court **requests** a response | an affirmative act of attention — the interim analogue of a CVSG, and *not* the same event as a response arriving uninvited |
| the application is **referred to the Court** | the full bench takes it, rather than a Circuit Justice acting alone — which is also what selects the aggregation rule |
| **amicus briefs** filed | a proxy for stakes, counted rather than flagged — one per accepted-form docket *entry*, plus each distinct lead filer whose brief is docketed as submitted and not yet accepted, so it is an approximation in both directions: an entry naming several filers counts once, and a few matched entries recite the phrase without being briefs |

The three sampled substantive applications separate on exactly that ladder — a
two-entry summary denial with no signals, a referred denial with a response
filed, and a granted application that drew a requested response, an amicus brief
and oral argument. That is a suggestive shape and **not a base rate**: three
observations cannot support a rate, and none is published or scored against.

**The two traps transfer unchanged.** All three signals are monotone over an
application's life — the Court does not un-request a response, un-refer an
application, or un-file a brief. So the band derived at resolution is the band the
application *ended* at rather than the one a cell faced, and a rate conditioned on
the ending band understates what a live application faces. Those are the same two
defects the cert program corrected, and the answers carry over: freeze the band as
at prediction, and pool the rate over a risk set.

**Predict scope is the substantive slice, funded by a bounded reserve beside
`N`.** Only a substantive application
(`interim_signals.is_predictable_application`) is ever predicted — the scope
rules keep extensions and unreadable asks excluded, and the next run of the
two-directional reconcile releases an application's latch once a poll has
latched its substantive reading. Selection is a **quota, not a ranking**: the trajectory
features do not exist here, so each selection pass fills up to
`salience.interim_reserve_slots` (5) with pending substantive applications in
**escalation-ladder order** — requested response first, then the amicus
count, `case_id` for determinism. A slot is an application **number's**, the
unit the interim base rate counts: a number the corpus stores under two case
ids holds at most one slot. Latched under any of its rows, it holds one (none
once released, below) and its other rows do not contend; unlatched, it contends through the row
`corpus.duplicate_application_case_ids` keeps, and the rows that call skips
are scored but never picked. Moment minting and the predict queue do not read
the skip set, so a number already latched under two rows stays funded twice.
The referral signal sits on the ladder as
an observation but not in the pick order: a referral usually arrives *as* the
disposition entry itself, so it carries no forecast horizon — a slot it
earned would fund a prediction of an already written order. The pick order is
a deterministic *pick sequence*, not a scored rate: choosing by the ladder
asserts no grant probability. Its rungs are the max-latched columns, so they are
as fresh as each row's last poll: two applications alike on the docket can order
by which the rotation reached more recently, and any change in how the
proceedings text is read reaches the pending cohort one poll at a time rather
than all at once. A selected application occupies its slot until
it resolves (the sticky latch never de-selects), so the reserve bounds
*concurrent* live interim predictions. A slot frees on the machine-matched
resolution the accumulation rule below requires, or earlier, when the
occupant's newest stored snapshot already reads as an interim disposal
(`outcome.interim_disposal_signal`, the high-recall scan the forward queue's
decided-guard reads). The resolver's vocabulary is exact-match, so an
application decided in language it misses stays unresolved; its outcome is
legible in the snapshot, no forward cell will be minted for it, and it keeps
its latch but not its slot. An application whose stored docket shows no
disposal at all — an upstream docket that never updated, or a disposition the
corpus has not yet pulled — holds its slot until a pull records one or until
it **ages out**: an occupant filed more than
`salience.interim_reserve_age_out_days` (180) days before the selection
pass's own date keeps its latch but not its slot, and a pending application
past that horizon does not contend for one, so a freed slot never goes to an
application the next pass would free again. A row with no filing date never
ages out. The horizon sits far in the tail of how long the Court takes:
across 1,097 decided substantive applications (production corpus, newest
pull 2026-10-29), filing to decision runs a
median of 5 days, a 95th percentile of 69 and a 99th of 167, and 11 (1%)
took longer than 180. Those figures count decided applications only, so they
are right-censored — an application still pending is in none of them — and
the true tail is understated. That 1%, a lower bound, is the cost the horizon
accepts — an
application still pending at 180 days loses its funding before it resolves,
so the funded interim slice under-represents the slowest applications. The
age is measured to the pass's own date, never the wall clock inside the
planner; the gate replay passes no date and projects no applications, so it
ages nothing out.
`reconcile-salience-selection` lists every occupant with its filing date, its
age at the pass's date, the snapshot read and why a released one was
released, so a slot held for months, and one freed by age, is visible. The
reserve is a quota of its own **beside `N`**: a slot in use lowers no
cohort's rank-fill limit, so an application never costs a cert pick and the
gate replay, which runs with no reserve occupancy, replays the cert fill the
live pass makes. An application queued in the fail-open window before its
first scoring pass rides outside the quota for that cycle. The predict trigger is the
interim analogue of the
distribution transition: an application has no conference calendar, so any
observed docket change on a still-unresolved substantive application in scope
queues its motion/interim baseline forward, debounced to daily by the shared
`predict_queued_at` stamp; the selection sweep addresses reserve-selected
applications too, since a selection can postdate the application's last
docket change. A machine-matched resolution then records the interim
`outcome.json` on the same baseline — the interim disposition vocabulary,
dated by the disposing entry, carrying the interim escalation block
(`interim_signals`) in place of the cert-only `signals` one.

**The cohort keeps accumulating, and both ends of a claim are now committed.**
The live
cycle re-polls unresolved applications up to a small per-cycle cap
(`live.max_applications_per_run`). Each poll persists the ask
(`application_kind` — arrival-time,
so safe to condition on) and the three ladder signals as latched corpus
columns, so an interim cohort can be assembled from the index: which
applications, which asks, how far each had escalated by resolution. The latched
signals are the *ending* band — the thing the two traps above forbid
conditioning a rate on directly — so the as-at-prediction values a valid rate
needs are re-derived from the provisioned snapshot and frozen onto the cell's
own `PredictionContext`, while the ending values are frozen onto the
`outcome.json` as `interim_signals`. That pair is what makes an interim
increment claim resolvable at all
([outcome-decomposition.md](outcome-decomposition.md), *The declared interim
set*). One caveat bounds the accumulation itself: an
application counts as resolved only when the interim disposition vocabulary
matches its disposing entry, so the resolved set is selected for
machine-matchable resolution text (an unmatched resolution stays in the
rotation as a visibly long-unresolved residue rather than silently counting).
The cohort is published — the statpack's interim section carries the counts by
ask, the substantive slice's resolved/granted counts and raw grant rate, and
the escalation-signal counts, pack-level and per application-Term (the amicus
column there counts applications carrying **at least one** brief, not briefs —
the count itself stays on the corpus row) — and its
**per-Term entries are what the scored baseline pools**. The unit is the
application number, not the corpus row: a number the corpus stores under two
or more case ids counts once, at its lowest-docket-id row among those the live
channel observed (parsed or live-polled), or among all of them where none was
— the identity join's lowest-id rule (`corpus.scotus_case_id_by_docket_number`)
with a stub never preferred over an observed row. The skip set is
`corpus.duplicate_application_case_ids`, and the section tallies the rows it
leaves out as `duplicate_rows`, so a twice-stored grant is one grant in the
pool:
`segment_base_rate` takes an application arm keyed on the `YYAnnn` Term
(`base_rates.interim_base_rate`), which is the estimator registered below. The
pack-level rate beside it stays descriptive and is never the baseline, because
it contains the case's own Term. The leaderboard still segments an interim cell
into its unranked `interim` stage block rather than the cert board: the two
stages resolve on different standards over different populations, and a shared
ranking would compare them. The predict and evaluate prompts carry the
agent-side half of the claim set, and it moved on its
own re-bless (`docs/process-version.md`), because a prompt edit moves the
pre-registered process digest: from that re-bless forward an interim cell
answers all four `interim-v1` claims and anchors on this estimator by name. The
**baseline** never depended on that re-bless, because it is not the evaluator's
to record: `stamp-cell` writes an interim cell's `segment_base_rate` from the
estimator above — keyed on the application Term the scored prediction froze —
together with the `brier_score` it recomputes from the scored prediction and
the committed outcome and the `brier_skill_score` derived from those two,
overwriting whatever the cell carried — and clearing `base_rate_basis` with
them, so the null the
interim pool (no band product) requires is structural rather than a rule an
evaluator has to honour.
**Pre-registered claimability rule:** the stage stopped being descriptive-only
once the statpack's substantive **resolved count reached 25** — a condition on
the *stage*, long since satisfied, and not on any individual cell. Whether a
given cell gets a baseline is the separate per-pool floor registered below, and
that is the one that binds today. The estimator was pre-registered with the
stage rule, because the forking paths close now or never: the rate is
pooled over the **substantive resolved slice of application-Terms strictly
before the case's own** (the same leakage rule the cert band rate uses),
**unweighted raw counts** (the application stream has no denial sampling, so
every application number stands for itself), with withdrawn/dismissed counted as ungranted
and the machine-matched-resolution selection caveat traveling with the number
wherever it is quoted. Two collapses in the resolved labels are likewise
recorded here rather than discovered later: an unmatched resolution never
enters the denominator (the accumulation rule above), and a mixed partial
disposition — "granted in part and denied in part", a real shadow-docket
shape — reads **denial-first** through the interim vocabulary and lands as
`denied` / ungranted. That registered reading is what the corpus `disposition`
column stores and what every cell stamped before `proc-v17` is scored on, and
it is never relabeled.

**The finer reading, from `proc-v17`.** A finer reader
(`interim_signals.read_interim_disposition`) names a partial grant
`granted-in-part` and an application dismissed or denied as moot — or
"dismissed in light of" relief granted elsewhere — `dismissed-moot`, and reads
the application's own clause before the whole entry, so a side motion's denial
no longer reads as the application's. The corpus stores it beside the
registered label (`interim_reading`, written by the live application branch
and filled for history by run-repair's `application-reread` pass), each
interim `outcome.json` records it with its binary (`interim_reading`,
`interim_granted`), and the statpack's interim section counts it per Term
(`finer_resolved`, `finer_granted`, `finer_moot`, `finer_unread`). An interim
cell whose scored prediction was stamped under `proc-v17` or later
(`process_version.FINER_INTERIM_READING_FROM`, keyed on the prediction's label
and never the grading's) is scored on it: partial relief counts as granted,
withdrawn applications and non-moot dismissals stay ungranted, and a moot dismissal leaves
the scored set — its Brier, `correct` and skill are null and its
`interim-disposition` claim is masked `dismissed-moot` — and leaves the pool's
numerator and denominator alike. The pool is the estimator below over the
finer counts, under the same leakage rule, window and floor, the floor read
against the finer denominator; it refuses a rate while any pooled Term still
holds a resolved row with no stored finer reading. The terms are registered in
the `proc-v17` freeze-record entry. Two shapes the finer reader still reads
wrongly: a partial stay worded only in a later sentence ("The application is
granted. The order is stayed insofar as …") reads as a plain grant, and a
filing that merely asks for partial relief ("Reply … asks that the
application be granted in part") reads `granted-in-part`, since the reader
keys on the clause and not on who is speaking. `fedcourts
interim-reading-census` measures what the finer reader names against the
stored registered labels. The floor, the estimator, and the collapses are fixed here, before
any interim cell has been scored, so none can be tuned to a result. The
**merits** stage's baseline is registered the same way and likewise wired — the
statpack merits section's disturbed rate pooled strictly-prior
(`docs/decision-model.md`).

**The interim window and the widened ask, from the OT2027 application Term.**
Two rules change together at that Term, keyed on the application's own
`YYAnnn` Term and registered in the `proc-v17` freeze-record entry, because
each changes which rows the pool counts and the lookback knob's own rule
forbids moving that part-way through a Term:
- **The widened ask vocabulary** (`interim_signals.application_kind_wide`), a
  superset of the registered one, reads the substantive wordings the
  registered pattern leaves `unknown`: a stay asked without its article ("for
  stay", "for a partial stay"), the recall and stay of a mandate, a writ of
  injunction or an injunction pending appeal, the suspension of a denial's
  effect, a temporary restraining order, interim relief, and a vacatur asked
  as a verb. Bail and release asks, certificates of appealability, leave to
  file and page-limit motions stay `unknown`. The corpus stores it beside the
  registered kind (`application_kind_wide`, filled for history by the
  `application-reread` pass); from OT2027 it is what `application_kind`
  itself stores, so the reserve selects on it and every reader of the kind
  follows. The statpack counts the widened slice per Term (`wide_resolved`,
  `wide_granted`, their finer twins, `wide_finer_unread` and `wide_unread`).
- **The interim window** (`base_rates.INTERIM_LOOKBACK_TERMS = 3`) replaces
  the shared ten-Term lookback for an OT2027 or later cell: the three
  application Terms strictly before its own, over the widened slice's counts,
  under the same floor and refusing while a pooled Term holds a row the pass
  has not read. A ten-Term pool reaching back to OT2016 carries the OT2020
  and OT2021 spike in grants into a baseline for a docket that has since moved;
  three Terms track the current docket and still clear the floor several times
  over.

An OT2026 cell keeps the ten-Term pool over the registered slice whatever its
label, and an OT2026 application keeps the registered kind however late it is
polled. Two consequences travel with the rule. Every count keyed on the stored
`application_kind` — the statpack's `substantive_*` columns, the party rates,
the executive-success and arrival-cut readouts, the interim-reading census —
changes vocabulary at OT2027, so a series across that Term is not one
vocabulary; the `wide_*` counts are. And the window refuses while any of its
Terms holds a resolved row the `application-reread` pass cannot read, so a row
with no stored live-shaped snapshot in one of the three Terms holds every cell
of the next Term at no baseline until it is read.

**Pre-registered: the per-pool floor is 50 resolved.** The pack-level count
above governs when the *stage* stops being descriptive-only; this governs
whether any individual cell gets a baseline at all. `interim_base_rate` returns
a rate only where the **pooled strictly-prior** substantive resolved sample
reaches `INTERIM_BASE_RATE_MIN_RESOLVED = 50`. The figure is derived, not
preferred, and it is deliberately not the 30 its cert and merits siblings use.
Thirty rests on an absolute standard-error argument, which is tolerable where
the baseline enters as a *difference* (the claim rule's `(b − y)² − (p − y)²`)
or as the denominator of a ratio at a rate near one half. Neither holds here.
This baseline's principal consumer is `brier_skill`, whose denominator is
`(b − y)²`; the modal interim outcome is a denial, so on most cells that
denominator is `b²`. Squaring **doubles** the relative error transmitted from
the rate, and — unlike per-cell noise — it lands on every cell's denominator at
once, biasing the published mean rather than averaging out of it. Holding the
transmitted relative error at or under one third therefore needs
`n ≥ 36(1 − p)/p`: 36 at `p = 0.5`, 84 at `p = 0.3`, unbounded as `p` falls.
**The criterion cannot pin a number, and 50 is not claimed to satisfy it.** It
is monotone decreasing in `p` and unbounded, so at the rates this docket has
actually shown it asks for roughly 318 resolutions at the pooled 10.2% and
roughly 443 at a single Term's 7.5%; 50 clears it only for `p` above about 0.42.
What the criterion establishes is that **thirty is too low here**, and what 50
buys is stated exactly: an absolute standard error of at most 0.071, inside the
bound the siblings accept at thirty (0.091). So the figure is chosen on the
siblings' own absolute-SE standard at a tighter tolerance, with the
relative-error argument as the reason for tightening rather than as a bound it
meets. The floor
binds on the **pooled** sample, so it clears by accumulation exactly as the
merits floor does. Below it there is **no baseline and no substitute**: not the
pack-level rate (it contains the case's own Term), not a single Term's, and not
the cert band table (a different population on a different standard) — the cell
carries a null skill, visibly, rather than a borrowed number. Its effect today
is that the live docket clears it by accumulation: an OT2025 application's only
strictly-prior contributor is OT2024's 70 resolutions, giving a baseline of
0.200, and an OT2026 application pools OT2024 and OT2025 for 296 resolutions and
0.105 (`metrics/statpack.json`, refreshed 2026-09-14). The two differ by a
factor of two, and the thinner one rests on a Term the poller parsed 325 of
1,297 applications for, so no interim skill number is comparable across
application Terms. A single Term suffices
only where that Term itself passes fifty. The floor is **deliberate rather
than incidental**: 50 is chosen on the siblings' absolute-SE standard rather
than on which pools it admits, and the criterion's own value at `p = 0.5` (36)
sits below it. What is *not* registered is a companion "at least two Terms"
condition — considered and **rejected**, because a
second parameter with no derivation behind it, chosen in knowledge of which
cells it would exclude, is a forking path however reasonable it sounds.

**Pre-registered: `base_rate_basis` stays null on every interim cell**, as it
does on every merits cell. Both of the field's literal values name
salience-band populations, and the interim pool is not a band product — an
application freezes no band by rule, so there is no band whose population the
basis could be naming. Adding a third value would redefine the field from
"which band was this scored against" to "which pool", orphan the role of
`base_rate_salience_version` beside it, and widen a published `Literal` for a
distinction the record already carries: the **stage axis on the event** says
which pool a cell was scored against, and it says it for every cell rather than
only the ones that got a baseline. `base_rate_salience_version` stays null
beside it for the same reason — the interim estimator is version-free, because
there is no scorer to version.

**Pre-registered: the pooled population is wider than the scored one, and the
gap is recorded rather than corrected.** The estimator pools the whole
strictly-prior substantive slice, while the cells scored against it are the
reserve's occupants — and the reserve fills its bounded slots in **escalation
ladder order** (a requested response first, then the amicus count). A predicted
application therefore sits systematically higher on those rungs than the cohort
behind the rate: of the accumulated substantive slice only about a sixth (60 of
352, `metrics/statpack.json` as refreshed 2026-09-14) ever
drew a response request, while a reserve-selected cell is frequently picked
*because* it did. The baseline is unconditioned on the ladder and the scored set
is selected on it, which is the outcome-decomposition register's test 3 answered
in the negative. One consequence travels with any interim skill number: it is
**not by itself evidence of forecast skill** — a positive value is consistent
with the reserve's pick order alone.

**A per-moment reference line sits beside the registered baseline.** A cell at
the `response-requested` or `response-filed` moment exists only for an
application that drew the request or the response, and that population is
granted about three times as often as the whole slice (36.4% and 33.9% against
11.7% over OT2016 to OT2025, the freeze-record entry of 2026-11-14). The pack therefore
counts, per application Term and on the finer reading, the resolved
applications whose request (`moment_request_*`) or response
(`moment_response_filed_*`) is dated **strictly before** their decision, with
`wide_` twins over the widened vocabulary. `base_rates.interim_moment_base_rate`
pools them over exactly the Terms and vocabulary the registered finer pool
reads, under the same floor, and the leaderboard scores a second skill line
against it (`population_moment_skill_score`, `metrics/README.md`). It never
replaces the registered figure: it prices what knowing the moment alone is
worth, so the two are read side by side. The predict prompt tells a cell at
either moment how to pool the same counts, so a cell can anchor on the rate
its moment line is scored against, as it can on the registered one; the
reading rule that follows from that is in `metrics/README.md`. A positive moment line is still not by
itself evidence of forecast skill: within the moment, scored cells are
reserve-latched and caught before the decision, and the pool conditions on
neither. Three limits are part of the rule.
The arrival moment has no such line, because no as-of segment of the slice
describes it: the reserve's pick is a quota over what is pending, and a replay
of it gives a rate that moves with the slot count and the pass timing. The
dated columns are as-of, but a moment dated on the decision day is left out,
since no scored cell opens there. And the two pools overlap heavily (most
requested applications also draw a response), so they are never summed and
their skill lines are not independent. The amicus count and the referral stay
out of any pool: the stored count is the ending value, and a referral is
usually the disposing entry itself.

Two further selections ride the counts themselves and belong beside any quoted
figure: resolution is machine-matched, and **parse coverage is uneven across
application-Terms** — the live poller reaches recently-active applications, so a
Term it reached late contributes a subsample rather than a census, and a pooled
rate blends Terms of unlike coverage. That unevenness is the leading candidate
explanation for the spread between Term rates, and no interim comparison should
treat that spread as a change in the Court's behaviour. A third selection sits
in which forward cells exist at all: a cell whose docket already shows the
outcome when it is about to be minted is refused, and fast decisions are the
ones a mint can arrive after. The refused set is unmeasured and plausibly leans
toward denials — in the committed ledger, 5 of the 6 applications with a
forward interim cell written on or after the decision date were denied, against
12 of 18 overall — so the scored interim population is thinned unevenly by
outcome. The same rule thins forward cert cells too, though none of the 394
resolved forward cert cells in the committed ledger was written on or after its
decision date. The run PR's forward-refusal roll-up is where that thinning is
counted, per engine; a refusal repeats each round while the corpus still shows
the event pending, so de-duplicate it by (event, engine) before reading it as
cells removed.

The three decisions are fixed here, before any interim cell has been scored, so
none can be tuned to a result.

**Pre-registered: the applicant-class cut is context, not a yardstick.** The
pool mixes every applicant, and the classes resolve very differently (the
`proc-v18` freeze-record entry measures them): a government applicant is
granted far more often than a private one, and a private capital applicant (a
stay of execution) almost never. So the statpack
splits each Term's finer-reading counts by **applicant class** — `caption-v2`
(`pipeline.caption`) over the applicant caption, `federal` / `state` /
`private`, where a local officer the caption names by office (a sheriff, a
warden) reads `state` and a city or county named as itself reads `private` —
crossed with the **capital marking** the cert `capital_case` cut
reads (`capital`, `unmarked`, and `unknown` for a row no live poll stamped),
on both ask vocabularies (`applicant_cuts` on each interim Term, with the rule
stamped as `applicant_class_rule`). The cells partition the Term's `finer_*`
and `wide_finer_*` counts, so a cell is a slice of the scored pool, never a
different population. `statpack.md` pools them for an application in the
section's newest Term over the scored pool's own Terms and vocabulary
(`base_rates.interim_applicant_cut_pool`), with each class's and each marking's
margin, and prints a rate only where a cell or margin reaches
`INTERIM_APPLICANT_CUT_MIN_RESOLVED = 30` resolved applications. Thirty is the
siblings' absolute-SE standard (at most 0.091), and the reason the scored
floor tightens to 50 does not apply: no skill ratio divides by a cell's rate.
Below it the table shows the counts and no rate: thin evidence rather than a
figure, and a reader can still recover a thin cell from its margins, so the
floor marks precision rather than hiding anything. **The scored yardstick does
not move**: an interim cell is scored against the whole pool, under its own
floor of 50, and a
predictor reading its own class's cell is a forecaster's input like the
escalation ladder, stated in `reasoning.md`. The ask is not a third axis
because the corpus does not separate it: the substantive ask vocabulary reads
a stay and a vacatur of a stay alike, and the capital-state cell is where an
application to vacate a stay of execution falls. That cell is small, a
handful of applications a Term, so on the ten-Term pool it sits under the
floor; its `state` margin pools it with the State's non-capital asks, a
different population, so the margin is a coarser fallback beside the thin
cell, not the figure for it. The pool's caveats hold for every cell, and a
missed capital marking can only read `unmarked`, so the gap between the
columns is a lower bound.

## Shared discipline: leakage / timing

The deterministic salience features and the predictor's big-case score both rest on
**pre-conference / pre-decision** material only. Allowed predictor signals: the
docket facts (relists, CVSG, circuit, fee class, questions presented, the petition
and brief in opposition, and on an interim docket the application itself).
Forbidden on the predictor side: the post-hoc press proxy
and anything dated after the event — the same signals the evaluator *may* use as a
judge. This makes both scores' timing contract identical to the grant/deny
prediction's, so they slot into the existing forward/replay frame with no new
machinery: a forward cell computes them live, a replay cell self-selects its
statpack Term rows behind its own docket Term (`record/context.json`'s
`decided_before`, which is what `DECIDED_BEFORE` carries).

"Live" is per **moment**, not per wall clock. A stage's moments are declared
because their information sets differ, so `provision-snapshot` places a forward
cell whose `--event` names a declared moment at that moment's cutoff — the day
after the event opened — and derives the frozen conditioning from the cut
payload like any other. The band therefore states the trajectory as at the
moment being forecast, not as at the day the cell happened to run, and a merits
cell run months into briefing is banded on what its grant-moment docket showed.

The cert petition **baseline** is the one moment not placed this way, and the
exception is that one moment rather than the cert stage: its opening date is
docketing rather than the distribution its moment declares, so cutting there
would delete the relist history the band is made of, and it reads the latest
snapshot. The stage's `cvsg` and `arrival` moments are placed like any other —
an arrival cell is banded on a docket with no distribution yet recorded, which
is what `arrival` declares — as is the interim application baseline, whose
declared moment *is* arrival, dated from the docket's own
`Application (…) … submitted` entry
(`interim_signals.application_arrival_date`). Docketing is the stamp's fallback
where no submission entry can be dated, and it runs late on an application — but
a row carrying it is refused rather than cut there, because the anchor bound
below needs the submission entry the stamp names and a docketing stamp names
none.
`context.cutoff` separates the two conditionings:
non-null where a moment placed the cell, null where nothing did.

The interim baseline takes a **second bound on top of that date**, because a day
cannot express its moment: an application is submitted, referred, responded to
and sometimes disposed of inside one, so a cutoff set to the day after the
arrival necessarily admits the docket's own disposition — measured on the
highest-salience shape there is, the capital stay application. Its snapshot
therefore stops at the entry that opened the event, not at the end of that day,
recorded on the cell as `context.cut_kind` `arrival-position` with
`cut_anchor_index` beside it. What the frozen conditioning sees moves with it:
the escalation trio is read off the cut payload, so a same-day response request
or referral is not frozen as already on the docket — which is what makes its
increment claim vacuous — and a same-day amicus is not counted at all. A row whose opening entry cannot be located in its snapshot is
refused rather than provisioned on the date rule alone —
`fedcourts arrival-cut-ledger` counts those refusals, split by resolution status
and same-day disposition — the split exists to test whether unanchorable, terse
and summarily-disposed-of are one shape, which is a hypothesis about a small arm
rather than an established property of it.

**The resolution end takes a day bound, not a positional one.** The escalation
trio the outcome freezes is derived at ingest and cut at the **end of the
disposition day** (`interim_signals.amicus_briefs_through`): an amicus entry
sharing the disposition's date counts however the docket orders it, and one filed
after that day does not. The prediction end stops earlier because it is an
information set — what a forecaster could have seen, on a docket where a whole
application can be submitted and decided inside one day. The resolution end is
not an information set at all: it is a statement about the docket the Court
decided. Within-day docket *order* is observable, and the resolution end declines
to use it rather than being unable to — bounding it positionally would have it
answer a question about a forecaster nobody asked about. What the bound does
remove is a real leak in the other direction: a poll taken after the disposition
carries entries the Court filed once the matter was over, and unbounded those
land in a column labelled "as at resolution".

**On the positional arm the asymmetry has a direction, and it is not a
forecast.** Under the date rule the two ends agree about the opening day: the
cutoff is the day *after* the moment opened and the snapshot keeps everything
strictly before it, so a same-day entry is inside the information set however the
docket orders it. Under `arrival-position` it is not — the snapshot stops at the
opening entry, so an amicus entry docketed later that same day is outside the
cell's set while the resolution end counts it, and `amicus-increment` resolves
positive with no docket movement at all. It concentrates on exactly the
applications this section is about — the ones that move inside a day, which the
reserve ladder funds first — so on such a cell a resolution of 1 is a hit only
where the entry that moved the count postdates the anchor.
`docs/outcome-decomposition.md` carries the claim-side reading and
`docs/freeze-record.md` registers the bias.

**The bound is date-conditioned and governs the derivation, not the stored
value.** A resolved application whose disposing entry carries no readable date
leaves the disposition date null and keeps the unbounded reading; the size of
that arm is unmeasured. And the column max-latches, so a row whose count had
already latched high on an earlier poll — before its disposition date was
readable — keeps that value, and only a corpus re-derivation can bring it down.
That re-derivation is `run-repair`'s `amicus-rederive` pass, which recounts the
column on resolved applications through a direct `UPDATE` past the latch and
re-freezes the committed `interim_signals` blocks it fed.

For those two cert moments the placement moves the **base rate**, not just the
description. The cut removes the relists filed after the trigger, so the frozen
count and therefore the band are the ones the petition had at the moment — and
since the band is the key the risk-set rate is chosen on, a placed cell is
scored against a different anchor than the same petition banded at its terminal
posture. That is the intended reading (the rate a petition at *that* band
actually faces), and it is why a band must never be pooled across the cutoff
boundary. The merits moments differ: distributions are a cert-stage signal that
stops at the grant, so a merits cell's band is near enough invariant under
placement and what the cut removes there is the merits calendar.

## Where it plugs in (seams)

- **`scope.json`** records each entry's `salience_score`, `salience_version`, and
  `salience_selected` as the published transparency artifact — but only for cases
  that already have a committed `data/cases` directory (its enumerate-from-the-tree
  invariant; it never scans the corpus). It is a *record*, not an input: no pipeline
  seam reads it back to drive selection. The **full candidate pool** —
  including Tier-0-excluded and below-cap cases that have no committed
  directory — belongs on the salience board (below), not here.
- **The selection is driven by the `salience_selected` corpus latch**, not by
  reading `scope.json`. `predict-matrix`'s scope filter consumes the latch
  directly, the same way it consumes `predict_excluded` and the court predicate
  today.
- **Hard eligibility** stays in `corpus.OUT_OF_SCOPE_RULES` /
  `out_of_scope_reason_full` (the IFP rule among them). Below-cap selection is a
  **separate** latch and never enters this evaluator.
- **The salience ranking** has no published board yet: the scores and the latch
  live in the corpus and reach git only through `scope.json`. The planned
  artifact is a deterministic board under `metrics/salience.{json,md}`,
  regenerated like the other roll-ups — the pre-registered big-case board,
  carrying the ranking, the full candidate pool, the selected set, and the
  segment base rate ([milestones.md](milestones.md)).

## Ratified decisions (config, tunable)

The knobs are settled for the first release; each is config, so changing one is a
config edit, not a redesign. `N` **is a guaranteed floor, not a hard ceiling** —
the posture below keeps selection additive and never destructive:

- **Capacity `N`** — per-conference, OT2026 default 4 / regular conference and
  8 / long conference (the bootstrapping envelope above). The caps sit well
  under the raw median ~34-petition paid cohort and well under the pool the
  replay ranks — an average replay-reconstructable conference cohort holds ~36–39
  petitions — and the gate replay, at caps of 12 and 24, measures the cap binding
  **29 of each Term's 34–36 reconstructable first-distribution cohorts** across
  OT2022–24 (`metrics/salience-replay.json`), so a cap of 4 binds at least
  those; carve-outs ride
  above `N` untouched, the interim reserve is a quota of its own beside it, and
  the cert rank fill is `N`. The Tier-0 IFP filter shapes that pool too,
  and it is larger than it sounds — measured on the accumulating OT2026
  long-conference cohort, **roughly two thirds** of the petitions distributed
  are IFP and leave at Tier 0, so the eligible pool is about a third of the
  raw distribution volume. Read a raw distribution count as a *ceiling* on the
  candidate pool, never an estimate of it — and re-measure the ratio rather
  than assuming it holds, since it is a property of who files, not of the
  pipeline.
- **Carve-outs sit above `N`** (not consuming it): CVSG and above-floor cases are
  guaranteed in, and `N` still fills with the next-best ranked cases, so no major
  case is ever crowded out.
- **Mid-cycle arrivals: additive-above-N** — a late high-salience petition is
  simply selected too (consistent with the sticky, never-de-select latch); no
  reserved headroom.
- **Unspent capacity is never reclaimed** — a small conference may under-fill `N`;
  reclaiming would break per-cohort replay reproducibility.
- **`sal-v1` weights are fit to the empirical per-bucket grant rates** (above); the
  salience floor sits at the relist-2 / CVSG grant-rate band (~25%+). Exact
  coefficients are pinned in the implementing change.
- **The segment base rate's lookback matches the agent-facing window** —
  `salience.base_rate_lookback_terms: 10` equals `statpack.markdown_terms: 10`,
  so the scored baseline and the band table the agents anchor on share one
  window; with ten Terms in the pack the bound excludes nothing. Both are stated so
  the pair can be moved together, on evidence, in one reviewable diff (*Base
  rates & baselines for the predicted segment* above).
- **The segment baseline stays SCOTUS-cert-only** — the Term is its leakage
  control, the `sal-v1` bands have no circuit analogue, and `granted` names a
  different act on a circuit docket. Other courts are covered by the per-court
  always-deny floor and nothing else, because a cross-court "segment base rate"
  would look comparable between courts without being so (*Scope* above).
- **The `big_case` grade is rank-agreement across the cohort** (bigness is
  comparative), with a per-case absolute delta kept only as a secondary diagnostic.
