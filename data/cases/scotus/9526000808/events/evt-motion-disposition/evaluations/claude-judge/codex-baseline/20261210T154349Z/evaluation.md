# Evaluation: codex-baseline, scotus/9526000808, evt-motion-disposition

**Stage: interim** (a stay application, 26A808, arrival moment). The outcome records the finer reading (`interim_reading: denied`, `interim_granted: 0`), so the cell is scored on it. The segment baseline and the skill score are the harness's to stamp; I wrote neither, and `base_rate_basis` stays null. The prediction froze no band, so there is nothing to flag there.

## Scores

- Predicted `denied` at P(relief) = 0.003; Justice Kagan denied the application on 2026-12-08. `correct` = 1, `brier_score` = 0.003² = 0.000009.
- `vote_accuracy` is omitted (interim cell).

## Reasoning (`reasoning_quality` 0.85)

The rationale starts from the right pool (156/1,337 over OT2016–25 under the finer reading), narrows to the private, capital-unmarked cell (63/906), and then explains the drop to 0.3% from the record itself. The decisive step is sound: the judgment below is a Washington mandamus dismissal resting on judicial discretion and the availability of appeal, so staying it would accomplish little, and everything the applicant actually wants (returning the child, payments, suspending a North Carolina order) would need fresh affirmative relief. It gives the applicant's best point fair weight (irrecoverable time with the child, the *Armstrong v. Manzo* hearing argument) and says why it still falls short. It is candid that the statpack supplies no transition rate for the ladder claims and that the OCR text left the two States' contact obligations unverified. What it lacks is any discussion of the jurisdictional angle (no federal question decided below), which is the cleanest reason the application had no path; the analysis reaches the same place by a slightly softer route.

## Predicted reasoning (`predicted_reasoning_quality` 0.85)

Central claims: single-Justice denial by Justice Kagan in a short order; within about two weeks; no response request, referral or amicus; no written explanation. All four are borne out by the docket (denied by Justice Kagan on Dec 8, eight days after submission, nothing in between). The document commits without hedging and adds a timing call it could have missed. I hold it short of the top because this is the ordinary path for a pro se application of this kind, so the calls, while specific, were not hard ones.

## Leakage

Forward mode, with the baseline cut at the submission entry. The run date (2026-12-09) is one day after the recorded resolution, so I looked for the denial surfacing in the log or the prose and found nothing: no query for this docket or caption, and the reasoning treats the outcome as open. Several inner calls are unobserved and were graded on their queries. `influenced_prediction` = `not_applicable`; the timing itself is noted in `flags.json`.
