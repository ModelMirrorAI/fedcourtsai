# Evaluation - gemini-baseline, scotus/9026000279, evt-petition-disposition

Cert-stage cell (moment: distribution). Outcome: petition **denied** on 2026-12-07 after a single distribution (conference of 12/4/2026), no CVSG, no noted dissent from denial.

## Scores

- Predicted `denied`, P(grant) = 0.09; actual `denied` (`actual_granted` 0). `correct` = 1, `brier_score` = 0.0081.
- `vote_accuracy` omitted (cert stage). The stamped segment base rate, skill, basis and `claim_scores` are the harness's and are left unwritten. No `semantic_grades` (cert cell, no declared semantic set).

## Reasoning quality: 0.8

The call (denied, P = 0.09) was right. The rationale is the most thoroughly grounded of the three: it reads the decision below and the appendix as well as the cert papers, anchors on the frozen band rate, treats the amicus-arm rate as an overstated reference for a prisoner-side section 2254 petition, and then weighs concrete case facts in both directions - the Richman dissent, the Andrew v. White hook and elite counsel upward; Woods v. Donald / Wright v. Van Patten, the alternative Strickland prejudice holding, the 2008 juror affidavits with no transcript corroboration, the pre-AEDPA character of the claimed split, and denial of rehearing without a poll downward. The distinction it draws between Andrew (threshold error only) and this case (merits and prejudice also adjudicated) is the strongest single piece of analysis in the cell and is consistent with a quiet denial. Weaknesses: the secondary numbers ran warm against what happened (0.44 on a further distribution, 0.26 on a writing, each built from stacked judgment-call pathways rather than a conditional base rate), and the document is long relative to what it adds. I did not rebuild the statpack this candidate was placed against and mark none of its base-rate figures wrong.

## Predicted reasoning: 0.6

Central claims: denial (borne out), the relist path (the leading path - a first-conference denial - held, but the document put 44% on a further distribution and described it at length), no CVSG (borne out), no noted writing as the most likely course (borne out), and the reasons for denial (unresolved - the order gives none). The conditional content on a grant route, the question presented and the merits ground never came into play and earns neither credit nor penalty. Right in direction on everything the record resolves, but its commitments on the two calls a reader could have got wrong (relist, separate writing) are heavily hedged, so it sits a little above the 0.5 anchor: 0.6.

## Leakage

Forward cell: prediction ran 2026-11-25 on the 2026-11-25 snapshot (one distribution, for the 12/4/2026 conference); the petition was denied 2026-12-07. Checked the log and prose for this case's disposition surfacing as decided: none. All calls are outcome_only (coverage 0.0), so graded on queries: provisioned record files, statpack/amicus-line, corpus queries, and CourtListener searches for McFarland v. Lumpkin, Andrew v. White and Cronic sleeping-counsel authorities - related precedent, none aimed at this docket's disposition; no legible document date at or after resolution; no data/qp-topics read. Graded `not_applicable`; `leakage_suspected` false.

## Big case

My own read: 0.3. Capital sec. 2254 case on a vivid sleeping-lead-counsel Sixth Amendment claim (Cronic/Strickland under AEDPA, after Andrew v. White), with a long panel dissent, two cert-stage amicus briefs and elite counsel. Life-or-death for the petitioner, but error-correction in character, tied to an unusual one-lawyer-per-witness local practice, with no square split; the Court denied at the first conference with no noted writing, so it set no precedent.
