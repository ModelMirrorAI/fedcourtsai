# Evaluation: codex-baseline

**Outcome.** Application denied on December 15, 2026 after referral to the full Court; Justice Alito, joined by Justice Thomas, dissented. `interim_granted` = 0.

**Prediction.** `denied`, P(grant) = 0.30. `correct` = 1; `brier_score` = (0.30 - 0)^2 = 0.09.

## Reasoning quality: 0.60

The rationale is careful about its information set: it states which parts of the truncated application it read, that the lower-court orders were known only through the applicants' account, and that the recent precedents the application relied on were not independently verified. Its legal framing is sound. It identifies the decisive hurdle (an affirmative injunction from the Court itself under the All Writs Act standard, checked against a retrieved in-chambers opinion), and it correctly observes that authority permitting sex-based sports classifications does not establish that Title IX requires exclusion, and that a parental right over one's own child does not settle notice obligations touching other students. Those are the reasons a denial was likely.

The problem is the number. From an anchor of about 10.5%, the document tripled its probability on factors (importance, a claimed circuit disagreement, an approaching season) that speak to whether the Court would pay attention, not to whether it would enter relief both lower courts had refused. Its own downward analysis is the stronger half, and it describes the upward move as "judgmental, not a measured likelihood ratio". It did not weigh the composition of the pool or look for analogue applications, so nothing offsets the posture point it made itself. A good qualitative analysis attached to a poorly supported adjustment, with heavy hedging throughout.

## Predicted reasoning: 0.50

Central claims: denial leaving the appeal in the Ninth Circuit; a response request and referral; an amicus increment; disposition by early November; the impediment being the affirmative-relief standard on a disputed record. The disposition and all three procedural signals were borne out. The timing claim failed: the Court ruled on December 15 after supplemental briefing into December. The claimed reason for denial cannot be settled, because the Court's order gives none. The document commits to no line-up and did not anticipate the Alito/Thomas dissent; it adds little beyond the disposition and the declared procedural claims, which it presents as probabilities. Conditional content about the shape of a grant never came into play. Right in direction but generic, with its one specific extra (timing) wrong: 0.5.

## Leakage

Forward cell, predicted more than two months before resolution. The log shows provisioned inputs, the statpack, two general-authority web searches whose results the log did not capture (graded on their queries, which do not target this application) and one CourtListener opinion read from 2004. `not_applicable`.

## Stage and baseline

This is an **interim** cell (injunction pending appeal). The outcome records the finer reading (`interim_reading: denied`, `interim_granted: 0`), so `correct` and `brier_score` are computed against `interim_granted`. The segment base rate and the skill score are the harness's to stamp; I wrote neither, and `base_rate_basis` is left null. The prediction's `context.band` is null, the ordinary interim shape. No votes are scored on an interim cell and no semantic set is declared, so `vote_accuracy` and `semantic_grades` are absent.
