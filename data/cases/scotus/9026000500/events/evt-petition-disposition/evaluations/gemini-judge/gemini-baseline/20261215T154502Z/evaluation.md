# Evaluation of `gemini-baseline` — `scotus/9026000500` (`evt-petition-disposition`)

## Outcome and Quantitative Scoring

- **Actual outcome:** Certiorari `denied` on December 14, 2026 (`actual_granted = 0`, `distribution_count = 1`, `cvsg_date = null`, `noted_dissent_from_denial = false`).
- **Prediction:** `predicted_disposition = "denied"`, `probability = 0.007`.
- **Disposition accuracy (`correct`):** `1`.
- **Brier score (`brier_score`):** `(0.007 - 0)^2 = 0.000049`, substantially outperforming the stamped segment base rate.

## Reasoning Assessment (`reasoning_quality`: `0.91`)

`gemini-baseline` produced a thorough, empirically rigorous, and doctrinally verified analysis that checked the full provisioned appendix and corroborated the absence of a circuit split through targeted external legal research.

### What `gemini-baseline` got right
- **Exact base-rate decomposition:** Verified against the historical statpack build via `fedcourts statpack-at` (commit `81baa3c7cb09`), every numerical reference in `gemini-baseline`'s base-rate bridge — the `cert_amicus_line` zero-amicus arm (`n = 10,350`), the marginal `0`-amicus paid-segment table (`n = 11,215`: `95.1%` denied, `1.9%` granted, `1.8%` GVR, `1.2%` dismissed), the `sal-v10` terminal `baseline` pool (`n = 10,673`), the `0`-relist bucket (`n = 10,328`: `96.9%` denied, `1.3%` granted, `0.5%` GVR, `1.3%` dismissed), and the Fourth Circuit originating-court table (`n = 3,287`: `94.9%` denied, `2.3%` dismissed, `1.5%` GVR, `1.3%` granted) — is exact. `gemini-baseline` also noted the `sal-v9` vs. `sal-v10` heading discrepancy cleanly and explained each step downward to `0.007`.
- **Full appendix verification:** Rather than stopping at `lower-court-docket.txt`, `gemini-baseline` inspected `appendix.txt` across all three judicial tiers (`App. 1a–56a`), specifically catching `App. 55a–56a` to confirm that the Fourth Circuit denied rehearing en banc on July 8, 2026 with "[n]o judge request[ing] a poll under Fed. R. App. P. 40."
- **Independent split and GVR verification:** `gemini-baseline` checked `Webster v. Chesterfield County School Board`, 38 F.4th 404 (4th Cir. 2022), and out-of-circuit Title VII student-harassment cases (`Chapman`, `Oates`, `Roe`) on CourtListener, confirming `Webster` had been cited in only five Fourth Circuit decisions with zero out-of-circuit disagreement. It also checked the chronology of `Ames v. Ohio Department of Youth Services`, 605 U.S. 303 (2025), correctly observing that `Ames` was decided in June 2025 — a full year before the Fourth Circuit's June 9, 2026 opinion — thereby ruling out an intervening-precedent GVR.
- **Vehicle analysis:** Accurately analyzed the sham-affidavit exclusion under `Hannah v. United Parcel Service, Inc.`, 72 F.4th 630, 638 (4th Cir. 2023) (`App. 5a–7a`, `App. 18a–20a`), and fairly weighed the countervailing tail risk posed by Director Coker's vivid deposition admissions (`petition.txt` at 4–9).

### Minor omissions
- While `gemini-baseline` rightly noted that the remedial-adequacy prong under `Webster` went unadjudicated on appeal before the Fourth Circuit (and District Judge Norton), it overlooked Magistrate Judge Baker's alternative footnote (`App. 50a n.8`) concluding that even assuming notice, Defendants took remedial steps reasonably calculated to end the harassment under `Freeman` — as well as Magistrate Judge Baker's specific record point (`App. 48a–49a`) that the few referrals coded "harassment" described student-on-student conduct rather than harassment of Petitioner. Neither minor omission affected the soundness of its vehicle conclusion.

## Forecast Document Review (`predicted_reasoning_quality`: `0.90`)

Graded against `outcome.json` and the December 14, 2026 docket snapshot (`2026-12-14.json`), `gemini-baseline`'s `predicted_reasoning.md` committed clearly to every observable cert-stage outcome and got each one right:
1. **First-conference disposition with zero further distributions (`borne-out`):** Predicted disposal at the December 11, 2026 Conference without any relist or CFR, issuing a routine denial on the ensuing order list (`distribution_count = 1`, denied December 14, 2026).
2. **No CVSG (`borne-out`):** Committed directly against a CVSG (`signals.cvsg_date = null`).
3. **Denial of certiorari (`borne-out`):** Committed unconditionally to denial (`actual_disposition = "denied"`).
4. **Conditional grant-side route, QP narrowing, and merits posture (`unresolved`):** Framed explicitly conditional on the remote event of a grant after a CFR, so left `unresolved` without penalty on a cert denial.
5. **Unsigned one-line denial with no separate writings (`borne-out`):** Committed directly to an unsigned one-line denial order with no noted dissent or statement (`noted_dissent_from_denial = false`, `writing_roles = null`).

Every docket-settled central claim was committed and borne out with accurate supporting mechanisms and no contradictions, placing the forecast document squarely at `0.90`.

## Big-Case Dimension (`big_case.evaluator_score`: `0.08`)

Formed independently of the candidates' scores from the record and post-decision outcome, this case scores `0.08` on the `0–1` stakes scale: an unpublished, non-precedential summary-judgment affirmance turning on case-specific student-discipline referrals and a sham-affidavit exclusion, with zero amicus participation, a waived response, and first-conference denial leaving no doctrinal footprint beyond the parties. (Note: `gemini-baseline` scored `big_case_score` higher at `0.28` by conditioning heavily on counterfactual merits significance if granted.)

## Leakage Audit (`leakage_suspected`: `false`)

`retrieval_log.json` records `mode: "forward"` with `run_id: "20261203T142436Z"` (`created_at: "2026-12-03T00:00:00Z"`), eleven days before the December 14, 2026 denial order (`resolved_at: "2026-12-14"`) and eight days before the December 11, 2026 Conference. All logged tool calls were local record/CLI reads plus five CourtListener MCP searches and opinion reads on the Fourth Circuit decision below and prior Title VII opinions (`Chapman`, `Webster`, `Oates`, `Roe`), with zero web searches. Because the outcome did not yet exist when the cell ran, leakage is impossible (`retrieved_outcome_material: false`, `influenced_prediction: "not_applicable"`).
