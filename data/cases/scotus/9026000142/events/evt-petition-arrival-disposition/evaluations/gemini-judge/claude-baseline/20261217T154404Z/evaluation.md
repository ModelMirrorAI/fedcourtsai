# Evaluation of `claude-baseline` — `scotus/9026000142` (`evt-petition-arrival-disposition`)

## Outcome and Quantitative Accuracy

- **Stage / moment:** `cert` / `arrival`
- **Predicted:** `granted` at `P = 0.65`
- **Actual:** `granted` (`actual_granted = 1`, `disposition_route = plenary`, `resolved_at = 2026-12-16`, `distribution_count = 2`, `cvsg_date = null`)
- **Accuracy & Brier:** `correct = 1`, `brier_score = 0.1225`. The baseline comparison (`segment_base_rate`, `brier_skill_score`, and `base_rate_basis`) and mechanical `claim_scores` are computed and stamped by the harness against the stamped segment base rate.

## Reasoning Quality (`0.86`)

`claude-baseline` delivered a thorough, well-grounded arrival-stage analysis in `reasoning.md`.

- **Base-rate discipline:** Verified against the prediction-time statpack build `ab6fb84c09a6` (reconstructed via `fedcourts statpack-at`, rather than the later committed `sal-v10` refresh), `claude-baseline` properly pooled the strictly-prior OT2017–OT2025 `federal`-band risk-set rows under its frozen `sal-v3` context and rightly treated that arrival population—rather than the terminal zero-relist cut—as the baseline anchor.
- **Record comprehension and legal analysis:** Unlike a superficial read of the Question Presented alone, `claude-baseline` examined `petition.txt` (accurately noting that the 157-page extraction truncated the appendix opinions) and identified the actual dispute: whether the Westfall Act imposes a timing bar against post-trial recertification following the three-administration Barr-certify / Garland-decertify / Bondi-recertify sequence. It accurately weighed Judge Menashi's dissent, Judge Chin's rehearing-stage statement, the 2023 D.C. Court of Appeals certified-question backdrop on respondeat superior, the absence of a circuit split, and the constitutional-avoidance appeal of resolving the controversy on statutory Westfall Act grounds rather than reaching the presidential-immunity waiver issue in the companion petition. It also reasoned cleanly about the arrival-moment mechanics of initial distribution, the impossibility of a CVSG when the United States is petitioner, and the absence of any intervening authority supporting a GVR.
- **Calibration limitation:** `claude-baseline` adjusted modestly *downward* below the stamped segment base rate to `0.65`, weighting the splitless posture, the Acting SG's weaker institutional-screen signal after two DOJ position flips, the fact-bound D.C. law backdrop, and the alternative companion-petition vehicle slightly above the Court's appetite for executive-power claims and narrow statutory off-ramps. Although `claude-baseline` still predicted a plenary grant and explicitly flagged its main calibration risk ("if the Court treats this as it treated the OT2025 executive-power docket, 0.65 is too low"), discounting below the federal-band baseline mildly underweighted how compelling an SG-sponsored statutory off-ramp is when an $83.3 million personal judgment (loosely rounded in the prose to "~$100M") stands against the sitting President over a divided Second Circuit en banc denial.

## Predicted reasoning (`0.86`)

`claude-baseline`'s `predicted_reasoning.md` made concrete, falsifiable commitments across disposition, briefing/conference schedule, question scope, and procedural route, and nearly all of them held up on the staged docket:

1. **Plenary grant (`borne-out`):** Committed to plenary certiorari review (`P ≈ 0.65`), matching the December 16, 2026 `"Petition GRANTED."` order (`disposition_route: "plenary"`).
2. **BIO extension, first-distribution window, and relist count (`borne-out`):** Forecast at arrival (three days before respondent's August 19 extension motion) that respondent would obtain a BIO extension into September–October 2026, followed by initial distribution in November or December 2026 and one to two relists. On the realized docket, the BIO deadline was extended on August 20 to October 30, 2026, first distribution occurred November 17, 2026 (for the December 4 Conference), and the petition was relisted once on December 7, 2026 (for the December 11 Conference, `distribution_count = 2`).
3. **Certiorari disposition date (`not-borne-out`):** Expected cert disposition in January–February 2027, whereas the Court granted review roughly two weeks earlier, on December 16, 2026.
4. **Question Presented taken as written (`borne-out`):** Specifically forecast that the Court would take the Question Presented *as written* rather than reformulating it to reach substantive scope-of-office merits or presidential-immunity waiver. The December 16, 2026 order is an unqualified `"Petition GRANTED."` with no reformulation or limitation.
5. **No CVSG and no summary disposition (`borne-out`):** Rightly excluded both a CVSG (`cvsg_date = null`) and a GVR or summary reversal (`disposition_route = plenary`), though the no-CVSG call carries limited discriminating weight with the United States as petitioner.

Downstream expectations regarding spring 2027 oral argument, June 2027 merits resolution, and holding/granting the companion docket are unresolved by this docket's cert-stage record, and the conditional dissent-from-denial discussion was untested. The high specificity of the borne-out schedule, relist, plenary-route, and unmodified-QP calls places the document well above the `0.75` anchor at `0.86`, docked slightly for the two-week calendar slip on disposition timing and moderate probability hedging.

## Leakage and Big-Case Read

- **Leakage (`not_applicable`, `leakage_suspected = false`):** Forward-mode prediction executed on August 16, 2026, four months before the December 16, 2026 grant order. Full result capture (`1.0`) confirms clean reads of provisioned inputs, `metrics/statpack.md`, one empty corpus citation lookup (`549 U.S. 225`), and pre-resolution CourtListener checks of the Second Circuit timeline.
- **Big-case read (`0.78`):** A plenary Supreme Court grant on a Solicitor General petition testing post-trial Westfall Act recertification in an $83.3 million judgment against the sitting President carries major national visibility and institutional executive-liability stakes, tempered by the narrow procedural question under 28 U.S.C. § 2679(d)(2) relative to landmark constitutional holdings.
