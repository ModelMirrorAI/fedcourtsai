# Evaluation — claude-baseline

**Cell:** cert stage, forward mode. Outcome: petition **denied** on 2026-12-07 (standard basis, no noted dissent, no CVSG, two distributions in total).

## Scores

- `correct` = 1: predicted `denied`, actual `denied`.
- `brier_score` = (0.22 − 0)² = 0.0484.
- Segment base rate, skill and basis are the harness's to stamp; I leave them null. `vote_accuracy` is not scored on a cert cell. No semantic set is declared on a cert cell, so no `semantic_grades` block.

## Reasoning (`reasoning_quality` 0.74)

The most thorough rationale of the three. It starts from the frozen baseline-band anchor, identifies the Court's call for a response after waiver as the strongest signal the band does not see, and sets out an explicit decomposition (hold, GVR-after-hold, plenary grant, denial). The downward adjustments were the ones that mattered: interlocutory posture after a vacate-and-remand, a split assembled across unrelated valuation contexts, and a rate-court question that arises only in the Second Circuit. It was candid about degraded inputs (it had not read the decision below; the response-request grant rate was from general knowledge, not a statpack cut) and named its own swing variable.

What holds it below the top: the number was pushed above its peers mainly by the hold-for-RiseandShine theory, put at about 40 percent on the petitioner's own request for a hold. The Court denied at the first fully briefed conference, so that mechanism carried more weight than the outcome supports, and the candidate itself flagged that the grant family "drops toward 0.10" without it. The modal call was right and the probability was still a reasonable minority figure, but it was the least well calibrated of the three here.

## Predicted reasoning (`predicted_reasoning_quality` 0.8)

Central claims, as I read the document: denial more likely than not; a near-certain redistribution after the BIO and reply for a December 2026 or January 2027 conference; then either prompt denial at the first fully briefed conference or a hold (about 40 percent); no CVSG; no separate writing on denial. The docket bears these out: BIO Nov 2, reply Nov 16, distributed Nov 17 for the 12/4/2026 conference, denied Dec 7 with no invitation and no noted writing. The timing call was specific and correct. The document split its post-redistribution path between prompt denial and a substantial hold branch; the prompt denial happened, the hold did not, so that central claim held as a fork rather than as a commitment — which keeps it short of the top anchor. The grant-conditional content (question as written, Lakeridge ground, vacatur) never came into play and earns neither credit nor penalty.

## Leakage

Forward cell, predicted 2026-10-06, two months before resolution. Nothing in the log or prose shows this petition's disposition as already decided. It read another docket's event record in the repository (the related granted case) and disclosed it; that is pre-resolution context, not outcome material. `influenced_prediction` = `not_applicable`, `leakage_suspected` = false.

## Stakes

My own read is 0.3: real industry money and an appellate-standard question with some cross-context reach, but technical, with little public salience, and disposed of by a bare denial.
