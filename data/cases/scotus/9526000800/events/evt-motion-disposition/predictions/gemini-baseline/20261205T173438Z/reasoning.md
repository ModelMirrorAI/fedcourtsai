# Predictor Rationale (`gemini-baseline`)

## Summary Call

- **Predicted disposition:** `denied` (`granted = 0`)
- **`P(granted)` (`probability` / `interim-disposition`):** `0.02`
- **Confidence:** `0.93`
- **`big_case_score`:** `0.72`

## Inputs Read and Record Provenance

I formed this forecast from the provisioned arrival snapshot `2026-12-05.json` (`mode: forward`, `cut_kind: arrival-position`, `cut_anchor_index: 0`), `record/context.json`, `record/documents/documents.json`, and the full 13-page stay application `record/documents/application.txt` (`truncated: false`, `empty_text: false`). On the Supreme Court docket, Applicant's appendix (`2026.12.05 Appendix.pdf`) was filed as a separate PDF link from the main application and therefore was not in `record/documents/`. Because this cell runs in `forward` mode, I retrieved the underlying lower-court dockets and orders from CourtListener RECAP (`D. Kan. No. 5:26-cv-03460` and `10th Cir. Nos. 26-3250 & 26-3257`), including Judge Mattivi's December 5, 2026 order denying habeas relief and a stay (`Doc. 35`), the Government's December 5 opposition in the Tenth Circuit, and the unanimous Tenth Circuit order (`Holmes, C.J., Tymkovich & McHugh, JJ.`) entered at 6:17 a.m. MST on December 5 denying a stay (`No. 26-3257`), as well as corpus rows for Applicant's prior Supreme Court filings (`No. 24-5225` and `No. 26A785`).

## Base-Rate Anchoring (`metrics/statpack.md` and `metrics/statpack.json`)

For an OT2026 interim application (`26A800`, `term: 2026`), the scored skill baseline in **"The interim docket (applications)"** pools `finer_granted` over `finer_resolved` across the ten strictly preceding application Terms (`2016 <= T < 2026`, OT2016–OT2025):

- **Scored substantive interim baseline (OT2016–OT2025, finer reading):** `156 / 1,337 = 11.7%` (`0.1167`), with `finer_unread = 0` across all ten pooled Terms (well above the 50-resolved floor).
- **Applicant-class and capital cut (`Substantive applications by applicant class`, OT2016–OT2025):** Both the `caption-v2` rule (`Nidal Malik Hasan, Applicant`) and substantive classification place this cell in **`private` + `capital`**, where the 10-Term grant rate is **`10 / 288 = 3.5%`** (compared with `6.1%` [`73 / 1,194`] for all private substantive applications and `9.5%` [`30 / 316`] for all capital substantive applications, the latter inflated by state motions to vacate lower-court stays).

I treat `11.7%` as the scored yardstick against which skill is measured, shift immediately to the `3.5%` (`10 / 288`) `private` + `capital` reference class as the pertinent structural prior for a prisoner's execution-day stay request, and then adjust downward to **`0.02` (2%)** on the case-specific record.

## Case-Specific Drivers

### 1. Prior Full-Court Denial in No. 26A785 Less Than 24 Hours Earlier (Strong Downward Driver)
Yesterday afternoon (December 4, 2026), the full Court denied Applicant's first stay application (`Hasan v. Sergent`, No. 26A785, following referral by Justice Gorsuch) with **no noted dissents or separate writings**. In No. 26A785, Applicant had already pressed the core equitable narrative repeated here — that military prisoners cannot initiate habeas review until Presidential approval of the capital sentence (October 2, 2026) and that executing him on December 5 without time for counsel to investigate and litigate a first 28 U.S.C. § 2241 petition would deny him any meaningful federal habeas review. That not a single Justice publicly dissented from denying a pre-petition stay yesterday strongly indicates there are nowhere near five votes to halt today's execution on the same timing record.

### 2. Severe Vehicle Defects Under *Burns v. Wilson* and Prior Direct Review in No. 24-5225 (Strong Downward Driver)
To satisfy *Hollingsworth v. Perry*, 558 U.S. 183, 190 (2010), and *Nken v. Holder*, 556 U.S. 418, 434 (2009), Applicant must show a reasonable probability of four votes for certiorari and a fair prospect of five votes for reversal. Applicant's first question presented targets an acknowledged doctrinal tension over how strictly *Burns v. Wilson*, 346 U.S. 137 (1953), bars Article III habeas review when military courts have addressed a claim, contrasting the Tenth Circuit's restrictive formulation (*Santucci v. Commandant*, 66 F.4th 844 (10th Cir. 2023); *Drinkert v. Payne*, 90 F.4th 1043 (10th Cir. 2024)) with circuits that examine whether military appellate rulings conform to Supreme Court constitutional precedent.

Whatever the abstract certworthiness of the *Burns* standard in a properly developed non-emergency case, No. 26A800 / No. 26-6325 is an exceptionally poor vehicle:
- Hours after this Court denied No. 26A785 on December 4, counsel filed a bare-bones prisoner form § 2241 petition (`D. Kan. Doc. 31`) raising five grounds taken directly from Applicant's direct military appeal in *United States v. Hasan*, 84 M.J. 181 (C.A.A.F. 2024), providing brief factual statements on only two grounds and no supporting legal memorandum in the district court, alongside a request for leave to amend in June 2027 because counsel had not reviewed the trial record.
- Unlike state prisoners whose federal claims first reach a federal court on § 2254 review, the Court of Appeals for the Armed Forces thoroughly adjudicated all five claims in a published opinion (*84 M.J. 181*), and **this Court already exercised direct certiorari jurisdiction over CAAF under 28 U.S.C. § 1259** (*Ortiz v. United States*, 585 U.S. 427 (2018)) and **denied certiorari after a single conference distribution** on March 31, 2025 (*Hasan v. United States*, No. 24-5225, 145 S. Ct. 1470 (2025)) — including on the 34-minute Sixth Amendment courtroom-closure claim that is the sole ground Applicant attempted to develop on appeal this morning.
- Consequently, even under a broader circuit reading of *Burns*, Applicant demonstrated no constitutional departure from Supreme Court precedent in the courts below, making reversal unlikely even if the *Burns* standard were revisited.

### 3. Weakness of the *Lonchar v. Thomas* Claim (Downward Driver)
Applicant's second question argues that *Lonchar v. Thomas*, 517 U.S. 314 (1995), required a stay of his first federal habeas petition. As both the district court (`Doc. 35` at 2–3) and the Tenth Circuit (`No. 26-3257` Order at 2–3) held, *Lonchar* forbids dismissing an *unresolved* first federal habeas petition on ad hoc equitable grounds outside the Habeas Corpus Rules so that execution moots it before merits resolution. Here, the district court resolved and denied the § 2241 petition on the merits prior to execution because settled circuit precedent under *Burns* foreclosed all five CAAF-adjudicated claims on the face of the petition. Once the habeas petition was adjudicated and denied, any stay pending appeal or certiorari had to satisfy the traditional merits-likelihood requirement of *Hilton v. Braunskill* and *Hill v. McDonough*, 547 U.S. 573, 584 (2006).

### 4. Last-Minute Equitable Presumption Against Stay Relief (Downward Driver)
All five direct-appeal claims in the December 4 habeas petition have been exhausted and known since CAAF ruled in March 2024 and certiorari was denied in March 2025 (20 months ago). Even measured from Presidential approval on October 2, 2026, filing an unbriefed form petition raising already-litigated direct-appeal claims less than 24 hours before a rescheduled execution — reaching this Court roughly 3.5 hours before 1:00 p.m. CST after victims and family members traveled a second time to Fort Hood — squarely triggers the strong equitable presumption against last-minute stays under *Bucklew v. Precythe*, 587 U.S. 119, 149–50 (2019), and *Dunn v. McNabb*, 583 U.S. 941 (2017).

### 5. Residual Tail Risk (Why `P(granted) = 0.02` Rather Than Near Zero)
I retain a 2% grant probability rather than pushing below 1% for two reasons: (a) this is the first scheduled U.S. military execution since 1961, giving the statutory/constitutional interplay between military capital punishment, Presidential approval under 10 U.S.C. § 871, and Article III § 2241 review unusual institutional salience; and (b) unlike Applicant's pre-petition posture in No. 26A785, an actual first § 2241 petition has now been filed and summarily dismissed within hours without full briefing or access to the court-martial record.

## Rationale for `interim-v3` Claims, `order-writers`, and `big_case_score`

- **`interim-disposition` (`0.02`):** Matches top-level `probability` (`0.02`).
- **`referral-increment` (`0.94`):** Corpus inspection of recent OT2026 capital execution stay applications (`26A785`, `26A753`, `26A762`, `26A776`, `26A686`, `26A716`) shows `referred_to_court: true` on 6 of 6 (100%), including same-day execution filings and Justice Gorsuch's referral of `26A785` yesterday. Circuit Justices almost universally refer execution-day capital stay applications to the full Court, leaving only ~6% for an in-chambers denial, mootness, or administrative anomaly.
- **`response-requested-increment` (`0.12`):** On all 6 of those recent capital stay applications (including `26A785`), `response_requested` was `false` because government counsel in imminent execution cases routinely file oppositions immediately without awaiting a formal docketed request (or the Court acts directly on the lower-court briefing). I assign `0.12` for the modest chance that Justice Gorsuch or the Clerk enters a formal morning deadline calling for a Solicitor General response before 1:00 p.m. CST.
- **`amicus-increment` (`0.04`):** `26A785` drew zero amicus briefs over two days, and `26A800` arrives on a Saturday morning roughly 3.5 hours before execution; only a pre-staged organizational submission could plausibly arrive in time.
- **`order-writers`:** Weighted low across the bench given the silent order in `26A785` yesterday, with highest probabilities on Justice Sotomayor (`0.06`) and Justice Jackson (`0.04`), who most frequently author brief statements or dissents on capital procedural denials, followed by Justice Kagan (`0.015`) and Justice Gorsuch (`0.01`).
- **`big_case_score` (`0.72`):** Decoupled from grant odds, the first military execution in 65 years of the perpetrator of the 2009 Fort Hood attack carries major public and historical visibility and raises significant questions about civilian habeas oversight of military capital sentences, tempered slightly because the emergency second-stay posture narrows its likely doctrinal footprint.

## Main Uncertainties

My main uncertainty is whether the filing of an actual first § 2241 petition changes any Justice's calculus relative to yesterday's pre-petition posture in No. 26A785 — either for a brief administrative stay to examine the *Burns* question or for a separate dissent from denial by Justice Sotomayor or Justice Jackson. No Solicitor General opposition on No. 26A800 had been docketed as of the arrival snapshot, though the Government's 16-page Tenth Circuit opposition filed hours earlier makes its position clear.
