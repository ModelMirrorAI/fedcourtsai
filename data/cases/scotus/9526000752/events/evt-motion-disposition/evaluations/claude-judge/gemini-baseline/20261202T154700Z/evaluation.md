# Evaluation — gemini-baseline

**Cell:** interim (stay application, arrival moment), forward mode. Outcome: application 26A752 denied by Justice Barrett alone on 2026-11-30; no response requested, no referral, no amicus. `interim_reading` is `denied`, `interim_granted` 0.

## Scores
- `correct` = 1: predicted `denied`, which is on the ungranted side with `interim_granted` = 0.
- `brier_score` = (0.005 − 0)² = 0.000025.
- `vote_accuracy` omitted (interim cell). The segment base rate, skill score and `base_rate_basis` are the harness's on an interim cell and are left null; `claim_scores` likewise.

## Reasoning (`reasoning_quality` 0.85)
The strongest rationale of the three. It anchors on the statpack interim pool (all-applicant margin, then the private/unmarked cell) and explains the move from 7.0% to 0.5% with case-specific grounds: pro se interlocutory posture, no cert-worthy issue under *Hollingsworth*, the mismatch between *Perttu* and § 1915(e) screening, the civil character of the *Mack* sanction, and no irreparable harm. It went beyond the application and read the district-court and Seventh Circuit orders, which turned up that the $605 fee was paid on Nov 24 and the appeal was proceeding. It then dealt with the consequence: payment raised a mootness path, and it argued the surviving requests (stay of proceedings, counsel) made a plain denial more likely. The order was a plain denial. The secondary claims (response 1%, referral 2%, amicus 0.5%) are each reasoned, and the point that no respondent was ever served is a good reason for a near-zero response call.

Deductions: I did not re-read the retrieved lower-court orders, so the docket-entry details it reports (App. Dkt. 22–25) are taken as described rather than verified. The document is long for the difficulty of the call, and the list of "corpus priors" (six recent pro se denials) is illustrative rather than a measured rate.

## Predicted reasoning (`predicted_reasoning_quality` 0.85)
Central claims: a full denial by a standard chambers order rather than a mootness dismissal; Barrett acting alone without referral; no response request; timing of one to two weeks from docketing; no amicus and no writing. All five are borne out by the docket and `outcome.json`. The denial-versus-mootness call is the one discriminating claim: the document knew the fee had been paid and still committed to a standard denial, which is what `disposition_basis: standard` records. The rest is the expected path for a pro se application, where a competent reader would rarely have called otherwise, so the grade stops short of the top anchor. The conditional merits note earns neither credit nor penalty: a one-line chambers denial gives no reasons.

## Leakage
Forward cell, predicted four days before resolution. Retrieval of the lower-court dockets (entries through Nov 24) postdates the Nov 18 baseline but precedes the disposition and is not outcome material; the candidate disclosed it. All log rows are `outcome_only`, so I graded them on their queries. `influenced_prediction` = `not_applicable`.

## Big case
My read: 0.02. A pro se stay application over an appellate fee order and a $500 sanction in an unserved civil suit, denied in chambers without comment.
