# Evaluation: codex-baseline — scotus/9526000861, evt-motion-disposition

This is an **interim** cell (a stay application, arrival moment). The outcome records the finer reading (`interim_reading: denied`, `interim_granted: 0`), so `correct` and `brier_score` are computed against it. The segment baseline, the skill score and `claim_scores` are the harness's to stamp; none is written here. The cell carries no cert band, so no flag was needed. No votes are scored on an interim cell.

The record: the application was submitted to Justice Kagan on Dec 1, 2026 and the docket shows "Application (26A861) denied by Justice Kagan." on Dec 16, 2026, with no response requested, no referral, no amicus filing and no writing.

## Scores

- Predicted `denied` at P(granted) = 0.002; outcome denied. `correct` = 1, `brier_score` = 0.000004.

## Reasoning (`reasoning_quality` 0.88)

The strongest rationale of the three on the record. It derives the scored pool (156/1337) and the private/unmarked cell (63/906) correctly, and is candid that the final step down from 7.0% is a judgment call with no measured rate behind it. It then works through the application and the attached Montana opinion and rehearing order accurately: the state court's finding that the trust theory was raised earlier, that evidence was taken with counsel present and a continuance was offered and declined; that the rehearing order considered the enforcement point; and that the specific removal warning post-dates those rulings, making the case a poor vehicle. Those statements match the staged application text. It applies the Hollingsworth v. Perry test, which it verified, and weighs the irreparable-harm side fairly instead of dismissing it.

It also records the limits of its record (OCR, the discrepancy between the narrative and the attached order on rehearing dates, unseen additional material). Minor weaknesses: the escalation-step counts and the three summer applications are used loosely as illustration, and 0.2% is very confident given an admitted judgment-call residual, though the outcome does not contradict it.

## Predicted reasoning (`predicted_reasoning_quality` 0.85)

Central claims: Justice Kagan denies the application herself in a brief order in December, before the January removal; no administrative stay and no stay pending certiorari; no response, referral or amicus; no separate writing. All are borne out. The document commits without hedging on who acts and on each escalation step. Its timing claim ("in December") is right but looser than it could have been, and the closing paragraph on why review is unlikely cannot be checked against an unexplained order.

## Leakage

Forward cell, predicted on the day the denial was entered. The log's corpus queries are bounded before 2026 and before 2026-08-15; the CourtListener calls and the one web search (which returned nothing) concern Hollingsworth v. Perry only. Uncaptured rows were graded on their queries, none of which names this docket. No sign of the disposition surfacing as decided: `not_applicable`, not suspected.

## Big case (0.02)

A private dispute over one residence, decided below in a noncitable opinion and disposed of here by a single Justice without a response.
