# Evaluation — codex-baseline, scotus/9026000500, evt-petition-disposition

**Stage:** cert. **Outcome:** certiorari denied, 2026-12-14 (one distribution, no CVSG, no noted dissent).

**Prediction:** `denied`, P(grant) = 0.005. **correct** = 1; **brier_score** = 0.000025. The segment base rate and skill are the harness's to stamp; no semantic set is declared on a cert cell and noted votes are not scored.

## Reasoning (`reasoning_quality` = 0.8)

The call was right (denied; P(grant) 0.005, the lowest of the three and so the best Brier, by a margin that is noise at this scale). The rationale is compact and well sourced: each paragraph ends with the record pages it rests on. It anchors on the frozen rate and the zero-amicus line, and notes — correctly, and alone among the candidates — that the amicus reference was counted at disposition, so it is not a clean conditional at the distribution moment. It gives the petitioner's best argument fairly (67 referrals, the reviewing official's testimony, *Cerros*) before explaining why no conflicting legal rule emerges: the magistrate judge agreed no particular reporting form is required, the panel applied the ordinary knew-or-should-have-known standard to what these referrals conveyed, and the exclusion of the later oral-complaint account means even a favourable rule would leave a factual dispute. It checked *Ames* in the corpus and correctly distinguishes it.

Limits: the step from the 2.69% reference to 0.5% is described qualitatively rather than sized; it does not weigh the unpublished status or the waiver as explicitly as it might; and the 5.5% further-distribution figure is asserted. Slightly less complete than the other two on why the petition sits at the floor, but nothing in it is wrong.

## Predicted reasoning (`predicted_reasoning_quality` = 0.7)

Central claims: denial after the December 11 conference; zero further distributions and no response request; no CVSG; no published dissent or statement. All are borne out by the outcome record. The document is short and commits plainly, which is to its credit, but it is the least specific of the three (no order-list date, no form of order) and, like the others, forecasts the modal path for this record. The grant-conditional paragraph is unresolved and neutral.

## Leakage

Log mode is forward; prediction made 2026-12-03, eleven days before the 2026-12-14 denial. No retrieved_doc_date on or after resolution, no call touching data/qp-topics/, no query seeking this petition's disposition, and the reasoning treats the Dec 11 conference as still ahead. Capture coverage ~0.29 (paired wrapper rows unobserved), graded on queries: provisioned files, statpack, and one fedcourts query for docket 23-1039 (Ames, a cited authority; the only legible doc date is 2024-03-20). No MCP or web calls. Graded `not_applicable`; `leakage_suspected` false.

## Big case

My own read: 0.1. Fact-bound Title VII employer-notice dispute (student-on-teacher harassment at an alternative school) on a summary-judgment record, from an unpublished unanimous Fourth Circuit affirmance; response waived, no amici, no CVSG, denied at first conference without noted dissent. Stakes largely confined to the parties; a merits ruling on what counts as notice would have had modest reach in employment litigation.
