# Evaluation of `codex-baseline` — *Craig R. Becker v. United States* (`evt-petition-arrival-disposition`)

## Outcome and Quantitative Summary

- **Stage / Moment:** `cert` / `arrival`
- **Outcome:** `denied` (`actual_granted = 0`, `resolved_at = 2026-12-07`, `distribution_count = 1`, `cvsg_date = null`, `noted_dissent_from_denial = false`)
- **Prediction:** `denied` (`probability = 0.02`, `correct = 1`, `brier_score = 0.0004`)

`codex-baseline` called the certiorari denial accurately with a well-calibrated low grant probability (`0.02`), moving decisively in the right direction below the stamped segment base rate. Its secondary probabilities (`relist-increment = 0.95` from an arrival count of zero, `cvsg-increment = 0.002`, `dissent-from-denial = 0.03`) also aligned cleanly with how the docket resolved (one conference distribution, no CVSG, and no noted dissent).

## Base-Rate Grounding and Legal Analysis (`reasoning_quality = 0.88`)

Because the repository's committed statpack has refreshed since `codex-baseline` ran in `20261021T191329Z`, base-rate usage was verified via `fedcourts statpack-at` against the exact historical statpack build in force at prediction time (`eb6830084a187953fd58b91cb3c9125fc6775a7b`, digest `sha256:f6c3af155898c161beb3ba174781949a02784094085267d79a074680a859b1ba`). Every count and pooled figure `codex-baseline` cited from the `sal-v4` `baseline` risk-set (`reached`) series across strictly prior Terms (OT2017–OT2025) matches that build verbatim. `codex-baseline` properly classified the servicemember petitioner as a private party rather than a federal petitioner, distinguished the arrival risk-set anchor from terminal zero-relist and no-CVSG cuts, and adjusted downward below the stamped segment base rate for sound case-specific reasons.

On the merits and vehicle analysis, `codex-baseline` read both the petition and the appendix with unusual care:
- It checked *Holmes v. South Carolina*, 547 U.S. 319, 326–31 (2006), directly on CourtListener and pinpointed why the lower court's recognition of a trial-level hearsay-exception mix-up did not establish a *Holmes* violation: *Holmes* invalidates arbitrary rules keyed to prosecution strength while preserving ordinary Rule 403 balancing for remoteness, issue confusion, and marginal probative value, and here 11 of the 13 pages of Defense Exhibit H were admitted alongside the defense expert's testimony.
- It demonstrated exemplary epistemic discipline on the provisioned text boundaries, catching both (a) the explicit `[pipeline note]` text-cap cut at App. 104 inside the NMCCA's Rule 403 discussion (declining to treat the petition's advocacy characterization of App. 104–106 as verified opinion text while cross-checking what App. 99 and App. 201 independently confirmed) and (b) the discrepancy between the petition's claim of life without parole and the NMCCA opinion's sentencing statement at App. 6 ("life with the possibility of parole").

Two omissions keep `reasoning.md` just short of the very top tier. First, after its web query for `28 U.S.C. § 1259` returned no content, `codex-baseline` never analyzed the statutory jurisdictional posture—specifically, how the FY2024 NDAA amendment to 28 U.S.C. § 1259(3) expanded Supreme Court certiorari jurisdiction to CAAF denials of review, swelling the CAAF arrival pool with unscreened error-correction petitions. Second, it did not draw on the NMCCA opinion's broader factual summary (App. 10–20, 72–95) showing overwhelming harmless-error vehicle barriers, nor did it anticipate the routine Solicitor General waiver dynamic on fact-bound criminal petitions.

## Predicted reasoning

`predicted_reasoning.md` receives **`0.72`**. Its central commitments on the disposition and conference path were specific and borne out:
1. **Certiorari denial without separate writing** (`borne-out`): forecast denial with no noted dissent or statement respecting denial, matching the clean December 7, 2026 denial order.
2. **Single distribution and first-conference disposition** (`borne-out`): explicitly distinguished the `0.95` increment from zero arrival distributions from an actual post-conference relist (~`0.08`) and predicted disposition at the first conference to which the petition was submitted (`distribution_count = 1`, distributed Nov. 10 for the Dec. 4 conference and denied Dec. 7).
3. **No CVSG** (`borne-out`): correctly explained why no invitation to the Solicitor General would issue when the United States is respondent (`cvsg_date = null`).

One concrete secondary procedural call failed (`not-borne-out`): `codex-baseline` assumed "ordinary briefing and no substantial extensions" past the November 20, 2026 response due date and therefore forecast disposition in January–March 2027, missing the standard government waiver path (the Solicitor General waived response on November 5, 2026, resulting in a December 7, 2026 denial). Its conditional grant-scope and summary-vs.-plenary discussion remained `unresolved`. Under the rubric anchor for specific central claims that held alongside one failed secondary procedural call (`0.75`), tempered slightly by the narrow discriminating surface of a routine summary denial, `0.72` reflects the document accurately.

## Leakage Assessment

`retrieval_log.json` records `mode: "forward"` (`run_id: 20261021T191329Z`, `result_capture_coverage: 1.0`). The forecast ran on October 21, 2026—the day of docketing and nearly seven weeks before the December 7, 2026 denial—and every captured call touched only provisioned arrival inputs, the committed statpack, three empty general-law web queries, and *Holmes v. South Carolina* (2006) on CourtListener. No `data/qp-topics/` paths were accessed and no outcome material existed (`retrieved_outcome_material = false`, `influenced_prediction = "not_applicable"`, `leakage_suspected = false`).
