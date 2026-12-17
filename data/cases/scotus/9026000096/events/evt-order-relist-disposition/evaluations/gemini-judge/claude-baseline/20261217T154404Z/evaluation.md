# Evaluation — `claude-baseline` (`scotus/9026000096` / `evt-order-relist-disposition`)

## Outcome and Quantitative Summary

On December 16, 2026, the Supreme Court entered a standard plenary grant order (`actual_disposition = "granted"`, `actual_granted = 1`, `disposition_route = "plenary"`, `disposition_basis = "standard"`) following the petition's second conference distribution (`signals.distribution_count = 2`, `cvsg_date = null`, `writing_roles = null`).

- **Predicted disposition**: `"granted"` (`correct = 1`)
- **Predicted grant probability**: `0.79` (`brier_score = 0.0441`; beat the stamped segment base rate, with `segment_base_rate`, `base_rate_basis`, and `brier_skill_score` stamped by the harness)
- **Reasoning quality (`reasoning.md`)**: `0.84`
- **Predicted reasoning quality (`predicted_reasoning.md`)**: `0.86`
- **Leakage**: `not_applicable` (`leakage_suspected = false`; genuine forward run on `2026-12-07T17:07:31Z`, nine days prior to the `2026-12-16` grant order)

## Assessment of `reasoning.md` (`0.84`)

`claude-baseline` produced a well-calibrated, concise cert-stage rationale that properly handled its base-rate anchors and weighed the competing institutional, textual, and legislative considerations without double-counting. Candidate base-rate references were checked against the prediction-time statpack build `17af8b835a9e` (`sha256:2b5675e96b1ab1ce0cc5be1239376484033d1384e31c6becac07bf2416bc3dd5`, rebuilt via `fedcourts statpack-at`).

**What worked well:**
1. **Disciplined base-rate anchoring**: `claude-baseline` anchored on its frozen `federal` petitioner band and `cert_amicus_line` `some` arm, explicitly recognizing that the five cert-stage amicus briefs were already conditioning the amicus-adjusted federal arm rather than compounding each brief as a fresh upward multiplier, while appropriately noting that representation from Idaho's elected leadership and national industry coalitions remained informative within that arm.
2. **Procedural verification**: It read the docket chronology carefully to verify that `distribution_count = 2` reflected a genuine post-conference relist (distributed November 18 for the December 4 conference, then relisted December 7 for the December 11 conference) rather than a pre-conference reschedule.
3. **Balanced legal and vehicle synthesis**: It accurately weighed the Solicitor General's institutional credibility, the seven-judge Ninth Circuit en banc dissent led by Judge Tung, and Interior's claim of 35 analogous statutes across more than four million acres against the absence of a circuit split, the interlocutory remedy posture, the textual force of `"only"` in § 5 of the 1900 Act paired with FLPMA § 701(f)'s express anti-implied-repeal clause and 251 enumerated repeals (including the 1926 Fort Hall isolated-tracts statute), and the pending Senate FY2027 NDAA § 1091(b) ratification provision.
4. **Transparent probability decomposition**: It explicitly separated plenary grant mass (~0.62) from pre-disposition *Munsingwear* GVR mass (~0.17, consistent with `0.79 × 0.22`) and candidly flagged where its legislative timing parameters were subjective estimates.

**Limitations keeping the score below the top tier:**
1. **Thin empirical follow-through on corpus/statpack tables**: After encountering a CLI usage error (`--era modern`), `claude-baseline` ran a single unfiltered `--court scotus --disposition granted --limit 10` query returning mixed older rows and fell back on "a general sense, not a committed table, that relisted SG petitions are granted at a high rate," without consulting the committed prediction-time statpack tables (`build 17af8b835a9e`) on relist buckets and `federal`-band plenary-vs.-GVR splits.
2. **Secondary-source legislative check**: Unlike checking the House and Senate NDAA bill texts directly, `claude-baseline` relied on secondary web snippets from late October 2026 to estimate whether § 1091(b) would survive conference before the Court acted.

## Predicted reasoning (`0.86`)

`claude-baseline`'s forecast document (`predicted_reasoning.md`) earned the highest grade in the cell because it committed clearly and accurately on both of the non-obvious choices resolved by the December 16 order:

1. **Plenary grant on the single question presented (`borne-out`)**: The document led with a routine unsigned grant order setting No. 26-96 for plenary briefing and argument on the single question presented, without reframing the question or entering summary merits relief. The December 16 docket entry (`"Petition GRANTED."`, `disposition_route = "plenary"`, `disposition_basis = "standard"`, `writing_roles = null`) matched that forecast cleanly.
2. **Immediate grant out of the December 11 conference without a second relist (`borne-out`)**: Whereas a reader could plausibly have forecast a legislative hold pushing `distribution_count` to 3 or higher through the close of the 119th Congress, `claude-baseline` committed to an order granting certiorari out of the December 11 conference as slightly more likely than a second relist (`58%` vs. `42%`). The Court granted review with `distribution_count = 2` (no second relist). Naming the December 11 miscellaneous list or December 14 order list rather than Wednesday, December 16 was a minor release-day detail that costs little under the thrust-over-margins rule.
3. **No CVSG (`borne-out`)**: Correctly ruled out given a federal petitioner (`signals.cvsg_date = null`), though largely structural.
4. **Companion No. 26-109 handling and conditional branches (`unresolved`)**: Its preference for holding Simplot's companion petition No. 26-109 rather than consolidating is consistent with the absence of a consolidation notation on No. 26-96's docket, though No. 26-109's post-grant docket is outside the staged record (`unresolved`). Its conditional *Munsingwear* GVR, conditional clean-denial, and post-argument merits alignment forecasts were not tested by this cert-stage grant order (`unresolved`).

## Leakage and Big-Case Notes

- **Leakage**: Clean forward run (`2026-12-07T17:07:31Z` vs. `resolved_at = 2026-12-16`). All 8 logged tool calls carry `result_capture = "captured"` (`result_capture_coverage = 1.0`), consisting of local file reads, two pre-resolution corpus queries, and four `websearch.web_search` checks on the FY2027 NDAA.
- **Big-case read (`0.68`)**: My independent assessment places the case at `0.68`—a substantial plenary statutory grant involving federal public-lands disposal power under FLPMA, Indian cession-act restrictions, a Superfund-adjacent Western land exchange, and a seven-judge Ninth Circuit dissent, though narrower in national and constitutional sweep than top-decile docket blockbusters.
