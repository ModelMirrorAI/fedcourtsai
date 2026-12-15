# Evaluation — gemini-baseline, scotus/9026000500, evt-petition-disposition

**Stage:** cert. **Outcome:** certiorari denied, 2026-12-14 (one distribution, no CVSG, no noted dissent).

**Prediction:** `denied`, P(grant) = 0.007. **correct** = 1; **brier_score** = 0.000049. The segment base rate and skill are the harness's to stamp; no semantic set is declared on a cert cell and noted votes are not scored.

## Reasoning (`reasoning_quality` = 0.85)

The call was right (denied; P(grant) 0.007) and this is the most thoroughly worked rationale of the three. It walks the anchor down in stages — frozen risk-set rate, zero-amicus line, terminal/zero-relist rates — and then gives case-specific reasons grounded in the record: waiver with no call for a response; an unpublished unanimous affirmance with rehearing denied and no poll requested (the appendix carries that order); and, distinctively, real vehicle analysis — the sham-affidavit exclusion of the oral-notice declaration and the unreached remedial-adequacy prong — plus the observation that *Ames* predates the decision below, so no GVR hook exists. It also explains why the number is not lower still.

Limits: it says the petition argues a split with the First, Seventh and Eighth Circuits, where the petition's own heading is a "national consensus" argument with out-of-circuit citations — a mild overstatement it then rebuts anyway. The "confirmed zero out-of-circuit disagreement" conclusion rests on two narrow searches returning five and two hits, which supports "found none" rather than "confirmed none". Several quantities are asserted without a source (a ~3% call-for-response hazard, "four in five" redistributed petitions denied, GVRs as "35–45% of grants in baseline"). The sal-v9 heading note describes the statpack build it ran against. None of this undermines the conclusion, but the precision is partly ornamental.

## Predicted reasoning (`predicted_reasoning_quality` = 0.75)

Central claims: disposal at the December 11 conference with no further distribution; denial; no CVSG; an unsigned denial with no separate writing. All are borne out by the outcome record. The document is specific on timing and form. Its long grant-conditional forecast (narrowed QP, vacate-and-remand ground) is unresolved and earns nothing either way, and its length earns nothing. As with the other candidates, the realized path was the modal one for this record, so the document called little that a competent reader could have called otherwise — short of the top anchor.

## Leakage

Log mode is forward; prediction made 2026-12-03, eleven days before the 2026-12-14 denial. No retrieved_doc_date on or after resolution, no call touching data/qp-topics/, no query seeking this petition's disposition, and the reasoning treats the Dec 11 conference as still ahead. Result capture coverage is 0.0 (rows outcome_only/unobserved), so calls are graded on their queries: provisioned files, statpack, fedcourts queries on cited authorities, and two CourtListener opinion searches (Webster v. Chesterfield; Title VII student-teacher notice) aimed at the existence of a circuit split, not at this docket. None seeks the petition's disposition. Graded `not_applicable`; `leakage_suspected` false.

## Big case

My own read: 0.1. Fact-bound Title VII employer-notice dispute (student-on-teacher harassment at an alternative school) on a summary-judgment record, from an unpublished unanimous Fourth Circuit affirmance; response waived, no amici, no CVSG, denied at first conference without noted dissent. Stakes largely confined to the parties; a merits ruling on what counts as notice would have had modest reach in employment litigation.
