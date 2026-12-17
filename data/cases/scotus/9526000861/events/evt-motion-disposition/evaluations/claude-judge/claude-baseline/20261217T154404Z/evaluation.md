# Evaluation: claude-baseline — scotus/9526000861, evt-motion-disposition

This is an **interim** cell (a stay application, arrival moment). The outcome records the finer reading (`interim_reading: denied`, `interim_granted: 0`), so `correct` and `brier_score` are computed against it. The segment baseline, the skill score and `claim_scores` are the harness's to stamp; none is written here. The cell carries no cert band, so no flag was needed. No votes are scored on an interim cell.

The record: the application was submitted to Justice Kagan on Dec 1, 2026 and the docket shows "Application (26A861) denied by Justice Kagan." on Dec 16, 2026, with no response requested, no referral, no amicus filing and no writing.

## Scores

- Predicted `denied` at P(granted) = 0.01; outcome denied. `correct` = 1, `brier_score` = 0.0001.

## Reasoning (`reasoning_quality` 0.80)

The analysis is short and sound. It starts from the scored interim pool (156/1337) and the private/unmarked applicant cell (63/906), both of which match the committed statpack, and gives a clear reason for moving far below the cell: grants there are concentrated in counselled, high-stakes applications, not pro se requests to stay a state family-court property judgment. Its account of the application is accurate where checked (Nov 4 opinion, Nov 24 denial of rehearing and stay, Jan 8 removal date from opposing counsel's email, the applicant's own concession about not returning to the trial court).

What holds it below the top: it says it read the application only "through the opening of the stay-factor argument", so the fair-prospect discussion is generic rather than drawn from the Montana opinion's actual treatment of the due-process claims. The 10% referral estimate rests on a renewal-to-a-second-Justice route, which is a reasonable mechanism but was the least supported number, as the document itself says.

## Predicted reasoning (`predicted_reasoning_quality` 0.90)

Central claims: denial by Justice Kagan herself in a one-line order; no response; no referral as the most likely path; denial within two to three weeks and before Jan 8; no amicus and no writing. All five are borne out by the docket entry and the outcome's interim signals. The document was specific where it could have been wrong: who would act, the form of the order, and a timing window the actual 15 days fell inside. The referral claim was hedged with a one-in-ten renewal branch, and the "if renewed" and "were any relief granted" passages are conditional on events that did not occur, so they earn nothing either way.

## Leakage

Forward cell, predicted on the day the denial was entered. The captured log (full result coverage) shows only prompt and record reads, the statpack and two generic corpus queries; nothing docket-specific. The reasoning says it did not check the live docket. Nothing in the log or prose shows the disposition surfacing as decided: `not_applicable`, not suspected.

## Big case (0.02)

A private dispute over one residence, decided below in a noncitable opinion and disposed of here by a single Justice without a response.
