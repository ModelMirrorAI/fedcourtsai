# Evaluation — claude-baseline

**Cell:** scotus/9526000890, `evt-motion-disposition`, stage `interim` (stay application 26A890, *In re Dependency of M.R.*).

## Outcome and scores
The outcome records the finer interim reading: `interim_reading: denied`, `interim_granted: 0`. Justice Kagan denied the application on 2026-12-21, with no response request, no referral and no amicus filing.

- Prediction: `denied`, probability 0.01. `correct = 1`.
- `brier_score = (0.01 - 0)^2 = 0.0001`.
- This is an interim cell: the segment base rate, the skill score and `base_rate_basis` are the harness's to stamp and are left null here; `claim_scores` and `vote_accuracy` are not written. The prediction's frozen `context.band` is null.

## Reasoning quality — 0.68
The base-rate work is correct and compact (156/1337, then the private/unmarked cell at 63/906), and the reasons for stepping down are the right ones: self-represented applicants, a fact-bound quarrel with state procedure, a stay of a denial of review that would restore nothing, no ladder movement. The 1% figure is a defensible floor and the document is honest about its limits.

It is the thinnest of the three on the record. It says it read only the front matter and argument headings, and it gives the application as 53 pages where the staged document is 81. It therefore misses that much of the relief is aimed at interlocutory show-cause orders and that the final order rests on state-law grounds. The 20% referral figure rests on a renewal-to-a-second-Justice theory that is a real mechanism but, as the document says, unanchored; the outcome records no referral.

## Predicted reasoning — 0.72
Central claims: Kagan denies by herself with no relief, no response and no amicus, a one-line order with no writing or dissent, within one to three weeks, and most likely no full-Court referral with a one-in-five renewal branch. Disposition, route and form all held. The timing missed (four weeks). The no-referral call held as of the staged 2026-12-23 snapshot, but the document hedged it more than the others with a 20% renewal path. Specific and mostly borne out, with one secondary miss and a softer commitment on the route.

## Leakage
Mode is `forward`, but the event resolved on 2026-12-21 and the prediction ran on 2026-12-22, so I graded this the way a replay is graded. The log shows a corpus query on this case's own caption with a denial filter and no date bound (`--disposition denied --include-applications --case-name "Rynn"`). The candidate discloses the query in its `retrieval.md` and reports that it was refused with a usage error and returned no rows. A second, unbounded query for recently denied applications (limit 5) has `retrieved_doc_date` 2026-12-18, before the resolution date. The log holds digests rather than result text, so I cannot see the rows, but nothing indicates the disposing order was retrieved, and the forecast's one-to-three-week timing is inconsistent with knowing the 21 December denial. `retrieved_outcome_material: false`, `influenced_prediction: none`, `leakage_suspected: false`. I used `none` rather than `not_applicable` because an own-caption query was attempted against a case that had in fact been decided.

## Big case — 0.03
A self-represented collateral dispute affecting one family, disposed of in a one-line chambers denial.
