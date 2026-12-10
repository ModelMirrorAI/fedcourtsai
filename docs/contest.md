# Contest forecasts

A contest forecast is one probability per question of an outside forecasting
contest, combined from the predictors' committed merits forecasts. It is a
separate product from the canonical ledger: it is not a predictor, nothing in
this repository scores it, and no board, metric or release reads it. The
predict, evaluate and scoring lanes are unchanged by it.

A contest question and a ledger forecast rarely ask the same thing. The ledger
forecasts whether the judgment below is disturbed; a contest question asks
whether the Court will rule a stated way. So a question's number is built in
two steps: a model pass reads each predictor's forecast against the question's
wording (*The reconciliation*), and a fixed rule combines the results (*The
rule*).

The one contest configured is the SCOTUSblog 2026-27 Supreme Court Forecasting
Challenge on Good Judgment Open (`scotusblog-2026`).

## The mapping

`config/contest.yaml` maps each contest question to a ledger case by hand. The
ledger's merits forecast is **P(the judgment below is disturbed)**
([predicted-artifacts.md](predicted-artifacts.md)), while a contest question
asks whether the Court will reach a stated holding, so each row records:

- `question` and `resolution`: the contest's own wording and resolution text,
  copied by hand from the contest page.
- `case_id`: the ledger case whose merits forecasts answer the question.
- `yes_when`: `disturbed` or `undisturbed`, the side of the ledger's binary the
  question's Yes falls on.
- `match`: `clean` where Yes resolves exactly when the judgment is (un)disturbed,
  so the binary is the answer; `approximate` where the two can come apart (a
  reversal on another ground, a vacatur and remand with no ruling on the
  question's issue), so each forecast is reconciled to the wording before it
  counts; `none` where no ledger forecast answers the question.
- `reviewed`: set once a person has read the wording and the resolution text
  against the case. Until then the row is a proposal and gets no number.

A question no ledger forecast answers stays in the file with `match: none`. It
is listed on the forecast with no number, never forced onto the binary. An
`approximate` question gets a number once every predictor's forecast behind it
has a current reconciliation, and its row carries the match and the mapping's
note, which the reconciliation also reads.

The contest's `reconciler` block names the reconciliation's model, the output
cap of one call and the most calls one run makes.

Every question the contest has launched is a row, matched or not, so the
file's length is the count the contest's participation rule is measured
against.

A reviewed row also carries the contest's `resolution` text, since that is
where the treatment of a vacatur and remand, a dismissal or a partial reversal
is stated.

## The reconciliation

`fedcourts contest-reconcile --contest scotusblog-2026` reads each forecast
behind a reviewed `approximate` question against that question's wording and
writes `data/contest/scotusblog-2026/contest-reconciliations.json`
(`schemas/contest_reconciliations.schema.json`), one row per question and
predictor.

Each reading is one Messages API request with no tools. It carries the prompt
(`.github/prompts/contest-reconcile.md`), the question's row (title, wording,
resolution text, the reviewed side and note) and one predictor's forecast (its
probability, judgment and disposition labels, stated propositions, and its two
documents). No other predictor's forecast is in the request, and nothing from
the contest site is. The response is two conditional probabilities and a short
rationale:

- `yes_given_disturbed`: P(the question resolves Yes | the judgment below is
  disturbed), as this forecast describes the case;
- `yes_given_undisturbed`: the same, given the judgment is left undisturbed.

The model translates a forecast into the question's terms. It is not asked for
the case's probability, and the predictor's own number passes through
unchanged. A forecast that expects a vacatur and remand with no ruling on the
question's issue comes back with a low `yes_given_disturbed`, which is how a
P(disturbed) of 0.85 can become a P(Yes) far below it.

The harness writes a response only if it ended normally, is the JSON object
asked for with exactly its three keys, carries probabilities inside 0 to 1,
has a rationale of one plain paragraph with no markup, bracket or credential
shape, and **does not reverse the reviewed side**: where the reviewer placed
Yes on the disturbed side, Yes may not be likelier with the judgment
undisturbed, and the reverse. Reversing a mapping is the reviewer's call.
Anything else is reported in the run summary and stays owed; there is no
retry within a run.

A reading is keyed on a digest of the prompt, the model id and the request
text. It is current while that digest matches what would be sent today, so a
new forecast by that predictor, an edit to the question's row, a prompt edit
or a model change each owe a new reading, and nothing else does. The file
holds current readings only; a reading of a superseded run is dropped at the
next write. Each row carries its call's token usage and estimated cost.

The neutrality of a reading is not machine-checked. What bounds it is the
contract above, the side check, and the forecast's own row, which lists each
predictor's two conditionals beside the number the mapped side alone would
give.

## The rule

The aggregation rule is `contest-mean-v2` (`fedcourtsai.contest.CONTEST_RULE`),
set before the first entry and not tuned on contest results:

1. Each SCOTUS predictor's forecast of a case is its newest run, by harness
   clock, on the latest merits moment it forecast. Moments are ordered by the
   day they opened, then by the stage progression (grant, briefed, argued). A
   late re-run of an earlier moment never replaces a later moment's cell.
2. Each such probability p becomes that predictor's P(Yes) = p × a + (1 − p) × b,
   where a is P(Yes | disturbed) and b is P(Yes | undisturbed). On a `clean`
   match they are 1 and 0 by the mapped side. On an `approximate` match they
   are that forecast's current reconciliation.
3. The contest number is the unweighted mean of those P(Yes) across the
   predictors that hold one.
4. A number needs at least two predictors, and on an `approximate` match a
   current reconciliation for every one of them. A question missing one is
   listed as `reconciliation-owed` with no number rather than built from a
   mix of reconciled and unreconciled forecasts.
5. The percentage to enter is that mean rounded half up to a whole percent on
   the Yes side and held inside 1 to 99. The bound only moves a number inward,
   and nothing else moves one toward either end.

A change to any part of the rule is a new rule name, and the artifact carries
the name it was built under.

What the rule reads:

- **Every committed run is eligible**, whatever its process stamp: unstamped,
  shakedown and de-counted runs included, in either mode. The number is a
  current read of the case, not a scored figure, so no counting window applies.
- **The roster** is the enabled SCOTUS predictors in `config/predictors.yaml`
  when the build runs, so a roster change moves numbers under the same rule
  name.
- **The latest moment is per predictor.** Where one predictor has not forecast
  the newest moment, its earlier-moment read is averaged with the others'
  later ones rather than dropped, and the row says so (`mixed_moments`).
- **A committed merits outcome withdraws the number**: any merits event of the
  case with an `outcome.json`, other than a voided event, whose outcome
  describes another petition.

The build reads `config/contest.yaml`, `config/predictors.yaml`,
`data/cases/`, the committed reconciliations and the reconciliation prompt
(whose bytes decide which readings are current), and nothing from the contest
site. It calls no model. Its inputs are forward cells,
which may retrieve from the web; they are instructed not to seek another
forecast of their case and to disclose one that surfaces. That is a disclosure
rule, not a barrier, so each input carries whether its cell disclosed one
(`forecast_exposure`) for the reviewer to weigh before entering a number.

## The artifact

`fedcourts contest-forecast --contest scotusblog-2026` writes
`data/contest/scotusblog-2026/contest-forecast.json`
(`schemas/contest_forecast.schema.json`). Each question's row carries a
`status`:

| Status | Meaning |
| --- | --- |
| `forecast` | A number to enter: `probability_yes` and `percent_yes`. |
| `unreviewed` | The mapping awaits its hand review. |
| `unmapped` | Reviewed as `match: none`: no ledger forecast answers it. |
| `too-few-forecasts` | Fewer than two predictors hold a merits forecast of the case. |
| `reconciliation-owed` | An `approximate` match where a predictor's newest forecast has no current reconciliation. |
| `resolved` | A merits outcome is committed for the case. |

Each row lists the cells its number came from: predictor, event, run, harness
clock, the cell's P(disturbed) and its `judgment` label, the two conditionals
it was carried through and the P(Yes) that gave. Beside `percent_yes` the row
carries `percent_yes_on_the_binary`, the number the mapped side alone would
give, so the size of each reconciliation is visible. The file carries no clock
of its own, so a rebuild over an unchanged ledger, mapping and reconciliations
reproduces it byte for byte, and the commit that lands it is the record of
when a number existed. A number is
committed before it is entered on the contest site, and entry there is by hand.

## The refresh and the entry routine

Twice a day, after the day's predict rounds and again the next morning,
`run-analytics` runs two jobs ([pipeline.md](pipeline.md)). `contest-reconcile`
makes the readings that are owed, holding the Claude sign-in and no other
credential, and hands the file to `contest-forecast`, which re-checks it,
rebuilds the forecast and lands any change to either file on `main` as an
unattended PR. So a number moves when a predictor commits a new forecast of a
mapped case: a new moment (briefing, oral argument) or a re-run. Where the
reconcile job fails or a reading is refused, the build uses the committed
readings and the affected question carries no number until the next run. The
PR body is the refresh note, which `--note-out` writes:

- the numbers that changed, each with its move in percentage points;
- the numbers the reconciliation moved, each beside what the mapped side alone
  would give, and any question with no number until it is reconciled;
- the committed numbers to enter by hand, where the number differs from the
  one last recorded as entered;
- participation: how many launched questions hold an entry, against the 80%
  of launched questions an eligible entrant forecasts.

The note also goes to the job's run summary on every run, changed or not.

Entry is by hand, after the PR merges. The contest site's terms bar robots and
scripts, so nothing in this repository reads or writes it. After an entry, add
it to the question's `entries` in `config/contest.yaml` (`entered_on`,
`percent_yes`, oldest first), so the lag between a committed number and its
entry is on the record. The mapping reaches `main` through a promotion, so the
note keeps listing a number as owed until the entry's record is promoted.

A new contest question is a new row in the mapping. It gets a number at the
first run after its reviewed row reaches `main`.

## What the reconciliation costs

A reading is owed once per predictor per `approximate` question, and again
only when its inputs change. A request is the prompt and one forecast, about
five thousand input tokens, and a response is a few hundred. The run's cap
(`reconciler.max_calls`) bounds one run, and `contest-reconcile --dry-run`
lists what is owed without a credential. The spend is recorded on each row of
the reconciliations file and stated in the reconcile job's run summary; no
budget, backstop or spend board counts it.

## Where the file sits

The file sits under `data/`, which a predict or evaluate cell's checkout
carries, and it lists each predictor's probability for cases that still have
moments to forecast. A cell forecasts independently of this project's other
forecasts under its prompt contract; the file is not among the paths the cell
workflows hide, which is also true of `metrics/big-cases.json`, where each
predictor's probability on every mapped case already sits.

The command also prints one line per number that differs from the file already
at the output path, with the change in percentage points, which is the note a
refresh carries.
