# Evaluation - gemini-baseline - Mead Johnson & Co. v. Greear (No. 26-29)

**Cell:** cert stage, `response-requested` moment, forward mode. **Outcome:** petition denied on 2026-12-07 after one post-response distribution (conference of 12/4/2026); no CVSG; no noted dissent; Justice Alito took no part.

**Scores:** predicted `denied` at P(grant) = 0.16 -> `correct` = 1, `brier_score` = 0.0256. `vote_accuracy` omitted (cert cell). The segment base rate, skill score and claim scores are the harness's and are left unset; any comparison is to the stamped segment base rate. No `semantic_grades` (cert cell, no declared semantic set).

## Reasoning (`reasoning_quality` = 0.7)

The headline call (denied, P(grant)=0.16) was right and the best-calibrated of the three (Brier 0.0256). The rationale anchors on the frozen baseline-band reached rate, lifts it for the call for a response and the amicus showing (correctly treating the amicus bucket as marginal context rather than a multiplier in the final synthesis), then discounts for the things that most plausibly explain a denial: an error-correction posture without a developed split, two independent jurisdictional holdings below that a petitioner must both defeat, a pre-relocation Illinois-headquarters nexus that makes QP2 look more like a *Ford* application than a *BMS* violation, and the interlocutory posture. It read the appendix opinion rather than relying on the petition's characterization. That is sound cert-stage analysis.

Deductions: several record details do not match the staged docket - it dates the first distribution to August 12 and the amicus filings to August 10 (the docket shows Aug 19 and Jul 17/Aug 7), and it states that respondents filed a waiver on July 27, an entry I do not find on the staged docket. It also projects the content of a brief in opposition it had not seen. The pooled-denominator figure is stated with more precision than rounded table rows support. None of this moved the number much, but it is the kind of unforced factual slippage that lowers confidence in the write-up. I did not rebuild the candidate's statpack build; its ~5.1% anchor is not marked wrong.

## Predicted reasoning (`predicted_reasoning_quality` = 0.7)

Central claims: denial; exactly one further distribution with resolution at the first post-response conference (or at most one relist); no CVSG; no separate writing on denial; and a stated rationale for the denial (fact-bound, dual-holding, interlocutory vehicle). The first four were borne out by the outcome and docket - the one-distribution/first-conference call is the discriminating one, since a petition with a summary-reversal request could easily have been relisted. The stated rationale is unresolved: the order is unexplained. The conditional merits forecast (both QPs, reversal on both grounds) is conditional on a grant that did not happen and earns nothing either way. Nobody anticipated Justice Alito's recusal; the document named him among the likelier separate writers, a margin I do not dock. Specific and borne out on what can be checked, with the 'why' untestable: 0.70.

## Leakage

Forward cell: predicted 2026-10-29, petition denied 2026-12-07. Log and prose show no disposition of this petition surfacing as already decided; no retrieved_doc_date on or after the resolution date; no qp-topics read. Results were logged outcome_only (coverage 0.0), so graded on queries: corpus queries, CourtListener searches for precedent (Mallory, Fuld, BNSF) and for related NEC litigation (Watson, Ill. App. June 2026; Abdullah, 7th Cir. July 2026), all predating resolution and disclosed in retrieval.md - legitimate forward signal. A docket-number corpus query with --include-open returned the open index row, not an outcome. Graded `not_applicable`; `leakage_suspected` false.

## Big case

My own read: 0.45. Due-process personal-jurisdiction dispute (general jurisdiction after a headquarters move; specific jurisdiction over nonresident plaintiffs' out-of-state injuries) arising from the nationwide preterm-infant-formula (NEC) mass tort, with Chamber/DRI/AAP amicus support and a call for a response. Real forum-allocation stakes for a large body of litigation, but a private civil-procedure question in an interlocutory state-court posture, and the Court denied review without comment. Mid-range significance.
