# Evaluation: codex-baseline, Kucera v. United States (No. 26-606), petition disposition

**Outcome:** certiorari denied on 2026-12-14, at the first conference, with no response called for, no CVSG and no noted dissent.
**Prediction:** denied, P(grant) = 0.07. `correct` = 1, `brier_score` = 0.0049.

This is a cert-stage cell. The segment base rate, its basis and the skill score are stamped by the harness and are left null here; the claims block is scored in code. No votes are scored at this stage and no semantic set is declared.

## Reasoning (`reasoning_quality` = 0.62)

The call was right (denied) and the Brier score is small, but at 0.07 this was the least sharp of the three numbers: the candidate moved *above* the frozen band anchor it quoted (5.18%) and well above the zero-amicus line it also quoted (2.69%), on a petition the government had waived on and that no Justice had called a response to.

What the reasoning did well: it read the petition and its appendix closely. The points about the vehicle are specific and legally apt: the defence was requested and refused at trial, Judge Kelly's separate writing, the Ninth Circuit's clear-and-convincing burden and the kind of documentary proffer that court had before it, the producer/distributor distinction from *X-Citement Video* (checked against the opinion text), and the trafficking counts sitting outside the question presented. It also caught the statpack heading/salience-version mismatch and confirmed the anchor was unaffected.

What held it back: the weighing. The analysis lists three substantial reasons to discount (a 1988 split, a weak factual fit even under the Ninth Circuit rule, uncertain practical effect of relief) and one procedural fact that dominates in practice (a waiver with no call for response), and still lands above the unconditional band rate. The waiver is treated as leaving "the government's argument on review unknown" rather than as the strong denial signal it is. The same optimism shows in the 27% for a further distribution. The outcome (denial at first conference, no response requested) is what the down-weights it identified pointed to. Sound legal reading, weaker calibration: 0.62.

## Predicted reasoning (`predicted_reasoning_quality` = 0.7)

Central claims: denial after the December 11 conference, zero further distributions, no CVSG, no separate writing. All four are borne out by the outcome and the docket. The conditional paragraph (plenary review on the question as written, no summary remand) turns on a grant that did not happen and is neither credited nor penalised.

The document is brief and commits cleanly, without percentages hedging each line. But what it commits to is the modal path for a waived, once-distributed paid petition; the only place a competent reader would plausibly have differed is on whether a response would be called for, and the document called that correctly. Specific and fully borne out on a low-variance forecast: 0.70.

## Leakage

Mode `forward`; `influenced_prediction` = `not_applicable`, `leakage_suspected` = false. Forward cell: prediction written 2026-11-25 on the 2026-11-25 snapshot, before the 2026-12-11 conference and the 2026-12-14 denial. Log (61 calls, capture coverage 0.28; the CourtListener rows are unobserved and graded on their queries) shows statpack reads, a corpus citation query, CourtListener opinion searches for X-Citement Video (1994) and the Ninth Circuit's 1988 decision, and two RECAP searches for the D.S.D. sentencing record bounded before 2025-11-01. No retrieved_doc_date on or after the resolution date, no query for this docket's disposition, no qp-topics read, and the reasoning treats the outcome as open.

## Big case

My own read is 0.28: A First Amendment mistake-of-age question under 18 U.S.C. 2251(a) with a 15-year mandatory minimum and an acknowledged but old, lopsided circuit conflict. Real doctrinal content, but a narrow class of defendants, no amicus participation, a government waiver, and a denial at first conference with no response called for and no noted dissent. Modest stakes.
