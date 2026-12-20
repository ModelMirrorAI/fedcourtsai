# Evaluation — claude-baseline

**Cell:** cert stage, `response-requested` moment, forward mode. Outcome: petition **denied** on 2026-12-07 (two distributions, no CVSG, no noted dissent).

## Scores
- `correct` = 1 (predicted `denied`, actual `denied`).
- `brier_score` = (0.08 − 0)² = 0.0064.
- Segment base rate, skill and basis are the harness's; left null. No votes scored on a cert cell.

## Reasoning (`reasoning_quality` 0.65)
A compact, accurate rationale. The anchor is right: checked against the statpack build in force when the candidate ran (`statpack-at`, build 7bcde3b105cb), the sal-v4 baseline `reached` figures are 4.0–5.9% per Term on n≈1,200–1,740, as stated, and the relist-bucket-1 figure (8.5% + 5.2%) matches and is properly treated as a terminal shape check. The docket recitation is accurate. The response request is treated as a modest, explicitly judgmental lift. The amicus coalition is handled honestly (counsel listed, no dated filing before the cutoff, light weight).

The vehicle analysis is correct in direction — fact-bound single-child LRE placement, clear-error review, no crisp split on the question actually presented, the petition's developed split being about LRE tests rather than the QP — and those points track the opposition later filed. But it is thinner than it could have been: it missed the Seventh Circuit's express waiver holding on the admission challenge, which the appendix it read contains and which became the respondents' lead argument. Some makeweights (regional counsel, "moot-adjacent") add little. The 8% number is reasonable for a called-for-response baseline petition.

## Predicted reasoning (`predicted_reasoning_quality` 0.7)
Central claims: denial; redistribution then denial at the first post-response conference with no further relist; a November conference; no CVSG; no separate writing. Disposition and path were borne out and the first-conference call is specific. The November timing missed (a response extension pushed it to the December 4 conference) — a secondary detail. The document gives no ground for the denial beyond the bare outcome, which keeps it short of the more specific anchor. Conditional-on-grant content earned neither credit nor penalty.

## Leakage
Forward; the case was open when predicted. Fully captured log shows only provisioned inputs, the statpack and generic corpus queries. `not_applicable`.
