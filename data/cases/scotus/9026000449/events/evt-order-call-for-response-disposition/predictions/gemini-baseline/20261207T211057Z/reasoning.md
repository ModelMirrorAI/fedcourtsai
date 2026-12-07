# Predictor Rationale (`gemini-baseline`)

## Bottom-Line Forecast

- **`probability` (`P(grant family)`)**: `0.28` (`granted = 0`, `predicted_disposition = "denied"`, `confidence = 0.62`)
- **Decomposition of disposition mass**: `denied` ~`0.710`, `gvr` ~`0.271`, `dismissed` ~`0.010`, plenary `granted` ~`0.008`, `summary-reversal` ~`0.001`.
- **Declared claims (`cert-v3`)**:
  - `disposition`: `0.28`
  - `relist-increment`: `0.97`
  - `cvsg-increment`: `0.005`
  - `summary-disposition-route`: `0.97`
  - `dissent-from-denial`: `0.012`
- **`big_case_score`**: `0.18`

---

## 1. Empirical Base Rates and Anchors

From `record/context.json` and `metrics/statpack.md`, the baseline priors for this paid OT2026 petition (`band: "baseline"` under `sal-v10`, `distribution_count = 1`, `cvsg_date = null`, `cert_amicus_briefs = 0`) are low:

1. **Frozen salience anchor (`cert_anchor`)**: `0.051859` (**5.19%**), representing the 10-Term strict-prior risk-set grant-family rate (`[reached]`) for private paid petitions starting in `baseline` under `sal-v10` (ranging across OT2017–OT2025 from 4.3% `[n=1301]` in OT2025 to 6.0% `[n=1243]` in OT2024 and `[n=1283]` in OT2023, whereas petitions that *terminate* in `baseline` without escalating grant at only 0.7%–1.9%).
2. **Amicus-adjusted reference (`cert_amicus_line`)**: `0.026860` (**2.69%**) for the `none` arm (`0` cert-stage amicus briefs, `arm_resolved = 10,350`, rule `amicus-line-v2`). Across the full paid scored segment in `metrics/statpack.md`, petitions ending with `0` cert amici (`n=11,215` resolved) resolve `denied` 95.1%, `granted` 1.9%, `gvr` 1.8%, `dismissed` 1.2% (3.7% grant-family).
3. **Relist, CVSG, and originating-court cuts (`metrics/statpack.md`)**:
   - Paid scored petitions with `0` relists (`n=10,328` resolved) grant at 1.8% (`granted` 1.3%, `gvr` 0.5%); with `1` relist (`n=2,530` resolved) at 13.6% (`granted` 8.3%, `gvr` 5.3%).
   - Petitions with `cvsg = none` (`n=13,675` resolved) resolve in the grant family 6.3% of the time (`granted` 4.0%, `gvr` 2.3%).
   - State appellate petitions from Florida grant exceedingly rarely: Supreme Court of Florida (`n=614` resolved) sits at 0.2% `gvr` / 0.0% `granted`; Florida Fourth DCA (`n=195` resolved) at 0.5% `granted`; Florida First DCA (`n=149` resolved) at 0.0%.
4. **SCOTUS merits disturbed rate (`metrics/statpack.md`)**: Across `n=560` parsed merits decisions in the corpus, the Court disturbs the judgment below **70.5%** of the time (252 reversed, 131 vacated, 12 affirmed in part vs. 149 affirmed, 12 DIG, 4 equally divided) — a crucial parameter here because ultimate GVR relief depends on which way the Court decides the pending lead case, *Marschner v. Marschner*, No. 25-1349.

---

## 2. Case-Specific Evidence Driving the Upward Adjustment (5.19% → 28.0%)

For an ordinary pro se petition from a one-word Florida Second District Court of Appeal per curiam affirmance ("Affirmed.") with zero amicus support, even a Call for a Response (CFR) would leave grant-family odds below 5%. Here, however, the provisioned filings and snapshot reveal a classic **hold-for-pending-merits-case** posture:

1. **Direct overlap between Question 1 and *Marschner v. Marschner*, No. 25-1349**:
   - On October 1, 2026 — eight days after petitioner filed this petition on September 23, 2026 — the Court granted certiorari in *Marschner v. Marschner*, No. 25-1349 (from *Marschner v. Marschner*, 2026 ND 66), which asks whether the Uniformed Services Former Spouses' Protection Act (USFSPA), 10 U.S.C. § 1408, requires state courts to refuse enforcement of indemnification provisions in divorce settlement agreements.
   - In the record below (`appendix.txt`, Appendix C & G), the Hillsborough County circuit judge initially denied the former spouse's motion to enforce the divorce decree's military-retirement payment and indemnification clause on July 10, 2025 under *Howell v. Howell*, 581 U.S. 214 (2017), because DFAS had determined that 100% of petitioner's retired pay was disability-based, leaving zero federally divisible disposable retired pay. On rehearing (October 3, 2025), however, the trial court reversed course and ordered $81,648.61 in arrears plus continuing monthly payments of $1,838.25 (with COLA), expressly framing the dispositive issue as whether state contract law allows a court to enforce a voluntary marital settlement agreement providing indemnification that the court could not impose absent agreement — citing the pro-enforcement state supreme court line (*Jones* in Alaska, *Yourko* in Virginia, and *Tronsrue* in Illinois).
   - That trial-court rationale tracks the exact federal preemption question under plenary review in *Marschner*.
2. **Timing of the November 19, 2026 Call for a Response**:
   - Respondent (listed as self-represented on the Supreme Court docket after making no appearance as appellee in the Florida Second DCA) filed no response by the initial November 2, 2026 due date. That same day, petitioner filed a well-structured Rule 15.8 supplemental brief alerting the Court to the October 1 grant in *Marschner* and requesting a hold.
   - Two days after the petition was distributed on November 17 for the December 4, 2026 Conference, the Court requested a response (due December 21, 2026). Under standard Court practice, requesting a response on an unopposed petition overlapping a newly granted merits case is the standard procedural step before placing the petition in a hold (and a prerequisite before the Court would ever issue a post-decision GVR).

---

## 3. Why `probability` Stops at `0.28` Rather Than Crossing `0.50`

Despite the strong signal that the Court is considering a *Marschner* hold, three structural constraints keep the expected grant-family probability well below 50%:

### A. Opposite Lower-Court Polarity Relative to *Marschner* (The Main Ceiling)

A hold pending a granted merits case does **not** automatically convert into a GVR; it converts into a GVR primarily when the pending merits decision **repudiates** (or casts serious doubt upon) the outcome below, and converts into a **denial of certiorari** when the merits decision **validates** the outcome below.

Here, *JenKings* and *Marschner* sit on **opposite sides** of the state-court split:
- In *Marschner* (`2026 ND 66`), the North Dakota Supreme Court **refused** enforcement on federal preemption grounds (ruling for the veteran), and the **former spouse** petitioned for certiorari (No. 25-1349, represented by Adam Unikowsky).
- In *JenKings*, the Florida courts **enforced** the contractual indemnification obligation (ruling for the former spouse), and the **veteran** petitioned for certiorari.

How likely is *Marschner* to affirm vs. reverse North Dakota?
- **Arguments favoring reversal in *Marschner* (~55% weight)**: First, the Court's empirical merits disturbed rate across `n=560` parsed grants is **70.5%**. Second, the Court previously denied certiorari in four state supreme court cases where veterans challenged decisions enforcing contractual indemnification (*Foster II* in 2023, *Martin* in 2024, *Yourko* in 2024, and *Tronsrue* in January 2026), then granted the former spouse's petition in *Marschner* on its very first conference distribution (`distribution_count = 1`, `scotus/73500251`). Third, contract-preemption doctrine (e.g., distinguishing state-imposed obligations from voluntary private undertakings, alongside Justice Thomas's textualist concurrence in *Howell* questioning obstacle preemption beyond § 1408(c)(1)'s text) gives the petitioner in *Marschner* a strong path to reversal, especially to prevent windfalls where a servicemember retains marital-property or alimony concessions negotiated in exchange for a guaranteed income stream. If *Marschner* broadly holds that voluntary indemnification clauses are enforceable under state contract law, the Florida decision below is **consistent** with *Marschner*, and a held petition here will simply be **denied** on cleanup (~92% denial; ~8% GVR only if the opinion attaches new § 5301 collection conditions inconsistent with the Florida trial order's broad language).
- **Arguments favoring affirmance in *Marschner* (~35% weight) or a narrow/split ruling (~10% weight)**: *Howell* was unanimous (8–0) and declared that state indemnification or reimbursement orders displacing a disability waiver are preempted regardless of form; *Mansell v. Mansell*, 490 U.S. 581, 585–86 (1989), itself arose from a negotiated property settlement incorporated into a divorce decree; and 10 U.S.C. § 1408(a)(2) expressly defines a covered "court order" to include a court-ratified or approved property settlement incident to a divorce decree. Moreover, the corpus record for *Marschner* (`scotus/73500251`, polled December 5, 2026) shows no top-side merits amicus brief from the Solicitor General supporting the former spouse. Thus, affirmance in *Marschner* remains a substantial (~35%) possibility, with another ~10% for a narrow vacatur, qualified § 5301 source-of-funds holding, or vehicle DIG.

### B. Procedural and Vehicle Friction Below (Florida Unexplained PCA & 2022 Decree Finality)

Even before or after *Marschner*, this record carries material vehicle and independent-state-ground friction:
1. **Unexplained Florida Second DCA PCA and state-law res judicata**: The decision under review is a one-word `PER CURIAM. Affirmed.` enforcing an **unappealed August 18, 2022 final dissolution judgment**. As petitioner candidly discloses (`petition.txt` at 21), the former spouse expressly invoked state-law res judicata (citing *Foster v. Foster*, 509 Mich. 109 (2022), cert. denied, 144 S. Ct. 79 (2023)) in her July 14, 2025 rehearing motion, and *Mansell* (490 U.S. at 586 n.5) leaves the res judicata effect of final divorce decrees to state law. Furthermore, petitioner retired in 2014 and already had 100% disability-based pay at the time of the July/August 2022 stipulated dollar figure ($1,838.25/month), and made partial payments in 2022 and 2023 without appealing the 2022 decree. Under Florida's "tipsy coachman" rule, an unexplained PCA affirms if any record ground supports the judgment.
2. **Effect on hold and GVR rates**: While the trial court's October 3, 2025 order rested expressly on the federal contract-vs.-preemption rationale rather than preclusion — which usually suffices for a hold and a *Lawrence v. Chater* GVR when an intervening decision rejects the relied-upon federal rule — these vehicle complications create roughly a **25% probability** that the Court denies review outright at the post-CFR conference without holding (or dismisses ~1%), and roughly an **18% probability** that even if held and *Marschner* affirms North Dakota, the Court declines to GVR an unexplained state PCA potentially resting on 2022 judgment finality.

### C. Question 2 Adds Negligible Independent Grant Weight

Question 2 asks whether 38 U.S.C. § 5301(a)(1) bars the trial court's separate September 22, 2025 equitable-distribution enforcement order requiring payment of $74,227.94 ($30,000 cash equalization plus $29,689.83 credit-card debt and statutory interest). As the petition itself acknowledges, those obligations were tied in the 2022 decree to non-exempt USAA 401(k) QDRO proceeds that petitioner actually received in late 2022; the 2025 order imposed no contempt sanction and attached no VA benefit account; and both the rehearing denial and the appellate PCA are unexplained. Question 2 is not under review in *Marschner* and will not independently draw plenary review or a GVR.

### Decision-Tree Arithmetic

Combining these branches:
- **Pre-hold termination (`0.25`)**: `0.24` denied at post-CFR conference + `0.01` Rule 46 dismissal = `0.25` non-grant.
- **Held pending *Marschner* (`0.75`)**:
  - *Marschner* reverses broadly (`0.75 × 0.55 = 0.4125`): `8%` GVR (`0.033`), `92%` denied (`0.3795`).
  - *Marschner* affirms North Dakota (`0.75 × 0.35 = 0.2625`): `82%` GVR (`0.215`), `18%` denied (`0.0473`).
  - *Marschner* narrow/qualified holding or DIG (`0.75 × 0.10 = 0.0750`): `31%` GVR (`0.023`), `69%` denied (`0.052`).
- **Standalone plenary grant / summary reversal tail**: ~`0.009` (`0.008` plenary grant, `0.001` summary reversal).
- **Total grant-family `probability`**: `0.033 + 0.215 + 0.023 + 0.009 = 0.280` (**0.28**).

---

## 4. Justification of Secondary Claims and Scores

- **`relist-increment` (`0.97`)**: `record/context.json` freezes `distribution_count = 1` from the November 17, 2026 distribution for the December 4, 2026 Conference. Because the Court requested a response on November 19, 2026 (due December 21, 2026), the petition could not be resolved at the December 4 conference and **must** be re-distributed for at least a second conference in early 2027 once the response window closes, unless withdrawn or dismissed under Rule 46 beforehand (~2–3% tail risk). Thus, `distribution_count` at resolution is virtually certain (~97%) to exceed `1`.
- **`cvsg-increment` (`0.005`)**: With *Marschner* already granted for plenary argument without a cert-stage CVSG, an invitation to the Solicitor General on a pro se Florida DCA follow-on petition has near-zero probability (0.5%, well below the 1.3% paid-segment baseline).
- **`summary-disposition-route` (`0.97`)**: Conditional on entering the grant family (`0.28`), ~97% of that mass (`~0.272 / 0.280`) consists of a summary GVR (or tiny summary-reversal sliver) in the cert order rather than standalone plenary briefing and oral argument, given self-represented parties on both sides and *Marschner* occupying the plenary slot.
- **`dissent-from-denial` (`0.012`) & `order-writers`**: Conditional on denial, a noted dissent or statement respecting denial is unlikely (1.2%) because *Marschner* already provides every Justice a full merits forum on Question 1. Per-Justice unconditional writing probabilities in `order-writers` are highest for Thomas (`0.005`), Alito (`0.004`), and Gorsuch (`0.003`), reflecting both occasional statements on veterans' benefit preemption upon denial and Thomas/Alito's periodic dissents from *Lawrence v. Chater* GVRs of unexplained state court orders.
- **`big_case_score` (`0.18`)**: While the underlying USFSPA indemnification issue matters to military families nationwide, *Marschner* is the lead merits vehicle carrying those doctrinal stakes; this pro se intermediate state PCA appeal has low standalone prominence.

---

## 5. Uncertainties and Input Notes

1. **Respondent's upcoming response behavior**: Respondent made no appearance in the Florida Second DCA and is currently listed pro se on the Supreme Court docket. Whether she retains experienced appellate/Supreme Court counsel to press state-law res judicata and tipsy-coachman PCA arguments by December 21, 2026 — or defaults on the CFR — materially affects both the pre-hold denial hazard and the post-*Marschner* GVR rate.
2. ***Marschner* merits uncertainty**: Oral argument in *Marschner* has not yet occurred as of this cell's cutoff, so my 55% / 35% / 10% split across *Marschner* merits outcomes carries meaningful uncertainty (`confidence = 0.62`).
3. **Record and upstream tool notes**: All four provisioned text files (`petition.txt`, `supplemental-brief.txt`, `appendix.txt`, `questions-presented.txt`) had `empty_text: false` and `truncated: false`; as is standard for paper-scanned pro se appendices, the Supreme Court's public PDF in `appendix.txt` reproduces all court opinions and orders below (1a–49a) while noting that non-opinion hearing transcripts and exhibits (50a–156a) remain on file in the Clerk's Office. During retrieval, both CourtListener MCP `search` calls returned HTTP 429 daily rate-limit errors, so external legal verification relied on `fedcourts query` corpus lookups, the comprehensive provisioned trial orders, and web verification of *Marschner v. Marschner* (No. 25-1349).
