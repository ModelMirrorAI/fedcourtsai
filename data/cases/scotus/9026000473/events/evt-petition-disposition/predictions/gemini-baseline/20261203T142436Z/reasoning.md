# Predictor Rationale (`scotus/9026000473` — `evt-petition-disposition`)

## Summary of Forecast
- **`probability` (`disposition`, P(any grant)):** `0.43` (`granted = 0`, `predicted_disposition = "denied"`)
  - Decomposition over terminal dispositions: **Denied 55%**, **GVR 33%**, **Plenary Grant / Summary Reversal 10%** (`~9.8%` plenary `granted`, `~0.2%` `summary-reversal`), **Dismissed 2%**.
- **Declared `cert-v3` claims:**
  - `disposition`: `0.43`
  - `relist-increment`: `0.88`
  - `cvsg-increment`: `0.002`
  - `summary-disposition-route`: `0.77` (conditional on any grant)
  - `dissent-from-denial`: `0.14` (conditional on denial)
- **`big_case_score`:** `0.72`

---

## 1. Base-Rate Anchoring and Conditioning State

From `record/context.json` and `record/snapshots/2026-12-03.json`, this is a `forward`-mode `cert` prediction at `moment: distribution` (`snapshot_date: 2026-12-03`, `term: 2026`) on paid docket No. 26-473:
- **Frozen `cert_anchor` (`sal-v10`, `baseline` band, 10-Term lookback OT2017–OT2025):** `rate = 0.051784` (**5.18%**).
  - *Salience-version check:* `metrics/statpack.md` renders its band table under heading `Segment base rate by salience band (sal-v9)`, whereas `context.json` assigns `salience_version: "sal-v10"`. Per the prompt contract, I read the frozen `cert_anchor.rate` (`5.18%`) and also verify the private-petitioner caption-class floor (`baseline`'s bracketed `reached` column pooled strictly prior to OT2026 across OT2017–OT2025: 656 grants / 12,668 resolved = **5.18%**, identical across versions because the private class floor partitions the paid scored segment). I noted the `sal-v9` vs. `sal-v10` markdown heading mismatch in `flags.json` (`data-quality`, `info`).
- **Frozen `cert_amicus_line` (`amicus-line-v2`):** The snapshot records **4 cert-stage amicus briefs** supporting petitioner (American Health Care Association & National Center for Assisted Living; New Civil Liberties Alliance; Manhattan Institute; Cato Institute). `cert_amicus_line` places the cell in `arm: "some"` (`arm_resolved = 2,318`, `basis: "arm"`) at **`rate = 0.163072` (16.31%)**. In `metrics/statpack.md`'s marginal cut (`Cert petitions by amicus-brief count (paid scored segment)`), the `2+` bucket (`n = 1,459` resolved) resolves `granted 18.2%, gvr 4.5%` = **22.7% grant-family** (`denied 76.1%, dismissed 1.2%`), though that terminal cut mixes in petitions that drew amici only after relists or a CVSG.
- **Originating court and docket posture:** Fourth Circuit (`ca4` marginal base rate in statpack: `n = 3,287` resolved, `denied 94.9%, dismissed 2.3%, gvr 1.5%, granted 1.3%`). The docket shows `distribution_count = 1` (distributed Nov. 24, 2026 for the Dec. 11, 2026 Conference) and `cvsg_date = null`. Because the December 11 Conference has not yet occurred, the statpack's terminal `relist_bucket = 0` row (`1.8%` grant-family, `n = 10,328`) is a terminal-conditioning trap rather than a prior.

---

## 2. Case-Specific Evidence Driving the Upward Shift from 16.3% to 43.0%

Moving from the `cert_amicus_line` reference (**16.3%**) to **`0.43`** is driven by an unusual combination in the provisioned filings—specifically the **Solicitor General's Brief in Opposition** (`brief-in-opposition.txt`, filed Nov. 9, 2026, a full month ahead of its extended Dec. 9 deadline and the day before oral argument in *Sun Valley Orchards*) and the **published Fourth Circuit opinion** (`decision-below.txt`, 177 F.4th 556):

1. **Explicit SG confession of error on the Fourth Circuit's rationale:** Below, Judge Heytens's published panel opinion rejected Sligo Creek's Seventh Amendment challenge to a $1,449,975 CMS civil monetary penalty by following the Third Circuit's *Axalta Coating Systems LLC v. FAA*, 144 F.4th 467 (3d Cir. 2025), holding squarely that *Atlas Roofing Co. v. OSHRC*, 430 U.S. 442 (1977), *"binds us"* because Medicare's nursing-home infection-control regime created *"a new cause of action, and remedies therefor, unknown to the common law"* (Pet. App. 8a–12a). In Part B of the BIO (pp. 5, 9–10), Solicitor General Sauer **expressly repudiates that reasoning** (*"The court of appeals' reasoning was wrong"*; *"much of its reasoning—which relied on an expansive theory of public rights set out in Atlas Roofing ... is unsound"*), defending the judgment solely on an alternative ground: that Medicare participation is a voluntary Spending Clause privilege/public benefit whose conditions an executive agency may enforce through civil penalties.
2. **Explicit SG request to HOLD for *Department of Labor v. Sun Valley Orchards, LLC*, No. 25-966:** In Part D of the BIO (pp. 11–13), the Solicitor General affirmatively asks the Court to **hold** this petition pending *Sun Valley Orchards* (argued Nov. 10, 2026), stating that if *Sun Valley* rejects the government's privilege theory, *"it would be appropriate to grant the petition here, vacate the judgment, and remand the case to the court of appeals for further consideration"* (a **GVR**), whereas if *Sun Valley* accepts the privilege theory or resolves *Sun Valley* without reaching it, the Court should deny certiorari. Petitioner's own Petition (Part IV, Pet. 33–34) likewise requested a *Sun Valley* hold at a minimum, before pivoting in its Reply Brief (pp. 11–13) to urge an outright plenary grant in light of the November 10 *Sun Valley* oral argument.

---

## 3. Scenario Tree Conditioning on Conference Action and *Sun Valley Orchards*

To avoid both under-reacting to the SG's hold/GVR concession and over-predicting a grant, I read the November 10, 2026 oral argument transcript in *Sun Valley Orchards* (CourtListener audio ID `107542`) alongside *FCC v. AT&T*, No. 25-406 (decided June 4, 2026, which resolved only the statutory § 504(a) de novo collection-trial issue without reaching public rights) and the dockets in *Axalta* (no cert petition filed) and *Texas Tobacco Barn v. HHS*, 180 F.4th 229 (5th Cir. June 30, 2026; no SCOTUS petition docketed).

### Step A: Action Before *Sun Valley Orchards* Is Decided (Dec. 11, 2026 Conference & Winter Relists)
- **Immediate denial without holding (`10.0%`):** Even when the SG requests a hold for an argued case, if a clear majority at the Nov. 13 *Sun Valley* Conference already voted to reverse on immigration grounds and sees no circuit split on Medicare penalties, the Court occasionally clears the petition immediately.
- **Pre-disposition Rule 46 dismissal (`1.0%`).**
- **Immediate plenary grant (`4.0%`):** Represented by Pacific Legal Foundation with four prominent amici (AHCA/NCAL, Cato, NCLA, Manhattan Institute), petitioner forcefully argues from the *Sun Valley* transcript that *Sun Valley* is turning on immigration, leaving domestic regulatory schemes and *Atlas Roofing* untouched. However, the absence of any circuit split on Medicare/Spending Clause penalties (the Fifth Circuit in *Texas Tobacco Barn*, 180 F.4th at 236, noted "public benefits" as a public-rights category) and the SG's refusal to defend *Atlas Roofing* make an immediate pre-*Sun Valley* grant modest (~4%).
- **Held pending *Sun Valley Orchards* (`85.0%`):** When the Solicitor General as respondent asks to hold a paid cert petition for an argued merits case in the same Term, holding is overwhelmingly the Court's institutional default.

### Step B: Post-*Sun Valley* Disposition Conditional on a Hold (`85.0%` total mass)
The November 10, 2026 *Sun Valley* transcript substantially tempers Sun Valley Orchards' chance of prevailing outright: Chief Justice Roberts, Justice Kavanaugh, Justice Barrett, and Justice Kagan pressed Sun Valley's counsel hard on why H-2A conditions do not fall within the historical immigration power recognized in *Oceanic Steam*. At the same time, Justice Barrett and others pushed back sharply against the government's "mix-and-match" effort to fuse immigration with a sweeping general "conditions on privileges" exception (which Sun Valley's counsel noted the government had extended in briefing even to conditions on using the mail), emphasizing that historical public-rights categories are discrete "islands." That yields three *Sun Valley* merits branches:

1. **Branch H1 — Sun Valley Orchards wins (Third Circuit affirmed; `22%` of *Sun Valley* outcomes = `18.70%` total mass):**
   - With the SG already pre-committed to a GVR on this branch (BIO 12), grant-family probability is ~89%: **GVR `15.71%`**, **Plenary Grant `0.94%`**, **Denied `1.87%`**, **Dismissed `0.19%`**.
2. **Branch H2 — DOL wins *Sun Valley* on an immigration-anchored ground while treating public-rights exceptions as discrete historical "islands" and repudiating *Atlas Roofing* novelty (`55%` of *Sun Valley* outcomes = `46.75%` total mass):**
   - Here two strong institutional instincts collide:
     - *Toward Denial (`56%` of H2 = `26.18%`):* The SG explicitly urges denial if *Sun Valley* resolves H-2A without reaching the privilege theory (BIO 12), invoking *Black v. Cutter Laboratories* ("this Court reviews judgments, not statements in opinions"), the Fourth Circuit's passing reference to voluntary Medicare participation (Pet. App. 9a–10a), and the lack of a circuit split on Spending Clause / Medicare CMPs.
     - *Toward GVR (`33%` of H2 = `15.43%`):* Under *Lawrence v. Chater*, 516 U.S. 163, 166–68 (1996), when an intervening merits decision clarifies that step-two public rights require historical-island analysis rather than *Atlas Roofing*'s "novel statutory scheme" test—and the SG has confessed error as to the Fourth Circuit's *Atlas Roofing* rationale—five Justices frequently GVR so the court of appeals can adjudicate the SG's historical Spending Clause privilege defense in the first instance without leaving an endorsed *Atlas Roofing* precedent on the books.
     - *Toward Post-Hold Plenary Grant (`10%` of H2 = `4.68%`):* Once *Sun Valley* visibly sidesteps domestic regulatory/benefit programs, four Justices (e.g., Thomas, Gorsuch, Alito, plus one of Kavanaugh/Barrett/Roberts) may vote to set *Sligo Creek* for OT2027 argument.
     - *Dismissed (`1%` of H2 = `0.47%`).*
3. **Branch H3 — DOL wins *Sun Valley* on a broad rationale endorsing administrative penalties enforcing conditions on government-conferred privileges (`23%` of *Sun Valley* outcomes = `19.55%` total mass):**
   - Validates the SG's defense of the judgment below: **Denied `17.20%`**, **GVR `1.76%`**, **Plenary Grant `0.39%`**, **Dismissed `0.20%`**.

### Totals Across All Branches
- **Denied:** `10.00% + 1.87% + 26.18% + 17.20% = 55.25%` (~`55%`)
- **GVR:** `0.00% + 15.71% + 15.43% + 1.76% = 32.90%` (~`33%`)
- **Plenary Grant (+ tiny summary-reversal sliver):** `4.00% + 0.94% + 4.68% + 0.39% = 10.01%` (~`10%`)
- **Dismissed:** `1.00% + 0.19% + 0.47% + 0.20% = 1.86%` (~`2%`)
- **`P(any grant)` = `0.43`** (`0.329 + 0.100 ≈ 0.43`), making `granted = 0` and `predicted_disposition = "denied"` coherent both binarily (`57%` non-grant vs. `43%` grant-family) and modally (`55%` denied vs. `33%` GVR vs. `10%` plenary grant).

---

## 4. Rationale for Secondary Claims and Order-Writers

- **`relist-increment` (`0.88`):** From `distribution_count = 1`, both holding pending *Sun Valley* (`85%`, which triggers a post-*Sun Valley* Conference redistribution once *Sun Valley* comes down—confirmed on corpus held-and-GVR'd priors such as No. 25-1421, `distribution_count = 2`) and relisting in December without holding (~`3%–4%`) produce at least one additional `DISTRIBUTED for Conference` entry. Only an immediate Dec. 11 first-conference disposition (~`10%`) or pre-redistribution dismissal (~`2%`) leaves `distribution_count` at `1`.
- **`cvsg-increment` (`0.002`):** HHS and Secretary Kennedy are the respondents represented by the Solicitor General, who has already filed the BIO; a CVSG is practically impossible outside a remote clerical/supplemental edge case.
- **`summary-disposition-route` (`0.77`):** Conditional on any grant (`0.43`), `0.331` (`32.9%` GVR + `0.2%` summary reversal) resolves in the cert order itself versus `0.099` set for plenary argument (`0.331 / 0.430 = 0.770`).
- **`dissent-from-denial` (`0.14`) and `order-writers`:** If the Court denies certiorari (`55%`), leaving in place a published Fourth Circuit opinion declaring *Atlas Roofing* binding despite *Jarkesy* and the SG's confession of error on the reasoning, Justice Gorsuch (`0.042` unconditional) and Justice Thomas (`0.032` unconditional)—who authored and joined the anti-*Atlas Roofing* concurrence in *Jarkesy*—have a substantial (`~14%` conditional on denial) chance of authoring a dissent from or statement respecting the denial, with smaller probabilities for Justice Alito (`0.010`), Justice Kavanaugh (`0.005`), Justices Sotomayor and Jackson (`0.004` each, primarily on a contested GVR), Justice Barrett (`0.002`), and Chief Justice Roberts and Justice Kagan (`0.001` each).

---

## 5. Key Uncertainties and Where to Discount This Forecast

1. **Post-hold GVR appetite in Branch H2:** My single largest judgment call is assigning a `33%` conditional GVR rate (versus `56%` denial) if *Sun Valley* reverses on immigration alone. If the Court treats the Fourth Circuit's passing reference to voluntary Medicare participation (Pet. App. 9a–10a) as sufficient to sustain the judgment without remand, `P(any grant)` would sit closer to `0.28–0.32`; conversely, if five Justices treat any published *Atlas Roofing* holding confessed as erroneous by the SG as automatic *Lawrence v. Chater* GVR fodder regardless of *Sun Valley*'s outcome, `P(any grant)` could exceed `0.55`.
2. **Oral argument inference on *Sun Valley*:** Speech-to-text oral argument transcripts are noisy indicators of final conference coalitions, and opinion drafting between November 2026 and spring 2027 could broaden or narrow *Sun Valley*'s public-rights holding.
