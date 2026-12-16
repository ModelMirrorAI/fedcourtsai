# Rationale for Merits Forecast (`scotus/9026000109`, `evt-order-judgment`)

## Summary of Forecast Numbers

- **Stage / Moment / Mode:** `merits` / `grant` (`opened_at: 2026-12-16`) / `forward` (`cutoff: 2026-12-17`)
- **Top-level `probability` (`judgment-disturbed`):** **0.80** (`granted: 1`, `predicted_disposition: "other"`)
- **Implicit judgment-class breakdown:** `reversed` **0.46** (plurality call in `judgment`), `vacated` **0.33**, `affirmed-in-part-reversed-in-part` **0.01** (total disturbed = **0.80**); `affirmed` **0.17**, `dismissed-as-improvidently-granted` **0.03**, `affirmed-by-an-equally-divided-court` **0.00** (total undisturbed = **0.20**)
- **Predicted `votes` lineup:** **6–3** (`Roberts`, `Thomas`, `Alito`, `Gorsuch`, `Kavanaugh`, `Barrett` = `majority`; `Sotomayor`, `Kagan`, `Jackson` = `dissent`)
- **`big_case_score`:** **0.58**

---

## 1. Evidence Consulted at `moment: grant`

Per `record/documents/documents.json` and `record/snapshots/2026-12-16.json`, this cell runs on the day certiorari was granted (December 16, 2026), consolidating J.R. Simplot Company's petition in No. 26-109 with the federal government's companion petition in *Department of the Interior v. Shoshone-Bannock Tribes of the Fort Hall Reservation*, No. 26-96 (`record/related/26-96.json`, `relation: "Vide"`), for one hour of oral argument.

No post-grant merits briefs or oral-argument transcripts exist yet. My forecast rests on:
1. All provisioned cert-stage filings in `record/documents/`: `questions-presented.txt`, `petition.txt` (Simplot's petition), `brief-in-opposition.txt` (the Shoshone-Bannock Tribes' joint opposition across Nos. 26-96 and 26-109), `cert-reply.txt` (Simplot's reply), `appendix.txt` (the Ninth Circuit panel majority opinion by Judge Friedland, Judge Bumatay's panel dissent, and the District of Idaho's summary-judgment order), and `lower-court-docket.txt`.
2. Notice on two minor record limitations: (a) the Solicitor General's separate petition PDF in companion No. 26-96 is not staged under No. 26-109's `record/documents/` (only `26-96.json` is staged under `record/related/`), though its arguments are summarized across the joint BIO and Simplot's filings; and (b) `appendix.txt` truncated the April 21, 2026 Ninth Circuit order denying rehearing en banc (165 F.4th 1013) under the pipeline's documented 150,000-character cap (App. 112a). Because this is a `forward` cell, I retrieved and read the omitted April 21, 2026 en banc rehearing opinions (Judge Collins's dissent, Judge Tung's dissent joined by five judges, Judge Tung's separate statement, and Judges Friedland and Kennelly's statement) on CourtListener, along with key Supreme Court precedents and current legislative status on the FY2027 NDAA.

---

## 2. Base-Rate Anchor (`metrics/statpack.md` & `metrics/statpack.json`)

Per the `Stage: merits` contract, I ignore `context.json`'s cert-stage salience `band` (`"elevated"`) and spent cert signals (`distribution_count = 2`, `cert_amicus_briefs = 5`), and anchor directly on **"The merits docket (granted cases)"** in `metrics/statpack.md` (which publishes `excluded (not in granted)` counts and is therefore quotable).

Pooling strictly prior grant Terms inside the ten-Term lookback window (`2016 <= T < 2026`; the pack holds nine strictly prior grant Terms, OT2017–OT2025, with no OT2016 rows):
- **Granted (merits proceeding opened):** 603 (`excluded (not in granted)`: 22 cert-order dispositions)
- **Parsed judgments:** 560 (**92.9%** overall coverage; OT2025 is 26 of 53 parsed = **49.1%** due to recent-Term pendency censorship, whereas OT2017–OT2024 are 534 of 550 = **97.1%**)
- **Disturbed judgments:** **395 of 560 = 70.54%** (`0.7054`), comprising **252 reversed (45.00%)**, **131 vacated (23.39%)**, and **12 affirmed-in-part (2.14%)**
- **Undisturbed judgments:** **165 of 560 = 29.46%**, comprising **149 affirmed (26.61%)**, **12 DIGs (2.14%)**, and **4 equally divided affirmances (0.71%)**

---

## 3. Adjustments From the 70.54% Anchor to `P(disturbed) = 0.80`

### Upward Adjustments (+14.0 percentage points)

1. **Splitless consolidated grant of a Solicitor General petition over an eight-judge Ninth Circuit dissent (+6.5 pp):**
   Respondents' BIO (pp. 17–21) established—and Simplot's reply (p. 2) did not dispute—that **no circuit split** exists. Moreover, the posture is interlocutory under 28 U.S.C. § 1292(b). Yet the Court granted *both* the Solicitor General's petition (No. 26-96) and Simplot's petition (No. 26-109) after a single relist. Historically, when the Court grants a splitless Solicitor General petition challenging a divided Ninth Circuit ruling that invalidated federal agency statutory authority—here over eight dissenting Ninth Circuit judges (Judge Bumatay on the panel; Judges Collins and Tung, joined by Judges Callahan, Bennett, R. Nelson, Bumatay, and VanDyke, from en banc denial)—certiorari reflects strong error-correction / program-defense motivation rather than neutral conflict resolution.

2. **Textual and structural force of FLPMA §§ 1702(e), 1716(a), and 703(a) (+6.0 pp):**
   - **Express `"without regard"` sweep and closed exception list:** 43 U.S.C. § 1702(e) defines `"public lands"` eligible for exchange under § 1716(a) as `"any land and interest in land owned by the United States ... and administered by the Secretary of the Interior through the Bureau of Land Management, without regard to how the United States acquired ownership,"` subject to only two enumerated exceptions: `(1)` Outer Continental Shelf lands and `(2)` `"lands held for the benefit of Indians, Aleuts, and Eskimos."` The Ninth Circuit majority agreed (App. 15a) that the ceded parcels are BLM-administered public lands outside exception `(2)`. Under *Andrus v. Glover Construction Co.*, 446 U.S. 608, 616–17 (1980), *Lac du Flambeau Band of Lake Superior Chippewa Indians v. Coughlin*, 599 U.S. 382 (2023), and *Exxon Mobil Corp. v. Corporación CIMEX, S.A. (Cuba)*, 146 S. Ct. 1909 (2026), a comprehensive statutory definition with explicit exceptions governs without requiring "magic words" referencing earlier parcel-specific statutes.
   - **FLPMA § 703(a)'s repeal of the 1926 Fort Hall exchange act:** As Judge Collins highlighted in his en banc dissent, Congress in 1926 specifically authorized exchanges of ceded Fort Hall lands (44 Stat. 566), and FLPMA § 703(a) (90 Stat. 2790) **expressly repealed that 1926 Fort Hall exchange statute** while enacting uniform nationwide BLM exchange authority in FLPMA § 206 (43 U.S.C. § 1716). Under the Ninth Circuit majority's reading, FLPMA perversely eliminated rather than consolidated Fort Hall exchange authority—and after FLPMA also repealed the homestead, townsite, and timber-and-stone laws listed in Section 5 of the 1900 Act, left millions of acres across at least 16 similar tribal-cession laws and the Reclamation Act of 1902 frozen against public-interest exchanges.
   - **Bilateral 1898 Agreement vs. unilateral 1900 Section 5 directive:** In Section 1 of the 1900 Act (31 Stat. 672–674), Congress ratified verbatim the bilateral 1898 Agreement, in which the Tribes ceded all title for $600,000 (Arts. I–II) and retained timber/grazing/hunting rights only `"[s]o long as any of the [ceded lands] remain part of the public domain"` (Art. IV)—expressly accepting that public-land disposal terminates those rights. Section 5's `"only"` clause (31 Stat. 676) was added unilaterally by Congress outside the bilateral 1898 Agreement as an administrative disposal directive, weakening Respondents' reliance on *Mille Lacs* treaty-abrogation canons.

3. **Asymmetric resolution of pending NDAA ratification (+1.5 pp):**
   Respondents' BIO (p. 33) flagged S. 4784 § 1091(b) (FY2027 NDAA), which would legislatively ratify the Blackrock Land Exchange. Web verification through December 16, 2026 confirms that both House (H.R. 11244, p. 3704) and Senate leadership inserted the Simplot land-exchange provision into December 8, 2026 FY2027 NDAA texts, though the House floor rule failed 197–224 on December 10 and the bill remained stalled entering the week of December 14. If Congress enacts that ratification before a merits opinion issues in spring/June 2027, the Court will not DIG the case (which would leave the Ninth Circuit's judgment invalidating the Exchange standing), but will **vacate** and remand under *Munsingwear* or in light of the new statute (*United States v. Microsoft Corp.*, 584 U.S. 236 (2018))—an outcome that counts as **disturbed**.

### Downward Adjustments (–4.5 percentage points)

1. **Respondents' textualist counter-argument in FLPMA § 701(f) and §§ 702–703 (–3.5 pp):**
   Respondents (represented by Neal Katyal) possess a serious textualist hook of their own, not merely an equitable or purposive appeal: Section 5 of the 1900 Act expressly uses the word `"only"`; FLPMA § 701(f) (90 Stat. 2786) explicitly commands that `"Nothing in this Act shall be deemed to repeal any existing law by implication"`; and FLPMA §§ 702–703 meticulously repealed hundreds of specific land-disposal acts—including more than a dozen reservation-specific ceded-land disposal laws—while leaving the 1900 Fort Hall Act untouched. Paired with *Morton v. Mancari*, 417 U.S. 535, 550–51 (1974) (*generalia specialibus non derogant*), and the functional link between Section 5's disposal limits and the longevity of the Tribes' ratified Article IV usufructuary rights, that reasoning carried Judge Friedland and Judge Kennelly below, survived an en banc poll, and has real traction with Justices Sotomayor, Kagan, Jackson, Gorsuch, and potentially one additional textualist Justice if merits briefing exposes flaws in the government's harmonization theory (~17% affirmance probability).
2. **Interlocutory § 1292(b) / DIG tail risk (–1.0 pp):**
   Because the District Court also invalidated the Exchange on independent FLPMA and NEPA grounds not yet reviewed by the Ninth Circuit, a ~3% DIG risk exists (slightly above the 2.14% baseline) if merits briefing reveals a vehicle or remedial complication that does not warrant vacatur.

Net result: `0.7054 + 0.140 - 0.045 ≈ 0.80` (`P(disturbed) = 0.80`).

---

## 4. Why `judgment = "reversed"` Over `"vacated"` (0.46 vs. 0.33)

Choosing between `reversed` and `vacated` is the closest sub-call in this cell:
- In the OT2017–OT2025 merits pool, `reversed` outnumbers `vacated` nearly 2-to-1 (252 of 395 disturbed = **63.8%** vs. 131 of 395 = **33.2%**). On a certified § 1292(b) controlling question of statutory authority where the Court flatly rejects the Ninth Circuit's sole legal holding, the Court most frequently writes `"We reverse the judgment of the Court of Appeals and remand for further proceedings"` (as in *Exxon Mobil*, 146 S. Ct. at 1925).
- However, `vacated` (**0.33**, or **41%** of disturbed probability) is substantially elevated above its 23.4% unconditional baseline for two reasons: (1) the Ninth Circuit **affirmed** the District Court's summary-judgment order on the 1900 Act while explicitly declining to reach the District Court's alternative FLPMA appraisal/cultural-resources and NEPA holdings (App. 31a), a posture in which the Court often *vacates* rather than reverses so the circuit court can address alternative grounds for affirmance on remand (*Ames v. Ohio Department of Youth Services*, 605 U.S. 303, 312 (2025)); and (2) any intervening congressional ratification via the NDAA would produce vacatur rather than reversal. Even so, `reversed` remains the single modal judgment label (`0.46 > 0.33`).

---

## 5. Per-Justice Votes, Coalition Priors, and Authorship Distributions

From **"Per-Justice merits votes (complete lineups)"** in `metrics/statpack.md` and `justice_votes` in `metrics/statpack.json`, pooling strictly prior Terms (`T < 2026`) both across all nine prior pack Terms (OT2017–OT2025) and across the current nine-Justice natural court (OT2022–OT2025, `n = 216` complete-lineup decisions):

- **OT2022–OT2025 natural-court baseline:**
  - **Roberts:** `with_judgment` 206/216 (95.4%), `disturb` 141/208 (67.8%)
  - **Kavanaugh:** `with_judgment` 202/216 (93.5%), `disturb` 140/207 (67.6%); Roberts–Kavanaugh agreement 201/214 (93.9%)
  - **Barrett:** `with_judgment` 196/216 (90.7%), `disturb` 133/207 (64.3%); Barrett–Kavanaugh 192/212 (90.6%), Barrett–Roberts 190/213 (89.2%)
  - **Gorsuch:** `with_judgment` 172/214 (80.4%), `disturb` 135/205 (65.9%)
  - **Thomas:** `with_judgment` 173/216 (80.1%), `disturb` 124/209 (59.3%); Alito–Thomas 193/211 (91.5%)
  - **Alito:** `with_judgment` 170/213 (79.8%), `disturb` 123/204 (60.3%)
  - **Kagan:** `with_judgment` 166/216 (76.9%), `disturb` 128/206 (62.1%); Kagan–Sotomayor 199/212 (93.9%)
  - **Sotomayor:** `with_judgment` 164/216 (75.9%), `disturb` 127/205 (62.0%); Jackson–Sotomayor 196/210 (93.3%)
  - **Jackson:** `with_judgment` 158/216 (73.1%), `disturb` 127/204 (62.3%); Jackson–Kagan 187/211 (88.6%)
  - *(Note per statpack caption: complete-lineup signed decisions exclude per curiams, summary reversals, DIGs, equally divided Courts, and mixed judgments, so these disturb counts are not directly comparable to the merits table's 70.54% disturbed rate.)*

- **Coalition call (`6–3`):**
  - **Roberts, Thomas, Alito, Kavanaugh, and Barrett** form a highly cohesive five-Justice core for disturbance here: they voted together in *Oklahoma v. Castro-Huerta* (2022), *Arizona v. Navajo Nation* (2023), and *Exxon Mobil Corp. v. Corporación CIMEX* (2026) (6–3, Kavanaugh writing).
  - **Gorsuch** is the key swing vote on the lineup size (6–3 vs. 5–4). He frequently parts company with the conservative bloc in Indian-canon cases (*Navajo Nation* dissent; *Castro-Huerta* dissent; *Lac du Flambeau* solo dissent; *Becerra v. San Carlos Apache Tribe* majority). However, because Section 5 of the 1900 Act was unilateral post-ratification statutory text outside the bilateral 1898 Cession Agreement and FLPMA § 1702(e) + § 703(a) directly govern Western BLM exchanges—and because Gorsuch would *also* be in the `majority` in any 5–4 affirmance—his overall probability of voting `majority` exceeds 70%, making `majority` the optimal call.
  - **Sotomayor, Kagan, and Jackson** dissented together in *Exxon Mobil* (2026) against finding statutory displacement without explicit text, and dissented in *Navajo Nation* and *Castro-Huerta*. While there is a ~20–25% chance of an 8–1 or 9–0 remand (especially since the Tribes' District Court FLPMA/NEPA wins remain alive on remand), each of the three is slightly more likely than not (~55–62%) to dissent in defense of Judge Friedland's FLPMA § 701(f) + `"only"` reading.

- **Authorship (`majority-author` and `separate-writers`):**
  At `moment: grant` (before argument sitting assignments exist), I tilt moderately off uniform bench shares toward **Kavanaugh (0.180)** (author of *Exxon Mobil*, *Navajo Nation*, and *Castro-Huerta*), **Barrett (0.155)** (*Brackeen*), and **Roberts (0.140)** (*Brandt Revocable Trust*), with **0.025** on `per-curiam` for an intervening-NDAA vacatur order. On `separate-writers`, **Gorsuch (0.360)** leads (high likelihood of either a treaty-limiting concurrence or an Indian-canon dissent), followed by **Thomas (0.260)** (anti-entrenchment / Property Clause concurrence) and **Sotomayor (0.250)**, **Kagan (0.240)**, and **Jackson (0.230)** (splitting principal-dissent authorship in a 6–3 decision).

---

## 6. Key Uncertainties and Where to Discount This Forecast

1. **Reversed vs. Vacated terminology (`0.46` vs. `0.33`):** Even if my directional merits analysis is completely right, the Court could easily style the mandate `"vacated and remanded"` rather than `"reversed and remanded"` because the Ninth Circuit left the District Court's alternative FLPMA and NEPA invalidation grounds unaddressed.
2. **Pending legislative action in Congress:** Both chambers' December 2026 FY2027 NDAA texts included language ratifying the Blackrock Land Exchange, though floor action stalled on December 10–14, 2026. Passage in late December 2026 or early 2027 would short-circuit merits adjudication into vacatur (or, less likely, a DIG).
3. **Merits-stage advocacy not yet filed:** We have not yet seen the Solicitor General's merits framing or Neal Katyal's full merits defense of FLPMA § 701(f) and the history of the 1926 Fort Hall exchange repeal; if Respondents show that FLPMA § 703(a) repealed the 1926 exchange act to *protect* Fort Hall ceded lands rather than subsume them into § 1716, Barrett or Roberts could join Gorsuch and the three progressives to affirm.
