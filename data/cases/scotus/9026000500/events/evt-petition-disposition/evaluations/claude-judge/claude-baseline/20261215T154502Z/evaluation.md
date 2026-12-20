# Evaluation — claude-baseline, scotus/9026000500, evt-petition-disposition

**Stage:** cert. **Outcome:** certiorari denied, 2026-12-14 (one distribution, no CVSG, no noted dissent).

**Prediction:** `denied`, P(grant) = 0.007. **correct** = 1; **brier_score** = 0.000049. The segment base rate and skill are the harness's to stamp; no semantic set is declared on a cert cell and noted votes are not scored.

## Reasoning (`reasoning_quality` = 0.85)

The call was right (denied; P(grant) 0.007 against a denial) and the route to it is sound. The rationale starts from the frozen baseline-band anchor and the zero-amicus reference line, then explains why this petition sits at the bottom of that pool: an unpublished, unanimous, seven-page affirmance; an error-correction pitch on a summary-judgment record; a fact-laden question presented; a waived response with no call for one; no amici. It correctly explains that the band's reached rate pools petitions that later attract signals this one lacks, which is the right reason to go well below the anchor rather than parrot it. Counterweights (sympathetic facts, the petition's *Ames* framing) are named and sized into a small call-for-response tail.

Limits: by its own account it read the petition only through the headings and skimmed the appendix, so it did not engage the sham-affidavit ruling or the unreached remedial prong, which are the strongest vehicle objections. "No circuit split asserted" is a fair summary — the petition's Part B argues a "national consensus" with out-of-circuit citations rather than a square conflict — but it is stated more flatly than the petition warrants. The statpack heading note (sal-v9 table against a sal-v10 cell) refers to the build it ran against; the anchor it used is the frozen one, so nothing turns on it. It is candid about the tail size being judgement.

## Predicted reasoning (`predicted_reasoning_quality` = 0.75)

Central claims: denial at the December 11 conference with the order on December 14; no further distribution; no CVSG; no separate writing. All four are borne out by the outcome record (denied, resolved 2026-12-14, one distribution, no CVSG, no noted dissent). The document is specific — it names the conference and the order-list date and commits flatly to "None" on distributions and CVSG — and its grant-conditional content (narrowed QP, summary route) is unresolved and neutral. It stops short of the top anchor because a first-conference denial of a waived, amicus-less petition from an unpublished opinion is what a competent reader of the record would call; little in it could plausibly have been called otherwise.

## Leakage

Log mode is forward; prediction made 2026-12-03, eleven days before the 2026-12-14 denial. No retrieved_doc_date on or after resolution, no call touching data/qp-topics/, no query seeking this petition's disposition, and the reasoning treats the Dec 11 conference as still ahead. All 9 calls captured (coverage 1.0): provisioned files, statpack, and two generic fedcourts queries. No MCP or web calls. Graded `not_applicable`; `leakage_suspected` false.

## Big case

My own read: 0.1. Fact-bound Title VII employer-notice dispute (student-on-teacher harassment at an alternative school) on a summary-judgment record, from an unpublished unanimous Fourth Circuit affirmance; response waived, no amici, no CVSG, denied at first conference without noted dissent. Stakes largely confined to the parties; a merits ruling on what counts as notice would have had modest reach in employment litigation.
