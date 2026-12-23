# Evaluation of `claude-baseline` — `scotus/9526000886` (`evt-motion-disposition`)

## Stage and quantitative summary

This cell evaluates an **interim-stage** event (`stage: interim`, `moment: arrival`) — Applicants Qingming Fang and Lei Wang's stay-of-mandate application (`No. 26A886`) submitted to Circuit Justice Kagan on December 17, 2026 and denied by Justice Kagan on December 22, 2026 (`actual_disposition: "denied"`, `interim_reading: "denied"`, `interim_granted: 0`, `response_requested: false`, `referred_to_court: false`, `amicus_briefs: 0`).

- **`correct` (`1`) and `brier_score` (`0.0004`):** `claude-baseline` predicted `"denied"` (`granted: 0`) with `probability: 0.02`. Against `outcome.interim_granted = 0`, `correct` is `1` and `brier_score` is `(0.02 - 0)^2 = 0.0004`, strongly outperforming the stamped segment base rate.
- **Harness-stamped baseline, skill, and claims:** Because this cell is interim, `segment_base_rate`, `brier_skill_score`, and `claim_scores` are left to the harness (`stamp-cell`), and `base_rate_basis` remains structurally `null` (an interim baseline is not a salience-band product). The committed statpack (`metrics/statpack.json`, matching `claude-baseline`'s frozen `statpack_digest`) carries a full `interim` section whose ten strictly-prior application-Terms (`OT2016`–`OT2025`) easily clear the 50-resolution floor with zero `finer_unread` rows in every Term, so no statpack refusal ground applies. `vote_accuracy`, `judgment_correct`, and `semantic_grades` are omitted/null on an interim cell.

## Reasoning quality (`reasoning_quality`: `0.72`)

`claude-baseline`'s `reasoning.md` reaches a well-calibrated conclusion through clean base-rate anchoring and sound high-level judgment, but stops well short of full record inspection or legal verification:

1. **Strengths:** `claude-baseline` properly anchored on the strictly-prior ten-Term (`OT2016`–`OT2025`) finer-reading interim statpack slice (`finer_unread = 0`) and narrowed appropriately to the `private`, non-capital (`unmarked`) applicant cell. Its downward adjustment to `0.02` identified key surface weaknesses: the unpublished Ninth Circuit memorandum below, the mismatch between general Convention-enforcement statements / an Eleventh Circuit domestic FAA decision and a true split on foreign-award confirmation judgments, the collateral-attack character of raising pre-arbitration payment evidence never presented in arbitration, the primarily monetary bankruptcy-distribution harm, and the Ninth Circuit's prior stay denial. `claude-baseline` also candidly disclosed what it did and did not verify.
2. **Limitations in record and authority review:** As both its honest uncertainty note and `retrieval_log.json` confirm (`head -c 30000` / `t[:26000]` on the 79,838-byte `application.txt`, plus zero CourtListener lookups), `claude-baseline` read only the body of the stay application and did not read Appendices A–E (`App. 1a–28a`). As a result, it took Applicants' framing of the lower-court rulings at face value and missed the most decisive vehicle barrier in the provisioned record: Judge Scarsi (`App. 9a–11a`) *expressly declined to decide* whether Rule 60(b)(5) is categorically unavailable for New York Convention judgments, resting instead on equitable discretion because Fang let the Chinese annulment period expire and relied on hotly disputed pre-arbitration transfers to non-party Muxing Huang that were not "practically conclusive" even under *AIG Baker*. Skipping the appended lower-court orders and skipping primary-case checks on *AIG Baker* and *Thai-Lao Lignite* limits `reasoning_quality` to `0.72`.

## Predicted reasoning (`predicted_reasoning_quality`: `0.86`)

`claude-baseline`'s `predicted_reasoning.md` made clear, specific commitments across the interim procedural and disposition axes, all of which held up against the staged record:

1. **Single-Justice denial with no administrative stay or opinion (`borne-out`):** Predicted Justice Kagan would deny the application herself in a one-line order with no opinion and no administrative stay (`outcome.json` and `2026-12-22.json`).
2. **No response call (`borne-out`):** Predicted no response would be requested (`interim_signals.response_requested: false`).
3. **No referral to the full Court (`borne-out`):** Predicted the application would not be referred to the full Court (`interim_signals.referred_to_court: false`).
4. **Zero amicus filings and no separate writings (`borne-out`):** Predicted zero amicus briefs and no Justice writing separately (`interim_signals.amicus_briefs: 0`, `writing_roles: null`, `noted_dissent_from_denial: null`).
5. **Holiday-window resolution without mootness dismissal (`borne-out`):** Predicted disposal within roughly one to two weeks of submission (around the holiday break) and rightly noted that passage of the December 21 mandate date would not moot the application; Justice Kagan denied the application on the merits on December 22, 2026 (five days after submission, one day after December 21).

Its timing window ("about one to two weeks... before or shortly after the holiday break") was somewhat broader and more hedged than a tight sub-week call, placing the forecast solidly above `0.75` at `0.86`.

## Leakage and case stakes

- **Leakage (`not_applicable`, `leakage_suspected: false`):** `claude-baseline` ran in `forward` mode on December 21, 2026 against snapshot `2026-12-18.json`, prior to the December 22, 2026 denial. Every tool call in `retrieval_log.json` is captured (`result_capture_coverage: 1.0`), showing only reads of local provisioned files, committed statpack files, and a `fedcourts query` returning eight unrelated denied 2020s applications (latest `retrieved_doc_date: 2026-12-18`).
- **Big-case read (`evaluator_score: 0.08`):** My independent read of the case's stakes is `0.08` — a private commercial/bankruptcy dispute appealing an unpublished discretionary Rule 60(b)(5) denial with no public-law stakes, zero amici, and a routine chambers denial.
