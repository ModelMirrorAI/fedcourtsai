# Evaluation — codex-baseline

## Outcome

Cert-stage cell (`stage: cert`, relist moment). The petition in *GEO Group v. Nwauzor*, No. 25-828, was distributed once more (Nov 30 for the 12/4/2026 conference, the fourth distribution) and **denied on 2026-12-07** with no noted dissent or statement (`actual_disposition: denied`, `actual_granted: 0`, `noted_dissent_from_denial: false`).

## Scores

- `correct` = 0: predicted `granted`, actual `denied`.
- `brier_score` = (0.70 − 0)² = 0.49.

## Reasoning quality — 0.55

This is the most disciplined of the three rationales. It distinguishes the post-CVSG redistribution from an ordinary relist, treats the frozen anchor as the prior and the statpack cuts as cross-checks that should not be multiplied, declines to draw a rate from a grant-selected corpus sample, and says it does not count the CVSG twice. It then gives the opposition real space: the State's reading of *CoreCivic* as distinguishing this litigation, the comparator dispute, *Hencely* and *Menocal*, and the detainees' argument that revised ICE standards reduce the case's prospective importance. It calls the split "contested, not established" and says "denial remains a serious alternative". The 0.28 conditional on a dissent from denial was the best-calibrated of the three against an unexplained denial.

What costs it: having laid out a strong case for denial, it still landed at 0.70, roughly double the stamped anchor, on the weight of the SG recommendation and the relist alone. The conclusion does not follow closely from its own balance of considerations, and the outcome went the other way. It identified the right risks and under-weighted them.

## Predicted reasoning — 0.20

Central claims: (1) plenary grant at 70% — failed; (2) resolution without a fourth distribution slightly favoured, and if more, one or two — the lean failed, though the fallback held (exactly one more); (3) if denied, an unexplained denial is more likely than a writing — borne out; (4) scope and route if granted — conditional, neither credit nor penalty. The lead call was wrong in direction, which caps the grade low. It sits above the other two because the denial branch it described is the one that happened, and it committed to that branch's shape rather than hedging it.

## Leakage

Forward cell, predicted 2026-11-09. The log shows provisioned files, the statpack, a corpus query for selected grants, and CourtListener lookups of *United States v. Washington* (2022). Three web calls are `unobserved`; graded on their queries, all three target that 2022 precedent and not this petition. Nothing dated on or after 2026-12-07, no `data/qp-topics/` read. `influenced_prediction` = `not_applicable`.

## Big case — 0.55

Same read as for the other candidates: meaningful federal-operations and federalism stakes, narrowed by the Washington-specific statutory setting and by the unexplained denial.

## Harness-owned fields

`segment_base_rate`, `brier_skill_score`, `base_rate_basis`, `claim_scores` and `process_version` are left to the stamp. `vote_accuracy` is omitted (cert cell) and no `semantic_grades` block is written (no semantic set on a cert event).
