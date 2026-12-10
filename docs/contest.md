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

A question with no clean match stays in the file with `match: none`. It is
listed on the forecast with no number, never forced onto the binary.

## The rule

The aggregation rule is `contest-mean-v1` (`fedcourtsai.contest.CONTEST_RULE`),
fixed before the first entry and not tuned on contest results:

1. Each SCOTUS predictor's forecast of a case is its newest run, by harness
   clock, on the latest-opened merits moment it forecast. A late re-run of an
   earlier moment never replaces a later moment's cell.
2. The contest number is the unweighted mean of those probabilities across the
   predictors that hold one, taken on the question's Yes side.
3. A number needs at least two predictors.
4. The percentage to enter is that mean rounded half up to a whole percent and
   held inside 1 to 99, so rounding never turns an uncertain mean into a
   certain entry. Nothing else moves a number toward either end.

A change to any part of the rule is a new rule name, and the artifact carries
the name it was built under.

The build reads `config/contest.yaml`, `config/predictors.yaml` and
`data/cases/`. It reads nothing from the contest site, so neither the crowd
forecast nor any other participant's forecast can reach a number.

## The artifact

`fedcourts contest-forecast --contest scotusblog-2026` writes
`data/contest/scotusblog-2026/contest-forecast.json`
(`schemas/contest_forecast.schema.json`). Each question's row carries a
`status`:

| Status | Meaning |
| --- | --- |
| `forecast` | A number to enter: `probability_yes` and `percent_yes`. |
| `unreviewed` | The mapping awaits its hand review. |
| `unmapped` | Reviewed, with no clean match on the ledger. |
| `too-few-forecasts` | Fewer than two predictors hold a merits forecast of the case. |
| `resolved` | A merits outcome is committed for the case. |

Each row lists the cells its number came from: predictor, event, run, harness
clock, the cell's P(disturbed) and its `judgment` label, which shows a reviewer
where a predicted disposition (a vacatur and remand, say) and the question's
wording part ways. The file carries no clock of its own, so a
rebuild over an unchanged ledger and mapping reproduces it byte for byte, and
the commit that lands it is the record of when a number existed. A number is
committed before it is entered on the contest site, and entry there is by hand.

The command also prints one line per number that differs from the file already
at the output path, with the change in percentage points, which is the note a
refresh carries.
