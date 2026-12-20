# Evaluation of `claude-baseline`

## Outcome and Quantitative Scoring

- **Cell stage and baseline ownership:** This event (`scotus/9526000800`, `evt-motion-disposition`) is an **interim-stage** cell (`stage: interim`). Under the interim-stage contract, `segment_base_rate` and `brier_skill_score` are computed and stamped by the harness from the committed statpack's strictly-prior application-Term substantive pool (`base_rate_basis` is `null` because applications carry no salience band; the OT2016–OT2025 pool in `metrics/statpack.md` clears the registered resolved-count floor).
- **Accuracy and Brier score:** `outcome.json` records `interim_reading: "denied"` and `interim_granted: 0` (`actual_disposition: "denied"`, `actual_granted: 0`, `resolved_at: "2026-12-05"`). `claude-baseline` predicted `predicted_disposition: "denied"` (`granted: 0`) with `probability: 0.02`, yielding `correct = 1` and `brier_score = 0.0004`, strongly outperforming the stamped segment base rate.

## Assessment of `reasoning.md` (`reasoning_quality = 0.84`)

`claude-baseline` wrote a clear, well-calibrated rationale that identified the main structural and case-specific drivers accurately, though with shallower primary-source verification than the other candidates:

- **Base-rate and case-specific synthesis:** `claude-baseline` properly separated the overall interim pool from the `private` + `capital` prisoner stay cut in `metrics/statpack.md` (noting the asymmetric success rate of state vacatur applications) and stepped down to `0.02` on three sound grounds: (1) the full Court's denial without noted dissent in `No. 26A785` the day before on the same core timing equity; (2) the doctrinal weakness of the *Lonchar v. Thomas* argument once the district court denied the § 2241 petition on the merits under *Burns v. Wilson* rather than dismissing an unresolved petition; and (3) the poor vehicle posture for revisiting *Burns*, including the Supreme Court's March 31, 2025 denial of direct-review certiorari (`145 S. Ct. 1470`) on the underlying courtroom-closure claim and the *Bucklew*/*Hill* presumption against last-hour delay.
- **Procedural signal calibration:** Its increment probabilities (`referral-increment = 0.97`, `response-requested-increment = 0.15`, `amicus-increment = 0.02`) and low separate-writing rates aligned tightly with the actual docket sequence (`referred_to_court: true`, `response_requested: false` with an uninvited SG opposition, `amicus_briefs: 0`, silent order).
- **Limitations:** Unlike `codex-baseline` and `gemini-baseline`, `claude-baseline` never retrieved or read the actual December 5 District of Kansas and Tenth Circuit orders — neither via the lower-court appendix PDF linked in `2026-12-05.json` nor via CourtListener RECAP — relying instead on `application.txt`'s characterization of the rulings below. In addition, after a CLI flag error (`--era modern`), `claude-baseline` dropped broader corpus checks on recent capital applications and anchored its procedural signal estimates on `No. 26A785` alone.

## Predicted reasoning (`predicted_reasoning_quality = 0.98`)

Graded strictly against the staged post-resolution record (`outcome.json` and `record/snapshots/2026-12-05.json`), `claude-baseline` produced the single most prescient `predicted_reasoning.md` in the cohort — matching not only every procedural step and timing detail, but even the simultaneous denial of the linked certiorari petition in the exact standard order formula:

1. **Denial of both the stay and the linked certiorari petition in the standard referred-to-the-Court form (`borne-out`):** Entry 3 of `2026-12-05.json` reads verbatim: *"Application (26A800) for stay of execution of sentence of death presented to Justice Gorsuch and by him referred to the Court is denied. The petition for a writ of certiorari is denied."* `claude-baseline` was the only predictor to forecast both the exact referred-to-the-Court one-line order structure and the simultaneous denial of `No. 26-6325` in the same order.
2. **No formal response call, with uninvited opposition or direct action (`borne-out`):** `interim_signals.response_requested = false`, and respondent filed an unsolicited opposition on December 5 (`2026-12-05.json` Entry 1).
3. **Full-Court referral by Justice Gorsuch (`borne-out`):** `interim_signals.referred_to_court = true` (`2026-12-05.json` Entry 2).
4. **Zero amicus filings and December 5 resolution (`borne-out`):** `interim_signals.amicus_briefs = 0` and `resolved_at = "2026-12-05"`.
5. **Silent order with no separate writings or noted dissents (`borne-out`):** `noted_dissent_from_denial = null`, `votes = []`, and `writing_roles = null`.

## Leakage Check

Clean `forward` run (`leakage_suspected = false`, `influenced_prediction = "not_applicable"`, `retrieved_outcome_material = false`). All 11 calls in `retrieval_log.json` carry full result capture (`result_capture_coverage = 1.0`) between `17:39Z` and `17:42Z` on December 5, 2026 before `No. 26A800` resolved; external lookups touched only the prior application `No. 26A785` (resolved December 4) and an empty corpus query for `No. 26-6325`.
