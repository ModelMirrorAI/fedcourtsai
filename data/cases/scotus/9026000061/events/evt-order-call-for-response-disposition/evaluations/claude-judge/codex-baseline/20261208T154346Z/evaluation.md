# Evaluation — codex-baseline

This is a **cert** cell (moment `response-requested`), run **forward**. The petition was denied on 2026-12-07 with no noted dissent, after one further distribution (Nov 04, for the 12/4/2026 conference) and no CVSG. The segment base rate, its basis and the Brier skill score are the harness's to stamp and are left null here; `claim_scores` is likewise computed in code. `vote_accuracy` is omitted because this is not a merits cell, and no semantic set is declared on a cert cell.

## Outcome scoring

- Predicted `denied` at P(grant) 0.18; actual `denied`. `correct` = 1, `brier_score` = 0.18² = 0.0324.

## Reasoning quality — 0.68

**What held up.** The anchor is correctly drawn: the pooled `baseline` reached rate over Terms 2017–2025 (5.1%, weighted n ≈ 12,900) matches the sal-v4 band table in the statpack build in force at prediction time (`7bcde3b105cb`, rebuilt with `statpack-at`). The document is careful about what the cross-cuts are (terminal, unconditioned, correlated) and declines to multiply them. Its strongest move is reading the opinion below rather than the petition's account of it: the appendix does say an original selection and arrangement can include both protectable and unprotectable elements, which makes the case look like an application dispute and a weak vehicle. It also spotted the petition's footnote on the pending en banc *Sedlik* rehearing as a reason for the Court to wait. The staged brief in opposition later pressed both points.

**What did not.** Having identified two substantial reasons to deny, the document still moved from 5.1% to 18%, about three and a half times the anchor, on the strength of the response request, three amicus briefs and a published opinion. It concedes the size of that move is judgmental. The result was the least well calibrated of the three numbers on this outcome, though a single denial cannot show 18% was wrong. The retrieval limits are disclosed candidly, including that the split was not independently verified.

## Predicted reasoning — 0.70

Central claims: denial without a separate writing; at least one further distribution with a modal path of one distribution then denial at the first fully briefed consideration; no CVSG; disposition in late 2026 or early 2027. All four were borne out by the docket and the outcome. The document names the modal path specifically, which is the part a reader could have called otherwise, but it surrounds it with live alternatives (a 15% CVSG chance, genuine relists, a hold for *Sedlik*) that did not occur. The alternative-path claim is marked not borne out and costs little because it was never the lead call. The "if granted" content is conditional on an event that did not happen and earns neither credit nor penalty. Specific and right on the main path, but hedged enough to sit below the 0.75 anchor.

## Leakage

Forward mode, so `not_applicable`. I checked rather than assumed: no logged call carries a document date on or after 2026-12-07, the three uncaptured web-search rows query other courts' authorities rather than this docket, and the prose reads nothing off a later docket state. `leakage_suspected` = false.

## Big case — 0.35

My own read: a doctrinally meaningful private copyright dispute on a famous film with three cert-stage amici, but not constitutional or governmental, and it ended in an unexplained denial.
