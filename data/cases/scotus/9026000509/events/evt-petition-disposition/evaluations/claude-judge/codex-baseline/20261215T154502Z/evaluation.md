# Evaluation: codex-baseline

Cert-stage cell, forward mode. Outcome: petition denied on 2026-12-14 after a single distribution, with no response requested, no CVSG and no noted dissent.

## Scores

- Predicted `denied` at P(grant) = 0.001; outcome `denied`. `correct` = 1, `brier_score` = (0.001 - 0)^2 = 0.000001.
- Base rate and skill are the harness's to stamp; I wrote neither.

## Reasoning (0.85)

The strongest rationale of the three. It starts from the frozen band rate and the zero-amicus line, says the amicus count could still rise, and attributes the large downward move to the questions themselves instead of to an unsourced pro se discount.

The case analysis is the best in the cell because it takes the petitioner's side seriously before discounting it. It states the retaliation evidence fairly (a grievance alleging sex discrimination, termination the next day, shifting explanations), then identifies why the first question is still record-bound: the district court ruled on the logically earlier reasonable-belief element. On the limitations question it finds the point that disposes of it: with accrual on October 23, 2017 and filing on August 15, 2022, the discharge claim is late even under the four-year period the petitioner wants, and the March 2021 act is timely even under two years, so the choice of period does not decide anything. Both dates check out against the appendix. It also notes the mismatch between a sex-discrimination grievance and a section 1981 claim.

It went to the Fifth Circuit's own posted opinion when CourtListener returned nothing, and so correctly describes the decision below as a short unpublished affirmance. It discloses the throttled precedent search. The residual 0.1% is tied to a named mechanism (a Justice seeing clear summary-judgment error). Slight deductions: the pro se posture is never discussed, and 0.1% is aggressive against a 2.7% reference, though the reasoning supports it.

## Predicted reasoning (0.68)

Central claims: denial after the December 11 conference; zero further distributions; no CVSG; no dissent or statement. All four were borne out. The conditional paragraph (narrowing QP 1, summary reversal on a grant) never came into play.

The document is right throughout but is the least specific of the three: it commits to the disposition and the three trajectory signals and nothing more on timing or on a response request. Every call was also the heavily favoured one on this record. That puts it between the generic-but-right anchor and 0.75.

## Leakage

Forward cell; `not_applicable`. Most log rows are unobserved inner calls of batched shell commands, so I graded them on their queries. They cover the provisioned record, the statpack, a corpus citation lookup, CourtListener searches for the decision below and for a precedent, and a fetch of the Fifth Circuit's May 11, 2026 opinion from that court's site. That is the decision under review, dated months before the event, and it is disclosed in the retrieval note. Nothing queried reaches this petition's disposition.

## Big case

0.03. A fact-bound pro se employment dispute with no reach beyond the parties.
