# Evaluation: codex-baseline

Cert-stage cell, forward mode. Outcome: petition denied on 2026-12-07 after one post-response conference, no CVSG, no noted dissent.

## Result

The candidate predicted `denied` at P(grant) 0.16. Correct label; Brier (0.16 - 0)^2 = 0.0256, the weakest of the three on this cell. Base rate and skill are stamped by the harness.

## Reasoning (0.70)

The analysis is careful about its information set and its anchor: it pools the baseline band's risk-set figures from the statpack's own fields, explains why it does not substitute the terminal or zero-relist rates, and refuses to read a silent relist into the elapsed September conference. It tests the petition against the Fifth Circuit appendix rather than taking the split on faith, identifying the unpublished disposition, the Sprint threshold category, possible forfeiture of the Commerce Clause argument, and the imperfect fit of Harper and the Tenth Circuit case. Those are good reasons for denial.

The weakness is the step from that analysis to the number. Having listed more and weightier reasons against review than for it, it still more than triples the anchor to 0.16 and describes the move as judgmental. It also chose not to look at the companion petition's posture or at intervening circuit decisions on the same Pennsylvania proceeding, which was the most informative forward signal available for an open case; a forward cell's retrieval is unrestricted, so that restraint cost information without buying integrity. The result is a well-argued rationale whose conclusion sits higher than its own reasoning supports.

## Predicted reasoning (0.68)

Central claims: deny without separate writing, one additional distribution that is administrative rather than a substantive relist, no CVSG, disposition in late 2026 or early 2027. All held. The distinction between recirculation and relist was exactly what the docket then showed (one redistribution on Nov 17, denial at the 12/4 conference). The timing window is right but wide enough that it commits to little. The stated reason for denial (an unclean conflict in an unpublished case) cannot be checked against an unexplained order. The question-formulation and summary-route content is conditional on a grant that did not happen.

Specific and borne out on the procedural path, but hedged throughout with "most likely" and "probably" and a possible further distribution left open, so it sits a little below the 0.75 anchor.

## Leakage

Forward; the case was open when predicted. The uncaptured rows are web searches for older general precedent (Sprint, Harper), graded on their queries. Local reads were the record, the petition and the statpack; one `find` excluded `data/qp-topics` by path and opened nothing there. The candidate disclosed that a companion-case search hit surfaced and went unopened. `not_applicable`.

## Big case

My read is 0.30: a procedural Younger question with practitioner interest, an unpublished decision below, no amicus on this docket, and a quiet denial.
