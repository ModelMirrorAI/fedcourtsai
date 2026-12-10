# QP topics (`qp-topic-v0`, `qp-topic-v1`, `qp-topic-v2`)

A subject-matter vocabulary for the **questions presented** in SCOTUS
petitions: what a petition *asks about*, labeled from the stored
`questions-presented` text alone. Emergency applications, which carry no
questions presented, are labeled in the same vocabulary under their own input
contract (*Applications* below). This is the "claim taxonomy" that
`metrics/docket.md` and `metrics/README.md` reserve the phrase for — a
classification of subjects — and it is deliberately not part of
`docs/outcome-decomposition.md`, which decomposes a predicted *outcome* into
scoreable propositions. The two share nothing but the word "claim"; a topic
label never resolves against a docket and is never scored. Nor is a topic the
corpus's `topic` column (`fedcourts query --topic`), which carries an upstream
nature-of-suit string on circuit rows only — SCOTUS rows have none, which is
why this vocabulary exists.

"QP topic" is the vocabulary's name, not a limit on what it labels: an
application carries no questions presented, and its label is still a QP topic.
The `qp-topic-v0`, `qp-topic-v1` and `qp-topic-v2` tokens, the `data/qp-topics/` path, the
`qp-corpus` command and the `qp-topic-label`, `qp-topic-label-applications`
and `qp-topic-label-petition-dockets` run modes keep the name, because
every committed label and every published cut is stamped with it. Prose may
call a label a case topic. A neutral name, if it comes, arrives with a new
vocabulary version, with the path, command, run mode and the public site's
fetch moving in the same reviewed change.

Four facts keep this a free-moving vocabulary rather than a pre-registration
surface:

- **Nothing frozen depends on it.** No frozen process digest reads a topic
  label, and no metric that scores a predictor conditions on one.
- **No cell prompt asks for it.** Topic labels are the business of an
  analytics labeler, not of predict or evaluate cells — the cell prompts
  forbid cells from reading `data/qp-topics/` at all (see the reference-set
  section). The process digest hashes prompt bytes plus the resolved actor
  config, so this document and its labels can change without moving any
  digest.
- **It commits a predictor to nothing.** A published topic distribution is a
  corpus description, not a prediction claim.
- **Supersession is the plan.** A boundary that proves wrong in use is fixed in
  the next vocabulary version, not patched silently; the version token on the set is what
  makes every published cut and measured agreement citable after the fact.

The trip-wire: the moment a *cell* prompt asks an agent for a topic label, that
prompt's digest moves and this stops being a free-moving vocabulary — that is a
version bump and its own review, not an edit to this document.

Of the machinery this document contracts for on the petition frame, everything
up to the labels artifact exists (the application frame's state is in
*Applications* below, and the docket-only input for a petition with no stored
questions, of which the extract, the reference block, the extract and
measurement commands, the run mode and the docket pack's cut exist and whose
labels file accrues on dispatch, is in its own
section): the vocabulary, the reference set (all three blocks), the labeling
prompt (`.github/prompts/qp-topic-label.md`), the extract and measurement
commands (`fedcourts qp-corpus` / `fedcourts qp-topics`), the shadow rules
(`fedcourtsai.pipeline.qp_topics`), the run mode that runs the labeler
(`run-analytics`'s `qp-topic-label`, on dispatch and on a weekly cron behind the
review hold, which lands `data/qp-topics/qp-topics.json` as a PR that merges
unattended once its required checks pass — see
`docs/pipeline.md`), and the court-facing docket pack's
topic section, which renders — always with the inline scope string below, and
only from a gate-passing labels artifact — in place of the gap bullet that
names the missing distribution until then. The labels artifact exists and
accrues one batch a run, so the cut renders wherever a checkout holds it and
`fedcourts docket` is re-run — which the weekly metrics refresh does, landing
the regenerated pack in its own PR; a committed `metrics/docket.md`
older than that run still carries the gap bullet. The pack renders the application frame's
topic cut beside it from the application labels file on the same terms (see
*Applications*), and the docket-only petition frame's from its own labels
file, as a third cut (see *Petitions with no stored questions*). A topic mix by
stage summarizes them: the share of the
labeled cert petitions, of the labeled petitions granted plenary review, of
the petitions labeled from their docket, and of
the labeled applications under each primary label, one column per stage and
each column with its own scope string, since the four are covered to very
different depths and the docket-only petition and application columns are read
from different inputs. The
publication bar the reference section sets is **not** enforced by the cut's
code and cannot be: whether a
labeler has covered the supplement block is a property of the labeling run's
review, which the labels artifact does not record as such — so merging a
labeling run's artifact is the decision that licenses the cut, and the
regeneration is what publishes it.

## The register

Sixteen labels: fifteen subjects plus `unclassifiable`. Every question
presented takes **exactly one primary label**. Boundaries are stated as what a
label is *not*, because in practice the errors live on the boundaries, not in
the centers.

| Label | Covers |
| --- | --- |
| `criminal-law` | Substantive criminal law, sentencing, criminal procedure at trial and direct appeal |
| `civil-procedure` | Jurisdiction, justiciability, standing, preclusion, remedies procedure, federal-courts doctrine |
| `constitutional-rights` | Constitutional rights and their remedies outside the First and Second Amendments |
| `business-and-financial-regulation` | Bankruptcy, arbitration/FAA, securities, antitrust, RICO, commercial regulation |
| `firearms` | Second Amendment challenges **and** firearms regulation |
| `habeas-and-postconviction` | §2254/§2255, AEDPA, certificates of appealability, collateral review |
| `administrative-law-and-benefit-programs` | Agency power, review procedure, deference, public benefit programs |
| `first-amendment` | Speech, press, assembly, and both religion clauses |
| `employment-and-antidiscrimination` | Title VII/IX, ADA, FHA, FLSA, NLRA, ERISA, FELA, public employment |
| `intellectual-property` | Patent, copyright, trademark, trade secret |
| `sovereignty-and-foreign-relations` | Foreign, state, and tribal sovereignty; Indian law |
| `environment-energy-and-property` | Environmental and energy regulation, land use, property schemes |
| `election-law` | Ballots, registration, districting, campaign finance, candidate qualification |
| `tax` | Federal and state taxation |
| `immigration` | Immigration status, removal, relief, and detention |
| `unclassifiable` | No subject or no cognizable question present in the text |

**`criminal-law`** is not collateral review: a question whose own ask or
posture names §2254, §2255, AEDPA, a certificate of appealability, or habeas
belongs to `habeas-and-postconviction` — the collateral vehicle in the
question's posture governs even when the underlying claim is a trial right. A
marker that appears only inside a *discussed precedent* does not count (a
question about the *Heck* bar quoting "habeas relief" from case law is not a
habeas question), and a Strickland ineffective-assistance claim naming no
collateral marker stays here. Illegal-entry and illegal-reentry prosecutions
(§1325/§1326) are criminal law, not `immigration`; the boundary shifts real
mass, and one agreed reference text — a §1326 reentry prosecution — exercises
it.

**`civil-procedure`** is not sovereign immunity as such, and not
agency-specific review procedure (which belongs to
`administrative-law-and-benefit-programs`). Justiciability beats subject when
justiciability is what is asked: a standing question arising in an election
case is `civil-procedure`, not `election-law`. Federal sovereign immunity is
deliberately excluded from `sovereignty-and-foreign-relations`; a federal
sovereign-immunity question is almost always an ask about jurisdiction or
remedies, so it lands here unless its underlying subject is what the question
turns on.

**`constitutional-rights`** is not the First or Second Amendment, which carry
their own labels. Where a §1983 suit carries a named right, label the right;
use this label when the question is the remedy or the immunity itself —
qualified immunity, Bivens, the scope of §1983. A takings question framed on
the Fifth Amendment lands here too, tax-foreclosure takings included.

**`business-and-financial-regulation`** is not tax. A preemption question goes
to the regulated subject, not to preemption doctrine.

**`firearms`** includes firearms *regulation* — licensing, dealer rules,
manufacture and classification — not only Second Amendment challenges. It is
not the sentencing consequence of a firearms conviction, which is
`criminal-law`.

**`habeas-and-postconviction`** is not a prisoner conditions-of-confinement
suit, which is `constitutional-rights` (or `civil-procedure` when the question
is procedural).

**`administrative-law-and-benefit-programs`** is not the substance of what the
agency regulates — an EPA question about agency power is administrative law; an
EPA question about the Clean Water Act's reach is
`environment-energy-and-property`.

**`first-amendment`** includes both religion clauses. Campaign finance framed
as election administration is `election-law`.

**`sovereignty-and-foreign-relations`** is not federal sovereign immunity and
not qualified or judicial immunity.

**`environment-energy-and-property`** keeps the takings questions embedded in
a land-use or regulatory scheme, where the scheme's reach is what is asked;
the Fifth-Amendment-framed remainder goes to `constitutional-rights` (see
above).

**`election-law`** is not standing doctrine reached in an election case.

**`tax`** is not a tax-foreclosure taking, which follows the takings routing.

**`unclassifiable`** covers two cases and only these: *no subject present*
(front matter, a table of contents in either alignment, a parties list captured
by the extractor — a failure mode the current extractor guards against, so its
main source is stored texts that predate a guard and stay as they are until
`fedcourts backfill-questions-presented` re-derives them) and *no cognizable
question present* — coherent text, typically pro se, in which no doctrinal question can
be made out even though subject-flavored words appear. It is never "hard to
label": a labeler who can name the subject of an actual question must pick one.

## Structure: primary, secondary, vehicle

- **Primary** — mandatory, single. Every published count sums over primaries
  only, so a distribution can never total more than 100%.
- **Secondary** — optional, single, advisory. It never enters a published
  count. A *facet chain* — several questions elaborating one subject — gets no
  secondary (three nondelegation questions are one administrative-law
  question; "are contract rights property" as an element of a fraud theory is
  one `criminal-law` question). A *smuggled question* under a different label
  gets one: two §922(g) questions bracketing a Guidelines-commentary question
  is `firearms` with a `criminal-law` secondary.
- **Vehicle** — boolean. A petition asking for a GVR in light of a named
  decision is labeled by the *underlying subject* and flagged as a vehicle;
  without the flag, the GVR stratum manufactures a phantom procedure topic.

The reference set records **primaries only**: secondary and vehicle stay out
of every published cut. The GVR reference block now exercises the vehicle
flag and found it structurally near-empty under the text-only contract (see
the reference-set section), so the bar stands on evidence rather than
absence: nothing a v0 cut publishes may lean on secondary or vehicle.

The adjacent-pair tie-break is the **remedy-versus-right rule**: label what the
question *asks*, not what the case is about. A question about the *Heck* bar's
application to a First Amendment §1983 suit asks about the remedy →
`constitutional-rights` with a `first-amendment` secondary. A question about
the ripeness of a donor-disclosure challenge asks about justiciability →
`civil-procedure` with a `first-amendment` secondary.

## The labeler contract

A `qp-topic-v0` labeler is **text-only**: it reads the stored
`questions-presented` text and nothing else — no docket context, no case name
lookup, no outcome. That is what keeps labels reproducible and replay-safe at
the label level (a topic assigned from text that predates the decision can
never encode the decision).

**Labeling authority is the agent labeler alone.** Deterministic
statute/keyword rules are the wrong instrument for this vocabulary's hardest
labels: the labels are defined by what a question *asks*, the two largest
error sinks (`constitutional-rights`, `civil-procedure`) have no distinctive
citation to key on, and keywords actively mislead — background prose fires
rules, cited statutes belong to different subjects than the question, and
case-name mentions contaminate ("habeas relief" inside a *Heck* discussion).
The labeling job closes what it can rather than asking for all of it: the
labeler's invocation denies the shell, the delegation tools and the web tools by
name ([pipeline.md](pipeline.md)), so a label cannot be produced by a script the
labeler runs, by a subagent labeling on its behalf, or off a fetch carrying
knowledge the petition text does not hold. Local search is the part that
stays contract — the labeler needs it to navigate this document, and using it
to key a label off a word instead of reading the question is a rule the
labeler keeps, not one the invocation takes away.

Measured once at declaration time, against the reference set *as first
labeled* — two entries have since been relabeled under the collateral-marker
rule, and the landed shadow rules record their own measurement in the labels
artifact, which supersedes these declaration figures: a rule set tuned **on
that same set** fired on 145 of 189 texts and was right on 117 —
80.7% (117/145) where it fired, 61.9% (117/189) end to end. The four most
precise rules, **selected post hoc from the same data** (`firearms`,
`intellectual-property`, `tax`, `employment-and-antidiscrimination`), jointly
fired on 39 with 36 correct (92.3%). All of these are in-sample,
post-selection figures — bounds on out-of-sample behaviour, not estimates of
it — and three of the four precise rules rest on ≤7 reference positives
(`tax`: 2), where a single error moves the rate by tens of points. The landed
shadow rules are a re-derivation, not the originals: against the founding
block they fire on 36 of 189, all in agreement, and
`fedcourtsai.pipeline.qp_topics` carries their per-rule table.

**The out-of-sample check exists, and it is sobering.** The reference
supplement (164 texts the rules were never tuned on) is a true out-of-sample
set for them: there the four rules fire on 32 and agree with the reference on
23 — **71.9%**, against the 100% their tuning set shows. Per rule: `firearms`
12/13 (holds), `employment-and-antidiscrimination` 9/13,
`intellectual-property` 1/3, `tax` 1/3 — the module docstring's predicted
failure modes (`taxpayer` firing on standing questions, trademark vocabulary
on speech challenges) are exactly what realized. This does not change the
rules' role — a trip-wire needs stability, not precision — but it retires any
reading of the in-sample table as a precision claim.

Those four rules' declared role is a **shadow check only**: they publish
nothing and pre-empt nothing; their disagreement rate with the agent labeler
lands in the run summary as a standing regression trip-wire, so a drifting
labeler shows up as a moving disagreement rate before it shows up anywhere
else.

## Applications (`qp-topic-v1`)

An emergency application carries no questions presented, so the text-only v0
contract has nothing to read on one and every interim forecast goes unlabeled
under it. `qp-topic-v1` widens the frame to application dockets with a second
input contract and the routing rules below, so a cert, an interim and a merits
forecast can all be cut by one vocabulary.

**How v1 sits beside v0.** The register's sixteen labels and every petition
boundary are unchanged, so a petition row's v0 label *is* its v1 label and no
petition is relabeled. What v1 adds applies only to application rows. A cut
that pools the two frames is a v1 cut, and it reports the frames apart beside
the pooled figure, since they were read from different inputs. A change to
what a label may be read from, as here, or to any boundary, petition or
application, is a further version.

**The frame** is the live slice's application dockets, one row per docket
number (a row with no docket number is not deduplicated), with extensions left
out. An extension asks for time, and its subject is the case it extends, which
the petition frame already labels. Three kinds of ask enter and are counted
apart: substantive applications, applications whose ask the parser could not
read, and rows it never parsed.

**What a labeler reads for an application.** `fedcourts qp-corpus --frame
applications` writes one row per application:

- the caption;
- the court below;
- up to 40 docket entries dated before the cutoff, the earliest kept;
- the stored `application` text where the content store holds one, cut to
  its first 6,000 characters.

The row's `input_kind` says which shape it is: `application-text` or
`docket-only`. The rule, both budgets included, is `application-extract-v1`
(`fedcourtsai.pipeline.application_topics`).

**This departs from v0's text-only contract, on purpose.** An application row
carries a case name and docket context, which v0 excludes, because without
them most rows have nothing to read. The cost is that a labeler may recognize
a well-known application from its caption. The labeler contract still forbids
using that knowledge: a label is read from the row, and a `docket-only` row
whose caption and entries name no subject is `unclassifiable`. Topic labels are
never scored, so a recognized case can bias a topic share, not a score.

**Replay safety is kept by a cutoff.**

- The cutoff is the first entry the registered disposition matcher reads,
  by position, dated at the earlier of that entry's date and the stored
  decision date. Nothing from that entry on is kept, even when its date cannot
  be read. Of the entries before it, only those dated strictly before the
  cutoff date are kept, so a filing docketed the same day as the order goes
  with the order. Undated entries are dropped.
- The matcher also reads a granted administrative stay, so on such a docket
  the cutoff falls there, often weeks before the decision. That costs input
  and leaks nothing.
- An entry recording the Court's own act is dropped whatever its date:
  anything granted, denied, dismissed, vacated, stayed, ordered or deferred,
  an administrative or entered stay, an issued judgment or mandate, an
  argument set or held, or an application treated as a petition. The
  application's own filing entry is kept even where it quotes an order below,
  unless the disposition matcher reads it. A request for a response is kept,
  since it names no outcome.
- The application text is kept only when its document is dated before the
  cutoff or carries no date (the opening filing precedes any ruling on it).
  A date that cannot be read drops it. The response and reply documents are
  not read.
- A row the corpus holds as decided, on whose docket no disposition is read,
  is cut by its stored decision date alone. The extract prints how many such
  rows it holds.

**Register rules an application adds.** These are not new labels. They carry
v0's remedy-versus-right rule over to a form with no question: an interim
posture is not what the dispute asks, so the "question" an application is
labeled by is the one its underlying dispute would present.

- **Label the dispute, not the relief.** A stay, an injunction pending appeal
  and a vacatur are postures, and the interim-relief factors (irreparable
  harm, the balance of equities) are never a subject. An application is
  `civil-procedure` only where it asks a jurisdictional or procedural
  question itself, such as mandamus to a lower court over its procedure.
- **Stays of execution route by vehicle.** A stay pending a habeas petition
  or a successive-petition authorization is `habeas-and-postconviction`. A
  stay pending a §1983 challenge to the method or protocol of execution is
  `constitutional-rights`. A stay of a death sentence on direct review is
  `criminal-law`. Where the row is silent on the vehicle, a stay of execution
  from a state court is *presumed* `habeas-and-postconviction`: an execution
  is scheduled once direct review is over, so what the state court decided
  was a collateral challenge. This is a presumption, not v0's routing, which
  sends a question to that label only when its posture names a collateral
  vehicle. A stay of execution from a federal court with no vehicle shown is
  presumed `habeas-and-postconviction` too, unless the row shows a
  method-of-execution challenge.
- **Presidential control of the executive** (removal of officers,
  reductions in force, agency reorganization) is
  `administrative-law-and-benefit-programs`, as agency power is in v0. That
  includes an officer's challenge to their own removal under a statutory
  removal protection. A civil-service or discrimination claim by a federal
  employee is `employment-and-antidiscrimination`.
- **Grant terminations and spending conditions** follow the agency-power
  rule. A challenge to the agency's authority or procedure is
  `administrative-law-and-benefit-programs`, unless the dispute turns on the
  regulated subject, such as an environmental statute's reach.
- **A criminal case**, federal or state (bail, release pending appeal, a stay
  of a non-capital sentence), is `criminal-law`.
- **A court or judge as the respondent.** An application against a court or
  a judge (a mandamus-form caption, or "In re" with a pending mandamus
  petition) whose row shows no other subject is `civil-procedure`. A row that
  does show the underlying dispute takes that dispute's label.
- **A prison custodian as a party.** Where a warden, corrections secretary or
  corrections commissioner is a party and the row shows no other subject, the
  label is presumed `habeas-and-postconviction`, since the custodian is the
  habeas respondent. A row that shows a conditions-of-confinement suit is
  `constitutional-rights`, as in v0, and a row that shows a challenge to the
  method or protocol of execution follows the stay-of-execution rule above,
  whichever official it names.
- **`unclassifiable`** keeps its v0 meaning, and on a `docket-only` row it is
  the label wherever the row names no subject. A row that names only its
  parties (a bank, a police department, a housing agency) is
  `unclassifiable`, even where a reader recognizes the case.
- **Secondary and vehicle.** `secondary` follows the petition rule: a second
  subject the row itself raises, never a restatement of the primary. The
  `vehicle` flag is never set on an application, because an application asks
  for no GVR hold. The procedural vehicle the stay-of-execution rule reads is
  a different thing: it chooses the primary and is not recorded as a flag.

**Where these rules came from, and what is not yet measured.** A reference
sample was labeled before the rules were written, and the rules were fitted
to its disagreements.

- **The sample.** 241 rows from the same extract as the coverage figures
  below, drawn by a seeded hash of `case_id` within Term × input kind ×
  disposition (granted, pending, other) strata. Every `application-text` row
  is included, so those 35 rows are a census of the frame's 35, while the
  `docket-only` rows are a near-proportional draw of about a quarter (206 of
  811). The pooled figures below therefore over-weight `application-text`
  rows and are not frame estimates.
- **The raters.** Two instances of the same agent model, given the same
  instructions, each writing to its own file and reading only the extract
  rows and this document. This is model-to-model agreement. Two instances of
  one model make correlated errors, so it overstates what independent human
  raters would reach.
- **Agreement, without the rules below.** 203 of 241 (84.2%, Cohen's kappa
  0.80, not a frame estimate). 32 of 35 `application-text` rows (kappa 0.90)
  and 171 of 206 `docket-only` rows (kappa 0.77). Of the 38 disagreements, 19
  were stays of execution from a state court with no vehicle shown, and 7 were
  applications against a court with no other subject.
- **Fitted rules.** Four rules were written from those disagreements and
  settled them: the stay-of-execution presumption, the court-as-respondent
  rule, the custodian presumption, and the party-only `unclassifiable`
  sentence. The custodian presumption rests on two rows. The rules were
  written by the same session that drew the sample, which did not work
  blind; the committed labels come from the blind pass below, not from that
  session.
- **Blind re-adjudication under the rules.** Three further instances of the
  same model, reading only this document (rules included) and the extract
  rows, labeled the 241 reference rows shuffled among 100 held-out rows, with
  no marker of which was which. The held-out rows are the first 100
  non-reference rows of the frame by the SHA-256 of
  `heldout-2026-10-30|<case_id>`; every one is `docket-only`. Neither the
  raters nor the reconciliation saw any labeler output or gate score. Two raters
  labeled every row and agreed on 197 of the 241 reference rows and 82 of the
  100 held-out rows; the third labeled only the rows they split, and every
  label is the majority of three. The committed labels are those majority
  labels, which changed 27 of the 241 adjudicated labels, 25 of them on
  `docket-only` rows. Of the 44 reference rows the two full raters split,
  39 have one of them answering `unclassifiable`: the judgment is mostly
  whether a caption or a court below names a subject, or the row is
  party-only.
- **Agreement under the rules.** Against the held-out majority labels, the
  most recent refused labeler run agreed on 82 of 100 `docket-only` rows, where answering the most
  common label on every row would agree on 48. The held-out rows include no
  `application-text` rows, so the figure says nothing about rows with stored
  text. Every rater is an instance of the same model as the labeler, so the
  raters' errors and the labeler's are correlated and the figure overstates
  agreement with an independent human rater.
- **What the labels show.** After the blind re-adjudication, 92 of the 206
  `docket-only` rows are `unclassifiable`, against none of the 35 `application-text` rows.
  That is an association, not a measured cost: 34 of the 35 text rows are
  from Term 2026, and which applications carry a stored document is not
  random. Within Term 2026 alone the contrast holds, at 13 of 24 `docket-only`
  rows against none of the 34 `application-text` rows.

**The coverage caveat is sharper here.** The extract's stderr tally gives the
split by Term, ask and input kind. Read under main's corpus pointer
`d3fe4a1a…`, whose `corpus-info` vintage is a latest pull of 2026-10-26 and a
latest snapshot of 2026-07-13, the frame held 846 applications. Only 35
carried application text the extract kept, 34 of them from Term 2026, so almost
every row is `docket-only`. A label read from a caption and a stay request is
weaker than one read from a petition's questions, and a published cut reports
the `input_kind` split beside it.

**What exists.** The extract and its rule exist. The reference block's labels
have been assigned as described above, and its file has a schema
(`QpTopicApplicationReference`, which records the extract rule beside the
vocabulary) and a path, `data/qp-topics/qp-topic-reference-applications.json`.
It is a file of its own rather than a block of the petition reference set, so
the petition set stays byte-identical and a later application gate's floors can
bind apart from the petition gate's. It names application dockets the public
case set does not, so it is one of the committed surfaces the disclosure
exception in *The reference set* covers, argued there together with the
application labels file. It is committed, and changes only in its own reviewed
diff, as the petition set does.

The labeling run labels the application frame in its own mode,
`qp-topic-label-applications`, by the petition frame's rules with the
application inputs in place of the petition ones:

- `qp-corpus --frame applications` cuts the batch from committed state: every
  member of the application block the frame holds, force-included, plus a
  seeded-hash draw of the applications not yet labeled, stratified on Term
  alone (an application has no fee class). It refuses a converged frame and a
  frame holding under the coverage floor of the block, as the petition extract
  does. The frame (about 2,200 rows) exceeds the row ceiling, so it accrues over
  several batches.
- `qp-topics --frame applications` measures the batch against the application
  block under the same agreement gate and coverage floor. A block member
  publishes its adjudicated label, never the labeler's, and every other row is
  labeled once.
- What it writes is `data/qp-topics/qp-topics-applications.json`
  (`QpTopicApplicationLabels`), a file of its own beside the petition labels
  file, so the petition artifact and every reader of it are untouched; the
  docket pack and the public site read the two files side by side. Each row
  carries the `input_kind` of the extract row its label was read from, and the
  PR lands on its own fixed branch,
  `qp-topics/applications-refresh`.
- The shadow rules run over the stored application text only, so a
  `docket-only` row never fires one. Their level means less here than on the
  petition frame, which is the text they were written from.

The gate measures agreement with the block's labels, which are the majority
of three blind raters under the fitted rules above. The raters are instances
of the labeler's own model, so a passing application run measures agreement
with those rules as that model applies them, not with independent raters, and
the held-out pass held no `application-text` row. An independent rater is
still owed before an application agreement figure is quoted; the docket
pack's application cut prints the figure marked as not yet quotable for that
reason. The petition frame's gates are unchanged.

### Policy areas (`policy-area-v2`)

The executive success cut groups the federal executive's emergency
applications by the policy each one challenges or defends
(`pipeline.policy_area`). `policy-area-v1` is a committed hand-labeled
reference. `policy-area-v2` keeps the same vocabulary and has the application
labeler give the area as a second field, so a new application is labeled as
soon as the lane labels it (`pipeline.application_policy`).

- **Which rows.** The extract marks a row `policy_row` when the
  `exec-action-v1` caption and counsel reading names a federal party on either
  side. The flag is that reading alone: a hand-labeled docket the reading
  misses is not forced in, since a flag set only on hand rows would tell the
  labeler which rows are measured. The labeler gives `policy_area` on policy
  rows and on no other. An area on any other row is dropped and counted
  (`off_frame`).
- **Which rows a batch carries for it.** Each new application in the topic
  batch that is a policy row is asked for its area. A batch also owes an area
  on every published policy row that has none. A batch that owes any area also
  carries every hand-labeled policy row in the frame whose topic line is
  accounted for (chosen by the topic rule, or already published) for the
  measurement, as a topic batch carries the whole reference block, then fills the rest of the
  labeling ceiling with published rows that lack an area, in seeded order. The
  extract marks those rows like every other policy row and lists every row in
  frame order: nothing in it says
  which rows are measured or which are there for their area alone. The
  measuring step derives the second set from committed state (a row the
  artifact already publishes and the topic reference block does not hold), and
  their topic lines are neither measured nor published, so the topic accrual is
  unchanged. A batch that owes no area clears `policy_row` on every row, so the
  labeler gives none. A converged topic frame still cuts a batch while areas
  are owed. A replicate asks for no area.
- **When a batch asks for none.** A batch holds its policy areas back, while
  its topic batch goes ahead, in three cases. When the frame holds under 90%
  of the hand set as policy rows, the measurement could not pass whatever the
  labeler did, as the topic frame's coverage refusal reads it at extract time.
  When the hand-labeled rows do not fit under the labeling ceiling beside the
  topic batch, a batch carrying only some of them would measure a different
  set. And while the newest batch that measured policy areas was refused, the
  labeling prompt's digest has not changed since and neither has the gate rule,
  a re-run would measure the same labeler on the same rows against the same
  gate, and a run of tries until one passes is a best-of-k gate rather than the
  gate. Each ledger row records the prompt digest and the gate rule it measured
  under (`policy_prompt_sha256`, `policy_gate_rule`, null meaning
  `policy-gate-v1`), so revising the prompt or registering a new gate rule
  releases the hold. A new gate rule is a reviewed change to this document and
  the code, landed before the run it judges. The
  digest is of the file's bytes, so any committed edit releases it; the edit
  goes through review like every prompt change. A run whose topic gate is
  refused writes nothing, so its policy areas are not measured at all, and it
  neither sets nor releases the hold.
- **The measurement.** The labeler's areas on the hand-labeled rows are
  compared with the hand labels, overall and per area, beside the share a
  constant labeler would score, and over two narrower sets: the rows whose hand
  label is a named area (not `other`), and the rows the hand set does not flag
  uncertain. Each area also counts the rows the labeler called `other`. The
  gate rule is `policy-gate-v2`. A labeler `other` is an abstention: the
  labeler reads the docket alone, so most of its `other` calls are rows that
  name no policy, where a hand rater named the case's from their own
  knowledge. The gate therefore reads the labeler's named calls (an area other
  than `other`): at least 80% of them must match the hand label (`precision`),
  above the share a labeler naming one area on every row it answered would
  score on those rows (`precision_floor`); it must name an area on at least
  half the hand rows whose hand label names one (`answer_rate`); and at least
  90% of the hand set must be compared. So a passing labeler may leave up to
  half the rows whose policy a hand rater named without an area, and the
  measurement prints the answer rate it reached beside the floor. The overall agreement still prints beside it, and under
  `policy-gate-v1` it was the gate: at least 80% over every compared row, which
  scores each abstention as an error. The hand
  raters were not blind to the outcome and read their own knowledge of a public
  case. The labeler reads the row alone, under the same rule that a recognized
  caption is not evidence, and the label step moves the hand labels file out of
  the checkout while it runs. So the rate is agreement with that reference, not
  accuracy, and a docket that names no policy is `other` for the labeler where
  a hand rater may have named the case's policy. A refused measurement leaves
  the cut reading `policy-area-v1`, and the next attempt is a revised prompt or
  gate rule, not a re-run.
- **What publishes.** A batch whose policy measurement passed publishes areas
  onto the application labels artifact. Each row records `policy_area`,
  `policy_source` (`reference` for a hand-labeled row, which publishes its hand
  label, otherwise `labeler`) and `policy_batch`. A labeler area is set once; a
  hand-labeled row always carries its hand label. A topic label is never
  touched, and a later topic batch carries every published area forward. A
  refused policy measurement publishes nothing. It is recorded on its batch's
  ledger row (`policy_agree`, `policy_n`, `policy_published`,
  `policy_gate_passed`, `policy_gate_rule`) and leaves the artifact's `policy_agreement`, the most
  recent passing measurement, as it stands. The batch's topic labels still
  publish under their own gate, and a refused topic gate refuses the whole
  batch, its policy areas included. The standing measurement records the
  batch that took it (`policy_agreement.batch`), and the cut stamps it as
  `policy_measured_batch`.
- **What the cut reads.** The executive success cut reads `policy-area-v2` once
  the artifact records a passing policy measurement, and the hand set before
  that, so one cut never mixes the two. `policy-area-v2` is every hand label,
  including dockets outside the application frame, plus the labeler's area on
  every other policy row that carries one. Under `policy-gate-v2` a labeler
  `other` is published (so the row is not asked again, and a later prompt
  revision does not re-answer it) but reads as unlabeled in the cut, since the
  gate measured it as an abstention. The cut stamps `policy_rule_version`
  either way, and counts the rows whose area came from the labeler
  (`labeler_rows` on each cell, `policy_source` on each review row). The cut
  switches when the measurement passes, before backfill has reached every
  published policy row, so `policy_unlabeled` can rise at the switch: a policy
  row the hand set never labeled and the labeler has not reached yet is counted
  there beside the cells until a later batch gives it an area.

## Petitions with no stored questions (`petition-docket-extract-v1`)

A petition's questions are fetched when it is queued for a forecast, so most
docketed petitions hold none and the text-only contract has nothing to read
on them. Every label in `qp-topics.json` is read under that contract. What
exists for the rest is an extract, a reference block, the two commands
that cut and measure a batch, a run mode that labels one, a labels file of
its own and the two published cuts that read it, each apart from the
question-presented figures, built for a
labeling design in which a petition's label is read from the stored questions
where the questions-presented extract reads them and from the docket
otherwise, each label stamped with its input and agreement measured per
input. That design
changes what a petition label may be read from, so, as v1 was for
applications, it is a new vocabulary version, `qp-topic-v2`. The register's
sixteen labels and every boundary are unchanged, so a v0 petition label and a
v1 application label are each their v2 label and nothing is relabeled; what v2
adds applies only to petition rows read from the docket.

The docket-only input is built by
`fedcourtsai.pipeline.petition_docket_topics`: the caption, the court below
and up to 40 docket entries, the earliest kept, the shape a `docket-only`
application row has. Its cutoff is the first entry the docket-level
cert-disposition reading names, by position (a direct appeal's non-plenary
exit included), and the earliest of that entry's date and the row's stored
cert-grant, cert-denial and decision dates. Nothing from that entry on is
kept; of the entries before it, one dated on or after the cutoff date, one
with no readable date, and one recording the Court's own act are dropped. The
Court's acts are matched by the module's own pattern, not the application
extract's: any grant, denial, dismissal, affirmance, reversal or remand, an
argument, an opinion, a writing on a denial, and an invitation to the
Solicitor General, which names no outcome but tracks one closely. A request
for a response, a distribution for conference, a rescheduling and a request
for the record are kept, since none names an outcome. A row the corpus holds
as decided on whose docket no disposition is read is cut by its stored dates
alone, or not at all, and the extract counts those rows.

The frame is the petition frame, one row per docket number, less every docket
whose stored questions the questions-presented extract reads; where several
corpus rows share a docket number, stored questions on any of them keep the
docket out. A caller can hold the frame to a named set of cases.

A caption lets a labeler recognize a well-known case, which the text-only
contract rules out. A labeler reads such a row on the application frame's
terms for a `docket-only` row: the labeler contract still forbids using that
knowledge, a label is read from the row, and a row whose caption and entries
name no subject is `unclassifiable`. The register rules *Applications* states
for a row with no text bind a petition row as they bind an application: a
criminal case is `criminal-law`, and a court or a custodian as the only named
subject has its presumption. The `vehicle` flag and `secondary` keep the
petition rules, read from the row alone. On the application frame
`docket-only` rows come out `unclassifiable` far more often than rows with
text; in this frame's reference block 81 of 240 rows are, and the share over
the whole frame is not measured.

**The reference block** is
`data/qp-topics/qp-topic-reference-petition-dockets.json`: 240 petitions with
no stored questions, each labeled from its `petition-docket-extract-v1` row.
The sample is drawn from every such petition with a committed event
directory that was docketed in OT2021 to OT2025 (796 rows at the 2026-12-04
pull), cut in proportion to each Term's rows (45, 71, 74, 22, 28) and drawn
within a Term by a seeded hash. Every member's petition is decided. It is
drawn from decided petitions because a pending one leaves this frame the day
its questions are stored, so a block of pending rows would shrink under the
coverage floor on its own. Its membership is not conditioned on outcome.

Each row was labeled by three raters working blind to one another, and the
block holds the majority label. The pairs agreed on 97.9%, 97.9% and 98.3% of
rows (kappa 0.97 to 0.98); 233 rows were unanimous and none split three ways.
The raters are instances of one model, the labeler's own family, applying
this document's rules. Raters that share a model make correlated errors, so
the figure overstates what independent human raters would reach, and it says
nothing about whether a docket-read label matches the label the petition's
questions would have drawn; that is not measured. 81 of the 240 rows are
`unclassifiable`. A docket with no text offers little beyond the parties and
the court below to read a subject from, and the rest divide as: `immigration`
53, `criminal-law` 32, `civil-procedure` 30,
`habeas-and-postconviction` 27,
`administrative-law-and-benefit-programs` 10, `election-law` 4, and one each
of `sovereignty-and-foreign-relations`, `constitutional-rights` and `tax`. Six
labels have no row, so the block cannot measure a labeler on them.

**The frame's commands.** `fedcourts qp-corpus --frame petition-dockets`
writes the extract, held to the petitions with a committed case directory
under the data root, which are the ones a published surface lists. It is
batched by the petition frame's rule against this block and this frame's own
labels file, under its own seed, with the same sidecar and the same refusals;
it takes neither `--all` nor `--reference-only`. One clause differs: the fill
goes to the newest Term's unlabeled petitions first and works back a Term at
a time, split across a Term's fee classes in proportion, because these labels
serve a weekly reader of the current Term and the back Terms are several
batches deep. A batch is therefore not a sample of the frame's Term mix, and
its strata say which Terms it took; agreement is measured on the block, which
every batch carries whole. `fedcourts qp-topics --frame petition-dockets`
measures a batch against the block under the same gate and accrues
`data/qp-topics/qp-topics-petition-dockets.json`, every row stamped
`docket-only`. A reference member publishes the block's label.

**Which label a reader takes.** A petition labeled here can later have its
questions stored and be labeled from them in `qp-topics.json`; the extract
drops it from this frame from then on, and its row here stays. A reader that
pools the two files takes the `qp-topics.json` label where both exist, and
reports the docket-read rows apart.

**The docket pack's cut.** `fedcourts docket` renders these labels as a
section of their own, *Cert petitions with no stored questions by topic, read
from the docket*, from a gate-passing labels file, and as a `cert-docket-only`
column of the topic mix by stage. Neither is added to the question-presented
section or to the `cert` and `merits` columns: a petition the published
question-presented cut labels is counted there and left out here, the pack
carries how many were, and no figure in the pack sums the two. A
question-presented labels file that is absent or below its gate publishes no
label, so it takes no row out of this cut, and the forecasts-by-topic cut
reads the pair the same way. The section's
scope string says what a share from it can bear:

- The frame is a selection. It is the petitions with a committed case
  directory that hold no stored questions, so the section's in-scope count is
  not its frame, most in-scope rows were never labelable here, and no
  weighting recovers the docket. The string states the newest batch's own
  count of the frame and the labeled rows the artifact then held, at that
  batch's corpus vintage. This frame gains a petition when one is listed and
  loses one when its questions are stored, while the labeled row stays in the
  file, so the labeled rows are not a part of the frame count: the share is
  stated as a ceiling and left out once the file holds more rows than the
  frame.
- The fill is ordered. The reference block rides in every batch and the rest
  is filled newest Term first, so until the frame is labeled out the mix is
  weighted toward the newest Terms and the block, and a Term the fill has not
  reached holds only its block rows or none. The string states the
  reference-member count and the count filled newest Term first, and no
  over-representation factor, because an ordered fill has no
  inclusion rate to take a ratio of. It carries the campaign caveat of *The
  coverage caveat* too.
- `unclassifiable` is a rule on a thin docket, and how much a docket holds
  before the Court acts tracks how the petition fared, so the disposition
  split across buckets is partly a split on docket thickness and the section's
  base-rate column is not comparable to the other sections'. The topic mix
  prints a subject-bearing companion column for this stage on the terms the
  interim one has.
- The agreement figure under the table is the gate's reading against the
  block, printed so the gate can be audited and not yet quotable, for the
  reasons the reference block's paragraph above gives. The labels the block
  cannot measure are named under it, the six it holds no row for among them
  wherever one publishes a bucket.
- A difference between the `cert` and `cert-docket-only` columns is not a
  difference in subject between petitions with and without stored questions:
  the frames are chosen on different terms, and a caption and docket entries
  name some subjects far more readily than others.

**The run mode.** `qp-topic-label-petition-dockets` on `run-analytics` is the
labeling lane's jobs over this frame: the same extract job, review hold,
agent fences, measure step, spend record and publish job as the petition
mode, with the frame, the labels file's name and the fixed branch
`qp-topics/petition-dockets-refresh` the only differences. It is dispatch
only, with no cron. The labeler reads the labeling prompt's section for this
frame. The frame has no replicate mode, so the gate it is held to is the one
the petition and application replicates were read on, and no replicate
series stands behind it here. A run below the gate writes nothing, so the
committed labels file holds only batches that cleared it. The labels
file's place in the disclosure exception is argued in *The reference set*.

## The reference set

`data/qp-topics/qp-topic-reference.json` — labels for 353 cases, assigned by
reading the stored `questions-presented` texts under this document's rules
(text-only, primaries only), recorded against the Court's docket numbers and
joined to canonical case ids. The labels are therefore keyed to the text as
stored when they were assigned: a run of `fedcourts
backfill-questions-presented --apply` rewrites some of those texts, so the
entries whose text it changes are re-read before the set backs another
measurement — an entry labeled off a fragment is not evidence about a labeler
that now sees the question. When a run joins its labels to this set, the
docket numbers compare with the Court's `*** CAPITAL CASE ***` marking
removed: the marking is a flag on the case rather than part of its number, the
extract carries each row's stored spelling (unmarked wherever the row was
written or refreshed since ingest began stripping it), and a reference row
recorded with the marking names the same docket. The set is two blocks with
different rater processes, both disclosed: the **founding block** (189 cases,
a single agent session, no second pass) and the **stratified supplement** (164
cases, labeled by **two independent blind agent raters**, whose 13 primary
disagreements were adjudicated case by case under this document's rules, with
the rationale recorded in the introducing change).

The supplement's draw is deterministic and its one defect is disclosed
rather than hidden: an every-k-th systematic sample in `case_id` order per
disposition stratum (inclusion 100/815 denied, 20/83 dismissed), where the
first GVR draw used floor spacing and so truncated the newest 28 of 87 GVR
rows out of eligibility — an exclusion that was IFP-heavy — and a corrective
second draw took every 2nd of that tail (14 rows, 10 IFP), bringing GVR
inclusion to 44/87 with the stratum's streams restored.

**The selection frame, disclosed in full.** The set is not a sample of the
QP-bearing population: it contains **every QP-bearing granted petition (149 of
149)**, 140 of 855 QP-bearing denials, 44 of 87 GVR and 20 of 83 dismissed
rows (13 QP-bearing rows were undisposed at the frame date and outside every
stratum); 248 paid / 105 IFP against a QP-bearing population of 725 / 462.
Founding-block composition measured against corpus pointer `0efacfd9…`
(2026-08-08); the supplement was drawn against the same pointer.
Three consequences bind every use of the set:

- **Agreement is measured per stream, and the bar on publishing stands.** The
  founding block covers the grant stream; the supplement is the denial- and
  GVR-stratified block a published cut's quality was conditioned on. The block
  exists and every batch **covers** it: the first cleared all 353 entries of
  both blocks with none uncovered, which is the coverage condition a published
  cut waited on. What that does not give is a rate *for* the supplement — the
  pooled figure is identical however the disagreements fall between the blocks,
  and the set is grant-enriched by design, so the pooled rate still certifies
  the grant stream and a denial-dominated cut is not certified by it.
  The committed artifact records a pooled rate only; the
  per-stream split is derived at measurement review by joining the reference
  to the corpus's dispositions (deliberately not carried in this file, where a
  stratum tag would sharpen the oracle below), and a labeler that fails the
  denial stream fails review regardless of the pooled gate. The dismissed
  stratum is thin (n=20) and the set's IFP share runs below the population's.
  The set carries **no sampling weights** — its strata are disproportionate by
  design — so it measures labeler agreement and must never be reweighted into
  a population topic distribution.
- **Membership is an outcome oracle.** Every QP-bearing grant is in the file,
  so presence still shifts the odds toward grant (149 of 353 members are
  grants, against ~13% of the QP-bearing population) and absence still implies
  non-grant as of the frame date — and the weakening the supplement brings is
  a fact about the *working tree only*, since the two-block history is one
  `git show` away and differencing revisions reconstructs each block's
  disposition mix. The file is committed, so it is in every cell's checkout:
  for that reason **no predict or evaluate cell may read anything under
  `data/qp-topics/`** — the cell prompts state the prohibition, any read of
  the path in a cell's logged tool calls is a flaggable leakage event on
  audit, and the cell workflows delete the directory before an agent starts,
  so in a cell's working tree there is nothing to read. The labeling run does
  the same in the one place a read would be self-defeating rather than
  leaking: it moves the directory out for the duration of its agent step and
  restores it from the commit before measuring, because agreement with a file
  the labeler copied from is agreement with nothing.

  **Batch membership adds nothing to this oracle.** A labeling batch (below) is
  derived from committed state and the frame: every reference member present in
  the frame, force-included, plus a draw over the rows the committed labels
  artifact does not yet publish. The force-include being **complete** is what
  keeps that innocent, and it is the reason the rule is written that way rather
  than as a sample: a batch carrying *some* reference members would make
  membership in the batch evidence about membership in the set, and the set
  encodes cert outcomes. The fill half is drawn from the complement of the
  reference set by construction, so it is outcome-uncorrelated — the draw sees a
  case id and a docket number, never a disposition.

  Batching does create one structure the whole-frame design did not have, and it
  is worth naming rather than leaving to be found: because the same reference
  rows appear in *every* extract while a non-reference row appears in exactly
  one, **intersecting two consecutive extracts recovers the in-frame reference
  membership**. Two whole-frame extracts would have differenced to nothing. That
  is accepted for one reason only — the reference set is itself a committed
  artifact in a public repository, so the intersection recovers a list already
  published — and it would stop being acceptable the moment that file were not.
  What the batch does bound is the *extract's* enumeration, which is one batch of
  the frame rather than the whole of it: a narrowing of the non-committed channel
  below, not a widening.
- **The set enumerates ingested-but-unpublished dockets, deliberately.** The
  great majority of the 353 case ids have no directory under `data/cases` — a
  small published minority does, and that share moves with every predict round
  — so this artifact
  is a stated exception to the boundary that committed surfaces do not
  enumerate the ingested corpus (`docs/security.md`). A growing published share
  does not weaken the exception or widen it: a published case already discloses
  its own identity, so what this set adds is the unpublished remainder, and it
  adds the same thing at any share. What it discloses is
  identity-level: every QP-bearing grant is a member (a complete enumeration
  of that subpopulation, recoverable from history even though the supplement
  mixes the working-tree file). That is accepted because the dockets named
  are maximally public (SCOTUS petitions, named on the Court's own site) and
  no QP text is republished; the extent-by-counts the coverage caveat also
  carries is the posture the docket pack already publishes. The exception is
  accepted for **exactly six committed labeling artifacts** — this set; the
  labeler's per-case labels file `data/qp-topics/qp-topics.json`, which every
  labeling run commits in full so a reviewer reads the labels themselves rather
  than a summary of them — every row, including the batches before this one, and
  each stamped with the batch and the source that published it; the
  application reference block
  `data/qp-topics/qp-topic-reference-applications.json`; the application
  labels file `data/qp-topics/qp-topics-applications.json`, the `qp-topic-v1`
  counterpart of the petition labels file, committed in full the same way;
  the docket-only petition reference block
  `data/qp-topics/qp-topic-reference-petition-dockets.json`; and the
  docket-only petition labels file
  `data/qp-topics/qp-topics-petition-dockets.json`. The application
  pair is argued below together, and the docket-only pair after it. Beside
  them, the exception covers
  **three hand references of the emergency-docket analytics**, argued last
  below. None of the nine is precedent for another: any further committed
  surface that enumerates the ingested corpus is argued here, before it
  exists.

  **What the second artifact adds, stated plainly.** Its own membership is
  **fetch-conditioned** — a case is in it because a questions-presented
  document is stored for it — which is weaker than this set's
  outcome-conditioned membership but not innocent: QP-bearing rows are
  grant-enriched by roughly an order of magnitude (see the coverage caveat), so
  presence is already a weak grant signal. The sharper effect is **joint**, and
  it is the reason to say so here rather than to argue each file alone. Because
  this set contains *every* QP-bearing grant as of its frame date and the labels
  file enumerates the QP-bearing rows of the labeling frame, the difference
  between the two committed files is, by construction, that frame's QP-bearing
  **non-grants** — the labels file supplies the frame this set's "absence
  predicts non-grant" inference previously had to range over. What bounds the
  pair is the labeling **frame**, and the labels file converges on it: the row
  ceiling bounds one extract, not the committed file, which accrues a batch a
  dispatch until the frame is clear. So the reconstruction is complete over that
  frame rather than capped at a slice of it, and it grows with the frame. That
  widening does not change the character of the inference, and it is accepted on
  the same ground as the first: cert outcomes are published on the Court's own order lists, so what
  the pair reconstructs is a public fact in a more convenient shape, and no QP
  text is republished by either. What it is *not* is a licence to relax the cell
  boundary — which is why the predict and evaluate prompts prohibit the whole
  `data/qp-topics/` **path** rather than the reference set by name, and why that
  path prohibition is what has to hold as artifacts are added under it.

  **The application block and the application labels file, stated
  plainly.** The block names 241 application dockets, and about four in five of
  them have no directory under `data/cases`. Its membership is
  **outcome-conditioned**. The sample is stratified on Term × input kind ×
  disposition (granted, pending, other) and drawn by a seeded hash within each
  stratum. Every `application-text` row is included, and each `docket-only`
  stratum is drawn at a common rate of about a quarter with a floor of two
  rows, so a small stratum is over-sampled (two of five Term-2026 `docket-only`
  grants, against about a quarter elsewhere). Two strata are complete, and they
  are named rather than left to be found:
  - **Every application with a stored application document is a member**, so
    presence says the pipeline holds that document.
  - **Every pending application was a member at the draw** (6 of 6: five
    through the `application-text` census and one through the floor on a
    one-member stratum). So once the application labels file names the frame,
    an application in it but absent from the block was decided at the draw
    date.

  For granted applications membership is partial (31 of 100), unlike this set,
  which holds *every* QP-bearing grant, so the block carries no "absence
  predicts a grant" inference.

  Once an application labeling run lands, the application labels file names the
  whole application frame (the live slice's non-extension applications, about
  850 at the 2026-10-26 pull), each with its `input_kind`. The joint effect with
  the block is bounded: the frame minus the block is the hash-unsampled remainder
  of the `docket-only` decided strata. It is an outcome class in one respect,
  decided at the draw, which the Court's own docket pages state for every
  application, and in no other: it holds about three quarters of the granted
  and of the other decided applications alike. What the
  frame adds over the block is the frame itself, the list of applications this
  pipeline holds, which is the compilation extent the exception exists to
  disclose. The `input_kind` on each row adds which of them have a stored
  application document, a fetch-state fact the coverage caveat already
  publishes as counts.

  It is accepted on the same ground as the petition artifacts. Application
  dockets are public by number, caption and entry on the Court's own site, and
  their dispositions are the Court's published orders. Neither file republishes
  application text or docket-entry text: they carry identifiers, an input kind
  and a subject label. Nor does it relax the cell boundary, since the predict
  and evaluate prompts already prohibit the whole `data/qp-topics/` path.

  **The docket-only petition block, stated plainly.** The block names 240
  petition dockets, and every one has a directory under `data/cases`, so it
  names no case the committed ledger does not. Its membership is
  **fetch-conditioned** and not outcome-conditioned: a member is a decided
  petition docketed in OT2021 to OT2025 whose questions presented were not
  stored at the draw, drawn across Terms by a seeded hash with no stratum on
  disposition. What it discloses is that fetch state, for 240 named dockets,
  and the size of the frame it was drawn from; both are compilation extent,
  which is what the exception exists to disclose. A member's petition is
  decided, but its case may carry a later event that is still pending, a
  granted petition's merits judgment for one; the label a cell would find
  here is a subject read from the docket that cell already holds. Joined with
  the petition labels file, it adds no outcome inference: the two were
  disjoint at the draw, a member whose questions are stored later can enter
  the labels file too, and absence from both says only that a petition was
  neither labeled from its text yet nor sampled here. The block carries identifiers and a subject
  label, and republishes no docket-entry text. It is accepted on the same
  ground as the others, and it does not relax the cell boundary, since the
  predict and evaluate prompts prohibit the whole `data/qp-topics/` path.

  **The docket-only petition labels file, stated plainly.** Its frame is held
  to petitions with a directory under `data/cases`, and the measure command
  refuses a row whose case has none, so, like the block, it names no case the
  committed ledger does not when a batch is cut; a row stays if a directory
  is later withdrawn. It converges on that frame a batch at a time, newest
  Term first. Membership is **fetch-conditioned**: a row says the petition's
  questions presented were not stored when its batch was cut, and the row
  stays after they are. Read beside the petition labels file, the two
  together sort the listed petitions by whether their questions were stored
  then, which is compilation extent and the same fetch state the petition
  labels file already discloses from its side. That state is weakly
  outcome-correlated, as the second artifact's is: stored questions are
  grant-enriched, so a row here is non-grant-enriched, and because the
  reference set holds every QP-bearing grant, a decided petition with a row
  here and none in the petition labels file reads as a non-grant. It is
  accepted on the second artifact's ground: cert outcomes are published on
  the Court's own order lists. The batch a row carries says when it was
  labeled. The file has no slot for an outcome: its only labeler-chosen
  fields are closed vocabularies and a flag, beside identifiers and stamps,
  with no docket-entry text. The input a label is read from is cut before
  the disposition entry with the Court's dispositive acts removed, except on
  a decided row whose docket reads no disposition, which is cut by its
  stored dates or not at all; requests for a response or the record,
  distributions and reschedulings are kept. The cell boundary is unchanged.

  **The emergency-docket analytics references, stated plainly.** Three
  committed, hand-built references under `src/fedcourtsai/` name application
  dockets by number for the `executive-success` cut (`docs/cli.md`): the
  policy-area labels `policy_areas.json`, the policy keys `policy_keys.json`,
  and the scope rule's hand reading `exec_action_hand.json`, which codes each
  application of a two-rater check in or out of scope with the government's
  side. Together they name a few hundred applications from OT2016 on, most of
  them with no directory under `data/cases`. Membership is **population-
  conditioned**, not outcome-conditioned: the hand reading holds the
  applications the scope check's rating rounds coded, filed in the
  replication's window (federal-side applications, the caption rule's
  in-scope and unknown rows, out-of-scope rows naming a federal agency or
  officer, and a seeded sample of the others), and the other two hold
  applications those cuts counted. So presence says the pipeline holds the
  docket and that it is federal-side or in the seeded sample, facts the
  Court's own docket page states; it carries no grant signal beyond what the
  Court's published orders already say, and differenced against the
  application labels file it reveals at most that federal-side status. Each
  row carries identifiers and a hand judgment (a scope, a side, an area, a key
  name), never application or docket-entry text; the policy labels' short
  notes summarize the docket's subject, with party names from the caption. It
  is accepted because what it discloses is a slice of the compilation extent
  over public dockets, and because a published replication of a public tally
  is only checkable if the reading it applied is published with it. Nothing a
  predict or evaluate cell reads is derived from the three, and none carries
  an outcome.

  **One non-committed channel — carrying three artifacts — is in scope too,
  because the boundary is about disclosure and not about git.** The labeling run's extract (`fedcourts
  qp-corpus`) is both things no committed surface carries — the stored petition
  text and an enumeration of the QP-bearing ingested population, bounded by the
  labeling scope and by the extract ceiling rather than running to the whole of
  it — and the
  run mode passes it between its two jobs as a GitHub Actions artifact. This
  repository is public, so that artifact is downloadable by any logged-in user
  for its retention window, which the workflow sets to the shortest GitHub
  offers (one day) and which fires on every dispatch, including runs whose gate
  fails and which open no PR. It is accepted on two grounds and no others: the
  population it enumerates is the one the committed pair above already
  discloses, and the text is petition PDFs fetched from supremecourt.gov —
  public records of the Court, outside the CC BY-ND term that
  `docs/data-sources.md` applies to CourtListener's own content and that keeps
  the rest of the corpus access-gated. It is *not* accepted as a general route
  for corpus content into Actions artifacts — the one other lane on this
  footing, the case-summary lane (`docs/case-summaries.md`), is argued there
  and holds itself to supremecourt.gov content — and it is the reason the extract
  command refuses to write anywhere inside the checkout: the run artifacts are the
  sanctioned copies, and they are meant to be short-lived. Encrypting it under a
  run-scoped key, or collapsing the two jobs behind step-scoped credentials so
  the extract never leaves the runner, would close the channel outright; both
  cost more than the exposure is currently judged to be worth, and that judgment
  is the thing to revisit if the extract ever carries more than this. The
  application extract (`qp-corpus --frame applications`) carries more, and the
  `qp-topic-label-applications` mode uploads it the same way, as the
  `qp-topic-label-petition-dockets` mode uploads the docket-only petition
  extract, a gate-refusing dispatch included: captions, courts below and
  pre-disposition docket entries of petitions the committed ledger already
  lists, read from the Court's own docket pages, so it stands on the same two
  grounds, and what it adds is which listed petitions held no stored
  questions when the batch was cut. The application extract is batched by
  the petition extract's rule, and the frame (about 2,200 rows) exceeds the row ceiling, so a batch carries
  up to the ceiling's worth of the application frame and its
  kept application texts, a gate-refusing dispatch included, and it names the
  full frame before any committed labels file does. It is accepted on the same
  footing for the same two reasons. The frame it names is the one the
  application labels file names. And what it carries is
  public-record content served by supremecourt.gov: the court below and the
  docket entries come from the Court's docket JSON, the caption from a live-slice
  row whose caption is that docket's own, and the application text from
  applicants' filings as the Court publishes them, read by a fetcher that
  refuses any other host.

  The labeler's **turn-by-turn transcript** (`qp-label-transcript`) rides the
  same channel under the same terms, because it is the same bytes one step
  later: the agent reads the extract, so its transcript necessarily embeds the
  QP text, and what it adds is the agent's own turns — the kickoff prompt, its
  reasoning, and every tool call's input and output, which is exactly why the
  scan below exists. It exists
  because a run that reports success while writing no labels is undiagnosable
  from the summary block alone, and each re-run costs real model spend — so
  the transcript is uploaded on every path the action survives (a
  gate-refusing run is as diagnostic as a no-output one; a hard step-timeout
  kill is the one path that leaves no file to capture), only after a
  secret scan over the
  transcript passes (a hit withholds the artifact and says so — the collect
  job's withhold-and-continue posture, minus its trigger-issue report, since a
  dispatch mode has none; the transcript surface suppresses exactly one rule,
  the generic entropy one, whose conviction of the transcript's own tool ids
  would otherwise withhold every real file — the structured credential
  shapes, which cover the labeler's exchanged tokens, and the
  keyword-assignment rule stay on), and under the same one-day
  retention as the
  extract, for the
  reasons argued above rather than a second, looser rule for the same
  disclosure class.

  The **labels the run actually wrote** (`qp-labels`) are the third artifact,
  and the one that exists for the path the other two miss: a labeling step
  killed at its cap leaves no execution file at all, so the transcript is not
  withheld but absent, and the file the labeler was landing slices into dies
  with the runner. It is uploaded on every outcome the runner survives, only
  after its own secret scan passes, under the same one-day window — and the
  job summary states its line count whether or not the file travels, since
  that line is arithmetic over the file rather than anything read out of it
  and the count alone separates a slow labeler from a stuck one. What bounds
  its disclosure is not the labeler's good behaviour but its reach: the
  labeler can read the extract, which this same run already published under
  the same window, and the public checkout, and nothing else — `data/qp-topics`
  is moved out of its tree before it starts. By contract the file carries case
  ids, docket numbers, primaries and the recorded `secondary` / `vehicle`
  facets, and no petition text; nothing between the labeler and this artifact
  enforces that, which is the point of scanning it. What it is *not* is the
  published labels file — that one is written by `qp-topics` only when every
  extract row came back in vocabulary, and this one is uploaded before that
  command runs, so it travels on the refused runs and the accepted ones alike.
  It therefore takes the transcript's control rather than the published file's:
  the same scan, on the generic surface where the entropy rule stays on, since
  nothing in a labels line is high-entropy by format.

  That scan decides what an agent-written file may publish, so what it
  *imports* is as much a part of the gate as what it reads. `setup-python-env` installs this project editable,
  which would put the labeler's own tree — and its gitignored venv — on the
  scanner's import path, where the tree-pristine assertion cannot follow: that
  assertion compares tracked files, and an untracked module or a `.pth`
  dropped into the venv is invisible to it. So the scanner is built after the
  agent exits, from a second checkout of this run's commit fetched from GitHub
  into a path of its own — cleared first, since a `.git` left there would be
  reused rather than replaced, and then verified to be this commit and nothing
  else, ignored files included — installed into a venv inside that fresh tree,
  resolved through a package cache inside it, and built on a managed
  interpreter downloaded into it. No part of the scanner's source or its
  site-packages comes from the labeler's tree, its venv, its object store, or
  the caches uv keeps in the runner user's home. The import path is not the
  only way into a process, so two more levers close with it: git reads no
  global or system config for that clone (`core.hooksPath` and
  `init.templateDir` are code, and both fire during a checkout), and the
  install and the scan both unset `PYTHONPATH`, `LD_PRELOAD` and their kin —
  and run Python with `-P`, since `-m` would otherwise put the working
  directory first on the import path — because the runner applies every
  earlier step's `$GITHUB_ENV` writes to later ones and the labeling step's
  subprocesses can append there. The toolchain that builds the scanner is held
  the same way: `uv` against a digest recorded before the agent ran, and PATH
  pinned to the root-owned directories so `git` is the image's. A tampered
  tree therefore keeps its transcript — the capture exists to diagnose exactly
  that run, and the scan does not have to trust the tree. The pristine
  assertion gates the measure step instead, because a rigged *number* is a
  different threat from a stolen key. What the isolation still trusts, and why
  that set is the bound rather than the mechanism, is stated as an invariant in
  [SECURITY.md](../SECURITY.md).

  Four steps stand between an agent-written file and its artifact — clear the
  scanner path, check the scanner out afresh, install it into its own venv,
  scan — and all four are `continue-on-error`, so a scanner that fails to build
  costs the run its diagnostics rather than its labels: the published labels
  file is the measure step's and never passes through here. The build runs
  whenever there is something to scan — a transcript, a labels file, or both —
  so the capped run, which has no execution file, still gets one. Each step is
  `if:`-gated on its predecessor's outcome, so a failed build **skips** the
  scans rather than running whatever sits at the scanner path; each upload is
  gated in turn on its own scan having succeeded, so an artifact is withheld
  silently, via the skip — read the step outcomes on the run, not the summary,
  to tell a withheld artifact from one that was never asked for. The
  label-line count in the summary is outside all of it, and says what the run
  produced even when every scan withheld.

**What a measurement is.** The quantity any labeler run produces against this
set is *agreement with the reference raters*, not accuracy — reference error
and labeler error cannot be separated, least of all on the boundary labels.
Every reference rater was an agent session, so agreement with an agent
labeler of the same model family partly measures shared convention; that
caveat travels with any reported number. The recorded instruments are:
overall agreement with `n=`, per-label agreement with `n=` (floor-gated,
below), and the 3×3 confusion matrix on the
`constitutional-rights` / `criminal-law` / `civil-procedure` triangle (172 of
353 entries), written into the labels artifact alongside the labels
themselves. All four describe the **most recent batch** — the artifact accrues,
so its headline agreement block is one run's measurement over a file many runs
built, and the per-batch figures are in the artifact's own `batches` ledger. A
rate quoted from that file certifies the batch that produced it, not the labels
beside it.

**Reliability is measured on the supplement, and only there.** Across both
supplement draws, two independent blind raters agreed on 151 of 164
primaries — **92.1%** (denied 91/100, GVR 43/44, dismissed 17/20), against a
largest-class floor of ~26% and chance agreement of ~13% on that mix. Read
it for what it is: the task's **pairwise reproducibility on the
denial/GVR/dismissed stream**, design-weighted by the sample (population-
weighted it is ~91.3%, and for a denial-dominated extract the applicable
figure is the 91.0% on n=100). It is *not* a ceiling on agreement with the
adjudicated reference: the adjudicated labels coincide with one rater's on
~98% of supplement rows, so an honest third labeler is *expected* to score
above the pairwise figure, and the founding block — 189 of the 353 entries —
has no measured reliability at all. Adjudication is disclosed beside the
number it shaped: 13 disagreements were resolved by the integrating session
that also authored these rules (same model family as both raters), 10 of the
13 to one rater's reading — a split n=13 cannot distinguish from chance and
is disclosed, not defended — and the adjudicator was **not blind to
disposition** (it saw stratum tags for the first 12, and the corrective GVR
draw is single-stratum by construction). The publication gate: a labeler
whose overall agreement
on the measured stream is below **80%**, which labeled fewer than **90%** of
the reference cases in its extract, or whose triangle confusion matrix is
unpublished, publishes nothing — `fedcourts qp-topics` enforces the first two
mechanically and refuses to write.

**The bounds that matter** are boundary agreements, not the overall rate: the
triangle (n=172), criminal vs habeas (n=95 combined), criminal vs immigration
(n=86 combined, the §1325/§1326 boundary exercised by exactly one text), and
the `unclassifiable` rate (n=14), which sets the denominator of every
published share.

**Per-label support floor.** Five of sixteen labels have fewer than 10
reference examples (`environment-energy-and-property` 6, `immigration` 5,
`intellectual-property` 5, `election-law` 5, `tax` 3). Per-label agreement
under the floor is **unmeasured in v0**: it is reported as a raw count, never
as a rate.

**The vehicle flag is structurally sparse under this contract.** Across the
44 GVR-disposed supplement texts, the raters flagged three vehicles — each
time both raters independently, each a hold-for-a-named-lead-case ask —
because a stored QP text is written before the disposition, so a text-only
labeler sees "vehicle" only when the petition itself asks for the hold. The
GVR-stratum correction the flag was declared for is therefore bounded near
7% of that stratum in v0; a cut must not lean on it.

**Contamination.** Six near-duplicate pairs in four clusters sit inside the
set (5-gram Jaccard ≥ 0.5): two founding-block pairs (`firearms`,
`sovereignty-and-foreign-relations`), one GVR supplement pair — so the GVR
agreement cell rests on 43 independent texts — and a `firearms` triple that
spans the two blocks. The same coordinated-filing clusters the coverage
caveat names, present in the baseline too.

Relabeling an entry is a judgment change and travels in its own reviewed
diff. The set exercises every label in the vocabulary, and
`tests/test_qp_topic_reference.py` pins that property, the canonical
serialization, and key uniqueness.

## The coverage caveat

Any published topic distribution must carry this scope, because QP presence in
the corpus is a **document-fetch artifact, not a sample**:

- Coverage is zero before Term 2023 and thin, uneven, and growing after:
  3.3% of walked Term-2023 rows (138/4,222), 10.0% of Term-2024 (384/3,858),
  16.1% of Term-2025 (665/4,135), measured at corpus pointer `0efacfd9…`
  (2026-08-08) — a fetch-state fact a later walk will change. Term-over-Term
  topic comparisons are unsafe.
- QP-bearing rows are **grant-enriched by roughly an order of magnitude**
  (the exact ratio varies by Term, and the
  newest Term's ratio is censored by still-pending petitions), and coverage
  is far higher on paid dockets than IFP, so the labeled mix under-represents
  the in-forma-pauperis stream, where `criminal-law`, `firearms`,
  `constitutional-rights`, and `unclassifiable` concentrate.
- **The labeled rows are the QP-bearing part of one frame, and it is the
  published cut's own frame.** `qp-corpus` selects the live/historical slice's
  modern discretionary-cert petitions — the same frame the docket pack's topic
  section is computed over — so every labeled row has a published home and no
  QP-bearing row in that scope is unlabelable. What the two are not is one
  count: `<N>` in the scope string is the whole in-scope population, while the
  labelable frame is its **QP-bearing** part, which is smaller by a document-fetch
  gap. So `<n>` of `<N>` is not the labeled share of the frame, and the scope
  string keeps the two apart rather than leaving them to be read as one — it
  states the share separately, from the frame count the batch's ledger entry
  carries, and says the split is unrecorded where that entry has none. The frame
  is keyed on the **docket form** (the Term-prefixed
  `YY-NNNN` number), not on the writ sought, so it takes in the whole
  case-opening filing family a cert-form docket can be opened by: a mandamus or
  habeas petition, and a direct appeal's statement as to jurisdiction, all of
  which store under `petition` and derive questions the same way. "Modern
  discretionary-cert" therefore names the form these filings share, and a
  direct appeal inside it is mandatory jurisdiction rather than discretionary —
  a small, docket-form-honest widening of what the section describes, not a
  second population. An *application* is a different form and never enters: no
  questions-presented row is derived from one, and applications are labeled
  under their own contract (*Applications* above). The extract does **not** narrow to the predict-scope segment,
  which is the tempting narrowing and the wrong one; the reason is in *Batching:
  how the frame gets labeled* below, and it is a measurement-integrity reason rather
  than a statistical one.
- **No reweighting recovers the docket.** Topics exist only for QP-bearing
  rows, and QP presence is itself outcome- and stream-correlated, so a
  topic share over every stored row is still a share of *QP-bearing rows only* —
  the missingness is non-ignorable, and nothing in this repository turns the
  figure into a share of the docket.
- Coordinated filing campaigns (near-identical petitions filed in clusters)
  mean a naive share partly counts campaigns rather than subjects; a
  published cut says so, or publishes a companion de-duplicated on
  near-identical normalized QP text, stating the equivalence it used.
- Extraction is lossy at the edges: some cases with a stored petition yield
  no QP text, the extractor sometimes captures the wrong page, and a text can
  open mid-sentence when the heading sat on the prior page. A capture the
  extractor cannot vouch for is stored as an **empty** text, which `qp-corpus`
  skips, so it never reaches a labeler and never enters a denominator — read
  "QP-bearing" as text-bearing throughout. `unclassifiable` absorbs what does
  reach the labeler and is published, never dropped.

The caveat travels **inline**: every published share renders with a one-line
scope string beside it, of the form
`(QP-bearing rows only — <coverage>; grant-enriched; primaries only; not
docket-representative)`, with the numbers of the corpus it was computed from. A
section-level caveat does not survive a quoted number; the scope string does.

`<coverage>` is stated in the frame the cut is computed in, and the two frames
are not interchangeable. A **per-Term** cut states `<pct> of walked Term-<T>
rows` against that Term's serial census, the frame the coverage figures above
are quoted in. A **pooled** cut — the docket pack's, computed over the whole
modern discretionary-cert live slice — states `<n> of <N> in-scope ingested rows
labeled`: counts, because a pooled percentage against a census that spans Terms
of 0% and 16% coverage reads as a coverage level no Term has, and *ingested*
rather than *walked*, because the cut counts the rows on hand and the walked
serial count is a census of docket numbers. A pooled cut must also say that coverage is
uneven across Terms, since its own ratio cannot show it.

The word *labeled* is load-bearing, and the scope string carries two further
mandatory clauses behind it. The gap between `<n>` and `<N>` is two different
things at once — rows with no stored QP text, and QP-bearing rows whose labeling
batch has not come up yet — and a reader who takes the whole gap for a fetch gap
reads the labeled subset as whatever the extractor happened to reach, while one
who takes it for a batching gap reads `<n>` of `<N>` as the labeled share of the
QP-bearing frame. It is neither, so the first clause **names both gaps and sizes
the second of them**.

Sizing it takes a number neither the pack nor the labels file can derive: how
many of the in-scope rows carry a labelable questions-presented text — the frame
`qp-corpus` cuts from, after the rows with no docket number or no stored text are
skipped. The extract
job measures exactly that when it cuts a batch, so the count travels from there
to `qp-topics` as a **value** — a job output, then a `--frame-rows` flag — and
lands on that batch's ledger entry (`frame_rows`). A plain integer carries none
of the draw's shape, so the `.batch.json` sidecar it is read from stays on the
extract runner: what the labeling job must not learn is which of *its* rows are
which, and a frame size says nothing about any row. The flag is
optional and the field nullable, because a batch can land without one — the
artifact's first carries none, and the integration scenario's canned legs cut no
frame to count. Where the newest batch carries no count the clause falls back to
saying the split is unrecorded.

What the clause then states is the **artifact's** figure at the **batch's**
corpus vintage: that batch's frame, and the labeled rows the artifact held once
it landed. It is deliberately not this pack's labeled count over that frame —
the frame grows with every pull, so pairing a later pack's numerator with an
earlier batch's denominator is arithmetic across two blobs, which is what a
published share must not be. The pack's own `<n>` of `<N>` stays beside it,
measured over this blob, and the two are not the same ratio.

Stating the vintage is not the whole of it, because the two blobs are ordered:
the frame grows with every pull while the labeled count moves only when a batch
lands. So the batch's share is a **ceiling** on the share of the frame as it now
stands, and the clause says so. A caveat that errs is why the unmeasured form is
published as a bound at all, and a measurement that quietly errs the other way
would be the worse figure of the two; the direction travels with the number.

The second clause states **how the labeled subset was drawn, and on
what unequal terms**. The labeled rows are two populations: the hand reference
set, which rides in every batch and is therefore included with certainty, and a
Term × fee-class-stratified, seeded-hash draw of the remainder, included only as
its batch comes up. Both then count once in the table. Until the frame converges
the reference block is over-represented by the ratio of those two inclusion
rates, and it is grant-enriched by design and carries no sampling weights — so
the clause states both counts and that ratio. The drawn rows' own denominator is
the QP-bearing part of the pool they were drawn from, which is the same frame
count the first clause needs: with it the factor is **measured**, over the
frame's rows outside the reference block, at that batch's vintage; without it,
only the whole in-scope count outside the block is on hand, and dividing by the
larger count overstates the factor — the direction a caveat may err in — so it
publishes **as an upper bound** rather than as arithmetic over a population the
draw never ran on. Either way it says outright that this mix is
not the frame's while any of the frame is unlabeled. No reweighting in the pack
corrects it: each row counts once, the force-included rows among them.
The unlabeled remainder is outstanding rather than excluded, and
the distortion closes on its own as the frame clears. The measured factor closes
with it, to 1.0x; the bound does not, since its denominator keeps counting rows
no batch could reach, and a cut publishing the bound says so.

Beside the table, each bucket publishes the **rows on hand** behind it and the
reference-sourced share of them. Every count in the cut is a count of rows,
each one petition, so a bucket's `n=` is its resolved rows on hand, and on a
frame this thin the smallest buckets are a handful of petitions.
A bucket under the same support floor the reference set uses per label is named
outright as a split to read row by row rather than as a rate. The reference
share is per bucket because it is not uniform across them: the block holds every
QP-bearing grant it could reach, so it inflates the grant-heavy topics most and
no single factor de-biases a row.

## Forecasts by topic

`fedcourts topic-cut` joins every committed forecast to its case's topic and
reports, per forecast moment (the `stage@moment` block every board aggregates
on) and per topic, how many forecasts there are and how each predictor's record
reads over them. It is the reader that answers "what are we forecasting, and
how are we doing, by subject?" across the cert, interim and merits moments.

- **The join key follows the stage.** A cert or merits forecast is a forecast of
  a petition, so it takes the petition's `qp-topic-v0` label from
  `qp-topics.json`. An interim forecast is a forecast of an application, so it
  takes the `qp-topic-v1` label from `qp-topics-applications.json`. Both join
  on `case_id`. A labels artifact whose recorded agreement is below the
  publication gate is not read, just as the docket pack skips one.
- **A docket-read label is a row of its own.** A cert or merits forecast whose
  petition holds no `qp-topics.json` label takes the `qp-topic-v2` label read
  from its docket, where `qp-topics-petition-dockets.json` holds one, and is
  reported under the `petition-dockets` frame: its own rows, after the
  moment's question-presented rows, so a topic can appear once under each
  frame. The two are never summed. A case labeled both ways is counted under
  its question-presented label alone, so adding the docket-read file moves
  forecasts out of the `unlabeled` row and changes no other row. Each
  moment's labeled share stays the question-presented one, with the count of
  docket-read events beside it.
- **Nothing is dropped.** A forecast whose case carries no label is counted in
  an `unlabeled` row beside the topics, so a moment's rows sum to its whole
  forecast population, and the cut reports each moment's labeled share of its
  forecast events beside the rows. A case goes unlabeled because it sits
  outside the labeling frame (a docket newer than the frame's vintage, or
  outside its scope), because its frame is not fully labeled yet, or because
  its frame's artifact is missing or below the gate. The unlabeled row is
  therefore not a random remainder: the newest forecasts are the likeliest to
  be in it. A forecast cell is a predictor directory holding a committed
  prediction; one holding only a failed attempt is not counted.
- **Two populations per row.** `forecast_events` and `forecast_cells` count every
  committed forecast, scored or not and whatever its process version.
  `events_scored` counts events scored in any stratum, with the forward,
  retrospective and procedural counts beside it. It and the records read the
  scored cells alone, under the
  leaderboard's process scope (frozen by default, `--all-versions` for every
  version) and over the same stratify pass, skill terms, band facts and vote
  scores the leaderboard is built from. Each record is the board's own
  per-stratum aggregate (forward, retrospective, procedural) re-read over one
  topic's cells, so its columns, denominators and null rules are the board's.
- **Every row carries its frame's scope string.** The string states the labeled
  count against the frame, that a label is agreement with the reference block
  and not accuracy, that the unlabeled row is not a random remainder, that a
  topic's share is a share of this salience-selected ledger, and that a
  record's Brier skill is scored against the band's base rate. A figure lifted
  out of the cut keeps that caveat with it. The application frame's string
  also says that a docket-only label reads thin dockets as much as subject.
  The docket-read petition frame's says that too, and in place of the
  unlabeled-row clause says that a forecast with neither label sits in the
  petition frame's unlabeled row and that its labeling frame is filled newest
  Term first, so which forecasts carry a docket-read label is not random. It
  adds that nothing measures whether a docket-read label is the label the
  questions would have drawn, that a case labeled both ways is counted under
  its question-presented label, that the agreement figure is not quotable
  because the block's raters share the labeler's model, and that a record on
  these rows reads docket thickness as much as the predictor, since a thin
  docket tracks the outcome and a docket-read label can rest on entries later
  than the forecast.

The cut is **descriptive only**. Nothing is scored on topic, no board conditions
on it, and it carries no rank, no paired comparison and no topic baseline. A
topic row holds a handful of scored events, so a per-topic record is a split to
read event by event, not a rate to compare across topics or predictors. No
figure from it is published until the stats reviewer has read that figure.
A record's Brier skill is scored against the band's base rate, not the
topic's, and topic correlates with the outcome, so a constant base-rate
forecaster shows nonzero per-topic skill: a per-topic skill figure measures
how far the topic's rate sits from the band's as much as it measures the
predictor, and is never published as skill. Topic is also not exogenous to
which forecasts exist: salience selects what gets forecast, so a topic's share
of forecasts describes this ledger, not the docket.

## What one labeling run can hold

The extract is **bounded by what a dispatch can finish, not by how many texts
exist**. A labeling run is a single headless turn inside one job, and
`qp-topics` writes nothing until the labels file holds exactly one line per
extract row — so a run that outlasts its cap spends in full and publishes
nothing. Partial progress is not partial coverage: it accrues no row to the
published labels artifact, and the rows it did write are a diagnostic rather
than a down payment. They do survive the run as such — the slices the labeler
landed are uploaded as the `qp-labels` run artifact and their line count
reaches the job summary — which is what makes a mis-sized dispatch measurable
rather than merely wasted.
The cap that bites is the **labeling step's 40-minute clock**, set below the
surrounding job's so a runaway trips the step and still leaves a run to read;
the ceiling is derived from that one, since a bound sized against the outer cap
would admit exactly the extracts the inner one kills. The agent's turn cap
(`--max-turns`) is deliberately *not* the bound: it sits clear of the observed
pace, because the two caps fail differently. A step killed at its clock leaves
every row the labeler had landed on disk; a turn cap does not bite during the
run at all — the action fails the step **after the fact**, when a result it has
already accepted as successful turns out to have used more turns than the cap
allowed, so the complaint arrives with the whole file written. A cap set inside
the observed pace therefore buys nothing and costs a finished batch, which is
why publication keys on the label-line count rather than on the action's
verdict (below).

`qp-corpus` therefore enforces a ceiling (`LABEL_ROW_CEILING` in
`fedcourtsai.pipeline.qp_topics`) and sizes each run's extract to it. Its
value is a **declared budget, checked against an observed pace**: a
ceiling-sized extract labeled in full at `claude-fable-5` took 35.7 minutes of
the labeling step's 40-minute cap over **76 turns**, so on that run the clock
held with about four minutes of headroom. A later ceiling-sized batch at the
same tier also finished in full, in **128 turns**, whose wall-clock is unread —
so the pace measured over two complete batches is 76–128 turns for the same
1,200 rows, and the headroom figure rests on the shorter of them. That is the
argument for leaving the ceiling where it is rather than for raising it: the
clock cannot rise without the step cap rising first, the turn count varies by
nearly two to one across two runs of the same size, and the next complete run's
minutes are the number that would re-derive the headroom. The default,
`claude-opus-5-5`, has run complete batches on both frames, and a run's own
minutes are what measure its pace. The labeling
prompt states its budget as "whatever the extract holds" for the same reason —
one number, in one place, and no second copy to drift.

What a batch costs is measured per run from the labeler's own engine report:
at `claude-opus-5-5`, the default, a ceiling-sized 1,200-row batch has run at
$10.01; at `claude-fable-5` two have run at $60.16 and $37.48 (both full
batches, 847 new labels beside the 353-row reference set). So budget about $10
a run at the default and $40–60 at `claude-fable-5`. Every run's figure is
recorded (*Weekly runs, the review hold, and the spend record*, below), and the
planning rate a round is priced at before it runs sits above these
measurements (`fedcourtsai.planning_rates`).

### Weekly runs, the review hold, and the spend record

The petition and application frames each have a **weekly cron** on
`run-analytics` (the petition frame on Saturdays, the application frame on
Sundays; the schedule is in [pipeline.md](pipeline.md)), and a dispatch of
either mode runs the same jobs; the docket-only petition frame runs on
dispatch alone. A
run whose frame has nothing new to label — converged, or a batch the reference
set fills on its own — **stands down at the extract**: on a schedule
`qp-corpus --converged-ok` writes no extract and exits 0, and every later job
skips; a dispatch keeps the refusal, so an operator who asked for a batch hears
why there is none. A scheduled run also stands down while the frame's open
labels PR still holds an unmerged published batch: the next batch is cut from
`main`'s labels file, so it would label that PR's rows again, pay for them
again, and replace the PR on its fixed branch (`fedcourts qp-topic-pending`); a
dispatched round in that state waits on the hold instead.

**Every run waits on the review hold**, the per-round spend gate the predict,
evaluate and summarize lanes take (`src/fedcourtsai/review_hold.py`). The
extract job prices the round — the batch's rows at the labeler's per-row
planning rate, `fedcourts qp-label-plan` — and on `main` decides with
`fedcourts hold-decision --seam label` whether it auto-releases under
`config/review-hold.yaml`'s caps and trailing budget. A round that does not
waits on a maintainer's release, a dispatched one included: the dispatcher
releases it. A staging rehearsal always holds. **A refused batch is not retried
automatically**: while the newest gated run of a frame (published or refused)
was refused at the reference gate, the next round of that frame never
auto-releases, whatever its price, and waits for a maintainer — the hold's
summary names the refusal. The rule reads the frame's spend records below,
including those the frame's open, unmerged PR adds (from commits under a
GitHub App's bot identity, which is what the publish job commits as), so a
refusal still under review counts; a record dated after the round's plan keeps
the hold. The held retry is largely the same batch — cut deterministically
from the same committed state and scored on the same reference set — so
releasing it calls for a stated change (*Re-running after a gate failure*,
below).

**Every run's spend is recorded, whatever the gate decided.** A run refused at
the gate spends as much as one that publishes and writes no labels file, so the
spend is not a field of the labels artifact: each attempt of the labeling job
whose engine left an execution file writes one record,
`data/qp-topics/spend/<run_id>-<run_attempt>.json` (`fedcourts qp-topic-spend`,
the `QpTopicRunSpend` model), carrying the engine's token counts priced by the
rule every cell's `usage.json` is, the run's outcome (`published`, `refused`,
`incomplete` for a batch that reached neither, or `replicate` for a
reference-only replicate, below), and its gate figures
(agree, n, rate, floor) wherever it was measured. A model with no rate in
`pricing.MODEL_RATES` is priced at the entry that prices its token counts
dearest and named in `priced_as`, so no run's spend is dropped. A published run's labels PR carries the record beside
the labels file; a refused, incomplete or replicate run's record lands alone on the same
fixed branch, in a PR titled as a spend record of a run that published no
labels, with the gate figures in its body — onto the frame's open PR where one
is open, so a pending batch is kept. Neither is ever auto-merged, and both
must be **merged, not closed**: closing either drops its spend records from
the measured total, and a refused run's record from the hold's refusal rule,
which the PR body says. A run whose
labeling step left no execution file (the step-cap kill) has nothing to record,
and its step summary says so. These records are one of the three sources the
**measured spend total** sums — with the agent cells and the case summaries,
each windowed on its own stamp, `recorded_at` here — and that one total is what
the spend backstop (`tracking.yaml` `spend:`) and the auto-release budget both
read ([budget.md](budget.md)). A refused run's spend counts. The lane's
third frame, the merits side coder's `alignment-sides`
([merits-alignment-baseline.md](merits-alignment-baseline.md)), writes its
records to the same directory under its own frame name, so the hold, the
pending-batch stand-down and the measured total read them on the same rules; it
has no reference gate, so its runs are `published` or `incomplete` and carry no
gate figures.

### Replicates: how far one labeler moves between runs

Runs of one labeler on the same reference rows may land several points apart,
so a single run's agreement may carry a **run-level component** the binomial
error at the reference block's `n` does not capture. A fixed per-run
floor then refuses some runs on luck, and passes others on luck once retries
are allowed. The **replicate mode** measures that spread directly, and the
gate is read against it: the measured spread is small next to the margin
above the floor, so the publication gate is a fixed **80% per-run floor**
(*Gate against the measured spread*, below).

A replicate is a dispatch of `run-analytics` mode `qp-topic-replicate` (the
petition frame) or `qp-topic-replicate-applications` (the application frame),
with no cron. It runs the labeling lane's own jobs, hold and spend ledger with
two differences:

- **The extract is the frame's in-frame reference rows alone** (`qp-corpus
  --reference-only`): clause 1 of the batch rule without clause 2, so every
  replicate of a frame reads identical inputs, and the coverage floor still
  refuses one that would measure a sliver. The labeler reads the same prompt
  and the same row shape, and is not told it is a replicate; batch membership
  tells it nothing either, since every labeling batch carries the whole
  reference set too.
- **Nothing is published.** The measure step runs `qp-topics --replicate-out`,
  which makes the labeling run's joins (plus a refusal of any extract row
  outside the reference), writes the pooled agreement and the run's item-level
  record, builds no labels artifact, and exits 0 on either side of the gate.
  The publish job lands the run's spend record alone, on the frame's fixed
  branch, outcome `replicate`.

The record (`QpTopicRunSpend.replicate`, the `QpTopicReplicate` model) carries
the gate figures and, beside them, which reference rows the run matched — one
character per reference entry in `case_id` order — the count it labeled
`unclassifiable`, the per-input-kind split on the application block, and the
sha256 of the reference file it was measured against and of the labeling
prompt its labeler read. The reference entries are
committed already, so the match string discloses nothing a reader of the
reference file does not hold. **A replicate neither clears nor sets the hold's
refusal**: it measured the reference and published nothing by design, so
`label_refusal` reads `published` and `refused` runs alone, and a replicate
dispatched after a refusal cannot release the next labeling round. Its spend
counts toward the measured total like any run's, and its round is priced and
held like any label round's, at the in-frame reference row count — so while a
frame's last gated run stands refused, a replicate of that frame waits for a
maintainer's release too. Dispatch replicates **one at a time**: the lane's
jobs take per-frame concurrency groups, which keep one pending run, so a third
dispatch while one runs and one waits cancels the waiting one.

`fedcourts qp-topic-replicates --frame <frame>` pools the frame's replicate
records for one labeler model against the reference file as committed now and
under one labeling prompt (a record measured against another reference file,
by another model, or under another prompt is listed and left out, since a
revision of either would otherwise land in the run-level figure) and separates
the spread of the run rates into its two sources: **item-level noise**, the
variance the run rate would have if items flipping independently between runs
were its only source (`sum p_i(1 - p_i) / n^2`, estimated from the k runs
without bias), and the **run-level component**, the run rates' sample variance
less that term — the crossed items x runs analysis of variance estimator up to
a factor `(n - 1)/n`, since every run reads the same items and item difficulty
cancels from the run means. The split is linear on the probability scale and
treats items as independent within a run, so a component that cannot move an
item every run matches, or a chunk effect inside one session, reads as
run-level. It also prints the constant-labeler floor on the same items (every
rate reads against it), the run sd's 95% chi-square interval on `k - 1`
degrees of freedom — with a handful of replicates the run sd is itself
imprecise — each run's `unclassifiable` share, the always / never / flipped
item counts, Cochran's Q for a run effect, the per-kind split, and, apart, the
binomial error at `n`: item-sampling error, how far this block's rate may stand
from a frame's, a different estimand from the run sd and never a component of
one total; a gate has to reckon with both. Every figure is agreement with the frame's
reference on the reference block's own items: it says how far a next run on
these items may land, not how a labeler reads rows the block does not hold.
`--labels` adds a past labeling run's saved labels, read on the reference rows
it holds, to an exploratory pool beside the records; those runs are not
records, and a figure drawn from them says which runs it pooled and against
which reference. The command reads the committed records and any saved labels
it is handed, spends nothing, and chooses no gate.

#### Gate against the measured spread

Five replicates per frame, on the default labeler and the labeling prompt in
force when they ran, pooled by `fedcourts qp-topic-replicates`:

| | applications | petitions |
| --- | --- | --- |
| reference items | 241 | 351 |
| run rates | 91.3, 93.4, 94.2, 93.8, 93.4% | 92.6, 92.0, 91.7, 90.6, 91.2% |
| mean (constant-labeler floor) | 93.2% (38.2%) | 91.6% (23.1%) |
| run sd, 95% interval on 4 df | 1.12% (0.67–3.22%) | 0.77% (0.46–2.21%) |
| item-level sd | 0.85% | 0.62% |
| Cochran's Q on 4 df | 6.95, p = 0.14 | 6.21, p = 0.18 |

Cochran's Q detects no run effect at five runs (p = 0.14 and 0.18), and the
run sd's upper bound already covers any run-level component the point
estimates leave (about 0.7 and 0.5 points). The lowest run sits more than ten
points above 80%, over three times the upper end of either run sd's interval;
at those upper bounds each frame's mean sits about 4 (applications) and 5
(petitions) run sds above 80%, taking run rates as roughly normal. A per-run
floor at 80% therefore refuses a run of this labeler and prompt on agreement
by luck only with negligible probability. A run below it is not explained by
the measured spread, so a retry is no remedy for luck. So the
gate is the fixed per-run floor with no pooled or per-kind tier: a per-kind
floor would rest on the application-text stream's 35 rows, whose run sd
(2.86%) is the noisiest figure here. Retries stay disclosed in the run
records, and the weekly labeling round never retries on its own.

The reading holds for the labeler and prompt the replicates ran on. A new
labeler model or a revision of the labeling prompt starts a new replicate
series that the pool keeps apart, and a series whose run sd or lowest
run brings 80% within reach of a run's luck reopens the gate's form; the
floor itself does not move without a dated entry in
[freeze-record.md](freeze-record.md).

### Publication keys on the count, not on the agent's verdict

The workflow decides whether to measure and publish by comparing the label
lines the run left behind against the extract's own batch size — one line per
extract row, which is exactly what `qp-topics` refuses to publish without —
rather than by whether the labeling step concluded success. Counted the way
the labels file is read: non-blank lines, trailing newline or not, so the
gate's number and the reader's cannot differ by one. The batch size crosses
from the extract job as a value, because the extract file itself lands in the
one directory the labeler holds a Write grant over and a denominator counted
on the labeling runner is one the agent could shrink.

Three things hold alongside it. **A wasted run is still red**: a labels file
short of the batch is refused by a step of its own, out loud, because the
measure step it would once have died inside is now skipped for it and a
skipped step says nothing — and a labeling step that fails fails the job on
its own account, so a turn overrun is a red run that publishes anyway.
**A cancelled run publishes nothing**, since every one of these conditions is
`!cancelled()` rather than `always()`. And **the count is a screen, not a
substitute for the gate**: `qp-topics` still requires the labels and the
extract to be the same case set, keyed the same way, so a full-length file of
duplicates is refused there as any other malformed one is. Because a named
`if:` carries no implicit `success()`, the tree-pristine assertion is spelled
out in the measure step's own condition — measuring out of a checkout the
labeler rewrote is the one thing it exists to stop.

## Batching: how the frame gets labeled

The scoped frame runs far past the ceiling, and it grows. So a dispatch does not
label the frame; it labels a **batch**, and the artifact accrues one batch at a
time until the frame is clear.

**The rule.** When `qp-corpus` cuts an extract it derives the batch from
committed state alone (`derive_label_batch`), in two clauses:

1. **Every reference-set case present in the frame is force-included**, batch
   after batch. Those rows are the measurement, not the output: the publication
   gate needs 90% reference coverage and 80% agreement in *every* run, so a batch
   that carried only part of the set could not be measured at all. They are
   re-labeled each run and cost whatever the frame holds of the set — 353 of the
   1,200 rows against the blob pulled 2026-09-09 whose newest stored snapshot is
   2026-07-13, just under a third of each batch, and the standing per-run price of
   the measurement. Only *in-frame* members can be force-included, which is what
   the coverage check below turns on.
2. **The rest of the budget is filled from the not-yet-labeled rows** — those
   absent from the committed `data/qp-topics/qp-topics.json`, or all
   non-reference rows when no artifact exists yet. The fill is **stratified by
   Term × fee class**, allocated in proportion to each stratum's share of the
   unlabeled pool by largest-remainder apportionment, and ordered inside each
   stratum by a seeded hash of `case_id` (`BATCH_ORDER_SEED`, a named constant
   in `fedcourtsai.pipeline.qp_topics`).

**Why a hash and not an order.** `case_id` order is docket order, so any prefix
of the frame selects on Term and fee class — the two properties the text-only
contract works hardest to keep away from the labeler — and would make the
published topic mix a function of docket number. The hash is keyed on a fixed
constant rather than randomized per run, because the batch has to be a pure
function of committed state: re-deriving it on another runner, or after a
dispatch that died, must select the same rows, or a second run would re-label
what the first had already published. Term and fee class come back in
deliberately, as *proportions*. Be exact about what that buys: the hash is
independent of both, so an unstratified draw of the lowest hashes is already an
equal-probability sample and unbiased for the pool's mix. Proportional allocation
buys **variance reduction, not bias removal** — each batch's Term and fee-class
margins are exact rather than binomially noisy, which is what keeps an early
batch from being read as a Term or stream statement it is not.

**Rehearse from staging first.** The run mode's environments resolve from the
dispatching branch (see the `run-analytics` section of
[pipeline.md](pipeline.md)) and the labels-PR steps are fenced to
`main`-branch runs, so a staging-ref dispatch can publish nothing. What it
exercises is bounded by what the staging pair serves: the extract enforces
the reference-coverage floor against that corpus, so on a slice that does not
carry the reference set's texts the rehearsal runs the environment wiring,
the corpus read, and the floor's refusal — fail-closed, and itself worth
observing — and stops before the labeler. A rehearsal that does reach the
labeler (a staging pair seeded past the floor) runs it under the exact
production posture, and at the same batch price on the staging
workspace: a rehearsal is a real spend, and what it buys is the measured
block in the step summary, the transcript and labels artifacts, and the
label-line count instead of a wasted production batch. The labeler's
invocation posture itself needs no seeded
pair: the integration suite's `qp-labeler-smoke` scenario runs it over a
synthetic five-row extract at cents ([testing.md](testing.md)).

**No dispatch inputs.** There is nothing to choose and nothing to pass: the same
committed state always cuts the same batch, so the run mode carries no input for
it. The arithmetic — frame size, labeled so far, batch size, the reference share
and the coverage it makes, per-stratum pool and draw — goes to the extract job's stderr and
to a `.batch.json` sidecar beside the extract. It is deliberately **not** written
into the extract: that file is the labeler's whole evidentiary input, and strata
counts plus the selection rule are exactly what the labeling prompt forbids
reasoning from. The run mode uploads the extract by name, so the sidecar does not
travel to the labeling job either. One number out of it does, and only one: the
frame size, read in the extract job and declared as a job output the measure step
passes to `qp-topics` as `--frame-rows`. It is a value rather than the file
because the file is the draw's shape and the value is a population count — and
it reaches the deterministic measure step, which runs after the labeler is
finished, rather than the agent.

**Label once, and what publishes what.** The accumulating artifact is the union
of the prior artifact and the run's new rows, prior entries carried forward
unchanged. Two rules make that safe:

- **A reference-set row publishes the hand set's adjudicated label**, marked
  `source: reference`, never the labeler's. The labeler's call on those rows is
  measurement input: scored into the agreement rate, then discarded. So a labeler
  flip on a reference case moves that run's measured rate — the only thing it
  should move — and can neither block a run nor change a published row.
- **Every other row is published once**, marked `source: labeler`, because later
  batches exclude what is already published. There is no flip surface: no second
  labeling of a non-reference row exists to disagree with the first, and one
  arriving anyway stops the run as a derivation bug.

Each row carries the `batch` that first published it, and `batches` is a ledger
of every contributing run — its labeler, what it published, how many of those
rows were its own calls rather than the hand set's, how many rows it read, its
own agreement, floor and shadow figures, and the frame it was cut from where the
extract reported one — so a drifting labeler is readable
as a series rather than as one current number. Read that series carefully: every
batch is scored over the *same* reference entries, so the differences between
rows are one labeler re-labeling identical items, not independent samples. A few
points of movement is noise; only a sustained move reads.

**What is measured and what is published are disjoint sets, by construction.**
That is what a held-out gold set is for, and it is the design here — but it has a
shape worth stating rather than leaving to inference:

- **No published row is ever measured.** "353 of 1,200 rows measured" is not
  coverage *of the batch*; it is a rate over rows that share none of the batch's
  output.
- **The evidence base is fixed while the output grows.** `n` stays at the
  in-frame reference count for every batch, so the measured share of the artifact
  falls from just under a third at the first batch toward a few percent at
  convergence. The same passing rate licenses steadily more unmeasured rows.
- **The oracle fence is load-bearing for the measurement, not only for
  leakage.** The rows that decide the gate are exactly the rows whose labels are
  discarded, and the rows that get published count for nothing — which is safe
  only because the labeler cannot tell them apart. The `data/qp-topics/` move and
  the prompt's prohibition on inferring membership are what make that hold; if a
  labeler could identify measured rows, effort asymmetry would raise the reported
  rate above the labeling that is actually published, and no gate would see it.
- **The two populations differ.** The measured set is grant-enriched by design
  (every QP-bearing grant as of the reference frame date); each batch's published
  draw is denial-dominated. The pooled gate therefore certifies the grant stream,
  per batch, while each batch publishes hundreds of denial-stream rows — which is
  why the per-stream split at measurement review binds every batch, not just the
  first.
- **Re-running after a gate failure looks at the same rows.** The derivation
  is deterministic, so a second attempt is scored on the identical 353 entries
  against the identical threshold. That is the repository's own "tuned on the
  measurement set" warning, one level up: say what changed between attempts.
  Which is why nothing retries a refused batch on its own: the next weekly
  run's batch is cut by the same deterministic rule against the same
  reference set from a frame that may have grown since, so it is largely the
  same rows scored the same way, and it waits on a maintainer's release while
  the frame's last gated run stands refused. Releasing it calls for a stated
  change.
- **Convergence ends measurement.** Once the frame is clear no further batch
  runs, so the last batch's rate is the figure the whole artifact carries.

**Deliberate relabeling still exists**, and it is the only path that rewrites a
published row: a vocabulary version bump that changes a petition boundary, an extraction repair
that changes the text a label was assigned from, or a reference relabel — which
supersedes the published row from the new hand label and is counted in that
batch's `superseded`. All three travel in their own reviewed diff.

**The coverage floor is checked before the dispatch, not after it.** Every
reference case in the frame is in the batch and the labeler labels every extract
row, so the coverage `qp-topics` will measure is exactly the share of the
reference set the frame holds — knowable at extract time. `qp-corpus` therefore
refuses a frame below the 90% floor and says which number it is, because a frame
missing reference texts cannot publish however well the labeler reads, and
learning that at the gate costs a whole labeling run. This enforces the standing
gate earlier and more cheaply; it does not move it. **The measured state of the
frame**: all 353 committed reference cases are in it — 100.0%, above the
floor — against the blob pulled 2026-09-09 whose newest stored snapshot is
2026-07-13, in a scoped frame of 8,452 rows cutting a first batch of 1,200
(353 reference + 847 new). A reference case leaves the frame by losing its
stored questions-presented document — restoring the document through the
writer lane is what returns it — or in principle by scope drift, for which
the fix is not the same. Which strata any absentees fall
in is a question for measurement review — the set's strata are disproportionate
by design, so an absence skewed toward the supplement's denial/GVR/dismissed
blocks would leave the measured remainder more grant-skewed than the reference
set already is.

**Convergence.** Repeat dispatches clear the frame batch by batch. Against the
blob above — 8,452 rows, 353 reference members in frame, so 847 new rows a
batch — the historical backlog clears in **ten dispatches**. That figure moves
with the frame and with the reference set; it is arithmetic over two numbers, not
a property of the design. When nothing is left to label outside the reference
set, `qp-corpus` says so and exits non-zero rather than spending a run to
re-grade the reference and publish nothing — or, on the weekly schedule, stands
down cleanly — and the next batch arrives when the next pull grows the frame. It refuses on one more state for the same reason: a
reference set large enough to fill the ceiling on its own leaves no room to
label anything, which does not clear with the next pull.

Convergence is a claim about a **fixed** frame: each batch removes its fill from
the pool and nothing re-enters, so a fixed frame clears in a bounded number of
dispatches. A frame that grows between dispatches admits, in principle, a
high-hash row deferred while lower-hash arrivals enter its stratum. That stays
theoretical at any plausible arrival rate, since the fill is several times the
monthly intake and the deferred row's stratum share shrinks as the pool does.

Forward accrual is the smaller number. The Court dockets on the order of five
thousand cert petitions a Term and only the QP-bearing ones enter this frame, so
once the backlog is clear one batch absorbs a long stretch of new filings, and
the weekly run labels a batch whenever the frame has grown enough to owe one
and stands down otherwise. Treat that as a bound to re-derive from the
first cleared frame rather than a measured rate: the frame's recent growth is
extraction catching up with petitions already on hand, not the filing rate, and
the two cannot be separated until the backlog is gone.

**Why the scope stops where it does, and not one clause further.** The obvious
next narrowing is the predict-scope segment — the population the salience gate
actually spends on — and it is barred, on measurement grounds. On a QP-bearing
population the only predict-scope rule that bites is the in-forma-pauperis
exclusion, while the reference set spans both fee streams — its split is in
*The reference set* above, and roughly three in ten of its entries are IFP.
A paid-only extract therefore caps reference coverage near seven tenths, under
the publication gate's floor, so no labeling run could ever publish. Carrying
the reference set back in to restore the floor is worse, not better: an IFP row
*inside* such an extract would be a certain reference-set member, fee class
rides in the `docket_number` every row carries, and reference membership
predicts a cert grant — which hands the labeler a membership probe for the very
set it is measured against, on the one vocabulary whose whole justification is
that it is text-only. The extract frame is wide because a narrower one leaks
the measurement. If a future scope genuinely needs the paid segment, the
reference set has to move into that frame first.

One consequence worth stating plainly. The ceiling is not a lever: raising it
without raising the labeling step's cap buys a cancelled run rather than a
bigger artifact, and raising that cap means raising the job's too — the step
sits inside it deliberately — for a single agent turn measured in hours, which
is not a shape this repository runs. The scoped population **has** outgrown the
ceiling, and the answer is the batching described above: a documented, reproducible subset
with its own selection rule and its own line in the scope string, accrued until
the frame is clear — never a truncated one, because a prefix of `case_id` order
is a selection on docket number and would make the published mix a function of
it.
