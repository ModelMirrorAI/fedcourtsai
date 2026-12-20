# Evaluation: gemini-baseline, scotus/9026000386, evt-petition-disposition

Cert-stage cell. Outcome: **denied** on 2026-12-07 after a single distribution, with no CVSG and no noted dissent.

## Scores

- Predicted `denied` at P(grant) = 0.002; outcome `denied`. `correct` = 1, `brier_score` = 0.000004.
- No `vote_accuracy` (cert stage) and no `semantic_grades` (none declared at cert). The base rate, skill score and claim scores are the harness's and are left unset.

## Reasoning (`reasoning_quality` = 0.85)

The rationale anchors on the frozen baseline-band figure, distinguishes the reached rate from the terminal and relist-0 cuts, and then moves far below all of them on case-specific grounds read accurately from the appendix: pro se petitioner, waiver with no call for a response, an unpublished Sixth Circuit order, forfeiture of the due-process arguments on appeal, an equal-protection theory never pleaded, and no split. That is the right set of reasons and the direction and size of the adjustment were vindicated. Two things keep it short of the top: the many statpack cuts are recited at length without much bearing on the final number, and the statement that Congress "mandated" the between-terms denial for this class of employee is stated more firmly than the statute supports for non-professional school staff (my recollection is that the rule is permissive for that group; the staged record does not settle it, and it does not affect the call).

## Predicted reasoning (`predicted_reasoning_quality` = 0.75)

Central claims: denial at the Dec. 4 conference, no call for response or relist, no CVSG, no separate writing. All four are specific and all held. The conditional material (which question the Court would reach on a grant, the summary route) never came into play and earns nothing either way. The grade stops at 0.75 rather than higher because, on this record, none of the claims was one a competent reader could plausibly have called differently.

## Leakage

Forward cell (log mode forward, context.cutoff null, snapshot 2026-11-08; prediction created 2026-11-08, event resolved 2026-12-07). No call queries this petition's disposition; no retrieved_doc_date on or after the resolution date; reasoning treats the conference as still ahead. Every call is outcome_only (coverage 0.0), so results were not seen; graded on the queries, which are provisioned-file reads, one generic `fedcourts query` for 2020s denied rows, and the cell's own writes. Graded `not_applicable`; `leakage_suspected` false.

## Big case

My own read is 0.02: an individual benefits dispute with no doctrinal reach, denied without comment.
