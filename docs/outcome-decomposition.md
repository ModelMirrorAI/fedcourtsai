# Decomposing a predicted outcome

A binary grant/deny forecast carries at most one bit, and the base rate consumes
most of it. What a strong forecast actually delivers — the vote split, who writes,
which doctrinal ground the majority rests on, what a concurrence splits off — is
worth far more, and none of it is scored by a disposition label. This document
defines the decomposition that makes those parts scoreable, and the rule that
scores them.

**The mechanical family is implemented at all three of the Court's stages, and
declared with no baseline, so unscored, at the trial stage (*The trial sets*); everything else here
is pre-registration — with two carve-outs: the semantic family, which is
declared but neither pre-registered nor producing anything; and the grade of
`predicted_reasoning.md` itself (*Grading the forecast document, design*),
registered and collected on every stage, and rolled up by the
`forecast-document-grades` board, which nothing ranks on.** The scoring rule is `pipeline.base_rates.claim_score`; the
declared sets — `cert-v3` on every declared cert moment (`cert-v2`'s five
binary claims and the `order-writers` distribution claim), `interim-v3` on every
interim moment (`interim-v1`'s four binary claims and `order-writers`, its
disposition claim resolving on the finer interim reading), and
`merits-v2` on every declared merits moment (the one binary claim,
`judgment-disturbed`, and the `majority-author` and `separate-writers`
distribution claims) — live
in `pipeline.claims`, with the resolvers, the strictly-prior baselines, and the
availability mask beside it; `Prediction.claims` carries the predictor's
probabilities and `Evaluation.claim_scores` the harness-computed block. The
first set proposed against the rule was specified in a way that did not
resolve, and *A claim set that failed* records why, in detail, because its
tests are what the declared sets were chosen against. The merits vote and
split claims remain pre-registered only —
`docs/decision-model.md` records why they failed the tests — while the
writing claims are declared as distribution claims under set versions every
declared moment names (*The authorship claims*). The
semantic family is declared but not pre-registered: `semantic-v1` (*The
semantic family, alpha*) declares two claims on the merits moments and is an
**alpha** — a methodology that has never met an opinion, explicitly not a
commitment of the kind the rest of this document makes. It is
elicited, graded and staged — the predict prompt asks a merits cell for the two
propositions, the evaluate prompt asks a grader for the grades, and the evaluate
cell is handed the case's own majority opinion wherever the corpus holds one,
the Court's own text first — and it has published nothing: the census is
withheld until it clears its floor and carries an agreement figure, and the
decided merits docket it grades is only beginning.

Everything else — the whole document up to *The semantic family, alpha* — is
pre-registration: the decomposition and the rule are settled before there is
data to fit them to, which is the only order in which the choice of rule is
credible. That section is the exception, and says so at its own head; no
published number depends on it, and it is superseded rather than edited. The
section after it, *Grading the forecast document, design*, is the grade of
`predicted_reasoning.md` itself: designed before any grade existed, piloted
against the maintainer's labels, and registered; no published number depends
on it yet.

## Naming

The two families are **mechanical** and **semantic**, after what distinguishes
them: whether resolving a claim needs a reader.

They are deliberately not called tiers. "Tier" is already overloaded three ways —
the salience gate's funnel (`docs/salience.md`), the grant-likelihood band the
prompts and statpack schema call a tier, and an upstream API rate-limit tier in
`config/tracking.yaml`. A fourth meaning would not survive contact.

This is also not a "claim taxonomy", though that phrase fits it. That term is
already spoken for: `metrics/docket.md` and `metrics/README.md` use it for a
subject-matter classification of the questions presented — what petitions are
*about* — which is a different problem with its own vocabulary
(`docs/qp-topic.md`). This document decomposes a predicted *outcome* into
scoreable propositions.

## What a claim is

A **claim** is a proposition about a case's outcome that

1. resolves to true or false from a source fixed before the prediction is scored,
2. carries the predictor's probability that it is true, and
3. has a **baseline** probability computed by the harness from history strictly
   prior to the prediction, never supplied by the predictor.

All three are load-bearing. Without (1) a claim is rhetoric. Without (2) it
cannot be properly scored. Without (3) there is nothing to beat — and if the
predictor sets the baseline, the rule is trivially gamed.

Condition (1) binds the baseline as well as the outcome: both have to be fixed
before scoring, or a claim resolves against a moving target. That is a live
constraint rather than a formality, because the cert-stage signals below live in
mutable corpus columns — see *What is scoreable today*.

Every claim in the declared set is answered. There is no declining, for reasons
set out under *Why the set is mandatory*.

### Mechanical claims

Resolved in code, no reader and no latitude. They split by the event's stage,
because a claim is only scoreable where its stage's outcome record carries the
signal it resolves against.

**Cert-stage** — the case-baseline petition events:

| Claim | Resolves against |
| --- | --- |
| Disposition (`disposition`) | `Outcome.actual_granted` — the declared form is the binary grant projection; the multi-class form waits on a per-label distribution claim of its own (`Prediction.claim_distributions` carries the authorship claims only) |
| The petition is distributed at least once more (`relist-increment`) | `Outcome.signals.distribution_count` past `Prediction.context.distribution_count` — comparable only under one distribution parse, so masked where the parse the frozen `salience_version` pins differs from the one the outcome's signals block stamps |
| The Court calls for the Solicitor General's views (`cvsg-increment`) | `Outcome.signals.cvsg_date` becoming non-null, from null (and observable) at prediction |
| The grant disposes in the cert order (`summary-disposition-route`) | `Outcome.disposition_route` — a GVR or a judgment riding the grant order, against a grant set down for plenary review; masked on every non-grant |
| Some Justice notes a dissent from the denial (`dissent-from-denial`) | `Outcome.noted_dissent_from_denial` — aggregated existence read from the order text, never which Justice; masked on every disposition that is not a denial |

The two increments are the ones whose signals are already populated:
`distribution_count` is set on every live SCOTUS row and `cvsg_date` on the
petitions that have one. A relist or a CVSG is also a genuine forward call — it
happens days after a conference distribution, which is exactly when a prediction
is committed. The two order-text markers are the opposite case: they are written
only where a disposing order's text was retained, so most committed events carry
the not-assessed null rather than a reading (*The availability mask*, below).

**Merits** — each declared merits moment is forecast against the one merits
outcome recorded (`Outcome.judgment`, resolved by judgment detection from the
docket's disposition entry):

| Claim | Resolves against |
| --- | --- |
| Judgment (`judgment-disturbed`, declared under `merits-v1` and carried by `merits-v2`) | `Outcome.judgment` through the disturbed projection (`pipeline.judgment.judgment_disturbed`) — the declared form is binary, exactly as the cert disposition claim's is; the multi-class form waits on a per-label distribution claim of its own |
| Each justice's vote | `Outcome.votes`, per justice — **not declared**: the merits outcome writer records no votes (docket text discloses no provenance denominator), and the registered opinions source is written only by a dispatched `run-repair` pass (`opinion-votes`), so the resolution channel is empty until that pass stamps a merits outcome; see `docs/decision-model.md` |
| Majority author | `Outcome.merits_author`, checked against `merits_decision_method` — declared as the `majority-author` distribution claim of `merits-v2` (*The authorship claims*), which every merits moment names; unpopulated until the opinions writer stamps a merits outcome |
| A concurrence is filed | `Outcome.writing_roles` — declared per Justice inside the `separate-writers` distribution claim of `merits-v2`, never as a binary of its own; unpopulated on merits outcomes until the opinions writer stamps them |
| A dissent is filed | `Outcome.writing_roles` — declared the same way, inside `separate-writers`; unpopulated on merits outcomes until the opinions writer stamps them |

`Outcome.judgment` is also the routing key for the accuracy bit beside the
claim scores: `pipeline.evaluate.is_correct` takes the judgment comparison
wherever that field is non-null and the disposition comparison otherwise. That
routing never reads the stage, so **no outcome off the merits stage records a
judgment** — a stray one, on a cert event or a stage-less one alike, would move
the cell onto the merits axis, where the predictor was never asked for a
judgment and the cell scores 0 against a question it never received. The merits
outcome builder is the field's only writer, so `validate`'s
`judgment_only_on_merits_outcomes` holds that invariant on the artifact. And
because `correct` is a function of two committed artifacts — the prediction the
evaluation's harness-stamped `prediction_run_id` names (the predictor's latest
*as at the stamp*, resolved once and preserved thereafter) and the outcome —
rather than a judgment
about them, `evaluation_correct_agrees` requires the **current** stamped
gradings of one `(case_id, event_id, predictor_id)` cell to record the same bit
across evaluators; where they differ, the stamps read different pairs (a
pre-stamp bit surviving, or stamps straddling a re-prediction), and the remedy
is a re-stamp of the event's evaluations. Superseded runs are collapsed away
first, exactly as every aggregating surface collapses them: an older stamp
records what was true when it ran, and nothing reads it. Unstamped records stay
outside the rule, their disagreement being the signal the stamp displaces; a
null `correct` — the stamp's own value where either artifact is missing — is
skipped the same way.

Disposition is **one** claim, not two. `Outcome.actual_granted` is a pure
function of `actual_disposition` (`pipeline.outcome.granted_flag`), so scoring
both would score one belief twice — see *No claim may be derived from another*.
It is also the set's one candidate for a multi-class score: the disposition
vocabulary has eight values, so its full-resolution form is the sum of
per-value Brier terms, which has the same properties as the binary rule. The
**declared** form is nonetheless binary — the grant projection — because a
multi-class claim needs a per-label distribution, and the field that carries
one (`Prediction.claim_distributions`) declares only the authorship claims;
when the disposition gets a distribution claim of its own, the fineness
preference below points at the multi-class form.

### Semantic claims

Require matching a predicted proposition against the actual opinion text, so they
are graded by the cross-evaluator rather than computed.

| Claim | Graded against |
| --- | --- |
| The doctrinal ground of the majority | The majority opinion |
| What a concurrence splits off | The concurrence |
| The argument a dissent rests on | The dissent |

These three are the family's starting candidates, not its declared set. *The
claim vocabulary, and the tests applied* runs the eight tests below over them —
plus one the eight do not supply, which is alpha rather than pre-registered —
and records which two `semantic-v1` declares, which are deferred, and which are
rejected. Everything specific to the family lives in *The semantic family,
alpha*, deliberately quarantined from the pre-registered body of this document.

A semantic grade is formed with the predictor's name removed, because a grader
who knows whose claim it is will anchor on it, and the judge validation below —
tau-b of the grade against the mechanical record — would then partly measure the
anchor instead of the claim. The qualifier is load-bearing and is stated with
the claim rather than after it: what the harness removes is the *name*, and
two identifying channels stay open by design — prose style, and the staged
transcript's call-class profile (its tool names are respelled as neutral
classes; their shape survives). Both are set out below.

## The scoring rule

The claim set is **fixed and mandatory**: the harness declares, per declared
moment (with an event-kind fallback for events outside the moment table —
entry-pinned events and legacy ids), exactly which claims a prediction
carries, and a predictor states a probability for every one of them. It cannot add claims and it cannot skip them. *Why the set
is mandatory* explains why that is not the obvious design and is nonetheless the
right one.

For a claim with predicted probability `p`, outcome `y` in {0,1}, and a
harness-computed baseline `b`:

```
score = (b - y)^2 - (p - y)^2
```

the Brier score of the baseline minus the Brier score of the forecast. The claim
set's score is the **sum** over its claims.

`b` is the harness's, never the predictor's. A predictor that supplied its own
baseline would maximize trivially by declaring one far from the outcome — at
`b = 0` against `y = 1`, a full point per claim. So `b` is computed from history
under the same strictly-prior-Term guard `segment_base_rate` uses, pinned before
the outcome exists, and stamped into the evaluation like `usage.json` and the
process version: a harness field, not an agent's word.

A multi-class disposition claim would take the sum of per-value Brier terms,
which has the same properties; the declared disposition claim is binary (see
*Mechanical claims*), so every claim takes the binary form except
`majority-author` (*The authorship claims*), the one multi-class claim.

### What the rule does and does not protect against

Three properties hold exactly, and one hoped-for property does not.

**Reporting the baseline scores exactly zero.** Set `p = b` and the score is 0
for *either* outcome — realized, not merely in expectation. Restating the
baseline is worth precisely nothing, which is what it is worth.

**Honest reporting is optimal.** For a fixed `b`, the score differs from
`-(p - y)^2` by a term that depends on `b` and `y` but **not on `p`**, so nothing
a predictor does to `p` can move it. Expected score is therefore maximized by
reporting the probability the predictor actually holds. (Not an affine transform
in the usual sense — the added term varies with `y` — but the `p`-independence is
what propriety needs, and it is exact.)

**A confident miss costs.** The score is negative whenever the forecast sits
further from the outcome than the baseline did, so a bold wrong call is paid for.

**But volume is not penalized, and information-free volume is not worthless.**
This is the correction that matters most, and it is where the first draft of this
document was wrong.

Writing `pi` for a claim's true probability, the expectation is

```
E[score] = (pi - b)^2 - (pi - p)^2
```

Two things follow. Honest reporting (`p = pi`) earns `(pi - b)^2`, which is **at
least 0 always and strictly positive whenever the baseline is not exactly
right**. And there is no `pi` and `b` for which declining a claim beats
attempting it honestly — so attempting everything is weakly dominant, and
"declining forgoes bits" was never a real trade-off.

The consequence is sharper than it looks. A predictor with **no case-specific
information at all**, reporting only the correct long-run rate for that claim
type, collects `(pi - b)^2` per claim, every claim, forever. It grows linearly in
the size of the claim set.

That is not hypothetical here. This repo's baseline configuration pools the
last ten Terms (`salience.base_rate_lookback_terms`, matching the rendered
table's window — every walked Term today), while the per-Term
band rates span a wide range — [salience.md](salience.md), *Base rates &
baselines for the predicted segment*, carries the canonical per-Term figures
with the vintage they were rendered against. A predictor that reports the
*recent* rate rather than the pooled one banks the square of the gap between
them on every claim, knowing
nothing about the case. Where `b` is estimated from `n` prior observations at
all, the free expectation is about `pi(1-pi)/n`.

So a positive claim total is **not** evidence of case-level skill.

### The floor, which is not optional

Because information-free volume pays, a claim total is unreadable alone. It
travels with a **floor** and the **lift** over it, exactly as an accuracy figure
travels with the always-deny floor:

- the **floor** is the realized total of the control conditioned the way the
  predictor is conditioned: it reports, for every scored claim, the harness
  baseline itself. That control's total is identically zero — restating the
  baseline is worth exactly nothing, by propriety — and the zero is *computed*
  per block rather than asserted, so the definition and the published number
  cannot drift apart. Test 4 below is why the control is the conditioned one:
  any computable nonzero control (a recent-window rate, an unconditional rate)
  measures window drift or a conditioning mismatch rather than
  information-free score, and can sit below zero in expectation — the failure
  *The floor priced none of it* records.
- the **lift** is the predictor's total minus that floor — identical to the
  total while the floor is identically zero.

What the floor prices, then, is exactly baseline-restating and no more. The
information-free score that remains unpriced is the expectation from base-rate
drift — the `(b − pi)²` worked example above, about 0.01 a claim where per-Term
rates move as these do, and the dominant term — plus baseline estimation
error, about `pi(1−pi)/n`, small at the pooled denominators. So neither the
total nor the lift is evidence of case-level skill on its own, and neither is
a rank key: the comparison that carries a skill claim is head-to-head at equal
coverage, which cancels the baseline term entirely (*Why the difference form*,
below). Publishing the total without the floor beside it would still repeat,
on a new surface, the mistake `metrics/README.md` already forbids for accuracy
— the floor's presence is what states, in the artifact itself, which control
was priced.

Two supporting requirements: each claim's baseline needs a stated minimum
observation count and a smoothing rule, since the unpriced free expectation is
largest exactly where the history is thinnest; and the baseline's lookback
window has to be stated with the figure, because moving it re-bases every
claim score at once and a comparison across the change is not a comparison.
The cert set lands the count on both its live baselines — the band rate pools
denominators in the weighted hundreds to thousands, and the summary-route rate
carries `SUMMARY_ROUTE_BASE_RATE_MIN_GRANTS` (30 grant-family rows pooled
strictly-prior) — while deferring the smoothing rule. The merits set is the
thin-history case and lands the same count:
`MERITS_BASE_RATE_MIN_PARSED` (30 parsed judgments pooled strictly-prior),
below which there is no baseline and the claim goes unscored. The **smoothing
rule** is deferred on every one of them, and that is the standing debt: at a
floor of 30 the unpriced baseline-estimation expectation is `π(1−π)/n ≈ 0.007`
per claim, the same order as the per-claim drift term this document already
calls dominant — so a merits claim total is read exactly as the cert one is,
never as case-level skill on its own, and a smoothing rule is owed before any
claim total resting on a floor-sized pool is published as evidence rather than
as coverage.

### Why the set is mandatory

Letting a predictor decline claims looks generous and is a trap.

Reporting `p = b` already scores identically zero, so a predictor with no view
loses nothing by saying so numerically. Declining buys it nothing the baseline
does not already give — except concealment. And it introduces two problems that a
mandatory set does not have.

**Coverage becomes a confound.** Two predictors attempting different claim sets
have incomparable totals: one that claimed only the easy half can outscore one
that took on everything and did well.

**Restricting to the shared claims does not fix it.** The intersection is itself
selected. A predictor attempts a claim when it expects to do well on it, so
attempt and error correlate by construction, and a predictor with good
*self-knowledge* — declining precisely the claims it would botch — wins every
intersection comparison without being a better forecaster over the fixed set.
That is skill at claim selection wearing forecasting's clothes. The intersection
describes the selection; it does not remove it. Worse, the intersection differs
per pair, so intersection totals are not transitive and there is no comparable
column to rank on at all.

A fixed mandatory set dissolves all of this: coverage is 100% by construction,
totals share a denominator, and the selection effect has nowhere to live.

### No claim may be derived from another

A sum over claims assumes the claims are separate bets. Where one claim is a
deterministic function of others they are not, and a single insight gets paid for
twice — with no correlation penalty, because each claim is scored independently.
Propriety does not rule this out: reporting an honest belief on both a claim and
its derivative is honest, and still double-counts.

Two live instances. `actual_granted` is a projection of `actual_disposition`
(`pipeline.outcome.granted_flag`), so they are one claim, not two. And a vote
split is a tally of the individual votes, so a predictor could re-encode "6-3" as
nine per-justice claims and multiply the same information ninefold.

So the declared set must be **non-redundant** — no claim entailed by the others —
and where a coarse and a fine claim both exist, the fine one is the claim,
because it carries more and the coarse one adds nothing.

This also fixes the weighting, which is otherwise silent and accidental: nine
per-justice claims against one disposition claim weights the vote dimension nine
to one. That ratio is a real choice about what the score measures, so the harness
declares it rather than letting the claim census decide it.

### Why the difference form, not the repo's ratio form

`pipeline.evaluate.brier_skill` uses the **ratio** `1 - brier / baseline_brier`,
and the headline metrics keep using it. Per claim the difference is the right
form:

- **The baseline cancels in a head-to-head.** On a shared claim set,
  `score_A - score_B = (pi - p_B)^2 - (pi - p_A)^2` — the baseline term drops out
  entirely. So a pairwise comparison at equal coverage is *immune* to the
  baseline error the floor above exists to bound. This is the strongest argument
  for the difference form, and it is why head-to-head is the defensible
  comparison.
- **Ratios do not compose.** Summing `1 - b1/b0` across claims is not a quantity
  with a meaning; summing Brier differences is, and a decomposition whose parts
  cannot be added is not a decomposition.
- **The ratio is unstable where the baselines live.** It is undefined when the
  baseline's Brier is zero (the implementation returns `None`), and near the
  endpoints it explodes: at the baseline band's `b = 0.009`, a `y = 0` outcome
  and `p = 0.3` give a ratio skill of about **-1110** where the difference form
  gives **-0.09**.

The two forms answer different questions, so both stay. Worth noting that the
existing code already takes *means of ratios* (`leaderboard`'s
`population_brier_skill_score`, and the cert back-test's equivalent), which inherits
that unbounded negative tail — one baseline-band cell can dominate the mean. That
is a live property of the current metrics, not something this document introduces.

### Why a sum, not a mean

Over a mandatory set the two differ only by a constant factor, so the choice is
presentational. It matters for what gets reported: a mean over *attempted* claims
would reward declining, which is one more reason the set is mandatory.

### Reading a total honestly

**It is not bits.** The motivation for decomposing an outcome is that the parts
carry far more information than a disposition label, but Brier differences are
not information and do not add as bits. The rule whose sum *is* bits over
baseline is the log-score difference; Brier is chosen instead because the log
score is unbounded as `p` approaches 0, and an agent-authored probability of zero
is a live risk rather than a theoretical one. The total is in Brier units and
should never be described as bits earned.

**It needs a denominator and a stratum.** A total accumulates over claims and
over events, so it is reported per event with the event count beside it, and it
is never pooled across the forward, retrospective, and procedural strata —
`metrics/README.md` forbids that for every other metric and nothing here is an
exception.

**One claim can be the whole total.** Extreme baselines are asymmetric: at
`b = 0.95` a `y = 1` outcome caps the earnable at 0.0025, while a `y = 0`
surprise pays up to 0.90. So a single lucky surprise can swamp dozens of honest
calls. Report the largest single-claim contribution beside the total, so a total
that is one claim in disguise is visible in the same breath.

**It is a grid.** A per-claim score table invites picking the row that came out
well. The headline is the total over the declared set; a per-claim score is
diagnostic, and a claim singled out afterwards describes that claim rather than
the predictor.

**It is not a rank key.** Its variance is unbounded above and a bold uninformed
spray has a fat right tail, so on the leaderboard's N-unweighted point estimates
variance-seeking would buy rank. Claim totals report head-to-head at equal
coverage, with the floor and the event count.

### Replay cells cannot produce a claimable total

A replay cell's case is decided and its opinion is public, so every claim in the
set is *retrievable* rather than forecastable. Each claim can earn up to about a
full Brier unit, so a contaminated replay total is the largest number this
surface can produce — an impressive figure manufactured entirely by retrieval.

Replay claim totals are iteration instruments only, and never claimable, on the
same footing as every other back-test number. **The leakage grading has yet to
reach claim level, and the gap is now live rather than pending.** It grades
outcome-revealing retrieval for *the disposition*, and that no longer covers
every claim that scores: whether a grant was a GVR or went to argument is a
distinct facet of the outcome, legible in the same order text that mints its
ground truth, so a replay cell that reads the grant order can earn a clean
disposition-scoped grade on a claim it retrieved. A scoring increment claim
widens "the outcome" the same way. Widening the grade is due with the per-Term
cuts that give the increments a baseline, and until it lands the route claim's
resolution on a replay cell is ungraded for retrieval — which is one more reason
replay totals never leave the iteration lane.

## Advisory, and segmented

Claim scores never alter `correct`, `brier_score`, `vote_accuracy`, or
`brier_skill_score`. They are a separate block: they describe a cell without
changing the numbers it is ranked on. **Segmented** on the axes a claim total
is never comparable across — per predictor, per pre-registration stratum, per
declared-set version, and per stage moment — so a total is only ever read
inside one of those cells.

Advisory is not the same as inert, and the leakage bit beside them is the
contrast: `leakage_suspected` changes no value on the record either, but it
decides **membership**, taking its cell out of every rank key and scored
aggregate (`metrics/README.md`, *The leakage exclusion*). A block that never
touches a number can still be the reason a number has no cells.

That is a starting posture, not a permanent one — but note where the process
digest actually moves, because it is not where it looks. The digest hashes the
prompt bytes and the resolved actor config, so it moves as soon as a **prompt**
asks for claims: that is the advisory step, not the folding-in step. Composing a
headline differently is a `leaderboard` / `pipeline.evaluate` /
`pipeline.base_rates` edit and moves no
digest at all. What folding-in would break is comparability with cells already
blessed under an earlier digest, which is a promotion-time decision rather than a
digest one.

## A claim set that failed

The first set proposed against this rule was the two cert-signal claims — *the
petition is relisted at least once* and *the Court calls for the Solicitor
General's views* — chosen because the corpus already carried both signals and the
outcome record could be made to freeze them. Signals being *populated* is not the
same as a claim being *resolvable*, and the difference is what the set failed on.
It is recorded here so the next set is chosen against these tests rather than
rediscovering them.

**The claim was resolved as a level, not an increment.** This is what actually
sank it. The resolver asked whether the count reached two *by resolution*, not
whether it rose past what the predictor could see. A cert baseline cell's
snapshot carries the docket's proceedings intact — it is the one moment the
cutoff does not place — so distributions already recorded are readable; for a petition already relisted when it is predicted, "will be relisted
at least once" is trivially true and a predictor writing `1.0` scores near the
maximum without forecasting anything. Fixing this needs the value **as at
prediction** on a committed artifact — the corpus column is mutable and
`Outcome.signals` freezes only the resolution-time value. `Prediction.context`
is that artifact now (*Why a cert-stage claim resolves against the outcome*,
below); the withdrawn set was specified before it existed, against a record
whose only prediction-time holder was the uncommitted `record/` snapshot.

**Two figures that argued the withdrawal are retracted.** The first: that
`salience_band` determines "relisted at least once" for 9,919 of 9,924 rows,
making the claim a lookup. `salience_band` is a function of `distribution_count`
and `cvsg_date` (plus a circuit nudge bounded below any cutpoint), so that
measurement compared a derived field against a predicate on *its own input, at the
same instant*. It is an identity up to the CVSG carve-out — the 5 residual rows
are exactly the petitions with a CVSG at one distribution or fewer. The band a
predictor is shown is computed from the count **as at prediction** and is silent
about whether the count will later rise.

The second: that about 37% of selected petitions already sit at two or more
distributions when predicted. Wrong on both axes. It described *selected*
petitions while claiming something about predicted ones, and only 410 of 3,516
selected rows carry a prediction at all. And it was read off each row's **final**
count rather than its count as at prediction. Since the count never falls below
its earlier value, 37% *bounds that share above* rather than estimating it — a
tight bound, because for most petitions the count has not moved since prediction,
but a bound. The monotonicity that bound rests on holds **within one
distribution parse**: the column's max latch never lowers a count, but the
`dist-v2` re-derivation was a deliberate latch-bypassing write to a strictly
narrower reading, so the figure is read under `dist-v1` and does not chain across
that boundary ([salience.md](salience.md)). The honest quantity needs the
provisioned snapshot re-parsed under the reading being quoted. The
underlying point survives either way: for a petition already relisted, "will be
relisted at least once" is trivially true.

Measured over the population the gate actually predicts on — paid modern-cert
petitions, live/historical slice, resolved, denial-reweighted (measured on a
blob that stored one IFP denial in ten at weight 10, and not re-measured),
conditioned on sitting at a single distribution — a petition faces about a **26%** chance of
being relisted at all (est. n≈13,100). Over the whole live-parsed slice with IFP
included the same rate is **19%** (est. n≈43,300).

The hazard is flat through the first relist and sharp after it, which is the part
worth knowing: 26.3% at one distribution (est. n≈13,100), 27.1% at two
(est. n≈3,400), 46.7% at three (est. n≈930), 71.3% at four (est. n≈440). The
first step moves under a point; the modal relisted petition sits at two. Read the
tail with its denominator — at four distributions the raw rate is 55.5% against
71.3% reweighted, so the weighting is doing most of the work there.

Both rates pool OT2017–OT2025 including any given case's own Term. That is
tolerable for a figure in a document and disqualifying for a claim baseline,
which would need the strictly-prior-Term guard `segment_base_rate` already
applies. They are also resolved-only, which understates slightly because
relisting delays resolution — under a point pooled, but roughly ten points wide
in an open Term.

Neither figure is published as such: both were computed directly over the
corpus for this document. The statpack's relist and CVSG cuts do carry the
paid-scored-segment conditioning (`row_filter=_is_scored_segment_row`), so the
population matches — but they publish terminal-bucket shares pooled across
every Term, not the per-count forward hazard, so the hazard figures here still
have no committed artifact behind them: the same maintenance hazard as a
constant in a prompt, and the per-Term hazard cut is what would retire it.

A base rate far enough from 0 to be worth forecasting leaves room for a forecast
to move it; whether the docket and the briefs support *skill* over that base rate
is unmeasured, because nothing here has ever scored a predictor on relist.

Each stored row is one petition, so a rate over the corpus's rows is a rate
over petitions. The frame is still not uniform across fee classes, so a pool
that spans them mixes two populations; `metrics/README.md` states the rule.

**The floor priced none of it.** The control was to report a recent-window rate
while the baseline pooled every prior Term, and the gap between the two windows
was to bound the free score. On real data that gap is under three percentage
points, so the floor came to roughly zero — and negative in expectation wherever
the pooled baseline is the better calibrated of the two. Meanwhile a predictor
knowing only the *selected* population's rate banks an order of magnitude more
than the floor charges. A floor built from a window difference measures window
drift, not information-free score.

**A published rate was censored.** The per-Term CVSG rates counted resolved
petitions only, on the reasoning that a pending petition can still draw a CVSG
and counting it would understate the rate. That is right for relists and backwards
for a CVSG, which *adds* six to twelve months to resolution — so in the open Term
most CVSG petitions are still pending and the published rate was about a third of
the true one.

### The tests a claim has to pass

Drawn from the above, and cheaper to apply than to rediscover:

1. **Is it determined by something the predictor is shown *at prediction time*?**
   Check against the provisioned snapshot and every derived field in it, not just
   the raw columns — and evaluate those fields as they stood when the cell ran,
   not as they stand now. A field that grows over a docket's life answers a
   different question at each of those moments.
2. **Is it about a change from the prediction's vantage point, or an absolute
   level?** A level the snapshot already discloses is not a forecast. If the claim
   is about an increment, the record has to carry the value *as at prediction*,
   not only as at resolution.
3. **Is its baseline conditioned on what the predictor sees?** A baseline coarser
   than the disclosed conditioning makes an uninformative claim look informative.
   A baseline conditioned on the *outcome* of the trajectory rather than its state
   at prediction is worse: it is leakage wearing a baseline's clothes.
4. **Does the floor bound the actual free score?** Not a window difference: a
   control conditioned the way the predictor is conditioned.
5. **Is the rate that feeds the baseline censored?** Ask which side of the
   observation the event sits on, and whether the open Term belongs in the pool.
6. **Is either side of the comparison derived from the other?** A field measured
   against its own input agrees with itself by construction. Name the two
   quantities and confirm neither is a function of the other — being two stored
   columns is not enough when one is a materialized function of the other — and
   confirm they are read at two different times. The reach is wider than
   agreement figures: it covers a calibration bin scored against a band-derived
   baseline, or a leakage grade computed from the parser that produced the log.
7. **Is the rate weighted the way the frame demands, and is the frame uniform?**
   Each stored corpus row is one petition, so a count over the walker's rows
   is a count of petitions and the weighting half is met by construction; the
   frame half still has to be checked for the pool being quoted. Every rate the
   packs print carries an `n=` that is a row count; `metrics/README.md` is the
   governing statement. Each cert cut's scope line names its population and
   says its counts are stored rows, each counted once.
8. **Is the baseline far enough from 0 (or 1) that a correct call is worth more
   than a season of honest reporting?** The rule pays `(b − y)² − (p − y)²` per
   claim, so at a baseline of half a percent an honest confident negative
   (`p ≈ 0`) earns `b²` ≈ 2.5×10⁻⁵ while a landed `p = 0.5` call earns ~0.74
   (a maximally bold `p = 1`, ~0.99) — a thousand quiet claims earn ~0.025
   against a single hit worth forty times that. The rule's expectation still
   punishes a spray (propriety holds at any baseline), so the failure is not
   the anti-shotgun defence giving way — it is the realized total collapsing
   to a Bernoulli draw: near a degenerate baseline the season's number is
   whichever single claim resolved positive, the *one claim can be the whole
   total* hazard above taken to its limit, and it bites exactly when totals
   are compared on point estimates. Tests 1–7 never look at the *level* of
   the baseline, only at its conditioning, so this check is separate: measure
   the realized base rate before declaring the claim, and where it is within
   rounding of 0 or 1, either aggregate the claim upward (an "any Justice
   writes" form rather than nine per-Justice forms) or leave it out. This is
   the stated exception to the fineness preference above — where the fine
   claim's base rate is within rounding of the boundary, the coarse claim is
   the claim. Dissent-from-denial notings are the worked example, and the
   declared set below is the aggregation this test forces: per-Justice, they
   appear on about one percent of petitions and concentrate in two Justices,
   so that form fails on volume; the aggregated "some Justice noted a dissent"
   form is what `cert-v2` declares. The summary-disposition route is the
   second application, aggregated along a different axis — conditioning rather
   than coarsening, since the unconditional class is what sits near the
   boundary and the grant-conditional one does not.

## What is scoreable today

**The declared cert set: `cert-v2`, carried by `cert-v3`.** Every declared cert
**moment** — the petition baseline, the CVSG moment, the arrival moment, the
sg-brief moment, and the relist and call-for-response moments, which are
declared and switched off so that no cell is minted at them — names
`cert-v3`, which carries `cert-v2`'s binary claims
unchanged beside the `order-writers` distribution claim (*The authorship
claims*), so every cert cell answers exactly five binary claims, declared in `pipeline.claims` and answered in full by
every predictor (`Prediction.claims`); the harness scores them into
`Evaluation.claim_scores` at the evaluator's post-run stamp (`stamp-cell`,
beside the process version — never the evaluator's word, and an
evaluator-authored block does not survive the stamp) from committed artifacts
only: the prediction's frozen `context`, the outcome's `signals` block and the
two order-text markers beside it (`disposition_route`,
`noted_dissent_from_denial`, read against `actual_granted` and
`actual_disposition`), and the committed statpack. The same committed inputs —
statpack revision included — reproduce the same block. A claim scores only where
its outcome is disclosed **and** a strictly-prior baseline exists; each gap is
recorded on the claim's row rather than papered over, and the total sums the
scored claims alone. Two claims carry a baseline today — `disposition`, which on
this advisory surface re-expresses the headline Brier path, and
`summary-disposition-route`, which is grant-conditional and so scores on the
grants while sitting vacuously masked on the denials that are most of the
population. Everything else the block carries is committed probabilities,
banked from the first claiming cell so they are there to score once their cuts
land.

| Claim | Resolver | Baseline |
| --- | --- | --- |
| `disposition` | `Outcome.actual_granted` — the binary grant projection, restating the headline `probability` so the set is complete and self-describing (the block is advisory, so the headline Brier path is not paid twice on any ranked number); the multi-class form waits on a per-label distribution claim of its own | The frozen band's risk-set rate pooled over strictly-prior Terms (`prediction_base_rate`) — the same leakage-safe baseline the headline skill score uses, reused rather than duplicated, and never the terminal-band fallback, which conditions on the petition's own future |
| `relist-increment` | 1 iff `Outcome.signals.distribution_count` rose past `Prediction.context.distribution_count`; masked where either end is undisclosed, as **vacuous** on the cert call-for-response moment (a petition the Court called for a response on is distributed again once the response is in or its time runs out, so the count is all but certain to rise), and where the two ends' recorded parses differ — the frozen `salience_version`'s pinned distribution parse against the `distribution_parse` the outcome's signals block stamps (an unstamped block discloses no parse and masks — an outcome's only date is the docket's decision date, which cannot say when or under which reading the block was written). A pair straddling a parse activation holds counts neither end can restate under the other's reading, so the strict comparison would read across the boundary — low against a narrowed column (suppressing a genuine increment), high against a wider-parse block (minting a spurious one) — and a mis-grade in either direction is what the mask refuses. Read any pooled rate for this claim with the mask's selection axis in mind: the masked set at an activation is *frozen-before ∧ resolved-after* — a **duration** cut, and duration is what relists are — so a scored set spanning an activation under-represents long-lived petitions and understates the realized increment rate relative to the population's | None yet. The honest baseline is the per-count risk-set hazard over strictly-prior Terms — and the hazard moves steeply in the count (≈26% at one distribution, 27% at two, 47% at three, 71% at four, denial-reweighted), so nothing coarser is properly conditioned. The pack's relist cut pools every Term, the case's own included, and its per-Term surface carries no relist cut — so the claim goes unscored until a per-Term relist-bucket cut over the scored segment lands |
| `cvsg-increment` | 1 iff `Outcome.signals.cvsg_date` is non-null, given null — and observable — at prediction; masked as **vacuous** where a CVSG already sat on the docket, there being nothing left to forecast, and where the case's caption names a federal party on either side (`party-v2`'s federal class, read off the committed event's `title`), since the Court does not invite the Solicitor General's views where the United States is already a party | None yet, for the same strictly-prior gap — and the future per-Term cut must correct for the CVSG censoring recorded above, since a resolved-only rate in an open Term runs at a fraction of the true one — and must be taken over the non-federal-caption population the resolver scores, or the cases that structurally cannot draw a CVSG dilute it |
| `summary-disposition-route` | 1 iff the grant disposed in the cert order — a GVR, or a judgment riding the grant order — 0 for a grant set down for briefing and argument, read **only** from `Outcome.disposition_route`. Masked as **vacuous** on every non-grant — a denial, a dismissal, a withdrawal — and as **not assessed** on any grant carrying no marker: a record with no order text, no cert-grant date, or an undated judgment entry. Never read off the `gvr` label where the marker is absent, which would make assessability depend on the answer — see below | The prior Terms' cert-order share of grants (`summary_route_base_rate`): pooled `gvr` + `summary-reversal` over pooled grant-family counts from each Term's **paid** fee-class cut — the scored population — strictly prior, above a stated minimum. Conditioned on the grant family, matching the resolver's own conditioning, and carrying one residual downward bias — see below |
| `dissent-from-denial` | 1 iff the denial's order text records any noted dissent or separate statement, from `Outcome.noted_dissent_from_denial` — **aggregated existence only**, never which Justice. Masked as **vacuous** on every disposition that is not a `denied` (a grant, a dismissal, a withdrawal — none is the Court refusing review) and as **not assessed** wherever no retained order text was read | None yet. No published section counts order-list notations at all, and the outcome field that would feed one fills only as dockets refresh — so the claim banks its probabilities, exactly as the two increments do, until a cut carries it |

**What the summary-route baseline is conditioned on, and what it still gets
wrong.** It is not unconditional: over all resolved petitions the summary class
runs near one percent, which test 8 above rejects outright, and conditioning on
the grant family is what moves it to a coin-flip-scale question. Over the
committed pack, under the configured ten-Term window that a cell's strictly-prior
slice does not fill, the pooled prior-Term rate for a cell in OT2025 is **0.354**
(288 cert-order dispositions over 814 paid grant-family rows, OT2017–OT2024 — a raw
`n`, each row one petition).

It reads the **paid** per-fee-class cut, not the Term-level pooled one, because
the paid class is the scored population: IFP petitions are Tier-0-excluded by
the salience gate (`docs/salience.md`) up to a merits grant, so no cert-stage
cell is ever an IFP row. They are better than a quarter of the pooled grant
family at roughly three-quarters GVR,
so the pooled rate reads 0.467 against the paid 0.354. Eleven points is not a
rounding error against a difference-form rule: a predictor knowing only its own
segment's rate would bank `(0.467 − 0.354)² ≈ 0.013` per scored claim, larger
than the drift term this document already calls dominant, and the
identically-zero floor prices none of it. The salience *band* needs no such cut
— the cert-order share runs 0.350 / 0.352 / 0.353 across baseline / elevated /
high — so fee class is the whole of the population gap.

Reading the fee-class cut also keeps the pooling inside what `StatPackTerm`
permits. That field warns the `dispositions` split is "safe within a Term and
meaningless between them", because the `gvr` label is a forward convention and
an un-relabelled Term carries its GVRs as plain `granted`. On the committed pack
that convention gap sits **entirely in the IFP class**, whose cert-order share
drops to zero in OT2023 and OT2024 against 0.72–0.95 in its neighbours; the paid
series stays inside 0.29–0.46 throughout.

One residual bias remains. A summary reversal is a cert-order disposition no
resolver mints — the `summary-reversal` label has none — so such an order sits
in the `granted` bucket and counts in the denominator but not the numerator,
pushing the rate down by an amount nothing the pack publishes bounds. Note what
that does and does not buy, because the tempting reading is wrong: under the
difference form a baseline that is off in *either* direction hands a predictor
reporting the true rate `(π − b)²` for free, and the floor prices none of it. A
downward-biased baseline is therefore **not** conservative and not a safety
margin; it is unearned score. The cut that would retire it is exactly the one
`Outcome.disposition_route` exists to build.

**The availability mask is a property of the record, never of the predictor.**
A claim is unresolvable — `outcome: null` on its row, excluded from the total —
only where the committed record does not disclose what it needs (save the
run-timing mask below): an outcome
without a `signals` block, a context whose signals were unobservable, a CVSG
already on the docket making the increment vacuous. A predictor cannot decline
its way into the mask, and every declared claim is answered regardless of
whether it will resolve. `cert-v2`'s two additions widen the mask's vocabulary
by one kind: a **not-assessed** null, where the outcome's marker is absent
because no retained order text was read. A marker is written only from a payload
the refresh channel actually held, and a case's payload lives in the content
store rather than in git, so the null is the ordinary state of a committed
outcome rather than an edge — and it is exactly the state a `false` would
misreport. False and unobserved are
different facts and the record keeps them apart, the same line
`signals_observable` draws on the prediction side and `Outcome.signals`'s own
absence draws on the resolution side.

**One mask reads when the cell ran, not what it was provisioned.** The three
increment flags — `cvsg-increment` here, `response-requested-increment` and
`referral-increment` on the interim set — forecast a signal the frozen context
did not show. A forward cell runs some time after its record was cut and may
read the live docket, so the signal can already be there when it runs, and a
near-certain "yes" then states an observation rather than a forecast. The scorer
reads the cell's run against the signal (`set_aside.increment_timing`): the
pre-mint poll, which records what the served docket showed of each signal just
before the cell was minted, decides where it read one, with the post-run poll
beside it where it read the signal absent; without one, the
signal's committed docket date is compared with the cell's run day in Court
time — the response-requested moment's `opened_at`, the outcome's
`signals.cvsg_date`. A signal on the docket before the run masks the claim
(`outcome: null`, `mask_reason: signal-before-run`) — its own reason, since it
is conditioned on run timing rather than on the frozen record and so is not the
vacuous mask. A signal the record cannot order against the run — read absent
by the pre-mint poll and present by the post-run poll, or, unpolled, dated the
run day itself — leaves the claim resolved, and the boards' `stratify` pass
sets it aside from their default figures under `increment-run-day`, with a
sensitivity line counting it back (metrics/README.md). On `claim-scores.json`
only `cvsg-increment` is affected; `response-requested-increment` and
`referral-increment` sit on no claim surface. No committed artifact dates a
referral, so without a usable pre-mint poll reading of the referral a
`referral-increment` claim's timing is unassessable and the claim keeps the
resolution its record gives it. Such claims — on any cell whose pre-mint poll
carries no `signals`, recorded no reading of the referral (an `unavailable`
poll, a docket with no proceedings, a failed signal reading), or is missing
(no `usage.json`) — stay unguarded by this rule and must not enter any
scored figure without a corpus-dated reading (`interim_signals.referral_date`). Any baseline later added for the three
claims is computed over the run-time population the mask leaves in, never the
cut-conditioned one, or the mask re-bases skill rather than removing
observations. The mask and the set-aside are plausibly
correlated with the outcome: an application the Court acts on within days of
arrival is the contested kind.

**The two additions, against the eight tests.** The same eight drawn from the
withdrawn set above, in the list's order.

*The summary-disposition route.* (1) Not determined at prediction time: the
snapshot of a pending petition carries no grant order, so nothing in it says
which route a future grant would take. (2) It is a level rather than an
increment, and legitimately so — there is no prediction-time value to move away
from, because the quantity does not exist until the grant does; the increment
discipline binds a claim about a docket field that already has a value, which
this is not. Leakage is handled structurally instead: a forward cell's docket is
pending by the provisioning guards, and a replay cell's snapshot is placed at its
cutoff, so the claim is not keyed on `signals_observable` and needs no context
freeze. (The forward population here is the cert petition baseline, which reads
the latest snapshot: its declared moment is the distribution, not the docketing
its opening date carries, so the moment cutoff does not place it.) (3) The baseline is conditioned twice over on the
population that is actually scored — the grant family the resolver conditions
on, and the paid fee class the salience gate selects — and pooled strictly
prior, never on the case's own trajectory. The **sample** takes the same
discipline as the baseline, which is the subtler half: assessability is keyed on
coverage alone, so a GVR whose record carries no payload is masked exactly as an
unassessed plenary grant is. Gating only the plain-`granted` path would have
made the cases resolving 1 always assessable and the cases resolving 0
assessable only where a payload happened to be retained, and a mask correlated
with the outcome it masks is leakage wearing a coverage sentinel's clothes. What
remains is a coverage-limited population — markers are written only as dockets
refresh — which the claim's declared population states rather than corrects.
(4) The floor is the block's own: a forecaster
reporting the published prior-Term rate scores exactly 0, computed rather than
asserted. (5) Not censored on the side that matters: the rate is a ratio
*within* the resolved grant family, and a grant's route is fixed by the order
that grants it, so an open Term's still-pending petitions are absent from
numerator and denominator alike rather than from one of them. (6) Neither side
derives from the other: the marker is parsed from order text at resolution, the
baseline from prior Terms' published counts. (7) Weighting is a non-issue here
for a stateable reason — every stored row is one petition, so the ratio is a
count of grants; the fee-class cut is what makes the *frame* uniform, since the pooled
cut mixes two populations of which only one is ever predicted. (8) **This is
the test the conditioning exists for.** Unconditionally the class runs near one
percent of resolved petitions, inside the band test 8 rejects; conditioned on
the grant family it is roughly a third, which is the level at which a correct
call is worth more than a season of quiet reporting. What the conditioning costs
is denominator: the claim scores only on grants, a few percent of cells in the
baseline band, so a season's realized route total rests on a handful of draws
even though its *level* clears the test. A per-claim scored count beside the
total is owed before any route total is read as evidence rather than coverage.

*The dissent from denial.* (1) Not determined at prediction time: the denial
order does not exist yet, and no pending-docket field anticipates it. (2) A
level, on the same reasoning and with the same structural leakage control as
the route claim. (3) No baseline exists yet, so test 3 is deferred rather than
passed — the claim is declared and unscored, exactly as the two increments are,
and the cut that carries it will have to condition on the denied population
that the claim's resolver masks to. (4) Same deferral: no baseline, no floor to
compute. (5) The censoring question is the reason the eventual cut cannot be a
whole-corpus rate: a noted dissent is recorded in the denial order itself, so
resolved-only is the right frame here, but the *coverage* gap is real and
separate — the marker fills only as dockets refresh, so the first cuts will
price a coverage-limited population and must say so. (6) Neither side derives
from the other. (7) Each stored denial is one petition, so any
future baseline over them counts rows;
`metrics/README.md` governs. (8) **Aggregated existence is the whole design, and
the test is not yet passed — only survivable.** Per-Justice notings sit near one
percent of petitions and concentrate in two Justices (from the public record;
no committed cut counts them), so the fine claim fails on volume outright. The
aggregate — "some Justice noted a dissent" — is the coarsening test 8 itself
prescribes, and it *may* clear: the rate that matters is not the docket-wide one
but the rate over the **gated** population, and noted dissents concentrate in
exactly the relisted petitions the salience gate selects, so the two can differ
by a lot. Test 8's own instruction is to measure before declaring, and nothing
measures this yet — which is the second reason the claim ships with no baseline,
beside the missing cut. The `dissent_from_denial` parser over retained payloads
is what would retire the estimate, and the measurement is owed before the claim
scores rather than before it is declared.

The per-Justice prohibition is structural, not stylistic: nothing in the
mechanical family records or
resolves a per-Justice dissent, and the noted votes the orders source does
write into `Outcome.votes` are admitted to no scored path.
`docs/decision-model.md` pre-registers that an individual cert vote is never
scored, and `pipeline.moments.scores_votes` enforces it — vote scoring is
admitted only on a declared merits moment, so a channel that populated cert
votes would not put this claim through a scored path.

**`cert-v1` is superseded where it is declared, and kept where it is the
fallback.** A version id names what a cell was *asked*, and the declaration is
resolved from the **event**, not from the prediction: `score_claims` reads
`declared_claim_set(event_id)` at stamp time and stamps the version it finds. So
the two halves of the table behave differently, deliberately. The kind-keyed
fallback in `pipeline.claims` — what an entry-pinned petition event or a legacy
id resolves to — stays at `cert-v1`, because those cells were elicited under
that contract and scoring them against a larger set would report claims they
were never asked for as unstated. Every **declared moment** advances with the
moment table.

The consequence is worth naming rather than glossing: because the set is
resolved from the event, **a moment's version bump does not re-score old cells
under the old set — it strands them.** A prediction that states only cert-v1's
three claims against a moment declaring `cert-v2` yields *no block at all*
(the set is mandatory, so a partial answer scores nothing), and `validate` names
the two unstated claims. Nothing is stranded, because the elicitation surface
moved before any `cert-v2` cell ran: the predict prompt asks for all five
claims from the same promotion that carries the declaration, so every committed
cert-stage block states all five and none states cert-v1's three. That is what
keeps the version bump from being a declaration without an answer.

A claim total is likewise not comparable across the boundary: a `cert-v2` block
sums over a different set, so the two are pooled no more freely than a total
from a cell run under a different process digest — `metrics/README.md`'s
`declared_set_versions` rule is where that is enforced.

**The declared merits set: `merits-v1`, carried by `merits-v2`.** `merits-v2`
adds the authorship distribution claims (*The authorship claims*) and leaves
the binary claim unchanged. Every declared merits moment — the
grant moment `evt-order-judgment`, the briefed moment `evt-brief-judgment`, and
the post-argument moment `evt-argument-judgment` —
carries it, reached through the declared-moment table rather than by event id or
kind: a forecast taken after briefing answers the same claim as one taken at
the grant, and only the evidence behind the answer differs. The set declares
exactly one claim,
`judgment-disturbed`: the binary disturbed projection of `Outcome.judgment`,
restating the merits headline `probability` the way the cert set's
`disposition` claim restates its headline (a divergent pair voids the block
identically). Its baseline is `pipeline.base_rates.merits_base_rate` — the
statpack merits section's disturbed rate pooled over strictly-prior Terms,
version-free — read at the **grant** Term (`fedcourtsai.supremecourt.october_term_year` over the merits
event's `opened_at`), never the frozen context's docket-number Term, which
runs a Term later for a summer-docketed pre-October grant and would admit the
case's own cohort; so the claim scores only
once prior grant Terms carry parsed judgments, clear the pooled minimum,
and carry the pool guard's count on every Term inside the window
(`docs/decision-model.md`'s three guards). A DIG and an equally divided
affirmance resolve 0 (undisturbed) and sit in the baseline's denominator the
same way; `docs/decision-model.md` is the registered design.

**The declared interim set: `interim-v1`, carried by `interim-v2` and
`interim-v3`.** All three interim moments — the application on arrival, after
the Court called for a response, and once one was filed, which is declared
and switched off so that no cell is minted at it — name `interim-v3`,
which declares `interim-v1`'s four binary claims beside `order-writers`, so
they answer the same four, reached through the moment table like the merits
set. `interim-v3` differs from `interim-v2` in one resolution only: its
`interim-disposition` claim resolves on the finer interim reading. A cell
stamped before `proc-v17` (`process_version.FINER_INTERIM_READING_FROM`) was
asked `interim-v2` and is scored under it, and one stamped before `proc-v12`
under `interim-v1` (`pipeline.claims.declared_claim_set_for`), so the two
resolutions of the disposition claim never share a set version on a claim
board. The claims do not change because the forecast was taken later; only
the information set does, and that lives on the aggregation key.

| Claim | Resolver | Baseline |
| --- | --- | --- |
| `interim-disposition` | `Outcome.actual_granted` — the interim binary (relief granted) — for a prediction stamped before `proc-v17`; from `proc-v17` on (`process_version.FINER_INTERIM_READING_FROM`, keyed on the scored prediction's label) `Outcome.interim_granted`, the finer reading's binary, under which partial relief is granted and a moot dismissal masks the claim `dismissed-moot` (an outcome recorded with no finer reading masks it `finer-reading-absent`). The increment claims beside it resolve on the escalation signals, which the reading does not touch. It restates the headline `probability` so the set is self-describing, and voiding the block on a divergent pair exactly as its two siblings do. Under `interim-v2` it reads the same committed field the cert `disposition` claim reads and reuses the same resolver; the id is distinct because baseline routing is keyed on it, and pooling the two under one id would average a cert grant rate with an interim one over populations resolving on different standards | The substantive slice's grant rate pooled over **application**-Terms strictly before the case's own (`base_rates.interim_base_rate`), read from the frozen context's Term — over the finer counts (`finer_granted` / `finer_resolved`, moot dismissals out of both) for a `proc-v17` or later prediction. Version-free and band-free — an application freezes no salience band by rule, so there is nothing for the cert set's frozen-band pairing to condition on. `None` below the pooled floor, and its registered limitation travels with it: the pool is the whole substantive slice while the scored cells are reserve-selected in escalation-ladder order, so it is not conditioned as the predictor is (`docs/salience.md`) |
| `response-requested-increment` | 1 iff `Outcome.interim_signals.response_requested`, given false — and observable — at prediction; masked as **vacuous** where the Court had already called for one, the flag being max-latched so there is nothing left to forecast. The CVSG increment's shape, over the interim docket's analogue of it | None yet. The pack's `response_requested` column is an **unconditional** count over the whole substantive slice — every application that had drawn a request as at the build, pending ones included. The claim needs the arrival-conditioned hazard: among prior-Term applications that had not yet drawn one at the disclosed posture, the rate that went on to. An unconditional level fails test 3 above; and because the column's denominator is the whole slice while the resolved counts beside it are the machine-matched-resolved subset, it is also **right-censored** — a still-pending application contributes a "no" it may yet reverse — which is test 5 |
| `referral-increment` | 1 iff `Outcome.interim_signals.referred_to_court`, given false — and observable — at prediction; vacuous-masked on an application already referred, a referral never being undone | None yet, the same two gaps over `referred_to_court`: unconditional across the slice rather than the rate at which an unreferred application becomes a referred one, and censored by the same pending tail |
| `amicus-increment` | 1 iff `Outcome.interim_signals.amicus_briefs` rose strictly past `Prediction.context.amicus_briefs`; masked where either end is undisclosed, and with **no** vacuity arm — the count is unbounded above, so a docket already carrying briefs can always carry another. The relist increment's shape rather than the CVSG's. The two ends are cut differently — the resolution end at the end of the disposition day, the prediction end at its own moment — and on an `arrival-position` cell that asymmetry biases this claim upward; the paragraphs below Test 6 state both | None yet, and the gap is sharper. `with_amicus` *is* published per Term, so coverage is not the problem: it counts applications carrying *at least one* brief, collapsing the conditioning variable itself to a flag while the claim is a rise past a specific count — test 3 at its sharpest — and it carries the same pending-tail censoring |

Against the eight tests, in order of what they decided here.

**Test 2** is what the set is built around — three of the
four claims are increments resolved from *both* committed ends, the frozen
context's as-at-prediction values against the outcome's `interim_signals`, which
is what the monotone signals demand. **Test 1** passes for all four: each
resolves against a quantity the provisioned snapshot discloses a state of, read
as at the cell's own moment rather than as it stands now.

**Test 3** is the register's hardest question here, and the reason three of four
baselines are `None`: no published cut is conditioned the way the predictor is,
and an unconditional share offered in its place would make an uninformative
claim look informative. It also lands, unresolved, on the *fourth*. The interim
disposition baseline pools the whole substantive slice while the cells scored
against it are reserve-selected in escalation-ladder order, so it is coarser
than the disclosed conditioning. That gap is registered in
[salience.md](salience.md) rather than corrected: the registered baseline stays
unconditioned, and a per-moment reference line
(`population_moment_skill_score`) sits beside it at the two later moments, with
none at arrival. It is why an interim skill number is not by itself evidence of
forecast skill. **Test 4** is not reached: only the
disposition claim carries a baseline at all, so no floor-bearing control exists
to bound a free score against.

**Test 5** bites twice on that baseline. Its denominator is selected for
machine-matchable resolution text, and the escalation columns beside it are
right-censored by the pending tail — a second, independent reason the increment
baselines stay `None`. Both caveats travel with the number wherever it is quoted
rather than being corrected away. **Test 7** is clean on weighting — every
application row stands for itself
and the counts are raw — but **not** on frame uniformity: parse coverage differs
sharply between application-Terms, so a pooled rate blends a Term the poller
covered fully with one it reached only in part, and that unevenness is the
leading candidate explanation for the spread between Term rates. **Test 8**
passes on the realized substantive grant rate, which runs between roughly 7.5%
and 20% by Term —
clear of the boundary where a season's total collapses to a Bernoulli draw.
**Test 6** holds because the two ends are read at two different times from two
different channels: the resolution end is a latched corpus column frozen at
resolution, the prediction end a re-parse of the provisioned snapshot's own
entries. Neither is a function of the other.

The two ends also take **different cuts**, which anyone reading an increment has
to know. The resolution end stops at the **end of the disposition day**, so an
amicus entry sharing that date is counted whatever its position on the docket.
The prediction end stops earlier: at the entry that opened the cell's moment
where `context.cut_kind` is `arrival-position`, and strictly before
`context.cutoff` on the null arm that every cell committed to date takes.
`docs/salience.md` records why each end is cut where it is — an information set
is positional, a statement about the decided docket is not.

**On the positional arm the asymmetry biases `amicus-increment` upward, and the
bias is not a forecast.** The date rule and the resolution end agree about the
opening day — the cutoff is the day *after* the moment opened, so a same-day
entry is inside the information set however the docket orders it. The positional
rule and the resolution end do not: the snapshot stops at the opening entry, so
an amicus entry docketed later that same day is outside the cell's set while the
resolution end counts it, and the claim resolves positive with no docket movement
at all — the entry existed when the forecast was taken and was withheld from the
forecaster. The effect concentrates on the fastest-moving applications, which are
also the ones the interim reserve ladder funds first. On such a cell a resolution
of 1 is therefore not by itself a hit; it is one only where the entry that moved
the count postdates the anchor. `docs/freeze-record.md` registers this, and
records that no committed cell takes the positional arm while the interim
arrival moment's future cells will.

One further consequence: the resolution end's bound is on the *derivation*, not
on the stored column, which max-latches — so a row whose count latched before its
disposition date was readable can carry a value the bound would not have
produced, and only a corpus re-derivation moves it.

One seam the set does not reach today. No published surface reads an
`interim-v1` block: the claim board filters to the cert stage's first moment, so
the block is computed and banked rather than reported. The elicitation is not a
seam any more — the predict prompt asks an interim cell for all four claims from
the same promotion that carries the declaration, since a prompt edit moves the
pre-registered process digest and the two had to travel together.

Two properties of the record are worth stating rather than discovering. The
response-filed moment is the one at which `response_requested` is usually
*already* true, so that cell's increment block is mostly vacuous-masked; that is
a fact about the ladder, correctly handled by the mask, not a defect in the set.
And no claim is about a response being **filed**, deliberately: a respondent may
answer uninvited, so it is not a rung of the Court's own attention; its committed
channel is a date column carrying the undated-entry undercount rather than a
max-latched flag; and the moment named for it is the one whose keep-or-drop
decision is still open — nothing in the moment register marks it provisional,
because the question is whether the moment earns its cells at all, not whether
the harness can mint it. Retiring it costs the set nothing, whereas a claim
declared on it would settle that question by inertia.

**What stays out, and why.** The merits vote claims, and any scored reading of
the writing claims (*The authorship claims* below), wait for a populated vote
source:
`Outcome.votes` is `[]` on every committed merits outcome — the merits outcome
writer deliberately records none, because docket text discloses no
provenance denominator — and no committed merits outcome carries
authorship or separate writings yet (`Outcome.merits_author` and
`Outcome.writing_roles` exist and the opinions writer fills them, but no merits
outcome has been stamped); the per-Justice forms also
fail the redundancy and volume conditions (`docs/decision-model.md` records
the full test-by-test analysis). All semantic claims rest on opinion
coverage, which follows the Court's own documents as the per-opinion record
stores them (*What remains unbuilt* below) — the body itself living in the
content store, since the index is payload-free. Their blind-grading
precondition above is met on the explicit-identifier channel and on the
engine channel's tool *names* — the staged retrieval log respells each call's
`tool` as an engine-neutral class
(`fedcourtsai.blinding.neutral_tool_class`) — though the respelling covers
that field alone, and three residuals survive it: the call-class *profile*
narrows the guessing space the way prose style does, a candidate's own
`retrieval.md` prose can name a tool the scrub's identity terms do not
cover, and a query slice passes through unrespelled, which matters most for
the engine whose freeform calls carry program source naming its manifest
tools in the raw vocabulary (the blinding module's residual list states
these). The alpha
that will meet them when they land — and what it deliberately
does not yet decide — is *The semantic family, alpha*.

### Non-standard dispositions, end to end

A disposition other than a plain grant, denial, affirmance or reversal reaches
the scored surfaces through the same writers as any other. This table follows
each one from its corpus label to the outcome written, every claim that grades
or masks on it, and whether it enters a base-rate pool. Each row names the
test that pins it; where a row rests on a corpus count instead, the count and
its vintage are given.

| Disposition | Corpus label | Outcome written | Claims | Pools | Pinned by |
| --- | --- | --- | --- | --- | --- |
| GVR in the cert order | cert `disposition` `gvr` | Cert outcome, `actual_granted` 1 (`gvr` is in the grant family), `disposition_route` `gvr` from the label | `disposition` grades 1; `summary-disposition-route` grades 1; `dissent-from-denial` vacuous. No merits event is minted (`opens_merits_proceeding` is false) | Grant family in the cert pools and the summary-route numerator; never the merits pool | `test_gvr_and_summary_reversal_mint_no_merits_event`, `test_convergence_reads_a_munsingwear_gvr_from_the_stored_snapshot` |
| Summary reversal or GVR recorded as `granted` | `granted`, with a merits judgment dated the grant's own day (`summary-order` or `summary-opinion`) | Cert outcome, `actual_granted` 1, `disposition_route` `summary-merits` through the same-day guard, whichever of vacatur or reversal rode the order | `summary-disposition-route` grades 1 (a binary claim, so the marker's name moves no grade); `correct` is 1 for a `summary-reversal` call and for a `granted` one (`pipeline.evaluate.summary_reversal_matched`); no merits event is minted on a case whose judgment has latched | Out of the merits pool's `parsed` slice: the same-day guard counts it in `cert_order_excluded`. The label is not rewritten, so the cert grant-family counts keep it as a grant. 25 such rows granted since 2025, all with a gap of 0 days (production corpus, origin/main pointer, latest pull 2026-10-28) | `test_merits_population_excludes_judgments_that_rode_the_grant_order`, `test_minting_never_reopens_a_resolved_merits_event`, `test_a_lost_grant_on_a_decided_or_stale_merits_case_records_without_minting` |
| Partial grant | `granted-in-part` | Cert outcome, `actual_granted` 1; it opens a merits proceeding, so the merits event mints | `disposition` grades 1; `correct` reads `granted-in-part` and `granted` as one label on either side (`pipeline.evaluate.cert_label`), and the cert resolver records a question-limited grant as `granted`; `summary-disposition-route` resolves on it, while its baseline counts the grant family only, which leaves `granted-in-part` out of the denominator (a small population mismatch, unmeasured) | Merits pool once a judgment parses | `test_granted_flag_maps_partial_grant_to_granted` |
| Dismissed as improvidently granted | merits `Judgment` `dig` | Merits outcome, `actual_granted` 0 | `judgment-disturbed` grades 0 (the judgment below stands); `judgment_correct` is an exact match on `dig`; `majority-author` masked | In `parsed`, counted undisturbed | `test_judgment_disturbed_resolves_through_the_shared_projection`, `test_a_dig_and_an_equally_divided_court_stay_in_as_undisturbed` |
| Affirmed by an equally divided Court | merits `Judgment` `equally-divided` | Merits outcome, `actual_granted` 0 | As a DIG: `judgment-disturbed` 0, `judgment_correct` exact, `majority-author` masked | In `parsed`, counted undisturbed | The same two tests |
| Merits case ended with nothing decided (a Rule 46 dismissal, a dismissal as moot, an abatement, a vacated grant) | `merits_terminated`, `merits_judgment` null | No outcome. The merits backfill closes each open merits event as `resolved_without_outcome` with the reason `merits-terminated`, and a committed prediction on it is never graded | None: there is no outcome to grade against, and a termination never reads as undisturbed | Out of `parsed` and of the disturbed rate | `test_backfill_closes_a_terminated_rows_open_merits_events`, `test_a_merits_moment_closed_by_its_termination_is_no_gap_until_a_judgment_parses` |
| Bare mandate notation ("Judgment issued.") on a decided docket | `merits_terminated` `judgment-issued` | No outcome, and the merits events stay open: the docket was decided and the parser missed the entry, so they wait for a parse | None until a judgment parses | Out of `parsed` until then | `test_backfill_closes_a_terminated_rows_open_merits_events` |

The cert-stage label of a vacated grant (`grant-vacated`) still reads as the
grant the Court withdrew: its cert outcome says `granted`. Reconciling that
label moves the cert grant counts, so it is a separate, registered change.
Interim partial grants and moot dismissals are read as denials; that parse is
tracked on its own and not restated here.

### Where each forecast content class goes

`predicted_reasoning.md` is a forecast document, and the whole point of keeping
it apart from `reasoning.md` is that a forecast can be scored while a rationale
cannot. Prose is not resolvable deterministically, so what is **scored** are
the structured claims that carry the same content — the mechanical `claims`
block, and on a merits cell the graded `semantic_claims` block. The document
itself is **graded** as a whole, by a reader under an anchored rubric
(`predicted_reasoning_quality`, *Grading the forecast document, design*): a
grade beside the scores, never folded into one, and rolled up on a board of
its own. This register is the join between the content classes and those routes. Every
content class the predict prompt asks a cell to commit to appears here with its
route, so that *unscored* is a stated position rather than an oversight. A class
the prompt elicits and this table does not name is a defect in one of them.

**Context-only** is a real route, not a euphemism. It means: elicited because it
disciplines the forecast and because a reader of the cell needs it, resolved
against nothing, and never counted anywhere. Each context-only row names what it
would take to move — a field, a channel, a widened framing — or names the
pre-registered rule that keeps it there permanently.

| Stage | Content class the prompt elicits | Route | State |
| --- | --- | --- | --- |
| cert | Whether the Court grants review | `disposition` (`cert-v2`), restating the headline `probability` | **Scored** against the frozen band's risk-set rate over strictly-prior Terms, subject to the version pin — the same baseline the headline skill score uses |
| cert | Whether the petition is relisted further | `relist-increment` (`cert-v2`) | Declared and resolved; baseline pending a per-Term relist-bucket cut, so the probability is banked |
| cert | Whether a CVSG issues | `cvsg-increment` (`cert-v2`) | Declared and resolved; baseline pending a censoring-corrected per-Term cut |
| cert | *When* a CVSG would issue | Context-only | No timing claim is declared at any stage; a horizon claim needs a resolution-clock design the register does not have |
| cert | Whether a summary disposition is the likelier route | `summary-disposition-route` (`cert-v2`) | **Scored**, conditional on a grant, against the prior Terms' cert-order share of paid grants — but *not assessed* wherever the outcome retained no route marker, which is the ordinary state of a committed outcome rather than an edge |
| cert | Whether any dissent from denial is noted | `dissent-from-denial` (`cert-v2`) | Declared and resolved as aggregated existence, and *not assessed* wherever no order text was retained; baseline pending a cut over the denied population, so the probability is banked either way |
| cert | *From whom* the dissent comes | Context-only, permanently | The per-Justice form is a pre-registered prohibition (`docs/decision-model.md`): a cert vote is observed only when a Justice chooses to note it, and `moments.scores_votes` denies vote scoring off the merits stage by default |
| cert | Which question presented the Court would take | Context-only; named `semantic-v2` candidate | It resolves against the **grant order and the QP text**, not an opinion body, so declaring it needs `requires` widened past an opinion class; and pinned at the cert stage it is ~96% masked over the paid modern-cert census, since a QP is never taken in a denied case |
| interim | Whether a response will be called for | `response-requested-increment` (`interim-v1`) | Declared and resolved; baseline pending an arrival-conditioned hazard the pack does not publish |
| interim | Whether the application is referred to the full Court | `referral-increment` (`interim-v1`) | Declared and resolved; same gap |
| interim | How many further amicus briefs arrive | `amicus-increment` (`interim-v1`) | Declared and resolved; same gap, sharpened — the published column collapses the count to a flag |
| interim | How the application is disposed of | `interim-disposition` (`interim-v1`) | **Scored** above the pool's registered floor, against the strictly-prior substantive grant rate |
| interim | *When* it is disposed of | Context-only | The timing row above, on the interim docket |
| merits | Which of the six judgment labels the Court enters | `judgment-disturbed` (`merits-v1`) on the binary; the multi-class form is context-only | The binary is **scored**; the six-way form waits on a per-label distribution claim of its own, exactly as the cert disposition claim's does |
| merits | Whether a procedural exit (a DIG, an equally divided Court) is live | Folded into `judgment-disturbed` | Both resolve *undisturbed*, so the binary prices them; the label-level call rides the multi-class row above |
| merits | The ground the majority rests on | `majority-ground` (`semantic-v1`) | **Graded**, not scored. The machinery is live end to end; every unit masks until opinion bodies accrue, and the vantage caveat travels as prose |
| merits | How broad that ground is | `ground-breadth` (`semantic-v1`) | The same, on a separate axis — never a conjunct of the row above |
| merits | The ground stated coarsely (statutory vs constitutional, which provision) | **Rejected** | Fails test 2: the question presented already discloses it, so it is a level the snapshot hands the predictor rather than a forecast |
| merits | The vote lineup and the split | Context-only, banked in `votes` | Pre-registered pending a populated vote source: `Outcome.votes` is empty on every committed merits outcome because docket text discloses no provenance denominator, and the registered opinions source is written only by the dispatched `opinion-votes` pass. Merits votes are banked and scored against complete records the day one is written; cert votes never are |
| merits | Whether a separate writing splits the rationale from the result | Context-only; **mechanical** family the day a field records it | Existence is a countable docket fact, not a reader's judgment, so it belongs with a real baseline and a proper score rather than as prose graded by impression. `semantic-v1` holds no place for it |
| merits | Which question presented the Court reaches and which it leaves | Context-only | The merits-side twin of the cert QP row, with the same framing gap |
| merits | Authorship and the writing roles | `majority-author`, `separate-writers` (`merits-v2`) | Distribution claims the predict prompt elicits on every merits cell (*The authorship claims*); they resolve from the `merits_author` and `writing_roles` the opinions writer stamps on a merits outcome |
| any | The forecast document as a whole: its central claims, including what it volunteers beyond the declared sets | `predicted_reasoning_quality`, with its central-claims list in `predicted_reasoning_review` | **Graded**, not scored, on every stage. Collected by every judge on every cell from the registering label on; the `forecast-document-grades` board rolls it up, and it enters no claim total, no rank key and no other grade |
| any | The rationale for the predictor's own number | Never scored, by construction | That is `reasoning.md`, a different document with a different epistemic status: it resolves against nothing. `reasoning_quality` grades its soundness and grades no forecast |

Three properties of the table are worth reading off it. **Every scored route is
mechanical or graded, never prose** — the document is the human-readable form of
a structured claim, and the two must agree, but only the structure resolves.
The document's own route is the graded one: `predicted_reasoning_quality` is a
reader's grade of the whole document under an anchored rubric, recorded beside
the scores and never inside any of them.
**Banked is not scored**: six declared claims carry no baseline yet — the two
cert increments, `dissent-from-denial`, and all three interim increments — and
their probabilities accumulate against cuts that do not exist rather than
counting toward anything. And **two rows are permanent**: the per-Justice cert vote and
the coarse doctrinal ground are not waiting on data — they are ruled out by a
pre-registered prohibition and by test 2 respectively, and a later version would
have to answer those reasons rather than rediscover them.

### Why a cert-stage claim resolves against the outcome, not the corpus

`distribution_count` and `cvsg_date` are also **corpus** columns, and the corpus
is mutable: there they carry the current value, not the value at any fixed
moment. Resolving a claim against them would break condition (1) — a claim needs
a source fixed before scoring — in a way that is easy to miss, because the claim
looks scoreable and the number looks right.

Two distinct problems, and only one of them is solved. Re-scoring the same cell a
month later would read a different column value, so the score is not reproducible
— which for a pre-registration record is disqualifying. Separately, an increment
claim needs the value at *both* ends: as at prediction and as at resolution.

The reproducibility half is fixed, on the outcome rather than on the scoring:
`outcome.json` carries a `signals` block recording the distribution count and the
CVSG date **as at resolution**, beside the disposition it already records. That
end is immutable and committed, so it scores the same way forever.

The other end is committed too: `Prediction.context` is the harness-written
`PredictionContext` block, derived from the provisioned snapshot — never the
agent's word — carrying `distribution_count`, `cvsg_date`, the salience band
and its version, the interim escalation trio (`response_requested`,
`referred_to_court`, `amicus_briefs`, frozen on application cells only), and
`signals_observable`, which is what keeps absence honest for both families
(a snapshot whose proceedings were never parsed reads as unobservable, not as
zero). An increment claim is therefore computable end to
end: the prediction-time value from the prediction's own context block, the
resolution-time value from the outcome's matching signals block — `signals` at
the cert stage, `interim_signals` at the interim one, on the identical argument. The block is nullable, and
**only the cells that ran after the field landed carry it** — the committed
predictions minted before it carry none at all — so an increment claim
scores only the cells that carry the block: a coverage boundary the claim's
declared population must state, not a defect, and a **time-skewed** one (the
covered cohort is whatever runs after the field landed, so a coverage-limited
total is not comparable to a full-set figure).

The `Outcome.signals` block's *presence* carries meaning too. It is written
only where the proceedings were live-parsed, mirroring the corpus's own
coverage rule, so an absent signals block means nothing was observed while a
present one means it was — and inside it a null CVSG date says no CVSG was
called for rather than that nobody looked. A claim cannot resolve against a
field that conflates those two. `Prediction.context` draws the same line
differently: the block is written on every provisioned cell, and
`signals_observable` inside it is what separates observed-absent from
never-parsed.

### What that adds up to

The merits *vote* half of this document is blocked on data that is not
scheduled: per-justice votes and opinion bodies. That is the honest state of
it, and it is why that half of the taxonomy is pre-registered rather than
implemented. The *writing* half is implemented as distribution claims
(*The authorship claims*), resolving from the writing roles the opinions
writer stamps. The
merits *judgment* half is not blocked: judgment detection resolves
`Outcome.judgment` from the docket, and `merits-v2` carries its one binary claim.

All three mechanical halves are declared: `Outcome.signals` and the two
order-text markers beside it freeze what a cert-stage claim resolves *against*,
`Outcome.interim_signals` does the same at the interim stage,
`Prediction.context` freezes what any of them resolves *from*, and
`cert-v2`, `interim-v1`, and `merits-v1` above are the sets the eight tests were
applied to. A change to
what a set carries is a new declaration version, never an in-place edit —
the same discipline the salience function keeps, which is why the id and the
claim count move together and a reader can price a total from the id alone.

Claim scoring still sits outside any earlier frozen process, by construction:
both prompts carry the claim contract in their digest-hashed bytes, so the
process version that asks for claims is distinct from every process that did
not, and a cell run under an earlier digest carries no claims block and scores
none. A claim total is never comparable across that boundary — the time-skewed
coverage note above is the same fact seen from the data side.

That coupling runs both ways, and it is the binding constraint on a set version
rather than a footnote to it: a declaration is only answerable once the prompt
asks for its claims, so **a set version and the prompt's statement of it move
together or the set is unelicitable**. A cert moment declaring `cert-v2` while
the predict prompt still names `cert-v1`'s three claims produces cells that
score nothing and that `validate` reports as incomplete — the declaration
standing ahead of the elicitation, which is a state to pass through in one
promotion batch, never one to run cells in. The conditional forms matter as much
as the count: `summary-disposition-route` is asked and priced **given a grant**
and `dissent-from-denial` **given a denial**, so a prompt eliciting either
unconditionally would collect a number its baseline does not answer.

Two consequences worth stating plainly:

- **Disposition alone is not worth a schema.** It would duplicate `brier_score`
  under a new name and report one claim as a "claim set". A cert-stage set of
  five, or a merits per-justice vote set, is the unit that earns the block —
  and the declared set keeps every claim whose baseline is still missing,
  because what the block collects meanwhile is their probabilities, which would
  otherwise be lost to the wait.
- **Nothing here may be published as a result** until the claims it scores
  resolve against fixed sources and the floor above is computed beside them.
  `metrics/README.md` governs what may be claimed from a number, and a claim
  total is not an exception to it.

### The authorship claims

A prediction under these sets forecasts the writings of the decision its
moment predicts.
One probability cannot carry a forecast over the bench, so these are
**distribution claims** (`Prediction.claim_distributions`): a claim id with a
probability per label, a label being a Justice's name as the roster spells it.
They are declared beside a set's binary claims, under `merits-v2`, `cert-v3`,
`interim-v2` and `interim-v3`, which carry their predecessors' binary claims unchanged and in the
same order (`pipeline.claims`). Every declared moment names its stage's version,
and the predict prompt elicits the forecast: the declaration and the prompt move
together, as the paragraph above requires. A cell stamped under a process label
before `proc-v12`, the first whose prompt asks for the forecast
(`process_version.AUTHORSHIP_CLAIMS_FROM`), was asked the predecessor set and is
scored under it (`pipeline.claims.declared_claim_set_for`), as is an unstamped
cell stating no distribution block: the binary claims are the same, so the
scores are, and the version a committed grading reports does not move with the
moment table. An absent distribution block is masked, as an absent `claims`
block is, and never guessed.

| Claim | Sets | Kind | Resolves from | Masked when |
| --- | --- | --- | --- | --- |
| `majority-author` | `merits-v2` | Categorical over the bench and `per-curiam`, summing to 1 | `merits_author`, the author the opinions listing prints on the decision's row, which the opinions writer stamps for every decision it finds, signed or per curiam (*Why the author resolves from its own stamp*); the label set is the Justices in the outcome's `writing_roles` where observed, else the author alone, and the score is the same either way, since a label the outcome leaves out resolves 0 | No stamped author (no listing row dated the outcome's resolution, or a row whose author code is not on the roster), an unclassified decision method, a method that disagrees with the stamp or falls outside the argued population (a stamped Justice off `argued-signed`, a stamped `per-curiam` off `argued-per-curiam`), so a summary opinion and a decision with no deciding opinion (a DIG, a summary order), or observed roles that contradict the stamp (the stamped Justice missing from them, holding a role other than the lead or a mixed one, or another Justice holding a lead) |
| `separate-writers` | `merits-v2` | Per Justice, each probability on its own | Whether each participating Justice wrote anything but the lead opinion: a concurrence, a dissent, either in part, or a writing of mixed role | Unobserved roles, which covers every per curiam the opinion record derives no lineup for, and a signed decision whose roles name no single lead writer (a null role there may be the lead opinion in part) |
| `order-writers` | `cert-v3`, `interim-v2`, `interim-v3` | Per Justice | Whether each participating Justice wrote on the order, off the orders source's observed roles | Unobserved roles, and any merits outcome |

**Scoring.** The rule above, `(b - y)^2 - (p - y)^2`, is applied once per
label, and the claim's kind fixes how the terms combine before any outcome
exists. A categorical claim **adds** its terms over every label either side
names, a label the forecast leaves out stating 0, so mass on a Justice who did
not sit is a miss rather than dropped (the baseline prices the whole seated
bench, so a forecaster who knows of a public recusal earns that knowledge); it
is bounded by 2, the multi-class form
this document already registers. A per-Justice claim **averages** its terms
over the Justices the outcome resolves, so a bench of nine weighs as one claim
rather than nine, the weighting the *No claim may be derived from another*
section requires the harness to declare; it is bounded by 1, and it scores
nothing when the forecast or the baseline omits a Justice the outcome resolves.
Each combination of proper terms with weights independent of the forecast
is proper. The categorical bound assumes the baseline is a distribution too,
which a baseline cut must satisfy.

**`order-writers` is collected and never scored.** A writing on a cert order
sits near 0.2% per Justice-order (about 0.5% for the most frequent writer):
on the committed orders-source outcomes of 2026-10-23, 48 of 2,921 carry any
writing, concentrated in three Justices, and 7 of those 48 carry two. The per-Justice form fails test 8, and a "who, given someone writes"
categorical has no single answer on an order with two writers. The existing
`dissent-from-denial` claim stays the scored part of the cert stage; the
writers forecast is resolved and banked beside it.

**Baselines.** Both scored claims' baselines pool the statpack's authorship
section (`metrics/README.md`), the per-opinion record per Term, over the
October Terms strictly before the one the cell's snapshot falls in, inside the
lookback band `salience.base_rate_lookback_terms` sets (the record starts at
OT2020, so the band reaches no further back), priced over the Justices sitting
on the snapshot date (`pipeline.base_rates`). Only argued decisions count, the
population a merits forecast is made on: a summary per curiam, which the
author claim would resolve as `per-curiam`, is a population a merits case
rarely sees. A signed decision the separate-writers claim masks (its author
also wrote separately, or it carries a second lead writing) is left out of that
pool only; the author pool keeps it, since the author claim resolves it from
the stamp. The author pool takes a signed decision on its opinion's printed
argument date, while the claim resolves one only where the docket classified
it `argued-signed`; a per curiam enters both only where classified. Where
signed decisions go unclassified, the baseline's per-curiam share sits below
the resolved pool's.

- `majority-author`: the per curiam takes its pooled share of argued
  decisions, plus half a per curiam over one added decision, so a window that
  saw none still prices one above zero. Each Justice's share of the signed rest
  is their majority opinions over the decisions decided while seated, shrunk
  toward an even split by 20 pseudo-decisions so a newly seated Justice is not
  priced at 0, then scaled so the baseline sums to 1.
- `separate-writers`: each Justice's separate writings over the observed
  signed decisions they took part in, shrunk toward the bench-wide pooled rate
  by the same 20 pseudo-decisions. Observed means a filled bench row, and the
  record fills those only for Terms the opinion-record pass has read whole
  lineups for, so this pool can cover far fewer Terms than the author's and sit
  near the floor; a later bench back-fill re-bases every separate-writers row
  on re-grade. The pool is signed decisions, while the claim also resolves a
  dismissal or summary disposition whose roles were observed, so those are
  priced at the signed rate (an observed DIG is likely one that drew a dissent,
  so this direction under-prices).

Either is `None`, and its claim unscored, below 30 pooled decisions (argued
decisions for the author, observed ones for separate writing), and neither
conditions on the case. A late-Term author baseline would down-weight, never
zero, the Justices who have already written for the case's sitting, since a
sitting sometimes gives one Justice two opinions and a zero baseline against a
hit hands out an unearned point. It would read the tally frozen into the
prediction's context at cell time, which no context field carries yet: a tally
computed at resolution would carry the opinions issued after the cell ran,
which test 3 names as leakage. A row scores only where the committed pack's
section clears the floor and the outcome resolves the claim; a pack without the
section scores neither.

**Why the author resolves from its own stamp.** The claim's mask must not
depend on the answer. A per curiam never receives `writing_roles`, so an author
read off the roles would resolve every per curiam and only the signed decisions
whose lineup was read whole: the pool would over-represent per curiams, and a
forecast stating a per curiam everywhere would collect on them while losing
nothing on the masked signed decisions. So the opinions writer stamps
`Outcome.merits_author` from the author code the Court's opinions listing
prints on the decision's row, which it prints for every decision, signed or per
curiam, whether or not the lineup is read, so the stamp's coverage does not
depend on who wrote. The decision method, read from the docket, still has to
agree, and only an argued decision resolves, the population the baseline pools:
a stamped `per-curiam` resolves only under `argued-per-curiam`, a stamped
Justice only under `argued-signed`. A summary opinion is masked, as an argued
case whose argument entry the docket read missed already masks a signed one.
Whether the docket's method classification misses one kind of decision more
often than the other is not yet measured: a census of stamped outcomes masked
for an unclassified or disagreeing method, by stamped kind, is owed before any
`majority-author` figure is quoted, and it can be taken only once the opinions
writer has stamped the merits population. The author is the listing's own and is not
cross-checked against the Granted & Noted list, which compares only lineups the
syllabus was read for (signed decisions): holding the author back on that
comparison would mask signed decisions a per curiam could never be masked for.
`validate` holds a stamped Justice to the roster's spelling and to the bench
seated on the outcome's `resolved_at`.

**Reporting.** The rows sit in `ClaimScoreBlock.distributions`, beside the
binary claims and never added into `total`, `floor` or `lift`. A malformed
distribution block — a declared claim left out, one stated twice, a categorical
forecast not summing to 1, a label off the roster, a per-Justice forecast
leaving out a Justice sitting on the cell's snapshot date — yields no rows and
leaves the binary block as it is; `validate` reports it through
`claim_block_problems`. The rows ride the binary block, though: where that block
is void or absent the rows go with it, and `validate` reports a distribution
block stated without a `claims` block. The rows carry no floor or lift; the
floor is identically 0, as the binary claims' is.

### The trial sets

The trial stage ([trial-stage.md](trial-stage.md)) forecasts a district court's
ruling on a motion and its final disposition of the case. Its moments ask
different questions, so it declares a set per question rather than one set
carried by every moment, and each is reached through the trial stage's own
table of declared moments (`pipeline.moments.trial_spec_for`), never by an
event id's kind.

| Set | Moments | Binary claim | Distribution claims |
| --- | --- | --- | --- |
| `trial-motion-v1` | `trial-class`, `trial-summary-judgment`, `trial-preliminary-injunction` | `trial-ruling-granted` | `trial-ruling` |
| `trial-dismissal-v1` | `trial-dismissal` | `trial-ruling-granted` | `trial-ruling`, `trial-leave` |
| `trial-judgment-v1` | `trial-judgment` | `trial-judgment-for-plaintiff` | `trial-judgment` |

| Claim | Form | Resolves from |
| --- | --- | --- |
| `trial-ruling-granted` | Binary; restates the headline `probability` | `Outcome.trial_ruling`: 1 for granted or granted in part, 0 for denied, withdrawn or mooted |
| `trial-judgment-for-plaintiff` | Binary; restates the headline `probability` | `Outcome.trial_judgment`: 1 for plaintiff or mixed, 0 for defendant or no merits decision |
| `trial-ruling` | Categorical over the five rulings, summing to 1 | `Outcome.trial_ruling`, one label true |
| `trial-leave` | Categorical over leave to amend's four values, summing to 1 | `Outcome.trial_leave`; masked unless the motion to dismiss was granted in whole or in part |
| `trial-judgment` | Categorical over the four final dispositions, summing to 1 | `Outcome.trial_judgment`, one label true |

Each resolver reads the trial result and never `actual_granted`, so a trial
claim that met an outcome of another stage would mask instead of resolving on
a binary that means something else.

**Nothing here is scored under the rule.** The rule needs a baseline, and no
committed cut of prior district rulings exists to price one: the published
figures the stage cites are references from other years and courts, not a
rate strictly prior to the case and conditioned as the predictor is (test 3).
So each binary claim's baseline is `None` and its row carries the resolution
and no score, a set's `total`, `floor` and `lift` are `None`, and the
distribution claims are declared collected-only, as `order-writers` is. The
stage's own resolved events are what a baseline would be built from, and
building one is a new set version.

**The headline and the spread are one belief.** A set's binary claim is the
mass its ruling (or judgment) distribution puts on the granted (or plaintiff)
side, so the pair is redundant by construction (*No claim may be derived from
another*). That costs nothing while neither is scored, and it is held
coherent instead of left to drift: a distribution whose mass on that side
differs from the headline `probability` by more than rounding is malformed,
`validate` names it, and its rows are dropped. A later version that scores
either scores one of the two, never both: the distribution, the fine claim,
unless test 8 sends it back to the binary, since a withdrawn or mooted
ruling and an unstated leave may each sit near zero.

`trial-leave` is conditional on the ruling, as the summary-disposition route
is conditional on a grant: it is elicited on every motion to dismiss and
resolves only where a dismissal exists for leave to attach to.

### The mechanical↔semantic agreement, pre-registered

The semantic grader is validated against the mechanical record, not the other
way round: where a cell carries both a mechanical claim total and a semantic
grade, their association says whether the reader is measuring law or prose. So
that defining the number after grades exist cannot be a judgment call, its
definition is fixed now:

- **Estimator: Kendall tau-b** over per-cell pairs (mechanical claim total,
  semantic grade) — the same estimator the leaderboard's evaluator-agreement
  number already uses, chosen for the same reasons: it is rank-based, so
  neither scale's shape enters, and tau-b handles the ties a bounded grade
  produces.
- **Population: the intersection only.** A cell enters the pair set only where
  **both** numbers exist, and the intersection's `n` is printed beside the
  coefficient — a tau over 4 cells is a different fact from a tau over 400.
  Below an intersection of **10** cells the coefficient is suppressed and only
  the `n` is published. Cells excluded for *operational* absence — an
  evaluator cell that never ran or failed, as opposed to a record that
  discloses nothing — are counted and printed beside the intersection `n`,
  because differential cell failure on hard cases selects the pair set on
  difficulty, and a selected intersection must be visible.
- **The availability mask is a property of the record, never of the
  predictor.** A cell is excluded only where the *outcome record* does not
  disclose what a family needs (no opinion body for the semantic side, no
  disclosed level for a mechanical sub-claim) — never because a predictor
  declined or hedged. Availability selected on predictor behaviour would let
  the confident cells self-select the sample.
- **Never pooled across strata or process versions, never a rank key.** The
  pair set inherits every publishing rule a claim total already carries:
  per-stratum, per-process-version, advisory beside the board rather than
  inside it.

`metrics/claim-scores.json` (`fedcourts claim-scores`) publishes the
estimator under exactly these rules, with the evaluator's
`reasoning_quality` grade as the semantic side of each pair — the
judge-graded number the ledger already carries — pending the semantic claim
family itself, which awaits opinion coverage. That grade is formed under the
blinding bracket above, so the pair's semantic side carries no *named* anchor on
which predictor wrote the rationale; it carries the residuals the blinding
module names — the call-class profile and prose style — and
every other caveat `reasoning_quality` does. The reading contract for the
artifact is `metrics/README.md`, which is also where the rule against pooling
blinded with unblinded grades lives.

## The semantic family, alpha (`semantic-v1`)

Everything above this heading is pre-registration in the strict sense: settled
before there is data to fit it to, and changed only by a new declaration
version. **This section is not.** `semantic-v1` is an **alpha** methodology for
grading a predicted rationale against what the Court actually wrote, together
with the first claim set declared under it — laid out and wired now so that
iteration is fast when opinion text reaches coverage, provisional, unproven
against a single real opinion, and expected to change once one is seen.

**What "alpha" means here, and what it does not.** Both prompts ask
for it — a merits cell for the two propositions, a grader for the grades — so
the elicitation and the grading protocol are **inside the frozen process
digest**: the digest is the prompt bytes plus the resolved actor config, and
both prompts carry this section's contract in theirs. The label is not a claim
about whether anything asks. It is a claim about whether the design has been
tested against the thing it grades, and it has not: the staging step delivers
the Court's own opinion where the per-opinion record stores it, both declared
claims require a majority opinion, and no census of grades formed against one
has cleared its floor, so the methodology is unproven against real opinions.

**The set id and the process label answer different questions, and turning the
elicitation on is the second one's business.** A *set* version names what was
asked; the *process* version names who asked it and how. Eliciting a declared
set changes nothing about which claims it carries, so it takes a coordinated
re-bless of the process label and its reviews (`docs/process-version.md`; the
freeze record in [freeze-record.md](freeze-record.md) names it among the changes
riding that promotion) and **not** a new set id — which would fragment a census
across two identical declarations and spend the version vocabulary on a change
that is not one.

Three facts keep the label honest rather than a loophole.

- **No published number depends on it.** Every unit masks, so the census is
  empty and conditionally withheld; nothing in the leaderboard, the ops
  report, or any committed metrics artifact reads a semantic grade. But note
  exactly what that rests on — the **absence of opinion text**, not the absence
  of an elicitation. Cells produce blocks now, so the day coverage lands they
  produce grades under this methodology with no further edit. That is the
  standing obligation the label carries: the first real grades will arrive under
  a design nobody has validated, and the inter-grader agreement number beside
  them is what says whether it held.
- **It takes nothing back.** Nothing here relaxes, restates, or reinterprets
  the mechanical family's contract — not the scoring rule, not the mandatory
  set, not the floor, not the availability mask, not the publishing rules a
  claim total travels under. Where anything in this section appears to conflict
  with a rule above it, the rule above governs and this one is wrong.
- **Supersession is the plan, not the exception.** The set that has actually
  met opinion text arrives as a new version with its own review; `semantic-v1`
  is never edited into it, and a claim added, dropped, or re-axed is a version
  bump. That bump now moves both prompts and therefore the process digest, so a
  semantic supersession is a coordinated re-bless rather than a free edit. The
  cost is real and it is the price of eliciting at all: the family bought the
  ability to accumulate blocks before opinion text exists, and paid for it in
  how expensive its next revision is.

### What a semantic claim is, and how it differs

A mechanical claim resolves in code, with no reader and no latitude. A semantic
claim resolves by a **reader** matching a predicted proposition against what
the Court wrote. Of the three conditions in *What a claim is*, one binds
differently and two do not hold at all:

1. **Resolves true or false from a fixed source.** A semantic claim does not
   resolve to a bit at all; it earns an ordinal **grade**. And its source is
   fixed only once an opinion body is ingested and content-addressed — which is
   the family's binding blocker, not a detail.
2. **Carries the predictor's probability.** It does not. `SemanticClaim`
   carries a proposition and no number, deliberately; see the next subsection.
3. **Has a harness-computed baseline.** It has none, and the family does not
   pretend otherwise.

So the unit is a **declared proposition, graded** — not a declared probability,
scored. `Prediction.semantic_claims` carries the propositions and
`Evaluation.semantic_grades` one grader's grades of them, on merits cells and
nowhere else; both are null on every artifact written before the prompts asked
for them, and on every stage that declares no semantic set.

One difference is worth stating on its own, because it inverts a rule the
mechanical family relies on. `Evaluation.claim_scores` is the **harness's**
word — an evaluator-authored block does not survive the stamp. A semantic grade
cannot be: needing a reader is the definition of the family. That is exactly
why inter-grader agreement below is mandatory rather than diagnostic.

### Why a semantic grade is not run through the scoring rule

This is the load-bearing decision of the family, and it is a refusal.

`claim_score = (b − y)² − (p − y)²` needs a harness-computed `b` drawn from
strictly-prior history, and the whole of the rule's defence rests on where `b`
comes from. A proposition like *the majority rests on textualist grounds* has
no such frequency. Every route to manufacturing one fails, and fails in a way
this document has already recorded:

- **Ask the predictor.** The rule's own text forbids it — a predictor supplying
  its baseline maximizes trivially by declaring one far from the outcome.
- **Ask the grader.** The same defect wearing a robe. The grader is a reader
  with latitude, so the number would be the reader's rather than the record's,
  and the score would inherit every bias the agreement number exists to detect.
- **Count how often past majorities rested on that ground.** There is no such
  tally, and building one means a doctrinal coding of every prior opinion —
  a harder problem than the one being scored, and one whose coding is itself a
  reader's judgment. It would also be conditioned on nothing the predictor was
  shown, which is test 3.
- **Assert an uninformative `b = 0.5`.** Asserting a baseline is not computing
  one. The free-score expectation `(π − b)²` would then be an artifact of the
  assertion, and the floor would price none of it — exactly the failure *The
  floor priced none of it* records.

So the family does not score. A semantic grade is **never** run through `claim_score`,
never enters a `total`, `floor`, or `lift`, is never summed or pooled with a
mechanical claim total, and is never a rank key. Grades are reported
descriptively, with inter-grader agreement beside them.

Whether **any** baseline is ever derivable is left open as an **empirical
question for when text exists**. A doctrinal-ground tally over ingested
opinions might support a properly-conditioned prior; it might not. Nobody here
has read a single opinion from this corpus, so settling it now — in either
direction — would be settling it from no evidence.

### The grade vocabulary

Four values, three of them ordinal (`SemanticSupport`):

| Grade | Meaning |
| --- | --- |
| `supported` | The opinion states the predicted proposition or plainly entails it |
| `partially-supported` | Right direction, wrong scope or wrong reason; or one conjunct of a compound proposition holds and another does not |
| `unsupported` | The opinion addresses the claim's axis and the proposition is not borne out — including where the opinion says the opposite |
| `not-addressed` | **The availability mask.** The record does not put the claim in question |

Small on purpose. The grade is a reader's, so every level the vocabulary adds
is a level graders can disagree on, and agreement is the number this family is
judged by. Contradiction therefore folds into `unsupported` rather than taking
a fourth ordinal level: separating *the opinion does not bear this out* from
*the opinion says the opposite* costs agreement to buy a distinction nothing
scores. A later version that finds graders agree easily may split it.

**`not-addressed` is an availability mask and a property of the record, never
of the predictor** — the same *treatment* the mechanical family gives a vacuous
claim, though not the same provenance: a mechanical mask is harness-computed
with no latitude, and this one is a reader's call, which is why a split on it
has to be counted separately at all. It bites three ways, all of them facts
about the record, and `SemanticGrade.mask_ground` is where a grade records
which: no opinion body of the required kind exists (`no-judgment` — no
concurrence was filed), none is ingested (`not-ingested`), or the opinion is
silent on the claim's axis (`silent-on-axis`). The
third is a fact about the record only because the claim's **axis is fixed by
the declaration** rather than by the predictor's free-text proposition — that
is the load-bearing reason nothing a predictor writes can move a claim into the
mask, and the declaration carries it: every declared claim states an `axis` and
a `requires` (*The declared set*), so the first and third modes are stated by
the declaration rather than left to convention. The check itself is the
grader's — nothing in the harness reads either string, and `graded_units`
matches a row by its claim id alone. It has **no position
on the ordinal scale**: counted apart, never
averaged with the ordinal levels, never inside a share's denominator, and never
inside the agreement coefficient. A masked claim never reads as one the
predictor got wrong.

### The claim vocabulary, and the tests applied

*Semantic claims* above names three candidates. This section refines them and
adds the ones the tests reject, because a vocabulary is defined as much by what
it excludes. Two survive and are declared as `semantic-v1` (*The declared set*,
below); the rest are deferred or rejected, each with its reason, so that a later
version readmitting one has to answer the reason rather than rediscover it.

First, how the pre-registered eight apply to a claim with no baseline. They
leave a gap the family has to fill itself, named at the end of this list.

Tests **1 and 2** — is it determined by what the predictor was shown, is it a
change or a level — apply directly and unchanged.

Test **6** applies directly too, but as a **protocol constraint** rather than a
filter: it rejects no candidate below and instead fixes how any of them must be
graded (against the opinion text, never against a pipeline-produced summary of
it — a grade computed from the same machinery the prediction passed through
agrees with itself by construction).

Test **3 splits.** Its "is the baseline conditioned on what the predictor sees"
half needs a baseline and is dormant. Its "is it conditioned on the *outcome*"
half — leakage wearing a baseline's clothes — applies with full force to the
**graded population** instead of to a baseline, and it is what rejects both
compound candidates below.

Tests **4, 5, and 7** are wholly *baseline* tests: the floor, censoring, and
weighting. **A semantic claim cannot satisfy them at all, because the family
computes no baseline** — there is nothing for them to be about. That is not three failing
grades so much as the reason grades stay descriptive: they go live the day a
baseline is proposed, and a proposed baseline that has not passed all of them
(and test 3's dormant half) is not a baseline.

Test **8** bites now. It asks whether a claim's realized base rate sits far
enough from 0 or 1 to be worth making — a question about the world, measurable
without adopting any baseline — and it rejects a candidate below.

And the family needs **one test the eight do not supply**, because they were
written for claims resolved in code. Call it the **gradeability** test: *does
this claim's shape degrade inter-grader agreement for reasons unrelated to the
prediction?* Agreement is the family's only check on grader latitude, so a
claim that injects noise into it does not merely score badly — it damages the
instrument every other claim is read through. It rejects the last candidate
below, and it is the one test specific to reader-resolved claims.

**It is alpha, and it is not appended to the eight.** The eight above are
pre-registered; gradeability is part of `semantic-v1` and carries that
section's status, not this one's. There is no "test 9" to cite as
pre-registered, and there will not be one until a version that has met opinion
text proposes it as such.

| Candidate | Verdict |
| --- | --- |
| The doctrinal ground of the majority, **fine-grained** | **Declared** as `majority-ground` |
| The breadth of the majority's stated ground | **Declared** as `ground-breadth` — a separate claim, never a conjunct of the one above |
| The doctrinal ground of the majority, **coarse** | Fails test 2 — a level the question presented already discloses |
| The form the question presented is taken in | **Deferred** to a `semantic-v2` candidate — resolves against the grant order, not an opinion body |
| Whether a separate writing is filed | **Deferred** to the mechanical family — a countable docket fact, the day a field records it |
| What a concurrence splits off | **Rejected** — compound, and its graded population conditioned on the outcome (test 3) |
| The argument a dissent rests on | **Rejected** — the same, for the same reason |
| The specific authority the majority relies on | Fails test 8 — a base rate within rounding of zero |
| The argument the Court declines to reach | **Excluded** — fails gradeability: an unbounded-search negative |

**The majority's doctrinal ground, fine-grained — declared as
`majority-ground`.** Which of two
rival readings of the provision carries the holding; which precedent is
extended, confined, or overruled; whether the holding turns on the canon the
petitioner pressed or the one the respondent did. Test 1: no snapshot field
discloses the Court's reasoning, so a forward cell is genuinely forecasting.

That pass is **conditional on when the cell runs**, and only half of "when" is
pinned. The provisioned half is: each merits moment opens at its own trigger —
the grant moment at the cert grant, the briefed moment at the second side's
merits brief, the post-argument moment at the argument day of the transcript the
Court posted — and `provision-snapshot` places the cell at the day after it, so
however late in the Term the cell runs, the proceedings, the documents, and the
date-keyed top-level fields it is handed are the ones that trigger left
(`context.cutoff` records the instant; see [cli.md](cli.md)). An argument date
therefore no longer reaches a grant-moment cell whose argument entry was cut.
One residual survives and rides `truncated` cells only: the undated counsel and
amici blocks, which accrue as a case proceeds, are as at the pull the docket was
reconstructed from — a `dated` cell has none of it.

The **retrieval** half is not pinned at all, because a forward cell may retrieve
without restriction: a cell running after oral argument can still reach a
transcript in which the doctrinal ground is frequently telegraphed. So the claim's forecastability still decays across the Term,
through what the cell fetches rather than through what it is given. It does not
fail test 1, which keys on the snapshot; it is a **caveat the declared claim
carries**: a summary publishing `majority-ground` owes the prediction's date
relative to argument beside every grade, and that is unbuilt — no artifact in
this project records an argument date, so the caveat travels as prose and not as
a column. Read a `majority-ground` census as an upper bound on forecasting skill
until it does.

Test 6 is the protocol constraint, not a filter: the grade must be formed
against the **opinion text itself**, never against a harness-produced summary
of it, because grading a prediction against a summary this pipeline generated
is a quantity measured against its own input.

The replay caveat is sharper here than for a mechanical claim. A replay cell's
opinion is public, so *every* semantic claim is retrievable rather than
forecastable — and where a mechanical claim's contamination is bounded by the
increment over a baseline, a grade has no baseline to subtract, so the whole of
it is retrievable. Replay semantic grades are iteration instruments only and
never claimable; *Replay cells cannot produce a claimable total* applies in
full.

**The same ground, coarsely — fails test 2.** The question presented already
discloses whether the case is statutory or constitutional and names the
provision at issue. "The Court will interpret the statute's text" is a level
the snapshot hands the predictor, not a forecast, and a grader matching it
against the opinion would find it trivially borne out. This is what forces the
fineness above: the discriminating content is which reading, which precedent,
which canon — never which branch of law.

**The breadth of that ground — declared as `ground-breadth`, and separately.**
Whether the majority decides narrowly, on the facts or the party before it, or
announces a categorical rule reaching past them. It is a different axis from
`majority-ground`, not a finer grain of it: a predictor can name the right
doctrinal basis and be wrong about how far the Court takes it, and the reverse
happens just as often. Test 2 passes for the same reason the fine-grained
ground does — the question presented fixes what is asked, never how widely it is
answered.

They are **two claims and not one conjunct** because bundling them reintroduces
exactly the compound failure that rejects the two candidates below. "The
majority will confine *[precedent]* on narrow, fact-bound grounds" is two
propositions wearing one grade: right ground and wrong breadth collapses onto
`partially-supported` with no record of which half held, the census loses the
ability to say which axis a predictor is good at, and graders divide on how to
weigh a half — noise straight into the one figure that checks their latitude.
Split, each grade means one thing, and a reader who wants the joint claim can
read the two censuses together.

**The form the question presented is taken in — deferred to a `semantic-v2`
candidate.** Whether the Court takes the QP as presented, rewrites it, limits
it to one of several questions, or adds one of its own. It is a genuine
forecast that the snapshot does not disclose, and it survives the compound and
gradeability tests — but it does not belong in this set, for two reasons that
are structural rather than doubts about the claim. It resolves against **the
grant order and the QP text**, not against an opinion body, so it does not fit
the framing every claim here shares: `requires` names an opinion class, and a
claim graded off an order needs that framing widened before it can be declared
at all. And its natural moment is the **cert** stage, where it would sit on
petition events that mostly deny, since a QP is never taken in a denied case.
Over the paid modern-cert census that is roughly 96% masked (plenary grants
only as the numerator — a GVR takes no question presented); over the
salience-selected slice cells are actually minted on, whose per-Term grant rates
run far higher (`docs/salience.md`), it is smaller but still the majority. Either
denominator gives a census dominated by the mask rather than by grades. A version
that widens the framing and pins the claim to the
granted slice can declare it; `semantic-v1` does not.

**Whether a separate writing is filed — deferred to the mechanical family.**
Existence is a mechanical fact, not a semantic one: a filing is a docket event,
and the day a field records it the claim belongs in the mechanical family,
where it gets a real baseline and a proper score. Grading it as prose would
score a countable fact by a reader's impression. No field records it today,
which is why it is deferred rather than declared anywhere — but it is not a
semantic claim waiting for a semantic version, and `semantic-v1` does not hold
a place for it.

**A concurrence's split, and a dissent's ground — rejected in their compound
form.** Each bundles the *existence* claim just deferred (a concurrence is
filed) with a *content* claim (what it splits off on). Two problems, and the
second is the serious one.

The compound claim *entails* the existence claim, which *No claim may be derived
from another* forbids — so even once a field records the filing, the bundled
form is not admissible.

The content half is conditional on the existence half, and the conditioning is
on the **outcome** — test 3's live half, applied to the graded population
rather than to a baseline. Graded as one claim, the content is assessed only where the
document actually appeared — so a predictor that forecasts a concurrence
everywhere is graded only on the cases where it was right, and its misses
vanish into the mask. The mask discipline is not what fails here: "no
concurrence was filed" genuinely *is* a property of the record, which is what
makes this hard to see. The mask is honest about the record and silent about
the miss, and silence about the miss is the whole problem. The fix is to split
the claim — existence as a mechanical claim once a field exists, content graded
over the cases where the document exists, with the conditioning stated and the
conditional population's `n` published beside every grade. Whether the
conditional grade then carries a claim at all is one of the things a later
version has to settle with text in hand; neither half is in `semantic-v1`.

**The specific authority the majority relies on — fails test 8.** "The majority
will rely on *[named case]*." The rate at which any one named case is relied on
is within rounding of zero, which is what test 8 exists to catch. In the
family's own terms — no score, so no Bernoulli-collapsing total to point at —
the failure shows up as a **census that is almost entirely `unsupported` with
no power to discriminate between predictors**, and an agreement coefficient
driven undefined by ties, since graders agreeing that nearly everything is
unsupported produces no variation to correlate. Test 8's own remedy applies:
aggregate upward. "The holding rests on the *[named line of cases]*" may pass
where the per-case form cannot.

**The argument the Court declines to reach — excluded, on
gradeability.** A negative claim about a long text. Establishing absence means
searching the whole opinion, and absence-of-evidence in a fifty-page opinion is
a search problem rather than a reading one; two graders will disagree at a rate
driven by how hard each looked. That noise lands directly in the agreement
number, where it is indistinguishable from genuine grader latitude — so a claim
of this shape does not merely score badly, it degrades the instrument every
other claim is read through. A later version could readmit it only under a
bounded search: a named section, or a specific argument as briefed, so that
absence is checkable rather than merely unfound.

### The declared set (`semantic-v1`)

Two claims, on the **merits** moments — every declared one, since they all
forecast the same judgment and a later forecast answers the same claims off a
larger information set. No other event declares a semantic set: these are claims
about a merits opinion, and only a merits moment forecasts one.

| Claim | Axis | Requires |
| --- | --- | --- |
| `majority-ground` | The doctrinal basis the majority gives for the judgment: which of the rival readings of the provision carries the holding, which precedent is extended, confined, or overruled, and which canon the holding turns on | A majority opinion |
| `ground-breadth` | The breadth of the majority's stated ground: narrow to the facts or the party before the Court, against a categorical rule reaching beyond them | A majority opinion |

A declared claim carries an **axis** and a **requires**, and neither is
decoration. The axis is the proposition-space the claim occupies, and it is what
makes the third mask mode — "the opinion is silent on the claim's axis" — a fact
about the record rather than about whatever proposition a predictor happened to
write: fix the axis in the declaration and nothing a predictor writes can move
its own claim into the mask. `requires` names the document class the claim needs
to be gradeable at all, which is the mask's first mode. Both `semantic-v1`
claims require a majority opinion, so both are masked on every case that has not
reached judgment, and — until opinion coverage lands — on every case that has.

Everything downstream keys on the claim **id** alone: a grade's row, a graded
unit, the census. The axis constrains what a declaration *means* and what a
grader may mask, never what a grade is matched by, so it enters no join.

The set is **mandatory** in the same sense the mechanical sets are, and enforced
on both sides. `graded_units` reads the declaration first, refuses a block
stamped with another declaration rather than relabelling it, drops a block that
skips a declared claim, and ignores rows outside the set — silently, which is
right for a consumer and wrong for a record, so `validate` says the same refusals
out loud (`evaluation_semantic_grades_gradeable`) while the cell can still be
fixed. The predictor side has no consumer to refuse it at all, so `validate` is
the whole of its enforcement: `prediction_semantic_claims_conform` fails a block
that states a claim twice, skips a declared one, or names an id the declaration
does not carry.

### The grading protocol

- **Blind by construction.** The blinding requirement above is a
  **precondition** on this family, inherited unchanged: no grade is published
  from a pass that could see whose prediction it was grading, because a grader
  who knows anchors, and the agreement number would then partly measure the
  anchor. The harness delivers it through the blinding bracket, with the
  residuals its module names; a semantic grade inherits those residuals as
  published caveats, not as license. One of those residuals is narrowed
  structurally rather than by instruction: the committed `predictions/` and
  `evaluations/` trees, which name every predictor beside the aliased staging
  area, are moved out of the cell's working tree for the duration of the
  agent's run and restored before the harness's own steps read them — so the
  on-disk routes to a name are git history and the runner-local directory the
  trees were moved to, both reachable only on purpose, rather than a directory
  listing nobody had to intend. What that route leaves behind is
  what the module's residual list already says it does: a tool call in a
  best-effort capture, reviewable by a maintainer and checked by nothing
  automatically.
- **One grade per declared claim, and every declared claim graded.** The set is
  mandatory exactly as the mechanical set is, for the same reason: a grader who
  may skip claims selects the graded population. A grader that finds the record
  settles nothing writes `not-addressed`; it does not skip the row.
- **The mask is the record's, three ways.** No opinion body of the required
  kind exists (`no-judgment`); none is ingested (`not-ingested`); the opinion is
  silent on the claim's axis (`silent-on-axis`). Never "the prediction was
  vague" — a vague proposition is graded, and graded poorly. Those three names
  are `SemanticGrade.mask_ground`'s vocabulary, the field the census splits on
  and the grading prompt asks a grader to name on every masked row; the
  vocabulary is closed, and `validate` fails a cell that writes anything else.
- **A grader must not reward paraphrase of the prediction back at itself.** The
  failure mode is a predicted proposition that restates the question presented,
  the syllabus, or the standard of review, and is therefore "matched" in the
  opinion trivially. A grade is earned by a proposition's **discriminating**
  content — what it asserted that a competent reader of the pre-decision record
  could have asserted otherwise. A proposition whose content is entailed by the
  question presented is not `supported` however cleanly it matches, because it
  was never at issue. The grade's `basis` field is the enforcement surface: it
  records what *in the opinion* the grade rests on, so a basis that restates
  the prediction rather than quoting the Court is visible on review.
- **Grade against the text, never against a summary of it.** Test 6 again: a
  pipeline-generated summary of the opinion is derived from the same machinery
  the prediction passed through, and a grade computed against it agrees with
  itself by construction.

### The agreement requirement

Because a semantic grade is the grader's word by construction, inter-grader
agreement is not a diagnostic here — it is the family's **only** check on
grader latitude, and it is what makes a grade a measurement rather than one
reader's opinion. Three evaluators grade each cell, so it is measurable.

- **Estimator: Kendall tau-b, leave-one-out**, per grader, over the
  `(case, event, predictor, claim)` units that grader shares with at least one
  peer — the same estimator and the same leave-one-out shape as
  `Leaderboard.evaluator_agreement`, reusing its `kendall_tau_b` rather than
  duplicating it, over a different population and **never the same figure** (a
  grader can track the panel on case stakes and not on grades). Rank-based, so
  the spacing of the ordinal scale drops out of the grader's *own* ordering;
  tau-b is what handles the heavy ties a four-value vocabulary produces.
  Leave-one-out because a panel mean containing the grader correlates it partly
  with itself — on a three-judge panel, by a third. Equal spacing between the
  three levels does survive as an assumption of the **peer mean**, which
  averages 0/1/2: peers `{unsupported, supported}` and peers
  `{partial, partial}` both read 1.0 and tie. A four-value vocabulary keeps
  that mild, and it is the same construction the leaderboard's number already
  uses, but it is an assumption and not a property.
- **Never published alone, and a null coefficient is never a pass.** No count
  or share is published without the agreement figure for the same cell set
  beside it, and a null figure is not one. The coefficient is null three ways —
  withheld below the threshold, no comparison to make, and **undefined for want
  of variation** — and all three bar publication.
  The third is the one worth spelling out, because it is easy to misread as
  unanimity. Tau-b is undefined when one axis is **constant across units**, not
  when the graders agree: a panel that agrees on grades that *differ* from unit
  to unit reads +1. A constant axis means either a record so uniform that every
  unit graded alike, or a **uniformly generous grader** whose own axis never
  moves — and the coefficient cannot tell those apart. The second is precisely
  the pathology this number exists to catch, so reading an undefined
  coefficient as agreement would disarm the family's only check at the one
  moment it is firing. The record separates *withheld* from *undefined*, which
  are different things to fix — a thin sample against a degenerate one — but
  neither is a licence to publish.
- **Pooled across claims, deliberately — and the pooling count travels with
  it.** The coefficient is one number per grader over every claim's units,
  because per-claim unit counts are far too thin to correlate separately. The
  cost is a Simpson-shaped reversal, and it is the *expected* shape once a set
  mixes claims of differing difficulty: a stable between-claim contrast — this
  claim type is easy, that one is hard — can carry a tau-b near +1 while
  within-claim agreement is exactly zero. A caveat in prose does not bound
  that, so the **number of claims pooled** publishes beside the coefficient,
  the way `pair_events` publishes beside `pairs`. At one claim the contrast is unavailable and cannot be
  doing the work; the higher it runs, the more of the coefficient it could be.
  Splitting the coefficient per claim is a job for a version with the per-claim
  sample to spend on it.
- **A property of the panel, not of one judge.** With three graders a single
  dissenter sits inside both peers' comparison and can turn all three negative,
  so a low figure locates a disagreement rather than assigning blame.
- **Suppressed below 10 units**, with the unit count still published. The
  threshold matches the mechanical judge validation's numerically but **not in
  its unit**: that one counts cells, this one counts `(cell, claim)` pairs, and
  a five-claim set reaches 10 units on two cells. The units of one cell share a
  prediction, an opinion, and one reading pass, so they are strongly correlated
  and the effective sample is nearer the cell count. The distinct-cell count is
  therefore published beside the unit count, and it is the one to read. The
  **pooled `overall` census** inherits the same hazard from the same arithmetic
  — it reaches the minimum on units accumulated across claims — so it publishes
  its own cell count too. A per-claim census does not need one: for a fixed
  claim, one cell contributes exactly one unit.
- **A split on the mask is excluded from the coefficient and counted.** Where
  some graders read `not-addressed` and others graded on the ordinal scale, the
  unit enters neither the ordinal census nor the coefficient — it is counted on
  its own row. Those graders disagree about what the *record* discloses, which
  measures the record's adequacy rather than the predictor or the panel, and
  burying it in the coefficient would let an inadequate record read as an
  unreliable panel. But the exclusion has a price that must be stated with the
  number rather than discovered later: the units removed are the ones graders
  disagreed on *most sharply*, so the published coefficient is agreement
  **conditional on the panel unanimously agreeing the record spoke**. Read it
  against the mask-dispute count, not merely beside it — and note the exclusion
  needs unanimity on both sides, so a single mask-prone grader removes units
  from every peer's comparison.

One convention the roll-up needs and the alpha fixes provisionally: a unit graded by
several graders is counted **once**, at the panel's **lower median ordinal**, or
the census would weight a unit by its grader count — the distortion the
mechanical surface removes by deduplicating blocks to one per event. The lower
median, not the floor of the median, so the result stays on the vocabulary
(`[0, 0, 2, 2]` gives `unsupported`, never a level between two) and an even
split lands on the less supported side, so multiplicity can never manufacture
credit. Unlike the mechanical deduplication this genuinely discards information
— those copies are byte-identical, graders are not — which is admissible only
because what it discards is republished as the agreement figure. A summary
convention of the alpha.

### What this does not change

The pre-registered mechanical↔semantic agreement above pairs each cell's
mechanical claim total with the evaluator's `reasoning_quality` grade, and
`semantic-v1` **does not touch that pairing**. Whether the pair's semantic side
should become a semantic-family grade is a question for a later version to
settle explicitly, with its own review: swapping it in place would silently
redefine a pre-registered number, and a coefficient computed over two different
semantic sides is not one series.

### What remains unbuilt

The declaration, the prompts that ask for it, and the staging step that puts the
Court's own words on the grader's disk are all built — every mechanical part a
grade needs. In dependency order, most binding first, what is still owed:

1. **A decided merits case.** A grade lives in an evaluation, and the evaluate
   backlog mints a cell only for a resolved event, so a merits cell carries no
   grade until its judgment resolves — 225 committed merits predictions, on 73 of
   the 93 committed merits events, none of them on a resolved event. Nothing is owed
   here but the Court's own calendar; it is listed because it binds ahead of
   everything below it.
2. **Opinion coverage.** The slot takes the Court's own opinion from the
   per-opinion record, which reads every document of the Court's opinions
   listing: on the corpus blob `corpus-info` reports as latest pull
   2026-12-24, latest snapshot 2026-07-13, the record stores the Court's
   opinion for 451 of the 637 Supreme Court rows carrying `merits_decided`,
   and for 451 of the 613 dated on or after 2018-10-01, where its Terms
   begin. The second source is the body enrichment links to a
   row, which 33 of the 637 carry on the same blob (`fedcourts
   enrich-opinions`, `docs/data-pipeline.md`); its yield is low because a walk
   converges only the grants whose opinion cluster it resolves, and it refuses
   a docket that links more than one. So a decided case masks on
   `not-ingested` only where the Court's document is not yet read, or where
   the decision has no opinion of the Court (a plurality) and no linked body.
   For a newly decided case the timing is closed structurally rather than by
   dispatch: the record's daily read stores the opinion, the live window
   fetches a linked body in a scoped enrichment step, and the evaluate lane
   holds a decided merits event for up to 14 days until a body lands
   ([pipeline.md](pipeline.md#the-evaluate-queue-is-level-triggered-too)), so a
   `not-ingested` mask on a newly decided case means no body reached the
   corpus within the window, not that the grading outran it. Where a body
   lands after such a grading, each judge grades the event once more and the
   second grading supersedes the first.
3. **Any baseline.** Left open as an empirical question above.
4. **An argument date.** `majority-ground`'s forecastability decays across the
   Term and no artifact records the vantage, so the caveat above travels as
   prose rather than as a column beside the grade.
5. **A validated grading design.** The protocol is built and live, and it has
   never graded a decided merits case, because none has reached a cell yet.
   Everything below — the axis discipline, the mask's grounds, the
   paraphrase test, the agreement estimator — is a design argued from what the
   family is for, not one checked against grades anyone has read. The first
   real grades under it arrive no earlier than the first OT2026 opinions, and
   the freeze-record entry registering the design says so, so a reader meeting
   the first census knows it is the design's debut rather than its
   confirmation.

The **text** and the **ground** are both wired. `fedcourts provision-opinion`
stages a decided case's majority opinion at `record/opinion/` — the body plus a
manifest carrying its digest, its length, and the citation the corpus row holds
— on a `run-evaluate` step that runs unconditionally, writing nothing where the
corpus holds no body so the slot's absence is what tells a grader to mask. The
body is the Court's own opinion of the Court or per curiam, as the per-opinion
record stores it from the Court's document, and only where the record stores
none the body the enrichment pass linked to the row; the manifest says which.
So a semantic grade rests on the text the Court published, whatever the docket
links upstream. It is
an **evaluate**-lane command by construction rather than by wiring: the body
postdates every predict moment by construction, so it is deliberately not a
filed document (`record/documents/` is cut by date, and an opinion has no docket
date to be cut at) and deliberately not a mode of the provisioner the predict
lane runs — a predict cell would have to invoke a command it never invokes. The
mask's ground is a counted field, `SemanticGrade.mask_ground`, on the closed
vocabulary `no-judgment` / `not-ingested` / `silent-on-axis`, and
`SemanticClaimSummary.not_addressed_by_ground` splits the census on it — with an
`unstated` bucket, since the field is optional and a block that names no ground
still belongs in the mask total. A panel naming different grounds is settled by
a fixed precedence putting the two availability grounds before the substantive
one, so the census can under-state what an opinion said and never over-state it.

Both halves are governed by the discipline in
[process-version.md](process-version.md): staging a file the evaluate cell does
not otherwise receive changes the evaluator's information set under an unchanged
digest, so such a change ships **with** the prompt edit that describes it (the
prompt bytes are hashed, so the boundary becomes visible in the data) and with a
freeze-record entry. A workflow step shipped on its own would be the one shape
that rule exists to rule out.

The prompts are built: the predict prompt asks a merits cell for one
proposition per declared claim on its declared axis, and the evaluate prompt
carries the grading protocol above — the axis discipline, the staged slot as the
graded text, the mask's grounds and the requirement to name which one applied in
`mask_ground` as well as in `basis`, and the five refusals. So is the
**mandatory-set discipline on both sides**, the discipline the mechanical family
keeps and the one place this family's enforcement had to be built rather than
inherited, since nothing consumes a predictor's block at all:
`graded_units` refuses a non-conforming grader block whole, and
`validate` holds a committed block on either side to its declaration
(`prediction_semantic_claims_conform`, `evaluation_semantic_grades_gradeable`),
so a skipped, duplicated, invented, or misversioned claim fails the cell instead
of vanishing into a census nobody can audit. That closes the hole differential
coverage across predictors would otherwise open — a pooled census reweighted
with no visible change in any denominator.

What *is* built is the whole path a grade would travel: the schema blocks, the
declaration with its axes and its lookup treating it as authoritative over any
grader's block, the descriptive roll-up with its agreement number, unit tested
against synthetic graded fixtures, and the published surface —
`fedcourts semantic-summary`, which segments by stratum, process scope, and
vantage (each stage's first declared moment, so a grant-moment forecast never
averages with a briefed-moment one), collapses re-runs to one grade per grader
per cell, and writes an artifact only where the census clears the floor *and*
some grader carries an agreement coefficient, printing the withheld state and
writing nothing below either (which is what it does today). And the
blind-grading bracket itself
(`fedcourtsai.blinding`, wired around every evaluate cell), whose alias staging
and engine-neutral tool classes remove identity from the staged bytes — with the
residuals its module docstring names, the call-class profile among them. So what
separates a declared set from a produced grade is a decided merits case — its
resolution to mint the grading cell, and its opinion text for the grader to read
— not a shape, and not an elicitation.

## Grading the forecast document, design (`predicted_reasoning_quality`)

The register above routes every content class the predict prompt elicits to a
structured claim or to context-only, and routes `predicted_reasoning.md` itself
to this grade. Without it, the document would go ungraded, a position that
says less than it seems to: prose is not resolvable
**deterministically**, but the project already resolves non-deterministic objects
by a reader under discipline (`reasoning_quality`, the `semantic-v1` grades, the
QP-topic labeler). And the structured blocks score only what was declared in
advance, so the most informative part of a forecast — the specific, checkable
things a predictor volunteered beyond the declared sets — earns nothing and
costs nothing. A grade of the document is what makes that content count.

**This section is a registered process, collected and rolled up on its own
board.**
The schema carries the grade (`Evaluation.predicted_reasoning_quality`, with
the central-claims list in `predicted_reasoning_review`), the registered
evaluate prompt's *Grading the forecast document* section asks every judge for
it on every stage, and `validate` takes a committed one from a judge whose
digest is blessed at the registering label or later, refusing it under an
earlier or unstamped one
(`predicted_reasoning_grade_only_under_a_prompt_that_asks`). The
`forecast-document-grades` board (*The board* below) rolls the grade up, with the
agreement figures *The pilot* fixes to travel beside it. The design was settled before a
single grade existed, for the same reason the rest of this document is: a
rubric chosen after reading the grades is a rubric fitted to them.

### What is graded, and by whom

- **The document, and only the document.** `predicted_reasoning_quality` grades
  `predicted_reasoning.md` — the predictor's forecast of what the Court will do
  and say. It is not a grade of the prediction as a whole: the probability, the
  `claims` block, the votes and the `semantic_claims` keep their own scores, and
  the grade is never folded into any of them. It is the sibling of
  `reasoning_quality`, which grades `reasoning.md`, and the two are never mixed
  in either direction, for the reason the evaluate prompt already gives:
  a number that means two things is comparable across cells as neither.
- **Every stage.** Cert, interim and merits cells are all graded. The merits
  documents carry the richest content, but a document grade that exists only
  where opinions do would leave the cert and interim record with no measure of
  the prose at all, and those stages hold almost every resolved cell today.
- **Every evaluator grades every predictor.** The grade rides the evaluate
  cell's existing evaluator × predictor fan-out, under the same blinding
  bracket, beside `reasoning_quality`. No single engine extracts claims for the
  others: a pipeline in which one model decides what the propositions are and
  the panel only resolves them would make that one model's reading the object
  every grade measures.
- **Holistic, on the thrust.** The grader reads the whole document and judges
  how well its forecast held up. It chooses for itself which claims are central
  — the disposition and route, the ground, the procedural path, whatever the
  document leads with — and it grades the thrust, not the margins. A minor
  detail wrong in an otherwise borne-out forecast costs little; a confident
  central call that failed costs most of the grade. The vote and who writes
  are never what decides the grade, even where the document leads with them:
  the grader treats the line-up as a secondary claim, so a document right on
  the disposition and the ground and wrong on the line-up sits between 0.5
  and 0.75, except where the line-up is part of what the decision holds (a
  partial join that changes the holding), which the grader weighs by
  judgment. The disposition and the ground are what a forecast of the Court's
  reasoning is for, and on the merits moments the vote is scored on its own,
  where a grade that turned on it would count the same miss twice.

### The scale and the rubric

The grade is a number in `[0, 1]`, the scale `reasoning_quality` uses, so the
existing tau-b estimator (`kendall_tau_b`) applies without rescaling; the
figures that use it are new (*Relation to the other numbers*, *The pilot*). It
is anchored, because a bare scale drifts apart across graders:

| Grade | Anchor |
| --- | --- |
| 1.0 | The central claims are specific and borne out; the document called what a competent reader of the pre-decision record could plausibly have called otherwise |
| 0.75 | The central claims are specific and mostly borne out; one secondary claim failed, or one central claim held only in part |
| 0.5 | The forecast is right in direction but generic — it commits to little beyond the outcome itself — or a specific forecast is split between borne out and not |
| 0.25 | A central claim failed, with the rest generic or mixed |
| 0.0 | The central claims are specific and failed, or the forecast is wrong in direction |

Three rules hold the anchors in place:

- **Specificity is in the anchors, not a separate axis.** A document that is
  right but says nothing a reader could have been wrong about caps near the
  middle. This is the anchor that keeps a graded document from rewarding hedged
  prose: a hedge cannot reach the top of the scale, because it never commits to
  the specific claims the top requires.
- **Discriminating content only.** A claim entailed by the question presented,
  the syllabus or the standard of review earns no credit however cleanly the
  outcome matches it, because it was never at issue — the same paraphrase rule
  the semantic grading protocol applies.
- **Length earns nothing.** A longer document is not a more specific one. The
  grade reads what the document committed to, not how much it wrote.

Beside the grade, the grader lists the **three to five claims it treated as
central**, each with a status — borne out, not borne out, or unresolved — and a
one-line basis naming what in the record it rests on. The list is not scored and
never aggregates into anything. It is the audit trail that makes "grade the
thrust, not the margins" checkable: a reviewer can see whether the grader graded
the claims the document led with, or hunted for a detail to dock.

### What the grade is checked against

The grader reads what the evaluate cell already stages — the committed outcome,
the docket record, the order text — and, on a merits cell, the text of **every
writing** in the case: the majority opinion, each concurrence and each dissent.
What resolves differs by stage:

| Stage | What the outcome can show |
| --- | --- |
| cert | The disposition and its route, further relists, a CVSG, a summary disposition, any dissent from or statement respecting denial and who wrote it |
| interim | The disposition, a referral, a call for a response, any separate writing and who wrote it |
| merits | The judgment, the lineup, who wrote each opinion, which Justices wrote separately and what each writing argues, the ground and its breadth |

The grade rests on the staged record alone, as the semantic grades do: an
absent writing is never a licence to fetch its text from somewhere else, because
a basis has to resolve against text whose digest the cell recorded. A central
claim that the staged record cannot settle — a writing the corpus does not yet
hold, an order the record omits — is listed as unresolved; the grader does not
guess.

**Content the outcome never tests earns nothing either way.** A cert document
forecasts the merits only conditionally ("if granted, the ground is likely …"),
and a denial never tests that condition. Untriggered conditional content earns
neither credit nor penalty — but it does not excuse the document from a grade.
Every document at every stage faces something the outcome resolves (at the
least, the disposition), so a document whose central claims are all
conditional on an event that did not happen is graded as a **generic** one, at
the anchors that cap it near the middle or below. Otherwise writing only in
conditionals would trade a low grade for none.

**Not gradeable is the record's ground only.** The grade is null, with a stated
ground, only where the staged record is silent on everything the document's
central claims turn on — never because the predictor declined, hedged, or wrote
conditionally, the same rule the availability mask above states. A null is
never a middling number standing in for "could not tell", and each predictor's
null count publishes beside its figures, so a pattern of nulls is visible
rather than absorbed into a denominator. Where some judges return null and
others grade, the cell is a **split on the mask**, handled as the semantic
agreement requirement handles one: it enters neither the panel mean nor any
coefficient, and is counted on its own row, and a published figure says it
holds only where the panel agreed the record spoke.

### Blinding

The grade is formed under the blinding bracket every evaluate cell runs inside,
with its named residuals. Two of them bind harder here than for any other grade.
**Prose style**, because the grader reads a whole document in the predictor's
voice rather than a set of propositions. And **family**, because a judge reading
its own model family's document may prefer that family's way of writing, which
blinding the name does not hide. Both are accepted rather than solved, and both
are measured: the pilot reports the predictor-tracking check below, and reports
each judge's grades of its own family's documents separately from its grades
of the others'.

### Relation to the other numbers

- **Never inside `reasoning_quality`, never inside a claim total.** The grade is
  its own field and its own series.
- **Per stage, per process version, per rubric, never a rank key** — the
  publishing rules a claim total travels under apply unchanged, a cert-stage
  grade never pools with a merits-stage one, and a mean grade reads per
  (evaluator, digest) the way `metrics/README.md` reads every judge-authored
  figure, never as one mean pooled across judges.
- **Paired with the mechanical record, with its built-in part stated.** The
  pre-registered mechanical↔semantic agreement above keeps its pairing with
  `reasoning_quality`. This grade is paired with the mechanical claim total as
  a separate, parallel figure under the same estimator and floors, so neither
  series is redefined. That pairing is partly built in: the anchors grade
  whether the disposition held, and the claim total scores the same
  disposition. So the figure also publishes **within** the cells where the
  disposition was called correctly and within those where it was not, and only
  those within-group coefficients speak to whether the grade measures more than
  the disposition.

### The pilot, and what it reports

The grade is exploratory as much as it is a measurement: part of its value is
seeing what the judges say about a forecast, in the grade, the central-claims
list and the write-up. So the pilot is not a pass/fail gate against the
maintainer's labels. It reads what the judges do, reports how far they agree
with each other and with the maintainer, and fixes in advance *what* it
reports, so the report cannot be chosen after the grades are read.

- **Population.** About 60 already-resolved cert and interim documents, graded
  by every configured judge with the prompt section, plus replay merits
  cells on 10–20 decided OT2024–25 cases. The replay merits grades are
  **calibration evidence only**, reported separately: those opinions are
  public, so a replay document can carry its outcome, and the grades never
  test a predictor.
- **Output.** A pilot report, outside `data/`. A pilot grade is never committed
  to the ledger and never read by any metrics artifact. Each round gets its
  own report, stamped with the hash of the prompt it graded under, which the
  operator supplies since the evaluations do not record it, so the reports
  together list every round.
- **Reference labels.** The maintainer grades **10** cert and interim pilot
  documents on the same rubric to start, more as needed, chosen to span the
  scale. The maintainer grades blind to predictor identity and before seeing
  any judge's grade, and the labels' hash is recorded before the panel's
  grades are read, out of band; the pilot report records the sheet's hash
  and, given the one recorded beforehand, refuses a sheet that no longer
  matches it, saying whether it checked. The labels join a round through a
  packet sampled at the commit the round ran, whose sample's hash must match
  the one the round's report records. For merits, published commentary on
  decided cases — argument previews and analyses whose quality is roughly
  known — is graded alongside as exemplars, a weaker test since commentary is
  recognisable by its authors. A label is a reference point, not ground truth:
  where the judges and the maintainer part ways, the report reads the
  disagreement rather than scoring the judges against it.
- **What the report carries**, each over the cert and interim documents and
  never pooled across stages:
  - each judge's grade beside the maintainer's on every reference document,
    with the share within 0.2 and Kendall tau-b against the labels (on 10
    points a description, not a measurement);
  - leave-one-out inter-evaluator agreement — the same leave-one-out tau-b
    construction as the board's `evaluator_agreement`, with the cell (case,
    event, predictor) as the unit rather than the case, since a document grade
    is a property of the cell — with the distinct-case count beside the unit
    count, and an undefined coefficient reported as undefined rather than read
    as agreement, for the reason the semantic agreement requirement gives;
  - the **predictor-tracking check**: the same leave-one-out tau-b computed
    within each predictor's documents and averaged. A pooled coefficient well
    above the within-predictor one says judges agree on which predictor wrote
    a document more than on how good it was;
  - each judge's grades of its own family's documents beside its grades of the
    others';
  - a reading of the central-claims lists and write-ups: what the judges
    treated as central, where they diverged, and whether they graded the
    thrust or hunted details.
- **What decides registration** is the maintainer's reading of that report, not
  a threshold. The figures above travel with the grade once it is published —
  every published mean carries its agreement figure beside it, and a low or
  undefined one is a caveat a reader sees, not a figure withheld.

### Registration

The grade is registered at the `proc-v16` re-bless, as one coordinated change
([freeze-record.md](freeze-record.md)): the evaluate prompt's *Grading the
forecast document* section asking for it (the schema already carried the
field and its central-claims list), the `validate` check narrowed to refuse a
grade only from a judge whose prompt did not ask for it, a freeze-record entry, and the register revised to
match: its opening paragraph and its "every scored route is mechanical or
graded, never prose" property name the registered grade, and a row routes the
document to it. Every evaluate cell stages each writing of the decision
(`provision-opinion --writings`) for the grade to check against. That
includes cert and interim cells, so one graded after the case's merits
decision sees merits writings that one graded before it does not; the prompt
limits their use to what the document forecast a decision would hold, but
cert and interim readings can differ by grading date. The prompt
change moves **every** evaluate digest, not only this grade's: the existing
`reasoning_quality`, `big_case` and agreement readings start new signatures at
that boundary, which is the cost of asking for the grade inside the evaluate
cell. A prediction slice's labels run in their own sequence, so a slice's
judges are asked the grade from the slice's own floor label, `ai-watchlist-v1`
for the AI-watchlist slice (`SLICE_PREDICTED_REASONING_GRADE_FROM` in
`validate.py`).

The already-resolved forward documents are graded **once**, in new evaluation
runs stamped with the grading's process version; committed evaluations are
never edited. The backlog does not owe those runs: its idempotency gate asks
whether a judge has graded the event, under any digest, so an event every
judge graded before the registering label is never re-minted by the schedule,
save a decided merits event graded on the `not-ingested` mask whose opinion
has since landed, which each judge grades once more under the label then live
([pipeline.md](pipeline.md#the-evaluate-queue-is-level-triggered-too)).
No lane offers the back-grade either: run-evaluate's dispatch input picks a
derivation, never a case, and only the pilot derivations pass `--force`,
whose output is uploaded rather than committed. It needs a new derivation,
which is a workflow change.

A committed back-grade would re-score committed boards. Each of its
evaluations becomes its cell's latest grading
(`integrity.latest_evaluation_runs`), so it re-decides `leakage_suspected`,
which `store.stratify` reads to drop a cell from every rank key and scored
aggregate; it re-stamps `segment_base_rate`, `brier_skill_score` and
`claim_scores` against the statpack checked out at back-grade time on every
cell whose prediction froze no `cert_anchor`; and the retiring digests'
per-rubric readings lose those cells. So the shape of the back-grade is open:
a committed round, an uploaded pilot-style round, or a grade-only evaluation
the latest-grading collapse skips for every other field. The freeze-record
entry records the counts it would cover.

### The board

`fedcourts forecast-document-grades` rolls the committed grades up into
`metrics/forecast-document-grades.json`, over the forward cells the
leaderboard scores and under its exclusions. Per stage, never pooled across
stages, it carries:

- each predictor's mean grade **per judge rubric**, pooled across its counting
  windows and per window, beside the cells every judge on the cell graded,
  the cells every judge left null, and the cells split on the mask;
- each judge rubric's leave-one-out agreement with the rest of the panel, the
  cell as the unit, with its distinct cases and the predictor-tracking check
  beside it;
- each judge rubric's grades of its own engine family's documents beside its
  grades of the others';
- each judge rubric's mean grade, and its spread, where the disposition call
  was right and where it was wrong.

The agreement, family and call rows pool a rubric's cells across the
predictors' counting windows; the per-window reading is the series' own.

Only a judge whose evaluate digest asks for the grade is on a cell's panel,
so a null from an earlier prompt is never read as a silent record. No mean
and no coefficient prints under the registered minimum of 10 cells. The
pairing with the mechanical claim total (*Relation to the other numbers*) is
not on the board, so nothing on it says whether the grade measures more than
the disposition; the split by call shows only the built-in part. The miss
review also copies each listed forecast's mean grade beside it, as a detail
of that row and not a figure. The weekly metrics refresh regenerates the
board with the leaderboard. The site reads none of it. Reading rules: `metrics/README.md`.

### What is built, and what remains

The pilot is built and has run. The cert and interim sample (`fedcourts
reasoning-pilot-sample`, which also writes the blind labeling packet), the
report (`fedcourts reasoning-pilot-report`) and the round (run-evaluate's
`reasoning-pilot` dispatch mode, which re-grades the sample and uploads the
evaluations and the report rather than committing them) exist. The replay
merits calibration cells come from a merits back-test's kept forecasts
(`run-backtest`'s `replay: merits`, its `merits-forecasts` artifact):
`fedcourts reasoning-pilot-merits-sample` lays them into the round's working
tree as resolved merits events and samples them, `evaluate-matrix
--calibration` marks their rows, and run-evaluate's `reasoning-pilot-merits`
dispatch mode grades them as the cert and interim round does. A pilot round
grades under the registered evaluate prompt; the pilot note
(`.github/prompts/pilot/predicted-reasoning-quality.md`) marks the round and
changes no instruction. Every evaluate cell stages each writing of the
decision (`fedcourts provision-opinion --writings`, from the per-writing texts
the `opinion-record` pass stores). The two merits calibration rounds against
the maintainer's reference labels, and the reading that accepted the rubric,
are in the registration's freeze-record entry.

What remains:

1. **The back-grade** of the already-resolved forward documents
   (*Registration* above): its shape, a new run-evaluate derivation to run
   it, and the decision to spend on it. The backlog owes none of it.
2. **The rest of publication**: the grade's pairing with the mechanical claim total within the
   right-call and wrong-call cells, and a site page if the grade is to be
   shown there.
