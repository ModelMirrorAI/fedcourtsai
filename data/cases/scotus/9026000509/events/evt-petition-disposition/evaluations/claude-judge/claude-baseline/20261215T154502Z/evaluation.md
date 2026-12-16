# Evaluation: claude-baseline

Cert-stage cell, forward mode. Outcome: petition denied on 2026-12-14 after a single distribution, with no response requested, no CVSG and no noted dissent.

## Scores

- Predicted `denied` at P(grant) = 0.004; outcome `denied`. `correct` = 1, `brier_score` = (0.004 - 0)^2 = 0.000016.
- Base rate and skill are the harness's to stamp; I wrote neither.

## Reasoning (0.72)

The analysis is sound and well calibrated, but thin. It anchors on the frozen band rate and the no-amicus line, notes the sal-v8/sal-v9 heading mismatch without pooling a figure of its own, and adjusts downward for the right reasons: a self-represented petitioner, four error-correction questions with no alleged split, a per curiam affirmance with no en banc poll (the panel and the no-poll statement check out against the appendix), a waiver, and distribution without a response.

What holds it below the others is disclosed in the document itself: it read the questions presented and the opening of the appendix, but not the petition body or the district court orders. So its one stated reservation, the section 1658 limitations question, is left open where the record would have closed it (the district court dated accrual to October 23, 2017 and filing to August 15, 2022, outside even four years). The candour is to its credit, and it marks its pro se adjustment as general knowledge and not a committed cut. The residual 0.4% is reasonable given what it did not read.

## Predicted reasoning (0.72)

Central claims: denial at the December 11 conference on the following order list; no relist and no call for a response; no CVSG; no separate writing. All four were borne out by the outcome and the decided docket. The conditional content (QP 4 as the only question with a legal shape, summary route on a grant) never came into play and earns nothing either way.

The document is short and commits plainly, including to the timing and to the absence of a response request. It sits just below 0.75 because each call was the heavily favoured one on this record: a competent reader had little room to call it otherwise, and the top of the scale needs that.

## Leakage

Forward cell; `not_applicable`. The log (fully captured) shows only the provisioned record, the statpack and two generic corpus queries. Nothing surfaces this petition's disposition, and the prediction predates the conference.

## Big case

0.03. A fact-bound pro se employment dispute with no reach beyond the parties.
