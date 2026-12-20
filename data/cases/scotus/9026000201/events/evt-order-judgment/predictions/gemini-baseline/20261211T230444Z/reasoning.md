# Predictor Rationale (`reasoning.md`)

## Summary of Forecast Numbers

- **`probability` / `claims[judgment-disturbed]`:** `0.85` (`granted: 1`, `predicted_disposition: "other"`)
- **`judgment`:** `"reversed"` (implicit breakdown across the six judgment labels: `reversed` `0.71`, `vacated` `0.10`, `affirmed-in-part-reversed-in-part` `0.04` [sum disturbed = `0.85`]; `affirmed` `0.14`, `dismissed-as-improvidently-granted` `0.01`, `affirmed-by-an-equally-divided-court` `0.00` [sum undisturbed = `0.15`])
- **`votes`:** 6–3 majority to reverse (`Roberts`, `Sotomayor`, `Kagan`, `Kavanaugh`, `Barrett`, `Jackson` in `majority`; `Thomas`, `Alito`, `Gorsuch` in `dissent`)
- **`big_case_score`:** `0.72`

---

## Information Set and Provisioned Inputs Consulted

This is a **`forward`**-mode **`merits`** cell at **`moment: grant`** (`opened_at: 2026-12-11`, `cutoff: 2026-12-12`, `cut_kind: date`). Certiorari was granted today, December 11, 2026, so **no merits briefs or oral argument transcript exist yet**; the forecast rests on the cert-stage filings, lower-court opinion, related-docket snapshots, corpus priors, and governing Supreme Court precedents.

Specifically, from `data/cases/scotus/9026000201/record/` I read and relied on:
1. **Provisioned snapshot:** `snapshots/2026-12-11.json`, recording the December 11, 2026 grant order consolidating No. 26-201 with No. 26-199 (1 hour of oral argument) and limiting the grant to the single facial private-nondelegation question.
2. **Related dockets (`record/related/`):**
   - `26-199.json` (`relation: "Vide"` in `related.json`) — the Authority's consolidated companion petition (*Horseracing Integrity and Safety Authority, Inc. v. National Horsemen's Benevolent and Protective Association*), granted alongside No. 26-201 on the identical facial question.
   - `26-332.json` (`relation: "vided-amicus"`, `shared_briefs: 1`) and `26-335.json` (`relation: "vided-amicus"`, `shared_briefs: 1`) — cross-petitions from the same Fifth Circuit judgment by Gulf Coast Racing (Appointments Clause and rulemaking nondelegation) and Texas (rulemaking nondelegation). Both were distributed for the December 11, 2026 Conference and **not granted** (appearing held pending the merits in Nos. 26-201 / 26-199, as the Solicitor General recommended in reply; corpus lookup confirmed `25-1325`, *Oklahoma v. United States*, was likewise distributed for December 11, 2026 and not granted). That confirms the Court excluded Appointments Clause and rulemaking issues from plenary review.
3. **Provisioned filings (`record/documents/`, per `documents.json`; none had `empty_text: true` or `ocr_derived: true`):**
   - `questions-presented.txt` and `petition.txt` (Solicitor General D. John Sauer's petition for the FTC, together with its statutory/opinion appendix; `petition.txt` carries routine `[pipeline note: …]` truncation after page 49 of the appendix, while the petition body is complete).
   - `brief-in-opposition.txt` (all three respondents' briefs combined: National Horsemen's Benevolent and Protective Association, Gulf Coast Racing et al., and State of Texas / Texas Racing Commission).
   - `cert-reply.txt` (the Solicitor General's September 2026 reply brief, including n.2 accepting respondents' neutral phrasing of the Question Presented, which the Court adopted nearly verbatim in the grant order).
   - `decision-below.txt` and `lower-court-docket.txt` (verified against the petition's appendix: Judge Duncan's unanimous panel opinion for Judges King, Southwick, and Duncan in *National Horsemen's Benevolent & Protective Ass'n v. Black* [*Horsemen's III*], No. 23-10520, 178 F.4th 224 (5th Cir. June 11, 2026), with no en banc petition filed prior to SCOTUS docketing).

Per the merits-stage contract, I ignored `context.json`'s frozen cert-stage `band: "federal"` and the cert salience tables.

---

## Base-Rate Anchoring (`metrics/statpack.md`)

### 1. Merits Disturbed Baseline
In `metrics/statpack.md`, **"The merits docket (granted cases)"** publishes the `excluded` guard column (`28` excluded across all Terms) and covers grant Terms `OT2017` through `OT2025` (no `OT2016` row has parsed judgments, and no `OT2026` grants are parsed yet). Because certiorari here was granted on `2026-12-11` (`grant_term = 2026`), the registered 10-Term strictly-prior window (`2016 <= T < 2026`) pools every row in that table (`OT2017`–`OT2025`):
- **Pooled `parsed` / `granted` coverage (`OT2017`–`OT2025`):** `560` parsed of `603` merits-opening grants (`92.9%` coverage overall; `9` excluded in `OT2025` and `28` excluded across the cohort; `OT2025` is the most right-censored Term at `26` parsed of `53` granted = `49.1%`, `19/26 = 73.1%` disturbed). The `560` parsed sample easily clears the 30-judgment floor.
- **Pooled strictly-prior disturbed base rate:** **`395 / 560 = 70.5%`** (`252` reversed [`45.0%`], `131` vacated [`23.4%`], `12` affirmed-in-part [`2.1%`], against `149` affirmed [`26.6%`], `12` DIG [`2.1%`], and `4` equally divided [`0.7%`]).
- As secondary descriptive context from the earlier argued-merits circuit table in `statpack.md` (`OT2017`–`OT2025`), cases originating from the Fifth Circuit (`ca5`) were disturbed in `51 / 69 = 73.9%` of merits decisions.

### 2. Per-Justice Merits Votes Reference (`OT2018`–`OT2025` strictly prior to `OT2026`)
Pooling the strictly-prior Terms rendered in **"Per-Justice merits votes (complete lineups)"** (`OT2018`–`OT2025`, `434` of `523` documents complete, `415` with a plain judgment; `OT2026` shows `0 of 2` complete and is excluded):
- **Center-right institutional median bloc (highest rates with judgment):**
  - `Roberts`: sat `434`, with judgment `404` (`93.1%`; `206/216 = 95.4%` in `OT2022`–`OT2025`), disturb `284 of 413` (`68.8%`).
  - `Kavanaugh`: sat `425`, with judgment `395` (`92.9%`; `202/216 = 93.5%` in `OT2022`–`OT2025`), disturb `275 of 403` (`68.2%`).
  - `Barrett` (`OT2020`–`OT2025`): sat `311`, with judgment `281` (`90.4%`; `196/216 = 90.7%` in `OT2022`–`OT2025`), disturb `198 of 298` (`66.4%`).
- **Liberal bloc:**
  - `Kagan`: sat `433`, with judgment `334` (`77.1%`), disturb `258 of 406` (`63.5%`).
  - `Sotomayor`: sat `434`, with judgment `316` (`72.8%`), disturb `251 of 403` (`62.3%`).
  - `Jackson` (`OT2022`–`OT2025`): sat `216`, with judgment `158` (`73.1%`), disturb `127 of 204` (`62.3%`).
- **Conservative structuralist/originalist bloc:**
  - `Gorsuch`: sat `432`, with judgment `346` (`80.1%`), disturb `269 of 407` (`66.1%`).
  - `Alito`: sat `430`, with judgment `340` (`79.1%`), disturb `244 of 406` (`60.1%`).
  - `Thomas`: sat `434`, with judgment `337` (`77.6%`), disturb `244 of 413` (`59.1%`).

---

## Adjustments From the `70.5%` Baseline to `0.85`

Starting at **`0.705`**, four convergent case-specific signals push `P(disturbed)` up significantly, while one genuine statutory-text asymmetry caps the forecast at **`0.85`**:

1. **Prior Supreme Court Stay Signal in This Exact Case (`+0.05`):**
   On October 28, 2024, in *HISA v. National Horsemen's Benevolent & Protective Ass'n*, No. 24A287, 145 S. Ct. 372 (2024), the full Court stayed the Fifth Circuit's initial mandate invalidating these exact enforcement provisions, with only Justice Jackson noting she would deny the stay (a procedural emergency-docket vote, given her later *Consumers' Research* concurrence doubting the private nondelegation doctrine exists at all) and zero noted dissents from any conservative Justice. Under *Hollingsworth v. Perry*, 558 U.S. 183, 190 (2010), granting a stay required at least five Justices to find a fair prospect of reversal even *before* the Court's OT2024–OT2025 merits rulings.

2. **Direct 6–3 Precedential Alignment in *Consumers' Research*, *Braidwood*, and *Slaughter* (`+0.08`):**
   - In *FCC v. Consumers' Research*, 606 U.S. 656, 691–695 (2025) (Kagan, J., for Roberts, Sotomayor, Kagan, Kavanaugh, Barrett, and Jackson), the Court reversed the en banc Fifth Circuit 6–3 and reaffirmed *Sunshine Anthracite*'s functional subordination test.
   - Even more directly on point, in *Kennedy v. Braidwood Management, Inc.*, 606 U.S. 748, 766–768, 775–776 (2025) (Kavanaugh, J., for the identical 6–3 majority), the Court reversed the Fifth Circuit and held that general agency supervisory authority combined with general "necessary or appropriate" rulemaking power—backed by constitutional avoidance—empowers an agency head to institute front-end review and oversight procedures even where specific statutory provisions assign initial functions directly to a subordinate body. That reasoning directly answers the Fifth Circuit's central thesis below (`decision-below.txt` at 29, 34 n.18) that an FTC rule under 15 U.S.C. § 3053(e) requiring agency sign-off on subpoenas, searches, or civil suits would "amend" HISA's division of authority.
   - Finally, *Trump v. Slaughter*, 146 S. Ct. 2283 (June 29, 2026), overruled *Humphrey's Executor* and held FTC Commissioners removable at will by the President—eliminating the sole reservation Justice Kavanaugh flagged in his *Consumers' Research* concurrence (606 U.S. at 707–710) regarding delegations supervised by insulated independent agencies.

3. **Solicitor General Defending an Act of Congress Against a *Salerno* Facial Invalidation + SRO Spillover (`+0.05`):**
   The Solicitor General petitions to uphold a twice-enacted bipartisan federal statute on a *facial* challenge (*United States v. Salerno*, 481 U.S. 739, 745 (1987); *Moody v. NetChoice, LLC*, 603 U.S. 707 (2024)), backed by thorough post-remand opinions from Chief Judge Sutton (*Oklahoma II*, 163 F.4th 294 (6th Cir. 2025)) and Chief Judge Colloton (*Walmsley*, 117 F.4th 1032 (8th Cir. 2024)). Affirming the Fifth Circuit's categorical rule that a private SRO cannot investigate, subpoena, or initiate disciplinary charges without prior agency approval of each step would also threaten FINRA's nearly 90-year securities self-regulatory enforcement model.

4. **Countervailing Downward Check — The 2022 Statutory Asymmetry and Front-End Coercive Powers (`-0.035`):**
   Respondents have a serious textual argument—which persuaded Judge Gruender in dissent in *Walmsley* and all three Fifth Circuit judges twice—that Congress's December 2022 fix amended only § 3053(e) ("rules of the Authority") while leaving untouched § 3054(h) ("The Authority shall have subpoena and investigatory authority") and § 3054(j)(1) ("the Authority may commence a civil action" in federal district court for injunctive relief, bypassing § 3058 ALJ/FTC review), and unlike the SEC vis-à-vis FINRA, the FTC lacks parallel statutory authority to prosecute horseracing violations directly in district court or remove Authority board members.
   - For **Thomas, Alito, and Gorsuch**, who dissented together in both *Consumers' Research* and *Braidwood* (where Thomas's dissent at 606 U.S. at 813–820 specifically rejected using general rulemaking authority and constitutional avoidance to subordinate statutory powers) and wrote/joined the *Amtrak II* concurrences and *Polansky* Article II critiques, this textual asymmetry makes dissent very likely (~70–82% each).
   - There is roughly a **14% chance of `affirmed`** if two of `{Roberts, Kavanaugh, Barrett}` conclude during merits briefing and oral argument that coercive front-end law-enforcement powers (subpoenas, racetrack searches, and federal-court civil suits) are categorically non-delegable to private actors absent explicit statutory pre-approval requirements, plus a **1% chance of `DIG`**.
   - Within the `0.85` disturbed mass, **`reversed` (`0.71`)** dominates **`vacated` (`0.10`)** and **`affirmed-in-part-reversed-in-part` (`0.04`)**: corpus lookup confirmed that both *FCC v. Consumers' Research* (No. 24-354) and *Kennedy v. Braidwood Management* (No. 24-316) resolved as `merits_judgment: "reversed"` even when remanding unreached issues to the Fifth Circuit. A `vacated` outcome would occur mainly if the Court faulted the Fifth Circuit's *Salerno* facial methodology without finally resolving § 3054(j), while `affirmed-in-part-reversed-in-part` would occur if the Court upheld administrative investigation and § 3058 sanctioning but severed and facially invalidated § 3054(j)'s standalone district-court lawsuit provision.

---

## Authorship and Uncertainties

- **`majority-author`:** Conditioning on a probable 6–3 reversal where Chief Justice Roberts assigns, I weight **Kavanaugh (`0.220`)** highest (author of *Braidwood*), followed by **Roberts (`0.195`)** (frequent self-assigner in flagship separation-of-powers cases), **Kagan (`0.175`)** (author of *Consumers' Research*), and **Barrett (`0.145`)** (pivotal textualist vote on § 3053(e) vs. § 3054(h)/(j)), with smaller shares for **Sotomayor (`0.065`)**, **Jackson (`0.060`)**, the three likely dissenters if affirmance or a broader 9–0 *Salerno* disposition materializes (**Gorsuch `0.050`**, **Alito `0.045`**, **Thomas `0.035`**), and **`per-curiam` (`0.010`)** (total = `1.000`).
- **`separate-writers`:** Weighted highest on **Thomas (`0.52`)** and **Gorsuch (`0.48`)** as the likeliest principal and/or solo dissenters, followed by **Jackson (`0.30`)** (who wrote solo on private nondelegation in *Consumers' Research*), **Kavanaugh (`0.24`)**, **Alito (`0.22`)**, and **Barrett (`0.18`)**.
- **Key uncertainties & caveats:** (1) At `moment: grant`, we lack merits briefs, any March/April 2027 sitting assignment constraints (which heavily drive `majority-author`), and oral-argument questioning on § 3054(j) civil actions; and (2) while CourtListener carried the snippet and citation for Chief Judge Sutton's post-remand opinion in *Oklahoma II*, 163 F.4th 294 (6th Cir. Dec. 17, 2025), full opinion text for `11821430` was not populated on CourtListener (`"No text is available for this document"`), so my reading of *Oklahoma II*'s post-remand reasoning relied on the snippet plus the detailed summaries in the petition, briefs in opposition, and the Fifth Circuit's opinion below.
