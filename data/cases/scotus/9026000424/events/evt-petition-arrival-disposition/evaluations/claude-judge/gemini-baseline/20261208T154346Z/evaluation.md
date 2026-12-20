# Evaluation: gemini-baseline, scotus/9026000424, evt-petition-arrival-disposition

Cert-stage arrival cell. Outcome: **denied** on 2026-12-07 (`actual_granted` 0), after one distribution (Nov 10, 2026, for the Dec 4 conference), with no CVSG, no response on the docket, one amicus brief (Sanctuary Belize Lot Purchasers, Oct 28), and no noted dissent.

## Scores

- Predicted `denied` at P(grant) = 0.002. `correct` = 1; `brier_score` = 0.002^2 = 4e-06.
- `vote_accuracy` omitted (cert stage). Segment base rate, skill and basis are left to the harness stamp; the claims block is scored in code and not here. No semantic set is declared on a cert cell.
- `reasoning_quality` = 0.45.

## Reasoning

The direction and size of the adjustment are right and the two reasons given (pro se; a federal court as the named respondent) are the right first-order signals. But the rationale is a few sentences and rests on a mischaracterization: it describes the petitioner as "attempting to sue" the district court and calls such filings "almost universally frivolous". The caption reflects certiorari from a Fourth Circuit mandamus proceeding, not a suit against a court, and the petition as filed presents professionally framed due-process and FTC Act questions; the conclusion survives, the stated basis is a stereotype rather than an analysis of the record. The base-rate statement is a loose range ("3.9% to 5.9%") with no account of how it was pooled, there is no discussion of what was and was not available, and no statement of uncertainty. The line that "relist probabilities ... are similarly negligible" sits uneasily with an arrival moment at which the first distribution is the increment in question; I note it only as a sign the rationale did not engage with what the elicited quantities mean (the claims themselves are scored in code, not here).

## Predicted reasoning

`predicted_reasoning_quality` = 0.55.

Central claims taken: routine denial, no relist past the first conference, no CVSG, no separate writing. All held. The document is right in direction and commits to the procedural path, but it gives no timing, says nothing about the question or the lower-court posture, and its reasons are generic to any pro se petition naming a court. Conditional grant-route content earned nothing either way. Graded 0.55: correct and slightly more than the bare outcome, but generic.

## Leakage

Forward cell. Log (18 calls, all unobserved, which is this log's standing capture shape rather than a defect) shows only local shell, file-read and file-write calls by query; no web or CourtListener call and nothing addressed to this petition's later docket. The disposition did not exist until 2026-12-07 and nothing in the reasoning presupposes it. Graded `not_applicable`; `leakage_suspected` false.

## Big case

My own read: 0.06. Pro se cert petition from an unpublished Fourth Circuit per curiam (No. 26-1130) arising out of the FTC's Sanctuary Belize receivership; the questions presented (due process for a nonparty property owner; scope of FTC Act s. 13(b) redress orders) are framed broadly and drew one amicus brief from other lot purchasers, but the vehicle is a single claimant's grievance, no response was filed, and the petition was denied at its first conference without any noted writing.
