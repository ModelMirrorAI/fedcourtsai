# Evaluation of `codex-baseline` — `scotus/9026000279` (`evt-petition-disposition`)

## Quantitative Summary

- **Stage / Event:** Certiorari disposition (`stage: cert`, `moment: distribution`, forward mode).
- **Predicted vs. Actual Disposition:** Predicted `"denied"` with grant probability `p = 0.12` (`granted: 0`); actual outcome `"denied"` (`actual_granted = 0`, `disposition_basis = "standard"`, `resolved_at = "2026-12-07"`).
- **Accuracy (`correct`):** `1` (exact label match on `"denied"`).
- **Brier Score (`brier_score`):** `(0.12 - 0)^2 = 0.0144`.
- **Segment Base Rate & Skill:** `segment_base_rate`, `brier_skill_score`, and `base_rate_basis` are left `null` for the harness stamp on this cert cell (`claim_scores` is likewise harness-computed over the declared cert claim set: `disposition = 0.12`, `relist-increment = 0.40`, `cvsg-increment = 0.002`, `summary-disposition-route = 0.62`, `dissent-from-denial = 0.18`, plus `order-writers`). The candidate set its grant probability above the stamped segment base rate while keeping it below the `cert_amicus_line` `some`-arm reference. All statpack figures cited in `reasoning.md`—including its reconciliation of the `sal-v8` markdown heading against `sal-v9` in `statpack.json`—were verified against its contemporary statpack build (`a0d62ae61654`, reconstructed via `fedcourts statpack-at`).

## Reasoning Critique (`reasoning_quality`: `0.86`)

`codex-baseline` produced the cleanest, most accurate legal and record analysis of the cohort, free of factual or citation errors:

- **Primary-record precision:** Unlike peers that either skipped the opinion text or introduced citation/witness-count slips, `codex-baseline` cross-checked the staged Fifth Circuit decision against the petition appendix (`Pet. App. 13a–25a`, `33a–36a`, `57a–59a`, `224a`, `272a`) and stated every procedural and trial-record fact accurately: Frumencio Reyes handled 25 of the State's 40 witnesses across the guilt and penalty phases under an enforced one-lawyer-per-witness local rule; Judge Richman found actual *Strickland* prejudice without needing *Cronic*'s presumption; rehearing en banc was denied without a poll; the Texas Court of Criminal Appeals expressly declined to adopt the state trial court's performance findings while denying relief on the record before it; and Reyes's 2019 affidavit was excluded.
- **Doctrinal and precedent sharpness:** Retrieving *Woods v. Donald*, 575 U.S. 312 (2015), directly via CourtListener MCP and *Andrew v. White* (No. 23-6573) via `fedcourts query`, the candidate neither misattributed *Woods* to Judge Jones's opinion nor treated *Andrew* as an intervening-law GVR trigger—explicitly noting that *Andrew* preceded the Fifth Circuit decision, so any summary intervention would have had to be a per curiam vacatur correcting the panel's treatment of existing § 2254(d)(1) law, while also pinpointing why *Woods* (examining exactly which testimony counsel missed) and the inability to tie specific dozing episodes to missed questions or objections defeated certworthiness.
- **Base-rate discipline & minor calibration drag:** Using statpack build `a0d62ae61654`, the candidate verified both `sal-v8` and `sal-v9` `baseline` JSON rows and noted the overlap between the `2+` amicus and capital cuts. Its `dissent-from-denial` (`0.18`) was the best-calibrated in the cohort, though its headline grant probability (`0.12`) and `relist-increment` (`0.40`) were slightly generous given the unpolled Fifth Circuit en banc denial and the double *Cronic*/*Strickland* hurdle, and its `big_case_score` (`0.64`) was high relative to its own observation that the local courtroom rule narrowed any decision's reach.

## Predicted Reasoning (`predicted_reasoning_quality`: `0.88`)

`predicted_reasoning.md` was concise, direct, and unhedged on every dimension that the December 7, 2026 denial order actually resolved:

1. **Certiorari denied (`borne-out`):** Committed cleanly to denial (`actual_disposition: "denied"`).
2. **Immediate post-December 4 denial with zero further distributions (`borne-out`):** Committed without hedging to denial *"after that conference, with zero further distributions"* (`distribution_count: 1`, `resolved_at: "2026-12-07"`). On a paid capital petition with two prominent institutional amici and a 60-page appendix dissent below, calling zero relists cleanly was genuinely discriminating.
3. **No CVSG (`borne-out`):** Committed cleanly to no call for the Solicitor General's views (`cvsg_date: null`), a low-difficulty baseline call.
4. **No separate writing (`borne-out`):** Committed cleanly to *"and no separate writing"* (`noted_dissent_from_denial: false`), relegating Justice Sotomayor strictly to a conditional fallback (*"If a Justice writes on denial..."*) rather than hedging away a third of the forecast in prose.
5. **Conditional grant narrowing and summary vacatur route (`unresolved`):** The second paragraph addressed what the Court would do *if* it took the case; because certiorari was denied, that conditional paragraph was never tested and earns neither credit nor penalty.

Every unconditional commitment in `predicted_reasoning.md` was specific, unhedged, and borne out—including both discriminating cert-denial calls (zero further distributions past December 4 and no separate writing). Because a one-line cert denial leaves no reasoning text to test further, `0.88` sits appropriately in the upper band between `0.75` and `1.0`.

## Leakage Check

- **Mode:** `forward` (`run_id` executed on `2026-11-25`, twelve days before the `2026-12-07` denial order, against `2026-11-25.json`).
- **Audit of `retrieval_log.json` and prose:** All 41 logged tool calls ran on `2026-11-25T14:35–14:42Z` (`result_capture_coverage: 0.537`). Corpus and CourtListener MCP lookups retrieved only prior Supreme Court authorities (*Andrew v. White*, No. 23-6573; *Woods v. Donald*, 575 U.S. 312 (2015); and a zero-hit opinion search for *McFarland v. Lumpkin*). No reads of `data/qp-topics/` and no post-event or outcome-revealing material occurred (`retrieved_outcome_material: false`, `influenced_prediction: "not_applicable"`, `leakage_suspected: false`).

## Salience / Big-Case Assessment (`evaluator_score`: `0.25`)

Formed independently from the case record and post-decision outcome: while *Alvarez v. Guerrero* carried capital stakes, prominent Supreme Court counsel, two institutional amici, and a substantial Fifth Circuit dissent on sleeping trial counsel, its legal reach was bounded by an idiosyncratic local one-lawyer-per-witness rule alongside active co-counsel, disputed post-trial juror affidavits, and doubly deferential AEDPA / *Strickland* prejudice review, resolving by an unremarked first-conference denial (`0.25`). `codex-baseline`'s `big_case_score` of `0.64` substantially overstated the broader doctrinal stakes even as its own rationale noted the narrowing effect of the local rule.
