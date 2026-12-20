# Rationale for Forecast (`scotus/9026000674` — `evt-petition-disposition`)

## Summary of Forecast Numbers

- **`probability` / `disposition`:** `0.015` (`granted: 0`, `predicted_disposition: "denied"`)
- **`relist-increment`:** `0.09` (from `distribution_count = 1` on snapshot `2026-12-10.json`)
- **`cvsg-increment`:** `0.002` (from `cvsg_date = null`)
- **`summary-disposition-route` (conditional on grant):** `0.15`
- **`dissent-from-denial` (conditional on denial):** `0.025`
- **`big_case_score`:** `0.55`

---

## 1. Base-Rate Anchoring

From `record/context.json` and `metrics/statpack.md` (modern discretionary-cert paid scored segment):

1. **Scored salience-band anchor (`cert_anchor`):** Under `sal-v10`, this paid private-party petition sits in the `baseline` band at its first distribution (`distribution_count = 1`, `cert_amicus_briefs = 0`, `cvsg_date = null`). Across the 10-Term lookback window (OT2016–OT2025), the risk-set grant-family rate for paid petitions that reached `baseline` is **`0.0519` (5.19%)** (`n = 14,193` resolved across OT2016–OT2025; in `statpack.md`, the 9 displayed prior complete Terms OT2017–OT2025 show `reached` rates between 4.3% and 6.0%, while the terminal `baseline` rate for petitions that *ended* in `baseline` without escalating is **1.4%** [`0.8% granted + 0.6% gvr`, `n = 11,151` resolved]).
2. **Amicus-adjusted reference (`cert_amicus_line`):** Under `amicus-line-v2`, petitions reaching `baseline` and ending in the `none` arm (`0` cert-stage amicus briefs at disposition) granted at **`0.0269` (2.69%)** (`arm_resolved = 10,350`). Across the pooled statpack cut `"Cert petitions by amicus-brief count (paid scored segment)"`, the `0`-amicus bucket (`n = 11,215` resolved) sits at **3.7%** (`granted 1.9% + gvr 1.8%`), compared with **14.8%** for `1` brief (`n = 1,166`) and **22.7%** for `2+` briefs (`n = 1,460`). Because respondent waived on December 3, 2026—only nine days after docketing on November 24, 2026, before the 30-day Rule 37.2 window (December 24, 2026) expired—the `none` arm rate of 2.69% is a conditional floor rather than a hard ceiling if a late amicus brief arrives.
3. **Relist and CVSG cuts (paid scored segment):**
   - In `"Cert petitions by relist count (paid scored segment)"`, `0` relists (`n = 10,328` resolved) resolves to `denied 96.9%, dismissed 1.3%, granted 1.3%, gvr 0.5%` (1.8% grant family), while `1` relist (`n = 2,530`), `2` relists (`n = 498`), and `3+` relists (`n = 485`) represent `3,513 / 13,841 = 25.4%` of resolved paid scored-segment petitions.
   - In `"Cert petitions by CVSG status (paid scored segment)"`, `cvsg` occurs in only `166` of `13,841` resolved petitions (**1.20%**), with `none` (`n = 13,675`) carrying a 6.3% grant-family rate and `cvsg` (`n = 166`) carrying 35.5% (`29.5% granted + 6.0% gvr`).
4. **Originating circuit (`ca5`):** Across all modern discretionary-cert petitions from the Fifth Circuit (`n = 5,394` resolved, including IFP), the grant-family rate is **3.9%** (`granted 1.6% + gvr 2.3%`).

---

## 2. Case-Specific Adjustments to `P(grant) = 0.015`

Starting from the 5.19% `baseline` risk-set anchor and the 2.69% zero-amicus `baseline` reference line, two modest upward considerations are heavily outweighed by severe procedural, split, and vehicle defects:

### Modest positive factors
- **Published appellate decision and experienced public-interest counsel:** The Fifth Circuit opinion is published (*Marfil v. City of New Braunfels*, 178 F.4th 941 (5th Cir. 2026)), and petitioners are represented by the Texas Public Policy Foundation (Robert Henneke, Chance Weldon, Matthew Miller), which litigates property-rights petitions regularly and could still attract a late Rule 37.2 amicus brief before December 24, 2026.
- **Doctrinal sympathy among one or two Justices:** Property-rights framing invoking *Tyler v. Hennepin County*, 598 U.S. 631 (2023), and criticizing extreme *FCC v. Beach Communications* rational-basis deference occasionally draws interest from Justice Thomas or Justice Gorsuch.

### Decisive downward adjustments
1. **Respondent waived its response and zero amici have appeared (`2026-12-10.json`):** The City of New Braunfels waived its right to respond on December 3, 2026. The Court does not grant plenary review off a waiver without first issuing a Call for a Response (CFR), receiving a brief in opposition (BIO), and relisting.
2. **Unanimous Fifth Circuit panel including Judge Don Willett, plus zero votes for an en banc poll:** The panel below consisted of Judges Stewart, Willett, and Higginson (App. 1a). Judge Willett is one of the federal judiciary's best-known proponents of constitutional economic liberty and property rights (having authored the landmark *Patel* concurrence on the Texas Supreme Court, which the panel opinion even cites at App. 10a n.3), yet he joined Judge Higginson's opinion in full without writing separately. Moreover, when petitioners sought rehearing en banc in the Fifth Circuit, *no judge in active service requested a poll* (App. 56a–57a). That signals to the Supreme Court that even sympathetic conservative jurists viewed this case as controlled by settled law or fatally flawed on its facts.
3. **Interlocking alternative holdings and preservation defects make this a poor vehicle:**
   - **Post-enactment purchase:** All petitioners purchased their homes between 2015 and 2020—four to nine years *after* New Braunfels enacted its 2011 short-term rental ordinance (App. 2a–3a, 13a)—and deliberately brought no Takings Clause claim.
   - **Texas-law framing below on QP 1:** Although QP 1 asks whether state law is the *sole* source of protected property rights under the Fourteenth Amendment Due Process Clause, the Fifth Circuit noted that below, *"Appellants assert the existence of a property interest under Texas law"* (App. 7a, 178 F.4th at 945), arguing from Texas appellate decisions (*Zaatari*, *Tarr*, *JBrice*). A BIO (if called for) would immediately highlight forfeiture/preservation problems on QP 1.
   - **Independent alternative holding defeats single-QP review:** The Fifth Circuit explicitly held in the alternative that *"even assuming Appellants could state a cognizable property or liberty interest, this challenge independently fails because the Ordinance passes rational-basis review"* (App. 13a, 178 F.4th at 948). Thus, QP 1 cannot change the outcome unless the Court *also* grants and reverses on QP 2.
4. **Both claimed circuit splits dissolve on inspection:**
   - **QP 1 (*O'Connor v. Eubanks*):** Petitioners claim a conflict with *O'Connor v. Eubanks*, 189 F.4th 527, 531 (6th Cir. Aug. 26, 2026). Reading Judge Thapar's opinion in *O'Connor* on CourtListener confirms there is no split: *O'Connor* involved Michigan's Uniform Unclaimed Property Act, where the state took custodial possession of bank accounts and kept the earned interest. After citing *Roth* and *Tyler*, the Sixth Circuit analyzed Michigan's statutory text and nineteenth-century Michigan escheat common law to conclude that owners retained title to principal in state custody and owned the interest under *Webb's Fabulous Pharmacies* and *Phillips* ("interest follows principal"). Meanwhile, circuits confronting municipal short-term rental restrictions—including the Third Circuit in *Nekrilov v. City of Jersey City*, 45 F.4th 662 (3d Cir. 2022), and the Fifth Circuit in *Hignell-Stark v. City of New Orleans*, 154 F.4th 345 (5th Cir. 2025) (Edith Jones, J.)—are uniform in rejecting substantive-due-process challenges.
   - **QP 2 (*Beach Communications* evidentiary rebuttal):** Petitioners re-raise the long-running public-interest campaign asking whether plaintiffs may use empirical evidence to rebut legislative rationales under rational-basis review, citing *St. Joseph Abbey v. Castille*, 712 F.3d 215 (5th Cir. 2013), and *Tiwari v. Friedlander*, 26 F.4th 355 (6th Cir. 2022). Not only did the Supreme Court deny certiorari on this exact issue in *Tiwari*, 143 S. Ct. 444 (2022), *Sensational Smiles, LLC v. Mullen*, 577 U.S. 1137 (2016), and *St. Joseph Abbey*, 571 U.S. 952 (2013), but the Fifth Circuit panel here explicitly applied *St. Joseph Abbey* (App. 13a–16a) and explained why petitioners' evidence (that long-term renters also generate some noise/trash complaints and not all STR guests misbehave) fails to negate the rationality of restricting <30-day tourist rentals near the Schlitterbahn waterpark in residential neighborhoods.
5. **Absence of GVR tail (`same-question.json`):** Nearly half of grants in the `0`-amicus `baseline` pool are GVRs (`1.8%` GVR vs. `1.9%` plenary grant in the `0`-amicus cut; `0.6%` GVR vs. `0.8%` plenary grant in terminal `baseline`). Here `same-question.json` reports zero matching petitions (`indexed: 16044`, `petitions: []`), and no pending OT2026 merits case offers a GVR hook. Stripping out most of that GVR mass brings `P(any grant)` down to **`0.015` (1.5%)**.

---

## 3. Subsidiary Claims, Order Writers, and Big-Case Score

- **`relist-increment` (`0.09`):** Sitting at `distribution_count = 1` with a waiver, an additional distribution (`distribution_count >= 2`) occurs if (a) any single Justice calls for a response (roughly 6–7% chance given TPPF representation and property-rights subject matter, since a CFR leads to a second distribution after the BIO is filed), or (b) the petition is administratively rescheduled (e.g., if a late amicus brief arrives before December 24) or relisted at conference for a separate statement (~2–3%). This 9.0% hazard sits well below the 25.4% terminal `>=1` relist share across all paid scored-segment petitions (most of which already had a BIO or escalation signals).
- **`cvsg-increment` (`0.002`):** With an unconditional paid-segment CVSG rate of 1.2% and zero federal statutory, regulatory, or sovereign involvement in a local Texas zoning dispute, a CVSG is virtually impossible (0.2%).
- **`summary-disposition-route` (`0.15` conditional on grant):** Conditional on the unlikely event of a grant, there is no pending companion merits case for a GVR hold and the legal issues (*Tyler*'s application to Due Process zoning challenges and *Beach Communications* rational-basis review) are unsuitable for summary per curiam reversal. Thus 85% of the conditional grant probability mass rests on plenary review and 15% on an unexpected GVR or summary vacatur.
- **`dissent-from-denial` (`0.025` conditional on denial) and `order-writers`:** Justice Thomas (`0.012`) and Justice Gorsuch (`0.006`) have occasionally authored statements or dissents from denial in property-rights and regulatory-deference petitions, with much smaller probabilities for Alito (`0.003`), Kavanaugh (`0.002`), and `0.001` each for Roberts, Barrett, Sotomayor, Kagan, and Jackson (sum `0.028`, consistent with a 2.5% union probability conditional on denial).
- **`big_case_score` (`0.55`):** Scored strictly on stakes *if decided* rather than grant odds. A merits decision curbing *Beach Communications* rational-basis deference in land-use cases or recognizing a federally defined Due Process right to lease residential property short-term would affect municipal zoning codes and short-term rental markets nationwide, placing it slightly above the midpoint of Supreme Court merits stakes.

---

## 4. Input Quality and Uncertainties

- **Provisioned inputs:** Snapshot `2026-12-10.json`, `questions-presented.txt`, and `petition.txt` are clean and complete. (`petition.txt` carries a pipeline note at the end of Appendix G omitting the last 1,051 characters of PDF page 119 to fit the 150,000-character cap; that omission falls solely inside the verbatim reproduction of Sections 2–5 of the Fourteenth Amendment after all lower-court opinions and the New Braunfels ordinance were printed in full, so zero substantive information was lost.)
- **Main uncertainties:** Because respondent waived, we do not have a BIO on the record, and ~14 days remain in the 30-day cert-stage amicus window from the November 24 docketing date. If coordinated property-rights amici (such as Pacific Legal Foundation, Institute for Justice, or Cato Institute) file late amicus briefs before the January 8, 2027 conference, the chance of a Call for a Response (and thus `relist-increment`) would rise modestly, though a BIO would still expose the severe post-enactment purchase and alternative-holding vehicle defects.
