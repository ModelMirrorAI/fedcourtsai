# Evaluation: gemini-baseline, scotus/9526000808, evt-motion-disposition

**Stage: interim** (a stay application, 26A808, arrival moment). The outcome records the finer reading (`interim_reading: denied`, `interim_granted: 0`), so the cell is scored on it. The segment baseline and the skill score are the harness's to stamp; I wrote neither, and `base_rate_basis` stays null. The prediction froze no band, so there is nothing to flag there.

## Scores

- Predicted `denied` at P(relief) = 0.005; Justice Kagan denied the application on 2026-12-08. `correct` = 1, `brier_score` = 0.005² = 0.000025.
- `vote_accuracy` is omitted (interim cell).

## Reasoning (`reasoning_quality` 0.8)

This is the most thorough legal analysis of the three. It anchors correctly (11.7% pooled, 7.0% for private, capital-unmarked), then identifies the strongest reason the application had no path: the Washington Supreme Court never decided a federal claim, having dismissed the mandamus action on state-law grounds (discretionary acts reviewable by appeal), and the relief sought (custody transfer, money awards, halting North Carolina proceedings) is not something a stay of that dismissal could deliver. It also verified the cited authorities and handled the mootness caveat correctly under the finer reading.

Two things hold it back. It asserts that "virtually all 63 grants" in the private cell went to represented institutional, religious-liberty, election-law or commercial applicants; nothing in the statpack or its retrieval supports a breakdown of that cell, so this is an inference stated as a count. And it overstates certainty in places, treating the adequate-and-independent-ground point as an outright jurisdictional bar "leaving no prospect" where the record supports "very unlikely". The response-request allowance rests on the Clerk's Office calling for a response, which is not how responses are requested. None of this moved the number in the wrong direction.

## Predicted reasoning (`predicted_reasoning_quality` 0.85)

Central claims: denial in whole by Justice Kagan via an unreasoned entry, quoted in advance; no response and no administrative stay; no referral; no amicus; and three legal grounds driving the denial. The four procedural claims are borne out, and the predicted docket text matches the actual entry word for word. The legal grounds are `unresolved`: the order gives no reasons, so the staged record cannot settle them, and they earn neither credit nor penalty. The document is specific and unhedged on everything the record resolves; I hold it short of the top because the routine path was the expected one for this filing, and it offered no timing call.

## Leakage

Forward mode, with the baseline cut at the submission entry. The run date (2026-12-09) is one day after the recorded resolution, so I looked for the denial surfacing. Every call in this log is `outcome_only`, so I graded each on its query. Two corpus queries were generic recency pulls for SCOTUS rows, not keyed to this docket; the candidate's own retrieval note describes what they returned (cert denials and three government stay grants) and states that no search was run for 26A808. The CourtListener lookups were citation checks and the applicant's earlier district-court suit. I cannot confirm from the log what the generic pulls returned, but nothing in the reasoning presupposes the result. `influenced_prediction` = `not_applicable`; the timing is noted in `flags.json`.
