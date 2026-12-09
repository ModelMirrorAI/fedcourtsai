# Evaluation - claude-baseline - Mead Johnson & Co. v. Greear (No. 26-29)

**Cell:** cert stage, `response-requested` moment, forward mode. **Outcome:** petition denied on 2026-12-07 after one post-response distribution (conference of 12/4/2026); no CVSG; no noted dissent; Justice Alito took no part.

**Scores:** predicted `denied` at P(grant) = 0.27 -> `correct` = 1, `brier_score` = 0.0729. `vote_accuracy` omitted (cert cell). The segment base rate, skill score and claim scores are the harness's and are left unset; any comparison is to the stamped segment base rate. No `semantic_grades` (cert cell, no declared semantic set).

## Reasoning (`reasoning_quality` = 0.58)

Right label (denied), but the least well calibrated at P(grant)=0.27 (Brier 0.0729). The structure is sound: correct band anchor, an honest statement that no table conditions on a response request, the amicus bucket treated as a marginal overlapping signal, and a fair list of downward factors (finality, a possible *Ford*-style Illinois nexus, *Mallory*, the general fate of response-requested petitions). It even names the uncertainty that mattered most - the Illinois-headquarters-era decision-making - and says a strong showing would move it to 10-15%.

The weakness is that this uncertainty was resolvable from the provisioned record and the candidate did not resolve it: it discloses that it did not read the appendix and took the Fifth District's reasoning from the petition's characterization. The opinion below was in hand and contains the headquarters and marketing findings that undercut the 'direct conflict with *BMS*' reading the upward adjustment leans on. Relying on the petitioner's account of the decision under review is the main reason the number ran high. Credit for candour about the limitation; the analysis is thinner than the other two.

## Predicted reasoning (`predicted_reasoning_quality` = 0.6)

Central claims: denial as the likeliest outcome; a straight denial at the first post-response conference in November-December 2026; a further distribution on the response; no CVSG; no separate writing. All held. The conference-timing call is specific and was exactly right (Dec 4 conference, Dec 7 order). Against that, the document leads with the petition as a 'genuine contender' and gives much of its weight to grant-side scenarios (a reformulated QP1, a summary reversal on QP2, relists, a dissent from summary reversal) that were conditional and did not occur - neither credit nor penalty, but they leave the unconditional core fairly thin, and the relist forecast is framed so that either result fits. Nobody anticipated Justice Alito's recusal (named here as a plausible writer); not docked. Right in direction with one sharp timing call inside a hedged frame: 0.60.

## Leakage

Forward cell: predicted 2026-10-29, petition denied 2026-12-07. Log and prose show no disposition of this petition surfacing as already decided; no retrieved_doc_date on or after the resolution date; no qp-topics read. All calls captured (coverage 1.0): local file reads, the committed statpack, and one generic corpus query for recent grants; no CourtListener or web lookups. The candidate states it did not check the live docket. Graded `not_applicable`; `leakage_suspected` false.

## Big case

My own read: 0.45. Due-process personal-jurisdiction dispute (general jurisdiction after a headquarters move; specific jurisdiction over nonresident plaintiffs' out-of-state injuries) arising from the nationwide preterm-infant-formula (NEC) mass tort, with Chamber/DRI/AAP amicus support and a call for a response. Real forum-allocation stakes for a large body of litigation, but a private civil-procedure question in an interlocutory state-court posture, and the Court denied review without comment. Mid-range significance.
