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
- `also_covers` (optional): other ledger cases the question also asks about,
  such as a consolidated case. The number is read from `case_id` alone.

A question no ledger forecast answers stays in the file with `match: none`. It
is listed on the forecast with no number, never forced onto the binary. An
`approximate` question gets a number once every predictor's forecast behind it
has a current reconciliation, and its row carries the match and the mapping's
note, which the reconciliation also reads.

The contest's `reconciler` block names the reconciliation's model, the output
cap of one call, the most calls one run makes and, optionally, the cap on each
forecast document sent. The file is maintainer-owned: a `reviewed` bit is the
maintainer's reading, and the file decides which model calls run unattended.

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

Each reading is one Messages API request with no tools. The model thinks
before it answers, at the depth `reconciler.effort` sets, and only its answer
is read. The request carries the prompt
(`.github/prompts/contest-reconcile.md`), the question's row (title, wording,
resolution text, the reviewed side and note) and one predictor's forecast (its
probability, judgment and disposition labels, stated propositions, and its two
documents). No other predictor's forecast is in the request, and nothing from
the contest site is. The response is two conditional probabilities and a short
rationale:

- `yes_given_disturbed`: P(the question resolves Yes | the judgment below is
  disturbed), as this forecast describes the case;
- `yes_given_undisturbed`: the same, given the judgment is left undisturbed.

A forecast that expects a vacatur and remand with no ruling on the question's
issue comes back with a low `yes_given_disturbed`, which is how a P(disturbed)
of 0.85 can become a P(Yes) far below it.

**What the reading is.** The two conditionals are themselves forecasts of how
the question resolves. They are drawn from the predictor's documents where
those speak to a path, and from the reconciling model's own reading where they
do not: what the resolution text means on a hard path, how much weight a path
the forecast never mentions deserves, and anything outside the forecast
altogether, such as the second case of a two-case question. The predictor's
probability is not the model's to change, but it only sets the weight between
the two conditionals, so its pull on the number is their difference. One
model, one prompt and one reviewer's note read all three predictors'
forecasts, so whatever the model brings is common to all three and the mean
does not average it out. The reconciliation is a second source of judgement
in the number, not a neutral translation, and the artifact shows its size:
each row carries every predictor's two conditionals and, beside the number,
what the mapped side alone would give.

A reading is also one sample. The request pins no sampling setting, so reading
the same forecast again can return somewhat different conditionals. A reading
is therefore made once per set of inputs and kept (below); how far a repeat
reading moves a number is one of the checks made before a first entry
(*Before the first entry*).

**What the harness writes.** A response becomes a reconciliation only if it
ended normally, is the JSON object asked for with exactly its three keys,
carries finite probabilities inside 0 to 1, has a rationale of one plain
paragraph with no markup, bracket, link or credential shape, and makes Yes
**strictly likelier on the reviewed side**: where the reviewer placed Yes on
the disturbed side, `yes_given_disturbed` must exceed `yes_given_undisturbed`,
and the reverse. A reading against that side has reversed the mapping, and
one with the two equal has taken the predictor's forecast out of the number;
either is the reviewer's call. The check bounds a reading's direction, not its
size: inside the reviewed side a reading can move a predictor's P(Yes)
anywhere between 0 and 1, and a forecast document carrying planted text is one
way it could. What stands against that is the artifact's side-by-side numbers,
the refresh note's list of every number the reconciliation moved, and entry
by hand.

Any other response is written to the same file as a **refusal**, with a reason
code and no prose, and, one kind aside (below), is not asked again: the
question shows `reconciliation-refused` and no number until a person reads the
row and changes the mapping, the note or the wording. A call that failed outright (an
HTTP error after its bounded retries) is written nowhere and is made again at
the next run.

One kind of refusal is asked for a second time before it stands: a response
that is not the object asked for, or whose values are in order and whose
rationale is off the contract. The harness has taken no position on such a
response's numbers, and a malformed one would otherwise hold a question
without a number until a person edited its row. The second ask is the same
request, made in the same run where the run's cap and clock allow and at the
next run otherwise; the row's `asks` counts the asks, on a reading written at
the second ask as on a refusal, and the run summary marks such a reading. A
second refusal is final. The values are judged before the rationale, so a
response wrong on both is refused on its values. A refusal on the reading's own values (against the
reviewed side, or no dependence on the judgment), on a credential shape, or on
a response that did not end normally is final at once and never asked again:
asking again there would be a search for the answer the harness accepts.

**When a reading is owed.** A reading or a refusal is keyed on a digest of the
prompt, the model id, the effort and output cap, and the request text, which holds the question's title,
wording, resolution text, side and note and the forecast's figures and two
documents (each cut at `reconciler.max_document_chars`, with the cut marked).
It is current while that digest matches what would be sent today. So a new
forecast by that predictor, an edit to one of those fields of the row, a
prompt edit, a model change or a change of effort or output cap each owe a new
reading; an `entries` addition
does not. A re-read can move a number with no new forecast behind it. The
file holds current rows only; a row for a superseded run is dropped at the
next write. Each row carries the token usage and estimated cost of the asks
behind it.

After a first entry, an edit to the prompt, the reconciler's model or a
question's note changes numbers under the same rule name. Such an edit says
why in its pull request and is never made in response to the contest's
standings or results. The forecast names the model and the prompt digest its
numbers were built under.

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
   listed as `reconciliation-owed`, or `reconciliation-refused` where a
   refusal is final, with no number rather than built from a mix of
   reconciled and unreconciled forecasts.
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
| `reconciliation-owed` | An `approximate` match where a predictor's newest forecast has no current reconciliation, a response refused once for its shape and owed its second ask included. |
| `reconciliation-refused` | One of those forecasts drew a final refusal; it waits for a person. |
| `resolved` | A merits outcome is committed for the case. |

Each row lists the cells its number came from: predictor, event, run, harness
clock, the cell's P(disturbed) and its `judgment` label, the two conditionals
it was carried through and the P(Yes) that gave. Beside `percent_yes` the row
carries `percent_yes_on_the_binary`, the number the mapped side alone would
give, so the size of each reconciliation is visible. `contest-forecast` also
prints one line per number that differs from the file already at the output
path, with the change in percentage points. The file carries no clock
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
mapped case (a new moment such as briefing or oral argument, or a re-run),
when a reviewed row, the prompt, the reconciler's model or the predictor
roster changes, or when a reading is made again for one of those reasons.
A contest question starts no predict round of its own: a mapped case is
forecast at the moments every case is, and the contest reads what those
rounds commit.
Where the reconcile job hands nothing off, the build uses the committed
readings; a question whose reading is still owed carries no number until a
later run makes it. The PR body is the refresh note, which `--note-out`
writes:

- the numbers that changed, each with its move in percentage points;
- the numbers the reconciliation moved by a whole point or more, each beside
  what the mapped side alone would give, and any question with no number
  because a reading is owed or was refused;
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

Which questions the contest has launched is known only from that mapping,
since nothing here reads the contest site: a person reads it for new questions
and records the day in the contest's `questions_read_on`. With that set, the
note lists the pending merits cases that no question asks about (by `case_id`
or `also_covers`), newest first, by case id and opening day, and marks those
opened after that day. A case is pending from its first committed merits event until one holds
an outcome. The list says where to look on the contest site. It is never a
count of what the contest launched, which can ask about any pending case,
however old.

## What the reconciliation costs

A request is sent once per predictor per `approximate` question, and again
only when one of its inputs changes, the call failed outright, or the response
was refused for its shape and is owed its one second ask. A request is
the prompt and one forecast: over the first eighteen mapped questions the request
text runs from about four to about thirty-three thousand characters, ten
thousand at the median, beside a prompt of about five thousand. A response is
a few hundred tokens of answer after the model's thinking, which is billed as
output and counts toward the cap. A first run over twenty `approximate`
questions and three predictors is 60 calls before any second ask. One run is bounded by `reconciler.max_calls`
calls, each of at most two documents of `reconciler.max_document_chars` and
`reconciler.max_output_tokens` of output, and by the command's time budget.
`contest-reconcile --dry-run` lists what is owed without a credential.

This spend runs twice a day behind no hold. A written row or refusal carries
its asks' usage and estimated cost; a failed call's cost is in the reconcile
job's run summary alone. No budget, backstop, spend board or off-ledger record
counts any of it ([budget.md](budget.md)).

## Before the first entry

Until each of these has run, with its result on the tracking issue, a number
built from a reconciliation is unverified:

- a rehearsal of the lane on the reviewed questions
  (`gh workflow run run-analytics.yml --ref staging -f mode=contest-forecast`),
  and a person's read of every rationale it writes;
- the spread of repeat readings: several readings of the same request, and the
  range of the percentage they give;
- anchors: a question that is clean in substance, run as `approximate`, comes
  back near 1 and 0, and a forecast that states its path weights comes back
  with conditionals that match them;
- invariance: the same forecast text with its probability changed returns the
  same conditionals;
- the share of responses refused, by reason.

## Where the files sit

Both files sit under `data/`, which a predict or evaluate cell's checkout
carries. The forecast lists each predictor's probability for cases that still
have moments to forecast, which is also true of `metrics/big-cases.json`. The
reconciliations file carries more than that board does: for each predictor, a
short model-written rationale describing how that predictor's forecast
expects the case to come out, which is derived from the prediction documents
the cell workflows hide from one another. A cell forecasts independently of
this project's other forecasts under its prompt contract, and that contract
and the logged-tool-call audit are all that stand between a later-moment cell
and these files: `data/contest/` is not among the paths the cell workflows
hide.
