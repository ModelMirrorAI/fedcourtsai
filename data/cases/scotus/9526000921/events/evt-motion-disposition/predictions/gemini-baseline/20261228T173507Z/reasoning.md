# Predictor Rationale (`scotus/9526000921` / `evt-motion-disposition`)

## Summary Call

- **`probability` / `interim-disposition`:** `0.65` (`granted = 1`, `predicted_disposition = "granted"`)
- **Ladder increments:** `response-requested-increment = 0.86`, `referral-increment = 0.95`, `amicus-increment = 0.88`
- **`big_case_score`:** `0.78`

Under the contract's binary target for an interim cell, `probability` prices `P(relief granted in whole or in part | not dismissed or denied as moot)` under the finer reading (`granted` and `granted-in-part` both resolve as granted; an interim administrative stay entered only while the Court considers the application does not).

---

## 1. Base-Rate Anchoring (`metrics/statpack.md` & `metrics/statpack.json`)

1. **Scored Baseline Pool (10 Prior Application-Terms, OT2016–OT2025):**
   Application `26A921` sits in the OT2026 application Term (`term: 2026`), so the pre-OT2027 rule pools `finer_granted` / `finer_resolved` across the 10 strictly prior application-Terms (`2016 <= T < 2026`) in `metrics/statpack.json` under `interim.terms`:
   - OT2025: `19 / 218` (`unparsed: 17`)
   - OT2024: `18 / 189` (`unparsed: 23`)
   - OT2023: `17 / 124` (`unparsed: 16`)
   - OT2022: `9 / 103` (`unparsed: 35`)
   - OT2021: `17 / 107` (`unparsed: 160`)
   - OT2020: `27 / 133` (`unparsed: 132`)
   - OT2019: `13 / 119` (`unparsed: 160`)
   - OT2018: `14 / 113` (`unparsed: 300`)
   - OT2017: `13 / 124` (`unparsed: 351`)
   - OT2016: `9 / 107` (`unparsed: 306`)

   Every pooled Term has `finer_unread = 0`, and the pooled sample is **`156 / 1,337 = 11.67%`** (`11.7%`), well above the 50-application floor. (As noted in `statpack.md`, older Terms carry substantial `unparsed` counts, so year-to-year movement partly reflects parse coverage rather than doctrinal shifts alone; because this is an `arrival` cell, there is no `moment_request_*` moment pool to condition on.)

2. **Applicant-Class Conditioning (`federal`, `unmarked`):**
   The `11.67%` whole-pool baseline is dominated (~87% of resolved volume) by private applications (`4.4%` unmarked, `3.3%` capital). Here the applicant caption is `Department of Housing and Urban Development, et al.`, represented by Solicitor General D. John Sauer, and `bCapitalCase` is `false`. In `statpack.md`'s **"Substantive applications by applicant class"** table (pooling the exact same 10 prior Terms, OT2016–OT2025), the **`federal` / `unmarked` cell is `68.4%` (`39 / 57`)** (and the `federal` row margin including 2020 capital applications is `70.8%`, `46 / 65`). I lean on the **`federal` / `unmarked` cell (`68.4%`, `39 / 57`)** rather than the coarser row margin because federal capital-execution applications are a distinct doctrinal cluster.

3. **Recent-Regime Context (`forward` mode):**
   Within the current Court's high-volume emergency-docket regime, per-Term `federal` / `unmarked` finer grant rates in `statpack.json` are `4 / 5` (`80.0%`) in OT2023, `9 / 14` (`64.3%`) in OT2024, `4 / 9` (`44.4%`) in OT2025, and—as descriptive forward context outside the scored baseline—`5 / 9` (`55.6%`) so far in OT2026 (`18 / 32 = 56.25%` across OT2024–OT2026 to date; `17 / 28 = 60.7%` across OT2023–OT2025). That places my regime-adjusted starting prior for a non-capital Solicitor General stay application around **`0.60`** before case-specific adjustments.

---

## 2. Case-Specific Adjustments (`0.60 -> 0.65`)

### Upward Adjustments (`+0.16` combined)

1. **Mandatory Nationwide Timetable Colliding with Expedited Appellate Review & Irreversible $4B Grant Disbursements (`+0.10`):**
   From `application.txt` and the underlying D.R.I. / First Circuit filings (`1:26-cv-00436`, Nos. `26-2354` & `26-2355`), Chief Judge McElroy did not merely enter declaratory relief or party-limited interim protection. Her November 20, 2026 summary-judgment order (modified December 4, 2026) vacated nine aspects of HUD's FY2026 Continuum of Care (CoC) NOFO nationwide, enjoined HUD from taking future action with "materially the same effect," ordered HUD to make ~$2.4 billion in Tier 1 awards across all CoCs nationwide (deadline December 11, now active and subject to Plaintiffs' December 28 D.R.I. enforcement motion seeking sanctions warnings after the First Circuit lifted its administrative stay on December 21), and ordered HUD to publish a brand-new Tier 2 competition by **January 5, 2027** open through March 5, 2027.
   Crucially, the First Circuit has scheduled oral argument on the expedited appeal for **February 11, 2027**. Absent Supreme Court relief, HUD must irrevocably obligate ~$2.4 billion in Tier 1 funds stripped of its challenged conditions and launch a court-rewritten Tier 2 competition *five weeks before the First Circuit even hears oral argument*, effectively mooting 60% of the FY2026 program mid-appeal. This triggers two themes on which a 6-Justice majority has repeatedly granted Solicitor General stays in 2025–2026:
   - Unrecoverable grant disbursements constitute classic irreparable harm to the Government (*Department of Education v. California*, 604 U.S. 650 (2025); *NIH v. American Public Health Ass'n*, 606 U.S. 998 (2025); *Mullin v. Friends of the Ruidosa Church*, No. 26A560, slip op. at 4 (Nov. 9, 2026)); and
   - Program-wide APA decrees restructuring agency administration for non-parties and enjoining undefined future actions with "materially the same effect" run headlong into *Trump v. CASA, Inc.*, 606 U.S. 831 (2025), *Norton v. Southern Utah Wilderness Alliance*, 542 U.S. 55, 66 (2004), and *DHS v. League of Women Voters*, 609 U.S. 1087 (Sept. 25, 2026) (6–3 stay of summary-judgment APA vacatur).

2. **Textualist Statutory Hook on the $1.3B Set-Aside + Partial-Grant (`granted-in-part`) Asymmetric Scoring (`+0.06`):**
   On the centerpiece $1.3 billion Tier 2 Set-Aside for new transitional-housing and supportive-services-only projects, the Solicitor General advances a clean textualist argument: 42 U.S.C. § 11386a(b)(1)(G) empowers the Secretary to add *"such other factors as the Secretary determines to be appropriate,"* Congress in the FY2026 Appropriations Act (Pub. L. No. 119-75, 140 Stat. 399–402) explicitly protected *60%* of Annual Renewal Demand in Tier 1 while leaving the remaining ~40% open to competition including "new projects or activities," and HUD still scores § 11386a(b)(1)'s statutory criteria (35+ of 100 points) within the Set-Aside. Moreover, because *any* partial stay (`granted-in-part`) resolves as `"granted"`, the Government does not need 5 votes to endorse all nine challenged NOFO provisions (such as the local-advocacy or extra-programmatic harm-reduction clauses): a stay tailored to the mandatory award timetable / Tier 2 re-competition, to non-party relief under *CASA*, or to the Set-Aside and core criteria (analogous to the 5–4 partial grant in *NIH v. APHA*, `25A103`) suffices.

### Downward / Restraining Adjustments (`-0.11` combined)

1. **Absence of Any Threshold Jurisdictional Bar After *NIH v. APHA* (`-0.05`):**
   Many of the Solicitor General's cleanest 2025–2026 emergency-docket wins rested on cross-cutting threshold jurisdictional bars: Tucker Act preclusion over terminated grant agreements (*Dep't of Education v. California*; the granted half of *NIH v. APHA*), explicit statutory jurisdiction-stripping (*Mullin v. Friends of the Ruidosa Church*, `26A560`), or Article III standing (*Trump v. California*, `26A124`; *NPS v. National Trust*, `26A203`). Here, because Justice Barrett's pivotal concurrence in *NIH v. APHA* (joining Roberts, Sotomayor, Kagan, and Jackson) concluded that APA challenges to *prospective grant criteria/guidance* belong in district court rather than the Court of Federal Claims, the Solicitor General raises no Tucker Act or reviewability objection at all.

2. **Independent *State Farm* Arbitrary-and-Capricious Holdings & *Hollingsworth* Certworthiness Friction (`-0.04`):**
   Chief Judge McElroy's 59-page final summary-judgment opinion rests not only on statutory construction, but also on independent, record-heavy *Motor Vehicle Mfrs. Ass'n v. State Farm* findings—including HUD's failure to address reliance interests and displacement risks for ~97,000–100,000 currently housed vulnerable residents, failure to reconcile the 40-hour service-requirement preference with VAWA statutory confidentiality bars for domestic-violence providers, extra-programmatic regulation of non-HUD-funded harm-reduction activities, and First Amendment viewpoint problems in the local-advocacy criterion. Under *Hollingsworth v. Perry*, 558 U.S. 183, 190 (2010), Chief Justice Roberts and Justice Barrett have declined emergency stays in fact-bound or single-cycle regulatory disputes where certworthiness is doubtful (*USPS v. California*, `26A305`; *Trump v. Kingdom*, `26A416`; *State Dept. v. AIDS Vaccine I*, `24A831`), particularly when the court of appeals is already moving rapidly (here, oral argument on February 11, 2027).

3. **Section 175 of the Further Continuing Appropriations Act, 2027 (Enacted Dec. 12, 2026) (`-0.02`):**
   As detailed in the parties' December 16, 2026 supplemental briefs in the First Circuit (which preceded the First Circuit's December 21 stay denial, though `application.txt` does not foreground the enactment), Section 175 mandates non-competitive 12-month renewal of all Q1-2027 expiring CoC grants if FY2026 awards are not finalized before January 1, 2027. Because this application arrived on December 28, 2026, January 1 will almost certainly arrive before the full Court rules on the stay (even if an administrative stay issues first), committing ~10% of FY2026 funds to Q1 renewals. While both sides agree that ~90% (~$3.6B) of the appropriation remains live—so the dispute will not go moot—Respondents will forcefully argue that Section 175 eliminates any immediate winter funding-gap emergency from *denying* a stay pending the February 11 First Circuit argument, whereas *granting* a full stay would let HUD immediately lock in FY2026 awards that defund Q2–Q4 permanent supportive housing renewals.

Netting `+0.16` and `-0.11` from the `0.60` regime-adjusted Solicitor General prior yields **`P(granted) = 0.65`**. In Justice-vote terms, Sotomayor, Kagan, and Jackson are near-certain denials; Thomas, Alito, Gorsuch, and likely Kavanaugh (who voted to stay even the prospective guidance vacatur in *NIH v. APHA*) lean strongly toward at least partial or full stay relief; and the outcome hinges on securing at least one of Chief Justice Roberts or Justice Barrett (noting Barrett supplied the 5th vote without Roberts in *NPS v. National Trust*, `26A203`, and both joined the 6–3 APA stay in *DHS v. League of Women Voters*, `26A308`).

---

## 3. Calibration of Ladder Claims, `order-writers`, and `big_case_score`

- **Ladder Increments:** Inspected 11 resolved + 1 pending OT2025–OT2026 Solicitor General stay applications in the corpus (`24A831`, `25A103`, `25A269`, `26A124`, `26A203`, `26A305`, `26A308`, `26A406`, `26A416`, `26A476`, `26A560`, `26A841`):
  - `referral-increment = 0.95`: `11 / 11` resolved SG applications had `referred_to_court: true`; only pre-referral withdrawal/mootness prevents referral.
  - `response-requested-increment = 0.86`: `7 / 11` overall—and **`3 / 3` First Circuit SG applications submitted to Justice Jackson** (`25A103`, `26A124`, `26A406`)—recorded `response_requested: true`; the remaining `0.14` reflects dockets where respondents file rapidly or under an administrative-stay schedule without a parsed `Response requested` entry.
  - `amicus-increment = 0.88`: `12 / 12` SG applications had `amicus_briefs >= 1`, and two amicus groups already briefed this exact stay motion in the First Circuit two weeks ago.
- **`order-writers`:** Most emergency stay orders carry 0 to 2 authored separate opinions. Justice Jackson (`0.28`) is the clear modal writer if a stay is granted (Circuit Justice for CA1; authored dissents in *NIH v. APHA*, *Trump v. California*, and *DHS v. League of Women Voters*), followed by Sotomayor (`0.14`), Alito (`0.11`) and Gorsuch (`0.10`) on the denial/partial-denial branch, Kavanaugh (`0.09`) and Barrett (`0.08`) on potential concurrences, Kagan (`0.08`), Thomas (`0.06`), and Roberts (`0.04`).
- **`big_case_score` (`0.78`):** High national fiscal and human stakes ($4B appropriation, 20 States + D.C. + major cities/nonprofits, ~97,000 housed beneficiaries, post-*CASA* APA remedies), tempered only because the merits center on an annual agency NOFO rather than a constitutional holding.

## 4. Key Uncertainties and Where to Discount This Forecast

- **No Supreme Court opposition brief on file yet (`moment: arrival`):** While I reviewed Plaintiffs' December 2, December 11, and December 16 stay oppositions from D.R.I. and the First Circuit via CourtListener RECAP, Respondents have not yet filed their Supreme Court opposition, which could offer a concession on Tier 1 / Tier 2 remedial timing pending the February 11 First Circuit argument designed specifically to peel off Roberts and Barrett.
- **Full stay vs. tailored partial stay vs. denial in light of expedited CA1 argument:** If Respondents persuade HUD or the District Court to pause the December 11 / January 5 deadlines voluntarily through February, or persuade Roberts and Barrett that Section 175 + February 11 oral argument removes any need for Supreme Court intervention, a full denial (`0.35`) becomes substantially likelier.
