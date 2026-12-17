# Evaluation — `gemini-baseline` (`scotus/9026000096` / `evt-order-relist-disposition`)

## Outcome and Quantitative Summary

On December 16, 2026, the Supreme Court entered a standard plenary grant order (`actual_disposition = "granted"`, `actual_granted = 1`, `disposition_route = "plenary"`, `disposition_basis = "standard"`) following the petition's second conference distribution (`signals.distribution_count = 2`, `cvsg_date = null`, `writing_roles = null`).

- **Predicted disposition**: `"granted"` (`correct = 1`)
- **Predicted grant probability**: `0.77` (`brier_score = 0.0529`; beat the stamped segment base rate, with `segment_base_rate`, `base_rate_basis`, and `brier_skill_score` stamped by the harness)
- **Reasoning quality (`reasoning.md`)**: `0.88`
- **Predicted reasoning quality (`predicted_reasoning.md`)**: `0.72`
- **Leakage**: `not_applicable` (`leakage_suspected = false`; genuine forward run on `2026-12-07T17:07:31Z`, nine days prior to the `2026-12-16` grant order)

## Assessment of `reasoning.md` (`0.88`)

`gemini-baseline` delivered a rigorous, thorough, and quantitatively transparent cert-stage analysis that combined exact empirical base-rate conditioning with close statutory engagement across all three briefs and the Ninth Circuit opinions below. Candidate base-rate figures were verified against the prediction-time statpack build `17af8b835a9e` (`sha256:2b5675e96b1ab1ce0cc5be1239376484033d1384e31c6becac07bf2416bc3dd5`, rebuilt via `fedcourts statpack-at`), matching the exact counts in force when the prediction ran.

**What worked well:**
1. **Exact empirical decomposition and anti-double-counting discipline**: `gemini-baseline` verified every count in prediction-time statpack build `17af8b835a9e`—including the 221 resolved `federal`-band petitions (`116` plenary grants, `46` GVRs, `52` denials, `7` dismissals), the frozen `cert_anchor` and `cert_amicus_line` references, and the paid `relist_bucket` tiers (`10,328`, `2,530`, `498`, `485` resolved)—and supplemented them with live OT2025/OT2026 federal-petition comparators from the corpus (`26-210`, `26-239`, `26-204`, `25-1103`, `25-1343`). It explicitly constructed a four-way probability partition (`0.61` plenary grant, `0.16` *Munsingwear* GVR, `0.22` denial, `0.01` Rule 46 dismissal) whose conditional ratios reconciled cleanly across all declared claims.
2. **Comprehensive engagement with the statutory and vehicle arguments**: It analyzed both sides' strongest textual and structural points with precision—contrasting FLPMA's `"without regard to how the United States acquired ownership"` (`43 U.S.C. 1702(e)`) and Judge Tung's seven-judge en banc dissent (`173 F.4th 1012`) against `"only"` in § 5 of the 1900 Act (`31 Stat. 676`), FLPMA's anti-implied-repeal and savings provisions (`§ 701(f)`, `43 U.S.C. 1701(b), 1732(a)`), Congress's express repeal of 251 prior land statutes including the 1926 Fort Hall isolated-tracts statute (`90 Stat. 2790`), *Exxon Mobil Corp. v. Corporación Cimex, S.A. (Cuba)*, `146 S. Ct. 1909 (2026)`, and the Tribes' itemized rebuttal of Interior's 35 statutory comparators.

**Flaws keeping the score below `0.90+`:**
1. **Inapposite citation of *Repsis* alongside *Herrera***: In Section 3, `gemini-baseline` cited *Herrera v. Wyoming*, 587 U.S. 329, 341 (2019), **and** *Crow Tribe of Indians v. Repsis*, 73 F.3d 982 (10th Cir. 1995), together as joint authority for treating the 1898 Agreement's public-domain clause as a self-executing treaty termination point. Verification of *Herrera* via CourtListener confirms that while *Herrera*, 587 U.S. at 341 (cited in the SG's reply) states the treaty-termination-point inquiry, *Herrera* expressly **repudiated** *Repsis* on both statehood abrogation and whether forest creation categorically terminated hunting rights, making *Repsis* an unsound supporting citation to pair with *Herrera*.
2. **Over-weighting the legislative-hold relist hypothesis**: Relying on web-search snippets rather than inspecting the House-engrossed FY2027 NDAA text directly, `gemini-baseline` leaned too heavily into the assumption that the Court would hold or relist the petition again during December lame-duck negotiations (`relist-increment = 0.56`), slightly depressing its headline grant probability (`0.77`) relative to the cell's strongest calibration.

## Predicted reasoning (`0.72`)

`gemini-baseline`'s forecast document (`predicted_reasoning.md`) committed specifically and accurately to the substantive cert disposition and route, but missed the immediate procedural-trajectory claim with which it opened the document:

1. **Further relists (`distribution_count >= 3`) as the single likeliest immediate step (`not-borne-out`)**: Section 1 led with the explicit forecast that *"the single likeliest immediate step is at least one additional relist (`relist-increment = 0.56`, pushing `distribution_count` to 3 or more) so the Court can see whether § 1091(b) survives into the enacted NDAA."* In fact, the Court granted certiorari directly out of the December 11 conference without a second relist (`signals.distribution_count = 2`, order entered December 16, 2026).
2. **Standard unsigned plenary grant on the SG's single question presented (`borne-out`)**: On the core disposition and route, `gemini-baseline` committed clearly to a standard unsigned plenary grant order (`disposition = granted`, plenary route) on the Solicitor General's single question presented, explicitly ruling out summary reversal on the certiorari papers. That central call held completely (`actual_disposition = "granted"`, `disposition_route = "plenary"`, `disposition_basis = "standard"`, `writing_roles = null`).
3. **No CVSG and no separate cert-order writing (`borne-out`)**: Both held (`signals.cvsg_date = null`, `writing_roles = null`), though no-CVSG on an SG petition is structural.
4. **Companion No. 26-109 handling and conditional/merits branches (`unresolved`)**: Hedging between consolidating No. 26-109 and holding it pending No. 26-96 could not be fully settled from No. 26-96's staged docket alone (`unresolved`), and the conditional *Munsingwear* GVR, conditional denial-dissent analysis, and detailed post-argument merits vote/authorship projections were neither triggered nor tested by this cert grant order (`unresolved`).

Under the rubric's `0.75` anchor—specific central claims mostly borne out, with one prominent procedural call failing—`0.72` reflects strong specificity on the plenary grant route offset by leading with a missed second-relist call.

## Leakage and Big-Case Notes

- **Leakage**: Clean forward run (`2026-12-07T17:07:31Z` vs. `resolved_at = 2026-12-16`). All 30 logged calls carry `result_capture = "unobserved"` (`result_capture_coverage = 0.0`, standing engine telemetry shape); auditing the queries themselves confirms only pre-resolution corpus queries, CourtListener lookups of the Ninth Circuit decisions below and companion docket `26-109`, and five `websearch` queries on `S. 4784` and December 7 relist context.
- **Big-case read (`0.68`)**: Independent evaluator stakes score is `0.68`, reflecting a major Western public-lands and Indian cession-act plenary grant with Superfund-remediation and multi-state amicus stakes, below landmark constitutional or nationwide structural cases.
