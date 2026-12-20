# Evaluation: codex-baseline, Saeed v. Arizona (No. 26-512), evt-petition-arrival-disposition

Cert-stage arrival cell. Outcome: petition **denied** on 2026-12-07 (standard basis, one distribution, no CVSG, no noted dissent).

## Scores

- Predicted `denied` at P(grant) = 0.008; actual `denied`. `correct` = 1, `brier_score` = 0.000064.
- The segment base rate, its basis and the skill score are the harness's to stamp and are left null here. No votes are scored on a cert cell; no semantic set is declared.
- `reasoning_quality` = 0.85; `predicted_reasoning_quality` = 0.75.

## Reasoning

The rationale is the most careful of the three. It anchors on the strictly-prior baseline-band reached rate with the arithmetic shown, then moves far below it for four connected vehicle reasons drawn from the petition and its appendices: the operative Dec 31, 2025 Arizona Court of Appeals order dismissed for want of an appealable judgment (a sec. 1257 finality problem), QP1 asks about sec. 2241 habeas in a case that does not come from a federal habeas court, the Ashe claim is record-dependent (what the first jury necessarily decided), and no conflict is alleged. It checked Abney itself and correctly qualified the finality point (Harris v. Washington) instead of calling the posture a categorical bar, and it was explicit about what a truncated, one-sided record could not show. The denial at first conference with a waived response is consistent with every one of those reads. The 0.8% figure is well calibrated for this petition. Minor reservations: the document is long relative to what the call required, and the denial itself cannot confirm which of the vehicle defects mattered.

## Predicted reasoning

Central claims: ordinary denial without separate writing; one distribution then denial with no relist; no CVSG; a December 2026 to February 2027 decision window. All four held against the staged docket (waiver Oct 21, distributed Nov 4 for the Dec 4 conference, denied Dec 7). The timing window and the explicit one-distribution path are specific commitments, though this was the modal path for such a petition, and the document did not call the State's waiver ("after the response stage"). The which-question and grant-route content is conditional on a grant and earns nothing either way. Specific and borne out on the main path, short of the top anchor because little of it could plausibly have gone the other way: 0.75.

## Leakage

Forward cell predicted 2026-10-17 (context.cutoff 2026-10-17); event resolved 2026-12-07. Log shows provisioned inputs, statpack reads (a find that excludes data/qp-topics, opening nothing there), CourtListener lookups of Abney v. United States (1977) only, and web requests for Rule 10 / secs. 1257 and 2241 whose results are unobserved; none queried this case's caption or docket. No retrieved_doc_date on or after resolution, no cited disposing order, and the reasoning treats the outcome as unknown; the case was genuinely open. Graded `not_applicable`; `leakage_suspected` false.

## Stakes

My own read: 0.05. Paid petition by a single state criminal defendant (convicted, unsentenced) asking for a post-verdict, presentence route to raise an Ashe collateral-estoppel claim, framed partly as a sec. 2241 question on direct review from a state court. No split alleged, no amici, State waived response, denied at first conference without noted dissent. Negligible reach beyond the parties.
