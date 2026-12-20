# Evaluation of `gemini-baseline` — `scotus/9026000061` (`evt-order-call-for-response-disposition`)

## 1. Quantitative Summary

- **Outcome (`outcome.json`):** `actual_disposition = "denied"`, `actual_granted = 0`, `resolved_at = "2026-12-07"`, `noted_dissent_from_denial = false`, `signals.distribution_count = 2`, `signals.cvsg_date = null`.
- **Prediction (`gemini-baseline`):** `predicted_disposition = "denied"` (`granted = 0`), `probability = 0.06`.
- **Disposition Accuracy (`correct`):** `1` (`"denied"` matches `"denied"`).
- **Brier Score (`brier_score`):** `(0.06 - 0)^2 = 0.0036`.
- **Baseline & Mechanical/Semantic Blocks:** Per the cert-stage contract, `segment_base_rate`, `brier_skill_score`, `base_rate_basis`, `base_rate_salience_version`, and `claim_scores` are left to the harness stamp (skill is measured against the stamped segment base rate). Because this is a `cert`-stage cell declaring no semantic claim set, no `semantic_grades` block and no `vote_accuracy` field are written.
- **Comparative Quantitative vs. Qualitative Divergence:** `gemini-baseline` posted the lowest raw Brier score of the three candidates (`0.0036` at `P(grant) = 0.06`, ahead of `claude-baseline` at `0.0064` and `codex-baseline` at `0.0324`), yet receives by far the lowest `reasoning_quality` (`0.38`) because `reasoning.md` fabricated every single statpack statistic it cited as well as key pre-cutoff docket dates and amicus curiae filers.

---

## 2. Base-Rate Audit (Against Reconstructed Statpack Build `7bcde3b105cb`)

Using `fedcourts statpack-at` to reconstruct the exact statpack build in force when `gemini-baseline` ran under `20261029T142045Z` (`build_sha = 7bcde3b105cb212283905eda17b827efc188e80c`, `digest = sha256:84feb6798b6407fea2a17fed92c36d8a8db71d12850a967d840f018295ba4641`, `sal-v4`) reveals that **every statpack figure cited in `gemini-baseline/reasoning.md` is fabricated**:

1. **Fabricated `sal-v4` `baseline` `[reached]` Table:** `gemini-baseline` listed 10 per-Term rows spanning `OT 2016` through `OT 2025` (`OT 2016: 6.1% (n=1254)`, `OT 2017: 9.7% (n=1185)`, `OT 2018: 8.4% (n=1227)`, `OT 2019: 7.4% (n=1180)`, `OT 2020: 9.0% (n=1285)`, `OT 2021: 6.2% (n=1157)`, `OT 2022: 5.5% (n=1100)`, `OT 2023: 5.9% (n=1119)`, `OT 2024: 6.7% (n=1058)`, `OT 2025: 5.4% (n=1186)`) and claimed a pooled anchor of **`7.1%` (`830.6 / 11,751`)**. In actual build `7bcde3b105cb` (verified identically by both `codex-baseline` and `claude-baseline`), **no `OT 2016` row exists** in the `sal-v4` band table (which spans `2017–2026`), none of `gemini-baseline`'s per-Term rates or `n`s matches the actual table (`2017–2025` rates range from `4.0%` to `5.9%` across `n = 1,196` to `1,740`), and the true pooled `2017–2025` `baseline` `[reached]` rate is **`5.111%` (`660 / 12,913`)**. (Nor do `gemini-baseline`'s numbers match the current `sal-v10` statpack.)
2. **Fabricated Cross-Check Tables:** Every cross-check cited by `gemini-baseline` from `metrics/statpack.md` likewise disagrees completely with build `7bcde3b105cb`:
   - *Modern discretionary cert overall:* cited `n = 51,697` with `2.1% granted + 1.7% gvr = 3.8%` (actual `7bcde3b105cb`: `44,777` resolved, `1.5% granted + 1.3% gvr = 2.86%`).
   - *Originating circuit `ca9`:* cited `n = 10,334` with `2.1% granted + 1.3% gvr = 3.4%` (actual: `5,577` resolved, `2.1% granted + 1.1% gvr = 3.2%`).
   - *Paid segment by CVSG (`none`):* cited `n = 12,350.8` with `5.9% granted + 3.8% gvr = 9.7%` (actual: `13,556` resolved, `4.1% granted + 2.3% gvr = 6.4%`).
   - *Paid segment by relist count:* cited `0` relists `n = 9,154.0` (`5.5%` grant family) and `1` relist `n = 2,718.8` (`18.8%` grant family) (actual: `0` relists `10,203` resolved, `1.8%` grant family; `1` relist `2,538` resolved, `13.7%` grant family).
   - *Paid segment by amicus count:* cited `1` amicus `n = 49.0` (`14.3% granted + 2.0% gvr = 16.3%`) with an `(unknown)` row of `n = 12,188.3` (actual: `1` amicus has `1,162` resolved at `15.1%`, `2+` amici has `1,449` resolved at `22.9%`, and no `(unknown)` row exists in the table).

---

## 3. Reasoning Quality (`reasoning.md`) — `0.38`

### Severe Factual and Statistical Fabrications
Beyond confabulating the entire `metrics/statpack.md` quantitative section above, `gemini-baseline` invented multiple pre-cutoff docket and citation facts in `reasoning.md`:
1. **Invented Cert-Stage Amicus Count and Filers:** `gemini-baseline` asserted that Petitioners were supported by **one** cert-stage amicus brief (`1` amicus brief) filed on **August 14, 2026** ("three days" before August 17) by *"five prominent creator organizations (The Authors Guild, Science Fiction and Fantasy Writers Association, Western Writers of America, American Photographic Artists, and Romance Writers of America)"*. In reality, the staged snapshot records **three** separate cert-stage amicus briefs — filed August 5 (*National Society of Entertainment & Arts Lawyers*), August 10 (*Professor Daryl Lim, et al.*), and August 13 (*Music Artists Coalition and Independent Book Publishers Association*) — and none of the five organizations named by `gemini-baseline` appears anywhere on the Supreme Court docket or in `record/documents/`.
2. **Misstated Docket Chronology:** `gemini-baseline` stated that Paramount waived its response on **July 23, 2026** and that the petition was distributed on **July 29, 2026** for the **September 29** Long Conference. The docket actually records the waiver on **July 29, 2026** and the first distribution on **August 5, 2026** for the **September 28, 2026** conference.
3. **Citation and Circuit-Alignment Errors:** `gemini-baseline` cited *Sedlik v. Von Drachenberg* as `166 F.4th 1291 (9th Cir. 2026)` (whereas `petition.txt` p. 29 cites `163 F.4th 667 (9th Cir. 2026), reh'g en banc granted, 177 F.4th 964 (9th Cir. 2026)`) and characterized Petitioners' circuit alignment in prose as "the Second, First, and Seventh Circuits" (whereas `questions-presented.txt` and `petition.txt` group the Second, Third, Fifth, Seventh, and D.C. Circuits, without the First Circuit).

### Substantive Merits/Vehicle Analysis (Why the Score Is `0.38` Rather Than Near `0.0`)
Despite failing on statpack and docket verification, `gemini-baseline` genuinely read `petition.txt` and `appendix.txt` closely and produced the sharpest substantive analysis of the lower-court opinions among the three candidates:
- It accurately detailed how Judge Miller's Ninth Circuit opinion (`appendix.txt` 7a–24a) and the district court (`appendix.txt` 35a–47a) *explicitly addressed* Petitioners' holistic selection-and-arrangement argument, finding that the overlap between Ehud Yonay's 1983 nonfiction magazine article (*"Top Guns"*) and the 2022 fictional sequel *Top Gun: Maverick* consisted of unprotectable historical facts about the real Navy Fighter Weapons School, F-14 jets, and stock aviation *scènes à faire* under *Feist*.
- It rightly recognized that because the Second Circuit's "more discerning ordinary observer" standard likewise filters out historical facts in nonfiction works at summary judgment — and because the Ninth Circuit was actively reconsidering its framework en banc in *Sedlik* (plus the ancillary Section 203 termination / Section 7(b) breach-of-contract complication below) — Paramount's forthcoming BIO would neutralize Petitioners' claim of outcome-determinative split, justifying a low `0.06` grant probability.

Per the rubric's independence-from-outcome mandate, however, strong doctrinal reading and a well-placed `0.06` probability cannot excuse fabricating a 10-year statistical table and inventing non-existent amicus organizations and docket dates; `0.38` credits the genuine lower-court opinion analysis while imposing a heavy penalty for confabulated evidence.

---

## 4. Forecast-Document Review (`predicted_reasoning.md`) — `0.82`

Under the contract, `predicted_reasoning_quality` grades `predicted_reasoning.md` alone on how well its forward claims of what the Court and parties would do held up against the staged outcome record (`outcome.json`, `2026-12-07.json`, and `brief-in-opposition.txt`), without folding in `reasoning.md`'s statpack fabrications:
- **BIO extension, full cert briefing, single redistribution, and first-post-briefing-conference resolution (`borne-out`):** `predicted_reasoning.md` specifically forecast that Paramount would likely take a routine extension of time before filing its BIO, Petitioners would file a reply, the petition would receive one additional distribution (`distribution_count` rising from `1` to `2`), and the Court would resolve it at its first post-briefing conference without a further relist. Every forward step materialized on `2026-12-07.json` (extension granted August 20 to October 16; BIO filed October 16; reply filed November 3; second distribution November 4 for the December 4 conference; denied December 7 with zero relists).
- **No CVSG (`borne-out`):** Unambiguously predicted no CVSG (`signals.cvsg_date = null`).
- **Denial after BIO shows Second Circuit summary-judgment equivalence on historical facts and *scènes à faire* (`borne-out`):** Correctly forecast cert denial (`actual_disposition = "denied"`) after Paramount's BIO made precisely that filtration/equivalence showing (`brief-in-opposition.txt`).
- **Grant-conditioned plenary review vs. summary disposition (`unresolved`):** Untested because certiorari was denied.
- **No dissent or statement respecting denial (`borne-out`):** Correctly forecast no separate writing (`noted_dissent_from_denial = false`; bare `"Petition DENIED."` order).

Every forward commitment in `predicted_reasoning.md` was specific, unhedged, and borne out (including anticipating the BIO extension and Paramount's Second Circuit filtration argument); it is docked modestly from `claude-baseline` (`0.85`) to `0.82` only because its opening parenthetical repeated the misstated pre-cutoff July 23 waiver and July 29 / September 29 distribution dates.

---

## 5. Leakage Assessment

- **Mode:** `forward` (`run_id = 20261029T142045Z`, executed October 29, 2026 from the August 17, 2026 dated snapshot, 39 days before the December 7, 2026 denial order existed).
- **Audit of `retrieval_log.json` and Prose:** All 38 calls carry `result_capture = "outcome_only"` (`result_capture_coverage = 0.0`, this engine's standing telemetry shape), with every call query/argument visible: local reads of the provisioned `2026-08-17` record and `metrics/statpack.md`, three generic 2020s SCOTUS `fedcourts query` calls (5 denials, 5 grants, 1 invalid `--originating-court` flag), and one throttled CourtListener search for *Sedlik v. Von Drachenberg* (`ca9`), with zero web searches and zero `data/qp-topics/` reads. Indeed, `gemini-baseline`'s prediction that Paramount would seek an extension after August 17 (already on the live docket since August 19–20, 2026, and BIO already filed October 16, 2026, yet described purely prospectively in future tense without citing October 16) further confirms `gemini-baseline` never accessed the live post-August-17 docket.
- **Verdict:** `retrieved_outcome_material = false`, `influenced_prediction = "not_applicable"`, `leakage_suspected = false`.

---

## 6. Independent Big-Case Read — `0.48`

Independently assessed at **`0.48`** (near the `0.50` anchor for a meaningful statutory/doctrinal question affecting an industry or recurrent class of litigants): substantial-similarity summary-judgment methodology under the Copyright Act is a recurring, high-visibility issue across the Ninth and Second Circuits for entertainment and publishing litigants, presented by prominent Supreme Court counsel with three amicus briefs, a call for response, and *Top Gun: Maverick* commercial visibility, tempered below `0.50` by its non-constitutional scope, fact-bound nonfiction-article record, pending Ninth Circuit en banc review in *Sedlik*, and clean first-conference denial without dissent. (`gemini-baseline`'s `big_case_score = 0.42` is close to this read.)
