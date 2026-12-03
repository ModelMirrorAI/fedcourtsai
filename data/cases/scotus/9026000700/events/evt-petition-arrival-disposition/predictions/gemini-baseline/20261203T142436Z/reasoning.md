# Predictor Rationale — `scotus/9026000700` (`evt-petition-arrival-disposition`)

## Summary of Forecast Numbers

- **`granted`**: `1` (`predicted_disposition`: **`"gvr"`**)
- **`probability` / `claims[disposition]`**: **`0.57`**
- **`claims[relist-increment]`**: **`0.98`**
- **`claims[cvsg-increment]`**: **`0.002`**
- **`claims[summary-disposition-route]`** *(conditional on grant)*: **`0.96`**
- **`claims[dissent-from-denial]`** *(conditional on denial)*: **`0.06`**
- **`big_case_score`**: **`0.82`**
- **`confidence`**: **`0.72`**

---

## 1. Provisioned Record and Input Constraints

The provisioned snapshot (`record/snapshots/2026-12-03.json`) captures Docket No. 26-700, *Markwayne Mullin, Secretary, Department of Homeland Security, et al. v. Gabriel Antonio Buele Morocho, et al.*, docketed December 2, 2026 (petition filed November 25, 2026; response due January 4, 2027), seeking review of the Third Circuit's published consolidated decision in Nos. 26-1150 & 26-1454 (decided August 28, 2026). Solicitor General D. John Sauer is counsel of record for the federal petitioners.

Per `record/context.json`, `paper_only_filings` is `true` under Supreme Court Rule 34.6 (the consolidated appeals below arise from immigration habeas petitions, and co-respondent Wanderson Lopes de Andrade has a pending asylum application), so party filings are submitted on paper only and are expectedly absent from `record/documents/`. However, `record/documents/` provides both `lower-court-docket.txt` (confirming no rehearing petition was filed in the Third Circuit before SCOTUS docketing) and `decision-below.txt` (the Third Circuit's slip opinion, 153 KB, `truncated: true` near the end of Part IV of Judge Mascott's dissent).

In `Buele Morocho v. Warden Philadelphia FDC`, a divided Third Circuit panel (Judge Shwartz, joined by Judge McKee; Judge Mascott dissenting) affirmed habeas relief ordering individualized bond hearings for two noncitizens who entered the United States without inspection years earlier (Buele Morocho in 2007; Lopes de Andrade in 2021) and were detained in the interior in 2025 under DHS's post-*Matter of Yajure Hurtado* mandatory-detention policy. Crucially, the panel majority rested its affirmance on **two holdings**:
1. **Statutory holding (Part II, slip op. 7–37):** Noncitizens already residing in the interior after entering without inspection are "deemed" applicants for admission under 8 U.S.C. § 1225(a)(1) but are not actively "seeking admission" under 8 U.S.C. § 1225(b)(2)(A), so their detention is governed by discretionary detention with bond eligibility under 8 U.S.C. § 1226(a).
2. **Alternative constitutional holding (Part III, slip op. 38–42 & n.30):** Applying *Mathews v. Eldridge*, detaining long-present interior noncitizens without individualized bond hearings violates Fifth Amendment procedural due process.

Judge Mascott dissented on both statutory text/structure (invoking § 1225(a)(1)'s Chapter-wide deeming clause and § 1225(b)(2)(B)'s exceptions) and procedural due process.

---

## 2. Base-Rate Anchoring (`context.json` and `metrics/statpack.md`)

1. **Salience-band anchor (`federal`):** `record/context.json` freezes `band: "federal"`, `salience_version: "sal-v10"`, and `cert_anchor.rate = 0.731132` (`lookback_terms: 10`, pooling OT2017–OT2025 strictly prior to OT2026). In `metrics/statpack.md`, the rendered table heading reads `### Segment base rate by salience band (sal-v9)` — a version mismatch against `context.json`'s `sal-v10` that I have noted as an `info` flag in `flags.json` per the prompt contract. Following the prompt's fallback rule, anchoring on the `federal` caption-class floor's bracketed `reached` column across OT2017–OT2025 in `statpack.md` yields the identical `155 / 212 = 73.11%` grant-family rate (summing 28, 16, 30, 19, 12, 43, 27, 21, and 16 resolved rows across 2025 down to 2017).
2. **Amicus-adjusted reference (`cert_amicus_line`):** With `cert_amicus_briefs = 0` one day after docketing, `context.json` records `cert_amicus_line.rate = 0.688742` (`arm = "none"`, `arm_resolved = 151` under `amicus-line-v2`). In `statpack.md`'s terminal marginal cut (`Cert petitions by salience band`), `federal` petitions resolve `52.5%` plenary `granted`, `20.8%` `gvr` (`73.3%` combined grant family), `23.5%` `denied`, and `3.2%` `dismissed` (`n = 221`). Across all paid/IFP modern cert petitions from `ca3`, the unconditioned rate is `1.5%` `granted` and `1.0%` `gvr` (`n = 1,906`), which is dominated by private petitions and uninformative for a Solicitor General petition.

---

## 3. Decisive Forward-Mode Signal: Companion Petitions and Lead Grant in No. 26-104

Because this cell runs in **`forward` mode** (`mode: "forward"`), corpus and public-docket inspection of companion petitions listed in footnote 1 and page 9 of the Third Circuit's opinion fundamentally reshapes both the grant probability and the disposition route:

- On **October 1, 2026**, the Supreme Court **granted certiorari in `Rhoney v. Barbosa da Cunha`, No. 26-104** (2d Cir., 175 F.4th 61), on the exact statutory question presented here: *"Whether 8 U.S.C. 1225(b)(2)(A) mandates the detention pending removal proceedings of aliens who, like respondent, are present in the United States without having been admitted."* Respondent's merits brief in No. 26-104 is extended to January 13, 2027, placing argument in February or March 2027 and a merits decision in late spring or June 2027.
- At the same September 28, 2026 Long Conference, the Court **held** `Putra v. Lopez-Campos`, No. 25-1415 (6th Cir., 175 F.4th 713 — which, **just like `Buele Morocho`**, ruled against the Government on *both* § 1225(b)(2)(A) and Fifth Amendment procedural due process) and `Buenrostro-Mendez v. Blanche`, No. 26-43 (5th Cir., 166 F.4th 494, which ruled for the Government).
- Since October 1, 2026, the Solicitor General has filed a uniform series of follow-on **hold petitions** from adverse circuit rulings — including `Quinones v. Rodriguez Vazquez` (No. 26-568, 9th Cir.), `Padula v. Cirrus Rojas` (No. 26-572, 7th Cir.), and `Mullin v. Guerrero Orellana` (No. 26-630, 1st Cir.) — asking the Court to hold each petition pending *Barbosa da Cunha* and dispose of it accordingly. Where respondents waived a response in Nos. 26-572 and 26-630, the Court called for a response (routine pre-GVR practice) before holding them.

Consequently, **No. 26-700 is not an independent plenary grant candidate whose odds sit at the 73.1% standalone SG base rate**. Instead, it is a protective SG **hold petition** whose terminal disposition hinges on (a) who wins *Barbosa da Cunha* (No. 26-104) on the merits, and (b) how the Court treats the Third Circuit's alternative Fifth Amendment procedural due process holding at the post-*Barbosa da Cunha* mop-up conference.

---

## 4. Explicit Probability Decomposition

1. **Pre-mop-up outcomes (`3.0%`):**
   - *Plenary grant before mop-up (`0.5%`):* Near zero; *Barbosa da Cunha* is already briefed for early-2027 argument, and the Court already declined to grant `Putra v. Lopez-Campos` (No. 25-1415) as a due-process companion at the Long Conference.
   - *Pre-mop-up denial (`2.5%`):* Very low given that `Putra v. Lopez-Campos` (which shares an alternative Fifth Amendment procedural due process holding) was held rather than denied, leaving only small risk of a case-specific mootness or vehicle defect surfaced in the brief in opposition.

2. **Held pending *Rhoney v. Barbosa da Cunha*, No. 26-104 (`97.0%`):**
   - **Merits odds in *Barbosa da Cunha* (`P(Government prevails) = 0.64`, `P(Respondent prevails) = 0.36`):**
     - *Why the Government is favored (~64%):* Across the past decade, the Federal Government has prevailed in every major Supreme Court immigration-detention case (*Jennings v. Rodriguez*, *Nielsen v. Preap*, *DHS v. Thuraissigiam*, *Johnson v. Guzman Chavez* [6-3], *Johnson v. Arteaga-Martinez* [8-1], and *Garland v. Aleman Gonzalez* [6-3]), and in June 2026 this exact 6-3 majority (*Mullin v. Al Otro Lado*, 146 S. Ct. 2079) enforced a strict textualist reading of § 1225(a)(1) for the Government. Moreover, four Justices (Thomas, Alito, Gorsuch, Barrett) previously emphasized § 1225(b)(2)(A)'s mandatory "shall be detained" text in dissent in *Biden v. Texas*, 597 U.S. 785 (2022).
     - *Why the Government is well below an 80%+ lock (~36% respondent affirmance chance):* Nine circuits (1st, 2d, 3d, 4th, 6th, 7th, 9th, 10th, 11th) — including prominent conservative textualist judges such as Judge Bianco in *Barbosa da Cunha* — rejected the Government's reading, pointing to (i) anti-surplusage between "applicant for admission" and the active participle "seeking admission" in § 1225(b)(2)(A), (ii) stark statutory surplusage created for the 2025 Laken Riley Act's amendment to § 1226(c)(1)(E) (which specifically mandated detention for unadmitted EWI noncitizens charged with theft offenses), and (iii) nearly 30 years of unbroken post-IIRIRA Executive practice and bed-capacity transition structure. Losing just two of Roberts, Gorsuch, Kavanaugh, and Barrett produces an affirmance, and the 9-2 circuit split forced a cert grant regardless of merits lean.
   - **If Respondent wins *Barbosa da Cunha* (`0.97 * 0.36 = 0.349`):**
     - The Third Circuit's statutory holding under § 1226(a) is vindicated, so the SG's petition in No. 26-700 is **denied** at mop-up ~`98%` of the time (`0.342`), with only a ~`2%` sliver (`0.007`) for a GVR under a middle-ground statutory test.
   - **If the Government wins *Barbosa da Cunha* (`0.97 * 0.64 = 0.621`):**
     - *Immediate mop-up GVR (`81%` of `0.621` = `0.503`):* Under *Lawrence v. Chater*, 516 U.S. 163 (1996), even though the Third Circuit articulated an alternative Fifth Amendment procedural due process holding, that *Mathews v. Eldridge* balancing and the § 1226(a) bond-hearing remedy rested on the premise that Congress had *not* mandated categorical detention under § 1225(b)(2)(A). Just as *Jennings v. Rodriguez* reversed on § 1225(b) statutory grounds and remanded for fresh consideration of constitutional due process, and as confirmed by the Court's decision to **hold** `Putra v. Lopez-Campos` (No. 25-1415), the standard mop-up disposition is a **GVR**.
     - *Second-stage hold for a plenary Due Process vehicle (e.g., No. 25-1415), followed by GVR (`6.1%` of `0.621` = `0.038`) or denial (`2.9%` of `0.621` = `0.018`).*
     - *Mop-up cert denial leaving the alternative Due Process holding to percolate (`7.0%` of `0.621` = `0.043`).*
     - *Mop-up plenary grant in No. 26-700 itself on Due Process (`3.0%` of `0.621` = `0.019`).*

Summing across all paths:
- `P(gvr)` = `0.007 + 0.503 + 0.038 = 0.548` (plus ~`0.002` summary reversal/vacatur = `0.550`)
- `P(plenary granted)` = `0.005 + 0.019 = 0.024`
- **`P(any grant)` (`probability` / `disposition`)** = `0.574` → **`0.57`** (`predicted_disposition = "gvr"`)
- **`P(denied)`** = `0.025 + 0.342 + 0.018 + 0.043 = 0.428` → **`0.43`**

---

## 5. Auxiliary Claims, `order-writers`, and Uncertainties

- **`summary-disposition-route` (`0.96`):** Conditional on any grant (`0.550 / 0.574 = 0.958`), ~`96%` of grant outcomes are a cert-order summary disposition (overwhelmingly a mop-up GVR) rather than setting No. 26-700 for plenary briefing and argument.
- **`relist-increment` (`0.98`):** Frozen `context.distribution_count` is `0` at `arrival`, and `relist-increment` resolves to `1` iff `Outcome.signals.distribution_count > 0` (at least one conference distribution). Only a pre-distribution Rule 46 voluntary dismissal (~`2%`, smaller than the `3.2%` full-lifecycle `federal` dismissal rate in `statpack.md` because two separate petitioners' cases were consolidated below) prevents initial conference distribution. Moreover, corpus inspection of OT2025 June mop-up GVRs and denials (`2026-06-29` / `2026-06-30`) shows that 100% of held cert petitions resolved at mop-up accumulated `distribution_count >= 2` (`dist = 2` to `5`) because the Clerk re-distributes held petitions after the lead opinion issues (~`88%` chance of `>= 2` distributions).
- **`cvsg-increment` (`0.002`):** The Solicitor General is petitioner's counsel; a CVSG is functionally impossible aside from clerical anomaly.
- **`dissent-from-denial` (`0.06`) and `order-writers`:** Roughly `80%` of denial scenarios are routine post-affirmance mop-up denials after *Barbosa da Cunha* (where any dissenting Justices will have just published a full merits dissent in *Barbosa da Cunha*, making separate mop-up writings very rare, ~`2.5%`). Most of the conditional dissent-from-denial mass comes from the ~`10%` of denials where *Barbosa da Cunha* reverses on the statute yet the Court denies cert on the Third Circuit's alternative due process ground (~`32%` chance of a noted dissent or short opinion by Alito or Thomas). Unconditional `order-writers` probabilities stay under `1%` per Justice (`Alito: 0.009`, `Thomas: 0.008`, `Sotomayor: 0.008`, `Jackson: 0.007`, `Gorsuch: 0.004`, `Kavanaugh: 0.003`, `Kagan: 0.002`, `Barrett: 0.002`, `Roberts: 0.001`), accounting for both written dissents from denial and the small chance that Sotomayor or Jackson writes briefly if the Court GVRs over an independent constitutional ground.

**Main uncertainties / where to discount this forecast:**
1. Because `paper_only_filings: true` blocks electronic access to the petition in No. 26-700 (and OSG had not yet posted the brief on `justice.gov` as of December 3, 2026), I infer from companion OSG petitions (Nos. 26-568, 26-572, 26-630) that the SG requests a hold pending *Barbosa da Cunha* rather than immediate plenary review on Fifth Amendment due process.
2. `decision-below.txt` is truncated near the end of Judge Mascott's dissent (`truncated: true`), though the entirety of the panel majority's statutory and constitutional holdings (pages 1–42) and the first 34 pages of the dissent are intact.
3. Both *Barbosa da Cunha*'s merits outcome (whether two conservative textualists join the three Democratic appointees on Laken Riley Act surplusage and "seeking admission") and whether the Court GVRs vs. denies held dual-ground due process cases if the Government wins *Barbosa da Cunha* carry genuine ~10–15 percentage-point model uncertainty.
