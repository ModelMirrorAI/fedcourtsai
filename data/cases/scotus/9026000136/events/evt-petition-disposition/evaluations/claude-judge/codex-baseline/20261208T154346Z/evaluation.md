# Evaluation — codex-baseline

Cert-stage cell, forward mode. Outcome: **denied** on 2026-12-07 (no further distribution, no CVSG, no noted dissent). Prediction: denied, P(grant) 0.18 → `correct` 1, Brier 0.0324. The segment base rate and skill are the harness's to stamp.

## Reasoning (`reasoning_quality` 0.6)

The legal analysis of the filings is careful and balanced: it identifies that the second distribution was a pre-conference reschedule, that the judgment below is a nonprecedential mandamus denial making the broad QP a poor vehicle, that the federal respondent opposes and cites four prior denials, and it avoids multiplying overlapping statpack cuts. The Mylan lookup was a reasonable way to firm up the jurisdiction-versus-entitlement distinction. The weakness is on the point that mattered most. The candidate rested a meaningful share of its grant mass on a companion-driven hold and GVR, yet expressly chose not to check the companions' current status and assumed "no grant or decision in either"; one of the two it named (No. 25-1230) had in fact been denied about two weeks before the prediction, as the corpus available to the cell would have shown. That left the estimate materially higher than the record supported (only a modest step below the band anchor) and the hold pathway overweighted. The call was right in direction and the caveats are honest, but the number was less well grounded than it could have been.

## Predicted reasoning (`predicted_reasoning_quality` 0.75)

Central claims: denial leaving the Federal Circuit's order in place; zero additional distributions with denial following the December 4 conference; an unsigned order with no separate writing; no CVSG. All borne out by the outcome and docket. The modal path was stated specifically (timing and conference), but the document hedged it heavily — 42% on a further distribution, 10% on a writing — and the remainder is conditional content on a grant that never came (narrowed question, 60/40 summary route), which earns neither credit nor penalty. Specific and correct on the modal line, less committed than the top anchor requires.

## Leakage

Forward cell; prediction made 2026-11-04. Three web-search rows are `unobserved`; graded on their queries, all target 2018–2020 precedents (Thryv, SAS Institute), not this petition. The captured CourtListener calls retrieve a 2021 Federal Circuit opinion. Nothing reaches this case's disposition. `not_applicable`.
