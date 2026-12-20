# Evaluation - claude-baseline, scotus/9026000279, evt-petition-disposition

Cert-stage cell (moment: distribution). Outcome: petition **denied** on 2026-12-07 after a single distribution (conference of 12/4/2026), no CVSG, no noted dissent from denial.

## Scores

- Predicted `denied`, P(grant) = 0.09; actual `denied` (`actual_granted` 0). `correct` = 1, `brier_score` = 0.0081.
- `vote_accuracy` omitted (cert stage). The stamped segment base rate, skill, basis and `claim_scores` are the harness's and are left unwritten. No `semantic_grades` (cert cell, no declared semantic set).

## Reasoning quality: 0.72

The call (denied, P = 0.09) was right. The rationale anchors on the frozen band rate, discounts the amicus-arm rate as the prompt cautions, and gives a balanced, compact account of what moves the number: amici, counsel, the Richman dissent and the Andrew v. White theory upward; the Rule 10(c) error-correction character, the absence of a square split, AEDPA deference, the vehicle problems the BIO presses, and denial of rehearing without a poll downward. It correctly names the straight denial on the 12/7 order list as the single likeliest path. Its limits are candidly disclosed and real: it did not read the decision below or the appendix and took the panel opinions from the parties' characterizations, so its account of the majority's reasoning (and its 0.60 summary-route figure) is second-hand; and the relist (0.42) and writing (0.33) numbers are admitted judgment calls that ran warm against a first-conference denial with no writing. I did not rebuild the statpack this candidate was placed against and mark none of its base-rate figures wrong.

## Predicted reasoning: 0.62

Central claims: denial (borne out, stated flatly), first-order-list denial as the single likeliest course (borne out), no CVSG (borne out), and the separate-writing forecast (no writing occurred; the document's modal case held but it carried a one-in-three chance of a writing and never said outright that none would issue). The question-presented, summary-route and merits content is conditional on a grant that did not happen and earns neither credit nor penalty. Correct in direction and concise, with a clear commitment on the disposition and timing but hedged on the relist and the writing: 0.62.

## Leakage

Forward cell: prediction ran 2026-11-25 on the 2026-11-25 snapshot (one distribution, for the 12/4/2026 conference); the petition was denied 2026-12-07. Checked the log and prose for this case's disposition surfacing as decided: none. All calls captured (coverage 1.0): provisioned record files, statpack, and corpus queries (GVR and summary-reversal filters; a lookup of No. 25-690, a different case cited in the petition, the one legible document date, 2026-04-20, well before this event resolved). Nothing about this docket's own disposition; no data/qp-topics read. Graded `not_applicable`; `leakage_suspected` false.

## Big case

My own read: 0.3. Capital sec. 2254 case on a vivid sleeping-lead-counsel Sixth Amendment claim (Cronic/Strickland under AEDPA, after Andrew v. White), with a long panel dissent, two cert-stage amicus briefs and elite counsel. Life-or-death for the petitioner, but error-correction in character, tied to an unusual one-lawyer-per-witness local practice, with no square split; the Court denied at the first conference with no noted writing, so it set no precedent.
