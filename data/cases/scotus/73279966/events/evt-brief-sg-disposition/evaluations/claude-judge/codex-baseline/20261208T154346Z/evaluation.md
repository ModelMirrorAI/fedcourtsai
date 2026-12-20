# Evaluation — codex-baseline

**Cell.** `scotus/73279966`, `evt-brief-sg-disposition` (stage `cert`, moment `sg-brief`). Outcome: petition **denied** on 2026-12-07 after three further conference distributions; no noted dissent from denial.

## Scores

- Predicted `granted` at P = 0.86 against a denial: `correct` = 0, `brier_score` = (0.86 − 0)² = **0.7396** — the largest miss of the three candidates.
- `vote_accuracy` omitted (cert stage). The segment base rate, skill score and basis are the harness's to stamp; `claim_scores` is computed in code.
- No `semantic_grades` block: a cert cell declares no semantic set.

## Reasoning quality — 0.42

What was sound: this is the most careful legal analysis in the cell. It anchored on the CVSG cut with the counts behind it, cross-checked a strictly-prior high-band pool without multiplying overlapping cuts, and correctly refused to read terminal relist buckets as transition rates. Its "why not near certainty" section identifies what most plausibly explains the denial: the claimed split is contested tension rather than a square conflict (a contracting ban is not a wage law, and *CoreCivic* distinguished this very decision); the contract itself calls for compliance with labor laws; the SG's preemption theory is an obstacle theory, not impossibility; and the discrimination comparator is disputed because the state court read the statute to cover private state and federal contractors alike. It checked *United States v. Washington* and drew the right two-sided lesson from it. The conditional denial-branch number (0.24 for a separate writing) was the best calibrated of the three.

What was weak: the number contradicts the analysis. After the strongest statement of reasons to deny, and an express admission that "no committed table measures the size of that recommendation effect", it moved from about 35% to 0.86 — the highest probability in the cell — on an unquantified assessment of the SG's persuasive force. A document that classes the split as contested and the merits theories as each having a serious answer had the material for a materially lower figure and did not use it. Sound inputs, poor aggregation, and the worst score as a result.

## Predicted reasoning — 0.20

Central claims: (1) grant of plenary review — failed; (2) one to two further distributions (two modal), disposition in fall 2026 or early 2027 rather than a long hold — timing held, the count ran to three; (3) no summary route, no new CVSG — held, with little discriminating content; (4) on denial, no separate writing — borne out, and this is the one branch the outcome actually reached; (5) QP and ground if granted — conditional, unresolved. The lead call is wrong in direction, which caps the grade near the floor; it sits slightly above the other two because its denial-branch forecast, a claim a reader of this record could well have called the other way, was right.

## Leakage

Forward cell; prediction written 2026-10-23, before resolution. The log (capture 0.96) shows provisioned inputs, the statpack, and precedent lookups only — the 2022 *United States v. Washington* opinion and an empty search for the *CoreCivic* citation; the two uncaptured web calls query that 2022 opinion. Nothing reaches this petition's docket or disposition, and the candidate's own disclosure says so. `influenced_prediction` = `not_applicable`, `leakage_suspected` = false.

## Big case

My read 0.58: a real federalism question with operational weight for federal detention contracting and an SG grant recommendation, ending in an unaccompanied denial.
