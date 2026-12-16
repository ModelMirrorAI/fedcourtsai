# Evaluation: gemini-baseline

Cert-stage cell (moment `response-requested`), forward mode. Outcome: petition **denied** on 2026-12-14, no noted dissent, no CVSG, two distributions in total.

## Scores

- `correct` = 1: predicted `denied`, actual `denied`.
- `brier_score` = (0.08 - 0)^2 = 0.0064.
- Base rate, skill and claim scores are the harness's; I wrote none of them. No votes are scored on a cert cell.

## Reasoning (`reasoning_quality` 0.85)

The strongest analysis of the three. It anchors on the frozen band's pooled prior-Term reached rate with the per-Term arithmetic shown, flags that the relist-0 terminal bucket understates a pending petition, and then does real work in the appendix. Its key finding is that neither the district court nor either Fifth Circuit opinion mentions *Kingsley*, from which it infers that the objective-standard argument was not pressed below. I checked the staged appendix: it contains no reference to *Kingsley*. The brief in opposition, filed six days after this prediction, made that its first counter-question and qualified immunity its second, in the order and in nearly the terms the rationale predicted. The point that a newly adopted objective standard could not be clearly established as of May 2020 is correct and is the opposition's own argument.

Deductions: the non-preservation inference is stated as fact ("raised the Kingsley circuit split only at the certiorari stage") when the candidate had only the opinions' silence, not the briefs below. It was right, but the confidence outran the evidence at the time. The upward move from the anchor to 8% is modest and reasoned. The split's case names and counts were taken from the petition and memory after retrieval was throttled, which it disclosed.

## Predicted reasoning (`predicted_reasoning_quality` 0.85)

Central claims: denial after the brief in opposition; the vehicle account (non-preservation plus the clearly-established prong) and that the opposition would rest on it; one more distribution followed by denial at the first post-response conference or after one relist; no CVSG; no separate writing.

All are borne out as far as the record can show. The vehicle forecast is the discriminating one: a reader of the pre-decision record could easily have missed the non-preservation point, and two candidates did. The record confirms the opposition made both arguments; it cannot confirm the Court denied because of them, since the order gives no reasons. The trajectory claim is hedged across two branches, which is what keeps this below the top anchor. Conditional-on-grant content earned neither credit nor penalty.

## Leakage

Forward cell, prediction made 2026-10-29. The log's results are outcome-only, so I graded calls on their queries. One CourtListener search used this case's caption and was throttled; one corpus query used its docket number and returned the then-pending row. Both predate any disposition by seven weeks and neither could have returned an outcome. `not_applicable`.
