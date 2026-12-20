# Evaluation — codex-baseline

**Cell:** cert stage, forward mode. Outcome: petition **denied** on 2026-12-07 (standard basis, no noted dissent, no CVSG, two distributions in total).

## Scores

- `correct` = 1: predicted `denied`, actual `denied`.
- `brier_score` = (0.18 − 0)² = 0.0324.
- Segment base rate, skill and basis are the harness's to stamp; I leave them null. `vote_accuracy` is not scored on a cert cell. No semantic set is declared on a cert cell, so no `semantic_grades` block.

## Reasoning (`reasoning_quality` 0.8)

Disciplined and well bounded. It pools the baseline-band reached rate from the statpack, distinguishes terminal-state relist buckets from transition probabilities (and correctly declines to read its redistribution forecast out of them), and lifts the anchor for the response request, the intelligible law/fact question and the amicus support. Its discounts are the strongest part and match how the case ended: the nine-circuit split is analogical rather than square, the petition itself concedes the Second Circuit described ultimate-rate review as reasonableness review, so the real dispute may be application of a settled mixed-question framework, and the remand leaves room for development below. It treated the RiseandShine hold as an unverified possibility rather than a driver. It was open about what it had not read (the decision below, the amicus brief) and about failed lookups. The adjustment from about 5 percent to 18 percent is admittedly qualitative, and 18 percent for a petition denied at its first full conference is still on the high side, which is what keeps this below the top.

## Predicted reasoning (`predicted_reasoning_quality` 0.92)

Central claims: denial after the requested opposition and a return to conference; exactly one further distribution expected (a second possible); an ordinary denial in December 2026 or January 2027; no CVSG; no separate writing. Every one is borne out on the docket: BIO Nov 2, reply Nov 16, one redistribution on Nov 17 for the 12/4/2026 conference, a bare denial on Dec 7, no invitation, no noted dissent. The document committed to a count and a window a reader could have been wrong about (a hold, a CVSG or repeated relists were all live alternatives) and got both. The grant-conditional framing and the 65/35 plenary-versus-summary split never came into play and earn neither credit nor penalty. Short of 1.0 only because the denial itself was the modal, base-rate-favoured call.

## Leakage

Forward cell, predicted 2026-10-06. Two web searches (unobserved rows) and one CourtListener citation lookup all target the Lakeridge precedent, not this petition; the candidate reports they returned nothing usable. No sign of the outcome in the log or prose. `influenced_prediction` = `not_applicable`, `leakage_suspected` = false.

## Stakes

My own read is 0.3: real industry money and an appellate-standard question with some cross-context reach, but technical, with little public salience, and disposed of by a bare denial.
