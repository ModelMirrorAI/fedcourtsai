# Evaluation — gemini-baseline

**Outcome:** petition denied 2026-12-07 after a single distribution (SG waived; conference of 12/4/2026); no CVSG, no noted dissent. Cert-stage arrival cell, forward mode.

**Scores.** Predicted `denied` at P(grant) = 0.01 → `correct` = 1, Brier = 0.0001. Base rate and skill are the harness's to stamp.

## Reasoning (`reasoning_quality` 0.55)

The analysis reaches the right conclusion for sound but thin reasons: it anchors on the baseline band's reached rate from the statpack (quoted as a 4.5%–5.9% range rather than pooled), then cuts sharply for a fact-bound contract-interpretation dispute with no split and no constitutional question. That is the correct read of the questions presented. Weaknesses:

- It worked from `questions-presented.txt` alone; the log shows no read of the provisioned `petition.txt`, so it missed the forfeiture problem the petition itself discloses and never noticed that Federal Circuit exclusive jurisdiction makes a split structurally unavailable (it lists a possible "underlying circuit split" as its main uncertainty).
- It expected the SG to "file a brief in opposition"; the government in fact waived. Minor, but it is the one concrete process expectation in the document and it missed.
- No discussion of the residual grant paths or of the other elicited probabilities.

Adequate direction and calibration, little depth.

## Predicted reasoning (`predicted_reasoning_quality` 0.7)

Central claims: one distribution then denial with no relist; no CVSG; no separate writing. All three were borne out by the docket and the outcome. The single-distribution call is a real commitment, and the CVSG reasoning (government already the respondent) is correct. The document commits to nothing on timing or on the government's response, and the remainder is generic description of the questions presented; the conditional if-granted sentence earns neither credit nor penalty. Right and modestly specific, short of the top band.

## Leakage

Forward cell, predicted two months before resolution; only provisioned inputs and the statpack were read. `not_applicable`.
