# Evaluation — gemini-baseline

Cert-stage cell, forward mode. Outcome: petition **denied** on 2026-12-07 (one distribution, no CVSG, no noted dissent).

## Scores
- `correct` = 1 (`denied` predicted, `denied` realized).
- `brier_score` = (0.008 − 0)² = 0.000064.
- Segment base rate, skill and basis are the harness's to stamp; none written here. `vote_accuracy` omitted (cert stage). No `semantic_grades` (cert cell).

## Reasoning (`reasoning_quality` 0.6)
The legal analysis is the most developed of the cell. It identifies the vehicle problems that plausibly explain the denial: an unpublished, non-precedential summary order; an interlocutory remand on which the petitioner can still prove confusion; error-correction framing rather than a circuit split; a waived response with no amici. Its best move is spotting, from the petition's own related-proceedings statement, that the full Court had already denied the petitioner's application to recall and stay the mandate (No. 26A263, denied October 5, 2026) — the petition confirms this — and reading that as a direct negative signal on cert-worthiness. The B&B Hardware discussion (materially-the-same-usages condition, Ginsburg concurrence) is accurate and on point. The very low 0.8% was well calibrated to the outcome.

What holds the grade down is factual reliability, not judgment:
- **Docket facts misstated.** It says the waiver was filed October 22 and the petition distributed for the **November 20** conference. The docket shows the waiver on October 30 and "DISTRIBUTED for Conference of 12/4/2026". (I hold only the decided-docket snapshot, not the 2026-11-05 one the candidate read, but these two entries predate that snapshot and nothing suggests they changed.)
- **Statpack figures do not match the build it was placed against.** I rebuilt the pack with `statpack-at` (build `eb2335247f8a`, matching the frozen `cert_anchor` digest; this is the build graded against, not the committed one). The candidate's "Relist-0 … 0.3%, n=9,854", "ca2 n=1,284 … 4.6%", and amicus cuts "0: n=1,731, 2.1%; 1: n=372, 15.1%; 2+: n=508, 31.1%" are not in it: that build shows relist-0 at 10,204 resolved (granted 1.3% + gvr 0.5%), ca2 at 2,082 resolved (granted 2.6% + gvr 2.4%), and zero-amicus at 11,109 resolved (2.0% + 1.8%). The frozen anchor itself (5.19%) is quoted correctly, and the direction of each adjustment is right, so the conclusion survives; the specific supporting numbers do not.

A sound, insightful analysis resting partly on figures and dates the record does not carry.

## Predicted reasoning (`predicted_reasoning_quality` 0.6)
Central claims: denial without a call for a response (borne out); denial at the **November 20 conference / November 23 order list** (not borne out — the petition was set for December 4 and denied December 7); no relist or redistribution (borne out); no CVSG (borne out); no separate writing (borne out). The conditional-on-grant content (question taken, summary route, merits ground) earns nothing either way. The document is specific, and its direction and procedural path held, but the one claim on which it committed beyond the modal path — the timing — failed because it misread the conference date, and the remaining calls are the modal path for a waived, once-distributed petition. Between the 0.5 and 0.75 anchors.

## Leakage
Forward; the case was open when predicted (created 2026-11-05, resolved 2026-12-07). The log's results are `outcome_only` throughout, so I graded on queries: caption searches for this case on CourtListener, corpus lookups of the prior stay application and a cited pending case, and B&B Hardware reads. Nothing outcome-revealing could exist yet. `not_applicable`.

## Big case
0.12 — private trademark-preclusion dispute, unpublished order below, bare denial.
