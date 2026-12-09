# Evaluation of `codex-baseline` (`scotus/73500260` — `evt-petition-disposition`)

## Quantitative Outcome Summary

- **Stage:** `cert` (`kind: petition`, `moment: distribution`)
- **Predicted disposition / probability:** `"denied"`, `P(grant) = 0.13`
- **Actual outcome:** `"denied"` (`actual_granted = 0`, `resolved_at = "2026-12-07"`, `noted_dissent_from_denial = false`, `distribution_count = 2`, `cvsg_date = null`)
- **Accuracy (`correct`):** `1`
- **Brier score (`brier_score`):** `0.0169`

## Base-Rate Verification and Rationale Assessment (`reasoning_quality = 0.84`)

Because `metrics/statpack.md` on the evaluation checkout differs from the build in force at prediction time (`20261025T012628Z`), base-rate usage was checked via `fedcourts statpack-at` against prediction-time build `eb6830084a187953fd58b91cb3c9125fc6775a7b` (`sha256:f6c3af155898c161beb3ba174781949a02784094085267d79a074680a859b1ba`). Against that build, `codex-baseline` correctly identified the `sal-v4` `baseline` risk-set (`[reached]`) series, pooled the eight strictly prior Terms (OT2017–OT2024) while explicitly excluding OT2025 and OT2026 in conformity with the stamped segment base rate design, and transparently noted the rounding approximation inherent in weighting printed table percentages.

`codex-baseline`'s doctrinal analysis in `reasoning.md` showed strong independent legal research:

1. **Testing the Fourth Circuit Split via *Air Evac*:** Rather than accepting petitioners' characterization of *Harper v. Public Service Comm'n of West Virginia*, 396 F.3d 348 (4th Cir. 2005), at face value, `codex-baseline` retrieved the Fourth Circuit's subsequent opinion in *Air Evac EMS, Inc. v. McVey*, 37 F.4th 89 (4th Cir. 2022), showing that the Fourth Circuit itself treats *Harper* as confined to unusual circumstances and recognizes *NOPSI*'s rejection of case-by-case balancing of state and federal interests. Respondent's November 2, 2026 Brief in Opposition later relied on *Air Evac* for the same point to dismantle the claimed split.
2. **Doctrinal Framing under *Sprint* and Lower-Court Posture:** `codex-baseline` accurately analyzed *Sprint Communications, Inc. v. Jacobs*, 571 U.S. 69 (2013), noted that the Third Circuit decision was expressly nonprecedential, and observed that the panel relied on both generic consumer-protection interests and an earlier Third Circuit precedent involving the same lenders.

Two omissions kept `reasoning.md` below the very top tier and contributed to a somewhat generous upward adjustment (`0.13`) from the stamped segment base rate:

1. **Overlooked Favorable Hearing-Examiner Ruling:** `codex-baseline` did not mention that in April 2026 the Pennsylvania administrative hearing examiner had issued a proposed report and order *dismissing the Order to Show Cause in Petitioners' favor* for lack of evidentiary nexus to Pennsylvania (Pet. 14–15)—a major vehicle/ripeness obstacle to cert review.
2. **No Corpus Check on Prior Cert Denial (`21-1262`):** `codex-baseline` did not check the prior Supreme Court disposition of the earlier subpoena phase (*TitleMax of Delaware, Inc. v. Vague*, No. 21-1262), explicitly leaving its subsequent history unverified despite having corpus access.

## Predicted reasoning

`predicted_reasoning_quality = 0.82`. Graded solely on `predicted_reasoning.md`, all testable central claims held up against the staged outcome and decided docket:

- **Denial without separate writing and no CVSG:** `codex-baseline` clearly committed to certiorari being denied without a separate writing (`actual_disposition = "denied"`, `noted_dissent_from_denial = false`) and without a Solicitor General invitation (`cvsg_date = null`).
- **Post-BIO redistribution trajectory:** `codex-baseline` accurately distinguished the expected post-BIO redistribution from a substantive conference relist, predicting at least one additional distribution following the November 2 opposition and any reply, no prolonged series of substantive relists, and final disposition in the late-November 2026 through January 2027 window. The petition was redistributed once on November 17 for the December 4 conference and denied on December 7, 2026 (`distribution_count = 2`).
- **Conditional grant scope and route:** Its forecast of plenary review on a neutrally reformulated *Younger* question was expressly conditional on a grant and is recorded as `unresolved`. Because its procedural timeline and relist call were slightly broader and more hedged ("probably one before disposition in late November 2026 through January 2027 ... although one further conference after redistribution is plausible") than a pinpointed first-post-BIO-conference call, it earns `0.82`.

## Leakage Review

- **Mode:** `forward` (`2026-10-25` run and snapshot; resolved `2026-12-07`).
- **Assessment:** `retrieved_outcome_material = false`, `influenced_prediction = "not_applicable"`, `leakage_suspected = false`. All local shell reads in `retrieval_log.json` are captured (`result_capture_coverage = 0.846`) and inspect only workspace prompts, schemas, `metrics/statpack.md`, and provisioned case files; the web-search/fetch queries targeted only *Sprint* (2013) on `govinfo.gov` and *Air Evac* (2022) on `ca4.uscourts.gov`, with zero queries concerning this petition's post-snapshot docket.
