# Evaluation — claude-baseline

**Outcome:** petition denied 2026-12-07 after a single distribution (SG waived; conference of 12/4/2026); no CVSG, no noted dissent. Cert-stage arrival cell, forward mode.

**Scores.** Predicted `denied` at P(grant) = 0.008 → `correct` = 1, Brier = 0.000064. Base rate and skill are the harness's to stamp.

## Reasoning (`reasoning_quality` 0.9)

The strongest analysis of the cell. It identifies the correct arrival anchor (the baseline band's reached rate pooled over strictly prior Terms, explicitly declining the relist-0 terminal figure) and then gives case-specific, verifiable reasons to go far below it:

- Contract Disputes Act appeals lie exclusively in the Federal Circuit, so no circuit conflict is possible and the petition is pure error correction.
- It read the Federal Circuit opinion below and found that two of the three theories behind the questions presented were held forfeited and the third lost on substantial-evidence review of a Board finding — a concrete vehicle defect, consistent with what the petition itself concedes.
- A thin, three-citation petition with no amici, and a government respondent likely to waive, which is exactly what happened.

Uncertainty is stated honestly (no BIO yet, SCOTUS docket not yet indexed, GVR-after-confession residual). The only reservations are small: 0.8% is a touch aggressive as a floor given acknowledged model uncertainty, and the corpus query added nothing. The outcome — waiver, single conference, summary denial — tracks the analysis closely.

## Predicted reasoning (`predicted_reasoning_quality` 0.95)

Central claims: denial by one-line order in December 2026 or early January 2027; SG waiver; exactly one distribution for a late-November/December conference with no relist; no CVSG; no separate writing. Every one was borne out on the staged docket (waiver Nov 2, distributed for the 12/4 conference, denied Dec 7). The waiver and the conference window are calls a competent reader could have made otherwise (the government files oppositions to many paid petitions, and timing could have slipped past January with a requested response), so the document earns the top band on specificity. The which-question, summary-route and if-granted passages are conditional on a grant that never came and earn neither credit nor penalty. Held just below 1.0 because the denial itself was the heavy favourite.

## Leakage

Forward cell, predicted two months before resolution. The only case-specific retrieval was the Federal Circuit decision below, dated 2026-06-30 — legitimate pre-event material. `not_applicable`.
