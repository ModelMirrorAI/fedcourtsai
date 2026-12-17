# Evaluation of `codex-baseline` — `scotus/9526000861` (`evt-motion-disposition`)

## Stage & Quantitative Scoring

This is an **`interim`**-stage cell (`kind: motion`, `moment: arrival`) resolving emergency stay application `26A861` (*Julie Russell v. Bruce Calder*), which Justice Kagan denied single-Justice on December 16, 2026 (`"Application (26A861) denied by Justice Kagan."`) without a response request, full-Court referral, amicus participation, or separate writing (`outcome.json`: `actual_disposition: "denied"`, `actual_granted: 0`, `interim_reading: "denied"`, `interim_granted: 0`).

- **Binary & Brier score**: `codex-baseline` predicted `"denied"` (`granted: 0`) with `probability: 0.002` — the sharpest calibration in the panel. Against `interim_granted = 0`, `correct = 1` and `brier_score = (0.002 - 0)^2 = 0.000004` (`4e-06`).
- **Harness-owned interim fields**: Because this cell is `interim`, `segment_base_rate` and `brier_skill_score` are computed and stamped by the harness from the committed statpack's prior-Term resolved substantive interim pool rather than written here, and `base_rate_basis` remains structurally `null` (interim applications carry no salience band). The prior-Term pool in `metrics/statpack.md` clears the registered 50-case floor (`INTERIM_BASE_RATE_MIN_RESOLVED`), so the stamped segment base rate and skill score will be populated at stamp time. Mechanical `claim_scores` (`interim-v3`) are likewise harness-computed, and `vote_accuracy`, `judgment_correct`, and `semantic_grades` do not apply off merits.

## Reasoning Quality (`reasoning.md`: `0.93`)

`codex-baseline` delivered an exemplary, record-faithful legal and quantitative analysis:

- **Complete and exact reading of the 43-page filing**: Unlike superficial reads that stop at the applicant's characterization, `codex-baseline` read the entire staged `application.txt` — including the attached Montana Supreme Court memorandum opinion (`2026 MT 266N`, Nov. 4, 2026) and the November 24, 2026 rehearing/stay denial order — and caught subtle internal details (even noting an OCR/date discrepancy between the applicant's narrative and the attached November 24 order regarding when rehearing was filed).
- **Rigorous issue-by-issue doctrinal analysis**: After verifying the governing stay-pending-certiorari framework in *Hollingsworth v. Perry*, 558 U.S. 183, 190 (2010), `codex-baseline` dismantled each of Russell's three federal theories directly from the record:
  1. *Trial-stage procedural due process*: Addressed Russell's specific argument that additional time to retain counsel would not cure lack of notice that ownership was still open, showing from `2026 MT 266N` that the trial court raised constructive trust at the interim evidentiary hearing where Russell was represented and cross-examined witnesses, offered a continuance before the final hearing that she declined, and independently apportioned the residence within the marital estate.
  2. *Post-judgment enforcement due process*: Pinpointed the fatal vehicle defect — Montana denied rehearing on November 24 before opposing counsel's late-November January 8 removal notice was even sent, leaving an unlitigated future enforcement step unfit for certiorari under 28 U.S.C. § 1257.
  3. *Equal Protection / noncitable memorandum rule*: Showed why contrasting res judicata effect on the parties with nonprecedential status for nonparties fails to establish disparate treatment among similarly situated litigants where the state court applied settled Montana precedent.
- **Methodologically careful base-rate and ladder reasoning**: Checked against the placement statpack via `statpack-at` (`6189fd055f41`, byte-identical to committed `metrics/statpack.md`), `codex-baseline` accurately distinguished the whole-pool baseline (the stamped segment base rate) from the descriptive `private × unmarked` cell (`63/906`, 7.0%), tracked unparsed-row caveats in OT2016–OT2017, justified moving down to `0.002`, and correctly noted that the statpack's escalation counts reflect final-observation frequencies rather than arrival-conditioned rates for *pro se* domestic-relations filings.

## Predicted Reasoning (`predicted_reasoning.md`: `0.82`)

`codex-baseline`'s forecast document made clear, unhedged procedural commitments grounded in the record:

1. **Single-Justice December denial of both administrative and merits stay (`borne-out`)**: Forecast that Justice Kagan would deny the application herself in a brief order in December before the threatened January removal, granting neither an administrative pause nor a stay pending certiorari. Borne out on December 16, 2026 (`"Application (26A861) denied by Justice Kagan."`).
2. **No separate writings (`borne-out`)**: Forecast that no Justice would write separately (`writing_roles: null`, `noted_dissent_from_denial: null`).
3. **Zero escalation steps (`borne-out`)**: Committed cleanly to no call for Calder to respond, no referral to the full Court, and zero amicus filings (`response_requested: false`, `referred_to_court: false`, `amicus_briefs: 0`).
4. **Substantive basis for summary chambers denial (`unresolved`)**: Explained that the state courts' account of the hearings and declined continuance plus the unripe enforcement objection would satisfy Justice Kagan without further briefing that certiorari votes were absent — entirely consistent with the summary denial, though unstated in the unexplained one-line order.

Every testable claim in `predicted_reasoning.md` was borne out cleanly without hedging; as on `claude-baseline`, the `0.82` ceiling reflects only the inherently modest discriminating room on a routine *pro se* chambers denial resolved by a one-line order.

## Big-Case Read & Leakage Check

- **Big-case read (`evaluator_score: 0.02`)**: Purely private *pro se* stay request over possession of one residence under a noncitable state marital-dissolution affirmance (`codex-baseline` scored `0.06`, appropriately near the floor while giving slight weight to personal home-loss stakes).
- **Leakage (`not_applicable`, `leakage_suspected: false`)**: Forward cell (`run_id: 20261216T141724Z`) with `result_capture_coverage = 0.842` across 38 logged calls; the 6 `unobserved` entries are duplicate inner tool-dispatch rows whose outer shell wrapper calls were fully `captured`. Every corpus query used `--decided-before 2026` or `--decided-before 2026-08-15`, CourtListener calls retrieved only *Hollingsworth v. Perry*, 558 U.S. 183 (2010), and the single attempted web search (targeting *Hollingsworth* on `supremecourt.gov/opinions/`) was cancelled with no output. No outcome material was retrieved.
