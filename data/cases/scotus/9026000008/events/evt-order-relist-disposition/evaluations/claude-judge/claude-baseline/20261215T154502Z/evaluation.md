# Evaluation — claude-baseline

**Outcome.** Cert stage. The petition was denied on 2026-12-14 with no noted dissent or statement, no CVSG, and no distribution after the one already on the docket for the 12/11 conference.

**Scores.** Predicted `granted` at P(grant family) = 0.52. `correct` = 0; `brier_score` = 0.2704. The segment base rate and skill are the harness's to stamp; at 0.52 the forecast sits above the frozen band rate it started from, on a denial, so expect it to trail the stamped segment base rate.

## Reasoning (`reasoning_quality` 0.45)

The document is clearly organised, reads the docket accurately (four entries, one a pre-conference reschedule, so two true relists), and lists the right downward factors: the district's revised parent-communication policy and offered pronoun accommodation, the contested preservation of the lead free-exercise theory, a thin K-12 split, and above all that *Mirabelli* gave relief to parents and not teachers. It also correctly observes that a second relist without a grant shifts weight away from plenary review.

Where it went wrong is the net. Having named those factors, it still moved *up* from the band anchor, mainly by treating a *Mirabelli* GVR as "unusually available" (0.21) on the strength of respondents' fallback suggestion. That gives too much weight to a hedge in a brief in opposition and too little to its own point that *Mirabelli* declined to help teachers, which makes a remand in a teacher-only case hard to justify. The label is also in tension with the text: the document says the single largest outcome is denial with a dissent (0.36) plus silent denial (0.12), yet labels the cell `granted` because the grant family sums to 0.52. That is defensible on the binary axis but it was a coin flip resolved the wrong way. The 0.75 on a writing at denial was confidently wrong. Credit for the candid "where to discount me" section, which names the unverified conference calendar and the judgment-based split.

## Predicted reasoning (`predicted_reasoning_quality` 0.15)

Central claims, in the document's order of weight: a grant in some form at slightly better than even; at least one more distribution with a January disposition; a writing at any denial; no CVSG. The first three failed and the fourth carries almost no discriminating content. The document is specific, which is to its credit as a forecast, but the specific claims were the ones that failed. It keeps a little above zero because it explicitly flagged denial as the single likeliest individual outcome, though it expected that denial to carry a writing. The question-presented and summary-route content is conditional on a grant that did not happen and earns neither credit nor penalty.

## Leakage

Forward cell, predicted a week before resolution. The fully captured log shows provisioned reads, two corpus queries and three web searches, none dated at or after 2026-12-14. One search asked for the December 7 order list, which predates resolution and returned nothing on this case. `influenced_prediction` = `not_applicable`.
