# Process versioning: which predictions count toward the headline

Predictions committed during the shakedown are real, timestamped
forward calls — irreplaceable forward-stratum data — but they ran under a process
still being corrected. The headline metrics must reflect only a **blessed**
process, counted inside its own **counting window**, without deleting the
shakedown runs (a wipe reads as hiding
results, not rigor). This is the same doctrine as [`sal-v4`](salience.md): a
process change is a **new version**, never an in-place edit, so any past ranking
always replays against the process that produced it.

## What a "process" is, and how it is identified

The process behind one predictor cell is its **prompt template plus the resolved
configuration it ran under** — the engine, the resolved model (the registry
override, else the engine default), the pinned MCP tool manifest, and the
engine's retrieval surface (what a cell can reach beyond the snapshot: the open
web, and for codex the subprocess-network grant). A cell that can reach the open
web answers from a different information set than one that cannot, so the
surface is a process input as much as the model is. The harness stamps each
`prediction.json` / `evaluation.json` with a `ProcessVersion` carrying:

- **`digest`** — a `sha256:` content hash of exactly those inputs (the prompt file
  bytes plus the canonical resolved config). This is the identity that matters:
  the frozen/shakedown partition keys on the digest, so a silent prompt or config
  change is automatically a distinct version. Two predictors that share a prompt
  but differ in model are different processes — different digests.
- **`label`** — a human-readable name (`proc-v1`), sugar for a digest. Never the
  partition key: two different processes cannot hide behind one label, because
  the digest gives them away.
- **`pipeline_sha`** — the checkout commit, as provenance only. It is deliberately
  **not** part of the digest: the commit changes on every unrelated pipeline edit,
  and folding it in would break the frozen set every time predict/evaluate resume
  at a newer HEAD. The digest captures what *defines* the process; the sha records
  which commit *ran* it.
- **`stamped_at`** — when the harness stamped the cell (UTC, timezone-aware).
  Provenance, and — with the digest — the frozen/alpha partition's time key:
  the digest says *which* process ran, the stamp says whether it ran inside
  that digest's counting window. The runner clock is the witness that a run
  postdated the commitment — acceptable because the agent cannot write this
  field, and bounded independently by the workflow run's own timestamps and
  the data commit's date on `main`. A naive value has no defined order
  against the instant and reads as pre-freeze.

The digest excludes documentation that does not change behaviour — the actor's
`description` and the MCP manifest `description` are comments, not process inputs,
so editing one does not re-version anything.

**The prompt template is the only instruction file a cell reads.** The digest
records what a cell was told only while the template is all it was told, so
nothing else that instructs it may sit outside the hash. The kickoff line each
engine receives names the actor's own template and no other file, the template
names no other instruction file, and every job that starts an engine in a
checkout takes the repository's development instructions (`AGENTS.md`,
`CLAUDE.md` and the `.claude/` reviewer subagents, which Claude Code and Codex
would otherwise load from the tree on their own) out of the tree before the engine starts. Each template carries a
short *Cell contract* section instead, so the rules a cell keeps from the
development instructions — its lane, the harness-owned fields, the leakage
clock, `flags.json` as the channel, validation — are hashed with the rest of
the template. `tests/test_cell_instructions.py` holds all three, over the
name set the `data/` path jail refuses (`collect.AGENT_CONTEXT_FILENAMES`).

### Harness code is outside the digest, and one case of that has teeth

Everything the harness *does* around the agent rides `pipeline_sha`, not the
digest — deliberately, since otherwise the frozen set would break on every
unrelated pipeline edit. Usually that is harmless: a change to how usage is
totalled or how a log is captured does not change what the agent was answering
from.

The web search sidecar (`fedcourtsai.web_search`) sits on both sides of that
line. Its manifest entry is in the digest: the server id, the pinned library,
the module and the tool list are canonical config of every actor that lists
it, so giving an actor the tool or taking it away moves that actor's digest.
What the server *does* is harness code and is not: the request it sends the
search provider, the provider itself, the result and snippet caps, the
per-cell search budget, the date bound a replay cell is held to and the
annotations the tool advertises (which decide whether a headless engine runs
it unasked) all change
what a cell can read under an unchanged digest. A change to any of them is
registered as a harness boundary (`fedcourts register-boundary`) with a
freeze-record entry, and where it changes what the prompt says of the tool,
the prompt edit moves the digests on its own.

**Blind grading is the exception worth naming.** The evaluate cell stages each
prediction under an opaque alias with its identity masked
(`fedcourtsai.blinding`, `docs/outcome-decomposition.md`), and *what gets masked*
is a property of that code, not of the prompt or the registry. So changing the
masking surface — staging a file that was dropped, dropping one that was staged,
widening or narrowing the scrub — changes the evaluator's **information set**
under an unchanged digest. Two evaluations can carry the same digest and have
been formed from different inputs, which is exactly what the digest exists to
rule out. What the harness takes *off* disk counts identically: the cell hides
the committed `predictions/` and `evaluations/` trees for the duration of the
run (`fedcourts hide-cell-record`) and deletes the labeling oracle beside them,
so which directories those steps name — and whether they run at all — move the
information set the same way the mask does.

The discipline that follows, since the mechanism cannot enforce it: treat a
change to the masking surface as a process change even though nothing
re-versions. Land it with the prompt edit that describes it — the prompt bytes
*are* hashed, so a masking change stated in the prompt moves every evaluator
digest and the boundary becomes visible in the data. A masking change made
silently, without a prompt edit, leaves no boundary at all and is the one shape
to avoid; if it is unavoidable, it belongs in a `label` bump and in the freeze
record, not in a commit message alone.

One case the discipline does **not** cover, because it is not a code edit at
all: the scrub reads the live registries and one candidate is staged per
registered predictor, so **adding or retiring a predictor changes every
evaluator's information set** — a different scrub-term set and a different number
of candidates — while moving no evaluator digest, since an evaluator's canonical
config carries no predictor list. For the evaluators that is a routine
operation with no boundary behind it; for counting, a new predictor id opens a
counting window of its own, pooled into its own record on every board (*Pooled
by default*). Until the masking surface is folded into the evaluator's canonical
config (which would make it a partition key rather than an honour system), a
registry change that alters the candidate set belongs in the freeze record
([freeze-record.md](freeze-record.md)) beside the masking changes.

The **scoring baseline** is a third member of this list, and one of two with
no data-visible boundary at all. Skill numbers are computed against the
salience-band base rates, and the lookback window that builds them
(`base_rate_lookback_terms` in `config/tracking.yaml`) sits in no actor's
canonical config and is recorded in no artifact field except beside a
harness-stamped cert anchor (`base_rate_lookback_terms` on the evaluation) —
moving it re-bases
every forward skill number and every backtest per-band skill at once, under
unchanged digests. **Who** computes a scored number sits outside the digest for
the same reason — and the rule covers the numerator as well as the baseline it
is scored against: on the merits and interim stages the rate, the Brier, and
the skill over them are all stamped from harness code rather than computed by
the evaluator (on the trial stage the Brier is stamped the same way and the
rate and the skill are cleared, since the stage registers no rate), and on **every** stage so is `correct` — the accuracy column's
per-cell bit, which needs no pooled baseline and so takes no cert exemption.
The cert stage's own record changes author at a label rather than a digest:
`HARNESS_CERT_ANCHOR_FROM` in `process_version.py` names `proc-v9`, so the
commit that sets `CURRENT_PROCESS_LABEL` to that label also switches a
frozen-band cert grading's rate, Brier and skill from the evaluator's
transcription to the stamp, and its freeze-record entry says so.
`FINER_INTERIM_READING_FROM` names `proc-v17` the same way, but keyed on the **scored
prediction's** label rather than the grading's: an interim cell whose
prediction was stamped under it is scored on the finer interim reading
(`Outcome.interim_granted` and the statpack's finer pool), because the predict
prompt it answered stated that target, and an earlier cell keeps the
registered reading through any re-grade.
`HARNESS_TERMINAL_ANCHOR_FROM` names `proc-v17` the same way for the cert
grading whose scored prediction froze no band: from that label the stamp
pools its terminal-fallback anchor over the terminal band in the evaluate
cell's own provisioned `record/context.json` instead of taking the
evaluator's transcription of `metrics/statpack.md`. That record is
agent-reachable like the predict cell's, and the stamp reads it as it reads
the predict cell's `band`: the provisioned value, not a verified one.
`PINNED_CERT_ANCHOR_FROM` names `proc-v15` the same way: from that label a
grading whose scored prediction froze an anchor at provisioning
(`context.cert_anchor`) stamps that anchor, pooled over the statpack in force
when the forecast was placed, instead of pooling the statpack checked out at
grading, once the stamp has verified it. The trust boundary is the cell's
workspace: `record/context.json` is reachable from it, so the conditioning it
carries — `band`, `salience_version` and `cert_anchor` alike — is
agent-reachable, and the stamp verifies `cert_anchor` against inputs the agent
cannot touch: the predict cell's harness-minted run id (the UTC timestamp its
ledger directory is named with, minted before the cell is provisioned, never
the document's own `created_at`, which is stamped after the agent runs), the
first-parent history of `metrics/statpack.json` on `main`, and
`config/tracking.yaml` as committed. The history is a bare clone of `main` the
evaluate workflow makes after the agent's step, so nothing the agent does to
its checkout reaches it. The anchor must name the build in force on `main` at
that run id — the newest first-parent landing of the statpack at or before it,
dated by the landing commit, so a refresh merged through a branch counts from
its merge — record the `salience.base_rate_lookback_terms` committed at that
build's commit, and carry the rate that build pools to over the scored context;
another window or another rate is refused, the anchor and skill are cleared
with a warning, and the stamp's summary counts the refusals. Two builds that
publish identical figures share a digest and so count as one build. A cell
checks out the commit its run was triggered on *before* the plan job mints the
run id, so a refresh landing between the two leaves the cell's honest anchor
naming the build that refresh replaced. That one earlier build is accepted
too, where the build in force landed within `CHECKOUT_SLACK` (six hours, sized
from the measured trigger-to-mint gap, in
`src/fedcourtsai/statpack_history.py`) before the bound; any older build is
refused. The label therefore covers two readings: under `proc-v15` and later, a grading
of a cell provisioned without `cert_anchor` — placed before provisioning wrote
the record, or with no readable statpack — still pools the statpack checked
out at grading, and the grading's `base_rate_statpack_digest` names whichever
build it read. A change there moves how a number was produced without moving
any actor's digest, and belongs in the freeze record beside the window. This is
the standard's own trigger case rather than an aside: the same prompt, the same
definition, the same digest, a different author for the number. The
quantity itself is unchanged in every such move — the harness computes what the
prompt defined — which is exactly why no digest moves and why the freeze record
is the only place the change is visible. (The salience *version* does have a boundary:
`context.salience_version` and the pack's `base_rate_salience_version` make a
per-version cut visible in the data, and the **distribution parse** rides that
boundary rather than needing its own, because a version pins exactly one parse —
`sal-v3` and `sal-v4` differ in nothing else, so the version field *is* the parse
field. What has no boundary is the corpus `distribution_count` column the parse
re-derives: an outcome's signals block records a count and not the reading that
produced it, so a claim resolved across a re-derivation is comparing two readings
with nothing in the artifact to say so. That belongs in the freeze record too.) The pre-registered baseline is therefore
the whole tree at the `prereg/<label>` tag — lookback window included — and a
later window change belongs in the freeze record
([freeze-record.md](freeze-record.md)) beside the masking changes, never in a
commit message alone.

The **provisioning cutoff** is the list's predictor-side member: where a cell's
event declares a moment, provisioning places the cell at that moment
rather than at the corpus's latest snapshot, which moves what the predictor is
conditioned on without touching a prompt byte and so without moving a digest.
It does carry a data-visible boundary — `context.cutoff`, non-null exactly on a
placed cell — so the placed/unplaced transition is separable in the record
rather than pooled silently, which is the property the scoring baseline lacks.
The visibility stops there for a change of cutoff *value*: on an already-placed
cell that leaves `context.cutoff` non-null on both sides, so nothing in the
artifact separates the two conditionings, and the freeze-record entry
registering such a move must itself carry what makes the affected set
reconstructable — the moved rows or a pointer that re-derives them. It belongs
in the freeze record on the same terms as the rest.

A change to the *rule* that bounds the entries inside the cutoff is separable
**where it mints a new value of the field that names the rule** — and only there.
`context.cut_kind` names the rule
— `date`, everything filed strictly before the cutoff, or `arrival-position`,
that rule and a stop at the docket entry which opened the event — and
`cut_anchor_index` locates the boundary the second one takes. So the interim
arrival moment's two conditionings are distinguishable in the record rather than
pooled behind one date, which is what makes such a move registrable by freeze
record alone; a move that left the artifact byte-identical would not be. The
same field is what the replay leakage clock reads, so a boundary tighter than
the cutoff cannot be graded under the looser rule.

Two limits on that, both of which a later entry must check rather than assume. A
redefinition of what an *existing* value means — moving where `arrival-position`
stops, rather than adding a kind — leaves the artifact byte-identical on both
sides, which is exactly the shape the cutoff-value paragraph above refuses; it
is registrable only on those terms, carrying what makes the affected set
reconstructable. And the *earlier* arm of the first such change carries no
positive marker: cells provisioned before the field existed have no `cut_kind`
at all, so the split is `absent` → the new value, and reading the null arm means
knowing that a non-null `cutoff` with no `cut_kind` on an interim arrival event
is the older conditioning. Registering the move is still
required: separability says a reader *can* split the two populations, not that
any published figure has.

**What the pipeline provisions** is the fourth member, and the second with no
data-visible boundary. A change to which filed documents `select_documents`
nominates moves what a cell reads — a widened selector hands it a primary
document a cell before it did not have — under an unchanged digest and with
nothing in the artifact to say so: the documents live in the cell's gitignored
`record/documents/`, and `prediction.json` carries no field separating a cell
that read its petition from one that did not. It is therefore the same shape as
the scoring baseline and takes the same remedy, which is the only one available:
a freeze-record entry, since the record is the only place the boundary can
exist. A widening to a kind in `provision.WITHHELD_KINDS` moves no information
set at all: the corpus stores the kind and provisioning gives it to no cell, so
the move happens only when a re-bless takes the kind out of that set, with the
prompt edit that names it. What the predict cell takes *off* disk is the same member from the other
side: it hides the committed `predictions/` and `evaluations/` trees and deletes
the labeling oracle for the agent's run, exactly as the evaluate cell does, so
which directories those steps name moves a predictor's information set under an
unchanged digest and is registered the same way.

A **membership rule** — which cells a published figure is computed over — is the
list's last member and the one that moves no value at all. The scoring funnel's
exclusions live here: the forward-claim rule and the leakage bit
(`metrics/README.md` registers both), each of which drops a cell from every
scored aggregate under unchanged digests, since nothing about which cells count
sits in an actor's canonical config. Two boards built either side of such a rule
are over different populations, which is as unreadable as two built either side
of a re-basing, so a membership rule belongs in the freeze record for the same
reason the baseline does. Its own boundary is the published exclusion block —
`forward_claim` / `leakage_exclusion` on every board — so, like the provisioning
cutoff and unlike the baseline, the change is at least visible in the artifact.
The **set-aside** is the membership rule with a second reading: a cell the
record cannot show to be forward, or to stand at the state it was frozen at,
leaves the default figures by a named reason
(`fedcourtsai.set_aside`), and the board's `set_aside` block carries both the
count and each moved figure recomputed with the cell counted, so the rule's
boundary is published together with what the figure reads on its other side. A
new reason is one more value in that vocabulary and its own dated entry.

The **population guard** is a membership rule of the same kind. Every figure
reader (`store.stratify`, `store.iter_predictions`, `store.iter_evaluations`,
`store.iter_predicted_events`, and the leaderboard's and window records' own
ledger walks) reads one population, the SCOTUS docket unless a caller names a
prediction slice (`fedcourtsai.prediction_slices`), so a slice's cells never
enter a SCOTUS figure; the ops report's ledger census (`store.ledger_cell_counts`)
keeps to the SCOTUS population too, so its funnel counts one population. The
ops report's leakage digest and the tool-usage report (`fedcourts tool-usage`)
are diagnostics and read every population. The
`ai-watchlist` slice is switched on, and the guard is what keeps its cells,
committed under their own courts' directories, out of every SCOTUS figure.

**A prediction slice is its own process.** A slice runs its own moments and
its own prompt text (the circuit's panel rules, the trial court's motion-level
outcomes), so its cells carry digests no SCOTUS cell carries, under a label of
the slice's own that opens counting windows of its own. That is what keeps a
slice from moving a SCOTUS figure: switching one on re-blesses no SCOTUS
digest, and a SCOTUS window never holds a slice cell. Two slices never share a
label, so they never pool either. One slice is registered, the `ai-watchlist`
slice, whose labels run from `ai-watchlist-v1`. A slice's first label is
registered in the change that switches the slice on, with a dated
freeze-record entry like any other label.

The registry holds that separation row by row. A label row names its
**population** (`population`, written only for a slice; a row without it is
the SCOTUS docket's), and a label is named for it: `proc-vN` for the SCOTUS
docket, `<slice>-vN` for a slice (`ai-watchlist-v1`). Each population's labels
run in their own sequence and carry their own counting instant, so
`FROZEN_SINCE` is the SCOTUS docket's last carried label's and a slice's label
never moves it. A blessing and a window belong to the population of the label
they name; a window closes only at a counting instant of its own population.
A window sits under a label of the same population as the label blessing its
digest, one predictor's windows are all one population's, and an evaluator
digest's blessing labels are all one population's; the loader refuses a
registry that breaks any of the three, since counting reads windows and a
per-rubric reading is named by those labels. The loader also refuses a slice
row that is not named for its slice, a row naming a
population no code declares, and a SCOTUS row named like a slice's, since a
slice row read as a SCOTUS one would move the SCOTUS counting instant.

A cell is stamped with the current label of its actor's population
(`process_version.label_for_actor`): `CURRENT_PROCESS_LABEL` for a SCOTUS
actor, and for a slice's actor the last label row the registry holds for the
slice, so a slice has no label constant that could drift from its
registration, and a slice's cell cannot be stamped before a label is
registered for it. The `*_FROM` thresholds in `process_version.py` each date a
rule of the SCOTUS docket's process and read a slice's label as outside the
sequence, so a slice's cells take none of them. The provenance block a board
embeds (`frozen_process_record`) holds one population's rows and every
pending harness boundary, the SCOTUS docket's by default, so registering a slice's label changes no SCOTUS board.

## The stamp is the harness's word, not the agent's

The agent writes `prediction.json` / `evaluation.json`; a post-agent step
(`fedcourts stamp-cell`, in both `run-predict` and `run-evaluate`, before
`validate`) reads that file and injects the `ProcessVersion` derived from the
registry. So a cell's version is what the harness resolved at run time, exactly
as `usage.json` records the engine's own log rather than trusting the agent — a
compromised or hallucinating agent cannot fake its process version. The same
clock discipline reaches past the freeze: the forward/retrospective stratum
boundary keys on the cell's harness clock (`fedcourtsai.integrity.cell_clock`
— the stamp's `stamped_at`; an unstamped **shakedown** cell falls back to its
agent-written `created_at`, safe exactly because an unstamped cell can never
be frozen), so no pre-registration boundary anywhere rests on a clock the
agent controls.

The stamp step is deterministic and local, so unlike the best-effort log
captures beside it, it is **must-succeed**: a missing artifact (a no-output cell)
is a clean no-op, but a registry/prompt inconsistency fails the cell rather than
shipping an unstamped-but-frozen-looking prediction, as does an evaluation
recording a `risk_set` base-rate basis whose salience version does not resolve —
a basis is only readable beside the version it was banded under. An evaluate cell
scores every predictor, so the evaluator stamp covers all of its
`evaluation.json`.

**On a predictor cell the stamp also judges its own copy.** The `context` block
it writes is the provisioned conditioning, which reads as an assertion that the
forecast was formed from the provisioned snapshot; the cell's `input_snapshot`
is the only record of whether it was. Where the two disagree — both normalized
to the provisioned file's day — the stamp records `context.snapshot_uptake`
`unread` and writes a `flags.json` note beside it.

This belongs on none of the lists above, and the reason is worth stating,
because a change to what the harness stamps is exactly the shape they cover. It
adds a field and changes no other byte of the block, so no scoring surface reads
anything it did not read before: no claim's resolvability moves, no base-rate
basis moves, no cell enters or leaves a published population, and no committed
cell is re-stamped. That is what separates it from a masking change, which moves
an information set, and from a membership rule, which moves the population a
figure is computed over. The digest is untouched for the ordinary reason — the
prompt bytes and the resolved registry config are what it hashes. The restraint
is the point: degrading the block instead would have moved a scored number,
which is what would have put this in the freeze record.

`context.cert_amicus_briefs` is a different case: provisioning writes the
cert-stage amicus count into `record/context.json` with the reference forecast
it picks (`cert_amicus_line`), the prompt tells a cert cell to read both, and
so the cell's information set carries them under the label that registered
that prompt. The stamp reads the count again from the provisioned snapshot
file and writes its own reading onto the prediction, which moves nothing a
cell saw.

`context.statpack_digest` sits on the same footing, though provisioning
writes it rather than the stamp, which only copies it on. Provisioning records on
every predict cell, whatever its stage, the digest of the
`metrics/statpack.json` checked out at placement, so a judge grading after a
refresh can rebuild the pack the predictor read (`fedcourts statpack-at`). It
is a field added to the block and read by no scoring surface: the cert anchor a
grading stamps still comes from `cert_anchor`, and an interim or merits
grading still pools the statpack checked out at grading. So no digest moves
and no freeze-record entry is owed. Like the rest of the block it is
agent-reachable, and `statpack-at` checks it against the same harness-side
bound `verify_cert_anchor` uses before naming a build.

**On an evaluate cell the stamp runs after un-aliasing, and the order is not
interchangeable.** The stamp joins each evaluation to the prediction it scored on
the `predictor_id` field, so under a blind-grading alias the join simply misses
and the cell's `claim_scores` block is *silently* absent rather than wrong —
`base_rate_salience_version` too, except where the evaluation records a
`risk_set` basis, which fails the stamp rather than losing its version half —
and, on an interim cell, the harness-stamped `segment_base_rate`, whose
application Term is read off that same prediction. On **both** stamped stages it
also costs the harness-stamped `brier_score`, which needs that prediction's
`probability`, and the skill derived from it: that is the expensive one, because
a null `brier_score` drops the cell from the leaderboard outright rather than
merely leaving a field empty. Not silent, at least — the discard warning fires
where the evaluator wrote a number of its own. So
`fedcourts unblind-evaluations` runs first, then `stamp-cell`, then `validate` —
whose `check_evaluation_targets` resolves the same join and is the loud backstop
for an alias that survived.

### Re-grading a corrected outcome keeps the producing run's stamp

An evaluation grades a prediction against the **committed outcome**, so
correcting an outcome — a disposition relabelled, a judgment fixed — leaves
every evaluation that read the old one recording a stale `correct`, claim
block, and skill record. `stamp-cell --regrade` recomputes exactly those
harness-owned fields and writes them **without** `process_version`: the
committed stamp survives byte-identical, `stamped_at` included.

That is the whole of the design, and the reason is pre-registration. Every
field a re-grade touches is a function of the committed artifacts alone —
recomputing it says nothing about who computed it. The record's *prose*, and
the judgment the numbers sit beside, were produced by the process the stamp
names; a bare re-stamp would move a proc-N artifact's label to whatever the
registry resolves at re-grade time, attributing an older process's work to a
newer pre-registration and silently moving cells across the frozen/alpha
partition the label keys. So the correction changes the record's inputs, not
its attribution. A re-grade therefore **requires** a record that already
carries a stamp — a never-stamped cell has no attribution to preserve and
takes the ordinary stamp — and it refuses `--role predictor` (a prediction
carries no harness-graded field) and `--stamped-at` / `--pipeline-sha`, which
set only the version it declines to write.

Two senses of "re-grade" meet here and must not be confused. The flag is an
in-place **recompute** of the harness-owned fields on the records that exist,
under the stamp they already carry. The sense the leaderboard's collapse counts
— a second `evaluation.json` from a new evaluator run, which supersedes the
first and shows up in `superseded_gradings` — is the route for a changed
*judgment*, and for a decided merits event graded before its opinion landed, and it is the only one of the two that is a second observation.
An outcome correction is not a changed judgment, and minting a run for it would
fabricate an observation; a changed rubric is not an outcome correction, and
recomputing in place for it would rewrite a standing invisibly. See
`metrics/README.md`.

The decisive argument against minting a run for a correction is this page's
subject rather than the collapse's: a genuine evaluator re-run resolves a
**current** stamp. Its `stamped_at` is now — on the far side of `FROZEN_SINCE`
— and its digest is whatever the registry resolves today, so the cell lands in
a pre-registration cohort it was never produced under, and a correction to
ground truth has been recorded as a change of process. Preserving the stamp is
what keeps the two kinds of change distinguishable in the record.

**A re-grade re-prices against today's pools, deliberately.** The recomputed
`claim_scores` and skill fields are pooled from the statpack and salience
config committed at re-grade time, which may have moved since the stamp — so
the preserved stamp bounds the block's vintage from below rather than pinning
it (`fedcourtsai.integrity.evaluation_clock`). That is the honest choice, and
it is the ordinary stamp's own rule: a harness field is a function of the
committed artifacts *as of the invocation that writes it*. Reconstructing a
stamp-vintage pool would price a corrected outcome against a pack that never
saw the correction — a number matching neither the record it replaces nor
anything a reader can rebuild. The comparability that costs is the operator's
to keep: **re-grade a whole cohort against one committed statpack**, never a
cell at a time across a moving pack. That discipline buys internal consistency
for the set re-graded and nothing wider — the ledger's blocks already spread
across pack vintages from one run to the next, which no re-grade widens, and
the realized-Term column is immune either way, being built from a single
handed-in pack.

Re-grade **every evaluator on the event**, not one. `validate`'s
`evaluation_correct_agrees` collapses to the latest runs and requires the
evaluators to agree on `correct`, so a half-re-graded event fails the ledger —
the check doing its job on a genuinely inconsistent state, not an obstacle to
route around. Read its reach in `metrics/README.md` before relying on it: it
holds the `correct` bit only, and only where two or more evaluators left
stamped gradings of the same cell.

Three more refusals, all judged before the first write so a refusal cannot
leave an event half corrected. **No artifact at all** exits non-zero, unlike
the ordinary stamp's no-op: a re-grade's coordinates are typed by hand, so a
mistyped run id must not read as a correction that landed. A **superseded
run** is refused with the surviving run named, since every scoring surface
collapses to the newest and recomputing the loser moves nothing. And a cell
whose **evaluator-owned Brier trio no longer reproduces** against the corrected
outcome is refused rather than half-corrected: on the stages where the Brier,
the segment base rate, and the skill stay the evaluator's arithmetic, a
correction that moves the outcome's binary would otherwise leave `correct`
recomputed beside a trio scored against the superseded one — the leaderboard
drops that cell from `skill_scored` while keeping it in accuracy, so the two
columns would run over different populations. The remedy is the one the
mispaired-basis guard already names: null the four together, or commit a
re-derivation, then re-grade.

Each target's process scope is echoed as the re-grade goes — `frozen` or
`alpha`, with the label it preserved. Since the operation leaves no
`superseded_gradings` trace, that line is the published-record annotation for a
frozen-scope re-grade: it puts the fact that a claimable cell moved into the
writer run's log and step summary, where it stays greppable without a schema
field or a walk through `data/`'s history.

## Three states: shakedown → not-yet-frozen → frozen

`fedcourtsai.process_version` holds three constants. `FROZEN_PROCESS_DIGESTS`
is the blessed map — each population's current label's digests, each carrying
the instant it was blessed, the retroactivity record. `FROZEN_SINCE` is the
SCOTUS docket's current label's counting instant. `COUNTING_WINDOWS` is the counting rule itself: one
**window** per blessing of a predictor digest, running from the counting
instant of the label that blessed it until the counting instant of the
successor that stops blessing it (`closes`, null while open), each instant as
its `prereg/` tag records it. Evaluator digests have no window — an evaluator
digest records and never partitions. The labels before `proc-v8` are not
windows: their digests were de-counted under the rule in force when each was
superseded, and stay de-counted. The three constants are built at import from
the committed registry `src/fedcourtsai/process_registry.json`
(`schemas/process_registry.schema.json`), which records every label's counting
instant, every blessing and window edge with the merge it is audited against,
the evaluate blessing labels and the harness boundaries; a registration is an
edit to that file. A cell is in one of three states:

- **Shakedown** — a cell written before the stamp existed carries no
  `process_version`. It is never frozen (an absent stamp is in no window), so
  the whole shakedown ledger drops out of the headline for free — no backfill,
  no deletion.
- **Not-yet-frozen** — a stamped cell no counting window contains: a digest
  no window names, or a stamp before its digest's window opened (or at or
  after it closed). Until some stamped cell sits in a window, the frozen
  headline is legitimately **empty** — "no frozen-process evaluations yet" —
  which the leaderboard, the ops report, and the weekly performance digest all
  say in as many words, rather than showing a bare `0` that reads as a
  regression.
- **Frozen** — a stamped cell whose digest has a window containing its stamp,
  and whose window no revocation has de-counted (`is_frozen`). The digest is a
  pure content hash — it says *which* process ran, never *when* — so without
  the window's opening instant, a shakedown run of the very bytes later blessed
  would read as frozen retroactively. Pre-registration means the commitment
  preceded the run; the time cutoff is what says so.

**One counted forecast per predictor and event: the earliest window's.** A
frozen cell is its predictor's *counted* forecast of its event
(`counted_on_event`) unless the same predictor holds a frozen cell on that
event from a window that opened earlier — through a named dispatch, or an
attempt still open at a successor's instant. The earliest window's cell counts
and a later window's counts in no window. "Earliest" is read over windows that
still count: where the earlier window was revoked, a later-window cell stamped
before the revocation stays uncounted and only a forecast made after it can
count, so a revocation never decides which existing forecast is scored. Within
one window the run collapse picks the counted cell among that window's runs,
exactly as it does with one window.

**A grading is gated on its prediction's window.** An evaluation counts where
its own harness stamp is at or after the instant that opened the graded
prediction's window (`graded_in_window`) — not a successor's later instant, so
the gradings a closed window's cells collect after the successor froze count
wherever that instant falls.

**Pooled by default.** The registered reading rule, declared
in the freeze record ahead of its implementation, makes a predictor's default
frozen-scope figure its forward track record: every counted cell in every
window no revocation de-counted, one counted forecast per (predictor, event) as
above, with model changes pooling like prompt or harness changes. Each pooled
figure lists the windows it pools with their `n`; the per-(predictor, window)
figure is the by-protocol cut beside it; engines are compared over the events
every compared engine holds a counted cell on, from whichever windows; and the
rubric-sensitive families (the stakes and judge-validation tau-b, evaluator
agreement, `mean_reasoning_quality`, the semantic grades: every figure
computed from an evaluator's judgment) keep a per-evaluator-digest breakdown,
whose per-rubric reading is the claimable one. The
pool is honest out-of-sample because every counted forecast was registered
before its outcome existed and no later window can replace it; it is not a
property of the current process, and a move between two cuts is a comparison
over different events. [metrics/README.md](../metrics/README.md) carries the
reading rules.

**Every frozen-scope surface is built to it, and the leaderboard's per-rubric
readings are too.** The
shared stratify pass names each in-scope cell's window
(`StratifiedRun.cell_windows`). On the leaderboard and each of its stage
blocks, each entry pools its predictor's counted cells and lists its
composition as `windows` (`process_version.composition`: each window by label
and opening instant, with its `n`, even for one window); the
per-(predictor, window) entries ride beside them as the unranked `by_protocol`
cut; and `paired` is the paired-event figure the ranks are read off — the
events every ranked engine holds a counted forward cell on, graded with both
an accuracy and a Brier score, from any window, with no band condition. The
ranked set is every predictor holding a counting window neither closed nor
revoked (`process_version.is_retired` reads each window's `predictor_id`) and
at least one such cell. The harness boundaries are registered
(`process_version.HARNESS_BOUNDARIES`, each with its carrying commit and the
cells it can reach) with the ancestry side test (`process_version.boundary_side`:
after where the carrying commit is an ancestor of, or equal to, the cell's
`pipeline_sha`, refusing a shallow clone or an unknown commit rather than
guess). Each pooled entry and each paired engine lists, as `boundaries`, every
boundary inside its cells with the cells before and after and those with no
`pipeline_sha`, over every cell the boundary's predictors and mode admit, its
reach printed as `scope` rather than applied; `fedcourts leaderboard` reads
the sides in the checkout it runs from, so it needs full history. The
judge-dependent figures on the board carry their per-rubric readings beside
the pooled value, which is coverage wherever it spans more than one digest of
an evaluator: each stratum reads `mean_reasoning_quality` per (evaluator,
digest) as `reasoning_quality_rubrics`, and `big_case` and
`evaluator_agreement` read per rubric signature as `by_signature`
(`leaderboard.signature_readings`: the maximal sets of (evaluator, digest)
pairs the points' reads form, one digest per evaluator, with a point holding
an evaluator under two digests counted in `mixed_signature_points` and in no
reading). Each reading is named by every evaluate label that blessed its
digests (`process_version.EVALUATE_BLESSING_LABELS`, append-only, which keeps
a superseded label's evaluator digests and appends a carrying-forward label to
a digest it keeps). The claim judge-validation tau-b, the ops
reasoning-quality quantiles and the semantic per-grader agreement list their
rubrics without a per-rubric reading yet. Each paired engine also carries
`by_band`, its paired gradings under the one band filing every engine shares,
which is where a per-band ordering is read; a boundary that reached the
corpus by back-fill is marked `gradual`. Two of one predictor's windows sharing a label are refused, since no
figure could name them apart.

The claim scores, the ops report's score rows and the tool-usage segments take
the same shape. Each default entry, row or segment pools its predictor's or
engine's counted cells, with the composition beside it
(`process_version.composition_of`), and the per-(predictor, window) form rides
beside it as the cut: `by_protocol`, `predictor_scores_by_protocol` and
`segments_by_protocol`. The whole registry rides in each artifact's
`frozen_process.windows`. A figure keyed on something other than the
forecaster pools series by design: the evaluator-agreement view (it compares
graders), the claim scores' judge validation, the ops calibration block, a
tool-usage coefficient row and the semantic census. Each is the **record across
the series it pools**. It lists each (predictor, window) series and its `n` as
`windows` beside the pooled value (`process_version.pooled_windows`), a single
series included, and it is never a rank key. The per-event readers take any
ledger: the dataset export, the big-case census (one read per predictor per
case, each naming its window), the conference cut and the predict backlog.
`release-sensitivity` rebuilds the board with the windows and projects the
pooled entries with their composition, the paired figure and the cut. Its
release is `proc-v8` inside its own window. Once a later window's cell is
graded, a per-entry release figure is read off the cut's `proc-v8` entries.
The paired figure and each block's counters have no per-window cut, so they
are read from a run at the refresh commit the release pins. `semantic-summary` pools and states the census's
`windows` and its (evaluator, digest) `rubrics`.

### Pending registrations

A registration can be written before any merge has carried it. A **pending**
instant has `at` and `merge` both null (`source: "merge"`), and a pending
harness boundary has `merge` and `at` null. Only the label a PR is registering
may carry pending rows: the last label row (`CURRENT_PROCESS_LABEL` where it
is a SCOTUS row, a prediction slice's own label where it is a slice's), with
its own new blessings, the windows it opens and the windows it closes. A
still-pending label holds no stamped blessing of its own. A harness boundary
may be pending with or without a label. `load_process_registry` refuses a
pending row anywhere else, and refuses a half-pending instant.

Every reader treats a pending row in the safe direction until a merge stamps
it:

- a **pending blessing** has no bless moment, so it is not in
  `FROZEN_PROCESS_DIGESTS`: a board counts no prediction stamped with a
  pending predictor digest. An evaluator digest records and never partitions,
  so gradings under a pending one count on timing alone. The digest is still
  **registered** (`REGISTERED_PROCESS_DIGESTS`, every
  blessing, carried or pending), and the fleet tripwires read the registered
  set, so the PR that moves a digest registers it in the same commit;
- a cell stamped with a pending digest is **pending, not de-counted**
  (`is_pending`). Uncounted is the safe reading for a board, but not for the
  backlog, which re-owes a de-counted cell: the re-predict rule
  (`predictor_holds_no_counted_prediction`) re-owes nothing while a
  predictor's cell on the event is pending, since the stamp opens its window;
- a **pending label** leaves `FROZEN_SINCE` at the last carried label's
  instant, so the freeze stays in force and nothing of the pending label
  counts yet;
- a window whose **opening** is pending is not in `COUNTING_WINDOWS`, so its
  digest's cells count nowhere; a window whose **close** is pending stays
  open, so its cells keep counting;
- a **pending harness boundary** is left out of `HARNESS_BOUNDARIES`: with no
  carrying commit to test ancestry against, no cell has a side of it.

A board built while anything is pending lists it in its `frozen_process`
block's `pending`, so the board names the registrations it read as not yet in
force.

`fedcourts register-process --label <proc-vN>` writes a label's pending rows
from the live fleet's digests and sets `CURRENT_PROCESS_LABEL`. With
`--population <slice> --label <slice>-vN` it registers a prediction slice's
label instead: it reads that slice's enabled actors alone, writes rows under
the slice's label, leaves every SCOTUS row and `CURRENT_PROCESS_LABEL` as they
are, and refuses a digest another population's label already blesses. A
SCOTUS registration likewise leaves a slice's rows untouched. A label
registration of either kind waits behind any other still pending, so a
promotion carries one label. A pending label no merge has carried may be
registered again where a further change joins it: the registry is put back
to its state before the first run, the command is run again, and the
label's freeze-record entry dates both runs and states that no committed
cell names a digest of the first. A change that moves the digests of two
populations at once (an engine's default model, a shared MCP pin) therefore
has no single registration while a slice has enabled actors: Step 0 wants
every enabled actor registered and one new label. The `ai-watchlist` slice
has six enabled actors, so such a change is registered one population at a
time. Where the registries can hold the other population's digest input
still, they do: a moved engine default is registered for one population
while the other's actors on that engine name the earlier model in their
`model` field, which keeps their digests under the label that blessed them,
and that population's own next label, in a later promotion, removes the pin.
A change no registry field can hold for one population (a shared MCP pin)
waits for the rule to admit one new label for each population in a
promotion. Where a
predictor digest moved, the label's counting instant, its new windows and its
closes are pending. Where only evaluator digests moved, the label holds its
predecessor's counting instant (the evaluator-half supersession below), opens
and closes no window, and only its new blessings are pending. The command
refuses while the registry's `merge_stamping_declared` is unset: a merge may
stamp a label's instants only under a rule a dated freeze-record entry
already declares on `main`, so that entry lands first and the registration
after it. `fedcourts register-boundary` appends a pending boundary.

Step 0 is the promotion gate's, on every batch: `scripts/promotion-gate.sh
registry <sha>` (in `all`, so the required `promotion-gate` check runs it)
refuses a batch whose registrations its merge could not stamp honestly:
- a head with no registry, or one that does not load (then reporting only
  that and `main`'s own pending rows, since the other checks read its fields);
- a pending registration on a `main` that does not yet declare merge-stamped
  instants (`merge_stamping_declared` and its freeze-record entry), which no
  merge would stamp;
- a pending digest that already stamps a committed cell on `main`;
- an enabled actor whose digest at the head is not registered;
- an enabled actor whose digest is registered under a label of another
  population than the one it forecasts or grades;
- a predictor with more than one open window (unrevoked, no close; a pending
  close counts as a close);
- more than one label new to `main` (one label per promotion), or such a
  label whose `prereg/` tag already exists;
- a repeated boundary name, or a pending row already sitting on `main`;
- a row `main` has stamped (a label, blessing, window or boundary) that the
  batch changes, drops or reorders (labels, windows and boundaries, whose
  order a reader takes as meaning); a `merge_stamping_declared` other than
  `main`'s; or an evaluator digest whose blessing labels on `main` the batch
  does not keep as a prefix, or extends with a label `main` already holds.
  The batch fills pending rows and appends new ones; un-stamped, a row would
  be stamped again at the next merge's instant, moving cells across a line
  already published. The comparison is three-way against every merge base,
  so a row the batch left as a base had it passes (the merge keeps `main`'s
  stamp, synced back or not). Three changes pass: `register-process`'s own
  two, a pending close on a window no live predictor computes and a blessing
  dropped once its digest left the fleet (a predictor's only with its window
  closed); and a revocation, on a window already closed and dated at or after
  the head's commit. Step 0 does not look for the revocation's freeze-record
  entry; that reading is the maintainer's.

A `main` with no registry **file** yet holds every label the record moved in
from code, whose `prereg/` tags were made by hand; a registry file that is
present but empty holds none. `register-boundary`, like `register-process`,
refuses while `merge_stamping_declared` is unset.

`fedcourts promotion-record --merge <sha> --main-ref <ref> --staging-ref <ref>`
says what a promotion merge owes `main`, from git alone; a caller fetches tags
first, since a tag missing locally reads as a free name. Only a merge on
`main`'s first-parent chain whose second parent is on `staging`'s
first-parent chain is a promotion merge, so a data PR merged with a merge
commit is refused, even once a sync has made its head reachable from
`staging`. It stamps only where the merge's first parent already declares
merge-stamped instants. That means a `merge_stamping_declared` date in the
registry, and the declaring freeze-record entry headed `- **Counting instants
and bless moments are stamped by the carrying merge, <that date>.**` (the
phrase is `DECLARATION_HEADING`; the declaring entry opens with it). So one
batch cannot declare the rule and register under it together. The plan names:

- its annotated `promotion/<UTC date>` tag (`-2`, `-3` … past a date another
  merge holds). Only that canonical name is adopted where it already names
  the merge as an annotated tag. A `promotion/` tag on the merge under another
  name, or a lightweight one, is refused for an operator to investigate;
- a `prereg/<label>` tag on the merge where it added a label, an
  evaluator-only label included;
- each `<FILL:>` placeholder the merge added that a closed key set fills:
  `promotion tag`, `merge hash` / `merge SHA`, `merged-at` / `merged time UTC`
  (the merge's committer time), and `census predictions digest=<hex>[,…]` /
  `census evaluations digest=<hex>[,…]`, the count `fedcourts digest-census`
  reads off the merge's tree;
- the free-text placeholders, left for a maintainer;
- each pending row the merge added, to stamp with its SHA and committer time
  (`source: "merge"`).

A placeholder is `<FILL:` to the next `>` with no backtick or `<` inside, not
crossing a blank line, and naming a word, so an unclosed marker or a prose
mention of the marker is never filled. Only what the merge **added** is filled
or stamped. A pending row or placeholder its first parent already held was
carried by an earlier merge and is reported as stale, never stamped with a
later time. A placeholder is added only where the line diff inserted both its
own line and its entry's heading line, and that heading is new to the record
(append-only, so a heading names an entry). So a new entry adds its
placeholders, while a landed one adds nothing:
- not where a heading line is inserted above it, since its own line is
  unchanged;
- not where its line is edited or renamed in place, since an edit is not an
  insertion (the comparison is bounded and fails closed);
- not where the entry is moved, since its heading is not new.

Every placeholder the first parent's record holds must also reach the merge's
record on its own line(s), verbatim or filled: the same text with each
placeholder left as is or replaced by a one-line value holding no `<`, `>` or
backtick. The lines a placeholder spans are one unit, and placeholders that
share a line share it, so a placeholder wrapped across a line break loses that
break when it is filled, as the writer's own fill does. A landed placeholder
whose lines were otherwise reworded, rewrapped, joined onto its heading or
deleted makes the plan **refuse**, naming it, rather than guess which
placeholder became which. A promotion that carries a hand-written fill which
rewraps the prose around a placeholder is therefore refused and handled by
hand. Fills of landed placeholders reach `main` directly rather than riding a
promotion, through the **record-fill lane**: a PR into `main` from a
`record-fill/<name>` branch, which `main-base` routes and the required `paths`
check jails (`fedcourts assert-record-fill`). The jail admits a change to
`docs/freeze-record.md` alone that fills, in exactly the form above,
placeholders the record on `main` already holds, so the lane cannot add an
entry, a placeholder or a registration, which only a promotion merge stamps.
The maintainer's approval on `main` still applies, and the next promotion
waits for the daily sync to bring the fill into `staging`. A fill that also
rides `staging` would meet the same lines twice, so a landed placeholder is
filled on one route only. The jail cannot tell a free-text placeholder from
one of the writer's closed keys, so a closed-key placeholder a promotion merge
just added is filled by hand only once that merge's `promotion-record` run has
concluded without filling it; before then the writer owns it. A fill on the
last lines of the record's final entry sits next to any entry `staging` has
appended since, and git reads the two as one conflicting change: the sync PR
then cannot auto-merge and waits for the maintainer to resolve it, and a
`promote/` candidate cut before the fill landed is re-cut after the sync. A
record-fill PR says in its description whether it touches those lines.

The plan refuses a merge committed
before either parent, in the future, or before an instant the registry
already holds; those catch a clock error, and the `main` ruleset, under which
GitHub makes the merge, is the guard on its date. `--apply` renders both
files first and writes nothing unless both render and the stamped registry
loads; it writes byte-exact through a temporary file.

The writer works in this order: it creates the `promotion/` and `prereg/`
tags on the merge, then applies, commits, and jails the commit before pushing
it. `fedcourts assert-promotion-record-diff --merge <sha> --base <ref> --head
<commit> --main-ref <ref> --staging-ref <ref>` is that jail. It jails a
commit, never a working tree, and checks:
- **topology:** `--base` is `--main-ref`'s tip, the commit has exactly that
  one parent, and the merge is an ancestor of the base;
- **content:** it re-renders the merge's plan onto the base's copies (the
  stamped registry loading as the loader requires) and requires the commit's
  registry and freeze record to equal that rendering byte for byte, with no
  newline translation, so every stamp carries the merge's own SHA and time
  and no free-text or stale placeholder moves;
- **tags:** each planned tag already names the merge as an annotated tag
  carrying the plan's message byte for byte;
- **structure:** only the two record paths changed, each still a regular
  `100644` file, with no submodule anywhere (`--ignore-submodules=none`).

`fedcourts promotion-record --check-main <ref>` names every pending row on the
ref, with the merge that carried it where one is found within its walk, so a
stamp that never landed is caught. The gate's `registry` stage runs the same
check against `origin/main` on every promotion, so a batch cannot promote
over a stamp that never landed.

The writer is `.github/workflows/promotion-record.yml`. On every push to
`main` it asks whether the pushed commit is a staging→main promotion merge,
and on one it tags the merge, stamps the pending rows the merge added, fills
the placeholders the merge added and pushes the jailed record commit; its
plumbing is `.github/actions/promotion-record/write.sh`, and
`tests/test_workflow_promotion_record.py` holds it to the list below. It
stamps only where the merge's first parent declares merge-stamped instants
(`merge_stamping_declared` and its dated freeze-record entry): the plan
refuses a stamp otherwise, and `register-process` refuses to write a pending
row on a registry that does not declare them.

#### Writer requirements

The workflow that runs these on a promotion merge (the writer) must satisfy
all of the following; its PR is checked against this list:

1. **Trigger** only on the merge of a staging→main promotion PR, and refuse
   to run for anything `promotion-record` refuses as not a promotion merge.
2. **Fetch** `origin/main`, `origin/staging` and all tags, and pass the
   remote-tracking refs (`--main-ref origin/main --staging-ref
   origin/staging`), never local branches.
3. **Commit and push one step:** the base is the fetched `origin/main`; the
   record commit has that one parent; the jail runs on that commit's SHA; the
   push is `<sha>:refs/heads/main`, with at most `--force-with-lease` on the
   base. On rejection it re-fetches and re-plans from the new base rather than
   rebasing a jailed commit. It runs in a concurrency group so two writers
   never race.
4. **Tags first:** create the annotated `promotion/` and `prereg/` tags under
   the data App, with the plan's messages, and push them by explicit refspec
   before the record commit.
5. **Credentials:** mint the App token only for the push steps, after the
   jail passes; check out with `persist-credentials: false`.
6. **Surface** the plan's free-text placeholders and stale rows and
   placeholders to the maintainer (the job summary and the promotion PR).
7. **Never hand-fill:** the writer substitutes only the closed key set; a
   free-text placeholder stays for a maintainer's fill.

### Two boundaries, two jobs

A label carries two moments, and conflating them costs a claim in one
direction or a false alarm in the other:

- The **bless moment** — a digest's value in `FROZEN_PROCESS_DIGESTS` — is
  when that process's bytes became immutable on `main`: the committer time of
  the promotion merge that carried its registration
  (`git log -1 --format=%cI <carrying merge>`), which that merge's writer
  stamps, so any auditor can re-derive every entry from git. It is the **retroactivity** boundary. A cell stamped
  before it ran against a commitment that could still be edited, so the digest
  was applied to it backwards — retroactive blessing, which nothing licenses,
  and which the ledger tripwires in `tests/test_process_version.py` catch
  over **predictions and evaluations alike**: each half of the ledger is
  walked against its digests' bless moments, so a stamp before its bless
  fails the suite on either side.
  A digest carried forward byte-identical from an earlier label keeps that
  label's bless moment: those bytes have been immutable since then.
- The **counting instant**, `FROZEN_SINCE` for the SCOTUS docket, is when the
  current label's cells start counting — it opens every window the label newly blesses. The
  carrying merge's writer stamps it at that merge's committer time, the same
  instant as the bless moments it stamps, so the span between the newly
  blessed digests' bless moment and the instant is empty. (The merge's clock
  is GitHub's and a cell's stamp is its runner's; a cell runs for minutes
  after the merge it could first carry, so the two clocks' skew never decides
  `at_or_after_bless`.) A row set by hand under an earlier rule (`source: "hand"`) sits
  later than its merge; cells minted between that merge and its instant
  landed honestly in the ledger and are de-counted on timing alone by
  `is_frozen` — shakedown, not retroactivity.

So a stamp in `[bless, instant)` passes the tripwire and fails `is_frozen`
(`graded_in_window`, on the evaluation half), which is exactly the intended
reading. The instant sits at or after every bless moment, on an invariant the
suite holds: no predictor digest may be blessed after it, and on a full freeze —
one moment across the whole map — the instant is at or after it. One shape
inverts that: the held-instant evaluator re-bless below leaves the instant
*before* the newly blessed **evaluator** entries' bless moment. That inversion
opens a real gap rather than a harmless one — an evaluation stamped in
`[held instant, new evaluator bless)` passes `graded_in_window`, which tests timing with no
evaluator-digest limb, and so counts under a rubric not yet immutable on `main`. While
that window is open, nothing mechanical holds it shut: the evaluation
tripwire cannot see a digest the map does not yet hold, so what keeps the
gap empty is that cells are minted from `main` — nothing can carry the new
evaluator bytes before the promotion lands them — an audited convention,
not an enforced invariant. What the tripwire adds is detection from the
bless moment on: once the promotion lands the digest, any cell stamped in
the gap reddens the suite, so a violation of the convention is caught at
the re-bless instead of resting on a maintainer's grep.

## What defaults to frozen, and what stays version-blind

The frozen filter lives at the one shared producer both surfaces read
(`store.stratify`, `frozen_only=True` by default — the boards call it directly
so the scored cells and both exclusion
records — `forward_claim` and `leakage_exclusion` — come from one
pass; `iter_stratified_evaluations` is its thin cells-only wrapper), so the
leaderboard headline and the ops report's scored figures can never disagree —
they each pass one boolean. Both CLIs take `--all-versions` for the pooled
shakedown view. The filter partitions on the **prediction's** stamp — the
competitor being ranked is the predictor, and the scored prediction must be its
counted forecast of the event — and additionally requires the evaluation's own
harness stamp to be at or after the instant that opened that prediction's
window (its digest is recorded but not enforced), so a shakedown grading
cannot ride a frozen re-run of its event into the headline.

Three things default to all-versions on purpose, because they are censuses and
diagnostics rather than the headline. The first two admit no other scope; the
third offers a frozen build alongside, and says why that build is not the one
published:

- The **prediction census** (`ledger_cell_counts` — how many predictions and
  events the funnel has) counts everything committed on the SCOTUS docket. A frozen scope showing many
  predictions but zero frozen evaluations is the honest shakedown state, and the
  ops report labels that divergence rather than hiding it.
- The **leakage digest** counts every evaluation carrying a leakage grade,
  frozen or not. Shakedown contamination is exactly what it exists to surface, so
  scoping it to frozen-only would blank it during the window it matters most —
  the same posture as the flags and tooling digests beside it.
- The **big-case board** (`metrics/big-cases.{json,md}`) pools every version by
  default, unstamped cells included, and carries a `frozen` **comparison scope**
  beside it (`fedcourts big-cases --process-scope frozen`). It publishes what the
  panel said about a case's stakes, not how well it said it — a stakes read
  resolves against nothing, so there is no performance claim for a partition to
  protect. The default stays all-versions because scoping it does not thin the
  board evenly: a resolved case is never re-predicted, and the re-predict rule
  re-owes only the cert distribution, the CVSG and the interim arrival and
  response-requested moments, so
  a case sitting at the cert arrival, sg-brief or relist moment, or at any
  merits moment, is never refilled either. The frozen build is therefore a live-cert-and-interim slice of
  a selected population rather than a smaller copy of the whole, which is a
  legitimate thing to look at and the wrong thing to publish as the census. Both
  builds stamp `process_scope` and the `frozen_process` record they key on, the
  frozen one publishes its hold-out as `cases_out_of_scope`, and the artifact's
  own scope-aware `version_scope` and `population` provenance strings say which
  population the reader has — because the surrounding boards' frozen default
  makes the other reading the available one. `process_label` on either build is
  what a prediction minted today would stamp and is a filter on nothing.

The generic back-test is process-independent (it replays reference baselines, not
the tournament predictors), so it carries no process version.

### What a back-test comparison is for

A re-bless is decided before the forward events that would judge it resolve,
and at the cert grant rate those events carry few grants when they do. A
**back-test comparison** (`fedcourts cert-backtest-compare`,
`fedcourts merits-backtest-compare`) is the instrument for that decision: one
predictor replayed over the same decided cases as the registry configures it
and with the one change a re-bless would register, another model or another
prompt. Its use is bounded on purpose:

- **It is evidence for a re-bless decision and never a claimable performance
  figure.** Every replayed outcome was public before the run. The report says
  which of its pairs were decided after both models' recorded training
  cutoffs, the pairs least likely to be recalled.
- **Replay cells never count toward a forward board.** They are written to a
  scratch tree, never to `data/`, they carry no process stamp, and no board
  reads the comparison reports or the pooled record.
- **It registers nothing.** Each arm's `process_digest` is the digest its
  configuration would carry (`process_version.digest_for_configuration`),
  recorded so a later reader can tell which registered process, if any, a
  comparison anticipated. Computing it adds no registration, moves no digest
  and opens no window, and a replay cell is not a cell of that process: it
  runs with no MCP server, and a cert replay cell with no staged documents (a
  merits replay cell is staged the filings its moment's cut keeps).
- **It does not decide.** A comparison that favours the candidate is one input
  to the re-bless, beside cost and the amendment debt the re-bless would
  carry. The decision and the registration are the maintainer's, by the
  procedure below.

The scored cells of every recording replay accumulate in the pooled back-test
record, read per (predictor, model, process digest) and population and never
across them, so
figures from before and after a model switch are never pooled.
[metrics/README.md](../metrics/README.md) has the reading rules for both.

## Freezing: the cutover procedure

A label is **registered** in the PR that moves the digests and **stamped** by the
promotion merge that carries that PR to `main`; nothing about its instants is
forecast or corrected by hand.

1. **Read the digests.** `fedcourts process-digest --all` prints the label,
   role, id and digest of every enabled predictor and evaluator.
2. **Register the label** in the same PR as the change that moved them:
   `fedcourts register-process --label <proc-vN>` writes the label's pending
   rows into `src/fedcourtsai/process_registry.json` (*Pending registrations*
   above) and sets `CURRENT_PROCESS_LABEL`. A moved predictor digest gets a
   pending blessing, a pending counting instant, a pending window and a
   pending close on the window it supersedes; a moved evaluator digest a pending blessing, and an
   evaluator-only label holds its predecessor's instant. Write the label's
   dated freeze-record entry in the same PR: what moved and why, the evidence
   for the change, and, where it closes windows, the
   `fedcourts successor-disclosures` lines. Its census and carrying-merge
   facts are keyed placeholders the merge fills (below); the entry's prose
   counts "carrying" files, never counted cells.
3. **Step 0 is the gate's.** The promotion carrying the PR runs
   `scripts/promotion-gate.sh registry` in its required check; a batch whose
   registration its merge could not stamp honestly — a pending digest already
   stamping a committed cell on `main`, an unregistered live digest, two open
   windows for one predictor, two new labels, a taken `prereg/` tag — does not
   merge.
4. **The merge's writer stamps.** On the promotion merge, the
   `promotion-record` workflow reads the merge's git committer time once and
   writes it as the label's counting instant, the bless moment of every digest
   it newly blesses, and the edge of every window it opens or closes
   (`source: "merge"`). It creates the annotated `promotion/<date>` tag and
   `prereg/<label>` on the merge itself, fills the placeholders the merge
   added, and pushes one jailed record commit (*Writer requirements* above).
   It stamps only where the merge's first parent already holds the dated
   declaration of this rule (`merge_stamping_declared`), so the declaring
   promotion stamps nothing itself.

**The audit** is a comparison of instants against git: the carrying merge's
committer time, printed in UTC as
`TZ=UTC git log -1 --date=format-local:%Y-%m-%dT%H:%M:%SZ --format=%cd prereg/<label>^{commit}`,
equals the label's registered `since` and every bless moment it newly
blesses (compare the instants, not the strings: `%cI` prints the committer's
local offset). An evaluator-only label is the exception: it holds its
predecessor's `since`, so its audit is the predictor-digest byte comparison
against the prior `prereg/` tag, and only its new evaluator blessings equal
the merge's time. Alongside it,
`fedcourts promotion-record --check-main origin/main` reports no pending row a
merge has already carried. A registry row with `source: "hand"` was set by
hand under an earlier rule; its own dated freeze-record entry carries the
merge it was verified against. Because the digest excludes `pipeline_sha`,
the blessed map survives unrelated pipeline commits, so predict and evaluate
resume at a newer HEAD and still match.

From that merge forward, the label's cells count. When the process later
changes materially, the next label is registered the same way; the old label's
cells keep their stamp and remain replayable against the process that produced
them, never overwritten.

**Re-freezing with nothing counted under the prior label** is a supersession,
not an extension: the new registration *replaces* the superseded label's
digests in `FROZEN_PROCESS_DIGESTS` (the map holds one blessed process per
actor) and closes their windows at the new instant, exactly as the third shape
below does — here the closed windows simply hold no cell. The procedure above runs in full
for the new label — including the gate's Step 0, which is what proves the
supersession de-blesses nothing — and the freeze record in
[freeze-record.md](freeze-record.md) must state the count of cells ever stamped
under the superseded label (zero, or listed). The superseded `prereg/` tag
stays: the namespace blocks deletion, and the tag remains the honest record
that the label was registered and then superseded before any cell ran under
it. Its headline is legitimately empty forever.

**Re-blessing the evaluator half while the prior digests carry counted
cells** is the second supersession shape, and it swaps which checks do the
work. The evaluator entries are the freeze *record*, never the counting
filter — an evaluation's digest never partitions the headline, though its
retroactivity is tripwired against the bless moment while the digest stays
in the map; only its timing is gated for counting (`graded_in_window`) —
so replacing them de-counts nothing, and it also takes their cells out of
the tripwire's reach (harmless for cells that already passed); the freeze
record in [freeze-record.md](freeze-record.md) must name the replaced digests and
the count of counted cells graded under them, since the constant no longer
does. Where the predictor digests are **byte-identical** to the prior
`prereg/` tag's, `FROZEN_SINCE` holds rather than moves: the instant does
no work for anything newly blessed — nothing can carry the new evaluator
bytes before the carrying promotion lands them on `main`, and Step 0
proves nothing already does — while moving it forward would drop every
stamped prediction from the headline for a change that touched no
predictor byte, and opens no window. The audit's date comparison is therefore not such a label's
audit (held deliberately, the instant *precedes* the carrying promotion);
the auditor's check is the byte comparison instead — the predictor digests
under the new tag must equal the prior tag's, whose own
instant-versus-promotion audit stands. One consequence to record beside
the count: the evaluator digest records but never partitions, so grading
series pool across the rubric boundary the re-bless introduces, and the
freeze record states the exposure.

**Re-blessing the predictor half while the prior predictor digests carry
counted cells** is the third supersession shape, and it **closes** the prior
windows; it de-counts nothing. The successor's registration sets `closes`, at
its own counting instant, on the window of each predictor digest it stops
blessing, and appends a window for each digest it newly blesses. Every cell
that counted inside a closed window keeps counting, reported under the label
that opened it; a digest carried forward byte-identical keeps one unbroken
window across both labels; and a digest blessed again after its window closed
opens a second one. The successor's instant is not a gate on the closed
windows' gradings — `graded_in_window` reads the instant that opened the graded
prediction's window — so the gradings those cells collect after the successor
froze count as they would have without it.

A successor that closes windows carries the disclosures its freeze-record entry
owes: the closed windows' resolved and pending counts at its instant, and
evidence for the process change other than the closed windows' boards (the
close is decided while some of their outcomes are visible, so it must not be
chosen by score); the number of **split events**, on which some engines' counted
cells come from a closed window and others' from the successor; per engine, how
many of the successor's counted events hold a failed or missing
earlier-window attempt, since the successor's population is the events the
closed window did not reach and that population is selected, not random; and,
where it is a full freeze, the count per evaluator digest of closed-window
cells graded under the successor's rubric, since a window's figure can then pool
rubrics. `fedcourts successor-disclosures --closed <label> --successor <label>`
prints every count in that list from the committed ledger (the evidence for the
change is the entry's own prose). The declaration's "failed or missing
earlier-window attempt" is printed as four buckets that partition each engine's
successor-counted events — failed (a committed failure fact in its earlier
span), uncounted (a cell in that span that did not count), not reached before
the close, and missing (reached, and nothing from the predictor in its span) —
and the entry quotes all four, since every one of them is an event the closed
window did not reach. Run it at the successor's registration once its windows
are registered (provisional: outcomes and gradings keep landing until the
instant), and again once the carrying merge has stamped it, and quote
the last run's lines. An unbroken window licenses no other pooling: a salience, baseline,
evaluator or other boundary registered elsewhere still cuts inside it.

**The windows are built in every frozen-scope surface**, so a bless that adds a
predictor opens a window rather than ranking a later span beside the earlier
ones, and a predictor-half re-bless closes windows rather than de-counting.
The frozen scope, the counting rule, the run collapse,
evaluation staging, the dataset export and the re-predict rule read the
windows. On the leaderboard a window opening after the earliest pools into
its predictor's record and appears as its own `by_protocol` entry, and a
cross-engine reading of it goes through the paired figure; the other
aggregates pool the same way with their own cut, and a figure pooling
several predictors lists its series (*Pooled by default*). Tests build every board over a synthetic two-window
registry and check the pooled entries, the cut, the paired figure, and that
nothing pools unlisted (`tests/test_counting_windows.py`), and that
`release-sensitivity` and `semantic-summary` pool a predictor that spans two
windows. The
successor's disclosures come from `fedcourts successor-disclosures`, and a
revoked window's record from `fedcourts revoked-window-board`, so nothing a
close or a revocation owes is derived by hand; a test fails the suite if one of
`proc-v8`'s predictor digests leaves the registry without a close.

**Revoking a window** is the one route by which a window's counted cells are
de-counted, and it is for a defect that invalidates the window's forecasts, never a better
process. It sets `revoked_at` on the window — only on a window a successor has
already closed, since revoking an open one would leave its digest blessed and
the backlog would re-mint the re-owed events under the very process found
defective, and at or after the merge of the promotion that carries the
revocation — on a dated freeze-record entry that
states the defect and shows it from committed artifacts without reference to
any outcome, made while the affected outcomes are unknown — or disclosing the
slice that had already resolved, and then publishing the revoked window's
figures over that slice beside the entry (`fedcourts revoked-window-board
--label <label>`: the frozen board with that window's revocation lifted, cut to
its own cells on events resolved by the revocation day; the entry transcribes
the per-predictor board figures from the `--out` JSON, a runner-local working
file, never committed), so the exclusion is visible rather
than silent. A revoked window's cells leave every frozen-scope artifact; its
still-forward events are re-owed afresh under the re-predict rule below; and a
later-window cell stamped before the revocation stays uncounted, so revoking
never promotes a forecast that was already made. The labels before `proc-v8`
were de-counted by the shape that preceded windows — replacing the predictor
digests outright, licensed by a shakedown declaration dated before the
de-counted claim window's outcomes — and the freeze record carries each of
those declarations.

**Voiding an event** is the one route by which a single event's gradings are
de-counted, and its ground is narrow. An event is voided when, and only when,
**its committed outcome records a different petition than the one the event
was opened on** — the Court re-docketed or renumbered the docket after the
event opened, or the ingest attached another docket's disposition to it. The
void is registered in `src/fedcourtsai/voided_events.json` (a closed `ground`
vocabulary, today `redocketed`, and a `detection` of `outcome-triggered` or
`scan`), a code-owned file a void reaches only through a maintainer-merged PR,
beside a dated freeze-record entry, and every reader asks the one predicate in
`src/fedcourtsai/voids.py`; `store.stratify` then drops the event's gradings
from every scored figure, the agreement views and the usefulness join drop its
reads, no evaluate cell is minted for it on any route, and the export and the
big-case board null its outcome.
A void is admissible only when:

- **the ground is the sole one** above — the outcome describes another case;
- **it is shown outcome-blind,** from the stored docket payloads alone (the
  docketed date, the parties, the lower-court number), without reference to
  the outcome's value or to any grading;
- **it is none of these, which are never a ground:** a bad forecast, a
  mis-grade, a wrong outcome for the right case (that is a corrected outcome,
  `stamp-cell --regrade`), an ambiguous resolution, a provisioning defect on
  the right case, or leakage (the leakage bit's own rule);
- **the entry states how the defect was detected** — triggered by a grading or
  flag on the resolved event, or found by a systematic scan of stored docket
  identities — **and publishes the voided gradings' scores**, so a void is seen
  to remove hits and misses alike;
- **and every already-graded event the docket-identity detector
  (`pipeline.redocket`) flags is voided whatever its gradings scored,** so a
  void is never a choice made after seeing the scores. The detector refuses at
  attribution, so a moment it flags before resolution is never graded and needs
  no void; its scan at the vintage the freeze-record entry of 2026-10-17 states
  flagged only the event already voided.

The better remedy for such an event would be to re-resolve it against its own
subject's outcome under that petition's new number. Nothing relocates an event
between dockets today, so the entry instead records the subject's new number
and commits to recording that petition's disposition beside the void once it
lands.

**What a de-count leaves the predict backlog owing.** A cell that counts
nowhere — unstamped, under a de-counted pre-`proc-v8` digest, stamped before
its window opened, or in a revoked window — sits on an event that may still be
**open**, and there nothing has been published yet. When it resolves, the
grading lands outside the frozen scope and the event is consumed for nothing.
The predict backlog is otherwise version-blind (a committed prediction is a
committed prediction), so it would report every such event covered and derive
no work at all.

It does not. The deriver **re-owes** a cell on such an event, for each
predictor whose every committed cell on it is de-counted, while the event is
still genuinely forward and its declared moment is still open — the re-predict
rule, whose predicates and moment allow-list are in [cli.md](cli.md). A
**closed** window's cell is not de-counted, so a supersession re-owes nothing:
an event on which a closed window holds a counted cell stays covered, and the
successor's backlog reaches only the events its predecessor did not. A
revocation's real cost, by contrast, is not only the counted cells it drops but
a re-forecast of every open event the revoked window covered, bounded by the
moments still open when it lands; the entry that registers it states the
cohort and its expected size **before** any of its outcomes are observable.

## A note on local runs

The local `local-cascade` path produces cells but does **not** run the
`stamp-cell` step (that is a workflow step, not part of the runner). So a local
cascade's cells are unstamped and appear only under `--all-versions`. This is
intended: the frozen headline is the production tournament, not a developer's
local exercise.
