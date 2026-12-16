# Related work

Several groups measure language models against judicial decisions. This page
says what each one measures and how this ledger differs, and then what the
ledger holds that another group could read instead of building. It names
published work and public projects only, and each row says what the work's
own page, its abstract or a published summary of it says, no more: a detail
that could not be confirmed is marked so or left out.

## Who measures what

| Work | What it measures | Prospective? | Unit | Court | How this ledger differs |
|---|---|---|---|---|---|
| Stillwell & Harrington, *Predicting the Court: Evaluating Large Language Models as Forecasters of Supreme Court Decisions* (SSRN 7096518, 2026) | Four language models as predictors of 58 argued OT2025 cases, read against the Court's ordinary ideological alignment | Not confirmed here | Outcome and Justice-level vote | Supreme Court, merits | The same question at the vote level. [merits-alignment-baseline.md](merits-alignment-baseline.md) builds its floors on the paper's finding. This ledger's forward cells add a public record committed before each decision, more than one moment per case, and the cert and interim stages |
| [LegalForecastBench](https://www.legalforecastbench.org/) (LegalForecast-MTD) | Models given the briefs a federal judge had estimate the probability the judge dismissed each challenged claim; scored by Brier per claim and defendant | No: rulings already issued. The project says its design reduces a defined leakage path and does not prove zero contamination | Outcome, per claim and defendant | Federal district courts, motions to dismiss | Trial-level and retrospective, where this ledger's counted Supreme Court record is forward. The ledger's district-court slice ([trial-stage.md](trial-stage.md)) forecasts pending motions on a short list of cases and publishes no skill figure |
| Posner & Saran, [*Judge AI: Assessing Large Language Models in Judicial Decision-Making*](https://papers.ssrn.com/abstract=5098708) (2025), and their follow-up *Silicon Formalism: Rules, Standards, and Judge AI* | A language model deciding a designed case from an experiment first run on federal judges, with the defendant's sympathy and the lower court's adherence to precedent varied | Not a forecast | A decision on a designed case | None: a hypothetical case | A controlled experiment about how a model decides, not a record of what a court then did. Nothing here is pending, so nothing resolves |
| The Economist's SCOTUSbot, with its forecasting challenge on Good Judgment Open | An AI tool's forecasts of Supreme Court rulings, set beside human forecasters in a public challenge | Yes | Rulings; what else it forecasts is not confirmed here | Supreme Court | A public reference point on the outcome axis. This ledger commits its forecasts to a public repository with the process that made them, and forecasts below the outcome |
| [SCOTUSblog's forecast contest](https://www.scotusblog.com/2026/09/announcing-our-first-scotus-forecast-contest/), with Good Judgment Inc. (2026–27) | A human crowd's yes-or-no forecasts of the Term's major cases, updated until each is decided; Good Judgment compares the crowd's accuracy with AI models on several cases | Yes | Outcome | Supreme Court, merits | The human crowd on the outcome axis. [contest.md](contest.md) maps its questions to ledger cases; the project's entry is combined from the predictors' committed forecasts |
| Stanford RegLab, *There's No Free Benchmark: An Institutional View of Legal AI Benchmarking* | How legal AI benchmarks are built, funded and governed, and how they can be captured | Not a forecast | Institutional design | None | Not a measurement of models on decisions. It bears on who should hold a record like this one |

Two kinds of work are deliberately absent. Benchmarks of lawyer tasks
(drafting, research, review) measure lawyer work, not judicial decisions.
The pre-language-model line of Supreme Court prediction (Katz, Bommarito &
Blackman's *A general approach for predicting the behavior of the Supreme
Court of the United States*, 2017, and the fantasy-league crowd forecasts
of the same years) is the background every row above stands on, and is model
fitting on past Terms or crowd forecasting rather than a language model
reading the case.

## What the ledger adds

Most of these are closer to complements than to rivals. Published studies and
public crowds mostly cover the **outcome**: whether the Court affirms or reverses.
Few hold a prospective, timestamped record below it. This ledger does:

- **Per-Justice vote forecasts**, committed before the decision on a
  forward cell, with the commit as the timestamp
  ([decision-model.md](decision-model.md)).
- **Authorship forecasts**: who writes for the Court, and who writes
  separately ([outcome-decomposition.md](outcome-decomposition.md), *The
  authorship claims*).
- **A forecast of the Court's reasoning** on every live cell,
  `predicted_reasoning.md`, kept apart from the predictor's justification of
  its own number ([predicted-artifacts.md](predicted-artifacts.md)).
- **The alignment baselines registered on the same cases**, so a vote figure
  is read beside the floor a lay reader could reach without the case
  ([merits-alignment-baseline.md](merits-alignment-baseline.md)).
- **The side codes**: which side of each granted case is the conservative
  one. Each code is stamped with its mode, forward or replay, and a
  contamination-risk flag, and the clean subset (forward, soon after the
  grant, before argument) is derived from those. Most codes today are not
  clean.
- **More than one moment per case**, each its own frozen record: the cert
  stage, the interim docket, and the merits moments from grant to argument.
- **The pre-registration record**, [freeze-record.md](freeze-record.md),
  which dates every change to what a forecast is conditioned on or scored
  against.

The forecasts are committed; the vote, authorship and baseline figures are
scored as merits outcomes resolve, and
[release-ot2026-merits.md](release-ot2026-merits.md) says what the
end-of-Term release will state from them. A release's dataset export carries
the predictions and gradings as tables with the reasoning text
([cli.md](cli.md), `export`). The side codes and the freeze record are files
in the repository at the release's commit.

## What the project would gain

Stated as what is missing, not as an invitation:

- a second, independent coder for the side codes, which a single coder
  produces today;
- an independent source for votes and authorship, to check the opinions
  record the merits outcomes will be stamped from;
- a reading of the reasoning grades by people who study opinions, since a
  grade is a judge model's reading of a forecast against an opinion.

## What the evidence bears on

The record measures how far model analysis of the Court's hardest cases
tracks what the Court then does. That bears on how much weight AI assistance
deserves on hard appellate questions. It is not a claim that a model could
or should decide a case, and it does not transfer to trial-level work, where
the task is finding facts.
