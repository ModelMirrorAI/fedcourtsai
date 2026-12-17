# Evaluation: codex-baseline, scotus/9526000458, evt-brief-response-disposition

## Outcome and scores

This is an **interim** cell (application 26A458 for an injunction pending appeal, forecast at the response-filed moment). The Court denied the application on 2026-12-15 after referral to the full Court, with Justice Alito, joined by Justice Thomas, dissenting. `outcome.json` records `interim_reading: denied`, `interim_granted: 0`.

- Predicted disposition `denied`, probability 0.24: same side of the granted/ungranted line as the outcome, so `correct` = 1.
- `brier_score` = (0.24 - 0)^2 = 0.0576.
- `vote_accuracy` is omitted: votes are not scored on an interim cell.
- The segment base rate, the skill score and `claim_scores` are the harness's on an interim cell and are left for the stamp; `base_rate_basis` stays null. The prediction froze no cert band, so the cell has the ordinary interim shape.
- No semantic set is declared on an interim cell, so there is no `semantic_grades` block.

## Reasoning quality: 0.55

The document is the most careful of the three about its record: it states exactly what was and was not provisioned, declines to treat contested allegations as fact, derives the anchor correctly (53/549 = 9.654%, strictly prior Terms, floor cleared) and reads the retrieved precedent with restraint (permission to separate is not a requirement to exclude; *Mirabelli* concerned a stay of an existing injunction and parents' own children). The problem is the step from that analysis to the number. Having set out a substantial counterweight (first-instance affirmative relief, an ordinary appeal under way, contested imminence and feasibility, two lower-court denials) it nonetheless moved to 24%, two and a half times the anchor, on the strength of the response request, amici and subject matter. It never weighs the feature that most separates this application from the pool: an injunction pending appeal faces a higher bar than the stays that dominate the pool's grants, which should push below the anchor, not above it. The candidate itself calls the uplift 'a judgment, not an estimated causal effect'. The application was denied; the direction of the adjustment was wrong and the resulting Brier is 36 times the other candidates'. The referral reasoning (0.91) and amicus reasoning (0.22) were both right. Rigorous process, miscalibrated conclusion: 0.55.

## Predicted reasoning: 0.65

Central claims: denial, referral (including the specific note that it might land in the same entry as the disposition), no amicus increase, an October 15-23 order, and a short order. Four of five held. The referral call was confident and specific, and the same-day referral-and-denial is what the docket shows. The amicus call held. The timing call failed outright: the document expressly ruled out 'a prolonged hold' and the application was held nine weeks through repeated supplemental briefing. It forecast no separate writing, so the Alito/Thomas dissent went uncalled, and its 'likely institutional basis' cannot be checked against an unreasoned order. Its grant-route paragraph is conditional on an event that did not happen and earns nothing either way. The 24% figure restated here is graded in the Brier, not in this field. Specific and mostly borne out with one failed secondary claim, held short of 0.75 by the missed dissent: 0.65.

Checked against the committed outcome and the docket entries in the 2026-12-16 snapshot only. The dissent's text is not in the staged record (no `record/opinion/` slot), so nothing about its content was graded.

## Leakage

Forward cell; prediction made 2026-10-14, two months before the 2026-12-15 resolution. Log coverage 0.91; the uncaptured rows are web-search calls whose queries target general precedent (B.P.J., Mirabelli, the injunction standard) and a supremecourt.gov opinion PDF for B.P.J. CourtListener searches were bounded filed-before 2026-10-14 and aimed at those two earlier cases. The candidate's disclosure matches the log. No own-case disposition material appears in the log or prose; the prediction's snapshot (2026-10-13) predates the order. Graded `not_applicable`; `leakage_suspected` false.

## Big case: 0.6

Emergency application asking the Court to order opt-out/notice relief for a girls' wrestler against transgender opponents, months after West Virginia v. B.P.J.; Title IX and parental-rights theories with a state amicus. The Court held it nine weeks, took supplemental briefing, referred it, and denied over a written dissent by Justice Alito joined by Justice Thomas. Nationally salient subject and visible internal division, but an unreasoned interim denial on a preliminary record that settles no law and leaves the Ninth Circuit appeal pending.
