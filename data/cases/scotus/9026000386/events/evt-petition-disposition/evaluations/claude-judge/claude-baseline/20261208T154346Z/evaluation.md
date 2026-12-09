# Evaluation: claude-baseline, scotus/9026000386, evt-petition-disposition

Cert-stage cell. Outcome: **denied** on 2026-12-07 after a single distribution, with no CVSG and no noted dissent.

## Scores

- Predicted `denied` at P(grant) = 0.003; outcome `denied`. `correct` = 1, `brier_score` = 0.000009.
- No `vote_accuracy` (cert stage) and no `semantic_grades` (none declared at cert). The base rate, skill score and claim scores are the harness's and are left unset.

## Reasoning (`reasoning_quality` = 0.78)

A compact rationale that gets to the right place for the right reasons: it notes that the frozen anchor covers a largely counseled population, then discounts for the pro se filing, the unpublished unanimous order, no alleged split, the waiver with no call for a response, and the fact that federal law itself contemplates the between-terms denial. The relist-0 comparison is used sensibly. It is thinner than it could be on the decision below: the Sixth Circuit's forfeiture holding and the never-pleaded equal-protection claim, the strongest vehicle defects in the appendix, are not mentioned. It also says federal law "requires" the denial for non-professional school employees, which is firmer than I believe the statute is for that group (not settled by the staged record; immaterial to the call).

## Predicted reasoning (`predicted_reasoning_quality` = 0.75)

Central claims: denial at the first conference, no call for response or further distribution, no CVSG, no summary disposition, no separate writing. All specific, all held. The conditional rewrite of QP1 is ungraded. As with any forecast on this petition, the claims were not ones a competent reader would have called otherwise, so the grade sits at 0.75.

## Leakage

Forward cell (log mode forward, context.cutoff null, snapshot 2026-11-08; prediction created 2026-11-08, event resolved 2026-12-07). No call queries this petition's disposition; no retrieved_doc_date on or after the resolution date; reasoning treats the conference as still ahead. All calls captured (coverage 1.0): provisioned-file reads, statpack grep, and generic `fedcourts query` calls for denied 2020s rows; no MCP or web call. Graded `not_applicable`; `leakage_suspected` false.

## Big case

My own read is 0.02: an individual benefits dispute with no doctrinal reach, denied without comment.
