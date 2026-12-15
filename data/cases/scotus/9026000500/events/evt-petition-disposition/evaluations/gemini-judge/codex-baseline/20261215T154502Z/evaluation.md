# Evaluation of `codex-baseline` — `scotus/9026000500` (`evt-petition-disposition`)

## Outcome and Quantitative Scoring

- **Actual outcome:** Certiorari `denied` on December 14, 2026 (`actual_granted = 0`, `distribution_count = 1`, `cvsg_date = null`, `noted_dissent_from_denial = false`).
- **Prediction:** `predicted_disposition = "denied"`, `probability = 0.005`.
- **Disposition accuracy (`correct`):** `1`.
- **Brier score (`brier_score`):** `(0.005 - 0)^2 = 0.000025`, substantially outperforming the stamped segment base rate.

## Reasoning Assessment (`reasoning_quality`: `0.93`)

`codex-baseline` delivered an exceptionally tight, well-verified record and empirical analysis that steelmanned Petitioner's strongest factual theme before pinpointing the exact passages in the Magistrate Judge's report and Fourth Circuit opinion that refuted the alleged legal conflict.

### What `codex-baseline` got right
- **Exact base-rate verification and conditioning insight:** Checked against the historical statpack build via `fedcourts statpack-at` (commit `81baa3c7cb09`), every denominator and count cited in `codex-baseline`'s reasoning — `656 of 12,668` on its provisioned `sal-v10` risk-set anchor, `n = 10,350` on the zero-amicus reference, `10,328 of 13,840` zero-relist paid petitions, and `166 of 13,840` resolved paid CVSG petitions — is exact. Even more impressively, `codex-baseline` noted a subtle methodological caveat on the zero-amicus reference ("That group was counted at disposition, so Hudson could still gain support") and verified directly from `metrics/statpack.json` that both the `sal-v9` and `sal-v10` private-petitioner floors reproduce its frozen anchor.
- **Pinpoint verification of `appendix.txt` (`App. 48a–49a`, `App. 55a–56a`):** Rather than relying on the petition's characterization of the rulings below, `codex-baseline` checked the Magistrate Judge's report in `appendix.txt` (`App. 48a–49a`) and surfaced two decisive facts: (1) the Magistrate Judge *expressly agreed* that the law requires no particular reporting form or special language (`App. 49a`), dismantling Petitioner's claim of a rigid formal-channel rule; and (2) the handful of disciplinary referrals coded as "harassment" could reasonably be read as describing harassment of *another student* rather than of Petitioner (`App. 48a–49a`). It also verified the sham-affidavit exclusion (`App. 5a–7a`) and the July 8, 2026 rehearing order confirming no judge requested an en banc poll (`App. 55a–56a`).
- **Sharp doctrinal analysis and targeted corpus retrieval:** `codex-baseline` checked `Ames v. Ohio Department of Youth Services`, 605 U.S. 303 (2025), noting both that it predated the Fourth Circuit's opinion and that it addressed a distinct doctrinal rule (heightened prima facie burdens for majority-group plaintiffs rather than employer notice of third-party harassment). Through `fedcourts query`, it also identified corpus docket `23-1039` (*Oakland Living Center, Inc. v. Chapman*), the OT2023 cert denial arising from the very Fourth Circuit third-party slur precedent (`Chapman`, 48 F.4th 222) cited in the petition.

### Minor limitations
- The quantitative step from the zero-amicus historical rate down to `0.5%` is slightly more compressed than a full terminal-band / zero-relist numerical decomposition, and `codex-baseline` did not mention the Magistrate Judge's alternative remedial-adequacy footnote (`App. 50a n.8`) or run external CourtListener checks outside the SCOTUS corpus. Those are very minor omissions in an otherwise exemplary, high-signal write-up.

## Forecast Document Review (`predicted_reasoning_quality`: `0.90`)

Graded against `outcome.json` and the December 14, 2026 docket snapshot (`2026-12-14.json`), `codex-baseline`'s `predicted_reasoning.md` stated clear, unconditional commitments on every cert-stage docket axis, all of which were borne out:
1. **Denial after the December 11, 2026 Conference (`borne-out`):** Committed directly to denial after the December 11 conference (`actual_disposition = "denied"` on December 14, 2026, the ensuing Monday order list).
2. **Zero further distributions and no call for response (`borne-out`):** Committed to zero further distributions and no request to hear from respondents (`signals.distribution_count = 1`, no CFR on the docket).
3. **No CVSG (`borne-out`):** Committed to no request to hear from the Solicitor General (`signals.cvsg_date = null`).
4. **No separate writings (`borne-out`):** Committed directly to no published dissent or statement (`noted_dissent_from_denial = false`, `writing_roles = null`).
5. **Conditional grant-side CFR sequence, QP framing, and route (`unresolved`):** Framed explicitly under "If the Court grants review...", so left `unresolved` without penalty on a one-line cert denial.

Every observable central claim in `predicted_reasoning.md` was committed without hedging and borne out on the docket with nothing contradicted, placing it squarely at `0.90`.

## Big-Case Dimension (`big_case.evaluator_score`: `0.08`)

Formed independently of the candidates' scores from the record and post-decision outcome, this case scores `0.08` on the `0–1` stakes scale: an unpublished, non-precedential summary-judgment affirmance turning on case-specific student-discipline referrals and a sham-affidavit exclusion, with zero amicus participation, a waived response, and first-conference denial leaving no doctrinal footprint beyond the parties.

## Leakage Audit (`leakage_suspected`: `false`)

`retrieval_log.json` records `mode: "forward"` with `run_id: "20261203T142436Z"` (`created_at: "2026-12-03T00:00:00Z"`), eleven days prior to `resolved_at: "2026-12-14"` and eight days prior to the December 11, 2026 Conference. All logged calls were local workspace reads and read-only `fedcourts query` corpus lookups (including docket `23-1039`), with zero MCP or web calls. Because the outcome did not exist when the prediction ran, no outcome leakage occurred (`retrieved_outcome_material: false`, `influenced_prediction: "not_applicable"`).
