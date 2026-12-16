# Evaluation of `codex-baseline`

## Outcome and Quantitative Summary

- **Stage / Event:** `cert` (`evt-order-call-for-response-disposition`, `moment: response-requested`)
- **Predicted vs. Actual Disposition:** Predicted `denied` (`probability`: `0.28`) against actual `denied` (`actual_granted`: `0`, resolved `2026-12-14`) → `correct = 1`, `brier_score = 0.0784`.
- **Base-Rate Reference:** Segment base-rate anchoring and Brier skill are computed and stamped by the harness as the stamped segment base rate. For qualitative grading of `codex-baseline`'s base-rate arithmetic, `reasoning.md` was checked against the reconstructed historical statpack in force at prediction time (`uv run fedcourts statpack-at`, build `7bcde3b105cb`, `sha256:84feb6798b6407fea2a17fed92c36d8a8db71d12850a967d840f018295ba4641`), which differs from the later committed pack.

## Reasoning Quality (`0.86`)

`codex-baseline` delivered the most rigorous and thoroughly verified legal and statistical analysis in this cell.

**Strengths:**
1. **Exact base-rate discipline:** Checked against historical statpack build `7bcde3b105cb`, `codex-baseline` accurately pooled all nine strictly prior Terms (OT2017–OT2025) of `sal-v4`'s `baseline` band reached (risk-set) figures, properly excluded the in-progress OT2026 row, distinguished reached risk-set rates from terminal relist and amicus cuts, and avoided compounding correlated likelihood ratios.
2. **Primary-source verification of the First Circuit opinion:** Rather than accepting the petition's broad characterization at face value, `codex-baseline` checked Appendix A (`appendix.txt`, App. 20a–26a) directly and identified every major vehicle weakness that the Commonwealth's subsequent Brief in Opposition later emphasized:
   - The First Circuit treated the Massachusetts Place Regulation (`603 C.M.R. § 28.03(1)(e)`) as imposing a logistical off-site burden rather than denying special-education benefits outright or barring private schooling.
   - Petitioners pleaded no Free Exercise claim despite enrolling their children in Jewish private schools, separating the case from the *Trinity Lutheran* / *Espinoza* / *Carson* line.
   - The First Circuit endorsed Respondents' threshold state-law argument that `M.G.L. c. 71B` did not establish a baseline state statutory entitlement to *on-site* private-school services in the first place.
   - The asserted five-court split mixed a 1971 Michigan Supreme Court decision (*Traverse City*), four public-employee patronage/retaliation cases (*Stough*, *Peterson*, *Barrow*, *Barrett*), and a 1961 Alaska school-transportation decision (*Matthews*) rather than a square federal conflict over service-delivery location.

**Limitations:**
1. **Upward probability calibration (`0.28`):** Having diagnosed the exact state-law threshold obstacle, logistical-only burden, missing Free Exercise claim, and thin split that ultimately produced an immediate first-conference denial after the response was filed, `codex-baseline` still adjusted upward more aggressively than warranted from the risk-set anchor to `0.28` on the strength of the pre-BIO Call for Response and amicus filings.
2. **Minor docket count slip:** `codex-baseline` stated that six docket entries identified supporting amicus briefs in the August 21 snapshot, whereas seven amicus briefs had been docketed by August 20, 2026 (one on August 19 from NCLA and six on August 20).

## Predicted reasoning (`0.80`)

`codex-baseline`'s `predicted_reasoning.md` was coherent, well-structured, and right on every resolved procedural and dispositive call:
- **Central borne-out claims:** It correctly forecast (1) denial without opinion after receipt of the requested response, (2) a routine post-response redistribution distinct from a post-conference relist sequence (actual `distribution_count: 2`, with one post-BIO/reply distribution on November 24, 2026 for the December 11 conference and immediate denial on December 14 with zero post-conference relists), (3) no CVSG (`cvsg_date: null`), and (4) no separate dissent or statement accompanying the denial (`noted_dissent_from_denial: false`).
- **Unresolved conditional claims:** Its two paragraphs forecasting plenary review (`12%` conditional summary-disposition route) and a service-location framing of the single question presented were conditional on a grant and therefore unresolved.
- **Calibration against anchors:** Distinguishing the mechanical post-CFR redistribution from substantive post-conference relisting was genuinely informative given the seven amicus briefs and Call for Response. The score sits at `0.80` rather than higher because the conference-trajectory language hedged modestly ("ordinarily followed by a decision within the next few conferences"; "one or two further distributions are more plausible than a long sequence") rather than committing crisply to a first-conference denial.

## Leakage Audit

- **Mode:** `forward` (`created_at: 2026-10-29T17:07:19Z`, resolved `2026-12-14`).
- **Audit findings:** Clean (`retrieved_outcome_material: false`, `influenced_prediction: "not_applicable"`, `leakage_suspected: false`). The petition was genuinely unresolved when `codex-baseline` ran (even the Brief in Opposition was not filed until November 10, 2026). All 59 logged tool calls were audited and stayed strictly within provisioned inputs, historical priors, general precedent PDFs (*Koontz*, *Espinoza*), and explicit `data/qp-topics` exclusion.
