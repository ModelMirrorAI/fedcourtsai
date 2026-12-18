# Milestones

Where the project is, and what each increment of funding buys. The scaling
plan is five milestones taken in order, each with the annual funding level the
project needs to reach **before committing to it**. Through the end of OT2026
the plan is held at milestones 1 and 2, whatever the funding
([Near-term focus](#near-term-focus-through-the-end-of-ot2026)). Dollar
figures are rough planning estimates built on the rates in
[budget.md](budget.md); the ledger re-measures them as each step lands. (The project's accountable forecasts are
its committed predictions, not this planning document.)

## Where things stand

The pipeline runs end to end at the **bootstrapping** level
([budget.md](budget.md)): three predictors (Anthropic, OpenAI, Google), each
cross-evaluated by three judges, forecasting a salience-ranked slice of the
paid SCOTUS cert docket and every interim event downstream of it, plus the
merits events of every plenary grant in predict scope, which sit outside the
gate ([salience.md](salience.md)),
at nine moments across the cert, interim and merits stages
([budget.md](budget.md), *What is forecast*, lists them). Milestone 1 below is
reached apart from its late-Term moment; milestone 2's watchlist is followed
and published as a feed, and its district-stage moments are forecast. Measured
committed model spend runs at about $1,300 over the trailing 30 days against
the $3,000 monthly envelope, most of it on the engines' previous models; on
the current ones an in-Term month projects to about the envelope
([budget.md](budget.md), *Scenario 1*).
The dated record of process-version freezes is
[freeze-record.md](freeze-record.md).

Forecast releases are anchored to the Court's calendar, so predictions
publish *before* outcomes exist and are scored *as* they arrive; an analysis
release between them measures the Court's record itself:

- **Release 1 — the OT2026 long conference (late Sept–Oct 2026).** Cert
  predictions committed before the conference, scored against the opening
  order list ([release-ot2026-long-conference.md](release-ot2026-long-conference.md);
  its reader-facing page is [release-ot2026-public-summary.md](release-ot2026-public-summary.md)).
  Published 2026-10-09 at the `results/ot2026-longconf` tag.
- **Release 2 — the executive branch on the emergency docket (November
  2026).** Not a forecast release: a replication, from the Court's own
  dockets and committed rules, of a published count of how often the federal
  executive won its emergency applications from 2017 to 2026
  ([release-ot2026-interim-exec.md](release-ot2026-interim-exec.md); its
  reader-facing page is
  [release-ot2026-interim-exec-public-summary.md](release-ot2026-interim-exec-public-summary.md)).
  Published 2026-11-11 at the `results/ot2026-interim-exec` tag.
- **Release 3 — mid-Term (~January 2027).** Timed to the January mop-up
  conference, the last at which a grant can still be argued the same Term.
  The leaderboard past the long-conference cohort, plus the pre-registered
  salience ranking and big-case scores.
- **Release 4 — end-of-Term retrospective (~June–July 2027).** The full merits
  docket resolves; the first complete Term of calibration and cost data
  ([release-ot2026-merits.md](release-ot2026-merits.md) is the skeleton and
  evidence plan for its merits part).

None of the releases depends on the funding below. Funding changes how much of
the docket, how many moments, and how many models a release covers, from the
first release after the end-of-Term one; through it, coverage is held
([Near-term focus](#near-term-focus-through-the-end-of-ot2026)).

Between releases, the site's email list carries three optional updates a
subscriber chooses: a **weekly Court update** (what the Court decided and did
on the cases the ledger follows, with no forecast in it), the **weekly
forecasts** (what resolved against what each model forecast, and the forecasts
newly committed) and a weekly **AI-cases
feed** (new rulings and major filings on the AI-case watchlist below, each
linked to the public docket). Each update's body is rendered from committed
data, and each send is a draft a person approves; neither update is scored.
A ruling in the AI-cases feed carries a short summary labelled with the
model that wrote it, from the summary lane. Still to come for the feed: that
slice's forecasts as an opt-in addition.
The feeds cost almost nothing beyond those summaries, so they sit outside the
scaling plan.

## Near-term focus: through the end of OT2026

Until the end-of-Term release, the project holds at milestones 1 and 2 and
works on the evidence the merits part of that release owes. Milestones 3 to 5
are not started before it. Data quality and bugs stay first, as in the
standing rank ([work-cycle.md](work-cycle.md)); the list below orders the
method work behind them:

1. **Data quality on the merits stream.** What a merits cell sees, and the
   vote, authorship and writing records stamped as opinions issue, since every
   Justice-level figure rests on them.
2. **The end-of-Term merits release.** What the merits part leads with, and in
   what order its evidence is read, is registered in a dated entry in
   [freeze-record.md](freeze-record.md), written while most of the merits
   docket was still undecided, and restated at the head of
   [release-ot2026-merits.md](release-ot2026-merits.md). The items
   [release-ot2026-merits.md](release-ot2026-merits.md) lists as owed are
   closed before publication, each by the deadline that document gives it.
3. **Evidence below the outcome.** Whether the Court affirms or reverses is
   the axis public crowds and published model studies already forecast. The
   ledger's distinctive record is the level beneath it: each Justice's vote
   read against the alignment baselines
   ([merits-alignment-baseline.md](merits-alignment-baseline.md)), the
   authorship claims, and the graded forecast of the Court's reasoning
   ([outcome-decomposition.md](outcome-decomposition.md)). Milestone 1's
   late-Term authorship moment belongs here.
4. **Merits forecast quality.** Each candidate change is read on a back-test
   comparison before it is registered (*What a back-test comparison is for*
   in [process-version.md](process-version.md)). The replay runs the grant
   and briefed moments only, and its figures are evidence for the decision,
   never a published score.

The watchlist's unbuilt parts under milestone 2 (the appeal stage, a listed
case at the Supreme Court, and forecasts in the feed) rank after these four.
The mid-Term release reads the ledger as it stands and needs none of the
scaling steps.

The cert stage is narrowed over the same period: the salience gate's
capacity is 4 petitions a regular conference and 8 the long conference
([salience.md](salience.md), *Capacity `N`*), a third of what milestone 1 was
reached at, the call-for-response and first-relist re-forecasts are switched
off, and the arrival random slice is closed to petitions filed after
2026-12-31. The merits stream sits outside that gate, so the narrowing
removes no merits forecast, and the interim reserve is a quota of its own
beside the capacity.

The reason for holding is that scale would not add to what the merits part of
that release can say, and that part carries the evidence item 3 describes.
The merits stream forecasts every plenary grant in predict scope, at each
merits moment the case reaches, by three predictors; `fedcourts
merits-coverage` censuses every grant for a committed merits forecast and
names each one without. More predictors would add cost at every stage without
adding a decided merits case, and the merits sample is the number of cases
the Court decides. More petitions would add to the cert retrospective's
sample, at milestone 3's cost. The hold does not reorder the scaling plan
below. Whether and when to resume it is decided after the release, on what
the release shows.

## The scaling plan

| Milestone | Model API / yr (cumulative) | Other / yr | **Funding needed / yr** |
|---|---:|---:|---:|
| 1. More prediction events (today) | ≈$22K (of the $36K envelope) | $7K | **≈$43K** |
| 2. The AI-case watchlist | ≈$24K (of the $36K envelope) | $7K | **≈$43K** |
| 3. All paid cases | ≈$47K | $28K | **≈$75K** |
| 4. Seven model developers | ≈$69K | $28K | **≈$97K** |
| 5. Prompt lenses | up to $120K | $28K | **≈$148K** |

Every column is cumulative: each row is the whole project's annual run rate
at that milestone, not the increment over the row above. The first two rows
sit inside the bootstrapping envelope, so their funding figure is that
envelope rather than the sum of the row. Other spend is assumed to step from the
bootstrapping to the scaling level at milestone 3, when volume starts to grow.
The model-spend column is priced at about $17 per fully evaluated SCOTUS
event, the pinned planning table's total as it stood when the plan was priced
(the table sums to $24.64, so the column reads about 30% low), and $30–60 per lower-court
event. The table prices the gemini pair at about $9.25 of each event, set
against the rate in force from 2026-12-01 ([budget.md](budget.md));
the scaling is rough from milestone 4, where more predictors change each
engine's share of an event. At milestone 2 the column sits inside the
bootstrapping envelope; on the measured cost below, today's row alone takes most of it at the top of the event count.

The column is the planning ceiling, and its event counts are the ones each
step was sized at: 850–1,100 SCOTUS events a Term before milestone 1's
moments, a few hundred more with them. Measurement moves both. The ledger's
recent pace reads to roughly 1,400–2,000 events a Term,
an extrapolation from six weeks, and a fully evaluated event on the current
models comes to about $11.20, part measured and part projected, and to about
$15.80 from 2026-12-01, once gemini's rate doubles
([budget.md](budget.md)). At that count today's row is ≈$22–32K at the
figure in force from that date, inside the $36K envelope, and ≈$34–49K at
the table's $24.64, which is inside it only below about 1,460 events. So the
envelope holds on the projection, with little to spare at its top, and on
the planning ceiling only near the bottom of the count. Milestone 3's event
count rests on the same first sizing and is owed a re-count from a full Term
on the ledger before that step is committed to. The table stays the planning
ceiling until a round of measured cells re-anchors it.

The order is deliberate. New moments are cheap and raise the value of every
case already covered, so they come first. The AI-case watchlist comes next
because it costs little and is built for its audience: at most a few dozen
events a year fit inside the bootstrapping envelope, and it is the project's
lower-court slice: district, appellate and state-court sourcing and their
costs are learned on it, at three predictors rather than seven. Full SCOTUS
coverage comes before more models because the project's claims are coverage
claims, and every later predictor multiplies over the events this step buys. New
developers come before prompt variants because a baseline for each model has
to exist before a variant of it means anything.

### 1. More prediction events — reached, within bootstrapping (≈$43K / yr)

Add the moments where a case's information set materially changes, starting
with the one the public cares about most. Every moment below is forecast
except the late-Term one:

- **Post-oral-argument** — every argued case, after the transcript is out
  (~60 events a Term). Declared, minted and forecast (`evt-argument-judgment`,
  moment `argued` on the merits stage).
  The live poll already stores each transcript the Court lists, as the
  `argument-transcript` document only this moment's cells are handed.
- **SG brief after a CVSG** — the Solicitor General's recommendation (~20).
  Declared, parsed, minted and forecast (`evt-brief-sg-disposition`, moment
  `sg-brief`).
- **Late-Term authorship elimination** — a fixed calendar date on which every
  still-undecided argued case is re-forecast, once the pattern of who has
  written from each sitting is visible (~25). The pattern is read but not yet
  declared as a moment: the live poll stores the Court's argument sittings, and
  `fedcourts authorship-tally` reads each sitting's authors and undecided cases
  as of a day from the per-opinion record. That record holds OT2018–OT2025,
  and the opinion-record standing sweep on run-seed's daily window keeps the
  current and previous Term in it; the live poll back-fills the sittings of
  every Term from OT2020 on, so the tally reads the Terms that record holds.
  The tally is context, not a claim. The claims it informs are declared as
  distribution claims (`majority-author`, `separate-writers`, *The authorship
  claims* in [outcome-decomposition.md](outcome-decomposition.md)) in a set
  version every merits moment names and the predict prompt elicits, scored
  against strictly-prior baselines; the late-Term moment still owes the eight
  tests.
- **First-relist re-forecast** and **call for response** — the strongest public
  cert-stage signals. Both are declared, parsed and minted, and both are
  switched off: the first relist (`evt-order-relist-disposition`, moment
  `relist`), which fires once per petition rather than at every relist, and
  the call for response (`evt-order-call-for-response-disposition`, moment
  `response-requested` on the cert stage). Their events open and resolve,
  their committed cells stay counted, and no new cell is minted at them,
  which leaves that spend to the interim and merits stages.

These are sized at a few hundred events a Term at most, so the cost is
engineering rather than inference: each moment is a
pre-registered population with its own base rate, and new inputs (argument
transcripts) move the registered process version. On the ledger so far
(`main` at `d7840ec19`, 2026-11-11) the call for response holds 65 events, 52
of them the backlog open when the moment was first forecast, the first relist
17, the argued moment 10 and the Solicitor General's brief 3. The call for
response was the largest of them, with 13 new events in the 11 days since.

### 2. The AI-case watchlist — within bootstrapping (≈$43K / yr)

Follow a hand-curated watchlist of 10–20 AI cases (18 are listed) — cases where an AI
developer, or an AI system's training, outputs or deployment, is central to a
claim or defense — from the district court up. It exists for its audience: the
evaluation and forecasting communities follow these cases closely, and
little timestamped, structured coverage of them exists. The list and the rule
that admits a case are committed in `config/ai-watchlist.yaml`, and a case is
added on a dated line. Each case names its AI-developer parties and one
category from the file's closed vocabulary (copyright, government, product
liability and so on), so the list's mix can be reported. Its cases carry an
`ai` tag that follows them to every listed docket, an appeal included; a
Supreme Court petition is reached by the link described below. `fedcourts watchlist-refresh` keeps every listed
docket's record current in the corpus, facts only, on its own share of the
CourtListener budget. The list also admits one state trial court, San
Francisco Superior Court, whose cases have no docket in the corpus and are
followed by hand from the court's own register of actions, facts only
([data-sources.md](data-sources.md)).

What the step adds:

- **A district stage** ([trial-stage.md](trial-stage.md)). Court-agnostic
  trial-court moments: a motion to dismiss, class certification and summary
  judgment, each opening when the motion is fully briefed, and the final
  disposition, forecast when a case enters the slice. Outcomes include ruling *in part*, which is
  the usual result, and *no merits decision* for a settlement or voluntary
  dismissal. Nothing is voided: a settlement or a mooted motion is something
  forecasts price in. A motion for a preliminary injunction is a moment too,
  opening on the opposition, since for some of these cases it is the ruling
  that matters most.
- **An appeal stage** ([appeal-stage.md](appeal-stage.md)). A listed case's
  appeal is forecast once, when its briefing closes: affirmed, reversed,
  vacated, in whole or in part, dismissed, or no merits decision. A petition
  for permission to appeal is a moment of its own. The stage is designed and
  not registered.
- **Panel moments, in a later registration.** Some courts of appeals name the
  argument panel well before argument; the D.C. Circuit posts it about 30
  days ahead. No listed appeal sits in such a court today (the list's two
  D.C. Circuit dockets are companions, which the appeal stage does not
  admit), so the moments wait on a listed appeal there, or on a rule
  admitting those dockets. For a listed appeal in such a court the
  appeal stage can add a forecast once the panel is known, with each judge's
  vote and whether anyone dissents, and another after argument, once argument
  audio can be transcribed (the court posts audio and no transcript). Set
  beside the briefing-close forecast of the same case, the panel forecast
  describes how much knowing who will judge a case moves the forecast; at
  watchlist size that is a description, not a test. Designed in
  [appeal-stage.md](appeal-stage.md#panel-moments-a-later-registration), not
  built or registered.
- **A listed case at the Supreme Court.** A petition or application from a
  listed case is linked to it by the lower-court docket it names, and is
  forecast on the Court's own moments whether or not the salience gate
  selects it. The gate itself is unchanged, and so is every SCOTUS figure: a
  petition the gate selects is a SCOTUS case like any other, and one it has
  not selected is forecast in the watchlist's population only
  ([appeal-stage.md](appeal-stage.md#a-listed-case-at-the-supreme-court)).
  Designed, not built or registered; it registers under the slice.
- **The AI-cases feed before any forecast.** The feed carries new filings and
  rulings on watchlist dockets, with links to the public record; forecasts are
  added from the district moments' switch-on day. The feed is live and the
  district stage is registered under the slice's own labels, from
  `ai-watchlist-v1`, with
  its moments switched on from the day `TRIAL_SWITCH_ON` names
  (`pipeline/moments.py`); apart from the slice's forecast and grading cells,
  the step's model spend is the ruling summaries, a few cents each.
- **Forecasts on a developer's own case.** Several watchlist cases name as a
  party the developer of one of the project's predictors. A comparison of how
  a predictor forecasts its own developer's cases against the other predictors
  is pre-registered before the first such forecast, reported as descriptive at
  watchlist size, and every surface discloses which developer is a party.
- **The lower-court machinery.** Docket ingestion for exactly the listed
  dockets (the one planned exception to the corpus's exclusion of district
  courts), documents from the RECAP archive, a prediction scope keyed on a
  committed slice list, and docket push. A listed appeal has no free live
  source, so docket push for it means CourtListener docket-alert webhooks
  through a small relay; webhook access is unpriced pending Free Law
  Project's commercial terms. A filing missing from the archive can be bought
  from PACER through RECAP Fetch, which returns it to the public archive,
  under a per-run cap that fails closed and a log of every purchase. Neither
  is in this step's figures; each is priced when it is built.

A case reaches one or two moments in a typical year, so the watchlist is
roughly 10–40 events a year, the first of them each listed case's
final-disposition event, which opens on the stage's switch-on day. Lower-court records are larger than SCOTUS ones,
so a fully evaluated event is estimated at ≈$30–60, to be re-measured on the
first events: ≈$1–2K of model spend a year. That fits
the margin the bootstrapping envelope leaves above today's row except at the
very top of the SCOTUS event count ([budget.md](budget.md)), and if every
case reached all four moments in one year (80 events at $60), it would be
≈$5K and the step would outgrow it. Those counts are of the three briefed
motions and the final disposition; the injunction moment, the appeal stage,
its panel moments with their transcription, and a listed case's Supreme Court
events add events not yet estimated. Most of these dockets are already well
covered in RECAP, so document purchases should be rare, appeals being the
likely exception. Watchlist forecasts score in their own population and never
enter SCOTUS headline figures; the list is not a coverage claim.

### 3. All paid cases — ≈$75K / yr

Raise the salience gate's capacity until every paid SCOTUS petition not
removed by a deterministic filter (such as the in-forma-pauperis exclusion) is
forecast at every moment, and widen the interim reserve to the full stream of
substantive applications. Roughly 2,100–2,500 events a Term, up from
~850–1,100. At this point salience stops being a spend control and survives
as the public, pre-registered ranking.

### 4. Seven model developers — ≈$97K / yr

Add a baseline predictor for four more developers — **xAI, Moonshot, Meta, and
Alibaba** — each running its most capable model inside its own coding harness
(Grok Build, Kimi Code, Muse Code, Qwen Code), the same way the current three
run. Same prompt, same retrieval tools, so the comparison is like for like.
The new models are inexpensive to run; most of the added cost is three judges
grading four more predictions per event, a margin the first new predictor's
fan-out will measure. New predictors are not judges: the evaluator panel
stays at three.

Each of the four is a new **engine**, not a registry entry. `engine` is a closed
enumeration mirrored into the exported schemas, so a new developer needs an enum
value, a default model in the pricing table, a retrieval-surface entry in the
process-version registry, a client-config emitter for its own MCP dialect, a
usage-log parser with its own `record-usage` file flag, a backend in the pipeline
runner, and its own steps in both cell workflows. That adapter work is in none
of the figures above, and it is why prompt lenses — which are a registry entry plus a prompt template — come
last.

### 5. Prompt lenses — up to ≈$148K / yr

Field three **prompt-lens variants** that instruct a model to reason from one
perspective — **legal/doctrinal, political, economic** — and let the
tournament rank them against the baselines. This tests, prospectively and on a
public ledger, the oldest argument about the Court: whether law or politics
better predicts what it does. Each lens partitions from its parent under its
own process version, so any difference in score is attributable to the prompt
alone. Lenses run on a subset of models sized to the remaining budget (about
three models at full coverage), reaching the **scaling** scenario in
[budget.md](budget.md).

Other ways to spend at this stage, several of them nearly free, to be weighed
against the lenses when the milestone opens:

- **Aggregate predictors** — mean, median, and extremized ensembles of the
  baselines, plus a base-rate floor, committed at prediction time (≈$0).
- **Resampling** — the same predictor run repeatedly on a fixed stratum, to
  measure the within-model noise floor any leaderboard gap must clear.
- **Smaller sibling models** from each developer — does general capability
  track forecasting skill within a family?
- **Retrieval ablations** — closed-book or no-CourtListener variants, which
  double as a contamination probe.
- **A circuit slice chosen by rule** — a small set of argued cases from one
  court of appeals, taken by a rule over the court's own calendar committed
  before the first forecast, on the appeal stage the watchlist registers. The
  D.C. Circuit fits a first one: its docket leans toward agency and
  government cases, which often reach the Supreme Court, its opinions are
  free, it posts argument audio and names panels early, and the corpus
  already ingests `cadc`. On the order of 25–50 cases a year at two moments
  is about 100 events, ≈$5K of model spend at three predictors and more at seven, where each
  event carries four more predictions, plus roughly
  $20–40 a case in documents. A second circuit with different panel practice
  (the 4th, 7th and Federal Circuits do not announce panels before argument,
  so every pre-argument forecast there is panel-blind) would ask whether
  courts that reveal panels early are more predictable before argument.
- **Open-harness twins** — each model re-run inside one shared open-source
  harness, separating the model's contribution from its vendor harness's.
