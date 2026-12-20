# Evaluation: gemini-baseline — scotus/9526000861, evt-motion-disposition

This is an **interim** cell (a stay application, arrival moment). The outcome records the finer reading (`interim_reading: denied`, `interim_granted: 0`), so `correct` and `brier_score` are computed against it. The segment baseline, the skill score and `claim_scores` are the harness's to stamp; none is written here. The cell carries no cert band, so no flag was needed. No votes are scored on an interim cell.

The record: the application was submitted to Justice Kagan on Dec 1, 2026 and the docket shows "Application (26A861) denied by Justice Kagan." on Dec 16, 2026, with no response requested, no referral, no amicus filing and no writing.

## Scores

- Predicted `denied` at P(granted) = 0.005; outcome denied. `correct` = 1, `brier_score` = 0.000025.

## Reasoning (`reasoning_quality` 0.50)

The direction and the base-rate work are right: the scored pool (156/1337), the private/unmarked cell (63/906) and the two structural caveats about why this application sits in the low tail of that cell are all sound and match the committed statpack.

The case-specific section is where it loses ground. Several statements about the provisioned record do not match the staged application text:

- It dates the Montana opinion Oct. 6, 2026 and attributes it to Chief Justice Swanson; the staged opinion reads "Decided: November 4, 2026" and "Justice Ingrid Gustafson delivered the Opinion of the Court".
- It dates the rehearing and stay denials Nov. 17 and Nov. 19; the application and the attached order give Nov. 24.
- It gives the award to Russell as $30,287.48; the record gives an equalization payment of $30,377.58.
- It dates the final decree Dec. 30, 2025; the opinion describes a final hearing on Jan. 9, 2026.
- Most materially, it says nothing in the opinion indicates the Fourteenth Amendment claims were pressed and passed upon and that the opinion resolves "three purely state-law issues". The staged opinion expressly decides the procedural due-process claim ("we conclude Russell was not deprived of due process"), and the rehearing order says the opinion addressed it. The "preservation defect" obstacle therefore rests on a misreading.

The adequate-and-independent-state-ground argument is a fair reading of the opinion's reliance on § 40-4-202 and Funk, and the conclusion would survive without the erroneous points, which is why the grade is not lower. The cited OT2026 comparison applications could not be checked from the staged record and were given no weight either way.

## Predicted reasoning (`predicted_reasoning_quality` 0.80)

Central claims: single-line denial of both forms of relief by Justice Kagan with no opinion; no call for a response; no referral; denial within roughly 2 to 10 days; and the ground on which the application fails. The first three are borne out and were stated without hedging. The timing window missed: the order came 15 days after submission, outside 2 to 10 days, though inside the looser "mid-December" gloss. That is a secondary claim. The stated ground is unresolved because the order gives none. Specific and mostly borne out, with one secondary miss.

## Leakage

Forward cell, predicted on the day the denial was entered. Every log row is `outcome_only`, so calls were graded on their queries: corpus queries all bounded before 2026-12-01 and CourtListener citation checks on precedents cited in the application. None names this docket. The missed timing window is itself inconsistent with knowing the order. `not_applicable`, not suspected.

## Big case (0.02)

A private dispute over one residence, decided below in a noncitable opinion and disposed of here by a single Justice without a response.
