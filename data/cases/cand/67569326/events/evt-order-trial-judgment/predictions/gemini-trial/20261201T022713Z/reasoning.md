# Reasoning for `cand/67569326` (`evt-order-trial-judgment`)

## Summary of Forecast Numbers

- **Headline binary (`probability` / `trial-judgment-for-plaintiff`)**: `0.17` (`granted = 0`)
- **Categorical distribution (`trial-judgment`)**:
  - `no-merits-decision`: `0.43`
  - `defendant`: `0.40`
  - `mixed`: `0.14`
  - `plaintiff`: `0.03`
- **`big_case_score`**: `0.85`

The headline binary equals `P(plaintiff) + P(mixed) = 0.03 + 0.14 = 0.17`, placing `0.83` mass on `defendant` (`0.40`) plus `no-merits-decision` (`0.43`).

---

## Record Reviewed and Readability Scope

From the provisioned `2026-12-01.json` snapshot (1,021 docket entries through November 25, 2026, `Dkt. 890`), I inspected the docket chronology and read the full or relevant extracted text of the principal dispositive orders, pleadings, and scheduling/management filings, including:

- **Prior dispositive rulings**: `Dkt. 56` (Nov. 20, 2023 order dismissing initial non-training claims), `Dkt. 471` (Mar. 7, 2025 order dismissing CDAFA claim with prejudice while allowing Third Amended Consolidated Complaint on DMCA and BitTorrent distribution), `Dkt. 598` (June 25, 2025 order granting Meta partial summary judgment on LLM-training direct copyright infringement under fair use), `Dkt. 601` (June 27, 2025 order granting Meta partial summary judgment on DMCA § 1202(b) CMI removal), `Dkt. 700` (Mar. 25, 2026 order granting leave to file the Fourth Amended Consolidated Complaint to add contributory BitTorrent infringement while initially denying class discovery), `Dkt. 767` (July 8, 2026 text order denying § 1292(b) interlocutory appeal of `Dkt. 598`), and `Dkt. 807` (Aug. 11, 2026 text order denying Meta's motions to dismiss in *Entrepreneur Media* and the *Three C's* related actions).
- **Operative pleadings and merits briefing**: `Dkt. 702` (Fourth Amended Consolidated Complaint asserting Count I for direct copyright infringement via BitTorrent distribution under 17 U.S.C. § 106(3) and Count IV for contributory copyright infringement), `Dkt. 714` (Meta's Answer and affirmative defenses), `Dkt. 727` (public refiling of Plaintiffs' motion for leave to file the 4AC), `Dkt. 670` and `Dkt. 682` (Meta's opposition and supplemental briefing detailing its BitTorrent evidentiary, statutory-damages, and secondary-liability defenses), and `Dkt. 741` / `Dkt. 748` (§ 1292(b) briefing addressing *Bartz v. Anthropic*).
- **Current schedule and discovery posture**: `Dkt. 811` (Aug. 14, 2026 CMC minute entry ordering a four-hour deposition of Meta's chief executive), `Dkt. 839` (Sept. 16, 2026 order setting cross-motions for summary judgment to open Dec. 16, 2026, close Feb. 12, 2027, and be heard Feb. 25, 2027), `Dkt. 879` (Oct. 27, 2026 joint CMC statement), `Dkt. 883` (Oct. 29, 2026 CMC minute entry revoking Boies Schiller Flexner LLP's interim class counsel status in *Kadrey*, announcing the court will revisit interim class counsel across the overlapping putative class actions, and ordering *Kadrey* parties to begin class discovery), `Dkt. 887` (Nov. 20, 2026 expert-deposition stipulation order running through Dec. 12, 2026), and `Dkt. 889` (Nov. 25, 2026 joint discovery letter brief).

**What could not be read**: Under-seal discovery exhibits and expert reports served in October–November 2026 are redacted or unfiled on the public docket, and the upcoming cross-motions for summary judgment (opening December 16, 2026) have not yet been filed.

**External primary sources consulted via CourtListener MCP**:
1. Live docket check on `cand/67569326`, confirming no filings postdate `2026-11-25` (`Dkt. 889`–`890`) and the action remains open.
2. Related dockets before Judge Chhabria: *Entrepreneur Media, LLC v. Meta Platforms, Inc.* (`3:25-cv-09579-VC`, specifically reading Doc. 55, the March 30, 2026 order denying Meta's motion to dismiss contributory BitTorrent claims after Meta noticed *Cox Communications* at Doc. 54), *Sullivan v. Meta Platforms, Inc.* (`3:26-cv-06793-VC`, reading Doc. 112, *Kadrey* counsel's Oct. 9, 2026 opposition regarding interim class counsel and the bellwether summary-judgment/appeal trajectory), and *Elsevier Inc. v. Meta Platforms, Inc.* (`3:26-cv-11415-VC`, checking recent scheduling/protective-order filings through Nov. 30, 2026), plus Judge Chhabria's prior secondary-copyright docket *Mon Cheri Bridals, LLC v. Cloudflare, Inc.* (`3:19-cv-01356-VC`).
3. Parallel N.D. Cal. AI/BitTorrent orders: Judge Eumi K. Lee's June 11, 2026 order denying Meta's motion to dismiss in *Strike 3 Holdings, LLC v. Meta Platforms, Inc.* (`5:25-cv-06213-EKL`, Doc. 61) and Judge Araceli Martinez-Olguin's July 20, 2026 order granting final approval of the $1.5 billion shadow-library class settlement in *Bartz v. Anthropic PBC* (`4:24-cv-05417-AMO`, Doc. 673).
4. Controlling appellate precedent: *Cox Communications, Inc. v. Sony Music Entertainment*, 146 S. Ct. 959 (Mar. 25, 2026); *Perfect 10, Inc. v. Amazon.com, Inc.*, 508 F.3d 1146 (9th Cir. 2007); and *VHT, Inc. v. Zillow Group, Inc.*, 918 F.3d 723 (9th Cir. 2019).

---

## Multi-Stage Probability Decomposition

Unlike an early-stage civil suit—where generic settlement base rates typically exceed 65%–70%—*Kadrey v. Meta* sits 3.4 years into litigation on the eve of final summary-judgment briefing (`Dec. 16, 2026` to `Feb. 25, 2027`, `Dkt. 839`), with Meta **already holding partial summary judgment on the core AI-training reproduction claim (`Dkt. 598`) and DMCA claim (`Dkt. 601`)** as well as dismissal with prejudice of all state-law and derivative claims (`Dkt. 56`, `Dkt. 471`). Only Count I (direct BitTorrent distribution) and Count IV (contributory BitTorrent infringement) stand between Meta and a complete Rule 58 defense judgment.

### 1. Pre-Summary-Judgment Settlement (`0.05` → `no-merits-decision`)

Probability of voluntary/stipulated closure before Judge Chhabria rules on the February 25, 2027 cross-motions is low (`~0.05`):
- Opening summary-judgment briefs are due in 15 days (`Dkt. 839`), and expert depositions conclude December 12, 2026 (`Dkt. 887`).
- Boies Schiller Flexner LLP's interim class counsel appointment in *Kadrey* was revoked on October 29, 2026 (`Dkt. 883`), so *Kadrey* counsel cannot currently deliver global class peace without the *Elsevier*, *Hobbs*, and *Sullivan* plaintiffs.
- Meta has strong incentives to seek a summary-judgment win on BitTorrent uploading that it can deploy across six related suits, while *Kadrey* Plaintiffs want either a BitTorrent liability hook or an appealable final judgment unlocking Ninth Circuit review of `Dkt. 598` (`Dkt. 741`, `Dkt. 767`; *Sullivan* Doc. 112 at 1).

### 2. Summary-Judgment Ruling on Counts I and IV (`0.95` reaching ruling)

Conditional on reaching the post-February 2027 summary-judgment order:

#### Branch 2A: Meta Wins Summary Judgment in Full on Both Count I and Count IV (`0.38` unconditional; `~0.40` conditional)
- **Count IV (Contributory Infringement)** is highly vulnerable at summary judgment under *Cox Communications*, 146 S. Ct. at 967, which holds that contributory copyright liability requires **intent** that third parties infringe—shown *only* via active inducement or supplying a service tailored to infringement incapable of substantial noninfringing uses. While Judge Chhabria (*Entrepreneur Media* Doc. 55; `Dkt. 807`) and Judge Lee (*Strike 3* Doc. 61) allowed contributory claims past Rule 12(b)(6), at summary judgment the record reflects that Meta used AWS VPCs and `libtorrent` internally to acquire training data, configured settings (`outgoing_port=1` and connection limits) attempting to curb outbound seeding (`Dkt. 670`), did not promote piracy to third parties, and lacks piece-level logs proving specific third-party downloads of Named Plaintiffs' books.
- **Count I (Direct Distribution under 17 U.S.C. § 106(3))** is closer, but Meta still has a substantial (`~40%`) chance of winning summary judgment here too. Under *Perfect 10*, 508 F.3d at 1162, § 106(3) generally requires "actual dissemination" of copies (subject to *Napster*/*Hotaling* "deemed distribution" debates). Unlike *Strike 3*—where real-time forensic monitors directly captured video pieces uploaded from Meta's IP addresses—Meta's book torrenting occurred in 2022–April 2024 before Plaintiffs knew of it, leaving no real-time packet captures and no per-book outbound `libtorrent` logs (`Dkt. 670`, `Dkt. 727`). Judge Chhabria strictly enforced summary-judgment evidentiary burdens against these Plaintiffs in `Dkt. 598` and `Dkt. 601`.
- If Meta wins summary judgment on both Counts I and IV, zero live claims remain: **`0.37`** proceeds directly to a Rule 58 final judgment for **`defendant`** (enabling Plaintiffs' Ninth Circuit appeal of `Dkt. 598`), with **`0.01`** ending in a pre-judgment stipulated dismissal (`no-merits-decision`).

#### Branch 2B: At Least Count I Survives Summary Judgment (`0.57` unconditional; `~0.60` conditional)
- Survival of at least Count I is slightly favored (`~60%` conditional) for three concrete reasons on the record:
  1. Judge Chhabria expressly noted in *Entrepreneur Media* Doc. 55 (p. 2) that at summary judgment on BitTorrent claims, "circumstantial evidence can sometimes be enough to get to a jury" regarding outbound swarm transfers.
  2. After fact discovery closed and expert reports were served, Judge Chhabria reversed his earlier deferral (`Dkt. 700`) and ordered the *Kadrey* parties on October 29, 2026 to **begin class discovery immediately** (`Dkt. 883`)—a strong signal that he does not view the remaining case as trivially disposable on summary judgment.
  3. If dissemination presents a triable issue, Meta's fair-use defense to *outbound BitTorrent seeding* is very weak: re-uploading verbatim pirated ebooks to anonymous internet peers is non-transformative for recipients and directly undercuts authorized ebook markets, unlike internal LLM training in `Dkt. 598`.

### 3. Post-Summary-Judgment Resolution Conditional on Count I Survival (`0.57` mass)

- **Settlement / Class Settlement (`0.37` unconditional, `~65%` of SJ survivors → `no-merits-decision`)**:
  - *Bartz v. Anthropic PBC* (`4:24-cv-05417-AMO`, Doc. 673) provides the closest empirical template in the same district: after AI training was held fair use on summary judgment while pirated-library claims survived and achieved class certification, statutory-damages exposure ($750–$150,000 per work under 17 U.S.C. § 504(c)) drove a $1.5 billion class settlement, which resolves under this taxonomy as `no-merits-decision` ("final approval of a class settlement").
  - Even if standalone class certification in *Kadrey* faces Rule 23(b)(3) predominance hurdles over individualized piece dissemination or is folded into coordinated class leadership alongside *Elsevier*, *Hobbs*, and *Sullivan* (`Dkt. 883`), Meta faces strong incentives to fold *Kadrey* into a coordinated shadow-library settlement or resolve the individual claims rather than put its chief executive before a San Francisco jury over pirated book torrents.
  - Summing pre-SJ (`0.05`), post-Meta-SJ (`0.01`), and post-SJ-survival (`0.37`) settlement pathways yields **`no-merits-decision = 0.43`**.

- **Post-SJ Merits Judgment (`0.20` unconditional, `~35%` of SJ survivors)**:
  - Why is the post-SJ merits-judgment rate (`~35%`) higher here than in *Bartz*? Because in *Kadrey*, Plaintiffs *lost* the marquee AI-training claim at `Dkt. 598`! If class certification is denied in *Kadrey* (leaving only the Named Plaintiffs' individual statutory damages across several dozen books), Plaintiffs have strong bellwether incentives to reject a modest individual buyout—or stipulate to statutory damages after a summary-judgment liability ruling—specifically to obtain an appealable final judgment and challenge `Dkt. 598` in the Ninth Circuit (*Sullivan* Doc. 112 at 1).
  - Within that `0.20` post-SJ merits slice:
    - **Defense verdict at trial (`0.03` → `defendant`, bringing total `defendant` to `0.40`)**: Jury finds Plaintiffs failed to prove by a preponderance of the evidence that usable copies of Named Plaintiffs' specific books were actually transmitted from Meta's VPCs.
    - **Mixed final judgment (`0.14` → `mixed`)**: Plaintiffs win statutory/actual damages on Count I (at cross-SJ or trial), and the Rule 58 final judgment enters judgment in favor of Plaintiffs on BitTorrent distribution and in favor of Defendant Meta on the LLM-training reproduction claim (`Dkt. 598`), DMCA claim (`Dkt. 601`), dismissed counts (`Dkt. 56`, `Dkt. 471`), and/or Count IV contributory infringement—setting up cross-appeals to the Ninth Circuit.
    - **Plaintiff final judgment (`0.03` → `plaintiff`)**: Plaintiffs prevail on the surviving counts of the operative Fourth Amended Consolidated Complaint (or drop Count IV and win Count I) and the clerk enters a Rule 58 final judgment styled straightforwardly in favor of Plaintiffs on the operative complaint.

---

## Key Uncertainties and Where to Discount This Forecast

1. **Unseen sealed discovery record**: We cannot observe the sealed technical contents of the Fall 2026 expert reports or AWS VPC telemetry produced in discovery (`Dkt. 810`, `Dkt. 887`, `Dkt. 889`). If discovery uncovered concrete logs proving outbound transmission of complete copies of Named Plaintiffs' works, `defendant` (`0.40`) is overstated and `no-merits-decision` / `mixed` should be higher; conversely, if forensic telemetry confirms near-zero outbound transfer from choked `libtorrent` clients, `defendant` should exceed `0.55`.
2. **Near-tie between `no-merits-decision` (`0.43`) and `defendant` (`0.40`)**: While the headline binary (`granted = 0`, `probability = 0.17` vs. `0.83`) is robust across both paths, choosing between settlement (`0.43`) and a summary-judgment defense win (`0.40`) turns on a single close evidentiary call by Judge Chhabria after the February 25, 2027 hearing.
3. **Rule 58 judgment phrasing (`mixed` vs. `plaintiff`)**: Conditional on Plaintiffs winning Count I at trial or cross-summary judgment, `mixed` (`0.14`) vs. `plaintiff` (`0.03`) depends on whether the final judgment expressly recites Meta's prior partial summary-judgment victories (`Dkt. 598`, `Dkt. 601`) and/or Count IV dismissal alongside Plaintiffs' Count I recovery; both labels map to `1` on the scored headline binary.
