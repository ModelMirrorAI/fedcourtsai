# Evaluation of `gemini-baseline` — *Allison Nguyen v. Louisiana* (`evt-order-call-for-response-disposition`)

## Outcome and Quantitative Summary

- **Predicted disposition:** `denied` (`granted: 0`, `probability: 0.06`)
- **Actual outcome:** `denied` (`actual_granted: 0`, resolved `2026-12-14`, `distribution_count: 2`, `cvsg_date: null`, `noted_dissent_from_denial: false`)
- **Accuracy & Brier score:** `correct = 1`, `brier_score = 0.0036` (compared at stamp time against the stamped segment base rate)
- **Reasoning quality (`reasoning.md`):** `0.38`
- **Predicted reasoning quality (`predicted_reasoning.md`):** `0.72`
- **Leakage:** `not_applicable` (`mode: forward`, `retrieved_outcome_material: false`, `leakage_suspected: false`)

## Assessment of `reasoning.md` (`reasoning_quality = 0.38`)

`gemini-baseline`'s quantitative probability (`0.06`) was well calibrated, its base-rate figures matched the statpack build in force when it ran (`build_sha: 7bcde3b105cb212283905eda17b827efc188e80c`, `digest: sha256:84feb6798b6407fea2a17fed92c36d8a8db71d12850a967d840f018295ba4641`), and its synthesis of out-of-state and federal Sixth Amendment petty-offense cases (*Blanton v. City of North Las Vegas*, 489 U.S. 538 (1989); *Andersen v. Eighth Judicial District Court*, 135 Nev. 321, 448 P.3d 1120 (2019); *United States v. Chavez*, 204 F.3d 1305 (11th Cir. 2000); *State ex rel. McDougall v. Strohson*, 190 Ariz. 120, 945 P.2d 1251 (1997); *Bado v. United States*, 186 A.3d 1243 (D.C. 2018); *People v. Suazo*, 32 N.Y.3d 491 (2018)) and of La. R.S. 14:95.10(E)'s 10-year cleansing period was doctrinally sound.

However, primary-source verification via CourtListener MCP and direct checks against the provisioned record (`2026-09-09` / `2026-12-14.json`, `petition.txt`, and `appendix.txt`) exposed severe factual and citation-fidelity fabrications in `reasoning.md` (repeated in `retrieval.md`):

1. **Fabricated holding and pinpoint citation for *State v. Acevedo*, 18-683 (La. App. 5 Cir. 6/30/20), 307 So. 3d 322:**
   - `gemini-baseline` asserts that under *State v. Acevedo*, `"307 So. 3d 322, 329–31, Louisiana courts have consistently held that first-offense misdemeanor domestic abuse battery (La. R.S. 14:35.3(C)) is a petty offense punishable by at most six months' imprisonment, and that collateral firearm prohibitions do not trigger a jury-trial right"`, and cites `"Acevedo, 307 So. 3d at 330"` as distinguishing *Andersen* based on La. R.S. 14:95.10(E)'s 10-year ban.
   - **Verified primary-source text (CourtListener `opinion_id=11670250`):** *State v. Acevedo*, 307 So. 3d 322, is a short opinion on remand after *Ramos v. Louisiana* vacating a non-unanimous 12-person jury conviction for **felony possession of over 400 grams of cocaine under La. R.S. 40:967(F)** (punishable by 15–30 years at hard labor). Pages `329–31` and `330` do not exist in *Acevedo*, and the opinion never mentions domestic abuse battery, La. R.S. 14:35.3, La. R.S. 14:95.10, firearm restrictions, or *Andersen*. The Louisiana Fifth Circuit's pretrial writ order (`App. 45a`) merely cited *Acevedo* in a string cite for the boilerplate proposition (`307 So. 3d at 324`) that Sixth Amendment jury-trial rights attach only to offenses punishable by more than six months' imprisonment.

2. **Confabulated lower-court docket numbers, dates, appendix citations, and holdings:**
   - `gemini-baseline` cites the post-trial appellate opinion as **`25-K-572`** decided **January 28, 2026** (`App. 18a–20a`), involving `"three fact-bound trial claims (self-defense sufficiency, witness sequestration, and impeachment)"`, and claims it refused to revisit the jury claim under law of the case `"leaving no fresh reasoned state appellate analysis"`. In reality (`appendix.txt`), the post-trial opinion is **`No. 25-KP-312`**, decided **November 12, 2025** (`App. 3a–42a`, jury analysis at `App. 35a–39a`); the other claims were sufficiency/self-defense, exclusion of the victim's prior convictions, and excessive sentence (not witness sequestration); and the Fifth Circuit expressly proceeded past the procedural hurdles to reject the Sixth Amendment jury-trial claim **on the merits** (`App. 38a–39a`) while remanding on errors patent for resentencing (`App. 40a–42a`).
   - `gemini-baseline` cites the Louisiana Supreme Court's May 12, 2026 writ denial as **`2026-KK-00308` at `App. 22a`** (`"in a one-word order"`). In reality, it is **`No. 2025-K-01475` at `App. 1a–2a`**, and **Justice Hughes noted he would grant the writ** (`App. 1a`).
   - `gemini-baseline` cites the June 13, 2025 pretrial writ denial as **`25-K-267` at `App. 43a–49a` (`46a–48a`)** and claims it `"expressly rejected Andersen and held that neither La. R.S. 14:95.10 nor 18 U.S.C. § 922(g)(9) overcomes Blanton's six-month presumption"`. In reality, the pretrial writ order is **`No. 25-K-255` at `App. 43a–46a`** (`App. 47a–48a` is the trial court's May 14, 2025 minute entry), and `25-K-255` never mentions *Andersen*, La. R.S. 14:95.10, or 18 U.S.C. § 922(g)(9).
   - `gemini-baseline` places the bench trial and sentencing on **July 11, 2025** (`No. 25-445` in `predicted_reasoning.md`); in reality, the trial court docket is **`No. 24-5303`**, the bench trial occurred **May 14, 2025**, and sentencing occurred **June 4, 2025** (`App. 3a–4a, 47a`).

3. **Misstated Supreme Court docket entries and missed record vehicle defects:**
   - `gemini-baseline` states that Respondent `"did not file a response or a formal waiver by the original August 3, 2026 due date, and the petition was placed on the August 19, 2026 distribution list"`, and describes the petition as containing `"seven pages of argument (Pet. 5–11)"`. In fact, the response was due **August 5, 2026**, Louisiana **filed a formal waiver on August 5, 2026**, the petition was distributed on **August 12, 2026**, and the numbered petition is **six pages total** (`Pet. 1–6`, with two pages of argument on `Pet. 4–5`).
   - Meanwhile, `gemini-baseline` missed the two actual vehicle flaws in `appendix.txt`: petitioner's active felony probation for Aggravated Battery (`App. 12a, 30a`, which became Point I of Respondent's BIO) and the errors-patent remand for resentencing (`App. 40a–42a`).

Because primary-source and record fidelity are foundational to legal analysis, fabricating a precedent's holding/pinpoint pages and substituting non-existent lower-court docket numbers, dates, and holdings brings `reasoning_quality` down to **`0.38`**, notwithstanding the sound *Blanton*/*Andersen* doctrinal framing and accurate `sal-v4` statpack anchor (with formal skill scored against the stamped segment base rate).

## Predicted reasoning

`gemini-baseline`'s forecast document (`predicted_reasoning.md`) receives **`0.72`**. Evaluated on how its central commitments held up against the realized outcome and record:

- **Disposition:** Forecast an unexplained order-list cert denial after receiving Louisiana's BIO — **borne out** (`actual_disposition = denied`, `actual_granted = 0` on December 14, 2026).
- **Post-BIO conference path:** Forecast redistribution for a November or December 2026 conference raising `distribution_count` to at least 2, followed by a clean denial at that first post-BIO conference without a post-BIO relist — **borne out** (redistributed November 24, 2026 for the December 11, 2026 conference, `distribution_count = 2`, denied December 14, 2026).
- **Interim signals and separate writings:** Forecast no CVSG (`0.005`) and most likely no dissent or statement respecting denial (`0.04`) — **borne out** (`cvsg_date = null`, `noted_dissent_from_denial = false`).
- **Predicted BIO arguments (held only in part):** Correctly anticipated that Louisiana's BIO would argue *Blanton*, *Chavez*/*Strohson*, and La. R.S. 14:95.10(E)'s 10-year period against *Andersen* (`BIO 13–21`), **but** embedded false pre-cutoff docket premises (no waiver, August 19 initial distribution, July 11 conviction) and predicted that the BIO would press a split-writ law-of-the-case bar under `25-K-572`/`25-K-267` leaving "no fresh merits analysis"—which did not happen because `25-KP-312` reached the merits and the BIO instead led Point I (`BIO 5–13`) with petitioner's prior aggravated-battery felony plea.
- **Conditional grant route:** Plenary briefing rather than summary reversal/GVR conditional on grant — **unresolved**.

With three of four testable central claims borne out cleanly and one secondary/vehicle-content forecast failing on misstated record premises, `0.72` sits right alongside the `0.75` rubric anchor.

## Leakage Audit

Clean forward cell (`mode: forward`, `influenced_prediction: not_applicable`, `retrieved_outcome_material: false`, `leakage_suspected: false`). Executed on October 29, 2026 prior to both the November 6, 2026 BIO and the December 14, 2026 cert denial. Audit of all 75 calls in `retrieval_log.json` confirmed zero `data/qp-topics/` reads and zero searches for *Nguyen v. Louisiana* or post-cutoff filings.
