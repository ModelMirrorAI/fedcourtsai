# Predictor Rationale (`cand/66831340` — `evt-order-trial-judgment`)

## Summary of Forecast

- **Distribution (`trial-judgment`):**
  - `no-merits-decision`: **0.67**
  - `defendant`: **0.25**
  - `mixed`: **0.06**
  - `plaintiff`: **0.02**
- **Headline binary (`trial-judgment-for-plaintiff` / `probability`):** **0.08** (`0.02 + 0.06`), `granted = 0`.
- **Stakes (`big_case_score`):** **0.88** — *Mobley v. Workday, Inc.* is the premier federal test case nationwide on whether enterprise AI recruiting software vendors face statutory "agent" liability under Title VII, the ADEA, the ADA, and California's FEHA, drawing amicus participation from the EEOC (`Dkt. 60`), AARP Foundation (`Dkt. 256`), and The AI Rights Project (`Dkt. 499`), plus more than 15,000 ADEA collective opt-ins (`Dkts. 435, 450`).

---

## Record Reviewed and Unread Materials

### What I Read
From the provisioned snapshot (`2026-12-01.json`, 597 docket entries, 401 documents with `plain_text`) and unrestricted forward-mode CourtListener MCP retrieval, I read:
- **Core Pleading, Certification, and Scheduling Orders:** Judge Rita F. Lin's first dismissal order (`Dkt. 45`), landmark second dismissal order sustaining disparate-impact "agent" liability (`Dkt. 80`, 740 F. Supp. 3d 796), case scheduling orders (`Dkts. 93, 242, 366, 395`), preliminary ADEA collective certification order (`Dkt. 128`), collective opt-in cut-off order (`Dkt. 305`), SAC dismissal order (`Dkt. 267`), TAC dismissal and strike order (`Dkt. 360`), Partially Stricken Third Amended Complaint (`Dkt. 372`), order denying 28 U.S.C. § 1292(b) interlocutory certification (`Dkt. 376`), and order re-referring discovery (`Dkt. 506`).
- **Discovery Orders and Active Discovery Dispute:** Magistrate Judge Laurel Beeler's discovery orders (`Dkts. 340, 394, 435, 445`), Judge Lin's order denying relief from the tenant-data denial (`Dkt. 407`), and—via CourtListener MCP (`recap_document_id=502275567`, uploaded late on Nov. 30, 2026)—the parties' Joint Discovery Letter Brief regarding HiredScore agreements, engineering grade logs, and Data Lab records (`Dkt. 500`).
- **Pending Certification / Decertification Evidentiary Submissions:** Plaintiffs' class-certification index declaration (`Dkt. 419`), Named Plaintiffs' declarations (`Dkts. 419-6` through `419-9`), all three of Plaintiffs' class-certification expert reports—their computer-science expert (`Dkt. 419-81`), their industrial-organizational psychology expert (`Dkt. 419-82`, redacted public version), and their damages statistician (`Dkt. 419-83`)—Workday's 42-page Motion for Decertification of the ADEA Collective (`Dkt. 450`), The AI Rights Project's amicus motion (`Dkt. 499`), and Workday's November 27, 2026 opposition to extending the class-certification reply deadline (`Dkt. 504`).

### What I Could Not Read
RECAP holds no public `plain_text` for several sealed or unarchived filings: Plaintiffs' Motion for Class Certification memorandum (`Dkt. 418`), Workday's Opposition to Class Certification (`Dkts. 449, 492`), Workday's Motion to Strike Plaintiffs' AI expert (`Dkt. 490`), Plaintiffs' reply-extension motion (`Dkt. 502`), and the sealed internal Workday `Spotlight`/`Fetch` bias-evaluation exhibits filed behind slip sheets (`Dkts. 419-51` through `419-66`, as well as redacted passages in `Dkt. 419-82 ¶¶ 30–35`). Because Plaintiffs' expert reports (`Dkts. 419-81..83`) and Workday's unsealed decertification brief (`Dkt. 450`) summarize both sides' legal and empirical positions in detail, the evidentiary posture is clear, though the sealed internal `Spotlight` audit figures introduce modest upward uncertainty on Plaintiffs' leverage that I price into Branch C below.

---

## Structural Analysis of the Record

Three intersecting rulings in mid-2026 reshaped the merits and certification landscape against Plaintiffs:

1. **Direct-Employer Claims Stricken (`Dkt. 360` at 10–11):** On June 22, 2026, Judge Lin dismissed and struck without leave to amend Plaintiffs' unauthorized theory that Workday is liable as a direct employer for using its AI screening tools in its *own* internal hiring. Every surviving claim in `Dkt. 372`—Title VII (Black race, Female sex), ADEA (age 40+), ADA (disability), and California FEHA (Black race, Female sex, age 40+)—rests exclusively on Workday acting as a statutory **agent** of third-party employer-customers.
2. **Customer-Tenant Discovery Denied (`Dkts. 340, 394, 407`):** Judge Beeler held, and Judge Lin affirmed on July 28, 2026 (`Dkt. 407`), that Workday lacks "possession, custody, or control" under Rule 34 over customer applicant records stored in segregated, password-protected customer tenants. Consequently, Plaintiffs could not assemble a cross-customer database of job requisitions, applicant demographics, algorithmic scores, and rejection decisions.
3. **Resulting Evidentiary Gaps in Plaintiffs' Expert Reports (`Dkts. 419-81..83`) vs. Workday's Customer Record (`Dkt. 450`):**
   - Plaintiffs' damages statistician (`Dkt. 419-83`) conducted no liability disparity test at all, offering only a theoretical shortfall model contingent on customer-requisition cutoffs and applicant scores Plaintiffs do not possess.
   - Plaintiffs' I/O psychology expert (`Dkt. 419-82 ¶ 57`) expressly acknowledged that the available data **did not permit statistical analysis for age or disability**, leaving the 15,154-opt-in ADEA collective and the proposed ADA class without statistical proof of disparate impact. Moreover, his primary hiring-outcome tables (`Tables 2–23`) analyzed Workday's *own* internal applicant database—the exact direct-employer claim stricken in `Dkt. 360`—supplemented by internal `Spotlight`/`Fetch` audits and public NYC Local Law 144 bias audits showing grade-distribution differences (`A–D` grades) by race and gender rather than customer rejection rates.
   - Meanwhile, Workday (`Dkt. 450` at 10–26; customer declarations `Dkts. 452–489`) adduced evidence that `Spotlight`, `Candidate Skills Match`, and `Fetch` cannot be configured to automatically reject applicants without human review, directly challenging the factual premise ("delegation of a traditional hiring function / automatic rejection") on which Judge Lin rested both her `Dkt. 80` pleading ruling (740 F. Supp. 3d at 806–09) and her `Dkt. 128` preliminary certification order.

### Countervailing Plaintiff Leverage
Plaintiffs are not without meaningful counterweights:
- In mid-2025/2026, experienced Title VII class-action specialists (Wiggins Childs, including several former senior DOJ Civil Rights Division Employment Litigation Section attorneys, `Dkt. 419`) joined as co-counsel, markedly upgrading briefing and discovery execution after earlier judicial criticism (`Dkt. 242`).
- Merits discovery was **not** stayed (`Dkt. 445`, Nov. 3, 2026), and Following Judge Beeler's November 12, 2026 retirement, Judge Lin just re-referred discovery to a new Magistrate Judge (`Dkt. 506`, Nov. 30, 2026). Plaintiffs' pending discovery letter (`Dkt. 500`) targets centralized **HiredScore** production engineering grade logs, HiredScore "Instances" governed by a distinct HiredScore Addendum, and HiredScore "Data Lab" multi-client datasets (including a 10-customer, >700,000-applicant internal `Spotlight` bias study referenced in `TAC ¶¶ 256–57` and `Dkt. 500` at 3). Compelled production of HiredScore Data Lab or engineering logs could bolster either a narrowed `Spotlight` race/gender subclass or individual California FEHA claims under *Raines v. U.S. Healthworks Medical Group*, 534 P.3d 40 (Cal. 2023) (`Dkt. 360` at 4–7).

---

## Comparator Base-Rate Context and Scenario Decomposition

Because `metrics/statpack.md` and the ranged corpus cover Supreme Court dockets (my `fedcourts query --court cand` call confirmed `cand` entries carry AI-watchlist metadata without resolved trial base rates), I examined empirical civil-rights litigation patterns and analogous district-court dockets via CourtListener RECAP:
- **AI Screening Vendor & N.D. Cal. Employment Class/Collective Comparators:**
  - *Louis v. SafeRent Solutions, LLC*, No. 1:22-cv-10800 (D. Mass. Nov. 20, 2024) (`mad/63335697`) — the closest parallel AI tenant-screening vendor disparate-impact class action that survived a motion to dismiss — resolved via final approval of a $2.275M class settlement (`no-merits-decision`).
  - *Heath v. Google LLC*, No. 5:15-cv-01824-BLF (N.D. Cal. Aug. 15, 2019) (`cand/4181820`) — an N.D. Cal. ADEA hiring collective action conditionally certified and facing a decertification motion — settled for $11M (`no-merits-decision`).
  - *Stockwell v. City & County of San Francisco*, No. 4:08-cv-05180-PJH, `Dkt. 167` (N.D. Cal. Dec. 16, 2015) (`cand/4175872`) — an N.D. Cal. ADEA/FEHA disparate-impact putative class action where class certification and Rule 23(f) review were denied — ended by stipulated dismissal of the remaining individual claims (`no-merits-decision`).
  - *Buchanan v. Tata Consultancy Services, Ltd.*, No. 4:15-cv-01696-YGR, `Dkts. 683, 745` (N.D. Cal. Dec. 18, 2018) (`cand/4181787`) — a rare N.D. Cal. Title VII hiring/termination class action litigated all the way to jury verdict — ended in a defense verdict and judgment (`defendant`), affirmed by the Ninth Circuit.

I decompose the path from December 1, 2026 to final district-court termination into three mutually exclusive branches:

| Branch | Scenario Weight | `no-merits-decision` | `defendant` | `mixed` | `plaintiff` |
| --- | ---: | ---: | ---: | ---: | ---: |
| **A. Settlement prior to March 2027 certification/decertification rulings** | **0.10** | 0.100 | 0.000 | 0.000 | 0.000 |
| **B. Full defense win on aggregate motions (Rule 23 denied + ADEA decertified)** | **0.65** | 0.380 | 0.220 | 0.038 | 0.012 |
| **C. Partial class/issue/collective survival (e.g., `Spotlight` subclass + `Dkt. 500` logs)** | **0.25** | 0.190 | 0.030 | 0.022 | 0.008 |
| **Total Probability** | **1.00** | **0.670** | **0.250** | **0.060** | **0.020** |

### Why `no-merits-decision` Is 0.67 (Not Higher, Not Lower)
- Across both aggregate survival (Branch C, where Rule 23(e) settlement pressure mirrors *SafeRent* and *Heath*) and aggregate defeat (Branch B, where litigating four individual applicant backpay claims is uneconomical compared to a modest buyout or cost-waiver dismissal as in *Stockwell*), non-merits closure is the modal exit (`0.10 + 0.38 + 0.19 = 0.67`).
- However, I price `no-merits-decision` noticeably *below* generic civil-settlement rates (~75–85%) for two case-specific reasons: (1) Workday has strong incentives to refuse any substantial pre-ruling payout and to seek a definitive summary-judgment precedent vindicating its platform after the adverse published `Dkt. 80` ruling; and (2) under *Microsoft Corp. v. Baker*, 582 U.S. 23 (2017), if Judge Lin denies Rule 23 certification and the Ninth Circuit declines discretionary Rule 23(f) review, Plaintiffs **cannot** stipulate to a voluntary dismissal to appeal the `Dkts. 340/407` discovery denials, `Dkt. 360` strike order, and class/collective denials—they must contest summary judgment to an adverse final judgment.

### Why `defendant` Is 0.25 vs. `mixed` (0.06) and `plaintiff` (0.02)
- Conditional on the case reaching a final merits judgment (`0.33` total mass), Workday holds roughly a **3-to-1 advantage** (`0.25` vs. `0.08`). To defeat summary judgment even individually, a Named Plaintiff must prove that a specific employer used a challenged Workday AI tool on their application, that Workday exercised delegated rejection authority rather than merely displaying advisory candidate rankings to human recruiters, that the tool caused a statistically significant group disparity, and that any disparity was not justified by job-related skill matching or reasonable factors other than age.
- Within the **0.08** headline share (`plaintiff + mixed`), `mixed` (**0.06**) outweighs pure `plaintiff` (**0.02**) by 3-to-1 because the operative complaint (`Dkt. 372`) bundles four Named Plaintiffs across four statutes (Title VII, ADEA, ADA, FEHA). Given the absence of statistical disparity evidence on age and disability (`Dkt. 419-82 ¶ 57`), even if centralized HiredScore `Spotlight` discovery (`Dkt. 500`) enables a Named Plaintiff (most plausibly California-resident Rowe or Johnson-Rocha on a Title VII/FEHA race or sex claim, or a narrowed `Spotlight` declaratory/injunctive claim tried equitably before Judge Lin) to win a partial merits judgment, Workday would almost certainly obtain partial summary judgment on the unsupported ADA/ADEA counts—yielding a `mixed` final judgment unless Plaintiffs voluntarily dismiss all weaker counts first.

---

## Key Uncertainties and Where to Discount This Forecast

1. **Unredacted Internal `Spotlight` Bias Audits (`Dkts. 419-51..66`, `419-82 ¶¶ 30–35`) and `Dkt. 500` Discovery Referral (`Dkt. 506`):** If the sealed internal Workday/HiredScore multi-client bias evaluations show stark adverse selection ratios and the newly assigned Magistrate Judge compels HiredScore Data Lab and engineering log production, the odds of a narrowed `Spotlight` Rule 23(b)(2) or 23(c)(4) certification rise—increasing settlement pressure first (`no-merits-decision`), and modestly lifting `mixed`/`plaintiff` if Workday refuses programmatic relief.
2. **Post-*Microsoft v. Baker* Appellate Strategy:** Whether Plaintiffs' seasoned appellate co-counsel accept a post-decertification individual buyout/cost waiver (`no-merits-decision`) or deliberately ride summary judgment to an appealable final defense judgment (`defendant`) to challenge `Dkts. 340, 360, 407` in the Ninth Circuit is a strategic choice between `no-merits-decision` and `defendant` (both `0` on the headline binary) that the pre-decision docket cannot pin down tightly.
