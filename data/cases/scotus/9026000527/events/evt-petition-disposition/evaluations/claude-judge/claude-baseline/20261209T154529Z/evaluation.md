# Evaluation — claude-baseline

Cert-stage cell, forward mode. Outcome: petition **denied** on 2026-12-07 (one distribution, no CVSG, no noted dissent).

## Scores
- `correct` = 1 (`denied` predicted, `denied` realized).
- `brier_score` = (0.025 − 0)² = 0.000625.
- Segment base rate, skill and basis are the harness's to stamp; none written here. `vote_accuracy` omitted (cert stage). No `semantic_grades` (cert cell).

## Reasoning (`reasoning_quality` 0.65)
Short, accurate and sound. The docket state is right (waiver October 30, one distribution for December 4), the frozen reached-band anchor is used correctly and explained (it pools petitions that later drew a response request or relist, so a waived petition sits below it), and the downward adjustments are the right ones: waiver with no response requested, unpublished summary order, error-correction framing with no inter-circuit split, private fact-bound dispute. The offset for the Jim Beam / Levy argument is reasonable.

It is thin, though. By its own account the petition and appendix were read only in part, via grep and the opening pages, and it shows: no engagement with what B&B Hardware actually conditions preclusion on, no mention of the remand posture, and no notice of the full Court's earlier denial of the petitioner's stay application disclosed in the petition. The adjustment from 5.2% to 2.5% is asserted ("half the anchor") rather than reasoned. Nothing in it is wrong; it simply does less work than the record allowed. The candour about its own limits is a point in its favour.

## Predicted reasoning (`predicted_reasoning_quality` 0.7)
Central claims: denial at the December 4 conference on the first distribution (borne out — denied December 7 on the order list following that conference); no further distribution or call for a response (borne out); no CVSG (borne out); no separate writing (borne out). Conditional-on-grant content (QP1, summary route) earns nothing either way. All central claims held and the timing was specific and right. The document is terse and commits to the modal path for a waived petition, with little a competent reader could have called otherwise, so it sits a little below the 0.75 anchor.

## Leakage
Forward; the case was open when predicted (created 2026-11-05, resolved 2026-12-07). Fully captured log with only local reads and one corpus query unrelated to this petition's outcome. `not_applicable`.

## Big case
0.12 — private trademark-preclusion dispute, unpublished order below, bare denial.
