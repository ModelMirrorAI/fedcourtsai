# Evaluation of `gemini-baseline` (`scotus/9026000170`, `evt-petition-disposition`)

## Outcome and Quantitative Summary

- **Stage:** `cert` (`moment: distribution`, `mode: forward`)
- **Predicted / Actual Disposition:** `denied` / `denied` (`correct = 1`)
- **Predicted Grant Probability:** `0.08` against `actual_granted = 0` (`brier_score = 0.0064`, evaluated for skill against the stamped segment base rate)
- **Reasoning Quality:** `0.56`
- **Predicted Reasoning Quality:** `0.58`

## Assessment of `reasoning.md`

`gemini-baseline` reached a sensible bottom-line probability (`0.08`) and correctly diagnosed two key procedural mechanics, but its brief rationale (`~230` words) suffered from an improper statpack base-rate read, a factual misreading of the docket snapshot, and major analytical omissions (`0.56`):

1. **Base-rate error (checked against reconstructed statpack build `1c4f550b7b75`):** Reconstructing the statpack in force at prediction time (`1c4f550b7b75`, `sha256:6686e96900da7521a4a61b621aa78c4a04231c24a834f547cd36848f501f675e`) shows where `gemini-baseline`'s cited "`~0.9%` for private petitioners" in the `baseline` band came from: it read the single-Term OT2025 leading *terminal* `baseline` figure (`0.9% (n=865)`) rather than pooling strictly prior Terms on the bracketed risk-set (`reached`) column that the `sal-v4` table caption specifies for cells carrying a frozen band at prediction. Starting from `0.9%` left an unquantified ~9x leap to `0.08`. (The cell's own skill anchor is the harness's stamped segment base rate.)
2. **Factual misreading of the VLSI docket entry:** `gemini-baseline` asserted unconditionally that "VLSI Technology filed an amicus brief in support of the petitioner, adding to the vehicle's viability." On the October 6, 2026 snapshot, the September 29 docket entry actually stated `"Amicus brief of VLSI Technology LLC not accepted for filing. (October 08, 2026)"`—an unaccepted filing does not bolster vehicle viability.
3. **Omissions vs. strengths:** On the positive side, `gemini-baseline` crisply identified why `relist-increment` (`0.99`) was virtually certain once the August 28 Call for Response pulled the case past the September 28 conference until the Solicitor General's October 28 response, why `cvsg-increment` (`0.01`) was redundant with the United States already appearing as a respondent, and why *Cuozzo*, *Thryv*, and the lack of a circuit split heavily favored denial despite the agency's admission of error. However, `reasoning.md` completely omitted the USPTO's late-2025 de-designation of *SharkNinja* (a central non-recurrence argument in Qualcomm's provisioned BIO), overlooked the prior *Dolby* and *ESIP Series 2* cert denials cited in the BIO, gave no rationale at all for `summary-disposition-route` (`0.05`) or `dissent-from-denial` (`0.02`), and left `big_case_rationale` null.

## Predicted reasoning

`gemini-baseline`'s forecast document (`predicted_reasoning.md`) receives `0.58`. Graded strictly as a standalone forecast document—independently of `prediction.json` and `reasoning.md`—its central strength and central limitation balance out just above the `0.50` anchor:

- **Omission of an explicit disposition commitment:** Remarkably, `predicted_reasoning.md` itself never commits to whether the Court will grant or deny certiorari. Its first paragraph traces the post-CFR distribution schedule "before a decision on the petition," and its second paragraph frames both outcomes conditionally (*"If granted, the Court would likely take..."* and *"Should the Court deny review, expect no separate writing..."*). Under the forecast-document rubric, hedging or omitting a direct commitment on the primary disposition caps how high the document can score, even though `prediction.json` separately recorded `denied`.
- **Concrete procedural and denial-contingent claims (`borne-out`):** Within what it *did* commit to, `gemini-baseline` got its concrete procedural calls right: (1) post-CFR redistribution for a conference in late 2026 (`Nov 17 2026` distribution for the `12/4/2026` conference); (2) one or two further distribution increments beyond that post-briefing distribution before decision (satisfied on the distribution count, as a `Dec 03 2026` `"Rescheduled."` entry led to one additional `Dec 07 2026` distribution for the `12/11/2026` conference—`distribution_count: 3`—before the `Dec 14 2026` denial, albeit via a pre-conference reschedule rather than a post-conference relist); (3) no CVSG because the United States was already a party respondent (`cvsg_date: null`); and (4) conditional on denial, no separate writing because the dispute presented technical patent procedure rather than an ideological divide (`noted_dissent_from_denial: false`).
- **Grant-conditional scope/GVR remarks (`unresolved`):** Never tested because certiorari was denied.

Because its procedural and no-dissent commitments were specific and borne out, it clears the generic `0.50` anchor, while failing to commit in `predicted_reasoning.md` to denial itself (or to what the forthcoming October 28 SG response would argue) holds the grade to `0.58`.

## Leakage and Big-Case Notes

- **Leakage (`leakage_suspected = false`):** Forward prediction (`2026-10-06`) run over two months before the December 14, 2026 denial. While `result_capture_coverage` is `0.0` (an engine telemetry shape with `unobserved` outputs), grading every call on its query confirms that all 31 calls were local shell/file reads and writes confined to the provisioned case record, schemas, and `metrics/statpack.md`, with zero external retrieval and zero reads under `data/qp-topics/`.
- **Big-case read (`0.24`):** Independent case-level stakes assessment reflecting a clean doctrinal question on the outer boundary of 35 U.S.C. § 314(d) tempered by the USPTO's prior rescission of *SharkNinja*, zero accepted cert-stage amicus briefs, lack of time-bar or estoppel stakes below, and an unremarked denial.
