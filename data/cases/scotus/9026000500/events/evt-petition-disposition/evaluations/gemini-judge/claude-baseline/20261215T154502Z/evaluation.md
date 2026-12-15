# Evaluation of `claude-baseline` — `scotus/9026000500` (`evt-petition-disposition`)

## Outcome and Quantitative Scoring

- **Actual outcome:** Certiorari `denied` on December 14, 2026 (`actual_granted = 0`, `distribution_count = 1`, `cvsg_date = null`, `noted_dissent_from_denial = false`).
- **Prediction:** `predicted_disposition = "denied"`, `probability = 0.007`.
- **Disposition accuracy (`correct`):** `1`.
- **Brier score (`brier_score`):** `(0.007 - 0)^2 = 0.000049`, substantially outperforming the stamped segment base rate.

## Reasoning Assessment (`reasoning_quality`: `0.76`)

`claude-baseline` delivered a well-calibrated, candid, and structurally sound cert-stage assessment that correctly identified why this petition belonged far below the stamped segment base rate, though it took explicit reading shortcuts in the petition and appendix that left several concrete record and doctrinal points unexamined.

### What `claude-baseline` got right
- **Base-rate handling and conditioning:** Verified via `fedcourts statpack-at` (commit `81baa3c7cb09`), every base-rate figure and sample count `claude-baseline` cited from its provisioned `context.json` and the contemporary `metrics/statpack.md` — including the `cert_amicus_line` zero-amicus reference (`n = 10,350`), the zero-relist bucket (`1.3%` granted / `0.5%` GVR over `n = 10,328`), and the Fourth Circuit originating-court cut (`1.3%` granted / `1.5%` GVR over `n = 3,287`) — matches the historical pack build exactly. `claude-baseline` also properly noted the `sal-v9` table-heading mismatch against its `sal-v10` context and correctly explained why the risk-set anchor pools petitions that later acquire responses, amici, relists, or CVSGs whereas this petition arrived at conference with none of them.
- **Core cert-denial drivers:** `claude-baseline` cleanly identified the dispositive institutional posture: a unanimous, 7-page unpublished Fourth Circuit summary-judgment affirmance (`No. 25-2088`, Judge Harris joined by Chief Judge Diaz and Judge Benjamin), no asserted circuit conflict, a fact-laden Question Presented, zero amicus briefs, and a respondent waiver on November 16, 2026 with no Call for a Response (CFR) ahead of the December 11, 2026 Conference.
- **Epistemic transparency:** `claude-baseline` accurately reported which files and sections it read and did not overclaim familiarity with unread portions of the appendix.

### What `claude-baseline` missed or left incomplete
- **Skipped `appendix.txt` beyond the panel opinion:** By explicitly choosing not to read `appendix.txt` past the Fourth Circuit's 7-page opinion, `claude-baseline` relied on `lower-court-docket.txt` ("no dissent readable") rather than checking `App. 55a–56a`, which reproduces the July 8, 2026 en banc order confirming that "[n]o judge requested a poll under Fed. R. App. P. 40." Skipping the District Court and Magistrate Judge decisions (`App. 10a–54a`) also meant missing Magistrate Judge Baker's express acknowledgment that "the law does not require any special form of reporting or language" (`App. 49a`), her record finding that the referrals coded "harassment" described student-on-student conduct rather than harassment of Petitioner (`App. 48a–49a`), and her alternative remedial-adequacy footnote (`App. 50a n.8`).
- **Superficial check of the petition's legal authorities:** Because `claude-baseline` read only the headings of the petition's *Reasons for Granting*, it treated `Ames v. Ohio Department of Youth Services`, 605 U.S. 303 (2025), as a potential summary-vacatur counterweight ("almost all of my 0.7% sits" in a CFR followed by summary vacatur) without noticing that `Ames` was decided in June 2025 — a full year *before* the Fourth Circuit's June 9, 2026 opinion — and addressed prima facie background-circumstances rules rather than third-party employer notice.
- **Unproductive corpus queries:** Its two `fedcourts query` attempts in `retrieval.md` used an invalid `--era` argument on the first call and a caption-matching `--query "Title VII"` filter on the second, yielding no relevant comparators, and it performed no external legal lookup.

## Forecast Document Review (`predicted_reasoning_quality`: `0.90`)

Graded against the resolved docket (`2026-12-14.json` and `outcome.json`), `claude-baseline`'s `predicted_reasoning.md` is crisp, specific, and completely accurate on every unconditional docket call:
1. **Disposition and order-list date (`borne-out`):** Committed directly to denial at the December 11, 2026 Conference appearing on the December 14, 2026 order list — matching `resolved_at: "2026-12-14"` and `Dec 14 2026: Petition DENIED.` to the exact day.
2. **Further distributions (`borne-out`):** Committed to zero further distributions/relists and disposition at first conference (`signals.distribution_count = 1`).
3. **CVSG (`borne-out`):** Committed to no CVSG (`signals.cvsg_date = null`).
4. **Conditional grant-side QP narrowing and summary route (`unresolved`):** Framed explicitly in the counterfactual ("The Court will not take it. If it did..."), so left `unresolved` without penalty on a one-line cert denial.
5. **Separate writings (`borne-out`):** Committed unequivocally to no dissent from, or statement respecting, the denial (`noted_dissent_from_denial = false`).

Every testable central claim in the forecast document was committed cleanly and borne out with nothing contradicted, placing it squarely in the `0.90` rubric band.

## Big-Case Dimension (`big_case.evaluator_score`: `0.08`)

Formed independently of the candidates' scores from the record and post-decision outcome, this case scores `0.08` on the `0–1` stakes scale: an unpublished, non-precedential summary-judgment affirmance turning on case-specific student-discipline referrals and a sham-affidavit exclusion, with zero amicus participation, a waived response, and first-conference denial leaving no doctrinal footprint beyond the parties.

## Leakage Audit (`leakage_suspected`: `false`)

`retrieval_log.json` confirms `mode: "forward"` with `run_id: "20261203T142436Z"` (`created_at: "2026-12-03T00:00:00Z"`), eleven days prior to `resolved_at: "2026-12-14"` and eight days prior to the December 11, 2026 Conference. All six logged shell calls were local reads and `fedcourts query` invocations (`result_capture_coverage: 1.0`), with zero MCP or web calls. No outcome material existed or was retrieved (`retrieved_outcome_material: false`, `influenced_prediction: "not_applicable"`).
