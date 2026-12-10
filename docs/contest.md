# Contest forecasts

A contest forecast is one probability per question of an outside forecasting
contest, combined from the predictors' committed merits forecasts. It is a
separate product from the canonical ledger: it is not a predictor, nothing in
this repository scores it, and no board, metric or release reads it. The
predict, evaluate and scoring lanes are unchanged by it.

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
- `match`: `clean` where Yes resolves exactly when the judgment is (un)disturbed;
  `approximate` where the two can come apart (a reversal on another ground, a
  narrow remand) and the reviewer accepts the binary as the forecast; `none`
  where no ledger forecast answers the question.
- `reviewed`: set once a person has read the wording and the resolution text
  against the case. Until then the row is a proposal and gets no number.

A question no ledger forecast answers stays in the file with `match: none`. It
is listed on the forecast with no number, never forced onto the binary. An
`approximate` question does get a number, and its row carries the match and the
mapping's note so the caveat travels with it.

Every question the contest has launched is a row, matched or not, so the
file's length is the count the contest's participation rule is measured
against.

A reviewed row also carries the contest's `resolution` text, since that is
where the treatment of a vacatur and remand, a dismissal or a partial reversal
is stated.

## The rule

The aggregation rule is `contest-mean-v1` (`fedcourtsai.contest.CONTEST_RULE`),
set before the first entry and not tuned on contest results:

1. Each SCOTUS predictor's forecast of a case is its newest run, by harness
   clock, on the latest merits moment it forecast. Moments are ordered by the
   day they opened, then by the stage progression (grant, briefed, argued). A
   late re-run of an earlier moment never replaces a later moment's cell.
2. The contest number is the unweighted mean of those probabilities across the
   predictors that hold one, taken on the question's Yes side.
3. A number needs at least two predictors.
4. The percentage to enter is that mean rounded half up to a whole percent on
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

The build reads `config/contest.yaml`, `config/predictors.yaml` and
`data/cases/`, and nothing from the contest site. Its inputs are forward cells,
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
| `resolved` | A merits outcome is committed for the case. |

Each row lists the cells its number came from: predictor, event, run, harness
clock, the cell's P(disturbed) and its `judgment` label, which shows a reviewer
where a predicted disposition (a vacatur and remand, say) and the question's
wording part ways. P(disturbed) counts a vacatur and remand as disturbed, and a
question asking for a stated holding may not. The file carries no clock of its own, so a
rebuild over an unchanged ledger and mapping reproduces it byte for byte, and
the commit that lands it is the record of when a number existed. A number is
committed before it is entered on the contest site, and entry there is by hand.

## The refresh and the entry routine

The `contest-forecast` job of `run-analytics` rebuilds the artifact twice a
day, after the day's predict rounds and again the next morning, and lands any
change on `main` as an unattended PR ([pipeline.md](pipeline.md)). So a number
moves when a predictor commits a new forecast of a mapped case: a new moment
(briefing, oral argument) or a re-run. The PR body is the refresh note, which
`--note-out` writes:

- the numbers that changed, each with its move in percentage points;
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
first rebuild after its reviewed row reaches `main`.

## Where the file sits

The file sits under `data/`, which a predict or evaluate cell's checkout
carries, and it lists each predictor's probability for cases that still have
moments to forecast. A cell forecasts independently of this project's other
forecasts under its prompt contract; the file is not among the paths the cell
workflows hide, which is also true of `metrics/big-cases.json`, where each
predictor's probability on every predicted event already sits.

The command also prints one line per number that differs from the file already
at the output path, with the change in percentage points, which is the note a
refresh carries.
