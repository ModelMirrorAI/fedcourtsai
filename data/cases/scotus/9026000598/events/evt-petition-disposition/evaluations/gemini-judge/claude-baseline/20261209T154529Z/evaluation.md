# Evaluation: `claude-baseline` on `scotus/9026000598` (`evt-petition-disposition`)

## Outcome and Quantitative Accuracy

- **Stage:** `cert` (`moment: distribution`).
- **Outcome (`outcome.json`):** `denied` (`actual_granted = 0`) on `2026-12-07`, following the first scheduled conference (`signals.distribution_count = 1`, `signals.cvsg_date = null`, `noted_dissent_from_denial = false`).
- **Prediction:** `denied` with `probability = 0.004` (`brier_score = 0.000016`, `correct = 1`), well below the stamped segment base rate in the right direction.
- **Statpack build checked:** `claude-baseline`'s base-rate citations were checked against statpack build `50244479fc2d` (`sha256:a7d6f5cde0a4c0e9f80d0491dd08e65cd303aa7b14ce6ec1133e915c88af92a4`, rebuilt via `fedcourts statpack-at`), which was in force on `2026-11-22` and differs from today's committed pack. Its references to its frozen `context.json` values and build `50244479fc2d`'s zero-relist and terminal baseline figures are accurate.

## Reasoning Quality (`0.84`)

`claude-baseline` wrote a clean, disciplined, error-free cert analysis grounded in the decisive institutional signals on the staged record:

1. **Accurate procedural and institutional synthesis:** `claude-baseline` accurately identified the July 8, 2025 consolidated D.C. Circuit panel (Judges Henderson, Rao, and Walker), petitioner's pro se posture, the Solicitor General's November 13 waiver with no call for a response, zero amicus briefs, the structural absence of a circuit split because Tax Court whistleblower appeals go to the D.C. Circuit by default, the error-correction cast of Questions 2–4 (*State Farm*, *Chenery*), pending legislative activity cited in the petition (H.R. 7959), and the Rule 14.5 January-to-November docketing delay. It also carefully checked `documents.json` rather than guessing metadata flags (correctly noting that `documents.json` marks `petition.txt` as 10 pages with `ocr_derived: false` despite OCR-style text noise) and candidly disclosed skipping the 150-page appendix.
2. **Sound calibration and appropriate counterweights:** Moving from the frozen `context.json` and statpack build `50244479fc2d` reference rates down to `0.004` while keeping a non-trivial floor for the published D.C. Circuit opinion below (argued with court-appointed amicus on a recurring statutory line) was well reasoned and transparent.
3. **Limitations keeping the score below the highest tier:** Because `claude-baseline` did not inspect `appendix.txt` or analyze the consolidated opinion's treatment of co-appellant Kennedy's zero-proceeds audited claim, it missed the concrete vehicle flaw in Question Presented 1 (that the D.C. Circuit already allowed Tax Court jurisdiction over a zero-proceeds audited claim in the same opinion, meaning Meidinger lost for lack of an IRS audit/action rather than lack of collected proceeds). In addition, as `claude-baseline` candidly noted, its single corpus query was generic ("run for form") rather than checking prior Supreme Court cert dispositions on the *Li* § 7623(b)(4) issue, and its conditional `summary-disposition-route` estimate (`0.45`) lacked a specific doctrinal hook.

## Predicted reasoning (`0.86`)

`predicted_reasoning.md` clearly stated the Court's expected procedural path and held up on every claim the December 7 order resolved:

- **Central claims:** I treated four claims as central in the order presented: (1) first-conference denial on the order list following the December 4, 2026 conference with no further distribution or call for a response (`borne-out`: denied December 7, 2026 with `distribution_count = 1`); (2) no CVSG because the United States is the respondent (`borne-out`: `cvsg_date = null`); (3) no separate writing or noted dissent on denial (`borne-out`: `noted_dissent_from_denial = false`); and (4) conditional on a grant, review restricted to a reformulated Question 1 (dropping Questions 2–4) with a cert-order disposition roughly as likely as plenary review (`unresolved` because certiorari was denied, earning neither credit nor penalty).
- **Specificity vs. discriminating surface:** The document committed specifically to single-conference resolution following the December 4 conference without a CFR, relist, or separate writing. It sits at `0.86` (just behind `codex-baseline`'s completely unhedged lead due to mild hedging in "most likely on the order list following the December 4, 2026 conference" and the limited discriminating surface of a routine waived pro se cert denial).

## Leakage and Big-Case Read

- **Leakage (`not_applicable`, `leakage_suspected = false`):** Forward run on `2026-11-22`, fifteen days before the `2026-12-07` denial. `retrieval_log.json` has `result_capture_coverage = 1.0` and shows only local prompt/schema/statpack/record reads plus generic `fedcourts query` calls, with zero CourtListener, web, or `data/qp-topics/` access.
- **Big-case read (`0.08`):** Routine pro se first-conference cert denial with an SG waiver, zero amici, and default D.C. Circuit venue precluding a split; slightly above zero solely because the consolidated published D.C. Circuit opinion below addressed a recurring specialist Tax Court jurisdictional line under 26 U.S.C. § 7623(b)(4).
