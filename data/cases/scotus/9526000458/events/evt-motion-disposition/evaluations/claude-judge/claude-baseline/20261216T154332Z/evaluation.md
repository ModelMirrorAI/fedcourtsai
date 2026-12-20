# Evaluation: claude-baseline

**Outcome.** Application denied on December 15, 2026 after referral to the full Court; Justice Alito, joined by Justice Thomas, dissented. `interim_granted` = 0.

**Prediction.** `denied`, P(grant) = 0.20. `correct` = 1; `brier_score` = (0.20 - 0)^2 = 0.04.

## Reasoning quality: 0.80

This is the most developed analysis of the three. It anchors on the pooled strictly-prior interim rate (31/296) and states the pool's weaknesses: one Term carries nearly all the parsed rows, the rate is unconditioned on escalation, and the grants are dominated by federal-government applicants, so a private-applicant rate would be lower. It then weighs concrete analogues in both directions. Upward: the recent parental-rights application from the same circuit that was granted in part, and the six-Justice B.P.J. majority. Downward: both lower courts denied a *preliminary* injunction, so the Court would be entering relief no court had entered on a disputed record; the Title IX theory asks the Court to move from "may exclude" to "must exclude" without plenary briefing; and the 2023 application on the same subject was denied over an Alito/Thomas dissent. The downward considerations were the ones that governed, and the 2023 analogue turned out to predict the order's shape exactly.

The weakness is calibration. Having itself observed that a private-applicant base rate sits below 10.5% and that the posture is "the hardest on the emergency docket", it still landed at roughly double the anchor, and called 0.30 to 0.35 "defensible". The analysis supported a number at or below the anchor; the upward pull from the parental-rights analogue was over-weighted given the distinction (restoring an entered injunction versus creating one) that the document itself drew. It also correctly noted that a partial grant resolves as ungranted, which is careful reading of the resolver. Its use of the live docket's October 6 response request is forward signal and was disclosed.

## Predicted reasoning: 0.85

Central claims: a bare denial; Justices Alito and Thomas noting dissent; response request then referral; amicus filings from States or a women's-sports organization; disposition by early November. The first four were borne out, and with specificity a competent reader could have got wrong: it named the two dissenting Justices exactly (Gorsuch was offered only as a possibility), and both named amicus types filed. The response-request item was already on the docket and earns no discriminating credit. The timing claim failed: the Court took supplemental briefing into December and ruled on December 15, well past the mid-November date the document treated as the practical deadline. The "bare order with noted dissents" description is close but not exact, since the dissent is a written opinion. The conditional content about the ground of a grant never came into play and earns neither credit nor penalty. Disposition and line-up specific and right, one secondary claim (timing) wrong: above 0.75, short of the top.

## Leakage

Forward cell, predicted more than two months before resolution. The candidate read this application's live docket and saw the October 6 response request, which it disclosed in three places. That is a docket entry later than its baseline but far earlier than the resolution, which is ordinary forward signal. No document date in the log is later than June 30, 2026. `not_applicable`.

## Stage and baseline

This is an **interim** cell (injunction pending appeal). The outcome records the finer reading (`interim_reading: denied`, `interim_granted: 0`), so `correct` and `brier_score` are computed against `interim_granted`. The segment base rate and the skill score are the harness's to stamp; I wrote neither, and `base_rate_basis` is left null. The prediction's `context.band` is null, the ordinary interim shape. No votes are scored on an interim cell and no semantic set is declared, so `vote_accuracy` and `semantic_grades` are absent.
