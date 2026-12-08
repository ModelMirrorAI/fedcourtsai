# Evaluation — codex-baseline

**Outcome:** petition denied 2026-12-07 (standard denial, no noted dissent, two distributions, no CVSG). Cert-stage cell, forward mode.

**Scores.** Predicted `denied` at P(grant) = 0.18 → `correct` = 1, `brier_score` = 0.18² = 0.0324. The segment base rate, basis and skill score are the harness's to stamp; relative to the stamped segment base rate the forecast was deliberately placed well above the anchor, so on a denial it will not beat the naive baseline. No vote accuracy on a cert cell; no semantic grades on a cert cell. The claims block is scored in code.

## Reasoning quality — 0.80

The rationale is disciplined and sound. It states its information set precisely (petition read, no BIO yet because the response was not due, amicus content unread, lower-court works not independently examined) and treats the petition's assertions as advocacy. The anchor is the prior-Term pooled baseline reached rate, computed from weighted counts rather than averaged percentages. The upward move rests on the right signals — a response called for after waiver, three cert-stage amici, a developed methodological conflict — and the candidate tempered it with an independent check: it read the Second Circuit's *Gaito* decision and correctly observed that the Second Circuit also resolves substantial similarity as a matter of law and filters unprotectable matter, so the split is not the clean jury/no-jury divide the petition frames. It also identified the vehicle weakness that most plausibly explains the denial (a nonfiction source work whose overlap is heavily factual, so a different verbal test might not change the result) and the *Sedlik* en banc percolation point. The explanation that the 94% redistribution figure is procedural rather than a merits-relist signal is exactly right.

What keeps it short of the top: with those cooling factors laid out so clearly, 18% is still more than three times the anchor, and the write-up gives no quantitative basis for the size of the response-request uplift. The direction and the identified risks were right; the magnitude was generous.

## Predicted reasoning — 0.80

Central claims, in the document's order of weight: denial; a fresh distribution after opposition and reply with a modal increment of one; disposition in November–December 2026; no CVSG; an unexplained denial with no separate writing. Every one was borne out by the docket and outcome: BIO Oct 16, reply Nov 3, redistributed Nov 4 for the Dec 4 conference, denied Dec 7 with no writing and no CVSG. The timing window and the "modal increment is one" call are specific claims a reader could have got wrong (a substantive relist or a hold for *Sedlik* were live alternatives). The remaining content (question taken as written, remand rather than liability finding, 88% plenary) is conditional on a grant that did not happen and earns neither credit nor penalty. It is short of 1.0 because the disposition call itself was the modal one for any cert petition and the document hedged the increment ("with two plausible") and the timeline ("material longer tail").

## Leakage

Forward cell; the case was genuinely open on 2026-10-08. The log shows only provisioned inputs, the statpack, and lookups of a 2010 Second Circuit precedent; two web-search rows are unobserved but their queries are aimed at that precedent. Nothing dated on or after the resolution, nothing presupposing the outcome. `not_applicable`.
