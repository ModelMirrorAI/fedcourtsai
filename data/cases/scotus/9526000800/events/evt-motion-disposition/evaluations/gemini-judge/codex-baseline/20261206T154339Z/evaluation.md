# Evaluation of `codex-baseline`

## Outcome and Quantitative Scoring

- **Cell stage and baseline ownership:** This event (`scotus/9526000800`, `evt-motion-disposition`) is an **interim-stage** cell (`stage: interim`). Under the interim-stage contract, `segment_base_rate` and `brier_skill_score` are computed and stamped by the harness from the committed statpack's strictly-prior application-Term substantive pool (`base_rate_basis` is `null` because applications carry no salience band; the OT2016–OT2025 pool in `metrics/statpack.md` clears the registered resolved-count floor).
- **Accuracy and Brier score:** `outcome.json` records `interim_reading: "denied"` and `interim_granted: 0` (`actual_disposition: "denied"`, `actual_granted: 0`, `resolved_at: "2026-12-05"`). `codex-baseline` predicted `predicted_disposition: "denied"` (`granted: 0`) with `probability: 0.03`, yielding `correct = 1` and `brier_score = 0.0009`, substantially outperforming the stamped segment base rate.

## Assessment of `reasoning.md` (`reasoning_quality = 0.86`)

`codex-baseline` delivered a concise, empirically grounded, and well-verified rationale:

- **Base-rate framing:** `codex-baseline` cleanly distinguished the scored substantive interim pool from the `private` + `capital` prisoner reference class in `metrics/statpack.md`, explaining the crucial structural asymmetry inside capital applications (government motions to vacate lower-court stays succeed far more often than prisoner requests to stay executions) before adjusting downward on case-specific grounds.
- **Primary-source verification:** Rather than relying solely on the applicant's characterization in `application.txt`, `codex-baseline` fetched and read the lower-court appendix PDF linked in the opening arrival entry of `2026-12-05.json` (containing the December 5 District of Kansas and Tenth Circuit orders) as well as the docket of the preceding stay application (`No. 26A785`, denied December 4 without noted dissent). That allowed `codex-baseline` to pinpoint why *Lonchar v. Thomas*, 517 U.S. 314 (1996), failed below — the district court adjudicated all five habeas grounds rather than dismissing an unresolved petition on ad hoc equitable grounds, and counsel identified no concrete new claim they would add with further time.
- **Procedural signal calibration:** By comparing `26A785`'s sequence (an unsolicited government response without a formal request, full-Court referral, and zero amicus briefs) against raw statpack escalation counts, `codex-baseline` calibrated `referral-increment` (`0.98`), `response-requested-increment` (`0.20`), and `amicus-increment` (`0.03`) in the exact direction the docket resolved (`referred_to_court: true`, `response_requested: false`, `amicus_briefs: 0`).
- **Limitations:** Unlike the strongest analysis in this cohort, `codex-baseline` missed a major structural reason why the *Burns v. Wilson* vehicle was fatally weak: unlike state prisoners on first federal habeas review, the Court of Appeals for the Armed Forces had already adjudicated all five claims on direct review and the Supreme Court itself had already exercised direct certiorari jurisdiction under 28 U.S.C. § 1259 and denied certiorari on the exact public-trial claim in March 2025 (*Hasan v. United States*, No. 24-5225, 145 S. Ct. 1470) — a central pillar of the Solicitor General's actual opposition (`application-response.txt`). Leaving `probability` at `0.03` and `response-requested-increment` at `0.20` with less than four hours before execution and after a unanimous denial the day prior was also slightly conservative.

## Predicted reasoning (`predicted_reasoning_quality = 0.94`)

Graded strictly against the staged post-resolution record (`outcome.json` and `record/snapshots/2026-12-05.json`), `codex-baseline`'s `predicted_reasoning.md` held up across every testable procedural and dispositive commitment it made:

1. **Full-Court referral (`borne-out`):** Justice Gorsuch referred Application No. 26A800 to the full Court (`interim_signals.referred_to_court = true`).
2. **Unsolicited Government response without a formal call (`borne-out`):** `codex-baseline` specifically forecast no formal call for a response and expected the Government to respond on the abbreviated schedule "probably on its own initiative," matching both `interim_signals.response_requested = false` and Entry 1 of `2026-12-05.json` (`Response to application from respondent Colonel Andrew Sergent filed`).
3. **Zero amicus briefs (`borne-out`):** `interim_signals.amicus_briefs = 0`.
4. **Same-day short unsigned denial (`borne-out`):** On December 5, 2026, the Court denied the stay in a brief unsigned order with no separate opinion or noted dissent (`noted_dissent_from_denial = null`, `writing_roles = null`).
5. **Internal rationale of the Justices (`unresolved`):** Because the Court issued a summary two-sentence unsigned docket order with no opinion, the second paragraph's account of what persuaded the Justices is `unresolved` on the staged record (and not a miss). Only the simultaneous denial of the linked certiorari petition in the same docket order went unmentioned.

## Leakage Check

Clean `forward` run (`leakage_suspected = false`, `influenced_prediction = "not_applicable"`, `retrieved_outcome_material = false`). Tool calls ran between `17:40Z` and `17:42Z` on December 5, 2026, prior to the scheduled 1:00 PM CST execution and resolution of No. 26A800, touching only `26A785` (resolved December 4), the opening arrival appendix of `26A800`, and local statpack data.
