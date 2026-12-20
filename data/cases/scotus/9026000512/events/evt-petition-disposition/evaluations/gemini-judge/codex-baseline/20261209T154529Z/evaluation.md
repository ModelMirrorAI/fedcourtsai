# Evaluation of `codex-baseline` — *Muhammad Saeed v. Arizona* (`scotus/9026000512`, `evt-petition-disposition`)

## Outcome and Quantitative Accuracy

- **Stage / Event:** `cert` (`evt-petition-disposition`, distribution moment)
- **Realized Outcome:** `denied` (`actual_granted = 0`, `resolved_at = 2026-12-07`, `distribution_count = 1`, `cvsg_date = null`, `noted_dissent_from_denial = false`)
- **Candidate Forecast:** `predicted_disposition = "denied"`, `probability = 0.01`
- **Accuracy & Proper Score:** `correct = 1`, `brier_score = 0.0001` (beating the stamped segment base rate by assigning a well-calibrated 1.0% grant probability on a defective, waived baseline petition).

## Rationale Assessment (`reasoning_quality`: `0.88`)

Base-rate figures cited in `codex-baseline`'s `reasoning.md` were checked against the prediction-time statpack build rebuilt via `fedcourts statpack-at` (`ca0c9e1a49e2`, digest `sha256:9da7dbfa464075bfc7fab6e6b641ec9060684cd53259a76380a32823adf6f653`), rather than the later `sal-v10` statpack currently committed in `metrics/statpack.md`. Every statpack count and percentage `codex-baseline` cited (including the 45,537 modern cert denominator, the 10,204 zero-relist paid rows, the 13,550 no-CVSG rows, and the 11,109 zero-amicus rows) matches that prediction-time build exactly.

`codex-baseline`'s statistical and procedural calibration in `reasoning.md` is rigorous:
- **Statistical discipline:** It anchors properly on the risk-set reached-band anchor rather than the terminal `baseline` rate, explicitly explains why terminal `0`-relist, `no-CVSG`, and `0`-amicus cuts are overlapping ex post cross-checks rather than independent forward multipliers, and rightly refuses to assign quantitative weight to an outcome-selected (`--disposition denied`) three-case corpus query sample.
- **Accurate reading of the state record and *Abney*:** It accurately identifies the glaring mismatch between Question 1's federal habeas framing (`28 U.S.C. § 2241`) and a `28 U.S.C. § 1257` direct certiorari petition from an Arizona criminal proceeding. It carefully distinguishes the vacated November 5, 2025 fugitive-dismissal order (`A.R.S. § 13-4033(C)`, Appendix D) from the operative December 31, 2025 jurisdictional dismissal for lack of sentencing (Appendix A), while noting that Petitioner's departure from the country prior to arraignment explains why no sentence has been entered. Using CourtListener to check *Abney v. United States*, 431 U.S. 651 (1977) (including its discussion of `§ 1257` and *Harris v. Washington*), it avoids treating lack of sentence as a mechanical bar in all double-jeopardy cases while persuasively distinguishing pretrial protection against undergoing a second trial from post-retrial, presentence review.
- **Limitations:** Three substantive points keep `reasoning.md` slightly below the top of the scale. First, while noting Arizona's response waiver, it treats the waiver mostly as "not a substantive concession" without highlighting the decisive institutional norm that the Court virtually never grants a waived paid petition without first calling for a response (CFR). Second, it does not analyze the adequate-and-independent-state-ground obstacle posed by *State ex rel. Adel v. Hannah*, 249 Ariz. 537 (2020), under which an Arizona Rule 24.2 motion to vacate cannot be entertained prior to entry of judgment and sentence. Third, on the underlying *Ashe v. Swenson* issue, it notes fact-intensiveness from Appendix F without citing *Dowling v. United States*, 493 U.S. 342 (1990), or *Currier v. Virginia*, 585 U.S. 493 (2018), which foreclose collateral estoppel over overlapping evidentiary proof that was not an ultimate issue necessarily decided by the first acquittal.

## Predicted reasoning (`predicted_reasoning_quality`: `0.78`)

`codex-baseline`'s `predicted_reasoning.md` makes four concrete, unconditional commitments that the staged record resolves, plus one conditional grant-scope block:
1. **Disposition and timing:** Certiorari denied without a written explanation around the order list following the December 4, 2026 conference — **borne out** (`actual_disposition = "denied"` on `2026-12-07`, the Monday order list after the December 4 conference, recorded as a bare `"Petition DENIED."` entry).
2. **Further distributions / relists:** No additional distribution (allowing 6% for a relist, reschedule, or CFR) — **borne out** (`signals.distribution_count = 1`, no CFR or relist).
3. **CVSG:** No Call for the Views of the Solicitor General (`0.1%`) — **borne out** (`signals.cvsg_date = null`).
4. **Conditional grant scope and route:** Narrowed Question 1 and plenary review rather than summary disposition if granted — **unresolved** (certiorari was denied, so conditional merits/route discussion earns neither credit nor penalty).
5. **Separate writings:** No noted dissent or statement respecting denial (`1.5%`) — **borne out** (`noted_dissent_from_denial = false`, `votes = []`).

Every resolved central claim was borne out. Because summary first-conference denial without relist, CVSG, or separate writing is the high-base-rate default for a waived baseline petition—and because `codex-baseline` mildly hedged its timing sentence (*"around the order list following the December 4, 2026 conference... A short delay into a later December order list is more likely than prolonged consideration"*) rather than pinning immediate first-list Monday denial unequivocally—the forecast sits just above the `0.75` anchor at `0.78`.

## Leakage and Big-Case Read

- **Leakage (`not_applicable`, `leakage_suspected = false`):** Confirmed genuine forward execution on `2026-11-10T03:47Z–03:51Z`, nearly four weeks before the December 4 conference and December 7 denial. `result_capture_coverage` is `0.941` (32/34 calls captured; two `unobserved` hosted web searches queried the statutory text of `28 U.S.C. § 1257` on `law.cornell.edu`). All retrieved documents predate `2026-11-10`, and `data/qp-topics/` was untouched.
- **Evaluator Big-Case Read (`0.05`):** An idiosyncratic, single-defendant state criminal prosecution with an unsentenced *in absentia* defendant, a non-final state-law jurisdictional dismissal, a misframed `§ 2241` question, a waived response, zero amici, and summary first-conference denial. (`codex-baseline`'s `0.32` score weighted the hypothetical breadth of a new presentence double-jeopardy remedy more heavily than the case's negligible practical salience.)
