# Evaluation — codex-baseline

**Cell:** scotus/9026000378, evt-petition-disposition (stage `cert`, moment `distribution`). Outcome: petition **denied** on 2026-12-07 after a single distribution, no CVSG, no noted dissent.

## Scores

- `correct` = 1: predicted `denied`, actual `denied`.
- `brier_score` = (0.01 − 0)² = 0.0001.
- No `vote_accuracy` (cert cell). The segment base rate, skill and claim scores are the harness's to stamp.

## Reasoning quality — 0.85

This is the most careful rationale of the three. It keeps the frozen band anchor as the starting point, explains why the terminal statpack cuts are cross-checks and not multipliers, and says outright that the cut to 1% rests on what the appendix shows, not on the petitioner being unrepresented. The document-level analysis is accurate against the record:

- The panel opinion recognises the taint exception and holds only that this complaint did not plead it (App-4–App-5). The rationale independently checked *McLin v. Ard* and found it says what the panel said it says.
- The magistrate judge offered a chance to describe a curative amendment and the panel found the petitioner had "pleaded his best case" (confirmed in the appendix), which undercuts the petition's no-opportunity framing.
- The panel did not reach probable cause, so QP3 could not control the judgment.
- It weighs a countervailing point (a possible *Chiaverini* angle in the magistrate judge's any-charge reasoning) and explains why it is weak, instead of ignoring it.

It also states its limits: the appendix text stops at App-27, and the filing dates are internally inconsistent. Marked down a little for stray citation-marker debris left in the prose (two `cite…` tokens) and for a significance discussion that reads the national pleading question more generously than this fact-bound record warrants. The statpack figures it quotes agree with its own build; the committed pack is a later build and differs only in the last digit.

## Predicted reasoning — 0.70

Central claims: unexplained denial on the list following the December 4 conference; zero additional distributions; no CVSG; no separate writing. All four are borne out by the docket and outcome.json. The document commits to them clearly. It stops short of 0.75 because every one is the expected path for an unopposed petition of this kind, so nothing in it is a call a competent reader could plausibly have made differently. The narrowed QP1/QP2 question and the 75/25 plenary-versus-summary split are conditional on a grant and earn neither credit nor penalty.

## Leakage

Forward mode. The prediction ran on 2026-11-08, about a month before the denial. Three web-search rows are `unobserved`, so I graded them on their queries: the text of 28 U.S.C. § 1915 and the 2024 *Chiaverini* slip opinion. Neither concerns this petition. The CourtListener calls fetched a 2017 Fifth Circuit opinion. The rationale states that no own-case disposition was sought, and the log is consistent with that. `influenced_prediction` = `not_applicable`.

## Big case

My read: 0.03. A fact-bound pro se dismissal with no response, no amicus and a bare denial.
