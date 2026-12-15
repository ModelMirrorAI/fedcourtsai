# Evaluation: codex-baseline

Cert-stage cell (moment `response-requested`), forward mode. Outcome: petition **denied** on 2026-12-14, no noted dissent, no CVSG, two distributions in total.

## Scores

- `correct` = 1: predicted `denied`, actual `denied`.
- `brier_score` = (0.14 - 0)^2 = 0.0196.
- Base rate, skill and claim scores are the harness's; I wrote none of them. No votes are scored on a cert cell.

## Reasoning (`reasoning_quality` 0.72)

The rationale is careful and sound. It pools the frozen band's prior-Term reached rate from the committed pack, explicitly declines to treat terminal relist/CVSG/amicus cuts as forward hazards, and separates what the response request shows (a low-threshold signal) from what it does not (four votes). Its main downward factor, that qualified immunity supplies a judgment-preserving alternative ground through the district court and Judge Wiener's concurrence, is exactly the point the brief in opposition later pressed. It is also disciplined about limits: no inference about an unfiled opposition, retrieval failures stated plainly.

Two things hold the grade down. It did not notice that neither opinion below mentions *Kingsley* at all, which signalled the non-preservation problem the opposition led with; the appendix it read contains no reference to the case. And with two acknowledged vehicle obstacles (immunity, fact-bound knowledge dispute) it still nearly tripled the anchor to 14%, the highest grant probability of the three, on a response request it had itself called a weak signal. The direction was right; the size of the upward move was not well supported by its own analysis.

## Predicted reasoning (`predicted_reasoning_quality` 0.75)

Central claims: denial after the response; one further distribution with disposition in late 2026 or early 2027 and no modal relist; no CVSG; no separate writing; qualified immunity as the standing obstacle. The first four are borne out by the docket and outcome. The fifth is unresolved as to the Court's reasons, since the order is unexplained.

The document is right throughout but less committed than it could have been: the timing window is wide, the relist path is left open in both directions, and it does not forecast what the response would argue. Specific enough to sit above the generic middle, not specific enough for the top. Conditional-on-grant content (question taken as presented, plenary over summary) earned neither credit nor penalty.

## Leakage

Forward cell, prediction made 2026-10-29, well before resolution. Nothing in the log or prose shows this case's disposition; retrieval was limited to a precedent lookup that returned nothing usable. `not_applicable`.
