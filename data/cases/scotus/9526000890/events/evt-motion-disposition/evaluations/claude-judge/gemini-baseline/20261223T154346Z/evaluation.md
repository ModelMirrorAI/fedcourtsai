# Evaluation — gemini-baseline

**Cell:** scotus/9526000890, `evt-motion-disposition`, stage `interim` (stay application 26A890, *In re Dependency of M.R.*).

## Outcome and scores
The outcome records the finer interim reading: `interim_reading: denied`, `interim_granted: 0`. Justice Kagan denied the application on 2026-12-21, with no response request, no referral and no amicus filing.

- Prediction: `denied`, probability 0.002. Same side of the granted/ungranted line as the outcome, so `correct = 1`.
- `brier_score = (0.002 - 0)^2 = 0.000004`.
- This is an interim cell: the segment base rate, the skill score and `base_rate_basis` are the harness's to stamp and are left null here; `claim_scores` and `vote_accuracy` are likewise not written. The prediction's frozen `context.band` is null, the ordinary interim shape.

## Reasoning quality — 0.85
The rationale starts from the registered pool (156/1337 over OT2016–OT2025), moves to the private/unmarked applicant cell (63/906) and gives reasons for choosing that cell over either margin. The case-specific step down is the strongest part: it read the whole application and appendices and noticed that the relief sought is aimed mainly at interlocutory show-cause orders in other state dockets (CV-25-0348-PR, M-26-0035) rather than at the judgment the docket names, that those orders imposed no sanction yet, and that the one final order rests on state-law mootness and untimeliness. I confirmed those docket numbers and themes appear in the staged application text. The section 1257 finality point and the *Nelson* distinction are sound. The increments (response 1.2%, referral 2.5%, amicus 0.5%) were all on the right side and the referral figure was well judged for a chambers denial.

Docked a little for a probability of 0.002 that is tighter than the evidence strictly supports for any single application, and for some false precision in the per-Justice writing figures. Neither affected the call.

## Predicted reasoning — 0.8
Central claims: denial by Kagan, alone in chambers with no referral, no response and no amicus, a one-line order with no writing, timing of one to three weeks, and the threshold grounds for denial. The first three were specific and held; the no-referral call in particular is one a reader could have made otherwise, since over half of substantive applications are referred. The timing window (early-to-mid December) missed: the order came four weeks after submission. The grounds cannot be checked against a one-line order and are unresolved. Specific and mostly borne out, with one secondary miss.

## Leakage
Mode is `forward`, but the event resolved on 2026-12-21 and the prediction ran on 2026-12-22, so I did not pass it on the default alone. Every call in the log is `outcome_only`, so I graded on the queries: all corpus queries were bounded before 2026-11-23, the CourtListener lookups were for precedents, there was no web search, and the only snapshot read was the arrival one. The forecast's wrong timing also points away from knowledge of the order. `influenced_prediction: not_applicable`, `leakage_suspected: false`. The timing fact is noted in `flags.json`.

## Big case — 0.03
A self-represented collateral dispute affecting one family, disposed of in a one-line chambers denial.
