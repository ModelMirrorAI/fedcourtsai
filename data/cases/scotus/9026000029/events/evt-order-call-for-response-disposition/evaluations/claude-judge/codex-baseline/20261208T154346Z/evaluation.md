# Evaluation - codex-baseline - Mead Johnson & Co. v. Greear (No. 26-29)

**Cell:** cert stage, `response-requested` moment, forward mode. **Outcome:** petition denied on 2026-12-07 after one post-response distribution (conference of 12/4/2026); no CVSG; no noted dissent; Justice Alito took no part.

**Scores:** predicted `denied` at P(grant) = 0.22 -> `correct` = 1, `brier_score` = 0.0484. `vote_accuracy` omitted (cert cell). The segment base rate, skill score and claim scores are the harness's and are left unset; any comparison is to the stamped segment base rate. No `semantic_grades` (cert cell, no declared semantic set).

## Reasoning (`reasoning_quality` = 0.75)

Right label (denied) at P(grant)=0.22 (Brier 0.0484). This is the most disciplined rationale of the three. It states its information set precisely, gets the docket facts right (August 19 distribution, four amicus submissions with the motion counted once), declines to infer amicus positions or the unseen response, and is explicit that the jump from the ~5.1% band anchor to 22% is judgment rather than a measured response-request effect. It correctly refuses to use terminal relist buckets as a prospective rate and treats the amicus 2+ bucket as an overlapping cross-check. The legal analysis reads the appendix itself (the headquarters representations and marketing findings that complicate the petition's clean-relocation story), checks *Ford* and *Cox* against primary text, and identifies the real denial drivers: interlocutory posture, a contested factual record, two alternative grounds, and an error-correction ask without a mature split.

The cost is calibration: with those vehicle problems laid out so clearly, 0.22 is a generous number, and the 0.55 conditional summary-route figure sits a little oddly beside the same document's account of a disputed record. The section on finality slightly overstates the uncertainty (the petition did invoke the Cox route). Sound analysis, somewhat high on the number.

## Predicted reasoning (`predicted_reasoning_quality` = 0.65)

Central claims: denial after the response; no separate writing; one further distribution (a second only if summary action was in play); no CVSG; and a vehicle-based account of why. The checkable ones were all borne out; the distribution call hedges slightly ('possibly a second') but names one as the expectation and disclaims multiple relists. The reason for denial is unresolved on an unexplained order. Conditional content (both questions if taken, 55/45 summary vs plenary) rested on a grant that did not occur and earns nothing. The document is correct and reasonably specific but commits to a little less than the sharpest version of the same forecast (no conference-timing commitment): 0.65.

## Leakage

Forward cell: predicted 2026-10-29, petition denied 2026-12-07. Log and prose show no disposition of this petition surfacing as already decided; no retrieved_doc_date on or after the resolution date; no qp-topics read. Captured calls: corpus query self-limited to --decided-before 2026-09-02 (returned unrelated grants, latest doc date 2026-08-31), CourtListener lookups of Ford Motor and Cox Broadcasting only; two hosted web calls are unobserved, and their queries target the Ford Motor opinion, not this petition. The candidate's prose states it did not seek the disposition or later docket. Graded `not_applicable`; `leakage_suspected` false.

## Big case

My own read: 0.45. Due-process personal-jurisdiction dispute (general jurisdiction after a headquarters move; specific jurisdiction over nonresident plaintiffs' out-of-state injuries) arising from the nationwide preterm-infant-formula (NEC) mass tort, with Chamber/DRI/AAP amicus support and a call for a response. Real forum-allocation stakes for a large body of litigation, but a private civil-procedure question in an interlocutory state-court posture, and the Court denied review without comment. Mid-range significance.
