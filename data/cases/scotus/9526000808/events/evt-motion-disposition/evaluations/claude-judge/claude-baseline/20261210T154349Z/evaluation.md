# Evaluation: claude-baseline, scotus/9526000808, evt-motion-disposition

**Stage: interim** (a stay application, 26A808, arrival moment). The outcome records the finer reading (`interim_reading: denied`, `interim_granted: 0`), so the cell is scored on it. The segment baseline and the skill score are the harness's to stamp; I wrote neither, and `base_rate_basis` stays null. The prediction froze no band, so there is nothing to flag there.

## Scores

- Predicted `denied` at P(relief) = 0.01; Justice Kagan denied the application on 2026-12-08. `correct` = 1, `brier_score` = 0.01² = 0.0001.
- `vote_accuracy` is omitted (interim cell).

## Reasoning (`reasoning_quality` 0.75)

The rationale is compact and gets the essentials right: the correct pool and applicant cell, and a clear list of why this application belongs to the near-zero subgroup (self-represented, domestic relations, relief that mostly is not a stay, a discretionary mandamus denial with no federal question squarely decided, no split). It is honest about its limits, saying the corpus query was uninformative and that the referral figure is judgment with no table behind it. It also noticed that the run date fell after the application's 3 Dec date and correctly declined to infer anything from it.

The weak point is the 0.30 referral probability. The theory (a persistent applicant renews to a second Justice, and the renewal is referred) is a real mechanism and is argued, but 30% is high for a pro se renewal that the applicant must choose to file and the Clerk must accept, and the candidate offers no rate to support it. No referral occurred on the record. The legal analysis is also thinner than it could be: the points are listed, not worked through against the appended state orders.

## Predicted reasoning (`predicted_reasoning_quality` 0.8)

Central claims: denial by Justice Kagan herself, no response, one-line entry with no opinion; by mid-December; the matter more likely than not ends there; no amicus and no writing. All are borne out on the staged record: denial on Dec 8, eight days after submission, with no response request, referral, amicus or writing. The timing call is a specific one that held. The referral claim is the one hedged element, a three-in-ten renewal scenario; the majority-side call held, on a docket that ends two days after the denial. The conditional "if any relief were granted" passage never came into play and earns nothing either way. Specific and mostly unhedged on the routine path, with one hedge on a secondary claim.

## Leakage

Forward mode, with the baseline cut at the submission entry. The run date (2026-12-09) is one day after the recorded resolution, so I looked for the denial surfacing. All calls are captured: record and statpack reads plus corpus queries filtered only by court and disposition, which returned generic cert denials. There was no CourtListener or web call and no query for this docket; the candidate says it did not fetch the live docket. `influenced_prediction` = `not_applicable`; the timing is noted in `flags.json`.
