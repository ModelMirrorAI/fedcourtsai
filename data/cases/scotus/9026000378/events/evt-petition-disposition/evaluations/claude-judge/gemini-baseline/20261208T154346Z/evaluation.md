# Evaluation — gemini-baseline

**Cell:** scotus/9026000378, evt-petition-disposition (stage `cert`, moment `distribution`). Outcome: petition **denied** on 2026-12-07 after a single distribution, no CVSG, no noted dissent.

## Scores

- `correct` = 1: predicted `denied`, actual `denied`.
- `brier_score` = (0.005 − 0)² = 0.000025.
- No `vote_accuracy` (cert cell). The segment base rate, skill and claim scores are the harness's to stamp.

## Reasoning quality — 0.80

The rationale starts from the frozen band anchor, lists the statpack cuts it consulted (zero-relist, no-CVSG, zero-amicus, Fifth Circuit, terminal baseline band) and then moves sharply down on case-specific grounds that the record supports:

- The decision below is an unpublished per curiam affirming a pre-service § 1915(e)(2)(B)(ii) dismissal. The appendix confirms this.
- The claimed split on QP2 is undercut by the panel's own statement that "mere allegations of taint can suffice" at the pleading stage (*McLin v. Ard*), so the dispute is over application, not a rule. The appendix confirms the quotation.
- QP1's *Neitzke* argument is answered by the post-PLRA text of § 1915(e)(2)(B)(ii).
- QP3 was not addressed below, which makes it a poor vehicle.

These are the right reasons a petition like this is denied. I marked it down slightly for two things. The claim that pro se petitions distributed without a response "are denied at a rate exceeding 99%" is stated as a figure but is not sourced to the statpack or anything else cited. And 0.5% is at the aggressive end for a paid-docket petition where the statpack's closest terminal cut (zero relists) shows a grant-family rate nearer 2%; the direction is well argued, the size of the cut less so. The statpack figures it quotes match its own build closely (the committed pack is a later build and differs only in the last digit), so I did not mark any base-rate figure wrong.

## Predicted reasoning — 0.70

Central claims: denial on the order list after the December 4 conference; zero further distributions and no call for a response; no CVSG; no separate writing. All four are borne out by the docket and outcome.json. The document commits to each plainly, with a date. It sits just below 0.75 rather than higher because each of these is the modal path for an unopposed pro se petition: a competent reader would not plausibly have called any of them otherwise, so the forecast is specific but not discriminating. The narrowed-QP2 and summary-route content is conditional on a grant that did not happen and earns neither credit nor penalty.

## Leakage

Forward mode. The prediction ran on 2026-11-08, about a month before the denial. The log's calls are `outcome_only`, so I graded them on their queries: provisioned-file reads and two generic corpus queries, none aimed at this case. Nothing in the prose presupposes the result. `influenced_prediction` = `not_applicable`.

## Big case

My read: 0.03. A fact-bound pro se dismissal with no response, no amicus and a bare denial.
