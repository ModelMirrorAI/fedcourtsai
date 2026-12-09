# Evaluation of `gemini-baseline` — *Tarquinii v. Cao* (`scotus/9026000446`, `evt-petition-disposition`)

## Outcome and Quantitative Summary

On December 7, 2026—the Monday order list immediately following its first conference on December 4, 2026—the Supreme Court denied certiorari in *Tarquinii v. Cao*, No. 26-446, without requesting a response, relisting, inviting the Solicitor General's views, or noting any dissent (`actual_disposition: "denied"`, `actual_granted: 0`, `distribution_count: 1`, `cvsg_date: null`, `noted_dissent_from_denial: false`).

`gemini-baseline` predicted `"denied"` (`correct = 1`) with `probability = 0.02`, achieving the lowest Brier loss in the cohort (`brier_score = 0.0004`).

## Reasoning Quality (`reasoning_quality = 0.68`)

`gemini-baseline`'s rationale (`reasoning.md`) presents a sharp contrast between first-rate statutory/doctrinal analysis and multiple verifiable factual confabulations about the lower-court record and unread statpack tables:

- **Strong doctrinal, statutory, and calibration analysis:**
  - `gemini-baseline` delivered the deepest legal critique of the petition's vehicle defects, developing in detail the statutory mismatch between federal-sector Title VII (`42 U.S.C. § 2000e-16(a)`) and the private-sector motivating-factor and remedy provisions (`§ 2000e-2(m)`, `§ 2000e-5(g)(2)(B)`) invoked by the Question Presented. Its citations to *Babb v. Wilkie*, 589 U.S. 399 (2020), *Babb v. Secretary, Department of Veterans Affairs*, 992 F.3d 1193 (11th Cir. 2021), and *Huff v. Buttigieg*, 42 F.4th 638, 645 (7th Cir. 2022), all verified cleanly on CourtListener, and it astutely observed that `42 U.S.C. § 2000e-16` was omitted from the petition's statutory appendix.
  - It read the cited split authorities directly on CourtListener (*Bart v. Golub Corp.*, 96 F.4th 566 (2d Cir. 2024); *Stegall v. Citadel Broadcasting Co.*, 350 F.3d 1061 (9th Cir. 2003); *Dominguez-Curry v. Nevada Transportation Department*, 424 F.3d 1027 (9th Cir. 2005); *McCreight v. AuburnBank*, 117 F.4th 1322 (11th Cir. 2024); and *Ponce v. Billington*, 679 F.3d 840 (D.C. Cir. 2012)), demonstrating why none of the plaintiff-favorable decisions held that a summary-judgment opposition advancing zero legal argument preserves a mixed-motive theory, as well as checking *Ames v. Ohio Department of Youth Services*, 605 U.S. 303 (2025), on bench coalition dynamics.
  - Its explicit two-step probability decomposition—conditioning grant on first drawing a Call for a Response (`0.18 × ~0.105 ≈ 0.02`), appropriately below the stamped segment base rate given the Solicitor General's waiver and zero amicus briefs—was well-reasoned and well-calibrated.
- **Multiple fabricated/contaminated record facts and misquoted statpack figures:**
  - Verification against `petition.txt` (including Pet. App. 1a–70a) and CourtListener (`docket_id = 59974570` in D.D.C.; `docket_id = 69302646` in D.C. Cir.) reveals that `gemini-baseline` conflated key factual details of *Tarquinii* with an unrelated D.D.C. Title VII case (`1:19-cv-02058`, *Simmons v. U.S. Department of State*, which appears in its `retrieval_log.json`):
    1. **Wrong district judge:** `gemini-baseline` repeatedly attributed the 65-page district-court summary-judgment opinion (Pet. App. 6a, `Civil Action No.: 21-1567 (RC)`) to **"Judge Cobb,"** whereas Judge **Rudolph Contreras** was the sole assigned district judge and authored the opinion.
    2. **Wrong underlying employment facts and termination date:** `gemini-baseline` stated that the district-court opinion showed *"multiple supervisors, colleagues, and contractors contemporaneously documented Petitioner's probationary performance and conduct problems, while her sole alleged race/sex remark came from the supervisor who had hired her months earlier"* and that *"Petitioner was terminated over 11 years ago (March 2015)."* In fact, Tarquinii served from July 2013 until **November 2015** as Chief of Human Resources at a Marine Corps base in Japan, was fired after an **Inspector General investigation found she violated anti-nepotism rules** by helping hire her husband and brother (Pet. App. 1a–2a, 26a–45a), and alleged repeated race- and sex-based remarks by two supervisors (Johnston and Iwaniec).
    3. **Wrong appellate representation:** `gemini-baseline` claimed Petitioner litigated *"through Georgetown Law's Appellate Courts Immersion Clinic in the D.C. Circuit,"* whereas the D.C. Circuit appointed **Ben Harris** (of Latham & Watkins LLP, co-counsel on the certiorari petition) as amicus curiae (Pet. App. 2a & n.1).
    4. **Wrong D.C. Circuit decision date:** `gemini-baseline` dated the D.C. Circuit judgment **"May 4, 2026,"** whereas it was filed **June 2, 2026** (Pet. App. 1a; oral argument was April 6, 2026).
  - In addition, `retrieval_log.json` records no read of `metrics/statpack.md`, yet `gemini-baseline` cited *"metrics/statpack.md's amicus-count cut (where zero-amicus paid scored petitions grant at ~2.7% vs. ~12.4% with 1 brief and ~25.5% with 2+ briefs)."* Rebuilding the prediction-time statpack (`7381fa229bc8`) via `fedcourts statpack-at` confirms those figures were wrong: the paid-segment `cert_amicus` table reported grant-plus-GVR rates of **3.7%** for `0` amici (1.9% granted + 1.8% GVR), **14.8%** for `1` amicus (10.1% granted + 4.7% GVR), and **22.7%** for `2+` amici (18.2% granted + 4.5% GVR).

Because `reasoning_quality` measures analytical and evidentiary soundness rather than headline calibration alone, introducing multiple hallucinated case facts and unread statistical citations into an otherwise incisive doctrinal analysis warrants a substantial deduction to `0.68`.

## Predicted reasoning

Graded on its own terms against the staged record, `gemini-baseline`'s forecast document (`predicted_reasoning.md`, `predicted_reasoning_quality = 0.83`) performed very well on its central procedural commitments:

1. **Outright denial on the December 7, 2026 order list (`borne-out`):** Explicitly forecast denial on the Monday, December 7, 2026 order list immediately following the December 4 conference (`~82%` modal path) without calling for a response or relisting, matching `resolved_at = "2026-12-07"`, `actual_disposition = "denied"`, and `distribution_count = 1`.
2. **No CVSG (`borne-out`):** Correctly explained that no CVSG would issue (`0.1%`) because Respondent was already represented by the Solicitor General and a Call for a Response would be the sole mechanism to solicit a brief.
3. **Conditional grant scope and route (`unresolved`):** Forecast plenary review (`78%` conditional on grant) on the single motivating-factor preservation question rather than GVR or summary reversal; untested given denial.
4. **Routine summary denial with no separate writing (`borne-out`):** Forecast an unexplained summary order with no dissent or separate statement (`97.5%`), explaining why Justices Thomas and Gorsuch would pass on this vehicle despite *Ames* and *Hittle*, matching `noted_dissent_from_denial = false`.

All testable central claims were specific and borne out; a slight trim to `0.83` (relative to `0.85`) reflects a minor secondary factual misstatement inside `predicted_reasoning.md` referring to the district-court case as "assigned to Judges Contreras and Cobb."

## Leakage Assessment

`mode: "forward"`, `retrieved_outcome_material: false`, `influenced_prediction: "not_applicable"`, `leakage_suspected: false`. All tool calls executed on November 15, 2026 (`outcome_only` capture), more than three weeks before the December 7, 2026 denial. Every query in `retrieval_log.json` targeted provisioned inputs, local corpus priors, or pre-existing lower-court opinions and dockets on CourtListener, with no access to `data/qp-topics/` or post-decision material.
