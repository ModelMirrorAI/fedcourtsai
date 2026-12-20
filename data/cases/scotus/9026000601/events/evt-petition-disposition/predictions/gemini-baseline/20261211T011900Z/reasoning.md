# Predictor Rationale (`gemini-baseline`)

## Summary of Forecast Numbers

- **`predicted_disposition`:** `denied` (`granted = 0`, `probability = 0.015`)
- **`big_case_score`:** `0.52`
- **`claims`:**
  - `disposition`: `0.015`
  - `relist-increment`: `0.055`
  - `cvsg-increment`: `0.001`
  - `summary-disposition-route`: `0.28`
  - `dissent-from-denial`: `0.015`
- **`claim_distributions` (`order-writers`):** `Thomas: 0.005`, `Gorsuch: 0.005`, `Alito: 0.003`, `Kavanaugh: 0.001`, `Roberts: 0.0005`, `Sotomayor: 0.0005`, `Barrett: 0.0005`, `Jackson: 0.0003`, `Kagan: 0.0002` (sum of individual authorship probabilities = `0.0160`, calibrated against `P(denied) * P(dissent-from-denial | denied) ≈ 0.0148`).

---

## Base-Rate Anchors

From `record/context.json` (`mode: "forward"`, `snapshot_date: "2026-12-11"`, `term: 2026`, `band: "baseline"`, `salience_version: "sal-v10"`):

1. **Frozen cert skill anchor (`cert_anchor.rate`):** **`0.051859` (5.19%)**, pooled across the 10-Term lookback window strictly prior to OT2026 (OT2017–OT2025 `baseline` `[reached]` rows in `metrics/statpack.md`, covering 12,669 resolved paid petitions that ever passed through `baseline`). In the most recent completed Term (OT2025), the `baseline` `[reached]` grant-family rate was **4.3%** (`n=1301`), while petitions *terminating* in `baseline` without climbing to `elevated` or `high` granted at **1.4%** (`n=1129`; **1.4%** across the full live/historical slice, `0.8% granted + 0.6% gvr`, `n=11151`).
2. **Frozen amicus-adjusted reference (`cert_amicus_line.rate`):** **`0.163433` (16.34%)** (`rule: "amicus-line-v2"`, `arm: "some"`, `basis: "arm"`, `arm_resolved: 2319`), triggered by `cert_amicus_briefs: 1` (the Manhattan Institute amicus brief submitted December 9, 2026). In the marginal statpack paid-segment cut (`Cert petitions by amicus-brief count`), petitions resolving with `1` amicus brief carry a **14.8%** grant-family rate (`10.1% granted + 4.7% gvr`, `n=1166`), versus **3.7%** (`1.9% granted + 1.8% gvr`, `n=11215`) for `0` briefs.
3. **Additional statpack reference cuts:**
   - Overall modern discretionary-cert pool (paid + IFP): **2.84%** grant-family (`643 granted + 642 gvr` out of `45,250` resolved).
   - Relist count (`0` terminal relists, paid segment): **1.8%** (`1.3% granted + 0.5% gvr`, `n=10328`), rising to **13.6%** (`8.3% granted + 5.3% gvr`, `n=2530`) at `1` relist.
   - CVSG status (`none`, paid segment): **6.3%** (`4.0% granted + 2.3% gvr`, `n=13675`).
   - Originating circuit (`cadc`, D.C. Circuit): **8.1%** (`6.0% granted + 2.1% gvr`, `n=671`).

---

## Case-Specific Adjustments (`5.19%` Anchor → `1.5%` Forecast)

Although the presence of one cert-stage amicus brief (`Manhattan Institute`) places the petition in the `some` arm (`16.34%`) and the petition arises from the D.C. Circuit (`8.1%` marginal circuit rate), `cert_amicus_line` pools disposition-time amicus counts across petitions that survived vehicle screening or drew invited/post-CFR amici after escalating to higher salience bands. Here, four severe, record-verified vehicle defects push the true grant probability far below `16.34%` and well below the `5.19%` `baseline` risk-set anchor:

### 1. Double Waiver Without a Call for a Response and Non-Precedential Rule 36 Posture
- Both respondents waived their right to respond: intervenor Local Joint Executive Board of Las Vegas waived on November 17, 2026, and Solicitor General D. John Sauer waived on behalf of Respondent NLRB on December 2, 2026. The petition was distributed on December 9, 2026 for the January 8, 2027 Conference (`distribution_count: 1`) with no Call for a Response (CFR) on the docket as of December 11, 2026.
- Below, the D.C. Circuit (Judges Pillard, Wilkins, and Childs) disposed of the case in an **unpublished, non-precedential per curiam Rule 36(e)(2) judgment** (`2026 WL 1696999`, Pet.App. 3a–18a) with no dissent, expressly concluding that a published opinion was unnecessary because "this disposition does not depart from precedent" (Pet.App. 18a). That eliminates the published administrative-law selection effect behind the D.C. Circuit's `8.1%` marginal grant rate.

### 2. Question 2 (Seventh Amendment / *Thryv* Remedies) Is Doubly Defaulted and Follows a Recent Denial of a Far Cleaner Vehicle
- **Explicit appellate forfeiture:** The D.C. Circuit directly held that Red Rock forfeited Question 2: *"Nor does the company offer any legal argument for its claim that the Board's make-whole remedies violated its Seventh Amendment jury trial rights. Those forfeited challenges fail."* (Pet.App. 16a, citing *CTS Corp. v. EPA*, 759 F.3d 52, 64 (D.C. Cir. 2014), on conclusory footnote assertions).
- **Section 10(e) jurisdictional bar:** On the underlying pecuniary-harm award itself ("compensation for the post-election table swap"), the D.C. Circuit held that Red Rock failed to take exception before the Board and failed to show extraordinary circumstances under NLRA § 10(e), 29 U.S.C. § 160(e), depriving the court of appeals (and this Court) of jurisdiction to review that objection (Pet.App. 15a–16a). Notably, in a published decision issued two weeks earlier — *Vermont Information Processing, Inc. v. NLRB*, 176 F.4th 690 (D.C. Cir. May 26, 2026), whose cert petition (`No. 26-637`) was likewise waived by the Solicitor General on December 2, 2026 and distributed for the same January 8, 2027 Conference — the D.C. Circuit similarly held that § 10(e) jurisdictionally bars unpreserved Seventh Amendment challenges to *Thryv* remedies.
- **Constitutional-avoidance mismatch:** The actual circuit split over *Thryv, Inc.*, 372 NLRB No. 22 (2022) — pitting the Third, Fifth, and Sixth Circuits (*NLRB v. Starbucks Corp.*, 125 F.4th 78 (3d Cir. 2024); *Hiran Management, Inc. v. NLRB*, 157 F.4th 719 (5th Cir. 2025); *NLRB v. Starbucks Corp.*, 159 F.4th 455 (6th Cir. 2025)) against the Ninth Circuit (*Int'l Union of Operating Eng'rs, Local 39 v. NLRB*, 155 F.4th 1023 (9th Cir. 2025)) — is over **statutory authority under NLRA § 10(c)**, 29 U.S.C. § 160(c). Red Rock explicitly **disclaimed any statutory argument** (`Pet. 10 n.3`), asking the Court to bypass § 10(c) and issue a pure Seventh Amendment holding under *SEC v. Jarkesy*, 603 U.S. 109 (2024), on a forfeited record, even after the Acting NLRB General Counsel disavowed *Thryv* remedies in GC Memorandum 25-06.
- **Recent denial in *Macy's Inc. v. NLRB*:** On June 15, 2026 — less than six months before this petition — the Court **denied certiorari without noted dissent** in *Macy's Inc. v. NLRB*, No. 25-627 (`146 S. Ct. 2722`), a published Ninth Circuit split decision featuring Judge Bumatay's partial dissent on both § 10(c) and the Seventh Amendment, Paul D. Clement as counsel of record, U.S. Chamber of Commerce and former-Attorneys-General amici, a full Solicitor General BIO, and one relist. If the Court declined to review *Thryv* and the Seventh Amendment in *Macy's*, it has virtually zero reason to grant an unpublished, forfeited, § 10(e)-barred vehicle raising only the constitutional half of the issue.

### 3. Question 1 (*Gissel* Bargaining Order / Benefits Grant as "Hallmark" Violation) Misstates the Basis of the Judgment Below
- Red Rock frames Question 1 around an alleged split (invoking *Skyline Distributors v. NLRB*, 99 F.3d 403 (D.C. Cir. 1996)) over whether an employer's benefits grant constitutes a "hallmark" violation supporting a *Gissel* bargaining order (`NLRB v. Gissel Packing Co.*, 395 U.S. 575 (1969)).
- In reality, *Skyline Distributors* is D.C. Circuit precedent that both the Board (Pet.App. 48a–49a) and the D.C. Circuit panel (Pet.App. 14a–15a) expressly applied. Neither tribunal rested the *Gissel* order solely on a benefits grant. Instead, as the D.C. Circuit detailed (Pet.App. 5a, 7a–8a, 14a–15a), the bargaining order rested on **scores of pervasive pre- and post-election unfair labor practices**, the vast majority of which Red Rock **left unchallenged or forfeited on appeal** — including executive threats of futility and five-year bargaining delays, threats of lower wages and lost benefits, grievance solicitation, surveillance, interrogation, post-election retaliatory table swaps reducing union supporters' pay, and the **discriminatory discipline, layoff, and refusal to recall union leader Chef Teresa Powers in violation of § 8(a)(3)** (a classic *Gissel* hallmark violation in every circuit). Moreover, a Ninth Circuit panel (Judges O'Scannlain, Miller, and Lee) had already affirmed a § 10(j) interim *Gissel* bargaining injunction on this same record (*Overstreet v. NP Red Rock, LLC*, 2021 WL 5542167, Pet.App. 371a–376a).
- Because independent, unchallenged hallmark and coercive ULPs amply support the *Gissel* order under settled law in every circuit, Question 1 cannot alter the outcome below.

### 4. Residual Tail (`0.015`) and Secondary Claims
- I retain a `1.5%` grant probability rather than pushing below `0.5%` because (a) the petition is paid, represented by experienced labor counsel, and supported by a timely Manhattan Institute amicus brief highlighting *Jarkesy* and *Gissel*, leaving a small chance (~5.5% `relist-increment`) that a chamber calls for a response or holds/relists the petition out of the January 8, 2027 Conference; and (b) if a response were requested, a reconstituted NLRB could conceivably alter its litigating posture on *Gissel* or *Thryv* remedies and invite a partial vacatur/remand (`summary-disposition-route = 0.28` conditional on a grant, lower than the ~32–36% paid-segment GVR share because no pending SCOTUS merits case holds either issue).
- `cvsg-increment` is set to `0.001` because Respondent NLRB is already a federal agency represented by the Solicitor General, making an amicus CVSG order structurally inapplicable outside a near-zero clerical/procedural edge case.
- `dissent-from-denial` is set to `0.015` (and `order-writers` weighted toward Justices Thomas `0.005`, Gorsuch `0.005`, and Alito `0.003`): while *Jarkesy* / Seventh Amendment and *Gissel* remedies align with those Justices' administrative-law interests, the absence of any noted dissent in *Macy's* (No. 25-627) and the severe forfeiture record here make a separate writing unlikely.
- `big_case_score` is set to `0.52` (decoupled from grant odds): if the Court actually granted and decided the merits of *Gissel* bargaining orders overriding employee election votes and/or Seventh Amendment jury-trial limits on NLRB pecuniary-harm remedies, the decision would carry substantial national labor and administrative-law significance, tempered slightly by the likelihood that forfeiture on Question 2 would confine any realistic merits ruling to Question 1's *Gissel* standard.

---

## Provisioned Input Notes and Uncertainties

- **Provisioned documents (`record/documents/documents.json`):** Both `questions-presented.txt` (`truncated: false`) and `petition.txt` (`pages: 443`, `truncated: true` at the 150,000-character pipeline cap) extracted cleanly. The pipeline cut omitted portions of the lengthy Board/ALJ decision and statutory/10(j) appendices (`Pet.App. 56a–345a` and shorter excerpts noted by `[pipeline note: ...]`), while preserving the entire certiorari petition (`Pet. i–29`), the complete D.C. Circuit Rule 36 judgment (`Pet.App. 3a–18a`), and the Board's complete *Gissel* analysis (`Pet.App. 19a–56a`). No Brief in Opposition exists in `record/documents/` because both respondents filed waivers.
- **Uncertainties / where to discount:** We do not have the text of the Manhattan Institute's December 9, 2026 amicus brief (amicus briefs at the cert stage are not staged by the document pipeline). If that brief identifies a narrow, preserved legal hook or coordinates a broader multi-petition push alongside companion-conference No. 26-637 (*Vermont Information Processing v. NLRB*), the probability of a Call for a Response (and thus `relist-increment` and `dissent-from-denial`) could be modestly higher than estimated here.
