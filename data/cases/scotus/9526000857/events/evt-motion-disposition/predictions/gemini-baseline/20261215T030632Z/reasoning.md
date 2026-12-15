# Predictor Rationale (`scotus/9526000857` — `evt-motion-disposition`)

## Call Summary

- **Top-level forecast:** `granted = 0`, `predicted_disposition = "denied"`, **`probability = 0.003`** (`0.3%`).
- **Declared `interim-v3` claims:**
  - `interim-disposition`: `0.003`
  - `response-requested-increment`: `0.015`
  - `referral-increment`: `0.03`
  - `amicus-increment`: `0.005`
- **Declared `order-writers` distribution:** `Jackson: 0.002`; `Thomas, Alito, Sotomayor, Gorsuch: 0.001` each; `Roberts, Kagan, Kavanaugh, Barrett: 0.0005` each.
- **Stakes (`big_case_score`):** `0.02`.

## Inputs Read and Record Notes

I read the provisioned snapshot `data/cases/scotus/9526000857/record/snapshots/2026-11-22.json`, `record/context.json`, `record/documents/documents.json`, and the full 23-page provisioned filing `record/documents/application.txt` (`truncated: false`, `empty_text: false`, `contact_scrubbed: true`). Because `documents.json` marks `application.txt` as `ocr_derived: true` (scanned paper filing with minor OCR artifacts, such as reading the cover's date stamp imperfectly while internal dates and appendices clearly situate the filing in November 2026), I cross-checked the underlying lower-court decisions referenced in the filing via the CourtListener MCP server:

1. **Massachusetts Supreme Judicial Court (*Pidge v. The Governor*, 498 Mass. 1012, Oct. 22, 2026; CourtListener `cluster_id: 11042996`):** Confirmed the exact slip opinion reproduced in Appendix A of `application.txt`, consolidating `SJC-13894`, `SJC-13902`, and `SJC-13905` (noting that `LowerCourtCaseNumbers` on the SCOTUS docket snapshot prints `SJC-13984`, a digit transposition of `SJC-13894`). Note also that Appendix A of the scanned PDF includes an SJC public docket printout carrying a footer timestamp of `11/30/2026` even though the SCOTUS docket dates the submission entry to `Nov 21 2026` (and the file URL reflects Clerk scanning/posting on `2026-12-14`); in `forward` mode this is normal paper-docketing lag rather than post-outcome leakage, and the SJC printout shows the state dockets closed on `11/19/2026` with no subsequent activity.
2. **U.S. District Court for the District of Massachusetts (*Pidge v. Healey*, No. `1:24-cv-11698-NMG`, `docket_id: 68910765`):** Confirmed that Applicant's prior federal suit against Governor Healey and other officials—one of the two federal decisions Applicant later asked the Massachusetts SJC to vacate under G.L. c. 211, § 3—saw an emergency summary-judgment/injunction motion denied on December 11, 2024 (for failure to satisfy Fed. R. Civ. P. 56(a) and 65(d)(1)(C), lack of likelihood of success, and *Rooker-Feldman* lack of jurisdiction over state eviction judgments under *Exxon Mobil Corp. v. Saudi Basic Industries Corp.*, 544 U.S. 280 (2005)) and was dismissed on February 20, 2025.

## Base-Rate Anchoring (`metrics/statpack.md` and `metrics/statpack.json`)

This is an **interim-stage** cell (`stage: interim`, `moment: arrival`) for an OT2026 application (`26A857`), with `band: null` in `context.json`. Per the interim anchoring rules, I do not use any cert salience band. Instead, I compute the strictly-prior 10-Term interim pool (`2016 <= T < 2026`, i.e., `OT2016`–`OT2025`) from the per-Term `finer_granted` / `finer_resolved` counts in the statpack's interim section (`finer_unread = 0` in every pooled Term):

- **Scored 10-Term interim baseline (`OT2016`–`OT2025`, all substantive resolved applications, finer reading):**
  - `finer_granted = 19 + 18 + 17 + 9 + 17 + 27 + 13 + 14 + 13 + 9 = 156`
  - `finer_resolved = 218 + 189 + 124 + 103 + 107 + 133 + 119 + 113 + 124 + 107 = 1,337`
  - **Baseline grant rate = `156 / 1,337 = 11.67%` (`11.7%`)**, well above the 50-case `INTERIM_BASE_RATE_MIN_RESOLVED` floor.
- **Applicant-class cut (`Substantive applications by applicant class`, `caption-v2`, `OT2016`–`OT2025`):**
  - The caption `"Janet Pidge, Applicant"` places this filing cleanly in **`private`** and **`unmarked`** (`bCapitalCase: false`), matching both the caption rule and the substantive reality.
  - Leaning on the exact **`private` × `unmarked` cell (`63 / 906 = 7.0%`)** rather than the overall `11.7%` pool (which is pulled up by `federal` at `46/65 = 70.8%` and `state` at `37/78 = 47.4%`) or the `private` row margin (`73 / 1,194 = 6.1%`, which blends in `10 / 288 = 3.5%` private capital applications) cuts the starting rate nearly in half, from `11.7%` to **`7.0%`**.

## Adjustments from the `7.0%` (`63/906`) `private, unmarked` Rate

From `7.0%`, four strong case-specific features drive the probability down by more than an order of magnitude to **`0.003` (`0.3%`)**:

1. **Unescalated arrival posture and *pro se* / IFP civil filing profile.** The `63 / 906` (`7.0%`) `private, unmarked` pool is unconditional on the escalation ladder and includes high-profile represented emergency applications challenging federal appellate injunctions (religious-liberty, regulatory, election, and commercial stays) where the Circuit Justice requests a response (`282 / 1,380 = 20.4%` of substantive applications across `OT2016`–`OT2025`, with `94 / 258 = 36.4%` granted at the `moment_request` cut in `statpack.json`). By contrast, an unrepresented, indigent individual civil application arriving with zero amici, no requested response, and no lower-court dissent sits in the lowest-grant tail of the `private, unmarked` cell.
2. **Adequate and independent state procedural bar under 28 U.S.C. § 1257(a).** The SJC dismissed all three consolidated appeals (`SJC-13894`, `SJC-13902`, `SJC-13905`) because Applicant failed to file certificates of service showing service on each of the 27 respondents under Mass. R. A. P. 13 despite repeated extensions through June 12, 2026. A routine, neutral state appellate service rule applied after two extensions is a classic adequate and independent state procedural ground barring Supreme Court review on certiorari, defeating the first two prongs of *Hollingsworth v. Perry*, 558 U.S. 183, 190 (2010).
3. **Jurisdictionally untenable underlying superintendence ask.** Even on the SJC's alternative state-law holding under Mass. Gen. Laws c. 211, § 3, Applicant had asked a state supreme court single justice to vacate **two federal court decisions** (including `D. Mass. No. 1:24-cv-11698-NMG`), collaterally vacate a state Housing Court judgment outside ordinary Appeals Court review, and order 27 federal, state, and municipal officials to pay a monetary settlement. As the SJC tersely noted, a state court has no power to grant relief from federal court decisions. Nor do *Boddie v. Connecticut*, 401 U.S. 371 (1971) (filing fees where the State monopolizes marriage dissolution), or *Caperton v. A.T. Massey Coal Co.*, 556 U.S. 868 (2009) (extreme campaign-expenditure recusal), create any plausible federal split on these facts (*cf. United States v. Kras*, 409 U.S. 434 (1973); *Ortwein v. Schwab*, 410 U.S. 656 (1973)).
4. **Extraordinary original-injunction posture and vehicle mismatch.** Staying the SJC's dismissal of a G.L. c. 211, § 3 procedural appeal would not stay any identified Housing Court execution—no private landlord or specific Housing Court eviction docket is party to `26A857`. Applicant is therefore asking for an affirmative All Writs Act injunction against state officials, which requires an "indisputably clear" right to relief (*Respect Maine PAC v. McKee*, 562 U.S. 996 (2010)).

I stop at `0.003` rather than `0.000` only to respect proper Brier calibration against irreducible administrative or partial-order edge cases.

## Rationale for Escalation Increments, `order-writers`, and `big_case_score`

- **`response-requested-increment` (`0.015`):** Given the dispositive state procedural ground visible in Applicant's own attached SJC slip opinion (`498 Mass. 1012`), Justice Jackson's chambers has almost no reason to burden 27 federal, state, and municipal respondents with an emergency response order; I retain a `1.5%` allowance solely for occasional cautious chambers calls when an emergency filing alleges imminent housing loss.
- **`referral-increment` (`0.03`):** While roughly half of substantive applications overall are referred (`769 / 1,380 = 55.7%` in `OT2016`–`OT2025`; `107 / 227 = 47.1%` in `OT2025`), referrals cluster heavily in capital stays and represented applications that drew a response (e.g., corpus priors `26A512` *Scanlan v. Coalition for Open Democracy* and `26A560` *Mullin v. Friends of the Ruidosa Church*). Routine *pro se* non-capital civil applications are overwhelmingly denied by the Circuit Justice alone; `3.0%` prices the ~`1.5%` path following a requested response plus a ~`1.5%` chance of direct courtesy referral for full-Court denial.
- **`amicus-increment` (`0.005`):** With no organized counsel, public publicity, or institutional issue group tracking an individual state-court service dismissal, an amicus submission before disposition is extraordinarily unlikely (`0.5%`).
- **`order-writers`:** Even referred denials almost never produce separate writings on a *pro se* state procedural dismissal, and single-Justice in-chambers opinions have practically vanished from modern practice. Justice Jackson gets `0.002` as the assigned First Circuit Justice; Justices who more frequently note separate views on orders (`Thomas`, `Alito`, `Sotomayor`, `Gorsuch`) get `0.001`; the remaining four (`Roberts`, `Kagan`, `Kavanaugh`, `Barrett`) get `0.0005`.
- **`big_case_score` (`0.02`):** Scored strictly on stakes/significance conditional on decision rather than grant odds, the case involves an individual litigant's compliance with Massachusetts appellate service rules in an irregular superintendence petition, with negligible doctrinal, economic, or national policy footprint.

## Uncertainties and Where to Discount This Forecast

- My primary uncertainty is purely **procedural routing inside the First Circuit Justice's chambers**—specifically whether Justice Jackson's chambers ever refers a small fraction of *pro se* emergency stay applications to Conference rather than denying them single-handed (`referral-increment = 0.03`), though either path produces the same `denied` disposition.
- Because `26A857` is a non-mootness-conditioned forecast (`P(grant | not dismissed or denied as moot)`), if an underlying housing event mooted the application and the Court explicitly dismissed it as moot, the cell would leave the scored disposition set rather than score as a denial; following the contract, I have not discounted `0.003` for mootness.
