# Evaluation — codex-baseline

**Cell:** interim (stay application, arrival moment), forward mode. Outcome: application 26A752 denied by Justice Barrett alone on 2026-11-30; no response requested, no referral, no amicus. `interim_reading` is `denied`, `interim_granted` 0.

## Scores
- `correct` = 1: predicted `denied`, on the ungranted side with `interim_granted` = 0.
- `brier_score` = (0.005 − 0)² = 0.000025.
- `vote_accuracy` omitted (interim cell). The segment base rate, skill score and `base_rate_basis` are the harness's on an interim cell and are left null; `claim_scores` likewise.

## Reasoning (`reasoning_quality` 0.75)
A balanced and accurate reading of the record. It anchors on the statpack interim pool and the private/unmarked cell, and it checked the application's OCR-derived facts against the district-court and Seventh Circuit orders with citations. It gives the applicant's best point a fair hearing (the Seventh Circuit's fee order did not address the separate no-notice sanctions argument) and then explains why it still fails under *Hollingsworth*: the independent pleading ground survives, the filing bar permits appeals, the panel kept discretion to recruit counsel, and the criminal-counsel theory depends on recharacterising a civil sanction. It reads the Rule 23.3 posture more precisely than the other candidates, separating the sanction stay (sought below, Appendix C) from the fee order (simultaneous).

Deductions: the step from 7.0% to 0.5% is asserted rather than argued; "the remaining reduction reflects the orders he wants stayed" carries most of the adjustment in one sentence. The 7% referral figure rests on "the sanctions issue leaves some chance" with no mechanism named, and it does not consider the mootness path or whether the fee deadline would pass before action.

## Predicted reasoning (`predicted_reasoning_quality` 0.75)
Central claims: denial by Barrett in a short order; within about two weeks of submission; on the papers with no response or referral; no amicus or writing; the fee and counsel questions left with the Seventh Circuit. The first four are borne out, and the two-week timing window was the tightest of the three and held (13 days). The fifth is unresolved: the order gives no reasons. The document is brief and commits clearly, but it adds little beyond the disposition and the ladder, and these were the expected calls, so it sits at the 0.75 anchor rather than above it.

## Leakage
Forward cell, predicted four days before resolution. CourtListener searches were filtered to entries before Nov 17 and target the lower-court orders. Uncaptured rows are graded on their queries. `influenced_prediction` = `not_applicable`.

## Big case
My read: 0.02. A pro se stay application over an appellate fee order and a $500 sanction in an unserved civil suit, denied in chambers without comment.
