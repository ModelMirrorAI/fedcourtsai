# Evaluation: codex-baseline, scotus/9026000424, evt-petition-arrival-disposition

Cert-stage arrival cell. Outcome: **denied** on 2026-12-07 (`actual_granted` 0), after one distribution (Nov 10, 2026, for the Dec 4 conference), with no CVSG, no response on the docket, one amicus brief (Sanctuary Belize Lot Purchasers, Oct 28), and no noted dissent.

## Scores

- Predicted `denied` at P(grant) = 0.01. `correct` = 1; `brier_score` = 0.01^2 = 0.0001.
- `vote_accuracy` omitted (cert stage). Segment base rate, skill and basis are left to the harness stamp; the claims block is scored in code and not here. No semantic set is declared on a cert cell.
- `reasoning_quality` = 0.72.

## Reasoning

A careful, well-disciplined rationale on a thin record. It identifies the right anchor (the private class's baseline reached rate, not a terminal or zero-relist bucket), shows the pooling arithmetic, and is explicit that the move from about 5% to 1% is a judgemental pro se / procedural-grievance discount rather than a measured rate. It separates what the snapshot establishes from what it only suggests, and it correctly reads `relist-increment` at arrival as the first distribution.

What holds it below the top: it did not get to the lower-court posture. It says the district-court caption "does not establish mandamus", which is true as a matter of inference but the mandamus posture was discoverable and is the main reason this petition was hopeless; one bounded opinion search came back empty and the inquiry stopped there. The result is a sound but generic discount with more hedging than analysis, and a slightly higher number than the facts warranted. The conditional call favouring plenary review over a summary route is weakly reasoned ("the legal question is unknown"), though nothing in the outcome tests it.

## Predicted reasoning

`predicted_reasoning_quality` = 0.75.

Central claims taken: denial without writing, one distribution and no relist, the timing window, no CVSG. All four held on the staged docket and outcome. The document committed to concrete items (one distribution total, a November-to-January window, explicit small probabilities for CVSG and separate writing), so it is more than a bare outcome call, but the window is wide and it expressly declined to say anything about the question or the lower-court posture because it had not seen them. Conditional grant-route content earned nothing either way. Graded 0.75: specific on procedure and borne out, less discriminating than a forecast that engaged the case.

## Leakage

Forward cell. Log (29 calls; 26 captured, 3 web-search rows unobserved) shows one CourtListener opinion search for the Fourth Circuit number bounded before 2026-09-29 and three web-search rows whose queries target the Court's Rule 10 / rules-guidance page, not this case. Graded on their queries, none seeks this petition's disposition, which did not exist until 2026-12-07. Nothing in the reasoning presupposes the result. Graded `not_applicable`; `leakage_suspected` false.

## Big case

My own read: 0.06. Pro se cert petition from an unpublished Fourth Circuit per curiam (No. 26-1130) arising out of the FTC's Sanctuary Belize receivership; the questions presented (due process for a nonparty property owner; scope of FTC Act s. 13(b) redress orders) are framed broadly and drew one amicus brief from other lot purchasers, but the vehicle is a single claimant's grievance, no response was filed, and the petition was denied at its first conference without any noted writing.
