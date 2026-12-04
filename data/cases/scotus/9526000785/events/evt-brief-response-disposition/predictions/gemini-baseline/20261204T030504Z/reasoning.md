# Rationale for Forecast — *Nidal Malik Hasan v. Colonel Andrew Sergent* (No. 26A785)

## Summary of Forecast Numbers

- **Top-level / `interim-disposition`:** `probability = 0.08`, `granted = 0`, `predicted_disposition = "denied"`
- **Escalation-ladder increments (`interim-v3`):**
  - `response-requested-increment`: `0.01`
  - `referral-increment`: `0.97`
  - `amicus-increment`: `0.15`
- **`order-writers` (`claim_distributions`):** `Sotomayor: 0.22`, `Jackson: 0.15`, `Gorsuch: 0.04`, `Kavanaugh: 0.04`, `Thomas: 0.03`, `Alito: 0.03`, `Kagan: 0.03`, `Barrett: 0.02`, `Roberts: 0.01`
- **`big_case_score`:** `0.85`

---

## 1. Base-Rate Anchoring (`metrics/statpack.md` and `metrics/statpack.json`)

For an OT2026 interim application (`term: 2026` in `record/context.json`, docket `26A785`), the scored yardstick in `metrics/statpack.md` (*The interim docket (applications)*) and `metrics/statpack.json` pools `finer_granted / finer_resolved` over the ten strictly prior application-Terms (`OT2016–OT2025`, `2016 <= T < 2026`). Across those ten Terms, `finer_unread` is `0` in every Term (note `unparsed = 1` in OT2017 and `15` in OT2016), and the pool totals **`156 / 1,337 = 11.67%` (`11.7%`)**, well above the 50-resolved floor.

Within that exact same ten-Term `finer_*` pool, however, the *Substantive applications by applicant class* sub-table (`caption-v2` rule) demonstrates an order-of-magnitude split across applicant classes:

- **`federal`:** `39 / 57 = 68.4%` (`unmarked`), `7 / 8 = 87.5%` (`capital`, `n < 10`)
- **`state`:** `24 / 58 = 41.4%` (`unmarked`), `13 / 20 = 65.0%` (`capital`)
- **`private`:** `63 / 906 = 7.0%` (`unmarked`), **`10 / 288 = 3.47%` (`3.5%`, `capital`)**

Here, both the caption rule (`"Nidal Malik Hasan, Applicant"`) and substantive reality place this cell squarely in **`private` × `capital`** (`bCapitalCase: true`, `26A785 *** CAPITAL CASE ***`), so I treat the **`3.5%` (`10/288`)** `private | capital` cut (`n = 288`) as the primary structural starting point rather than the `11.7%` pooled margin (which is heavily pulled upward by federal Solicitor General and state Attorney General stay/injunction applications).

I also cross-checked why this cell's `moment: response-filed` posture does not move the prior up toward the unsplit `moment_response_filed` rate in `statpack.json` (`115 / 339 = 33.9%` across all applicant classes over OT2016–OT2025):
1. `record/context.json` freezes **`response_requested: false`**. Neither Justice Gorsuch nor the Court called for a response; Solicitor General Sauer filed an opposition brief at 8:38 a.m. the morning after the late-night December 2 application, following standard Department of Justice / state AG capital execution-week practice.
2. Corpus retrieval (`uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 20`) confirmed that in recent OT2026 private capital stay applications (`26A686`, `26A716`, `26A753`, `26A762`, `26A776`), respondents routinely file oppositions without `response_requested: true`, and all five were referred to the full Court (`referred_to_court: true`) and denied (`amicus_briefs: 0`). Thus, conditional on a `private | capital` stay application reaching `response-filed` with `response_requested: false`, the pre-merits baseline is roughly **`4.0%–4.5%`**.

---

## 2. Case-Specific Adjustments from the Record and Retrieved Lower-Court Orders

All three Supreme Court filings (`application.txt`, `application-response.txt`, and `application-reply.txt`) were provisioned with complete text (`empty_text: false`, `ocr_derived: false`, `paper_only_filings: false`). Because `application.txt` did not carry the separately bound lower-court appendix, I retrieved both lower-court orders directly via the CourtListener MCP server from RECAP (`Hasan v. Sergent`, D. Kan. No. `5:26-cv-03460`, Doc. 23, Judge Anthony W. Mattivi's 23-page November 30, 2026 stay order, `recap_document_id: 503236627`; and 10th Cir. No. `26-3250`, Doc. 17 / D. Kan. Doc. 30, the 6-page December 2, 2026 per curiam vacatur order by Chief Judge Holmes, Judge Tymkovich, and Judge McHugh, `recap_document_id: 503590669`) and verified that both match the orders described in the parties' Supreme Court briefs.

### Factors Pushing Upward (from ~4.5% to ~13–15% before countervailing merits barriers)

1. **Zero Prior Article III Habeas Review & First U.S. Military Execution Since 1961:** Unlike the vast majority of the 288 `private | capital` applications in the statpack (successive habeas or eleventh-hour § 1983 method-of-execution suits following completed first federal habeas review), Hasan has had **no Article III collateral review at all**. Under *Lonchar v. Thomas*, 517 U.S. 314, 320, 324 (1996), and *McFarland v. Scott*, 512 U.S. 849, 858–59 (1994), executing a capital prisoner before a first federal habeas petition can be prepared and adjudicated raises acute Great Writ concerns.
2. **Government Estoppel / Contradiction in *Hennis v. Curtis* and the 62-Day Warrant:** As Judge Mattivi documented in his stay order, the Government stipulated in *Hennis v. Curtis*, No. 25-3207-DDC (D. Kan. Oct. 2025), in the same district court a year ago, that a military capital prisoner's habeas action *"cannot move forward until and unless"* the President approves the sentence under 10 U.S.C. § 857(a)(3). President Trump approved Hasan's sentence on October 2, 2026 (notified October 5 without counsel present, despite Army Reg. 190-55), and the Army set the execution just **62 days later**—a window in which newly appointed habeas counsel still did not even possess the multi-thousand-page court-martial record of trial.

### Factors Pushing Back Downward (bringing final `probability` to `0.08`)

1. **Textual Inapplicability of *McFarland*'s Statutory Foundations & *Dunn v. McNabb*:** Both 28 U.S.C. § 2251(a)(3) (expressly limited to `"State court"` proceedings and `"State prisoner[s]"`, and capped at 90 days) and 18 U.S.C. § 3599(a)(2) (expressly limited to `"section 2254 or 2255"`) omit military prisoners proceeding under 28 U.S.C. § 2241. Even Judge Mattivi agreed that stay power here rests solely on the All Writs Act, 28 U.S.C. § 1651(a). On a textualist Court—and where Justice Thomas authored the *McFarland* dissent—the Tenth Circuit's reliance on *Dunn v. McNabb*, 583 U.S. 941, 941 (2017) (*"The All Writs Act does not excuse a court from making these [Nken stay] findings,"* including a significant possibility of merits success), is doctrinally formidable.
2. **Unanimous Cross-Ideological Vacatur Below & Still No Filed Habeas Petition:** Chief Judge Holmes, Judge Tymkovich, and Judge McHugh (an Obama appointee) vacated Judge Mattivi's stay **3–0** within forty-eight hours. Moreover, Hasan waited fifty days after learning of Presidential approval on October 5 before filing a bare stay motion on November 24, and even with ACLU Capital Punishment Project counsel has still filed no § 2241 petition at all (distinguishing *Lonchar*, where a formal first petition was on file).
3. **Extreme Narrowing Under *Burns v. Wilson* and Fatal Merits Flaws on Both Previewed Claims:** Under *Burns v. Wilson*, 346 U.S. 137 (1953), and *Santucci v. Commandant*, 66 F.4th 844 (10th Cir. 2023), an Article III court cannot revisit claims given full and fair consideration by ACCA and CAAF (which adjudicated 49 assignments of error over 11 years in *United States v. Hasan*, 84 M.J. 181 (C.A.A.F. 2024), *cert. denied*, 145 S. Ct. 1470 (2025)), while unraised trial claims are defaulted following Hasan's pro se trial where he admitted shooting 44 service members and civilians (killing 13) and presented no defense or mitigation. Claim 1 ("defense of the Taliban") was rejected by CAAF and deemed patently frivolous by both courts below. Claim 2 (unlawful command influence / religious animus in Presidential sentence approval and firing-squad selection) collides squarely with *Trump v. Hawaii*, 585 U.S. 667, 702–10 (2018) (extrinsic remarks do not invalidate a facially neutral core Article II act plausibly tied to legitimate aims), *Ohio Adult Parole Authority v. Woodard*, 523 U.S. 272 (1998), and *Nance v. Ward*, 597 U.S. 159 (2022). Both the SG and Judge Mattivi also noted *Gray v. Sergent*, where a 2008 pre-petition military stay produced an **eighteen-year** delay before habeas denial in November 2026—an equitable counterweight likely decisive for the Court's conservative majority.
4. **Vote Path:** Securing five votes requires adding at least two of {Roberts, Gorsuch, Kavanaugh, Barrett} to {Sotomayor, Kagan, Jackson}. While there is an ~8% tail chance that two institutionalist conservatives vote for a short, cabined stay (`granted-in-part` or conditional grant) to avoid carrying out the first military execution in 65 years with zero Article III review on a 62-day warrant, the 3–0 cross-ideological Tenth Circuit vacatur and absence of any viable § 2241 merits claim make a 6–3 (or 5–4) denial far likelier (`0.92`).

---

## 3. Rationale for Auxiliary Claims and `big_case_score`

- **`response-requested-increment = 0.01`:** `response_requested` is `false`, the sole Respondent has already filed a full opposition, and Applicant has already replied. Only an extraordinary supplemental-question order (~1%) could trigger this rung before Saturday's execution.
- **`referral-increment = 0.97`:** `referred_to_court` is currently `false` on `2026-12-04.json`, but active-warrant capital stay applications are almost universally referred by the Circuit Justice to the full Court upon disposition (5/5 in recent OT2026 capital stay priors in the corpus), leaving ~3% only for pre-referral mootness/reprieve or rare single-Justice action.
- **`amicus-increment = 0.15`:** `amicus_briefs` is `0` with ~36 hours until execution and briefing closed; most execution-week dockets draw zero amici, though the historic stakes (first military execution since 1961) create a ~15% chance of an emergency amicus submission by military-law scholars or defense organizations.
- **`order-writers`:** Even under time pressure, the structural "first execution without any Article III habeas review + *Hennis* estoppel" issue gives Justice Sotomayor (`0.22`) and Justice Jackson (`0.15`) substantial probabilities of authoring a short dissent from denial, while the remaining Justices write far more rarely on execution-eve denials (`0.01–0.04`).
- **`big_case_score = 0.85`:** Regardless of the low grant probability, the Fort Hood massacre, Presidential capital approval, firing-squad protocol, and the first scheduled U.S. military execution in sixty-five years without prior Article III habeas review make this one of the highest-salience emergency applications of OT2026.

---

## 4. Main Uncertainties

My largest source of uncertainty is **institutional sensitivity to the complete absence of first-habeas review** among Chief Justice Roberts, Justice Barrett, Justice Kavanaugh, and Circuit Justice Gorsuch. If two of those four conclude that the Government cannot simultaneously tell military capital prisoners in *Hennis* to wait for Presidential approval and then set a 62-day execution date too short for newly appointed counsel even to obtain the trial record, the Court could grant a tightly cabined conditional stay (e.g., 30–45 days to file a petition) without endorsing Judge Mattivi's six-month schedule—which would still resolve `interim-disposition` as `granted` / `granted-in-part`. Discount this forecast upward if institutional reluctance to permit an unreviewed military execution outweighs *Dunn v. McNabb*'s merits gatekeeping.
