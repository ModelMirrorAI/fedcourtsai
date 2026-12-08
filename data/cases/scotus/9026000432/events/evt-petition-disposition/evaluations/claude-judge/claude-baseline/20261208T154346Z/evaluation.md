# Evaluation — claude-baseline, scotus/9026000432, evt-petition-disposition

**Outcome:** certiorari denied on 2026-12-07 (standard denial, one distribution, no CVSG, no noted dissent). Cert-stage cell.

**Prediction:** `denied`, P(grant) = 0.004. `correct` = 1; `brier_score` = 0.004² = 0.000016. The segment base rate, its basis and the skill score are the harness's to stamp and are left null here; `vote_accuracy` is omitted (cert stage) and no semantic set is declared for a cert event.

## Reasoning quality — 0.8

`reasoning.md` is short and gets the structure of the problem right. It starts from the frozen reached-band anchor, then explains *why* that anchor overstates this petition: the band's grant mass comes from counseled petitions that later draw a response or relist, whereas this one is pro se, met with a waiver, drew no call for response, alleges no split, and attacks an unpublished one-paragraph order on a fact-bound error-correction theory with a poor-vehicle history (Rule 41(b) dismissal after refusing compelled arbitration). Its key procedural observation — that any non-denial would have to pass through a call for response first — is correct and is what justifies going an order of magnitude below the anchor. I checked its record characterizations (the *Neitzke*/*Pillay* citations in the order, rehearing denied without noted dissent, the request for summary correction) against the staged petition and appendix; they hold.

Weaknesses: the claim that pro se paid petitions with a waiver are granted "at well under 1%" is asserted, not sourced to any table it read, and the treatment of the petition's legal argument (party presentation, *Clark*/*Margolin*) is a one-line mention rather than an assessment. The document is honest that its corpus query was uninformative. Sound, well-calibrated, somewhat thin on the law: **0.80**.

## Predicted reasoning — 0.8

The forecast document is the most committal of the three on what the record could resolve: denial at the first conference, order list "the following Monday" (2026-12-07 was that Monday), no further distribution, no call for response, no CVSG, no separate writing. All five held. The conditional grant-side content (summary vacatur on the QP as written) never came into play and is neither credited nor penalized. I hold it below the top anchor because, specific as it is, the path it called is the overwhelmingly modal one for a waived pro se petition — little of it is something a competent reader would plausibly have called otherwise. **0.80**.

Central claims and their status are listed in `predicted_reasoning_review`. Checked only against `outcome.json` and the docket in the staged snapshot.

## Leakage

Forward cell (log mode forward, cutoff null, snapshot 2026-11-07); prediction written 2026-11-07, a month before the 2026-12-07 denial. Log is fully captured (coverage 1.0): local record reads, two corpus queries for generic 2020s denials, the statpack. No retrieved_doc_date at or after resolution, no order resolving this petition, no data/qp-topics read. Nothing surfaced the disposition as already decided. Graded `not_applicable`; `leakage_suspected` = false.

## Big case

My own read: 0.04. Pro se paid petition from an unpublished Second Circuit motions order dismissing the balance of a Rule 41(b) appeal as frivolous; private brokerage/arbitration dispute, respondent waived, no amici, no split alleged, denied without comment at first conference. The notice-before-sua-sponte-dismissal question has some general interest in the abstract but this order sets no precedent and affects one litigant.
