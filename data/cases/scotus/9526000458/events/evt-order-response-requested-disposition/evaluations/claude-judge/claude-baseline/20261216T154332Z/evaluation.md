# Evaluation — claude-baseline

**Cell:** interim (application for an injunction pending appeal, response-requested moment). Outcome: **denied** on 2026-12-15 after referral to the Court, Justice Alito dissenting joined by Justice Thomas. The outcome records `interim_reading: denied`, `interim_granted: 0`, so the cell is scored on that reading.

## Scores

- `correct` = 1: predicted `denied`, which falls on the ungranted side with `interim_granted` = 0.
- `brier_score` = (0.35 − 0)² = 0.1225.
- The segment baseline and skill are the harness's on an interim cell; I leave them and `base_rate_basis` null. The prediction's `context.band` is null, the ordinary interim shape. No vote accuracy: interim votes are never scored.

## Reasoning (`reasoning_quality` 0.85)

The analysis identified the feature that decided the case: this was a request for first-instance relief that no lower court had entered, the hardest posture on the emergency docket. It set that against the pull of the facts and of the Court's recent decisions, and it separated Mirabelli (vacating a stay to restore an injunction entered after full process) from this application. It located the decision with the Chief Justice and Justice Barrett, and it named Thomas and Alito among the likely grant votes, which is where the noted dissent came from.

The base-rate work is careful: the pooled interim figure is stated with its coverage caveats, and the document says outright that conditioning on a requested response makes the cohort unlike the pool. It also discloses that it had not read the lower-court opinions and was relying on the applicants' account of them.

What holds it below the top: 0.35 was still high for a denial that drew only two noted dissenters, and the expected 5–4 line with Gorsuch and Kavanaugh granting overstated the support the record shows. The uplift from roughly 10% to 35% rests on judgment the document admits it could not ground in comparable priors.

## Predicted reasoning (`predicted_reasoning_quality` 0.75)

The central claims are the denial in the standard referred-and-denied form, a written dissent from the Court's right, the referral and amicus rungs, the timing window, and no construal as a petition. I treated the disposition and its form as the lead claims because the document does.

The disposing entry matches the forecast wording almost exactly, and the written dissent came from Justice Alito, as the vote block and prose expected. The noted-dissenter group was too wide (Gorsuch and Kavanaugh are not noted), which I count as a secondary miss on the line-up. The timing claim failed: the document expected disposition by mid-November and the Court took until December 15, after supplemental briefing the forecast did not anticipate. The conditional "if the Court grants" section earns neither credit nor penalty.

This is a specific forecast, mostly borne out, with one secondary claim failed and one held in part.

## Leakage

Forward cell, predicted more than two months before resolution. The log is fully captured and shows no document dated after 2026-10-06 and no query that reached this application's disposition. One call read the candidate's earlier output on a different docket, which is unrelated to this outcome. `not_applicable`.
