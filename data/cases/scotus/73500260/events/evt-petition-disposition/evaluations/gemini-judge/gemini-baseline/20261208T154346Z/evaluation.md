# Evaluation of `gemini-baseline` (`scotus/73500260` — `evt-petition-disposition`)

## Quantitative Outcome Summary

- **Stage:** `cert` (`kind: petition`, `moment: distribution`)
- **Predicted disposition / probability:** `"denied"`, `P(grant) = 0.06`
- **Actual outcome:** `"denied"` (`actual_granted = 0`, `resolved_at = "2026-12-07"`, `noted_dissent_from_denial = false`, `distribution_count = 2`, `cvsg_date = null`)
- **Accuracy (`correct`):** `1`
- **Brier score (`brier_score`):** `0.0036`

## Base-Rate Verification and Rationale Assessment (`reasoning_quality = 0.93`)

Because `metrics/statpack.md` on the evaluation checkout has advanced beyond the `sal-v4` build in force when `gemini-baseline` ran (`20261025T012628Z`), base-rate usage was verified via `fedcourts statpack-at` against prediction-time build `eb6830084a187953fd58b91cb3c9125fc6775a7b` (`sha256:f6c3af155898c161beb3ba174781949a02784094085267d79a074680a859b1ba`). Against that build, `gemini-baseline` accurately read every Term row and denominator of the `sal-v4` `baseline` risk-set (`[reached]`) series strictly preceding Term 2025 (OT2017–OT2024), excluded OT2025/OT2026 from its pooled anchor in full conformity with the stamped segment base rate methodology, and properly cross-checked the Third Circuit and no-CVSG cuts.

Substantively, `gemini-baseline`'s legal and factual analysis in `reasoning.md` was outstanding and anticipated the arguments that later drove respondent's November 2, 2026 Brief in Opposition almost point-for-point:

1. **Prior Related Cert Denial (`21-1262`):** Using `fedcourts query`, `gemini-baseline` verified that in the earlier subpoena-enforcement phase of this exact dispute (*TitleMax of Delaware, Inc. v. Weissmann*, 24 F.4th 230 (3d Cir. 2022); cert. denied sub nom. *TitleMax of Delaware, Inc. v. Vague*, No. 21-1262, `scotus/72470586`), the Third Circuit had already issued a published merits ruling rejecting TitleMax's contention that Pennsylvania's usury inquiry regulated transactions "wholly outside" the Commonwealth, and the Supreme Court had denied certiorari after two distributions.
2. **State-Proceeding Vehicle Defect:** `gemini-baseline` spotted a critical detail on pages 14–15 of the Petition: in April 2026, Pennsylvania's administrative hearing examiner issued a proposed report and order *in Petitioners' favor* recommending dismissal of the Order to Show Cause in its entirety for insufficient proof of a Pennsylvania nexus. Even with agency exceptions pending before the Banking Commission, the realistic prospect that Petitioners could prevail within the state administrative process or on subsequent state judicial review severely undermined the urgency of federal equitable intervention.
3. **Non-Precedential Posture and Softness of the Alleged Split Post-*Sprint*:** `gemini-baseline` noted that the Third Circuit decision below (`2026 WL 49584`) was explicitly non-precedential under Third Circuit I.O.P. 5.7, that petitioners' principal contrary authorities (*Harper* (4th Cir. 2005) and *Seneca-Cayuga* (10th Cir. 1989)) predate *Sprint Communications, Inc. v. Jacobs*, 571 U.S. 69 (2013), and that every federal court to confront challenges to this Pennsylvania Order to Show Cause—across the Third Circuit, Fifth Circuit, and District of South Carolina—abstained under *Younger* and *NOPSI*'s "generic class of proceedings" standard.

Balancing the upward signals on the October 25 docket (the July 29 Call for Response after respondent's waiver, South Carolina's amicus brief, and experienced Supreme Court counsel) against these vehicle and split weaknesses, `gemini-baseline` resisted over-reacting to the post-waiver CFR and held its forecast (`0.06`) close to the stamped segment base rate.

## Predicted reasoning

`predicted_reasoning_quality = 0.86`. Graded solely on `predicted_reasoning.md`, every testable central claim was specific and borne out by the decided docket:

- **Post-BIO redistribution and terminal distribution count:** `gemini-baseline` specifically forecast that once the November 2, 2026 Brief in Opposition (and any cert reply) arrived, the Clerk would redistribute the petition for a conference in late November or December 2026, raising its terminal `distribution_count` from `1` to `2` without a subsequent substantive relist as the modal trajectory. That matched the actual sequence (`Nov 02 2026` BIO, `Nov 16 2026` reply, `Nov 17 2026` distribution for the `12/4/2026` conference, and immediate disposition with `distribution_count = 2`).
- **No CVSG and unannotated denial:** `gemini-baseline` unambiguously predicted no Solicitor General invitation (`cvsg_date = null`) and an unannotated cert denial (`actual_disposition = "denied"`, `noted_dissent_from_denial = false`), both of which held on December 7, 2026.
- **Conditional grant analysis:** Its discussion of plenary-versus-GVR routing and potential *NOPSI*/*Sprint* framing was explicitly conditioned on a grant that did not occur and is recorded as `unresolved` (earning neither credit nor penalty). Because redistribution after an already-scheduled November 2 CFR deadline and subsequent unannotated denial represented the modal cert path rather than a counter-consensus call on contested opinion text, the document sits solidly above the `0.75` anchor at `0.86`.

## Leakage Review

- **Mode:** `forward` (`2026-10-25` run and snapshot; resolved `2026-12-07`).
- **Assessment:** `retrieved_outcome_material = false`, `influenced_prediction = "not_applicable"`, `leakage_suspected = false`. Although `retrieval_log.json` carries `result_capture_coverage = 0.0` (every tool result `unobserved`, an engine standing shape), inspection of every logged query confirms that `gemini-baseline` accessed only provisioned files, the 2022 *Vague* docket (`21-1262`), generic 2020s corpus rows, and lower-court *Spicher* searches while the petition remained undecided for another six weeks.
