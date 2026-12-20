# Evaluation of `claude-baseline` — `scotus/73514289` (`evt-petition-disposition`)

## Outcome & Quantitative Summary

- **Case:** *StandWithUs Center for Legal Justice, et al. v. Massachusetts Institute of Technology*, No. 25-1404 (`scotus/73514289`)
- **Realized outcome (`2026-12-07`):** Petition **denied** (`actual_granted = 0`, `disposition_basis = "standard"`), after 6 distinct conference distributions (`distribution_count = 6`, up from 3 at prediction time), no CVSG (`cvsg_date = null`), and no noted dissent or separate writing (`noted_dissent_from_denial = false`).
- **Primary forecast:** `predicted_disposition = "denied"`, `probability = 0.30` (`granted = 0`) → **`correct = 1`**, **`brier_score = 0.09`**. Adjusting downward below the stamped segment base rate on account of the First Circuit's unchallenged alternative holding earned positive skill over the baseline on the realized denial and achieved the lowest primary Brier score in the cohort.
- **Statpack build checked for base-rate audit:** Prediction-time statpack build `a14b36a1e190` (`landed_at: 2026-10-12T17:55:06-04:00`), reconstructed via `fedcourts statpack-at`.

## Critique of `reasoning.md` (`reasoning_quality = 0.86`)

### Strengths
1. **Exact procedural and docket command:** `claude-baseline` accurately parsed the `2026-10-13` docket snapshot: three conference distributions (9/28 Long Conference — redistributed Sep 9 after the reply — followed by 10/9 and 10/16, i.e., **two relists**), MIT's initial waiver followed by the Court's July 28 response request, **eight** cert-stage amicus briefs supporting Petitioners, and experienced appellate opposition counsel (Unikowsky / Jenner & Block).
2. **Disciplined statistical anchoring:** Properly anchored on the strictly-prior `sal-v4` `high`-band `reached` rate pooled across Terms 2017–2024 in prediction-time statpack build `a14b36a1e190` (`314 / 898`), and explicitly cross-checked the `2`-relist row (`27.7%` granted + `13.3%` GVR) while explaining why that terminal-count bucket should *not* override the band anchor (both because it conditions on terminal relist count and because much of its GVR mass comes from hold-for-merits petitions that do not fit this case).
3. **Balanced, multi-pronged legal analysis:** Beyond diagnosing the First Circuit's independent deliberate-indifference holding (`Pet. App. 35a-39a`) and explaining why Petitioners' reply ("infection" of the deliberate-indifference analysis) reads more like an argument for vacatur than a clean cert question, `claude-baseline` also captured two crucial secondary weaknesses from the BIO: (a) the waiver dispute on Question Presented 2 (counsel's oral-argument disclaimer below that Title VI could compel suppression of protected speech), and (b) the BIO's critique that Petitioners' alleged `"5-3-4"` split on Question Presented 1 conflates Title VII and Title VI standards and fact-bound applications. Weighing those vehicle defects against strong upward attention signals produced a coherent, well-justified downward adjustment to `0.30`.

### Minor limitations
- `reasoning.md` is compact and did not independently verify *Davis v. Monroe County Board of Education*, 526 U.S. 629, 648–49 (1999), or examine the detailed seven-month remedial sequence in the appended First Circuit opinion (`Pet. App. 35a-37a`) and its appendix truncation cut.
- Treating a dissent from denial as `"my modal reading"` of the twice-relisted pattern (`0.50` conditional probability) slightly overstated how reliably early relists culminate in a published separate writing rather than quiet termination once chambers vet the vehicle obstacle.

## Critique of `predicted_reasoning.md` (`predicted_reasoning_quality = 0.78`)

Graded strictly against the realized outcome on `predicted_reasoning.md` alone:
- **Primary disposition (`borne-out`):** Correctly forecast denial (`P(grant) ≈ 0.30`) and clearly explained why the unchallenged deliberate-indifference alternative holding and QP 2 waiver dispute made the petition non-outcome-determinative.
- **Further conference distributions (`borne-out`):** Framed the relist commitment carefully as *"at least one further distribution after the 10/16 conference (≈55%)"*, noting that either path *"typically takes additional conferences"* — cleanly borne out by the three additional distributions (11/6, 11/13, and 12/4/2026) to `distribution_count = 6`.
- **No CVSG (`borne-out`):** Correctly forecast that a CVSG was unlikely (`≈6%`) given the Court's prior call for a response and self-initiated relists.
- **Conditional grant framing (`unresolved`):** Its nuanced prediction that a grant would take plenary review focused on a possibly reformulated QP 1 rather than QP 2 or a summary route was untested upon denial.
- **Separate writing upon denial (`not-borne-out`, honestly hedged):** Described a dissent or statement respecting denial (by Justices Thomas, Alito, and/or Gorsuch) as *"about a coin flip (≈50%)"* while calling the twice-relisted, no-CVSG posture *"the classic signature of a writing in progress."* No separate writing issued (`noted_dissent_from_denial = false`), but because the document honestly hedged that branch at 50/50 and got every other observable procedural and dispositive commitment right, it lands slightly above the `0.75` rubric anchor.

## Leakage Audit

- **Mode:** `forward` (`run_id = 20261013T174813Z`, nearly two months prior to the `2026-12-07` denial while the petition was genuinely open).
- **Capture coverage & verification:** `retrieval_log.json` has complete output capture (`result_capture_coverage = 1.0` across all 13 calls). Every tool invocation inspected only the provisioned cell directory, `metrics/statpack.md`, `fedcourts query --help`, and schema/path layout, with zero external web/MCP lookups and zero post-snapshot information (`retrieved_outcome_material = false`, `influenced_prediction = "not_applicable"`, `leakage_suspected = false`).
