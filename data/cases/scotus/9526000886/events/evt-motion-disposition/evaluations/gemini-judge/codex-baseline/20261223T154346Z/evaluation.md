# Evaluation of `codex-baseline` — `scotus/9526000886` (`evt-motion-disposition`)

## Stage and quantitative summary

This cell evaluates an **interim-stage** event (`stage: interim`, `moment: arrival`) — Applicants Qingming Fang and Lei Wang's emergency application (`No. 26A886`) to Circuit Justice Kagan to stay the Ninth Circuit's mandate pending certiorari, submitted December 17, 2026 and denied single-Justice by Justice Kagan on December 22, 2026 (`actual_disposition: "denied"`, `interim_reading: "denied"`, `interim_granted: 0`, `response_requested: false`, `referred_to_court: false`, `amicus_briefs: 0`).

- **`correct` (`1`) and `brier_score` (`0.000025`):** `codex-baseline` predicted `"denied"` (`granted: 0`) with `probability: 0.005`. Scored against `outcome.interim_granted = 0`, `correct` is `1` and `brier_score` is `(0.005 - 0)^2 = 0.000025`, substantially beating the stamped segment base rate.
- **Harness-stamped baseline, skill, and claims:** Because this cell is interim, `segment_base_rate`, `brier_skill_score`, and `claim_scores` are computed and stamped by the harness (`stamp-cell`), while `base_rate_basis` stays structurally `null` (interim pools are Term-pooled application counts rather than salience-band products). The committed statpack (`metrics/statpack.json`, matching `codex-baseline`'s frozen `statpack_digest`) carries a populated `interim` section whose ten strictly-prior application-Terms (`OT2016`–`OT2025`) clear the pre-registered floor of 50 resolved substantive applications with zero `finer_unread` dispositions in every Term, so no statpack refusal ground applies. `vote_accuracy`, `judgment_correct`, and `semantic_grades` are omitted/null on an interim cell.

## Reasoning quality (`reasoning_quality`: `0.91`)

`codex-baseline`'s `reasoning.md` is crisp, factually exact, and analytically sharp:

1. **Base-rate anchoring:** `codex-baseline` accurately verified the ten strictly-prior application-Terms (`OT2016`–`OT2025`) in `metrics/statpack.json` under the finer interim reading (`finer_unread = 0`), then narrowed cleanly to the `private`, non-capital (`unmarked`) cell in the applicant-class table while explaining why neither the all-private margin (which mixes in capital applications) nor the all-unmarked margin (which mixes in government emergency applications) fits as closely.
2. **Pinpointing the decisive vehicle defect:** By reading the entire 54-page `application.txt` including Judge Scarsi's district court order (`App. 6a–11a`) and the Yunfei Ni declaration (`App. 25a–26a`), `codex-baseline` distilled the core obstacle in one sentence: *"they could win their proposed legal argument and still lose this case."* It showed that whereas Applicants read the Ninth Circuit's three-page unpublished memorandum as creating a categorical rule, Judge Scarsi expressly reserved categorical unavailability (`App. 9a`) and declined equitable relief on concrete case-specific grounds — Fang let the Chinese annulment deadline expire, and adjudicating whether pre-arbitration transfers to third-party Huang satisfied Ma's loan would require a contested evidentiary hearing with overseas witnesses (`App. 7a–11a`).
3. **Primary-authority and irreparable-harm verification:** Using CourtListener, `codex-baseline` checked *AIG Baker*, 579 F.3d at 1273–74 (11th Cir. 2009), and *Thai-Lao Lignite*, 864 F.3d at 175–76, 184–86 (2d Cir. 2017), confirming that *AIG Baker* affirmed a discretionary credit on a domestic award where the creditor disputed neither the tax payment nor its legal effect, while *Thai-Lao Lignite* rested on Malaysian primary-jurisdiction annulment under a different clause of Rule 60(b)(5). On irreparable harm, `codex-baseline` noted from the Ni declaration (`App. 25a–26a, ¶¶ 7–10`) that the Ninth Circuit's mandate merely triggers further bankruptcy claim-allowance and settlement steps with no fixed overseas distribution date, rightly identifying distribution timing as the main residual uncertainty keeping its probability (`0.005`) above zero, and checked *Epic Games v. Apple* (`23A78`) in the corpus to calibrate response-without-referral odds.

Every citation and record reference in `codex-baseline`'s rationale is accurate; it trails only slightly behind an even wider survey of out-of-circuit Rule 60(b)(5) arbitration case law, earning `0.91`.

## Predicted reasoning (`predicted_reasoning_quality`: `0.85`)

`codex-baseline`'s `predicted_reasoning.md` is concise and commits directly to specific procedural and substantive outcomes:

1. **Short single-Justice denial with no administrative stay or opinion (`borne-out`):** Predicted Justice Kagan would deny the stay in a short order with no separate administrative pause and no written opinion (`outcome.json` and `2026-12-22.json`).
2. **No response call and no referral (`borne-out`):** Predicted Justice Kagan would act without requesting a response from Ma or referring the application to the full Court (`interim_signals.response_requested: false`, `referred_to_court: false`).
3. **Zero amicus filings (`borne-out`):** Predicted zero additional amicus submissions (`interim_signals.amicus_briefs: 0`).
4. **Timing ("within days ... most likely by the December 21 date") (`not-borne-out` on the exact December 21 sub-target):** Justice Kagan denied the application on December 22, 2026 — within five days of the December 17 submission ("within days" held), one day after the December 21 target date (which was the day the application was formally docketed on `2026-12-22.json`).

Under the forecast-document rubric, all central disposition, route, and procedural-signal claims were specific and borne out, while the preferred "by December 21" sub-target slipped by a single calendar day, placing `predicted_reasoning_quality` at `0.85`.

## Leakage and case stakes

- **Leakage (`not_applicable`, `leakage_suspected: false`):** `codex-baseline` ran in `forward` mode on December 21, 2026 against snapshot `2026-12-18.json`, a day before Justice Kagan's December 22 denial order existed. `retrieval_log.json` (`result_capture_coverage: 0.85`) shows only reads of provisioned files and statpack tables, corpus queries on pre-2026 cert denials and `23A78` (*Epic Games v. Apple*), and CourtListener MCP reads of *AIG Baker* (2009) and *Thai-Lao Lignite* (2017), with zero web searches.
- **Big-case read (`evaluator_score: 0.08`):** My independent read of the case's significance is `0.08` — a low-salience private commercial/bankruptcy dispute appealing an unpublished abuse-of-discretion Rule 60(b)(5) affirmance with zero amici and a routine chambers denial.
