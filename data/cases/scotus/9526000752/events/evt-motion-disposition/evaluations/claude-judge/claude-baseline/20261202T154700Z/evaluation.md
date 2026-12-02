# Evaluation — claude-baseline

**Cell:** interim (stay application, arrival moment), forward mode. Outcome: application 26A752 denied by Justice Barrett alone on 2026-11-30; no response requested, no referral, no amicus. `interim_reading` is `denied`, `interim_granted` 0.

## Scores
- `correct` = 1: predicted `denied`, on the ungranted side with `interim_granted` = 0.
- `brier_score` = (0.005 − 0)² = 0.000025.
- `vote_accuracy` omitted (interim cell). The segment base rate, skill score and `base_rate_basis` are the harness's on an interim cell and are left null; `claim_scores` likewise.

## Reasoning (`reasoning_quality` 0.75)
Compact and sound. It anchors on the statpack interim pool and the private/unmarked cell, then explains why this application sits at the bottom of that cell: pro se, a routine IFP denial, a filing fee as the claimed harm, no cert-worthy question, and a counsel request built on applying the Criminal Rules to a civil sanction. It names its own limit (it did not see the Seventh Circuit orders' full text) and correctly leaves a possible moot dismissal unpriced because that would exit the scored set. The referral reasoning is the most distinctive part: it identifies renewal to a second Justice under Rule 22.4 as the realistic referral route and prices it at 5%.

Deductions: it worked from the application alone, with no check of the lower-court orders. The Rule 23.3 point is slightly overstated. The application does say the stay "will" be sought below "simultaneously" and asks for the Rule 23.3 exception (application text, line 377), but its appendix also contains an October 14 Seventh Circuit order denying a stay of the sanction, so relief on one of the two orders had been sought below. "I know of no instance" is assertion rather than evidence.

## Predicted reasoning (`predicted_reasoning_quality` 0.8)
Central claims: a solo denial by Barrett without opinion and with no partial grant; no response; no first-instance referral; timing of one to three weeks; no amicus or writing. All are borne out by the docket and `outcome.json`. The document is specific and commits cleanly, including a separate account of how a referral could still arise (renewal), which has not happened in the staged record. The calls are the expected path for this kind of application, so there is little a reader could have called otherwise, and the timing window is wide; that keeps it below the top anchor. The conditional "standard" paragraph earns neither credit nor penalty, since the order gives no reasons.

## Leakage
Forward cell, predicted four days before resolution. The fully captured log shows provisioned inputs, the statpack and corpus queries only. `influenced_prediction` = `not_applicable`.

## Big case
My read: 0.02. A pro se stay application over an appellate fee order and a $500 sanction in an unserved civil suit, denied in chambers without comment.
