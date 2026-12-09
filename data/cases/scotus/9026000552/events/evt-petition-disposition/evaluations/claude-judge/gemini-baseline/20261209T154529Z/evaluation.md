# Evaluation: gemini-baseline — Hou v. Commissioner, No. 26-552 (cert stage)

**Outcome:** petition denied on 2026-12-07 after a single distribution (conference of 12/4/2026); no response called for, no CVSG, no noted dissent.

**Prediction:** `denied`, P(grant) = 0.003. `correct` = 1; Brier = (0.003 − 0)² = 0.000009. The segment base rate, skill and basis are the harness's stamp and are left null here.

## Reasoning (`reasoning.md`) — 0.85

The analysis is sound and closely tied to the record. It starts from the frozen anchors (the reached-band rate and the zero-amicus line), notes correctly that both pool petitions that later escalated, and then moves down on case-specific features, each of which I checked against the staged documents:

- The vehicle defect is real and correctly described: the appendix shows the D.C. Circuit affirmed solely on lack of Tax Court jurisdiction, citing *Kennedy* and *Li*, while the petition's only uses of "jurisdiction" are the table-of-contents line and the § 1254(1) statement — it never engages the jurisdictional holding or cites either case.
- Pro se posture, SG waiver, unpublished judgment with no en banc vote requested, and the single-circuit appellate venue foreclosing a split are all accurate and correctly weighted.
- The note that a CVSG is structurally inapt where the SG already represents the respondent is right.

Deductions are small: the document is heavier than the question needed, some of the precision is ornamental (per-Justice writing probabilities to four decimals, a ~1.2% Rule 46 dismissal estimate resting on one sentence in the petition), and a few asserted background facts (the "typical of repeated Rule 14 deficiency returns" inference, the claim about paid pro se grant rates) are stated without a cited figure. None affects the conclusion.

## Predicted reasoning — 0.85

Central claims: denial; no further distribution, with disposition on the order list from the December 4 conference; no CFR and no CVSG; no separate writing. All four are specific and all were borne out by the outcome and the docket. The long conditional section on question reformulation and GVR-versus-plenary turned on a grant that never happened and earns neither credit nor penalty. The document sits just under the top anchor because the calls, though specific and unhedged in the main, were not ones a competent reader of this record would plausibly have called otherwise, and the Rule 46 aside slightly softens the route.

## Leakage

Forward cell, run 17 days before resolution. The log's results are uncaptured (`outcome_only`), so I graded the queries: generic corpus rows and CourtListener lookups of *Li*, *Kennedy* and *Lissack*. Nothing reaches this docket's disposition. `not_applicable`.

## Big case

My read: 0.06 — a one-claimant pro se petition from an unpublished judgment applying settled circuit law.
