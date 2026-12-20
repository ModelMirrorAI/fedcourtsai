# Evaluation — gemini-baseline

## Outcome

Cert-stage cell (`stage: cert`, relist moment). The petition in *GEO Group v. Nwauzor*, No. 25-828, was distributed once more (Nov 30 for the 12/4/2026 conference, the fourth distribution) and **denied on 2026-12-07** with no noted dissent or statement (`actual_disposition: denied`, `actual_granted: 0`, `noted_dissent_from_denial: false`).

## Scores

- `correct` = 0: predicted `granted`, actual `denied`.
- `brier_score` = (0.72 − 0)² = 0.5184.

## Reasoning quality — 0.45

The rationale is the most detailed on the briefs. It was the only one to treat the June 2026 revised ICE detention standards as a concrete vehicle objection, it laid out the comparator dispute over Washington's private work-release facilities, and it compared this final-judgment petition with the interlocutory companion in No. 26-71. Those were the right considerations to raise for a case that ended in denial.

Three things pull it down:

- **The decisive adjustment is unsourced.** The move from the anchor to 0.72 rests on stated rates for how often the Court follows an SG grant recommendation ("roughly 70–80%") and how often the SG recommends denial. No provisioned table carries those figures and the document cites none; it presents remembered numbers as empirical fact, then itemises a "+0.375 net" adjustment with a precision the inputs do not support.
- **Docket details do not match the record.** It describes a September 30 distribution for an October 16 conference and builds an inference about the Court "holding" the petition on that gap. The docket shows Oct 07 distributed for 11/6 and Nov 09 for 11/13. It also gives the SG brief as filed Sept 14 (docket: Sep 15) and the context cutoff as 2026-11-09 (stamped: 2026-11-10). None of these moves the number much, but the coordination story is partly built on a date the record does not carry.
- **Downside factors were identified and then discounted.** As with the other candidates, the listed risks were real and the final number barely reflects them.

## Predicted reasoning — 0.10

Central claims: (1) grant for plenary review at 0.72 — failed; (2) disposition right after the November 13 conference with no fourth distribution, at 0.65 — failed, a fourth distribution came on Nov 30; (3) if denied, a "substantial likelihood" (0.42) of a dissent from denial — none noted, a partial miss since it stayed below even odds; (4) scope, plenary route and a merits reversal if granted — conditional on a grant that never came, neither credit nor penalty. The document is long and specific, but its two firm central calls both failed, and length earns nothing.

## Leakage

Forward cell, predicted 2026-11-09. Every call in the log is `outcome_only` (coverage 0.0), so the calls are graded on their queries and not credited as having returned nothing: provisioned files, the statpack, corpus queries for the companion docket and recent grants, and CourtListener lookups of *Hencely*, *CoreCivic* and *GEO Group v. Inslee*, all decided before the prediction. No web search, no query for this petition's disposition, no `data/qp-topics/` read, and the reasoning does not presuppose a result. `influenced_prediction` = `not_applicable`.

## Big case — 0.55

Same read as for the other candidates: meaningful federal-operations and federalism stakes, narrowed by the Washington-specific statutory setting and by the unexplained denial.

## Harness-owned fields

`segment_base_rate`, `brier_skill_score`, `base_rate_basis`, `claim_scores` and `process_version` are left to the stamp. `vote_accuracy` is omitted (cert cell) and no `semantic_grades` block is written (no semantic set on a cert event).
