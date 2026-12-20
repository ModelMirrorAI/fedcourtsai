# Evaluation — claude-baseline

**Cell:** scotus/9026000529, `evt-petition-disposition` (stage `cert`, forward). Outcome: petition **denied** on 2026-12-07 after a single distribution, no CVSG, no noted dissent.

## Scores

- `correct` = 1: predicted `denied`, actual `denied`.
- `brier_score` = (0.005 − 0)² = 0.000025.
- `vote_accuracy` omitted (cert cell). Segment base rate, skill, basis and `claim_scores` are the harness's and are left unset; no `semantic_grades` (cert cell, no declared semantic set).

## Reasoning quality — 0.70

A short rationale that identifies the right drivers in the right order and says nothing I found to be wrong.

- It starts from the frozen risk-set anchor and correctly notes that this population includes petitions that later draw a response request, relist or CVSG, contrasting it with the much lower terminal-baseline and relist-0 figures.
- It leads with the decisive point: the government waived, the petition went to conference on the waiver, and the Court essentially never grants without first calling for a response. It then adds the fact-bound error-correction character of the question, the absence of a split, the lack of any CAAF opinion, and no amici. That ordering matches what actually mattered.
- It is candid about its limits: it skimmed rather than read the truncated appendix, took the NMCCA ruling from the petition's description, and says the military-posture discount is judgment rather than a committed rate.

The cost of that brevity is depth. It did not engage the NMCCA's actual reasoning (its own Rule 403 analysis resting on remoteness) or with *Holmes*' distinction between categorical rules and case-specific balancing, and its gloss of the NMCCA holding as a "harmlessness-style judgment" is loose — the petition and appendix frame it as relevance/Rule 403, not harmlessness. The final "roughly a tenth of the anchor" is asserted rather than derived. For a petition this clear, the thin legal analysis cost nothing, but it is why this sits below the most thorough rationale.

## Predicted reasoning — 0.80

Central claims: denial on the December 7, 2026 order list following the December 4 conference; disposal at first conference with no further distribution or response call; no CVSG; unsigned denial with no noted dissent or statement. Every one was borne out, and the document states each flatly rather than as a probability, including the order-list date. That is the most committed of the three forecasts. It stays short of the top anchor because the path it called is the overwhelmingly ordinary one for a waived baseline petition, so there was little a competent reader would have called differently. The grant-conditional content is unresolved and earns neither credit nor penalty.

## Leakage

Forward cell, predicted 2026-11-14, resolved 2026-12-07. The log is fully captured and shows only provisioned-record reads, statpack greps and generic corpus queries; no CourtListener or web calls and no `data/qp-topics/` read. `influenced_prediction` = `not_applicable`.

## Big case

Own read 0.08: fact-bound evidentiary dispute in one court-martial, denied without comment.
