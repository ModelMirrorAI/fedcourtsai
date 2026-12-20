# Release write-up: the OT2026 merits docket

This document is the skeleton and evidence plan for the merits part of the
project's end-of-Term release. [milestones.md](milestones.md) calls that
release Release 4, the end-of-Term retrospective, once the OT2026 merits
docket resolves (about June–July 2027). The release's cert retrospective has
its own sections and is outside this document. This document defines when
the merits part is done. It was written before any merits outcome existed,
and what it leads with was registered after the first forecast case was
decided and before every other, so the claims are bounded by the process
rather than by what the numbers turn out to be.

It follows the conventions of the long-conference write-up,
[release-ot2026-long-conference.md](release-ot2026-long-conference.md) (*How to
read this document* there):

- each section says **State**, **Evidence** and **Prose**;
- every unfilled figure is a placeholder wrapped in single guillemets (U+2039
  and U+203A), and the sentence carrying it names the command that fills it;
- no placeholder is ever replaced by an estimate.

One difference: some of the evidence a merits release needs has no command or
registration yet. Each such item is marked **Owed** in place, and *Owed before
publication* at the end collects them. An item that may be resolved by
stating its absence says so, and stating the absence clears it. The draft is
not publishable while either check below returns anything:

```bash
grep -n "$(printf '‹')" docs/release-ot2026-merits.md
grep -n '\*\*Owed' docs/release-ot2026-merits.md
```

**Written by AI.** This document was drafted by Claude (Anthropic), working in
Claude Code under the maintainer's direction, from the merits design in
[decision-model.md](decision-model.md) and
[outcome-decomposition.md](outcome-decomposition.md) and from read-only
censuses of the corpus and the ledger.

**Who runs what.** Every dispatch named below is the maintainer's. A read-only
command can be run from any checkout with the corpus pulled, or read in place
with `--corpus-backend ranged`.

**Timing.** A merits figure needs decided merits cases, and the Court decides
most argued cases between January and June. Until enough of them are decided
to clear the floors below, the merits evidence a write-up can quote is
retrospective (section 8). The mid-Term release's write-up quotes no merits
figure: it may state the coverage census of section 1 and nothing scored or
graded from the merits stream. The committed boards print their merits
blocks at any count; the rule binds what a write-up quotes.

## The registered question and order of evidence

What the merits part asks, what it leads with, and the order its evidence is
read in are registered in [freeze-record.md](freeze-record.md) (*The
end-of-Term merits release: its question, its lead and its order of
evidence*), in an entry that lists the merits events already resolved when it
landed. This section restates that entry, with pointers to the sections
below.

**The question.** Do the models' forecasts of the Court's merits decisions
carry case-specific information beyond the Court's ordinary alignment, at the
level of votes, authorship and grounds?

**The order.**

1. **The lead: per-Justice vote accuracy beside its floors** (section 6).
   `mean_vote_accuracy` is read beside `unanimity_vote_accuracy` and
   `majority_alignment_vote_accuracy`, and the figure the release leads with
   is `vote_accuracy_lift` over the stronger of the two, with the
   `vote_events_scored` behind it. It is read on one cell of the board and no
   other:
   - the `merits@grant` stage block, the earliest moment and the one every
     forecast case holds; `merits@briefed` and `merits@argued` are stated
     beside it on the same cell definition, each block's own
     `paired.entries[].forward` under the same floor, never pooled with it or with each other, and never in its
     place, since the three moments cover largely the same decisions;
   - the **forward** stratum, over counted cells, at the board's default
     process scope, pooled across windows;
   - the **paired** events (`paired.entries[].forward`), the events on which
     every predictor holds a counted, graded forward cell;
   - **every predictor's** lift, in the order `claude-baseline`,
     `codex-baseline`, `gemini-baseline`, each beside its own floors. The
     stronger floor is chosen on each predictor's own gradings, so it can
     differ between them. The predictors are the board's paired set as it
     stands at the refresh commit the write-up reads: a predictor registered
     later joins it and narrows the paired events to its own coverage, and a
     retired one has no row, which the write-up says in its place. The
     write-up states `paired.predictors` and each predictor's
     `unpaired_events` beside the lead.

   The lead rests on those two coding-free floors alone. The coded baselines
   are a labelled supplement beside it, stated with the
   `alignment_fit_replay_share` of the fits they read, and are never the
   floor the lead is read against.
2. **Beside it: the outcome record** (sections 3 and 4). The binary judgment
   claim per moment against the merits base rate, with calibration. It is the
   axis public crowds and published model studies already forecast, and it is
   not the headline. The board's `paired.engine_mean` reference on the
   `merits@grant` block (the mean of the paired engines' probabilities, and
   from three engines their majority vote call for each Justice) is a
   labelled supplement stated here after the predictors' own figures, each
   line read only against the best single engine on its own events
   (`metrics/README.md`), with the later moments' blocks beside it. The
   block's `paired.merits_cuts` reference lines (the prior disturbed rate
   split on the court below and on the United States' side of the caption)
   are a second labelled supplement, stated together or not at all, each
   read first against the unsplit rate on the same events.
3. **Then: authorship** (section 6). The `majority-author` and
   `separate-writers` claims against their strictly-prior baselines.
4. **Then, graded and not scored: the forecast of the Court's reasoning**
   (section 7). The forecast-document grade and the `semantic-v1` grades, each
   under its existing reading rule.

**Floors.** Each is a count on the stratum the figure is read on, never of
cells or gradings. The board counts a decided docket at a moment, so a
consolidated decision counts once for each of its dockets and a floor of 20
can be fewer than 20 argued cases; the write-up states the argued-case count
beside it once the aggregation section 1 owes exists. Below its floor a
figure is quoted as coverage only: the write-up states its counts and no
accuracy, lift, skill or mean grade. The floors bind what the write-up
quotes, not what a board prints.

| Evidence | Floor |
|---|---|
| Vote accuracy, its floors and the lift | 20 `vote_events_scored` |
| The coded baselines | 20 `alignment_score_events` or `alignment_vote_events`, each for its own figure |
| The binary judgment claim, per moment | 20 `events_scored` on the forward stratum |
| The engines' mean, and their majority vote call | 20 `events`, and 20 `vote_events`, of the block's `paired.engine_mean`, each for its own line |
| The court-below and United States reference lines | 20 `events` of the block's `paired.merits_cuts`, each line with its `fallback_events` |
| Each authorship claim | 20 dockets on which the claim resolved and its baseline was defined, a count the claim-score coverage section 3 owes will report |
| The forecast-document grade | 10 distinct `cases`, beside the board's own minimum of cells |
| The semantic grades | the summary's own minimum of graded units, and 10 distinct cases, a count that is owed |

**If the lead cannot be read.** Where a predictor's `vote_events_scored` is
under the floor, or its lift is null because a grading lacks a floor, the
write-up says which, for that predictor, in the place its lift would stand.
Where that is so for every predictor, the release leads with the coverage
census of section 1 and the outcome record, and says in its first paragraph
why the vote evidence is not read and how far it falls short.

**The null result.** For each predictor whose `vote_accuracy_lift` is zero
or negative, or whose interval includes zero, the release says so beside
that predictor's figure. A lift printed with no interval is stated as not
distinguished from zero and takes the same wording. Where that is so for every predictor, the first
sentence of the merits part says no predictor's vote forecast beat the
stronger floor, before any other merits figure.

**The interval.** A 95% percentile interval from 10,000 bootstrap resamples
of argued cases, consolidated dockets drawn together, per predictor on the
lead's cell, with the stronger floor chosen again inside each resample. A
decision's votes are clustered and a panel grades one prediction more than
once, so no smaller unit is resampled. Which dockets one argued case holds
is read from the per-argued-case aggregation of section 1 and from nothing
else. The command prints its seed, and a bound within the resampling's own
Monte Carlo error of zero is read as including zero. The write-up gives the
count of argued cases in the same sentence as the interval.

**Public reference lines.** The release prints a public crowd's or a
published model's forecast of the outcome binary beside the models' only
where that forecast was captured, with its timestamp, before the decision it
covers, in a committed file no cell or contest step reads. It is stated on
the overlapping cases only, as a description, and enters no skill figure and
no board. Where no such capture exists the release says so in one sentence.

**The peer-priced pilot.** A proposed claim family in which a forecast's
stated propositions about the opinion are priced against the other
predictors' propositions on the same case. It is designed and not built or
registered. Its figures appear only if a pilot ran on a case set fixed before
those cases' decisions, and then as advisory. Otherwise the release states
that it did not run.

**What the evidence bears on.** The release measures how far model analysis
of the Court's hardest cases tracks what the Court then does. That bears on
how much weight AI assistance deserves on hard appellate questions. It is not
a claim that a model could or should decide a case, and it does not transfer
to trial-level work, where the task is finding facts.
[related-work.md](related-work.md) sets the release beside the other published
measurements of language models on judicial decisions and says what this
record holds that they do not.

## 1. The covered population

**State.** Which plenary grants the release covers, and what became of every
other one. The population is every OT2025 and OT2026 grant that opens a
merits proceeding, keyed to the October Term of its grant date. For each grant
Term the write-up states:

- the total number of plenary grants, ‹plenary grants›;
- how many carry a committed merits prediction, ‹forecast›;
- every other grant, listed with its status, so that none is missing without
  notice.

A grant whose judgment rode the cert order (a GVR, or a summary disposition
under a `granted` label) is a cert-stage fact. It is counted apart as
`order_riding`, never silently dropped.

**Evidence.** The census, run at the refresh commit with the corpus pulled:

```bash
uv run fedcourts merits-coverage --first-term 2025 --last-term 2026 > merits-coverage.json
```

It gives every plenary grant exactly one status. The table lists them in the
order the census tests them, and the first match wins:

| Status | Meaning |
|---|---|
| `forecast` | A committed merits prediction exists. |
| `terminated` | The case ended without a decision (section 6). |
| `decided_unforecast` | Decided before the forward stream reached it. |
| `stale` | Still pending on the record after the stale-grant bound. |
| `out_of_scope` | Refused by predict scope; the reason is named. |
| `no_event` | Pending and in scope, but no open merits event. A **hole**. |
| `owed` | An open event waiting for its first round. |
| `not_forecastable` | Has an open event, but the merits admission refuses it. A **hole**. |

The command exits 3 when it finds a hole. The write-up names every hole.
Grants still `owed` at publication are listed with their grant dates.

**Prose (settled).**

- **The forward window.** The forward merits stream mints an event when it
  detects a grant. OT2025 grants made before the stream existed show as
  `decided_unforecast` with no merits event. They are outside the forecast
  population by construction. The write-up states their count rather than
  folding them in.
- **IFP grants.** In-forma-pauperis grants are forecast from the scope change
  recorded in [freeze-record.md](freeze-record.md) (the IFP scope rule stops
  at a merits grant). Merits cells made before that change are paid-only, so
  the population behind the cells changes at that date. The write-up states
  how many counted cells fall on each side of the change.
- **Original jurisdiction.** Original-jurisdiction cases are outside predict
  scope, even when argued.
- **Consolidated dockets.** These count once per docket, so one opinion can
  score several cells. **Owed:** a per-argued-case aggregation of the merits
  figures, so the write-up can state n per docket and per argued case.
- **Decided versus covered.** Grants are keyed by grant Term, and a late
  OT2026 grant is argued the next Term. Every scored figure below is therefore
  stated over the decided cases, ‹decided›, with the undecided remainder
  named.

## 2. The counted cells

**State.** Which cells the scored figures count. Counting is per window, the
rule in `process_version.py` (*Counting is per window*):

- A blessing opens a counting window for each predictor digest.
- A cell counts when its digest has a window containing its stamp.
- Where one predictor holds cells from several windows on one event, only the
  earliest still-counting window's cell counts.
- A successor closes a window without de-counting it. Only a dated revocation
  de-counts.

The write-up lists the windows in force at the refresh commit,
‹`COUNTING_WINDOWS` labels and instants›. For each moment and each predictor,
it gives the census of counted versus uncounted merits cells, ‹per-window
census›. Cells provisioned with no snapshot cutoff are never pooled with cut
cells ([freeze-record.md](freeze-record.md) records the boundary).

**Owed:** a per-window census within a leaderboard stage block. A stage block
carries per-entry `windows` today, but no process-scope census of the cells
it excludes.

## 3. The outcome record: judgment disturbed, per moment

**State.** The registered merits claim is the probability that the Court
disturbs the judgment below: reverses, vacates, or reverses in part. Each
counted cell is scored by Brier on that binary. Skill is measured against the
pooled strictly-prior merits base rate (`merits_base_rate`), which is defined
only where at least `MERITS_BASE_RATE_MIN_PARSED` parsed judgments pool
([decision-model.md](decision-model.md)).

The figure is stated **per moment**, because `merits@grant`,
`merits@briefed` and `merits@argued` are separate populations and a skill figure means something
only within one. For each moment and each predictor, the write-up states:

- n, the number of counted cells;
- mean Brier;
- skill against the base rate.

It also states accuracy on the exact-match judgment axis (`judgment_correct`),
beside a stated naive floor: the most common judgment in the strictly-prior
pool, conditioned the way the predictor is. A dismissal as improvidently
granted and an equally divided affirmance score as *undisturbed*, because
both leave the judgment below standing, and both sit in the baseline's
denominator.

**Evidence.**

- *The baseline:* the merits section of `metrics/statpack.json` at the refresh
  commit. Its pool is ‹parsed› parsed judgments, with a disturbed rate of
  ‹disturbed_rate›, over grant Terms ‹first›–‹last›, with
  ‹cert_order_excluded› order-riding rows removed.
- *Per-cell scores:* the `stamp-cell` Brier and skill on each graded merits
  evaluation.
- *The per-moment figures:* the leaderboard's `merits@grant`,
  `merits@briefed` and `merits@argued` stage blocks. The leaderboard keys its non-cert stages
  `<stage>@<moment>`, so these blocks appear once a merits evaluation exists.

**Owed:**

- a reading rule for the merits stage blocks in
  [metrics/README.md](../metrics/README.md), saying what may be read from
  them and that they are never ranked;
- a merits accuracy floor. The board's floor covers the cert and interim stages;
- `claim-scores` coverage of the merits claim sets, `merits-v1` and
  `merits-v2` (whose authorship rows are reported beside the binary claim and
  enter no total). `claim-scores` rolls
  up only cert's first moment today.

**Prose (settled).** A merits figure is never compared with a cert figure.
The two stages answer different questions against different baselines, and
the leaderboard keeps every `stage@moment` population apart.

## 4. Calibration and the engines compared

**State.** Two analyses:

- **Calibration** of each predictor's P(disturbed) per moment, the merits
  analog of the long-conference write-up's section 3: binned forecasts
  against realized rates.
- **A paired comparison** of the engines at equal coverage, which cancels the
  baseline term ([outcome-decomposition.md](outcome-decomposition.md), *Why
  the difference form*). This is the comparison that carries a skill claim
  between engines.

The write-up also states which grants each engine covered and which it did
not.

The paired comparison is read from each leaderboard stage block's `paired`
figure, the events on which every paired engine holds a counted, graded
forward cell ([metrics/README.md](../metrics/README.md)).

**Owed:** the command that prints merits calibration. Until it exists, this
section states its absence.

## 5. The baseline and the smoothing rule

**State.** The pool behind every skill figure, the lookback window, and the
smoothing rule if one applies.

**Prose (settled).** The pooled merits baseline rests on hundreds of parsed
judgments. At that size its estimation error, about `π(1−π)/n`, is a few
ten-thousandths of a Brier point per claim. That is well below the per-Term
drift of the rate itself, so the pooled figure does not depend on smoothing.
`merits_base_rate` has no fee-class, Term or originating-court cut today. A
smoothing rule becomes owed only if the release publishes a figure scored
against such a cut, whose pool can fall toward the floor of 30. There the
error is about `0.007` per claim
([outcome-decomposition.md](outcome-decomposition.md)), the same order as the
drift.

If the release publishes a cut, the smoothing rule is registered in
[freeze-record.md](freeze-record.md) before the first counted merits outcome
resolves. It must keep the strictly-prior rule: a cut's rate can shrink only
toward a strictly-prior pool. It must also settle the tension with the
conditioned-floor rule, since shrinking a cut toward a coarser rate unconditions
it. Choosing the rule and its strength is the maintainer's pre-registration.
Until a rule is registered, a cut's figure is published as coverage, never as
evidence of skill.

## 6. The lead: votes beside their floors; authorship; cases that end without a decision

**State.** The release's lead figure (*The registered question and order of
evidence*, above). Per-Justice vote accuracy (`mean_vote_accuracy`) for each
predictor. It is scored only on the merits moments and only over complete
whole-bench records ([decision-model.md](decision-model.md)). That population
is the signed, parsed opinions that agree with the Granted & Noted list, and a
consolidated case enters the mean once per docket. The write-up states:

- the scored count, ‹vote cells scored›;
- the decided cases without a complete record, ‹incomplete›, each with its
  reason;
- the naive floors the accuracy is read against, `unanimity_vote_accuracy`
  and `majority_alignment_vote_accuracy`, with `vote_accuracy_lift` over the
  stronger and the `vote_events_scored` decisions it rests on.

**Evidence.** The opinions vote source stamps merits outcomes through the
`opinion-votes` pass on `run-repair`. The maintainer runs it after each
opinion day of the Term: a dry run first, then an apply bounded by the dry
run's count (*Maintenance passes* in [data-pipeline.md](data-pipeline.md)):

```bash
gh workflow run run-repair.yml --ref main \
  -f repair=opinion-votes -f repair_mode=dry-run
gh workflow run run-repair.yml --ref main \
  -f repair=opinion-votes -f repair_mode=apply -f repair_bound=<would stamp N>
```

`fedcourts granted-noted-check` cross-checks the stamped Terms.

**The naive floor.** Every stratum carrying `mean_vote_accuracy` carries its
two coding-free floors, computed on the same scored cells under the same
exact-vote rule: `unanimity_vote_accuracy` and
`majority_alignment_vote_accuracy`, with `vote_accuracy_lift` over the
stronger of them ([merits-alignment-baseline.md](merits-alignment-baseline.md),
*The leaderboard's floors*). The write-up states the figure beside both
floors and the lift, never alone. Where a Term has a frozen fit committed
before its decisions, it also states the coded baselines over their own
gradings, each beside the forecasts' figure on those gradings:
`alignment_score_brier` with `alignment_score_model_brier`,
`alignment_vote_accuracy` with `alignment_vote_model_accuracy`, and the
`alignment_fit_replay_share` of the fits they read (*The coded baselines on
the board*, same doc).

**Owed:** the command that prints the registered interval for
`vote_accuracy_lift` (*The interval*, above).

**Authorship.** For each predictor and each merits moment, the write-up
states the `majority-author` and `separate-writers` claim scores against
their strictly-prior baselines
([outcome-decomposition.md](outcome-decomposition.md), *The authorship
claims*), with the count of events on which each claim resolved and its
baseline was defined, and the count it was masked on. They are reported
beside the binary claim and enter no total. A cell stamped under a process
label before `proc-v12` was asked the predecessor set and carries no
authorship row: it is counted as not asked, never as masked.

**Owed:** the census of stamped outcomes masked for an unclassified or
disagreeing decision method, by stamped kind, which
[outcome-decomposition.md](outcome-decomposition.md) (*The authorship
claims*) requires before any `majority-author` figure is quoted.

**Terminations.** The write-up also covers the forecast merits events that
ended without a disposition: a voluntary dismissal, dismissal as moot,
abatement, or a grant the Court vacated. It states how many there were and
what happened to their cells. A termination never scores as *undisturbed*.

**Owed:** a terminal record for a terminated merits event, so its cells are
de-counted visibly rather than left on an open event.

**Prose (settled).** Vote split and margin are pre-registered as outcomes
only, and neither is scored. Authorship is scored as the two distribution
claims of `merits-v2`, which every merits moment names.

## 7. The graded forecast of the Court's reasoning

**State.** Two graded readings of what each forecast said the Court would
reason, neither run through the scoring rule and neither a rank key:

- the forecast-document grade (`predicted_reasoning_quality`), per judge,
  from the `forecast-document-grades` board;
- the `semantic-v1` grades on the merits moments, with their availability
  mask.

Each is stated under its existing reading rule
([outcome-decomposition.md](outcome-decomposition.md), *Grading the forecast
document* and *The semantic family*; [metrics/README.md](../metrics/README.md)),
with the count of graded events and the judges' agreement those rules
require. A grade is a judge's reading, so the write-up names the judges and
states no grade as a measurement of the Court.

## 8. Retrospective evidence

**State.** Any score from replaying decided cases is retrospective. It is
reported in its own section, stratified apart (`classify_stratum`), and never
pooled with forward skill. The models may already know those outcomes, so a
replay score bounds nothing about forward skill.

The replay arm is `run-backtest` in `replay: merits` mode (`fedcourts
merits-backtest`), priced in [budget.md](budget.md), and its report is
`metrics/merits-backtest.json`, which holds one run drawn from OT2024 and
OT2025.

**Owed:** this section's report of a replay, with the models it ran: the
committed run, or a fuller draw of OT2025's argued cases.

## 9. Cost

**State.** What the merits stream cost over the Term, per moment and per
engine, from the committed `usage.json` records, ‹merits spend›. Also stated:
the per-cell rate the budget planned against.

## 10. The `stats-reviewer` pass

**State.** The same pass as the long-conference write-up's section 7, run on
the filled draft. Every figure is checked against the command that produced
it, at the refresh commit.

## 11. The publishing tag

**State.** That the published figures correspond to an exact commit on `main`.
The tag follows the long-conference write-up's section 8:

- a refresh commit;
- a fill export, built twice and checked;
- reserved DOIs for the software and dataset records;
- the filled documents promoted;
- a `results/<slug>` tag pushed by the maintainer;
- the archive records published.

The [releases.json](releases.json) entry rides the release's own pull request,
per *The release manifest* in [pipeline.md](pipeline.md).

The long-conference candidate check compares a registered cohort, its
per-protocol entries and its claim-score diffs. The merits counterparts of
these depend on sections 2 and 3.

**Owed:** a reader-facing public summary for this release, in the shape of the
long-conference public page.

## Owed before publication

Each item is closed by its target date, or the write-up states its absence
where the item allows that.

| Item | Section | Target |
|---|---|---|
| Per-argued-case aggregation for consolidated dockets | 1 | 2027-03-31 |
| Per-window census within a leaderboard stage block | 2 | 2027-03-31 |
| Merits stage reading rule, accuracy floor and merits claim-score coverage | 3 | 2027-02-28 |
| Merits calibration (or a stated absence) | 4 | 2027-04-30 |
| Smoothing rule, only if a cut is published | 5 | Before the cut's first counted outcome |
| The command for the vote lift's registered interval, with its reading rule in `metrics/README.md` | 6 | 2027-03-31 |
| Census of outcomes masked on decision method, before any author figure | 6 | 2027-03-31 |
| Distinct-case count for the semantic grades | 7 | 2027-03-31 |
| Terminal record for terminated merits events | 6 | 2027-03-31 |
| The report of a merits replay run | 8 | 2027-05-31 |
| Public summary | 11 | 2027-06-30 |
