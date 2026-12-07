# Predictor Rationale — `scotus/9026000493` (`evt-petition-disposition`)

## Bottom-Line Forecast
- **`probability` (`disposition`)**: `0.09` (`granted: 0`, `predicted_disposition: "denied"`)
- **`relist-increment`**: `0.97`
- **`cvsg-increment`**: `0.005`
- **`summary-disposition-route`** (conditional on grant): `0.30`
- **`dissent-from-denial`** (conditional on denial): `0.06`
- **`big_case_score`**: `0.28`

---

## 1. Base-Rate Anchors
I start from the committed base-rate anchors in `record/context.json` and `metrics/statpack.md`:
1. **Scored salience-band anchor (`cert_anchor`)**: `record/context.json` freezes `band: "baseline"` (`salience_version: "sal-v10"`, `term: 2026`), yielding a 10-Term prior risk-set (`reached`) grant-family rate of **`0.0519` (5.19%)**. Across the nine prior Terms displayed in `metrics/statpack.md` (OT2017–OT2025), `baseline` risk-set rates sit stably between `4.3%` (`OT2025`, `n=1301`) and `6.0%` (`OT2023`, `n=1283`; `OT2024`, `n=1243`), whereas petitions that *terminate* in `baseline` without ever climbing to `elevated` or `high` grant at only `1.4%` (`0.8%` granted + `0.6%` GVR over `n=11,151` resolved in the paid scored segment).
2. **Amicus-adjusted reference (`cert_amicus_line`)**: `record/context.json` records `cert_amicus_briefs: 0` on the `2026-12-07.json` snapshot, placing the cell in the `none` arm (`rule: "amicus-line-v2"`, `arm_resolved: 10,350`), whose historical grant-family rate is **`0.0269` (2.69%)**. In the broader paid scored segment (`metrics/statpack.md`), zero-amicus petitions resolve at `1.9%` granted + `1.8%` GVR = **`3.7%`** (`n=11,215`, with only `1` `(unknown)` row). Because Rule 37.2 cert-stage amicus briefs supporting petitioners in No. 26-493 were due 30 days after October 14, 2026 docketing (November 13, 2026) and none were filed, the absence of institutional amicus backing is an already-realized negative signal rather than mere early-snapshot censoring.
3. **Originating circuit and procedural cuts**: In `metrics/statpack.md`, modern Fifth Circuit (`ca5`) cert petitions resolve at `1.6%` granted + `2.3%` GVR = `3.9%` (`n=5,394`, including IFP); non-CVSG paid scored petitions resolve at `4.0%` granted + `2.3%` GVR = `6.3%` (`n=13,675`); and paid scored petitions by terminal relist bucket jump from `1.8%` (`1.3%` granted + `0.5%` GVR, `n=10,328`) at `0` relists to **`13.6%`** (`8.3%` granted + `5.3%` GVR, `n=2,530`) at `1` relist.

---

## 2. Upward Adjustments from the 5.19% Anchor (and 2.69% Amicus Line)
Three case-specific signals on the `2026-12-07.json` snapshot and staged filings move `P(grant)` substantially above both `cert_amicus_line` (`2.69%`) and `cert_anchor` (`5.19%`):

1. **Active Call for Response (`Nov 19, 2026`, due `Dec 21, 2026`)**:
   Respondents waived their brief in opposition on November 13, 2026, and the petition was distributed once on November 17, 2026 for the December 4, 2026 Conference (`distribution_count: 1`). Two days later, on November 19, 2026, the Court requested a response (due December 21, 2026). That removes No. 26-493 from the dead-on-arrival waiver cohort (which dominates the `0`-relist `baseline` denominator) and confirms that at least one chambers flagged the petition (and/or aligned its briefing schedule with respondents' *Vide* cross-petition in No. 26-644).

2. **7–10 Fifth Circuit En Banc Poll with Published Dissents (`181 F.4th 593`)**:
   Although the panel's May 27, 2026 substituted opinion was unpublished, seven active Fifth Circuit judges (Jones, Smith, Richman, Ho, Duncan, Engelhardt, and Oldham) voted to rehear the jurisdictional dismissal en banc against ten opposing votes, producing forceful published dissents by Judge Jerry Smith (joined by Judge Duncan) and Judge James Ho (`petition.txt` App. 17a–36a). Both dissents highlight two themes that reliably attract Supreme Court scrutiny:
   - *Six years of unresolved qualified immunity ("Groundhog Day")*: Petitioners first moved to dismiss on legislative and qualified immunity in March 2020; the Fifth Circuit twice vacated summary denials and remanded for individualized immunity analysis (*Lopez I*, 2022; *Lopez II*, 2023); and in March 2025 the district court denied Petitioners' fourth motion to dismiss without prejudice while compelling mandatory mediation before a magistrate judge.
   - *Doctrinal clash with `Geo Group, Inc. v. Menocal`, 607 U.S. 438 (2026)*: Decided February 25, 2026 (three months before the panel's May 27, 2026 opinion, yet uncited by the panel), *Geo Group* reaffirmed that § 1291 collateral-order appealability is determined "by category, not case-specific circumstances." The Fifth Circuit panel relied heavily on post-notice-of-appeal, case-specific facts — that after Petitioners appealed on April 4, 2025, the parties and magistrate judge agreed in May/June 2025 not to hold the mediation — to conclude the March 31, 2025 order was not an appealable denial of immunity.

3. ***Vide* Cross-Petition (`No. 26-644`) and Below-Court Jurisdictional Alignment**:
   On November 13, 2026 (the 30-day Rule 12.5 deadline, the same day they waived in No. 26-493), respondents `Marin Lopez, et al.`, represented by veteran Supreme Court practitioner Paul Whitfield Hughes III, filed a *Vide* cross-petition (`26-644.json`, docketed November 17, 2026, response due December 17, 2026). Crucially, as both the panel (`App. 5a`) and Judge Smith (`App. 21a n.4`) noted, **both sides argued in the Fifth Circuit that § 1291 collateral-order jurisdiction existed**; the panel raised and dismissed for lack of jurisdiction *sua sponte*. In addition, CourtListener research reveals that the Eleventh Circuit in *Howe v. City of Enterprise*, 861 F.3d 1300, 1302–03 (11th Cir. 2017), expressly extended *Bouchard Transp. Co. v. Fla. Dep't of Env't Prot.*, 91 F.3d 1445 (11th Cir. 1996), from Eleventh Amendment sovereign immunity to **qualified immunity**, undercuting the Fifth Circuit panel's footnote (`App. 9a n.1`) distinguishing *Bouchard* as purely jurisdictional sovereign immunity.

---

## 3. Downward Adjustments — Severe Vehicle, Precedential, and Practical-Futility Headwinds
Despite those genuine flares, multiple severe vehicle flaws cap `P(grant)` well below the ~15%–25% range typical of clean post-CFR en-banc-dissent petitions:

1. **Unpublished Non-Precedential Panel Decision + Favorable Intra-Circuit Published Law**:
   The May 27, 2026 panel opinion is unpublished (`5th Cir. R. 47.5.4`) and binds no future Fifth Circuit panel or district court. Even Judge Smith noted (`App. 25a`) that the opinion "isn't binding Fifth Circuit law," and just seven days after it issued, a published Fifth Circuit opinion (*Wertenbroch v. Hardeman*, 178 F.4th 186 (5th Cir. June 3, 2026)) reaffirmed binding circuit law (*Carswell v. Camp*, 54 F.4th 307 (5th Cir. 2022)) that orders allowing proceedings to move forward while deferring qualified immunity are immediately appealable. The Court rarely expends plenary review to correct an unpublished intra-circuit outlier.

2. **Aborted Mediation, Stayed Discovery, and District-Judge Reassignment Make This an Exceptionally Poor Vehicle**:
   The Question Presented asks whether an order denying a QI motion to dismiss without prejudice and *requiring Petitioners to mediate* before deciding QI is immediately appealable. Yet here:
   - The March 31, 2025 order **cancelled all Rule 16 deadlines and halted discovery**, distinguishing it from *Carswell* and *Howe* (where Rule 26(f) discovery planning or discovery proceeded);
   - **No mediation ever occurred**, and Magistrate Judge Hacker terminated the mediation referral in May/June 2025, immediately triggering Petitioners' right under the order's express terms to refile their motion to dismiss within seven days;
   - **The district judge responsible for the five-year delay (Judge Hinojosa) is no longer assigned to the case**; as the panel emphasized (`App. 12a n.3`) and the SDTX docket (`7:20-cv-00033`, Entry 153) confirms, the action has been reassigned to Chief Judge Randy Crane; and
   - Even if Petitioners won plenary reversal at the Supreme Court establishing appellate jurisdiction in the Fifth Circuit, the Fifth Circuit has already twice declined (*Lopez I* and *Lopez II*) to adjudicate qualified immunity for 12 plaintiffs and 4 defendants in the first instance without an individualized district-court opinion — meaning a SCOTUS win would simply yield another remand to Chief Judge Crane, where the case already sits today.

3. **Under-Briefed Split, Zero Amici, and Collateral-Order Restraint**:
   Petitioners' brief cites only *Bouchard* (1996 Eleventh Amendment immunity) and an unpublished Third Circuit stay opinion (*Roth*), completely omitting *Howe v. City of Enterprise*, 861 F.3d 1300 (11th Cir. 2017). Zero amici supported the petition by the Rule 37.2 deadline. And the Court's modern collateral-order jurisprudence (*Digital Equipment*, *Will v. Hallock*, *Mohawk Industries*, and *Geo Group* itself, which unanimously rejected immediate appealability for *Yearsley* immunity) strongly resists expanding § 1291 categories to temporary case-management deferrals where discovery is stayed.

Balancing these opposing forces yields **`probability = 0.09`** (~6.3% plenary grant + ~2.7% cert-order summary vacatur/GVR).

---

## 4. Sub-Claims and Authorship Calibration
- **`relist-increment` (`0.97`)**: Critical procedural point: this cell is `moment: distribution` (`evt-petition-disposition`), not `moment: response-requested`, so `relist-increment` is **not** masked and resolves against whether final `distribution_count > 1`. Because the `2026-12-07.json` snapshot already records `distribution_count = 1` (Nov 17 distribution for the Dec 4 Conference) *plus* the Nov 19 `Response Requested (Due December 21, 2026)` entry, Clerk's Office practice requires a second `DISTRIBUTED for Conference` entry once the requested BIO is filed or its time expires. Only a pre-redistribution Rule 46 dismissal/settlement or mootness withdrawal (~3% risk) prevents `distribution_count` from reaching at least `2`.
- **`cvsg-increment` (`0.005`)**: Paid-segment CVSG base rate is `1.3%` (`186 / 14,330`); a local Texas school-district § 1983 procedural appeal carries virtually no federal-government interest warranting an SG invitation.
- **`summary-disposition-route` (`0.30` conditional on grant)**: Slightly below the historical ~35%–45% cert-order share of grants because there is no pending SCOTUS merits case for a routine hold-GVR (`same-question.json` has `0` matches), but still substantial (`30%`) because qualified immunity is the Court's primary domain for *per curiam* summary vacaturs/reversals and because *Geo Group* (Feb. 2026, uncited by the panel) or intervening SDTX mootness (*Munsingwear*) supplies a plausible GVR hook without burning a plenary argument slot on a flawed vehicle.
- **`dissent-from-denial` (`0.06` conditional on denial) & `order-writers`**: Roughly 3–4x the paid-denial base rate because 7–10 Fifth Circuit en banc polls with published Smith/Ho dissents on qualified immunity disproportionately draw short dissents or statements respecting denial from Justice Alito (`0.022`, Fifth Circuit Justice and *Geo Group* concurrence author), Justice Thomas (`0.018`, most frequent cert-denial writer and *Geo Group* concurrence author), or Justice Gorsuch (`0.011`), with minor probabilities across Kavanaugh (`0.005`), Sotomayor (`0.002`), Jackson (`0.002`), Roberts (`0.001`), Kagan (`0.001`), and Barrett (`0.001`) (summing to `0.063`, consistent with `0.91 * 0.06 ≈ 0.055` unconditional denial-writing probability plus occasional multi-author or summary-order dissents).

---

## 5. Key Uncertainties & Where to Discount This Forecast
1. **Unseen Text of *Vide* Cross-Petition No. 26-644 and Forthcoming Dec. 21 BIO**: Only the docket metadata for No. 26-644 (`26-644.json` and its corpus row) is available; its petition PDF is not staged in `record/documents/`, and the BIO in No. 26-493 is not due until December 21, 2026. If Paul Hughes's filings urge the Court to grant *both* petitions (acquiescing in § 1291 jurisdiction as plaintiffs did in the Fifth Circuit) rather than opposing No. 26-493 on vehicle grounds and framing No. 26-644 as purely conditional under Rule 12.5, true grant/GVR odds could sit closer to `14%–18%`; conversely, a sharp vehicle opposition highlighting the cancelled mediation and reassignment to Chief Judge Crane would push true grant odds closer to `3%–5%`.
2. **District Court Proceedings Before Chief Judge Crane**: RECAP entries on SDTX `7:20-cv-00033` confirm the case remained open through a September 29, 2026 Status Report and an unnumbered November 20, 2026 Oral Order (whose text is not on RECAP) with no refiled motion to dismiss yet docketed. If Chief Judge Crane adjudicates qualified immunity while the petitions are pending, mootness could trigger either a denial or a *Munsingwear* GVR/Rule 46 dismissal.
