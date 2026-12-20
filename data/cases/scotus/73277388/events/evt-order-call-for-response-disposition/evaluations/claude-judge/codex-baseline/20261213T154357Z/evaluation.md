# Evaluation — codex-baseline

**Cell:** scotus/73277388, `evt-order-call-for-response-disposition` (stage `cert`, moment `response-requested`). Outcome: `dismissed` (Rule 46 stipulated dismissal, 2026-12-10), `actual_granted` 0.

## Scores
- `correct` = 0: predicted `denied`, actual `dismissed`. Exact label match is the rule; neither cert exception applies.
- `brier_score` = (0.24 − 0)² = 0.0576.
- `vote_accuracy` omitted (cert stage). Segment base rate, skill and basis are the harness's; left null.
- No `semantic_grades` (cert cell, no declared semantic set).

## Reasoning quality — 0.5
Methodologically the most careful document in the cell: it computes the band anchor from the pack's counts rather than rounded percentages, distinguishes terminal cuts from forward hazards, declines to treat the one-amicus bucket as an independent multiplier, discounts the petitioner's own characterisation of the split, and reads the appendix closely (footnote preservation of the preemption point, untimely rehearing, choice-of-law issues). But the care does not reach the conclusion. The move from the anchor to 24% — the highest in the cell — is conceded to be an unfitted judgement call, and it sits awkwardly beside the long list of offsets the document itself assembles. The rationale never considers a non-merits exit (settlement / Rule 46), which in a single-plaintiff consumer arbitration dispute with an aligned co-defendant was a live path and is how the case ended. It treats the companion *Johnson* petition as a possible lead vehicle while choosing not to look up its status. Disclosure of degraded retrieval is thorough.

## Predicted reasoning — 0.3
Central claims: (1) denial after the requested response — not borne out on route or label (no response was filed; Rule 46 dismissal), no-grant direction held; (2) 99% redistribution, modal path one further distribution then denial — failed (distribution count stayed at 1); (3) action in early 2026 "absent extensions or a hold" — the condition failed; the hedge named extensions but forecast neither them nor a settlement; (4) no CVSG — borne out, low-discrimination. The conditional merits and summary-route content earns neither credit nor penalty. Right in direction only, with the specific procedural path failing; slightly above the 0.25 anchor for the no-grant direction, the no-CVSG call and the extensions caveat.

## Leakage
Forward cell; the docket confirms the case was open at prediction time. Captured document dates are 2025-03-24 and 2016-07-06. Three web-search rows are `unobserved` and graded on their queries, which target precedent (*Kindred Nursing*, *Noohi*), not this docket. No own-case outcome material surfaced. `influenced_prediction` = `not_applicable`.

## Big case — 0.25
Sectoral FAA-preemption question on an unpublished affirmance; ended by private stipulation.
