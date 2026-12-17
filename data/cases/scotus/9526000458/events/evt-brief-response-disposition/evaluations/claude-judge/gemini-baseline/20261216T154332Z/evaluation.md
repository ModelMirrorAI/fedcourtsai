# Evaluation: gemini-baseline, scotus/9526000458, evt-brief-response-disposition

## Outcome and scores

This is an **interim** cell (application 26A458 for an injunction pending appeal, forecast at the response-filed moment). The Court denied the application on 2026-12-15 after referral to the full Court, with Justice Alito, joined by Justice Thomas, dissenting. `outcome.json` records `interim_reading: denied`, `interim_granted: 0`.

- Predicted disposition `denied`, probability 0.04: same side of the granted/ungranted line as the outcome, so `correct` = 1.
- `brier_score` = (0.04 - 0)^2 = 0.0016.
- `vote_accuracy` is omitted: votes are not scored on an interim cell.
- The segment base rate, the skill score and `claim_scores` are the harness's on an interim cell and are left for the stamp; `base_rate_basis` stays null. The prediction froze no cert band, so the cell has the ordinary interim shape.
- No semantic set is declared on an interim cell, so there is no `semantic_grades` block.

## Reasoning quality: 0.62

Same 4% as the best-calibrated number on this cell, reached from the right anchor (53/549 pooled prior-Term substantive applications, miscalled a "statutory" base rate) and the right doctrinal reasons: first-instance mandatory injunction, the 'indisputably clear' standard, two lower-court denials, and the may/must gap left by *B.P.J.*, which the candidate checked against the opinion itself. The referral reasoning (0.85: a requested response plus salience makes a solo disposition unlikely) was correct and well reasoned. The document is short, though: it does not engage the respondents' feasibility and imminence points in any detail, says nothing about what it did not read, and its amicus reasoning (0.60 for more briefs "at the last minute") ran against the docket's shape, since amici had already filed and the response deadline had passed; none arrived. Sound but thin: 0.62.

## Predicted reasoning: 0.55

Central claims: denial, referral, a rising amicus count, and timing. The denial and the confident referral call both held, and the referral call was a real commitment. The confident amicus-rise call failed (count stayed at four) and so did the one-to-two-week timing. The document's only writing forecast was conditional on a grant (dissents from the liberal wing), which earns nothing either way; it described the expected result as a 'clean denial' and did not anticipate the Alito/Thomas dissent. The stated ground (right not 'indisputably clear') cannot be checked against an unreasoned order. A specific forecast split between borne out and not, with the disposition right: 0.55.

Checked against the committed outcome and the docket entries in the 2026-12-16 snapshot only. The dissent's text is not in the staged record (no `record/opinion/` slot), so nothing about its content was graded.

## Leakage

Forward cell; prediction made 2026-10-15, two months before the 2026-12-15 resolution. Result capture coverage is 0.0 (every call unobserved, the engine's standing shape), so calls are graded on their queries: local reads of provisioned inputs and the statpack, plus CourtListener calls aimed at general Title IX precedent (West Virginia v. B.P.J., opinion 11349709), a different, earlier case. No own-case disposition material appears in the log or prose; the prediction's snapshot (2026-10-13) predates the order. Graded `not_applicable`; `leakage_suspected` false.

## Big case: 0.6

Emergency application asking the Court to order opt-out/notice relief for a girls' wrestler against transgender opponents, months after West Virginia v. B.P.J.; Title IX and parental-rights theories with a state amicus. The Court held it nine weeks, took supplemental briefing, referred it, and denied over a written dissent by Justice Alito joined by Justice Thomas. Nationally salient subject and visible internal division, but an unreasoned interim denial on a preliminary record that settles no law and leaves the Ninth Circuit appeal pending.
