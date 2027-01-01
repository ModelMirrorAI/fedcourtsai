# Predicted artifacts: what one prediction actually consists of

A predict cell is one predictor's answer about one event of one case, and the
answer is not a single number in a single file. This doc walks the files a cell
writes, says what each is for, and shows an example of every structured one, so
that "a prediction" is legible without reading the pydantic models. The models
(`fedcourtsai.schemas`, exported to `schemas/*.schema.json`) stay the contract,
and the instructions a cell actually follows are `.github/prompts/predict.md`;
this is the reader's-eye view of what they produce.

Every example below is invented — the case ids, the case names, the votes, and
the numbers. None of them is a real docket, a real vote, or a real outcome.

**The stage colours the answer, not the file set.** Every predict cell writes
the same files. What varies is `prediction.json`: `granted`, `probability`, and
`predicted_disposition` change *meaning* with the event's stage (`event.yaml`'s
`stage` — `cert`, `interim`, or `merits`), `judgment` is mandatory at one stage
and null at the others, and the declared claim set changes *shape*. All three
stages fan out: the merits admission is `store._merits_forecastable` (an open
merits event on a docket whose grant opened a merits proceeding and whose
merits judgment *and* merits termination are both unrecorded, which is not a
stale unparsed grant and carries no out-of-scope reason — every one bypassing
the salience gate), with the prompt's merits section carrying the cell
contract. See
[decision-model.md](decision-model.md).

## Where the files land

```
data/cases/<court_id>/<docket_id>/events/<event_id>/predictions/<predictor_id>/<run_id>/
  prediction.json          # the quantitative judgment
  predicted_reasoning.md   # what the Court will do
  reasoning.md             # why this number
  prediction_summary.md    # the call in plain language, for a lay reader
  retrieval.md             # what was consulted beyond the provisioned inputs
  flags.json               # optional: a durable note for a maintainer
  tooling.json             # a short self-report on the tooling the cell had
```

Paths come from `fedcourtsai.paths`, never hand-built. `run_id` is a UTC
timestamp, so a rerun writes a new directory beside the old rather than over
it, and a predictor writes only under its own `<predictor_id>/<run_id>/` path.

## `prediction.json`

The quantitative judgment, validating against the `Prediction` model. The
fields that mean the same thing at every stage:

- **Identity** — `case_id` (`<court_id>/<docket_id>`), `event_id`,
  `predictor_id`, `run_id`, `created_at`, and `engine` / `model`: which engine
  ran and which resolved model produced the answer. `stamp-cell` overwrites
  `created_at` with its own stamp time (the `process_version.stamped_at`), so
  the dataset export never publishes a time an agent invented.
- **`input_snapshot`** — the provisioned snapshot the cell read, which lives at
  `data/cases/<court_id>/<docket_id>/record/snapshots/<YYYY-MM-DD>.json`. That
  `record/` is **case-level** — a sibling of `events/`, not a child of it — so
  a cell's provisioned inputs (the snapshot, `context.json`, `documents/`, and
  on a post-argument cell `argument-features.json`) sit beside every event of the case rather than under the event being
  predicted. The staged `documents/` hold the kinds provisioning gives cells,
  never one the corpus stores but withholds from every cell until a re-bless
  (`provision.WITHHELD_KINDS`, which holds the Court-appointed amicus's merits
  brief now; the two CourtListener kinds of the decision below are staged for
  cert and merits cells only;
  [document-provisioning.md](document-provisioning.md)); the post-argument
  merits cell's `authorship-tally.json` is held back on the same rule
  (`provision.AUTHORSHIP_TALLY_WITHHELD`). A forward cert cell's
  `same-question.json` lists the petitions whose questions presented read like
  its own. A forward merits cell's `similar-questions.json` lists the decided cases whose
  questions read most like its own, each with its judgment
  (`provision.SIMILAR_QUESTION_WITHHELD` holds it back where set). A trial-stage cell's `trial.json` states its judge, its motion's
  briefing by docket entry, and the listed case's other dockets
  ([trial-stage.md](trial-stage.md)). `argument-features.json` is the
  deterministic parse of the transcript the cell was staged. The staged documents carry a
  `documents.json` manifest stating
  each filing's kind with a one-sentence `kind_description`, its extraction
  facts (a `petition`, `application` or `appendix` cut at the cap also marks
  each cut in its text), and what the contact-detail scrub did to its text:
  `contact_scrubbed` (the scrub ran and, where its shape pass ran, its residual
  check found nothing contact-shaped left on the document's opening or
  closing), `contact_replacements`,
  `contact_residuals` (what that check still found, non-zero only beside
  `false`) and `contact_scrub_passes` (which passes ran) — which is where a
  cell meeting `[contact detail withheld]` in a filing can confirm the
  pipeline put it there ([live-sources.md](live-sources.md)).

  The `input_snapshot` field is the agent's own string. The prompt contracts one
  spelling — the file's bare basename `YYYY-MM-DD.json`, or the literal
  `missing` with the reason in `flags.json` where the cell found no snapshot at
  all — while the committed ledger predates that contract and spells one file
  several ways: a repo-rooted path (much the commonest, and what the example
  below shows), a `record/`-relative one, the bare basename, the bare day.
  Validation accepts all of them, because the ledger is the
  ledger and refusing a spelling those cells were never asked for would fail
  records that are not wrong. Nothing scored conditions on it; the
  harness-written `context` block carries the conditioning state instead.

  It is not inert, either. It is the cell's own account of which snapshot it
  read, so rather than requiring a spelling the harness normalizes: the stamp
  reduces both this field and the provisioned filename to that file's **day**
  and compares them, which makes every spelling above agreement. The answer is
  recorded in `context.snapshot_uptake`, and that comparison is the only thing
  this field decides; see the `context` entry below.
- **`granted` / `probability`** — the stage's declared binary and the
  probability of it. The stage names the binary, and the outcome's
  `actual_granted` is defined on the same axis, so `(probability -
  actual_granted)^2` is the Brier score at every stage.
- **`predicted_disposition`** — the realized-outcome label, from the
  `Disposition` vocabulary. Which members are reachable is stage-specific.
- **`votes`** — per-Justice `{justice, vote, writing}`. `vote` takes the *vote*
  vocabulary (`grant`, `deny`, `majority`, `dissent`, …), never a disposition:
  a disposition is what the Court did, not how one Justice voted. Omitting
  `writing` says the cell did not forecast it; `writing: "none"` is the
  affirmative claim that the Justice writes nothing.
- **`judgment`** — the merits axis (see below), null everywhere else. A
  prediction carrying it must carry a non-empty `votes` block; the schema
  enforces that on every artifact.
- **`confidence`** — optional, 0–1.
- **`big_case_score` / `big_case_rationale`** — a pre-registered read of the
  case's stakes *if decided*, explicitly not grant likelihood. Graded
  later by rank-agreement with the evaluators' own reads (formed with this
  score in view, so the agreement reads as an upper bound), never
  against a ground truth ([salience.md](salience.md)). The prompt contracts an
  answer: the number, or an explicit `null` carrying a one-line
  `big_case_rationale` for why the cell could not place the stakes. The schema
  keeps the field optional so records written before it existed still validate.
  **The rationale is what separates a considered no-view from silence, and the
  null cannot.** `stamp-cell` rewrites the artifact through the model, which
  emits every field at its default, so a score the cell omitted and a score it
  declared null are the same bytes on a stamped record — key presence says
  whether the cell was stamped, not what it answered. Every figure over the
  score skips a null either way, so neither form moves a denominator; what a
  reader can tell apart is a null **with** a rationale beside it from a null
  without one — and the rationale survives the stamp, so that reading stays
  available to anything reading the committed record. Two things take it.
  `stamp-cell` emits one `::warning::` for a cell that placed no stakes, saying
  which of the two shapes it was, at the moment the cell's own log is still the
  place a maintainer is looking; the rationale's own text is not echoed, since
  an annotation publishes into the run log without passing the secret scan that
  gates agent free text. `collect` re-derives the same split over the run's
  records as a per-run census — each predictor's missing count against its own
  cells, the two shapes apart — on the run PR body and the Actions summary.
  Something has to: a missing read fails no cell and imputes nothing, it simply
  takes that `(predictor, case)` point out of the predictor's own `big_case`
  tau-b, and the cell validates, commits and reads as complete.
- **`reasoning_doc` / `predicted_reasoning_doc`** — the filenames of the two
  prose documents, beside this file. `validate` resolves both pointers, so a
  named document that is not there fails the cell, as does a name carrying a
  path separator.
- **`claims`** — the harness-declared claim set for this event, one `{claim_id,
  probability}` per declared claim. The set is the harness's
  (`fedcourtsai.pipeline.claims`) and is fixed and mandatory: a cell answers
  every declared claim, adds none, and declines none. A block that skips a
  declared claim, states one twice, or whose headline claim diverges from
  `probability` scores nothing at all — a partial answer is malformed, not a
  choice. Where an event declares no set the cell writes no `claims` field, and
  the stamped record carries it as null; never an empty list.
- **`claim_distributions`** — the authorship forecasts, one `{claim_id,
  probabilities}` per distribution claim the event's set declares, each
  probability keyed by a Justice's name as the roster spells it
  ([outcome-decomposition.md](outcome-decomposition.md), *The authorship
  claims*). A cert or interim cell states `order-writers`, the chance each
  sitting Justice writes on the order; a merits cell states `majority-author`,
  over the bench and `per-curiam` and summing to 1, and `separate-writers`, the
  chance each sitting Justice writes anything but the opinion of the Court. It
  rides `claims`: a block stated without one scores nothing, as does a block
  that leaves out a declared claim or a sitting Justice, or names a claim the
  set does not declare. A cell run under a process before the prompt asked for
  it writes no block, and an absent block is masked, never guessed.
- **`semantic_claims`** — the *semantic* claim set's propositions, written on a
  **merits** cell and null everywhere else: the merits moments declare
  `semantic-v1` and no other event declares a semantic set. Two propositions,
  `majority-ground` and `ground-breadth`, each carrying no probability — a
  semantic claim is graded by a reader, never scored
  ([outcome-decomposition.md](outcome-decomposition.md), *The semantic family,
  alpha*). The set is mandatory as the mechanical one is, and `validate` holds
  the block to the declaration, so a claim the harness never asked for fails
  the cell rather than travelling unread. Both claims require a majority
  opinion body, which the grader is staged from the Court's own document once
  the per-opinion record has read it, so a block is graded only after its case
  is decided and masks where no body was staged.
- **`process_version` / `context`** — harness-written, never the agent's; see
  *What the cell does not write*.

### Cert stage: a petition for certiorari

The event is `evt-petition-disposition` (kind `petition`, stage `cert`); a
petition- or appeal-kind event recording no stage reads as cert, since those
kinds resolve on the cert standard by construction.

- `probability` is P(any grant), and `granted` its 1/0 form.
- `predicted_disposition` may take any label in the vocabulary. `gvr`,
  `summary-reversal`, and `granted-in-part` all count as grants on the binary
  axis, so they travel with `granted: 1`. For `correct`, `granted-in-part` and
  `granted` are one label on a cert cell (`pipeline.evaluate.cert_label`): a
  grant limited to some of the questions resolves as `granted`, and a forecast
  of it under either label is a right call. `gvr` matches only itself. No
  resolver records `summary-reversal` (a judgment that rides the grant order
  resolves as `granted`, with `disposition_route` `summary-merits` beside
  it), so a call under that label is read against the route: it is a right
  call where the route is `summary-merits`
  (`pipeline.evaluate.summary_reversal_matched`), and a wrong one on a plenary
  grant, an outcome labelled `gvr`, a denial or dismissal, or a grant whose
  route was not assessed. The route does not say which judgment rode the
  order, so the call is right on any of them.
- The declared set is **`cert-v3`**: `cert-v2`'s five binary claims and the
  `order-writers` distribution claim, collected and never scored. The five
  claims are `disposition` — which must
  equal the top-level `probability` exactly, being the same belief restated so
  the set is self-describing — plus `relist-increment` and `cvsg-increment`,
  plus `summary-disposition-route` and `dissent-from-denial`.
  Both increments are forecasts *from* the state the snapshot showed, never
  levels: they resolve the count and CVSG date at resolution against the ones
  frozen in the cell's `context`. The two additions are conditional levels
  rather than increments — P(the grant disposes in the cert order | granted)
  and P(some Justice notes a dissent | denied) — each masked on the branch it
  does not apply to, and the dissent claim is aggregated existence only, never
  a named Justice. `cert-v1`'s three-claim form survives only as the fallback
  for a petition event that is not a declared moment — an entry-pinned filing,
  a legacy id — since the set is resolved from the event
  ([outcome-decomposition.md](outcome-decomposition.md)). A cell stamped
  before `proc-v12` was asked `cert-v2` and is scored under it.
- `votes` is optional and `judgment` is null: no majority opinion accompanies a
  denial, so there is usually no vote to forecast.

A cert prediction, with the two harness-written blocks the stamp adds. Key
order here is reading order; a stamped file is key-sorted and spells every
absent optional field as null.

```json
{
  "schema_version": "1.0",
  "case_id": "scotus/99000001",
  "event_id": "evt-petition-disposition",
  "predictor_id": "claude-baseline",
  "engine": "claude-code",
  "model": "claude-fable-5",
  "run_id": "20260412T101500Z",
  "created_at": "2026-04-12T10:21:07Z",
  "input_snapshot": "data/cases/scotus/99000001/record/snapshots/2026-04-10.json",
  "granted": 0,
  "probability": 0.05,
  "predicted_disposition": "denied",
  "votes": [],
  "judgment": null,
  "confidence": 0.55,
  "big_case_score": 0.35,
  "big_case_rationale": "A narrow preemption question; the split is real but shallow.",
  "reasoning_doc": "reasoning.md",
  "predicted_reasoning_doc": "predicted_reasoning.md",
  "claims": [
    {"claim_id": "disposition", "probability": 0.05},
    {"claim_id": "relist-increment", "probability": 0.35},
    {"claim_id": "cvsg-increment", "probability": 0.08},
    {"claim_id": "summary-disposition-route", "probability": 0.30},
    {"claim_id": "dissent-from-denial", "probability": 0.04}
  ],
  "context": {
    "schema_version": "1.0",
    "mode": "forward",
    "snapshot_date": "2026-04-10",
    "snapshot_provenance": "as-stored",
    "snapshot_uptake": "read",
    "cutoff": null,
    "cut_kind": null,
    "cut_anchor_index": null,
    "decided_before": null,
    "signals_observable": true,
    "distribution_count": 1,
    "cvsg_date": null,
    "band": "baseline",
    "salience_version": "sal-v10",
    "band_refused": null,
    "response_requested": null,
    "referred_to_court": null,
    "amicus_briefs": null,
    "cert_amicus_briefs": null,
    "cert_amicus_line": null,
    "term": 2025,
    "vide_links": [],
    "paper_only_filings": false,
    "snapshot_contact_scrub": {"sides": [], "blocks": 0, "fields": 0},
    "cert_anchor": null,
    "statpack_digest": null
  },
  "process_version": {
    "label": "proc-v8",
    "digest": "sha256:1f0a9c7e5b3d2648a0c1e4f78b95d2360a7c4e18b5d9f0632a1c8e7d40b6f925",
    "algo": "sha256",
    "pipeline_sha": "9f2c1ab7d40e5836c2b90f14a7de3c58b1042ef6",
    "stamped_at": "2026-04-12T10:24:02Z"
  }
}
```

### Interim stage: a stay or injunction application

The arrival event is `evt-motion-disposition` (kind `motion`, stage `interim`
— the first of the stage's three declared moments), and it resolves as the
grant or denial of the requested relief.

- `probability` is P(the disposing entry reads as an **unqualified** grant),
  not P(any relief): the interim resolver matches denial language first, so a
  "granted in part and denied in part" order resolves as denied. The collapse
  is pre-registered ([salience.md](salience.md), *The interim docket*), and
  scoring partial relief as a grant would over-state the number on exactly the
  mixed shadow-docket shape.
- `predicted_disposition` draws from five labels only — `granted`,
  `granted-in-part`, `denied`, `withdrawn`, `dismissed`. `granted-in-part` is
  the finer interim reading's partial grant, which the registered interim
  vocabulary reads denial-first; `gvr` and `summary-reversal` are cert-stage
  routes no interim reading records.
- **A `claims` field over `interim-v3`** — `interim-v1`'s four binary claims,
  with `order-writers` in `claim_distributions` beside them: `interim-disposition` (restating the
  headline `probability`), `response-requested-increment`, `referral-increment`,
  `amicus-increment`, in that order. Every interim moment declares the same four,
  whatever the event's kind. Only the first has a baseline today, and only above
  the interim pool's floor; the three increments bank their probabilities against
  a cut the statpack does not yet carry
  ([outcome-decomposition.md](outcome-decomposition.md)). Cells run under a
  process whose prompt predates the set write no block, and such a missing
  block stays a legitimate state.
- `votes` is optional and `judgment` is null. None of the cert signals exists
  here either: an application is not distributed for conference and a CVSG is a
  cert-stage act, so the cell reads the escalation ladder — response requested,
  referral to the full Court, amicus count — instead.

The harness blocks are omitted from this and the next example for brevity;
every committed prediction carries them.

```json
{
  "schema_version": "1.0",
  "case_id": "scotus/99000002",
  "event_id": "evt-motion-disposition",
  "predictor_id": "claude-baseline",
  "engine": "claude-code",
  "model": "claude-fable-5",
  "run_id": "20260412T101500Z",
  "created_at": "2026-04-12T10:33:41Z",
  "input_snapshot": "data/cases/scotus/99000002/record/snapshots/2026-04-11.json",
  "granted": 0,
  "probability": 0.28,
  "predicted_disposition": "denied",
  "votes": [],
  "judgment": null,
  "confidence": 0.4,
  "big_case_score": 0.7,
  "big_case_rationale": "A statewide election rule, weeks before the ballot deadline.",
  "reasoning_doc": "reasoning.md",
  "predicted_reasoning_doc": "predicted_reasoning.md",
  "claims": [
    {"claim_id": "interim-disposition", "probability": 0.28},
    {"claim_id": "response-requested-increment", "probability": 0.45},
    {"claim_id": "referral-increment", "probability": 0.30},
    {"claim_id": "amicus-increment", "probability": 0.55}
  ]
}
```

### Merits stage: what the Court does to the judgment below

The event is `evt-order-judgment` (kind `order`, stage `merits` — the first
of the stage's two declared moments) — the grant order is the filing that
opened it, and the thing to predict is the judgment.
It is minted by a cert grant that actually opens a merits proceeding, so a GVR
and a summary reversal, which terminate at the cert order, mint nothing.

- `probability` is **P(disturbed)**: that the judgment below is reversed,
  vacated, or reversed in part. A dismissal as improvidently granted and an
  affirmance by an equally divided Court both count as *undisturbed*, since
  each leaves the judgment below standing. `granted` carries the same binary.
- `judgment` is **mandatory** and takes the full `Judgment` vocabulary
  (`affirmed`, `reversed`, `vacated`, `affirmed-in-part-reversed-in-part`,
  `dismissed-as-improvidently-granted`,
  `affirmed-by-an-equally-divided-court`). `validate` holds each predictor's
  latest prediction on a merits-stage event to carrying one, and the schema
  holds any prediction carrying one to a non-empty `votes` block — a merits
  forecast is over per-Justice votes, so a judgment call with no vote block is
  malformed.
- `predicted_disposition` is `other`. The cert/interim vocabulary has no merits
  member by design, so the label carries nothing here and `judgment` carries
  the forecast — mirroring how the outcome is written.
- The declared set is **`merits-v2`**: one binary claim, `judgment-disturbed`,
  which restates `probability` exactly, under the same rule as the cert
  `disposition` claim, and two distribution claims, `majority-author` and
  `separate-writers`, both scored against strictly-prior baselines. A cell
  stamped before `proc-v12` was asked `merits-v1`, the binary claim alone.
- A merits cell is also the only one carrying **`semantic_claims`**: the
  `semantic-v1` set's two propositions, `majority-ground` and `ground-breadth`,
  each on its declared axis and each carrying no probability. They are graded
  by a reader against the majority opinion, never scored, and mask on every
  case no majority body was staged for.

```json
{
  "schema_version": "1.0",
  "case_id": "scotus/99000003",
  "event_id": "evt-order-judgment",
  "predictor_id": "claude-baseline",
  "engine": "claude-code",
  "model": "claude-fable-5",
  "run_id": "20260412T101500Z",
  "created_at": "2026-04-12T10:47:12Z",
  "input_snapshot": "data/cases/scotus/99000003/record/snapshots/2026-04-09.json",
  "granted": 1,
  "probability": 0.68,
  "predicted_disposition": "other",
  "judgment": "reversed",
  "votes": [
    {"justice": "Justice A", "vote": "majority", "writing": "majority"},
    {"justice": "Justice B", "vote": "majority"},
    {"justice": "Justice C", "vote": "majority"},
    {"justice": "Justice D", "vote": "majority"},
    {"justice": "Justice E", "vote": "concur-in-judgment", "writing": "concurrence-in-judgment"},
    {"justice": "Justice F", "vote": "dissent", "writing": "dissent"},
    {"justice": "Justice G", "vote": "dissent"},
    {"justice": "Justice H", "vote": "dissent"},
    {"justice": "Justice I", "vote": "recused"}
  ],
  "confidence": 0.5,
  "big_case_score": 0.8,
  "big_case_rationale": "A separation-of-powers question against the United States.",
  "reasoning_doc": "reasoning.md",
  "predicted_reasoning_doc": "predicted_reasoning.md",
  "claims": [
    {"claim_id": "judgment-disturbed", "probability": 0.68}
  ],
  "semantic_claims": [
    {
      "claim_id": "majority-ground",
      "proposition": "The majority reverses on the statutory-text ground, holding that the detention provision reaches only post-order custody, and confines the governing precedent to its indefinite-detention facts rather than overruling it."
    },
    {
      "claim_id": "ground-breadth",
      "proposition": "The ground is narrow: a rule limited to the detention authority of the provision at issue, expressly reserving the constitutional question and the parallel provision the government pressed."
    }
  ]
}
```

## `predicted_reasoning.md`

Free-form markdown: the forecast of what the **Court** will do with this event
and why. Claims about the future that the docket will later confirm or refute —
so, at the cert stage, procedural rather than doctrinal: whether the petition
is relisted further and roughly how often, whether a CVSG issues, which
question presented the Court would take, whether a summary disposition is the
likelier route, and any dissent from denial expected and from whom. An interim
cell forecasts the procedural facts its own event resolves to — whether a
response is called for, whether the application is referred to the full Court,
and roughly when it is disposed of. Merits-shaped content belongs here only
conditionally ("if granted, the likely ground is …"), never as an unconditional
claim about an opinion a denial will never produce.

Written on every live cell. `predicted_reasoning_doc` is nullable only so
records written before the field existed still validate — not so a cell can
skip the document, and `validate` enforces exactly that split: a
process-stamped cell provably post-dates the field, so a null pointer on one
fails validation, while unstamped shakedown records stay valid. A
`predicted_reasoning.md` written beside a null pointer fails whatever the
stamp, because no legacy record has that shape, and because the stamp lands
after the engine exits, so this is the form of the miss a ledger-wide
`validate` run can catch before it finishes. The cell's own run names its
directory (`validate data --cell <dir>`), which marks the prediction there as
live, so it also fails a pointer that is null or left out with no document
written. The same run fails a live prediction that leaves out a claim block its
event declares (`claims`, `claim_distributions`, `semantic_claims`), omits
`big_case_score`, or has no `prediction_summary.md` beside it.

## `reasoning.md`

Free-form markdown: the predictor's rationale for **its own numbers**. Why this
probability and not another, what in the provisioned snapshot and the filed
documents drove it, which base rates it anchored on and what it adjusted from
them, what it is uncertain about, and where a reader should discount it. This
is also where a degraded input, a missing snapshot, or an outcome the cell
already knew gets recorded.

The two documents are deliberately separate, because they have different
epistemic status: `predicted_reasoning.md` resolves against the docket, while
`reasoning.md` resolves against nothing and is self-justification. Merged,
neither can be read for what it is, and the forecast cannot be scored because
it cannot be separated from the rationale. The evaluator's `reasoning_quality`
grades `reasoning.md` and that document only.

## `prediction_summary.md`

One paragraph of about 80 words for a reader with no legal training: the call,
its probability in words, and the main reason, with the predicted judgment and
vote split at the merits stage. It restates `prediction.json` and must agree
with it; it is not a second prediction. Blinded staging copies only the files a
grade needs, so no judge reads it, and nothing scores it. The cell's own
`validate data --cell` run fails where it is missing or blank, while the agent
can still write it. After the engine exits, `stamp-cell` only warns where a cell
left none or one over 160 words, and the cell still lands.

## `retrieval.md`

Free-form markdown, not schema-validated: what the cell consulted beyond the
provisioned inputs — each corpus lookup (the `fedcourts` command line and the
`ranged corpus reads: …` line it printed), each CourtListener MCP lookup, and
any web searches, the engine's own or the `websearch` sidecar's. What a cell consults is logged, not
limited. A cell that consulted nothing writes the line "No retrieval
beyond the provisioned inputs." A SCOTUS predict cell that made no
CourtListener call adds one line saying why none was needed or why none
could be made; that line is the cell's own account of a choice, and nothing
checks it.

It is the cell's own account, and it sits beside the harness's independent
capture in `retrieval_log.json`.

## `flags.json`

Written **only** when the cell has something durable to surface — a
data-quality problem, a scope question, an ambiguous event, or the reason it
could not finish. It validates against the `AgentFlags` model, and the `collect` job
rolls every cell's flags into the run PR body, the Actions summary, and one
long-lived agent-feedback tracking issue, so the note survives the trigger
issue's closure and a maintainer sees it without reading every `reasoning.md`.
`category` is one of `data-quality` / `scope` / `ambiguous-event` /
`provisioning` / `capture-gap` / `leakage-disclosure` / `forecast-exposure` /
`other`, and `severity`
one of `info` / `warning` / `blocker`. `provisioning` is a record missing
something the pipeline should have staged, `capture-gap` an outcome or docket
record that cannot show what the forecast or grading needed, and
`leakage-disclosure` a note that outcome material about the case reached the
cell or a candidate it grades (on a replay cell, material postdating its
`context.cutoff`); the cert back-test marks every note filed
there as an exposure candidate, whatever its wording. `forecast-exposure` is
a note that someone else's forecast of the case reached a predict cell (this
project's published predictions or any other), or the lane audit's note that
the cell's calls named where this project publishes its own; it is not outcome
material, so it is filed apart from `leakage-disclosure`. `blocked` also
validates; `severity: blocker` is what says a cell could not finish. An
optional `issue` names the repository issue that already tracks the problem,
so a cell can cite it instead of re-describing it. Written as a number it
places the flag in that issue's tracked theme; written as text (`"#123"`) it
is read the same, but the coercion marks the flag `normalised`, so it is
listed rather than counted.

**A flag never fails a predict or evaluate cell.** The cell's judgment is its
output and its flags are advisory. So `stamp-cell` normalises a `flags.json`
that does not validate before `validate` runs, rather than let a mis-shaped
note discard the output beside it. (This section spells the verb the way the
`normalised` field does.)

- An off-vocabulary `severity` is first matched case- and
  underscore-insensitively, then through a short synonym table: `low`, `minor`,
  `note` and `trivial` read as `info`; `medium`, `moderate`, `high`, `warn`,
  `error`, `critical`, `severe` and `fatal` read as `warning`. Any other value
  becomes `warning`, loud enough to be read. Nothing is ever coerced to
  `blocker`.
- An off-vocabulary `category` becomes `other`, after the same insensitive
  match (so `"data_quality"` keeps its meaning) and a short synonym table:
  `outcome-exposure`, `leakage`, `leak` and `outcome-leakage` read as
  `leakage-disclosure`; `forecast-contamination`, `forecast-disclosure` and
  `forecast-leakage` as `forecast-exposure`; `capture` and `data-capture` as
  `capture-gap`;
  `provision`, `mis-provisioning` and `missing-document` as `provisioning`.
- An `issue` written as `"#123"`, `"123"` or `"gh-123"` reads as 123; one that
  is not an issue number is dropped.
- An over-long message continues in further flags of the same category,
  severity and event, so its text is never cut.
- An unknown key is dropped, and a missing envelope field is filled from the
  cell's own coordinates.
- A file with no recoverable structure is carried verbatim in harness notes,
  up to a bounded number of parts.

Each coerced flag is marked `normalised: true`, and a harness note beside it
records what changed. What the note quotes of a replaced value (an
off-vocabulary severity, a dropped key) is bounded. `validate` itself stays
strict. A `--regrade` leaves flags as committed.

Each flag also carries a `source`: `agent` (the default) or `harness`, for the
notes a harness step writes into the same file (the stamp's unread-snapshot
tripwire, the normalisation note, the lane audit below). It is a triage label
the roll-up filters and counts on, not an authentication, since the file is the
agent's own.

The **lane audit** is one of those notes. On a predict cell the stamp reads the
cell's `retrieval_log.json` (`fedcourtsai.cell_access`) and adds one `warning`
per kind of logged call that left the cell's lane: a call naming `qp-topics`,
the cert-outcome oracle removed from the agent's tree; a call naming a committed
`predictions/` or `evaluations/` path other than the cell's own run directory
(another predictor's output, an earlier run, a glob over them, or the whole
directory read from git history); and a file tool, shell redirection or `tee`
writing under `data/` or a case `record/` outside that directory, which a path
naming another case or event is, even under the same run id. A file tool's
write of a `.md` or `.json` document into the cell's own run directory is read
for the first two kinds by its target path alone, so the cell's own notes
saying that no `data/qp-topics/` path was read are not a hit; a write anywhere
else or of any other kind of file, and every shell call, are read whole. A fourth kind is
filed under `forecast-exposure` rather than `other`, so its occurrences count
on their own: a call naming where the project's forecasts are published, which
is the public site (`fedcourts.ai`) or this repository by its owner and name,
as a GitHub web, raw-content or API address, an SSH remote and a `gh` call all
spell it. It is read from any call but an MCP one or a subagent's prompt, and
in a hosted search or fetch the repository's name alone also counts. The
project's own User-Agent string, which cites the repository's address, is not
a hit. It sees what a call asked for and never what came back, so a search
worded for something else whose results carry a forecast is shown only by the
cell's own `forecast-exposure` note, which the predict prompt asks for; a hosted search
whose query the engine did not log shows nothing; and a forecast published
anywhere else is outside it. A path named only
to exclude it (`-not -path`, `--exclude`, a `!` glob or an `:(exclude)`
pathspec) does not count, though a search's `-site:` exclusion of the site
still counts as naming it. A search or a fetch counts only for the fourth
kind, and none of the four counts an MCP call, or a
subagent's prompt or a message sent to one (claude's `Agent`/`Task`, codex's
`spawn_agent`, `send_input` and `send_message`). A `grep -v` over output a command already opened does
count, as the evaluate prompt grades it. The log records that a call *named* a
path, not what it returned, and it sees only the captured query slice: a path
past the capture cut, a relative path after a `cd`, a path reached through a
variable or a glob over the hidden name itself (`qp-top*`), a hidden path
named only inside a document a file tool wrote into the cell's own run
directory, a write made by
`cp`, `mv`, `sed -i` or an interpreter, and, on a log captured before the
path-first slice rule the freeze record dates, a file tool's write whose target
sorted behind a long `content` and past the cut, are all missed. Read the note
as a pointer to the transcript, not as a finding of a read. What a call's slice
shows depends on how its engine logs it, so the note is engine-shaped: counts
of it per engine compare logging as much as behaviour.

The **write confinement** note is the other half, and it rests on the tree
rather than the log. Before the agent starts, `run-predict` records every
entry under `data/` and keeps a copy of each file (`fedcourts
record-write-baseline`); the moment the agent stops, `fedcourts
confine-cell-writes` puts the tree back to that baseline everywhere outside the
cell's own `predictions/<predictor_id>/<run_id>/` directory — an added file,
link or directory is removed, a changed or deleted one is restored — before
the hidden trees come back and before anything else reads the tree
(`fedcourtsai.write_confinement`). So a stray write it puts back never reaches
the stamp, `validate`, the cell artifact or the ledger, whatever tool made it.
A run directory named as one joined component (`predictions/<predictor_id>__<run_id>/`) is
the one stray it renames onto the contract path instead of removing, with an
`info` harness note saying so.
Anything put back is one harness note in the cell's `flags.json`, a `warning` listing what
was removed and restored, or a `blocker` naming what could not be put back, in
which case the step fails. The note says what changed, not which call changed
it; the lane audit's write hits and the transcript say that. Like the hide, it
contains a careless write and not a hostile one: a claude or gemini agent runs
as the runner's own user and can reach the baseline too.

The roll-up groups flags by case, event, source and theme. The theme is the
tracked theme a flag cites by `issue` or its message matches in
`src/fedcourtsai/flag_themes.json` (a theme-to-issue map), then the untracked
issue a flag cites, and otherwise the flag's category. So sibling actors'
notes on one event read as one row naming every actor, and a row grouped by
an untracked issue names it beside its notes. An agent flag on a
tracked theme is counted against its issue rather than listed, so a new theme
stands out. A `blocker` and a `normalised` flag are listed whether tracked or
not, and a harness note is never counted as tracked. Nothing checks that a
mapped issue is still open, so retire its theme from the map when the issue
closes. The tally line above the table gives three counts that overlap rather
than partition the total: flags the harness wrote, cells whose malformed file
was normalised (one per file), and flags on tracked themes.

```json
{
  "schema_version": "1.0",
  "case_id": "scotus/99000001",
  "run_id": "20260412T101500Z",
  "role": "predictor",
  "actor_id": "claude-baseline",
  "flags": [
    {
      "category": "data-quality",
      "severity": "warning",
      "message": "The provisioned brief in opposition has empty_text: true, so the opposition is read from the docket entries rather than its text.",
      "event_id": "evt-petition-disposition"
    }
  ]
}
```

## `tooling.json`

Written briefly on **every** run, unlike `flags.json`: a short structured
self-report on the *environment* the cell was given rather than on the data.
Whether it used the corpus-query CLI and base-rate context, which abilities
helped, and what was missing. Rolled up across runs so maintainers can see
whether the corpus tooling earns its keep and where to invest next;
`used_corpus_query` alone is also read per run by `collect`, as the
self-reported side of the run PR's prior-availability note (see
[pipeline.md](pipeline.md)). It is the
agent's own account — subjective, advisory, and never a gate.

```json
{
  "schema_version": "1.0",
  "case_id": "scotus/99000001",
  "run_id": "20260412T101500Z",
  "role": "predictor",
  "actor_id": "claude-baseline",
  "used_corpus_query": true,
  "used_base_rates": true,
  "tools_used": ["fedcourts query", "courtlistener MCP search"],
  "helpful": ["the per-Term salience-band table", "the questions presented"],
  "gaps": ["a per-Term relist hazard cut conditioned on the current count"],
  "notes": "Two MCP citation lookups timed out; the cell proceeded on the snapshot.",
  "tool_manifest": ["courtlistener"]
}
```

**A mis-shaped report fails its cell only where no honest report is left in
it.** `stamp-cell` normalises a `tooling.json` that does not validate before
`validate` runs, as it does a `flags.json`. An unknown key is dropped and its
value quoted in a `[harness]` line appended to `notes`; a list field written as
text is read as one item, or as none when it says "None" and the like; an
envelope field that is missing or not text, and a `role` that is not one, is
filled from the cell's own coordinates. The `[harness]` line always fits whole,
and the agent's own notes are cut to make room where they must be, with the cut
named. Two files are left for `validate` to refuse: one whose
`used_corpus_query` is missing or not a yes or no as the schema reads one
(`collect` reads that field as the cell's own word, so it is never supplied),
and one that is not a JSON object at all.

## What the cell does not write

Part of what a prediction consists of is not the agent's word, and reading the
directory without knowing which part is which invites trusting the wrong half.

- **`usage.json`** — measured token counts and the estimated cost for the cell,
  written by a post-run harness step from the engine log. `model` is the model
  requested and priced; `served_models` is what the engine log names for the
  cell's main-agent calls, so a cell that ran on something else shows, and the
  run PR names each one. The engines differ in how close that value sits to
  the provider: claude's is the model each API response named, gemini's the
  response's own version string (else the model the CLI asked for), and
  codex's the model the CLI addressed, which never shows a provider-side reroute.
  Null means the log named no model: unknown, not a match. On a forward predict
  cell it also carries the docket bracket: `pre_mint_poll`, taken just before the
  cell was minted, and `post_run_poll`, taken after its engine stopped, each with
  `polled_at` (when the fetch began), the docket number polled, and a state.
  `open` means the Court's docket JSON as served carried no disposition the
  forward outcome scan recognises at that moment; it is not proof the event was
  undecided, since the JSON can lag the order or come from a cache, the scan's
  recall is imperfect, and a disposition can land after the poll. `unavailable`
  means the poll could not answer. A `decided` pre-mint poll refuses the cell,
  so it never appears here; a `decided` post-run poll can. Both `open` says the
  whole run ended before the served docket showed a decision, not that the
  order was unpublished: an order list or a press account can precede the
  docket JSON, so leakage is still judged from the retrieval log. A missing
  poll reads as unknown whatever the cell's date, because the usage capture is
  best-effort. A poll that read the docket's proceedings also records, under
  `signals`, whether each increment signal the cell's claims forecast was
  already there — on an application a response request and a referral to the
  full Court, on a petition a CVSG — with the entry date the ingest parser
  reads. It is record-only; the claim scorer reads the pre-mint one to mask an
  increment claim whose signal was on the docket before the cell ran, and the
  boards' `stratify` pass reads the post-run one, where the pre-mint poll read
  the signal absent, to set aside a claim whose signal landed while the cell
  ran
  ([outcome-decomposition.md](outcome-decomposition.md)).
- **`retrieval_log.json`** — the tool-call transcript, captured harness-side
  from the engine's own log: tool names, query slices, and document dates where
  legible. It is the cross-evaluator's leakage evidence precisely because the
  agent does not write it; credential-shaped runs are redacted at capture. Each
  call also states whether capture saw its result at all — `result_capture` is
  `captured` when the log carried the call's result, whether in a paired result
  item or on the call item itself for an engine that settles it there,
  `outcome_only` when the log carried how the call ended but not what it
  returned (every gemini row: its telemetry records the call's success bit, a
  failed call's message and a shell command's non-zero exit, never the payload),
  and `unobserved` when nothing came back to capture or capture found no result
  to pair with the call, with `result_capture_coverage` the log-level share of
  `captured` rows. Read
  it before reading the digests: a null `result_digest` is what a
  captured-but-empty result and a never-captured one both leave behind, so
  "this call surfaced nothing" is a claim only the marker can support. Where a
  result *was* captured, `result_status` says what came back in it — `ok`,
  `error` (the engine's own structural failure marker), or `throttled`, the
  shape the pinned CourtListener MCP server renders an upstream HTTP 429 as. On
  an `outcome_only` row it is read from the logged outcome instead: `error`
  where the engine marked the call failed, `throttled` where that failure's
  message carries the 429 shape, `ok` otherwise — so it can see a refusal the
  server raised as an error, never a throttle note on a successful result.
  `throttled` is the state that changes how the cell reads: the shared daily
  quota turned the call away, so it retrieved nothing and the cell is not
  comparable with a well-fed one. Only a **manifest-tool** call can carry it —
  the text predicate is gated on the tool name, because a builtin's result is
  whatever the agent asked it to read (its own `reasoning.md`, this
  repository's source, another cell's artifacts), and prose about throttling is
  not this cell being refused. A manifest call is recognised by its `mcp`
  prefix: `mcp__<server>__<tool>` as claude and codex spell it, or
  `mcp_<server>_<tool>` as gemini does. A blinded log's respelling,
  `mcp:<server>:<tool>`, is also recognised. Codex's rollout can log one under the
  bare tool name (`search`). Capture renames it to `mcp__<server>__<tool>`
  only where the cell's offered set (`mcp_tools`) allows it. If the item
  records a namespace, the namespace must name an offered server that has
  the tool. If it records none, exactly one offered server must have the
  tool. Otherwise the row keeps its bare name and counts as a builtin. So
  does every bare name in a log whose `mcp_tools` is empty, which happens
  when capture could not resolve the actor's registry entry. Rows captured
  before the rule keep their bare names: the rule runs at capture, not on
  read, so those rows count as builtins and their results were never checked
  for a throttle. `throttled_calls` is the log-level count over
  that same gated set, null where no manifest result was legible, because a
  throttle is only countable where a result or outcome reached the log. Both are floors
  — the predicate is anchored on the server's own rate-limit phrasing, biased
  to miss rather than invent, and baked at parse time, since the raw 429 text is
  digested away one line after it is read and can never be re-examined.
  `call_source` states where the row's *call* was read from. Most rows are
  `transcript_item`: the engine logged a tool-call item and the row is that
  item. A **code-mode** engine is the exception — it is given one freeform
  builtin call and invokes everything from inside the program that call
  carries, both the manifest tools and the engine's own builtins (its shell
  above all), so those invocations emit no item of their own and are lifted out
  of the source into rows marked `code_mode_source`, in source order: a
  manifest one named in the same `mcp__<server>__<tool>` spelling a direct item
  would carry, a builtin one under the name the code-mode surface exposes it
  as. A call written by index is lifted the same way: a quoted name
  (`tools["mcp__<server>__<tool>"](`) under that name, and a computed one
  (`tools[result.name](`, how a program calls a tool it discovered through
  `tool_search`) under the fixed name `code_mode_computed_call`, which says a
  tool was called and not which, so it stays outside the manifest counts,
  which are incomplete for that cell by an amount the row does not bound. A
  `codex-baseline` log whose rows all carry a null `call_source` is
  row-blind — the calls its program made have no rows of their own — and a
  leakage grading formed on it is read as unassessed rather than clean (*The
  leakage exclusion* in `metrics/README.md`).
  A manifest call is the exception where the engine's rollout records it
  settled: Codex writes a completed-item record for each MCP call it
  dispatched, with the call's arguments and its result or error, and such a
  call is a row marked `completed_item`: one per invocation, `captured`, with
  its `result_status` read, `error` included where the engine refused to
  dispatch the call (a tool it would have had to ask approval for). A log that
  carries those rows lifts no manifest call site, since the site and the runs
  of it are the same calls; its builtin and computed sites are lifted as
  before. A log captured before capture read those records carries lifted
  manifest rows in their place.
  A lifted row is always `unobserved`: the freeform call returns one
  combined output for its whole program, and nothing says which part of it
  belongs to a given call. A single call *site* is not a single invocation —
  one inside a loop runs as
  many times as the loop — and the output holds whatever else the program did,
  so reading it under a manifest tool's name would put builtin text through the
  throttle predicate the tool gate keeps it out of. The lift therefore makes
  the *call* visible and claims nothing about its answer. What it counts is
  **call sites in program text**, which is neither a floor nor a bound on
  invocations: a site inside a loop counts once however many times it ran, a
  site in an untaken branch or a comment counts though it never ran, and a call
  reached through an alias is not counted at all. The claim
  it supports is *the program asked for these tools* — enough for
  offered-vs-called, and not an execution trace. The freeform call keeps
  its own row beside them, so a count over all rows counts both the wrapping
  call and the calls it made; gate on the MCP spelling to separate them.
  Because every lifted row is unobserved, a code-mode cell reads low on
  `result_capture_coverage` **by construction** — the more of its work such a
  cell does inside programs the lower the rate goes, whatever capture managed
  to see. That is the honest answer to what the rate asks (what share of this
  cell's calls could a reader see an answer for), so the whole-log rate is the
  one to compare. What does not carry across engines is reading it as *capture
  quality*: for a program-driven cell it is dominated by call shape, and the
  quantity that separates such a cell from one calling the same tools as items
  is its **`transcript_item` share**, which belongs beside the rate rather
  than in place of its denominator. Restricting the rate to `transcript_item`
  rows measures something else — whether the engine's log paired an output to
  each item it emitted — and returns a code-mode cell to 1.0 over its program
  wrappers alone, which is the reading the whole-log denominator forecloses.
  `call_source` is the one field the blinding mask **drops** rather than
  staging, because naming a row as lifted names the engine that lifts — so
  unlike the two markers below it never reaches a grader at all. The
  evaluate prompt instructs the judge to read `result_capture` before
  weighing any absence in a staged log — an `unobserved` call is graded on
  its query, never credited as having returned nothing — and to read a
  `result_status` of `unobserved` as the same capture fact restated. The
  marker also serves a maintainer and is available to the tool-usage rollup,
  which does not read it (the rollup does read `result_status`).
  Both reach an evaluator's information set unmasked, which is
  recorded as a masking-surface entry in
  [freeze-record.md](freeze-record.md).
  `self_provisioned_fetches` is the log's third summary and the one about the
  *guaranteed-common input*: how many of its calls **reached outside** the
  provisioned `record/documents/` set for a **court filing** — a row carrying a
  filing-document URL (the Court's own `DocketPDF` tree, or RECAP's document
  store) through a tool that could have fetched with it — a dedicated fetch
  tool, or a **manifest** tool, on their own; a shell call only where its
  command names an HTTP client; and never a search, in either the engine's
  vocabulary or the manifest's. The provisioned
  document set is what every predictor in a fan-out is guaranteed to share, so
  a cell that repairs a gap in it by live fetch and a cell that cannot have not
  reasoned from one information set — and nothing else records the split, since
  the fetch marks the log and not the prediction. **Descriptive only**: no
  score, rank key or exclusion reads it; the leaderboard counts each figure's
  cells by it and reads a paired figure over the events on which no engine's
  log shows such a fetch ([metrics/README.md](../metrics/README.md)). It is a
  **reach, not an acquisition** — the row is
  the call, and whether anything came back is `result_status`'s business, which
  on a shell row is the engine's own failure marker rather than a read of the
  payload, so a refused fetch counts and moved no information set. It does not
  say the record was short what was fetched either, because the manifest that could say so is thrown away with the
  runner and names document *kinds* where a row names a URL, so a re-fetch of a
  provisioned filing counts the same as a recovery; read a non-zero count
  beside the cell's own `flags.json`, which is where a predictor that noticed a
  gap says so. A floor with four known holes, and an **engine-shaped**
  one, which binds exactly where the reading is a comparison: a call that left
  no row is absent, a URL past the row's query cut is unseen, a hosted web
  search carrying a bare URL is not a fetch, and, on a log captured before the
  slice rule the freeze record dates, a prompted fetch kept only its *prompt*
  and so is unmatchable there. The fourth applies only to such logs. The holes
  do not share a sign, so the residual cannot be signed either. The fourth is a
  **capture** matter rather than a limit of the predicate: under the slice
  rule, a call carrying both a `url` and a `prompt`, and no key capture ranks
  ahead of `prompt`, keeps the URL first and the prompt after it, inside the
  same 500-character cut, so the slice names the address the cell asked for
  and still carries the instruction the leakage grading reads a fetch's
  *intent* from; a long prompt loses its tail, never the target. Every other
  call keeps the first params key capture finds, and a call carrying none of
  them is kept as its whole params object with its path key (`file_path`,
  `path`, `absolute_path`, `notebook_path`, `dir_path`) first and the rest in
  sorted order, so a long write keeps its target inside the cut. Excluded on other
  grounds are the tools that can only have written the URL down — a file write,
  read or search — and a shell row naming no HTTP client, which is what a patch
  applying the cell's own note about a *failed* fetch looks like. Unlike the two
  summaries above it is **baked at capture** and never re-derived, so a committed
  log reads back exactly as written; a null is unasked rather than zero. It is
  also the second field the blinding mask **drops** rather than staging, beside
  `call_source` and for the same reason: what a fetch leaves in a query slice
  depends on how an engine spells its tools, so the count is engine-shaped by
  construction, and the grading reads the rows rather than any summary over
  them. So it never reaches an evaluator, and the staged file's field set is
  exactly what it was.
  `corpus_service` is the one corpus-use reading that does not come from the
  engine's transcript: the `/v1/query` and `/v1/open-events` requests the
  cell's corpus sidecar logged, each with how many it answered 200, counted
  off the sidecar's request log by the capture step after the agent finished.
  The sidecar answers every engine's `fedcourts query` alike, so a cell whose
  transcript holds a well-formed query and whose count is zero sent nothing
  the service received. **Descriptive only**: no score or rank key reads it.
  The log sits in the cell's workspace, where the agent could alter it; a
  request line carries only the route constant and the status, and only a line
  in that shape is counted. The blinding mask drops it on the same ground as
  `self_provisioned_fetches`. Null where no sidecar log was read: a job with no
  sidecar, a log that was missing, or a record written before the field.
- **`attempt.json`** — the durable fact that a cell ran and produced no usable
  prediction, written by the `collect` job, which is the only observer of that.
  One path removes a committed one: the `include-failed-attempts` widening on
  run-repair's `merits-phantom-removal` pass, which deletes attempt records
  along with the phantom merits event they document spend against, and is off
  unless a dispatch asks for it ([pipeline.md](pipeline.md)).
- **`process_version`** on `prediction.json` — stamped by `fedcourts
  stamp-cell` from the prompt-template bytes and the resolved configuration in
  force at run time. Anything an agent puts there is overwritten. The `digest`
  is the identity that the frozen partition keys on; the `label` beside it is
  human-readable sugar and never a partition key. See
  [process-version.md](process-version.md).
- **`context`** on `prediction.json` — the `PredictionContext` block: the
  cell's mode, the cutoff it was placed at (the replay cutoff on a replay cell,
  the declared moment on a forward one; null where nothing placed it, as in the
  cert-baseline example above — and distinct from `decided_before`, the replay
  clock beside it, which records the **October Term** the cell anchors statpack
  rows behind and is what it was handed as `DECIDED_BEFORE`; the `cutoff` is
  the day-level retrieval boundary, and on a dated replay cell it is what
  `REPLAY_CUTOFF` carries), **which rule bounded the entries inside that
  cutoff** (`cut_kind`, with `cut_anchor_index` beside it), and the
  conditioning state frozen at provisioning: the
  salience band (or, where the active scorer's segment leaves the row out, a null
  band with the reason in `band_refused`, `"outside-segment"`; null wherever no
  such refusal happened, an unobservable or application docket included), the distribution count and CVSG date as at that cutoff (as at
  the snapshot where there is none), the Term, the dockets the payload links as `Vide` (`vide_links`), whether the docket puts its filings on paper only under Rule 34.6, so nothing is posted to stage (`paper_only_filings`), what the contact scrub withheld from the staged snapshot (`snapshot_contact_scrub`: the self-represented sides it keyed on, empty where it did not run, and the blocks and values it replaced), on a cert cell that froze a band the skill anchor pooled at placement (`cert_anchor`: the risk-set rate over the frozen band, version and Term, the statpack build it was pooled from and the lookback window; null on a cell of any other stage, on a cert cell that froze no band, and where no statpack was readable), on a predict cell of any stage the statpack build it was placed against (`statpack_digest`, the digest of the `metrics/statpack.json` checked out at placement, so a judge grading after a refresh can rebuild the pack the predictor read with `fedcourts statpack-at`; read by no scoring surface; null on an evaluate cell and where no statpack was readable), and — on an
  application cell only — the interim escalation trio on the same footing. Written by provisioning and copied on by the stamp. It
  matters that it is harness-owned more than most: the band a cell is scored
  against only ever strengthens, so a band re-derived at evaluation would
  condition a forecast's baseline on its own future — and the `mode` is a
  scoring input in its own right, since a forward claim the record contradicts
  voids the cell (the forward-claim exclusion, `metrics/README.md`). The cutoff
  and the run date are two clocks, and the gap between them is a real quantity:
  a cell may be placed weeks before the day it ran, which
  `integrity.context_lag_days` measures and a figure pooling placed forward
  cells owes. Note especially that the gap says nothing about the snapshot
  being stale — a `truncated` cell's `snapshot_date` *is* its cutoff, so it
  dates the moment rather than the pull the payload was reconstructed from.

  **`snapshot_uptake` is whether the cell *said* it opened the snapshot.**
  Copying the provisioned conditioning onto a prediction reads as an assertion
  that the forecast was formed from it, and the cell's `input_snapshot` is the
  only record of whether it was. So the stamp compares them, both sides
  normalized to the provisioned file's day. `read` is agreement — a self-report,
  never verified uptake, since nothing here watches the cell open a file.
  `unread` is a cell that reported no snapshot, or named a different one, while
  the provisioned file sat on disk; it also gets a harness `flags.json` note, so
  the disagreement reaches the run PR rather than only the artifact. Null where
  the stamp could not judge: a record written before the comparison existed, or
  a re-stamp away from the runner with no `record/` beside it.

  The field is one value for both of those misses, and deliberately: what it
  records is that the cell did not report reading the baseline, which is a
  single fact. The **note** is where they are told apart, because only one of
  them is diagnosable from a run PR body. A cell that named another day's file
  opened something and mis-stated which, and the note says no more than that,
  beside the provisioned file it names either way. A cell that named no file at
  all is reporting that it found none — and on a prediction that exists that
  cannot be a provisioning outage, since a cell whose record did not land
  complete is refused before any engine starts. There the note adds the
  event-level `record/` path a cell reaching one directory too deep would have
  probed, spelled from the case down like the file beside it, and rules
  provisioning out in terms. Which of the two a cell gets is inferred from the
  shape of the string it wrote, so the split errs toward the weaker reading.

  **It reports; it masks nothing.** The conditioning beside it is what
  provisioning derived and offered, and that is a fact about the record whatever
  a given cell did with it — so every scoring surface reads the block exactly as
  it did before the field existed, and a reader wanting the cell's own
  information set reads the two together. Degrading the block instead would cost
  twice over. `band` and `salience_version` reach the cell through
  `record/context.json`, a **different** file the prompt tells it to read, so
  `input_snapshot` is no evidence about them at all; and they are the population
  label the evaluator prices the cell against, so nulling them would move it to
  the `terminal` basis — the band re-derived at evaluation from the corpus
  row — and score a forward cell against a baseline conditioned on its own
  future. Clearing the payload signals would be the same mistake one step down:
  it would make the increment claims unresolvable on the predictor's own
  conduct, and the availability mask is a property of the record, never of the
  predictor ([outcome-decomposition.md](outcome-decomposition.md)).

  **`cert_amicus_briefs` is written twice, and `cert_amicus_line` is frozen
  beside it.** On a Term-form docket provisioning counts the cert-stage amicus
  briefs on the snapshot it places and writes the count into
  `record/context.json`, where the cell reads it. Where the cell also froze a
  cert anchor and `metrics/amicus-line.json` is readable, provisioning freezes
  `cert_amicus_line` there too: the amicus-adjusted reference forecast for the
  cell's arm of its band (`rule`, `rate`, `basis`, `arm`, `arm_resolved`,
  `fit_digest`), which the cell also reads. The stamp then counts the briefs
  again in the provisioned snapshot file and records its own count, so the
  committed value does not rest on what the context file held after the
  agent ran. The count is null on an application docket; where the snapshot
  disclosed no proceedings; on a re-stamp with no snapshot file beside it; and
  on every prediction stamped before the field existed. `cert_amicus_line` is
  a claim like `cert_anchor`: the evaluator stamp copies its rate to the grading's `amicus_line_rate` only where it
  re-pools from the committed fit, and the amicus-adjusted reference line
  (`metrics/README.md`) reads that. No skill is scored against it.

  **`cut_kind` is the boundary, and the cutoff on its own is not.** A date
  cannot express the interim arrival moment: an application is submitted,
  referred, responded to and sometimes disposed of inside one day, so a cutoff
  set to the day after the arrival necessarily admits the docket's own
  disposition. On that moment the snapshot therefore stops at **the entry that
  opened the event** — `cut_kind` `arrival-position`, with `cut_anchor_index`
  recording where that entry sat in the list the cut was taken over — and the
  opening day's later entries are outside the cell's information set although
  `cutoff` admits their date. Every other moment records `date`, the plain rule.
  Two consequences travel with the field. The replay **leakage clock** reads it
  rather than the cutoff alone, since material inside the cutoff's day may sit
  outside the boundary. And a row whose opening entry cannot be located in its
  snapshot is **refused rather than provisioned on the date rule** — a published
  membership rule, counted by `fedcourts arrival-cut-ledger` and split there by
  resolution status and same-day disposition, because unanchorable, terse and
  summarily-disposed-of are a plausible single shape and a rule dropping rows
  correlated with the outcome has to be measured rather than assumed harmless.

## What the prediction is then scored against

An evaluate cell runs once the event resolves and writes one pair of files per
predictor it scores, under
`events/<event_id>/evaluations/<evaluator_id>/<predictor_id>/<run_id>/`, plus
one `retrieval.md`, one `tooling.json`, and an optional `flags.json` for the
cell as a whole, a level above at `evaluations/<evaluator_id>/<run_id>/`. A
judge that copies `retrieval.md` and `tooling.json` into each predictor's
directory instead has them moved up by `stamp-cell` when every copy agrees, and
left in place with a warning when they differ; either way a harness note lands
in the cell's flags (`stamp-cell` in [cli.md](cli.md)). The step settles a cell
as it is stamped, not the ledger, so some committed gradings hold a copy under
each predictor and none at the cell level; the readers that look at the cell
level (the run-ops tooling digest and the run PR's corpus-use cross-check) find
no self-report for those cells. This is the short version;
`metrics/README.md` is the authority on what any of these numbers may be
claimed to show.

The evaluator never sees that layout while it works. It grades **blind**: the
harness stages each predictor's latest prediction under an opaque alias with its
identity masked (`fedcourtsai.blinding`), the evaluator reads those and keys its
output on the alias, and a post-run step renames the directories onto the real
predictor ids before the stamp. The committed layout above is what un-aliasing
produces, plus the cell's `blinding.json`: per file, how many aliases the
harness rewrote to which predictor id, and which identity terms the judge's own
text already named before it did. The judge was staged text with every such
name redacted, so a non-empty `names_present` is a name the judge wrote itself,
and the stamp says so in the cell's `flags.json`. Read the term and file before
reading it as a broken blind: a family word in its ordinary sense (`codex` for a
manuscript) counts too, and so does the judge's own family word, since only its
id, engine, model, cell account and vendor-named tools are left out. What a
blinded grade may be read as is in
[outcome-decomposition.md](outcome-decomposition.md); which files are staged and
which are dropped is in [cli.md](cli.md), under
`provision-blinded-predictions`. Briefly: a candidate's
`usage.json`, `tooling.json`, and `flags.json` are not staged at all, so a
predictor's own leakage disclosure reaches the grader only where it also made it
in prose.

- **`evaluation.json`** (the `Evaluation` model) — `correct` (did the
  prediction name the right label on the stage's own axis: the disposition at
  cert and interim, the judgment at merits), `brier_score` on the stage's
  binary, `judgment_correct` on a merits cell only, `vote_accuracy` over the
  Justices both sides name — also on a merits cell only, since that is the one
  stage whose votes are scored at all and an individual cert vote never is
  (`docs/decision-model.md`), and only against a complete vote record; the
  leaderboard's vote mean recomputes its own whole-bench figure rather than
  averaging this field — `reasoning_quality`, a structured `leakage`
  assessment over the harness-captured retrieval log, and the evaluator's own
  independent `big_case` read. `correct`, `claim_scores`,
  `base_rate_salience_version`, `prediction_run_id` (which prediction run this
  record graded — the anchor every scoring join resolves first, so a later
  re-prediction cannot re-point a standing grading), and `process_version` are
  the harness's, never the evaluator's word — as is the whole skill record of `brier_score`,
  `segment_base_rate`, and `brier_skill_score` on the two stages whose pool the
  harness computes (below), on a cert cell from `proc-v9` on whose
  prediction froze a band, and on a cert cell from `proc-v17` on whose
  prediction froze none (the terminal fallback), which leaves `brier_score`
  the evaluator's only on an earlier label's cert cell. `correct` takes no such exemption: a label comparison needs no
  pooled baseline and so no band judgment, so it is stamped on every stage, and
  null wherever the prediction or the outcome it compares was unreadable.
  `semantic_grades` is the counterpart of the prediction's `semantic_claims`
  above: written on a **merits** cell, one ordinal grade per declared claim, and
  null on every other stage. The cell is handed its case's majority opinion at
  `record/opinion/` wherever the corpus holds one, but coverage is a rounding
  error against the granted slice, so essentially every grade it carries today
  is `not-addressed` — the availability mask, a property of the record — with
  `mask_ground` naming which of the mask's three grounds applied, and no census
  publishes. It is the one *claim-family* block that
  could never be the harness's word, unlike `claim_scores`, since resolving a
  semantic claim needs a reader; that is why inter-grader agreement is what a
  published grade would have to travel with.
  `predicted_reasoning_quality` grades `predicted_reasoning.md` alone, 0–1,
  with `predicted_reasoning_review` listing the central claims it rests on (or,
  beside a null grade, the record's ground for it). It is registered with
  `proc-v16`: every evaluation stamped under it carries the grade, or a null
  with its ground, for each candidate that has a forecast document, on every
  stage. Evaluations stamped earlier carry none. A prediction slice's
  evaluations carry it from the slice's own floor label (`ai-watchlist-v1`). The
  `forecast-document-grades` board rolls it up per judge (*Grading the
  forecast document, design* in `docs/outcome-decomposition.md`).
- **`evaluation.md`** — free-form: what the prediction got right or wrong and
  why, what drove the `reasoning_quality` score, and a **Predicted reasoning**
  section on what drove the forecast document's grade.

Four things are worth knowing when reading a scored cell — one per stage, plus
who writes the baseline on each:

- **A cert cell** carries `segment_base_rate` where one is derivable: its
  frozen salience band's grant rate, pooled over Terms strictly before the
  case's and bounded by `salience.base_rate_lookback_terms` (shipped at ten,
  matched to what the statpack's Term table renders). `base_rate_basis` records
  which population it was taken over — `risk_set` for every petition that ever
  *reached* the frozen band, which is the population a live cell was in, or
  `terminal` for those that *ended* in a band re-derived now, the fallback
  where **no band was frozen at all**. The two run several-fold apart in the weak
  bands, so a skill number means something only within one basis, and both it and
  `brier_skill_score` are omitted where no band, no prior-Term rate, or no
  matching salience version exists — the last of those is an omission and never
  a relabel to `terminal`, which would pair a risk-set population with a
  terminal rate, and which the stamp and `validate` refuse outright wherever
  the scored prediction froze a band at all (from `proc-v9` the stamp owns such
  a record and overwrites the relabel instead). A recorded `risk_set` basis must
  arrive with the `base_rate_salience_version` its band was read under: the
  stamp fails the cell where that does not resolve, and `validate`'s
  `base_rate_basis_carries_version` holds both rules over the ledger. Who
  writes it depends on the grading's process label. From `proc-v9` on, where
  the scored prediction froze a band, `stamp-cell` writes the rate, the Brier,
  the skill and both halves of the basis from the scorer's own pooler, and
  records the statpack build in `base_rate_statpack_digest` and the window in
  `base_rate_lookback_terms`. From `proc-v15` on, where the scored prediction's
  context carries a `cert_anchor`, those three are copied from it rather than
  pooled from the statpack checked out at grading, so a metrics refresh
  between forecast and grading does not move the anchor — once the stamp has
  verified it: it must name the newest revision of `metrics/statpack.json`
  committed at or before the predict cell's run id, record the lookback
  window `config/tracking.yaml` names at that commit, and re-pool to the
  frozen rate, or the anchor and skill are cleared with a warning
  (`docs/process-version.md` states the trust boundary). Where the anchor
  was copied and the context also froze a `cert_amicus_line`, the stamp writes
  its rate to `amicus_line_rate` once it re-pools from the
  `metrics/amicus-line.json` committed at or before the same run id, and
  leaves the field null with a warning otherwise; no skill is taken against
  it. A context with no `cert_anchor` pools the statpack checked out at
  grading. A cert cell whose prediction froze no band takes the terminal
  fallback, and from `proc-v17` on the stamp writes that record too:
  `pipeline.base_rates.terminal_base_rate` over the band, salience version
  and Term in the evaluate cell's own provisioned `record/context.json`
  (built from the decided docket, so its band is the terminal one), at the
  terminal rate, with `base_rate_basis: terminal`, its version, the build and
  the window, all nulled together where the pool is empty. Before `proc-v9`,
  and on the terminal fallback before `proc-v17`, the evaluator transcribes
  the rate from `metrics/statpack.md`.
- **An interim cell's baseline is registered and wired** — the statpack interim
  section's substantive grant rate pooled over application Terms strictly before
  the case's own — but it is no band product either, so `base_rate_basis` and
  `base_rate_salience_version` stay null there exactly as they do on a merits
  cell, keyed on the stage rather than on whether a band happens to be frozen.
  `segment_base_rate` and `brier_skill_score` are both cleared below the pool's
  own floor (`INTERIM_BASE_RATE_MIN_RESOLVED`).
- **A merits cell's baseline is registered and scored** — the statpack's
  pooled strictly-prior disturbed rate (its cohort guarded label-independently
  against cert-order-dated judgments), keyed on the grant Term and returning
  nothing below a stated minimum of parsed judgments — feeding both the cell's
  `brier_skill_score` and the claim block's difference form.
- **On both pooled stages the whole skill record is the harness's, not the
  evaluator's.** `stamp-cell --role evaluator` writes `brier_score` —
  recomputed as `(probability - actual_granted)**2` from the scored
  prediction's committed probability and the committed outcome —
  `segment_base_rate`, and the `brier_skill_score` derived from those two,
  exactly as it writes `claim_scores`, and clears each where it cannot compute
  it, so a hand-written number never survives. All three off one set of
  committed artifacts is what makes the ratio *verifiable*: stamping the
  denominator over an agent-written numerator would reproduce from the record
  and still be wrong. It clears `base_rate_basis` and
  `base_rate_salience_version` there too, which is what makes their null
  structural rather than a rule an evaluator has to honour. The cert numbers
  are the evaluator's only before `proc-v9`, and on the terminal fallback
  before `proc-v17`, where the registered reading had the evaluator choose
  which band population the rate is taken over. The evaluate prompt says the same
  thing from the agent's side for the pooled **pair**: on those two stages it
  writes neither field and reads the stamped values, so `evaluation.md`'s prose
  about the rate and the skill describes the harness's numbers. The prompt still
  has the agent compute the **Brier** itself, so a merits or interim
  `evaluation.md` may narrate a number its own `evaluation.json` does not carry
  — the stamp overwrites the field either way, and says so with a `::warning::`
  in the run log where the two disagree. Reading a pooled-stage cell, the JSON
  is the record.

An evaluation of the cert prediction above, had that petition been denied
without a further relist. Its `process_version` stamp is omitted for brevity,
as on the predictions above:

```json
{
  "schema_version": "1.0",
  "case_id": "scotus/99000001",
  "event_id": "evt-petition-disposition",
  "predictor_id": "claude-baseline",
  "evaluator_id": "claude-judge",
  "engine": "claude-code",
  "model": "claude-fable-5",
  "run_id": "20260620T090200Z",
  "prediction_run_id": "20260412T101500Z",
  "created_at": "2026-06-20T09:11:33Z",
  "correct": 1,
  "brier_score": 0.0025,
  "reasoning_quality": 0.7,
  "leakage_suspected": false,
  "leakage": {
    "mode": "forward",
    "retrieved_outcome_material": false,
    "influenced_prediction": "not_applicable",
    "notes": "Predicted while the petition was pending; no post-event material in the log."
  },
  "big_case": {
    "evaluator_score": 0.3,
    "notes": "Fact-bound preemption question with no federal party."
  },
  "segment_base_rate": 0.067,
  "base_rate_basis": "risk_set",
  "base_rate_salience_version": "sal-v10",
  "brier_skill_score": 0.443,
  "claim_scores": {
    "declared_set_version": "cert-v2",
    "claims": [
      {"claim_id": "disposition", "probability": 0.05, "baseline": 0.067,
       "outcome": 0, "score": 0.001989},
      {"claim_id": "relist-increment", "probability": 0.35, "baseline": null,
       "outcome": 0, "score": null},
      {"claim_id": "cvsg-increment", "probability": 0.08, "baseline": null,
       "outcome": 0, "score": null},
      {"claim_id": "summary-disposition-route", "probability": 0.30, "baseline": 0.354,
       "outcome": null, "score": null},
      {"claim_id": "dissent-from-denial", "probability": 0.04, "baseline": null,
       "outcome": 0, "score": null}
    ],
    "total": 0.001989,
    "floor": 0.0,
    "lift": 0.001989
  },
  "notes_doc": "evaluation.md"
}
```

Read that block with four things in view. The cell priced the petition below
its band's prior-Term rate and the petition was denied, so the skill score and
the scored claim both come out positive. The skill score is violently unstable
at a rate this low, because its denominator is the baseline's own Brier: this
same cell reads about −7 scored against the terminal basis instead of the
risk-set one, and about −4 had the forecast been 0.15 rather than 0.05. A
single cell's skill figure is illustrative only — never a rank signal, and
never comparable across bases. The `floor` of 0.0 beside the total prices
*baseline-restating and nothing else*: base-rate drift and
baseline estimation error stay unpriced, so a positive total is not by itself
skill. The total covers **one of the five declared claims**, and the other four
go unscored for two different reasons. Three carry a null baseline, because the
committed statpack publishes no cut that supports a strictly-prior,
properly-conditioned rate for them, and an absent baseline is preferred to an
invented one — which makes this total incomparable with a block where more of
them scored. The fourth, the route claim, carries a baseline but a null
`outcome`: the petition was denied, so the claim is vacuously masked. That
asymmetry is the point — a baseline is a property of the frozen conditioning,
an outcome a property of the record, and either can be missing on its own.

Nothing about a single cell is a performance claim. What may be said from a set
of these numbers, and over which strata, is `metrics/README.md`'s subject; how
a claim total may be published is
[outcome-decomposition.md](outcome-decomposition.md)'s.
