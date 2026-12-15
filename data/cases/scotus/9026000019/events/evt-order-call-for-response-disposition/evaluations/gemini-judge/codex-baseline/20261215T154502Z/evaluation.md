# Evaluation of `codex-baseline` — *Allison Nguyen v. Louisiana* (`evt-order-call-for-response-disposition`)

## Outcome and Quantitative Summary

- **Predicted disposition:** `denied` (`granted: 0`, `probability: 0.12`)
- **Actual outcome:** `denied` (`actual_granted: 0`, resolved `2026-12-14`, `distribution_count: 2`, `cvsg_date: null`, `noted_dissent_from_denial: false`)
- **Accuracy & Brier score:** `correct = 1`, `brier_score = 0.0144` (compared at stamp time against the stamped segment base rate)
- **Reasoning quality (`reasoning.md`):** `0.92`
- **Predicted reasoning quality (`predicted_reasoning.md`):** `0.95`
- **Leakage:** `not_applicable` (`mode: forward`, `retrieved_outcome_material: false`, `leakage_suspected: false`)

## Assessment of `reasoning.md` (`reasoning_quality = 0.92`)

`codex-baseline` produced a thorough, primary-source-verified, and deeply attentive analysis of the record and governing law.

1. **Record mastery and vehicle diagnosis:** Unlike shallower reads of the 82-page appendix, `codex-baseline` read through the entire state-court record (`appendix.txt`) from the `2026-09-09` post-CFR snapshot (before Louisiana's Brief in Opposition was filed) and identified every material procedural and vehicle complication:
   - **Pre-existing felony firearm disability:** From the trial summary in the Louisiana Fifth Circuit's opinion (`App. 12a, 30a, 35a`), `codex-baseline` spotted that petitioner testified she was already on active felony probation for Aggravated Battery, and recognized that this severely impaired causation on her claim that *this* misdemeanor conviction stripped her Second Amendment rights. When Respondent later filed its Brief in Opposition on November 6, 2026, **Point I of the BIO (`BIO 5–13`) led with this exact vehicle objection**.
   - **28 U.S.C. § 1257(a) finality question:** `codex-baseline` identified the Fifth Circuit's errors-patent remand instructing the trial court to resentence petitioner in accordance with La. R.S. 14:35.3(C)'s 48-hour benefit-restriction requirement (`App. 40a–42a`), properly flagging potential § 1257(a) finality doubts under *Flynt v. Ohio*, 451 U.S. 619, 620 (1981), and *Cox Broadcasting Corp. v. Cohn*, 420 U.S. 469 (1975).
   - **Procedural preservation vs. merits reach below:** `codex-baseline` accurately tracked all lower-court filings and citations—the May 14, 2025 bench trial (`App. 47a–48a`), the June 13, 2025 pretrial writ denial in `No. 25-K-255` (`App. 43a–46a`), the November 12, 2025 post-trial affirmance/remand in `No. 25-KP-312` (`App. 3a–42a`), the May 12, 2026 Louisiana Supreme Court writ denial in `No. 2025-K-01475` with Justice Hughes noting he would grant (`App. 1a–2a`), and the protective order (`App. 49a–52a`)—and rightly observed that although the Fifth Circuit noted untimely notice, lack of Louisiana Attorney General service, and law-of-the-case hurdles (`App. 35a–38a`), it still rejected the Sixth Amendment claim on the merits (`App. 38a–39a`).

2. **Doctrinal and citation accuracy:** Every precedent and statutory citation checked out cleanly against primary sources via CourtListener. `codex-baseline` accurately applied *Baldwin v. New York*, 399 U.S. 66 (1970), *Blanton v. City of North Las Vegas*, 489 U.S. 538 (1989), *United States v. Nachtigal*, 507 U.S. 1 (1993), and *Lewis v. United States*, 518 U.S. 322 (1996); correctly distinguished *Andersen v. Eighth Judicial District Court*, 135 Nev. 321, 448 P.3d 1120 (2019), because Nevada imposed a lifetime *state-law* firearm ban curable only by pardon whereas La. R.S. 14:95.10(E) carries a 10-year cleansing period; and accurately synthesized *United States v. Chavez*, 204 F.3d 1305 (11th Cir. 2000), *State ex rel. McDougall v. Strohson*, 190 Ariz. 120, 945 P.2d 1251 (1997), *Medhin v. United States*, 308 A.3d 1242 (D.C. 2024), and *Richter v. Fairbanks*, 903 F.2d 1202 (8th Cir. 1990).

3. **Base-rate discipline and calibration:** Because the committed statpack has advanced to `sal-v10` since `codex-baseline` ran under `sal-v4` (`run_id: 20261029T212853Z`), `codex-baseline`'s base-rate figures were checked against the reconstructed statpack build in force at prediction time (`build_sha: 7bcde3b105cb212283905eda17b827efc188e80c`, `digest: sha256:84feb6798b6407fea2a17fed92c36d8a8db71d12850a967d840f018295ba4641`). Every pooled and marginal figure cited in `reasoning.md` matched that build exactly, while the cell's formal skill score is evaluated against the stamped segment base rate. The one mild blemish holding `reasoning_quality` at `0.92` rather than `1.0` is calibration generosity: having uncovered *both* an active felony-probation causation defect *and* a pending resentencing remand inside a six-page, zero-amicus petition that didn't even squarely implicate *Andersen*'s permanent state-ban split, `P(any grant) = 0.12` remained slightly high for post-BIO survival once Respondent put those defects before the Court.

## Predicted reasoning

`codex-baseline`'s forecast document (`predicted_reasoning.md`) receives **`0.95`**. Graded strictly against the realized record (`2026-12-14.json`, `brief-in-opposition.txt`, and `outcome.json`), every testable central commitment in the document was specific, discriminating, and borne out:

- **Disposition and timing:** Forecast denial of certiorari after receiving Louisiana's requested response and allowing the ordinary reply window — **borne out** (BIO filed November 6, 2026 after a 30-day extension; reply filed November 13, 2026; certiorari denied December 14, 2026).
- **Conference trajectory and interim signals:** Forecast a single post-response redistribution to a late-autumn or early-winter conference (`relist-increment` = 97%) with a clean denial at that first post-response conference rather than a multi-relist grant track, and no CVSG (`cvsg-increment` = 1%) — **borne out** (redistributed once on November 24, 2026 for the December 11, 2026 conference, `distribution_count = 2`, `cvsg_date = null`, denied December 14, 2026).
- **Predicted BIO obstacles:** Forecast that Louisiana's BIO would press *Blanton*/*Chavez*, distinguish *Andersen* via La. R.S. 14:95.10's 10-year ban, highlight Nguyen's existing aggravated-battery felony probation as muddying firearm-disability causation, and note the Fifth Circuit's resentencing remand — **borne out** in `brief-in-opposition.txt` (`BIO 3, 5–21`).
- **Separate writings:** Forecast an unexplained order-list denial with most likely no noted dissent (`dissent-from-denial` = 7%) — **borne out** (`noted_dissent_from_denial = false`).
- **Conditional grant framing:** Its discussion of plenary review versus summary disposition conditional on a grant is **unresolved** (untested given the denial, and not counted against the forecast).

## Leakage Audit

Clean forward cell (`mode: forward`, `influenced_prediction: not_applicable`, `retrieved_outcome_material: false`, `leakage_suspected: false`). The prediction ran on October 29, 2026—more than six weeks before the December 14, 2026 denial and a week before Respondent's November 6, 2026 BIO was filed. Inspection of all 44 calls in `retrieval_log.json` confirmed no access to `data/qp-topics/` and no queries seeking post-cutoff filings or the disposition of *Nguyen v. Louisiana*.
