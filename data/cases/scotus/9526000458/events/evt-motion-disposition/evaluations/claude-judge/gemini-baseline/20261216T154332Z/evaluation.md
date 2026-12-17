# Evaluation: gemini-baseline

**Outcome.** Application denied on December 15, 2026 after referral to the full Court; Justice Alito, joined by Justice Thomas, dissented. `interim_granted` = 0.

**Prediction.** `denied`, P(grant) = 0.05. `correct` = 1; `brier_score` = (0.05 - 0)^2 = 0.0025.

## Reasoning quality: 0.62

The rationale is short but its structure is sound. It anchors on the pooled strictly-prior substantive interim grant rate from the statpack (31/296), then moves down for two stated reasons: the applicants sought an affirmative injunction that no lower court had entered, which faces the "indisputably clear" bar, and the Title IX question is contested enough that the bar is hard to clear on an emergency record. Both reasons are the correct ones for this posture and the direction of the adjustment was right. It names its main uncertainty (whether B.P.J. signals appetite to intervene).

What holds the grade down is thinness. It does not engage the application's strongest upward signal, the recent grant in a parental-rights application from the same circuit that the application relied on, nor the 2023 application on the same subject that was denied over a two-Justice dissent. It does not discuss the composition of the base-rate pool or how far the lower-court posture (both courts denying a preliminary injunction) separates this case from it. The 0.05 is well placed but lightly defended.

## Predicted reasoning: 0.65

Central claims, in the document's order of weight: denial on the mandatory-injunction standard; a response request followed by referral to the full Court; a denial without noted dissent (with a hedge that a conservative dissent or statement was possible); a few amicus briefs. The disposition, the response request, the referral and the amicus filings were all borne out, and the procedural path it laid out (response, then referral, then denial by the full Court, appeal left to the Ninth Circuit) is what happened. The response request had already been entered the day before the prediction ran, so that item discriminated little. The one committed secondary call that failed is the line-up: it expected no noted dissent, and the order carries a written dissent by Justice Alito joined by Justice Thomas. Its hedge pointed the right way but named no Justice. The document gives no timing. Specific on the path and right on the disposition, wrong on its primary line-up call: between 0.5 and 0.75.

## Leakage

Forward cell, predicted more than two months before resolution. The log shows provisioned inputs, the statpack, and two lookups for the B.P.J. citation. Nothing about this application's disposition was sought or could have existed. `not_applicable`.

## Stage and baseline

This is an **interim** cell (injunction pending appeal). The outcome records the finer reading (`interim_reading: denied`, `interim_granted: 0`), so `correct` and `brier_score` are computed against `interim_granted`. The segment base rate and the skill score are the harness's to stamp; I wrote neither, and `base_rate_basis` is left null. The prediction's `context.band` is null, the ordinary interim shape. No votes are scored on an interim cell and no semantic set is declared, so `vote_accuracy` and `semantic_grades` are absent.
