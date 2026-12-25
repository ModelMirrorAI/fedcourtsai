# Prediction Rationale — `scotus/9526000919` (`26A919`, *Michelle Adams v. Max Adams*)

## Bottom-line numbers

- **Stage / moment**: `interim` / `arrival` (`evt-motion-disposition`, `mode: forward`).
- **Disposition call**: `granted = 0`, `probability = 0.005` (0.5%), `predicted_disposition = "denied"`.
- **Declared `interim-v3` claims**:
  - `interim-disposition`: `0.005`
  - `response-requested-increment`: `0.015`
  - `referral-increment`: `0.02`
  - `amicus-increment`: `0.01`
- **Declared distribution claim (`order-writers`)**: `Thomas: 0.002`, and `0.0005` each for `Roberts`, `Alito`, `Sotomayor`, `Kagan`, `Gorsuch`, `Kavanaugh`, `Barrett`, and `Jackson`.
- **Stakes (`big_case_score`)**: `0.02` — a private, pro se state-court vexatious-litigant dispute with no institutional stakes or plausible vehicle for Supreme Court review.

## Provisioned record and data-hygiene notes

I anchored on the provisioned baseline snapshot `record/snapshots/2026-12-21.json` (`context.json` `cut_kind: "arrival-position"`, `cut_anchor_index: 0`, `cutoff: "2026-12-21"`), which captures `26A919` immediately upon its opening entry (`"Application (26A919) for a stay, submitted to Justice Thomas"` on December 20, 2026). At this vantage, `signals_observable` is `true`, `band` is `null` (as expected on an interim application docket), `response_requested` is `false`, `referred_to_court` is `false`, `amicus_briefs` is `0`, `bCapitalCase` is `false`, and `LowerCourt` is listed as `"Supreme Court of Florida"` with `LowerCourtCaseNumbers: "(SC2026-1584)"`.

I also read `record/documents/application.txt` alongside `record/documents/documents.json`. Two provenance features in `documents.json` shaped how I used the filing:

1. **`ocr_derived: true`**: The 19-page stay application PDF was scanned and OCR-extracted, with minor character artifacts in headers and stamps, and its self-represented contact blocks were scrubbed (`contact_replacements: 14`, `contact_residuals: 1`). I relied on `application.txt` only for Applicant's legal arguments and procedural narrative, and verified every key lower-court citation, date, and holding against primary opinions on CourtListener.
2. **Paper-only appendix in the Clerk's Office**: The final page of `application.txt` notes that additional material from the filing is available in the Clerk's Office, so the lower-court orders (Appendices A through E) were not attached to the staged PDF. To avoid taking Applicant's characterization of the state-court ruling at face value, I retrieved and read the full text of the underlying September 2, 2026 opinion of the Florida Third District Court of Appeal in *Michelle Adams v. Max Adams*, No. 3D2026-0921 (`opinion_id=11432418` on CourtListener). That lookup materially shifted my assessment downward by exposing major discrepancies between Applicant's framing and what the Florida appellate court actually held.

## Base-rate anchor from `metrics/statpack.md` and `metrics/statpack.json`

In `"The interim docket (applications)"` section of `metrics/statpack.md` (and `interim.terms` in `metrics/statpack.json`), an application docketed in OT2026 (`term: 2026`) is scored against the **finer substantive grant rate pooled over the 10 application-Terms strictly before OT2026** (`2016 <= T <= 2025`):

- OT2025: `19 / 218` (`unparsed: 0`, `finer_unread: 0`)
- OT2024: `18 / 189` (`unparsed: 0`, `finer_unread: 0`)
- OT2023: `17 / 124` (`unparsed: 0`, `finer_unread: 0`)
- OT2022: `9 / 103` (`unparsed: 0`, `finer_unread: 0`)
- OT2021: `17 / 107` (`unparsed: 0`, `finer_unread: 0`)
- OT2020: `27 / 133` (`unparsed: 0`, `finer_unread: 0`)
- OT2019: `13 / 119` (`unparsed: 0`, `finer_unread: 0`)
- OT2018: `14 / 113` (`unparsed: 0`, `finer_unread: 0`)
- OT2017: `13 / 124` (`unparsed: 1`, `finer_unread: 0`)
- OT2016: `9 / 107` (`unparsed: 15`, `finer_unread: 0`)

Summing `finer_granted` and `finer_resolved` across OT2016–OT2025 gives **`156 / 1337 = 11.67%` (`11.7%`)**. Every pooled Term carries `finer_unread = 0` (with minor `unparsed` counts only in OT2016–OT2017), and `1,337` resolved substantive applications clears the pre-registered `50`-case floor (`INTERIM_BASE_RATE_MIN_RESOLVED`). Because this is an `arrival` cell, there is **no per-moment baseline pool** (`moment_request_*` and `moment_response_filed_*` apply only after escalation, though the fact that `94 / 258 = 36.4%` of response-requested applications in OT2016–OT2025 were granted shows that nearly three-fifths of all interim grants pass through a formal response call). I also noted both statpack cautions: the table's escalation-signal counts (`282` response requests, `769` referrals, and `120` amicus dockets across `1,380` substantive applications in OT2016–OT2025) are terminal/right-censored rather than as-at-arrival, and the scored pool is unconditioned on escalation.

Next, in `"Substantive applications by applicant class"` (which pools the same 10 strictly-prior Terms OT2016–OT2025 under `caption-v2`), both the caption rule and my own reading classify `"Michelle Adams"` as `private`, and the docket marks `bCapitalCase: false` (`unmarked`). I leaned directly on the **`private` × `unmarked` cell: `7.0% (63/906)`** (versus the slightly lower `private` × `all` row margin of `6.1% (73/1194)`, which mixes in private capital execution stays at `3.5% (10/288)`). That moves my starting prior from the `11.7%` whole-pool scored anchor down to **`7.0%`**, sitting `11.2` percentage points above my final `0.5%` forecast (`6.5` percentage points of further downward case-specific adjustment from `7.0%`).

## Case-specific adjustments from `7.0%` to `0.5%` (`0.005`)

Four reinforcing factors drive the forecast from the `7.0%` private unmarked base rate down to `0.005`:

1. **Pro se civil state-court posture and corpus priors (`7.0%` → `~1.5%`)**:
   Within the `private` × `unmarked` bucket, the `63` grants over ten Terms are heavily concentrated in counseled institutional, religious-liberty, election, administrative-law, or major commercial emergencies. Unrepresented private civil litigants challenging state-court orders at `arrival` are almost uniformly denied in chambers without response or referral. Corpus retrieval (`uv run fedcourts query --court scotus --era 2020s --limit 15`) confirmed that comparable OT2026 pro se substantive stay applications (`26A857`, `26A859`, `26A861`, `26A890`, `26A891`) all resolved as summary denials with `response_requested: false`, `referred_to_court: false`, and `amicus_briefs: 0`.

2. **Threshold jurisdictional defect under 28 U.S.C. § 1257(a) (`~1.5%` → `~0.6%`)**:
   Under `28 U.S.C. § 1257(a)`, this Court may review only final judgments rendered by "the highest court of a State in which a decision could be had." In *The Florida Star v. B. J. F.*, 491 U.S. 524, 529 n.4 (1989), and the Florida Supreme Court's answer to this Court's certified question in *The Florida Star v. B.J.F.*, 530 So. 2d 286, 288–89 (Fla. 1988) (`opinion_id=1679060`), the Florida Supreme Court held that Article V, Section 3(b)(3) of the Florida Constitution vests it with discretionary subject-matter jurisdiction over **any** Florida District Court of Appeal decision that "expressly addresses a question of law within the four corners of the opinion itself," and explicitly warned that a litigant "still must seek such review in order to proceed to the United States Supreme Court" (`530 So. 2d at 289`). Here, the Third DCA issued a 9-page published opinion establishing points of Florida law (`opinion_id=11432418`), not an unelaborated per curiam affirmance. Applicant invoked the Florida Supreme Court's discretionary jurisdiction (`No. SC2026-1584`, the very docket listed on the SCOTUS snapshot), filed her jurisdictional brief on November 20, 2026, and then **voluntarily dismissed `SC2026-1584` on December 16, 2026** before the Florida Supreme Court ruled (`application.txt`, at 4, 11). Voluntarily abandoning state supreme court review creates an obvious § 1257(a) finality and exhaustion bar that independently forecloses a "reasonable probability" of certiorari under *Hollingsworth v. Perry*, 558 U.S. 183, 190 (2010).

3. **Collapse of the merits and vehicle claims against the Third DCA's actual opinion (`~0.6%` → `0.005`)**:
   Reading Chief Judge Scales's opinion in *Michelle Adams v. Max Adams*, No. 3D26-0921 (Fla. 3d DCA Sept. 2, 2026) (`opinion_id=11432418`) refutes each of Applicant's three substantive theories:
   - *Post-dismissal collateral jurisdiction*: Max Adams filed his sanctions motion **before** Applicant voluntarily dismissed her circuit-court suit (`opinion_id=11432418`, at 1–2 & n.2, citing *Steinberg ex rel. Fiesta Homeowners Ass'n v. Cudak*, 429 So. 3d 21, 24 (Fla. 4th DCA 2026)). Whether a Florida trial court retains collateral jurisdiction over a pre-dismissal sanctions motion after a Rule 1.420(a)(1) voluntary dismissal is an adequate and independent question of Florida procedural law — and it matches federal law under *Cooter & Gell v. Hartmarx Corp.*, 496 U.S. 384, 395–98 (1990).
   - *Statutory threshold and `Applegate`*: Applicant argues that the Third DCA miscounted five prior actions under `Fla. Stat. § 68.093(2)(c)1.` and improperly invoked *Applegate v. Barnett Bank of Tallahassee* to excuse an absent transcript. In reality, the Third DCA did not rely on `§ 68.093(2)(c)1.` or cite *Applegate* at all; it affirmed under **`§ 68.093(2)(c)4.`** (repeatedly filing unmeritorious pleadings and engaging in frivolous delay tactics), pointing to the trial court's detailed recitation of her abusive filings, baseless judicial-disqualification motions, and defiance of court orders across state and federal litigation (`opinion_id=11432418`, at 3 & n.3).
   - *Procedural due process and court access*: On de novo review, the Third DCA rejected Applicant's *State v. Spencer* show-cause argument because (i) both the title and body of Respondent's motion expressly requested statutory and inherent-authority pro se filing restrictions, (ii) Applicant filed a written opposition, and (iii) the trial court held a noticed April 10, 2026 hearing that **Applicant refused to attend despite proper notice** (`opinion_id=11432418`, at 2 n.1, 6–7). Nor is she completely barred from the courts: footnotes 4 and 5 confirm she may submit paper prefiling motions for leave of court under `§ 68.093(4)` and `Fla. R. Gen. Prac. & Jud. Admin. 2.525(c)(1)(E)` (`opinion_id=11432418`, at 4 n.4, 6 n.5) and may appear through Florida Bar counsel in pending Eleventh Judicial Circuit cases.

4. **Equities and lack of emergency irreparable harm**:
   The sanctions order entered on April 14, 2026 and was affirmed on September 2, 2026. Waiting over eight months from the trial order — and manufacturing her own procedural posture by voluntarily dismissing her Florida Supreme Court petition four days before filing here — negates equitable urgency. Leaving `0.005` rather than `0.001` accounts only for extreme tail possibilities (such as a narrow administrative or procedural order).

## Ladder increments and `order-writers` rationale

- **`response-requested-increment = 0.015`**: With a facial § 1257(a) exhaustion defect and pro se family/civil sanctions facts, Justice Thomas has virtually no reason to put Respondent to the expense of a response. I price this at `1.5%` (well below the ~20.4% ten-Term unconditioned share across all substantive applications, and strictly above `0.005` because almost any conceivable grant would follow a response call).
- **`referral-increment = 0.02`**: Circuit Justices routinely deny unmeritorious pro se civil stay applications alone in chambers without troubling the Conference (0/5 referrals in the recent December 2026 pro se applications returned by `fedcourts query`). I assign `2.0%` for the small chance Justice Thomas refers the application for full-Court denial rather than signing the denial himself.
- **`amicus-increment = 0.01`**: The dispute is purely private (`Michelle Adams v. Max Adams`) and likely to be denied within days of docketing without a response request, leaving almost no window or constituency for an `amicus curiae` submission (`1.0%`).
- **`order-writers`**: In-chambers denials by a single Circuit Justice and routine full-Court application denials almost never carry separate opinions. Justice Thomas receives `0.002` as the Circuit Justice acting on the application; each of the other eight sitting Justices (`Roberts`, `Alito`, `Sotomayor`, `Kagan`, `Gorsuch`, `Kavanaugh`, `Barrett`, `Jackson`) receives `0.0005`, bounded by the `0.02` referral probability times a `<3%` conditional chance of writing separately if referred.

## Uncertainties and where to discount this forecast

1. **Unseen paper appendix**: Because Appendices A–E reside only in paper form in the Clerk's Office, I have not seen the Miami-Dade Circuit Court's April 14, 2026 order verbatim or the December 16, 2026 Florida Supreme Court dismissal order in `SC2026-1584`. If the Florida Supreme Court entered an order dismissing `SC2026-1584` for lack of jurisdiction rather than merely accepting a voluntary dismissal, the § 1257(a) barrier would soften, though the merits and vehicle flaws visible in the Third DCA opinion would still be fatal.
2. **Same-day post-anchor docket activity**: Under `cut_kind: "arrival-position"`, entries later than the opening entry are outside the provisioned snapshot. Because I intentionally avoided querying the live `supremecourt.gov` docket so as not to risk encountering an early disposition, my escalation increments price forward purely from the arrival entry.
