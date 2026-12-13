# Predictor Rationale (`reasoning.md`)

## Bottom-Line Numbers

- **`probability` / `disposition`:** `0.68` (`granted = 1`, `predicted_disposition = "granted"`)
- **`relist-increment`:** `0.78`
- **`cvsg-increment`:** `0.0` (vacuous; CVSG already ordered on `2026-06-22`)
- **`summary-disposition-route`:** `0.37` (conditional on grant: ~35% summary reversal, ~2% GVR, ~63% plenary review)
- **`dissent-from-denial`:** `0.34` (conditional on denial)
- **`big_case_score`:** `0.76`

---

## 1. Base-Rate Anchor (`context.json` and `metrics/statpack.md`)

`record/context.json` fixes this cell in **forward mode** (`snapshot_date = 2026-12-13`, `term = 2025`, `salience_version = sal-v10`, `band = high`):

1. **Scored Band Anchor (`cert_anchor`):** The scored yardstick is `cert_anchor.rate = 0.3455` (`34.55%`), pooled over the 10-Term lookback strictly prior to OT2025. Checking `metrics/statpack.md` ("Cert grant base rates by salience band (paid scored segment)"), the strictly prior `high`-band rows (OT2017–OT2024) sum to `n = 712` resolved petitions (`95 + 83 + 82 + 117 + 85 + 78 + 75 + 97`) with 246 grants (`246 / 712 = 0.3455`). Per the leakage rule, OT2025 (`0.382`, `n = 55`) is excluded from the anchor because it is this petition's own docket-number Term.
2. **Amicus Reference Line (`cert_amicus_line` and statpack amicus cut):** `context.json` counts `cert_amicus_briefs = 5` (four cert-stage supporter briefs—Students for Fair Admissions/AAER/Do No Harm; West Virginia and 17 Other States; Manhattan Institute; America First Legal Foundation—plus the United States' invited CVSG brief) and gives `cert_amicus_line.rate = 0.3513` (`arm = "some"`, `basis = "arm"`, `arm_resolved = 501`). Because `high` salience already incorporates early attention signals, the within-band `some` rate (`35.1%`) sits only slightly above the unconditional `high`-band anchor (`34.6%`). In the unbanded paid scored segment (`metrics/statpack.md`), `2+` amicus briefs grant at `43.6%` (`n = 594`) versus `25.0%` for `0` (`n = 396`) and `18.8%` for `1` (`n = 154`), though `n = 1,401` rows sit in `(unknown)` (`20.9%`), so I treat the unbanded amicus table cautiously as a coverage-selected stakes proxy rather than an additive lift.
3. **CVSG and Relist Cuts (`metrics/statpack.md` and corpus priors):**
   - In `metrics/statpack.md` ("Cert petitions by CVSG status (paid scored segment)"), petitions reaching a terminal `CVSG` grant at **`45.7%` (`n = 116`)** versus `26.5%` (`n = 2,429`) without a CVSG. Crucially, that `45.7%` pools across *all* SG recommendations—the majority of which recommend *denial*.
   - In `metrics/statpack.md` ("Cert petitions by relist count (paid scored segment)"), terminal relist buckets show `0` relists at `5.1%` (`n = 1,419`), `1` relist at `32.5%` (`n = 514`), `2` relists (`3` distributions) at `69.9%` (`n = 289`), and `3+` relists (`4+` distributions) at `66.1%` (`n = 298`). Here, however, `distribution_count = 3` reflects a specific procedural path rather than two post-briefing conference relists: Distribution #1 (`Mar 17, 2026` for `4/2/2026`) followed Respondent's waiver and was preempted by the `Mar 23, 2026` response request; Distribution #2 (`Jun 2, 2026` for `6/18/2026`) produced the `Jun 22, 2026` CVSG order; and Distribution #3 (`Dec 9, 2026` for `1/8/2027`) is the **first post-CVSG distribution**.

---

## 2. Adjustments from the `0.3455` Anchor to `0.68`

### Upward Adjustments (`+0.43` combined before vehicle discounts)

1. **Solicitor General's Explicit Recommendation Against Denial (`+0.36`):**
   - On November 24, 2026, the Solicitor General filed the United States' invited brief (`Saadeh_final.pdf`). While cert-stage amicus briefs are not staged in `record/documents/` by pipeline design, both Petitioner's Supplemental Brief (`Dec 8, 2026`) and Respondent's Supplemental Brief (`Dec 9, 2026`), confirmed by indexed snippets of `Saadeh_final.pdf`, agree on the brief's exact structure and bottom line:
     - Part A ("The decision below is egregiously wrong") argues that the New Jersey Appellate Division's First Amendment holding cannot be squared with *Boy Scouts of America v. Dale*, 530 U.S. 640 (2000), *Roberts v. U.S. Jaycees*, 468 U.S. 609 (1984), *Hishon v. King & Spalding*, 467 U.S. 69 (1984), or *Runyon v. McCrary*, 427 U.S. 160 (1976), and makes "the particularly pernicious mistake of putting a judicial imprimatur on racial discrimination."
     - Part B ("Summary reversal is warranted") recommends **summary reversal** as the primary disposition and **plenary review** as the explicit alternative ("Although the Court could grant plenary review, this case does not demand full-dress briefing and argument"; as Petitioner notes, citing `CVSG-Br. 15`, "the one course the government does not recommend is denying certiorari").
     - Part C ("There is no impediment to summary reversal") expressly vets and rejects Respondent's Article III standing, mootness/voluntary-cessation, and undecided-state-law objections.
   - Historically and in recent corpus priors, when a CVSG returns with an affirmative SG recommendation to grant or reverse (rather than the far more common recommendation to deny), the grant rate jumps from the ~46% unconditioned CVSG average into the ~70%–80% range. Notably, in *E.M.D. Sales, Inc. v. Carrera*, No. 23-217 (`scotus/69345060`), the SG recommended *summary reversal or denial* (opposing plenary review), and the Court still granted plenary review. Here the SG supports plenary review in the alternative, reducing the risk that Justices skeptical of summary disposition simply deny.
   - Equally telling is **timing**: Respondent's Brief in Opposition (`May 26, 2026`) had *already* surfaced every vehicle objection (unpublished opinion, no split, *ASARCO* standing, November 2025 policy revision, undecided NJLAD predicate), and Petitioner had already submitted his Rule 32.3 standing declaration (`Jun 8, 2026`) *before* the June 18, 2026 Conference. Rather than denying on those vehicle grounds, the Court called for the Solicitor General's views—and the SG came back clearing the vehicle and urging reversal.

2. **Doctrinal Salience and Broad Cert-Stage Coalition (`+0.07`):**
   - The case sits at the intersection of two marquee Roberts Court priorities after *Students for Fair Admissions, Inc. v. President & Fellows of Harvard College*, 600 U.S. 181 (2023), and *303 Creative LLC v. Elenis*, 600 U.S. 570 (2023): whether private entities can repurpose First Amendment expressive-association doctrine to immunize explicit racial, ethnic, sex, or LGBTQ+ quotas from federal and state civil-rights statutes (42 U.S.C. § 1981, Title VII, Title VI, NJLAD) by declaring an expressive commitment to "diversity."
   - Early Court engagement (calling for a response sua sponte after Respondent waived, followed by a CVSG) plus 18 amici States and major repeat-player litigators (Consovoy McCarthy for Petitioner; SFFA/AAER, Manhattan Institute, and America First Legal as amici) reinforce that at least four Justices took a serious look at intervening.
   - Finality under 28 U.S.C. § 1257 is clean and uncontested: the Appellate Division directed dismissal of the entire complaint with prejudice solely on a federal constitutional ground, and the New Jersey Supreme Court denied certification (`261 N.J. 556`).

### Downward Adjustments / Vehicle Friction (`-0.095` combined)

1. **Unpublished State Intermediate Decision & Conceded Absence of a Square Split (`-0.045`):**
   - The decision below (`2024 WL 5182644`) is an unpublished, non-precedential opinion of the New Jersey Appellate Division (N.J. Ct. R. 1:36-3). Moreover, the Solicitor General agreed with Respondent that Petitioner's claimed split with *American Alliance for Equal Rights v. Fearless Fund Management, LLC*, 103 F.4th 765 (11th Cir. 2024), is overstated because *Fearless Fund* addressed commercial grant-making/contracting under § 1981 (*Runyon*) rather than internal leadership governance of a voluntary professional association under *Dale*. Some swing Justices (e.g., Chief Justice Roberts, Justice Kavanaugh, or Justice Barrett) may question spending plenary oral-argument time on a non-precedential state intermediate ruling in the absence of a true split—creating a "between-two-stools" risk if fewer than five Justices want to summarily reverse on the papers and fewer than four want full plenary review.
2. **Article III Standing (*ASARCO*), November 2025 Policy Change, and Undecided NJLAD Predicate (`-0.050`):**
   - Because New Jersey state courts lack an Article III case-or-controversy requirement, whether Saadeh was genuinely "able and ready" to serve in an at-large seat (*Northeastern Fla. Chapter, AGC v. Jacksonville*, 508 U.S. 656, 666 (1993)) was contested tangentially in summary-judgment briefing rather than adjudicated under federal standing standards, prompting Petitioner's non-record Rule 32.3 declaration (`party-letter.txt`). While the SG persuasively explains why the trial court's entry of an injunction and order setting a damages trial (`App. 60a`) plus past exclusions confer Article III standing under *ASARCO Inc. v. Kadish*, 490 U.S. 605 (1989), Respondent's factual challenge to Saadeh's intent to serve (citing deposition testimony and his 2019 resignation as Somerset County trustee) and NJSBA's representation that it modified its policy in November 2025 add non-trivial DIG/vehicle friction. Finally, because the Appellate Division *assumed without deciding* an NJLAD violation (`App. 3a–4a`), NJSBA could still prevail on state statutory grounds on remand.

Net calculation: `0.3455 + 0.36 + 0.07 - 0.095 = 0.6805` → **`0.68`**.

---

## 3. Calibration of Auxiliary Claims, `order-writers`, and `big_case_score`

- **`summary-disposition-route = 0.37` (conditional on grant) and `predicted_disposition = "granted"`:**
  - Conditional on a grant (`0.68`), I place **plenary review at ~63%** (`~0.428` unconditional), **summary reversal at ~35%** (`~0.238` unconditional), and **GVR at ~2%** (`~0.014` unconditional).
  - Why 35% conditional summary reversal? Both the SG (primarily) and Petitioner explicitly request summary reversal, and the Court occasionally grants per curiam summary reversals in state civil appeals (e.g., *Doe v. Dynamic Physical Therapy, LLC*, No. 25-180, decided Dec. 8, 2025).
  - Why 63% conditional plenary review (making `"granted"` the modal predicted disposition)? In our corpus scan of all 28 CVSG grants in the 2020s, **0 of 28** were resolved by same-day summary reversal—including *E.M.D. Sales* (`23-217`), where the SG explicitly urged summary reversal *instead* of plenary review, yet the Court set the case for plenary argument. Applying *Dale* vs. *Jaycees*/*Runyon* to voluntary-association DEI quotas, while addressing contested *ASARCO* standing and three likely dissenting votes against summary action, strongly favors plenary briefing and argument over an unsigned per curiam order.
- **`relist-increment = 0.78`:**
  - Checking recent OT2024–OT2026 CVSG dockets in the corpus (`25-944` *Robinhood*, `25-828` *GEO Group*, `25-183` *Crowther*, `25-159` *Hoffmann*, `24-1016` *RiseandShine*, `24-1068` *Monsanto*, `24-889` *Hikma*) confirms that the Court almost always relists at least once *after* the initial post-CVSG conference before granting plenary review (and often even before denying, as in *GEO Group*). Because `distribution_count = 3` here includes two pre-CVSG distributions (`4/2/2026` and `6/18/2026`) and only the initial post-CVSG distribution (`1/8/2027`), any post-`1/8/2027` relist—whether one vehicle-check relist before a plenary grant, multiple relists for a summary reversal, or multiple relists for a dissent from denial—pushes the terminal distribution count to `4+`. Only an immediate clean denial (or immediate un-relisted grant) out of the `1/8/2027` Conference leaves the count at `3` (~22% combined chance).
- **`cvsg-increment = 0.0`:**
  - `context.json` already records `cvsg_date = "2026-06-22"`; a second CVSG will not occur, and the harness masks this claim as vacuous.
- **`dissent-from-denial = 0.34` and `order-writers`:**
  - Conditional on a denial (`0.32`), there is a heightened (`0.34`) chance of a dissent from denial or statement respecting denial because the SG called the ruling below "egregiously wrong" and a "judicial imprimatur on racial discrimination." Unconditionally, denial with a separate writing is `0.32 * 0.34 ≈ 0.109`, led by Justice Alito (`0.056` total; Third Circuit Justice and author of the *Coalition for TJ* dissent from denial) and Justice Thomas (`0.048`), with smaller probabilities for Justice Gorsuch (`0.024`) and Justice Kavanaugh (`0.016`).
  - Conversely, conditional on a per curiam summary reversal (`~0.238` unconditional), Justices Sotomayor (`0.055`) and Jackson (`0.038`)—and much less often Justice Kagan (`0.012`)—have meaningful unconditional probabilities of authoring a dissent from summary reversal, while Chief Justice Roberts (`0.005`) and Justice Barrett (`0.007`) rarely author separate cert-order writings.
- **`big_case_score = 0.76`:**
  - Decoupled from grant odds, a Supreme Court merits ruling deciding whether the First Amendment right of expressive association shields private organizations' demographic DEI quotas from antidiscrimination laws would carry major national legal and public-policy significance across civil-rights enforcement, non-profit governance, and private-sector DEI litigation, moderated slightly by the specific factual posture of internal voluntary bar-association leadership seats.

---

## 4. Key Uncertainties and Input Caveats

- **Unstaged CVSG brief text:** All six staged filings in `record/documents/` (`petition.txt`, `questions-presented.txt`, `brief-in-opposition.txt`, `cert-reply.txt`, `party-letter.txt`, `supplemental-brief.txt`) have complete text (`empty_text: false`). Consistent with pipeline rules (which do not stage cert-stage amicus briefs), the Solicitor General's November 24, 2026 CVSG brief (`Saadeh_final.pdf`) is not staged in `record/documents/`. However, both parties' December 8–9, 2026 supplemental briefs quote and analyze its pages in detail, and `web_search` snippets of `Saadeh_final.pdf` confirmed its exact table of contents, introduction, and primary/alternative recommendations. A small residual uncertainty remains around the exact nuance of the SG's discussion of NJSBA's unusual quota structure at `CVSG-Br. 14–16`.
- **Conference coalition dynamics:** The single largest substantive uncertainty is how the Justices resolve the tension between the SG's preference for summary reversal (doubting any circuit split) and the institutional reluctance to summarily reverse a novel *Dale* ruling over standing objections. While *E.M.D. Sales* suggests plenary grant is the dominant resolution, a three-way split among plenary-grant, summary-reversal, and vehicle-averse Justices accounts for the remaining `0.32` denial probability.
