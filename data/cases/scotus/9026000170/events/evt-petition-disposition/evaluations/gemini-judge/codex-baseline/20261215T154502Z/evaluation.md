# Evaluation of `codex-baseline` (`scotus/9026000170`, `evt-petition-disposition`)

## Outcome and Quantitative Summary

- **Stage:** `cert` (`moment: distribution`, `mode: forward`)
- **Predicted / Actual Disposition:** `denied` / `denied` (`correct = 1`)
- **Predicted Grant Probability:** `0.08` against `actual_granted = 0` (`brier_score = 0.0064`, evaluated for skill against the stamped segment base rate)
- **Reasoning Quality:** `0.86`
- **Predicted Reasoning Quality:** `0.72`

## Assessment of `reasoning.md`

`codex-baseline` produced a disciplined, methodologically rigorous rationale (`0.86`) grounded in the provisioned briefs and docket posture:

1. **Base-rate methodology (checked against reconstructed statpack build `1c4f550b7b75`):** Evaluated against reconstructed statpack build `1c4f550b7b75` (`sha256:6686e96900da7521a4a61b621aa78c4a04231c24a834f547cd36848f501f675e`), `codex-baseline` properly recognized that Federal Express is a private corporate petitioner in the frozen `sal-v4` `baseline` band, pooled the strictly prior Terms (OT2017–OT2025) risk-set (`reached`) column rather than terminal `baseline` rates, and clearly explained why descriptive circuit, relist-bucket, and CVSG cuts are population summaries rather than independent likelihood multipliers. (The cell's own skill evaluation uses the harness's stamped segment base rate.)
2. **Doctrinal and evidentiary rigor:** `codex-baseline` cleanly separated the USPTO's substantive policy reversal on § 312(a)(2) (rescinding *SharkNinja*) from its continued defense below of the § 314(d) jurisdictional bar under *Cuozzo* (specifically noting *Cuozzo*'s treatment of neighboring § 312(a)(3)) and *Thryv*. It also carefully weighed Qualcomm's vehicle arguments—good-faith RPI identification, availability of mandatory-notice amendment without losing the filing date, absence of time-bar or estoppel consequences, and non-recurrence following the policy rescission—without conflating partisan assertions with adjudicated facts.
3. **Limitations relative to top marks:** Unlike a complete synthesis of the provisioned opposition brief, `codex-baseline` did not discuss the Supreme Court's directly analogous cert denials in *Dolby Laboratories Licensing Corp. v. Unified Patents, LLC* (June 2026) and *ESIP Series 2* (2020) even though Qualcomm's BIO highlighted them. In addition, `codex-baseline` noted the September 29 VLSI amicus docket entry as supporting "some outside interest" without catching that the entry explicitly read `"not accepted for filing"`, and its `relist-increment` probability (`0.85`) left an overly wide 15% chance of zero further distributions despite an open October 28 SG response deadline after the initial conference date had passed. Even with those modest gaps, the legal reasoning and base-rate hygiene were very strong.

## Predicted reasoning

`codex-baseline`'s forecast document (`predicted_reasoning.md`) receives `0.72`. Evaluated solely on the text of `predicted_reasoning.md` against the staged record, its primary commitments were:

- **Disposition and November/December 2026 timing (`borne-out`):** Correctly committed to cert denial after completion of requested response briefing in November or December 2026 (`Petition DENIED` on December 14, 2026) and accurately framed the selection barriers (the § 314(d) institution-review bar, the rescinded agency policy, and case-specific disputes over the practical effect of the omitted RPI ruling).
- **Post-briefing distribution trajectory (`not-borne-out` on exact count; held in part on procedural character):** Committed specifically to "one additional distribution after briefing and then denial" (alongside an 85% probability of at least one additional distribution), explaining that post-briefing distribution would reflect completion of briefing rather than substantive multi-conference grant deliberation. That procedural insight was right, and `distribution_count` did exceed 1, but the specific point expectation of *one* additional distribution missed the December 3 `"Rescheduled."` entry and resulting December 7 third distribution (`Nov 17` for the `12/4` conference, `Dec 3` reschedule, `Dec 7` for the `12/11` conference; `distribution_count: 3`).
- **No CVSG (`borne-out`):** Correctly forecast that no CVSG would issue (`1%`) because the United States was already a party respondent filing ordinary party briefing (`cvsg_date: null`; federal BIO filed October 28, 2026).
- **No noted dissent or statement respecting denial (`borne-out`):** Correctly forecast no separate writing or noted dissent upon denial (`noted_dissent_from_denial: false`).

Its discussion of which question would be taken and plenary vs. corrective-remand summary routing was explicitly conditional on a grant that never occurred, earning neither credit nor penalty. Because the forecast document did not commit to what position the forthcoming October 28 Solicitor General response would take (leaving government support for remand as an open contingency) and its point forecast of a single post-briefing distribution held only in part, it sits cleanly just below the `0.75` anchor at `0.72`.

## Leakage and Big-Case Notes

- **Leakage (`leakage_suspected = false`):** Forward prediction (`2026-10-06T14:59:07Z`) executed more than two months before the December 14, 2026 denial. `retrieval_log.json` shows local repository reads explicitly pruning `data/qp-topics/*`, one general web search on `Thryv`/`Cuozzo` (unobserved provider-side call whose query targeted only 2016/2020 precedents), and one HTTP 429 throttled CourtListener lookup for `140 S. Ct. 1367` (*Thryv*).
- **Big-case read (`0.24`):** Independent case-level stakes assessment reflecting a clean doctrinal question on the outer boundary of 35 U.S.C. § 314(d) tempered by the USPTO's prior rescission of *SharkNinja*, zero accepted cert-stage amicus briefs, lack of time-bar or estoppel stakes below, and an unremarked denial.
