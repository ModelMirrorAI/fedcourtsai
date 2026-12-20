# Evaluation — codex-baseline, scotus/9026000432, evt-petition-disposition

**Outcome:** certiorari denied on 2026-12-07 (standard denial, one distribution, no CVSG, no noted dissent). Cert-stage cell.

**Prediction:** `denied`, P(grant) = 0.018. `correct` = 1; `brier_score` = 0.018² = 0.000324. The segment base rate, its basis and the skill score are the harness's to stamp and are left null here; `vote_accuracy` is omitted (cert stage) and no semantic set is declared for a cert event.

## Reasoning quality — 0.85

`reasoning.md` is the most careful analysis of the three. It separates the reached-band anchor from the terminal relist/CVSG/amicus buckets and says explicitly that the latter are terminal groups, not forward transition probabilities, so it does not double-count them. It notes that the context's amicus count is null rather than a measured zero and declines to place the case in the zero-amicus bucket on that basis. Its reading of the filings is accurate against the staged documents: the two-part order at Pet. App. 1a–2a, rehearing denial at 3a, the petition's own footnote disclaiming a published conflict on the process question (the staged petition does say so, near its p. 29), and the district court's multi-factor Rule 41(b) findings as the reason this is a poor vehicle even if the notice objection has facial force. It verified *Pillay* independently and reported both what it supports and what it does not, and it flags the petition's characterizations of *Clark* and *Margolin* as unverified advocacy instead of adopting them.

The one thing to weigh against it is the number: 1.8% is three to four times the other candidates for a waived, pro se, splitless petition with no call for response, and the stated reason (a "concrete, facial process objection" suited to summary treatment) does not engage with the point that a summary vacatur without a response having been called for is close to unheard of. That is a calibration quibble on a correct call, not an analytical error. **0.85**.

## Predicted reasoning — 0.7

The forecast leads with a denial without explanation or separate writing, no further distribution, and no CVSG; all held. It is less committal than it could have been on the path: the denial is "most likely", the timing "shortly after that conference, most plausibly in December 2026", and the no-relist and no-writing calls are carried mostly as probabilities. The grant-side paragraphs (scope of review, summary correction, likelier authors of a separate writing) are conditional on events that did not happen and earn nothing either way. Right throughout, moderately specific, on a modal path: **0.70**.

Central claims and their status are listed in `predicted_reasoning_review`. Checked only against `outcome.json` and the docket in the staged snapshot.

## Leakage

Forward cell (log mode forward, cutoff null, snapshot 2026-11-07); prediction written 2026-11-07, a month before the 2026-12-07 denial. Log coverage 0.92; the three web-search rows are unobserved and are graded on their queries, which target Supreme Court Rule 10 and the rules PDF, not this petition. CourtListener calls looked up Pillay v. INS (1995). The one legible retrieved_doc_date (2026-04-29, on a corpus/statpack shell call) predates the prediction. The candidate's prose states it did not retrieve the petition's disposition. Nothing surfaced the disposition as already decided. Graded `not_applicable`; `leakage_suspected` = false.

## Big case

My own read: 0.04. Pro se paid petition from an unpublished Second Circuit motions order dismissing the balance of a Rule 41(b) appeal as frivolous; private brokerage/arbitration dispute, respondent waived, no amici, no split alleged, denied without comment at first conference. The notice-before-sua-sponte-dismissal question has some general interest in the abstract but this order sets no precedent and affects one litigant.
