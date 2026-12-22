# Predictor Rationale — No. 26A890 (`evt-motion-disposition`)

## Summary of Assigned Probabilities

- **Top-level `probability` / `claims["interim-disposition"]`:** `0.002` (`granted = 0`, `predicted_disposition = "denied"`)
- **`claims["response-requested-increment"]`:** `0.012`
- **`claims["referral-increment"]`:** `0.025`
- **`claims["amicus-increment"]`:** `0.005`
- **`claim_distributions["order-writers"]`:** `0.002` each on `Kagan`, `Thomas`, and `Gorsuch`; `0.001` each on `Roberts`, `Alito`, `Sotomayor`, `Kavanaugh`, `Barrett`, and `Jackson`
- **`big_case_score`:** `0.03`

## Base-Rate Anchor and Pool Arithmetic

This cell forecasts an OT2026 interim stay application (`26A890`, `term: 2026`) at `moment: arrival` (`cut_kind: "arrival-position"`, `cut_anchor_index: 0`). In `record/context.json`, `band` is `null` (as expected for an interim application), and the observed escalation-ladder state at arrival (`signals_observable: true`) is `response_requested: false`, `referred_to_court: false`, and `amicus_briefs: 0`.

I read the **"The interim docket (applications)"** section of `metrics/statpack.md` alongside the exact per-Term rows in `metrics/statpack.json`. Note on caption version: `metrics/statpack.md` already carries the current scored-baseline caption (*"The rows below ground the interim stage's scored base rate..."*) rather than an older descriptive-only caption.

Because `26A890` precedes the OT2027 transition to the three-Term `wide_finer_*` rule, its registered scored yardstick is the unweighted pooled grant rate over `finer_granted / finer_resolved` across the ten application-Terms strictly before OT2026 (`OT2016–OT2025`, i.e., `2016 <= T < 2026`):

- **10-Term pooled `finer_granted`:** `156`
- **10-Term pooled `finer_resolved`:** `1337` (moot dismissals excluded; partial grants counted as granted)
- **`finer_unread`:** `0` in every one of the ten pooled Terms (`unparsed = 16` across the ten Terms: `15` in OT2016, `1` in OT2017, and `0` across OT2018–OT2025)
- **Scored pooled base rate:** `156 / 1337 = 11.67%` (`11.7%` in `statpack.md`), clearing `INTERIM_BASE_RATE_MIN_RESOLVED = 50` by a wide margin.

Because this is an `arrival` cell, there is no narrower per-moment pool (`moment_request_*`, `94 / 258 = 36.43%` over OT2016–OT2025, applies only to `response-requested` cells). I also keep in view the statpack's two structural cautions: (1) the section's escalation-signal counts (`response_requested = 282`, `referred_to_court = 769`, `with_amicus = 120` over `1380` substantive applications in OT2016–OT2025) are terminal/right-censored counts over the slice rather than as-at-arrival rates, and (2) the full substantive pool (`11.7%`) mixes high-grant institutional emergency applications with routine denials, whereas predicted cells sit wherever the reserve/salience selector picked them.

Next, I read the statpack's **"Substantive applications by applicant class"** table (`caption-v2` rule over the same OT2016–OT2025 `finer_*` pool). Here the caption (*In Re Dependency of M.R.*, with self-represented private petitioners Richard Rynn, et al.) and the substantive applicant identity agree completely: the applicants are **`private`** and **`unmarked`** (`bCapitalCase: false` in `2026-11-24.json`). In `statpack.md`:

- **`private`, `unmarked` cell:** `7.0% (63/906)` — well above the 50-case floor
- **`private` row margin (pooling capital and unmarked):** `6.1% (73/1194)`
- **`unmarked` column margin (pooling federal `58.9% [56/95]`, state `10.1% [7/69]`, and private `7.0% [63/906]`):** `12.3% (126/1021)`

I lean directly on the `private, unmarked` cell (`7.0%`, `63/906`) rather than the `unmarked` column margin (which is pulled upward by federal government stays) or the `private` row margin (which mixes in capital-prisoner execution stays at `3.5%`, `10/288`), while keeping in mind that the cell's Brier/log skill is still evaluated against the overall `156/1337` (`11.67%`) benchmark.

## Case-Specific Adjustments From `7.0%` Down to `0.002` (`0.2%`)

Within the `private, unmarked` bucket (`63/906`), grants are overwhelmingly concentrated in represented challenges to live injunctions, election rules, religious-liberty restrictions, or major federal regulatory actions that trigger a response call and full-Court referral (consistent with the corpus query over granted OT2026 applications prior to November 23, 2026, such as `26A560`, `26A512`, and `26A476`, all of which involved federal or state institutional applicants, full-Court referrals, responses, and amicus filings). Five features of the provisioned record push `P(grant)` down sharply from `7.0%` to `0.002`:

1. **Zero arrival signals and pro se posture without a docketed respondent:** `2026-11-24.json` shows a single November 23, 2026 entry submitting `26A890` to Justice Kagan, pro se applicants, and no respondent or respondent counsel listed on the docket.
2. **Severe 28 U.S.C. § 1257(a) finality and cross-docket defects:** While the SCOTUS docket identifies Arizona Supreme Court No. `CV-26-0207-PR` as the case below, `application.txt` primarily seeks to stay the October 7, 2026 sua sponte notice order in `CV-25-0348-PR` and the October 21 and November 4, 2026 orders in `M-26-0035` (*In re: Richard Rynn*). Appendices C, D, and E confirm that those orders imposed **no sanction or filing restriction**; they merely gave formal notice of preliminary findings regarding repetitive filings across thirteen state and federal proceedings and extended the deadline to November 20, 2026 for 35-page responses. Under § 1257(a) and *Cox Broadcasting Corp. v. Cohn*, 420 U.S. 469 (1975), an open state-court show-cause proceeding lacks finality for certiorari review.
3. **Adequate and independent state-law bars in `CV-26-0207-PR`:** Appendix A (the October 30, 2026 denial of review in `CV-26-0207-PR`) leaves undisturbed Appendix B (the Arizona Court of Appeals' June 2, 2026 unpublished memorandum decision in `1 CA-JV 25-0126`). That decision rests on two independent Arizona state-law procedural bars: (a) mootness, because the 2017 juvenile dependency (*JD201780028*) was dismissed in July 2018 and the child turned 18 in 2019, and (b) untimeliness and failure to meet Rule 60 standards nearly seven years after dismissal.
4. **Doctrinal weakness under *Hollingsworth* and *Nelson*:** Applicants rely heavily on *Nelson v. Adams USA, Inc.*, 529 U.S. 460 (2000), but *Nelson* turned on imposing personal liability simultaneously with an amended judgment *without* prior notice or an opportunity to respond. Providing formal notice and 35-page response rights in `M-26-0035` before deciding whether to impose prospective appellate pre-filing screening satisfies, rather than violates, procedural due process.
5. **No stayable decree or cognizable irreparable harm:** Neither a denial of discretionary review in an eight-year-closed juvenile dependency docket nor a pending show-cause docket whose November 20, 2026 response date already passed prior to submission creates an active decree that a § 2101(f) stay could meaningfully suspend.

I retain `0.002` rather than `0.000` solely to respect proper-scoring tail discipline against unforeseen administrative or clerical anomalies.

## Calibration of Increment Claims, `order-writers`, and `big_case_score`

- **`response-requested-increment` (`0.012`):** Across OT2016–OT2025, `20.4%` (`282/1380`) of substantive applications drew a response request (`14.8%`, `21/142`, in OT2026 to date), heavily skewed toward governmental and represented emergency filings. For a pro se collateral application with no opposing counsel on the docket and facial finality/mootness bars, a response call is very unlikely (~1.2%, accounting only for rare administrative/clerk requests).
- **`referral-increment` (`0.025`):** Across OT2016–OT2025, `55.7%` (`769/1380`) of substantive applications were referred to the full Court (`31.7%`, `45/142`, in OT2026). Referral strictly bounds grant probability from above and occasionally occurs even on summary denials without a response request, but Circuit Justices overwhelmingly deny unrepresented non-capital applications with facial jurisdictional defects in chambers without troubling the full Conference. I place referral at `2.5%`, roughly double the response-request hazard.
- **`amicus-increment` (`0.005`):** Across OT2016–OT2025, `8.7%` (`120/1380`) of substantive applications drew at least one amicus entry. Counting both Latin-form `amicus curiae` entries and English-form `"Amicus brief of X submitted."` entries, an individual family's pro se collateral stay application with no organizational involvement and a short expected chambers lifespan has near-zero chance (`0.5%`) of attracting third-party submissions.
- **`order-writers` (`0.001`–`0.002` per Justice):** Standard chambers stay denials carry no authored opinion or separate statement. I assign `0.002` to Justice Kagan (as Circuit Justice) and to Justices Thomas and Gorsuch (higher general separate-writing rates on procedural orders), and `0.001` to the remaining six Justices.
- **`big_case_score` (`0.03`):** Scoring stakes *if decided* independently of grant odds, the case involves a fact-specific pro se dispute over a long-closed family dependency record and single-litigant state appellate filing restrictions, with negligible broader legal or public salience.

## Input Quality and Uncertainties

Both provisioned record files were complete and readable: `2026-11-24.json` cleanly captures the arrival submission entry, and `application.txt` (`81` pages, `empty_text: false`, `truncated: false`) contains the full stay application plus Appendices A–F (all five relevant 2026 Arizona Supreme Court and Court of Appeals orders). Because `application.txt` is OCR-derived (`ocr_derived: true`, with a non-substantive PDF page-number gap note in `documents.json`), minor character-level OCR noise appears in case numbers and citations, which cross-checks cleanly across the body and appended orders. The only minor factual uncertainty is what transpired in `M-26-0035` immediately after the November 20, 2026 state-court response deadline; however, because no final state-court judgment in `M-26-0035` is before the Court on `26A890`, that uncertainty does not materially shift the Supreme Court's denial probability.
