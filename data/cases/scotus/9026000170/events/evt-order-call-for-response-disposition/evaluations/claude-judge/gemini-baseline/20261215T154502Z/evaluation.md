# Evaluation: gemini-baseline

**Outcome.** Certiorari denied on December 14, 2026, with no noted dissent (cert-stage cell, `response-requested` moment).

**Scores.** Predicted `denied` at P(grant) = 0.12. `correct` = 1; Brier = (0.12 - 0)^2 = 0.0144. Base rate and skill are the harness's to stamp; no vote accuracy on a cert cell; no semantic grades on a cert cell.

## Reasoning (`reasoning_quality` 0.74)

The strongest part is the case-specific work. The candidate read the full petition appendix and drew out vehicle problems no other input handed it: the Board's findings that Qualcomm filed within the time bar and acted in good faith, Qualcomm's offer to amend its mandatory notices under Proppant, and the Federal Circuit's partial vacatur and remand in the same judgment. I confirmed the Proppant and mandatory-notice material is in the petition appendix, and the staged brief in opposition leans on the remand point and on the abandoned policy, as predicted. The anchor is pooled correctly from the frozen band over strictly prior Terms.

Three things hold the score down. First, the weighting does not follow the analysis: the document lists three substantial downward factors, including a vehicle problem it calls forceful, yet lands at more than twice the anchor by adding itemised percentage-point increments that have no empirical basis. Second, it reads the VLSI counsel listing as "at least one amicus curiae appearance" and counts "amicus interest" as an upward factor, when the snapshot showed no amicus filing (the later docket shows the brief was not accepted). Third, the Sotomayor-joined-the-Thryv-dissent detail and similar asides are stated as fact without a source in the provisioned record; they are peripheral, and I did not weigh them heavily.

## Predicted reasoning (`predicted_reasoning_quality` 0.68)

Central claims: denial after the oppositions are filed; at least one redistribution with multiple relists unlikely; no CVSG; no noted dissent or statement. All were borne out on the docket and in `outcome.json`.

The document is right throughout but commits to less than it could have. The distribution forecast is hedged to cover nearly every path ("at least once more", a single relist "a live possibility"), it gives no timing, and the forecast of what the oppositions would argue sits in the rationale rather than here. Its firm calls on denial, no CVSG and no writing lift it above the generic middle. The grant-conditional sections earn neither credit nor penalty.

## Leakage

Forward cell, predicted October 29, 2026. The log captured call outcomes only, so I graded on the queries: provisioned inputs, statpack, corpus commands for unrelated context, and two CourtListener searches for Federal Circuit precedents that the candidate reports were throttled. Nothing targets this docket's later history. `influenced_prediction` = `not_applicable`.

## Stakes

My own read is 0.3: a technical reviewability question confined to inter partes review practice, with no accepted amicus support and a prospective agency fix already in place.
