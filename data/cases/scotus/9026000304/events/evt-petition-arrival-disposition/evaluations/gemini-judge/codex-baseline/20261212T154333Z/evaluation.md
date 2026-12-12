# Evaluation of `codex-baseline` — `scotus/9026000304` (`evt-petition-arrival-disposition`)

## Outcome and calibration

On December 11, 2026, the Supreme Court granted the Solicitor General's petition in *United States v. Devonte Devon Jackson, et al.* (No. 26-304) for plenary briefing and oral argument, consolidating it with No. 26-348 for one hour of argument after two conference distributions (`distribution_count: 2`, `cvsg_date: null`, `actual_disposition: "granted"`, `disposition_route: "plenary"`).

`codex-baseline` predicted `granted` with `P(any grant) = 0.88` (`correct = 1`, `brier_score = 0.0144`), moving appropriately upward from the stamped segment base rate for this `federal` arrival cell. Its structured ancillary claims were well calibrated and internally coherent: `relist-increment: 0.99` (explicitly recognizing that from an arrival baseline of zero distributions, even the initial conference distribution satisfies the increment), `cvsg-increment: 0.002` (correctly treating a CVSG as near-vacuous where the Solicitor General is petitioner), and `summary-disposition-route: 0.06` (correctly expecting plenary review rather than summary reversal or GVR).

## Reasoning quality (`0.90`)

`codex-baseline`'s `reasoning.md` is disciplined, accurate, and methodologically sound:

- **Base-rate discipline (graded against statpack build `2420d5dd72e1dd97585b5f0c998b82f40c3b5a32`, `sha256:e9eca3b07e3f204061568dcba95bff0999a83b04ae841ed82d5898136aed485c`).** Rebuilding the historical statpack in force at `codex-baseline`'s run id via `fedcourts statpack-at` confirms that every prior-Term denominator and `sal-v4` `federal` risk-set figure cited in `reasoning.md` (OT2017 through OT2025, strictly excluding OT2026) matched the pack it read. `codex-baseline` also avoided two common arrival errors: it refused to treat zero distributions or zero relists at arrival as negative selection, and it avoided double-counting Solicitor General authorship on top of the `federal` caption-class anchor or multiplying overlapping circuit/relist terminal cuts.
- **Accurate reading of the legal and circuit posture.** From the petition and appended Ninth Circuit opinion, `codex-baseline` accurately distinguished the two questions presented: Question 2 (delegation of non-exclusive duties under 5 U.S.C. § 3347(a)) carried an acknowledged inter-circuit split between the Second, Third, and Ninth Circuits on one side and the Federal Circuit's *Arthrex* decision on the other, whereas Question 1 (post-vacancy first-assistant service under § 3345(a)(1)) pitted the recent appellate rulings against longstanding OLC and GAO executive practice rather than a direct circuit split.
- **Balanced assessment of vehicle and practical counterweights.** Rather than uncritically accepting the petition's framing, `codex-baseline` read the appended Ninth Circuit opinion (App. 28a–32a) to note the panel's reservation of narrower delegations, the continuation of the underlying criminal prosecutions without dismissal of the indictments, and the stay of the mandate below. The only modest limitation compared to an ideal pre-BIO analysis is that `codex-baseline` kept mootness/confirmation risks abstract rather than surfacing the pending Senate nomination for U.S. Attorney for the District of Nevada discussed at page 30 of the petition (which later became a central vehicle objection in the Brief in Opposition), and it did not independently verify the recent Second and Third Circuit decisions on CourtListener.

## Predicted reasoning (`0.88`)

`codex-baseline`'s `predicted_reasoning.md` committed to three testable central claims and one conditional denial claim:

1. **Plenary grant on both FVRA questions substantially as written (central, specific, borne out).** The document led with a plenary grant for briefing and argument on both §§ 3345(a)(1) and 3347(a) questions without question limitation, summary reversal, or GVR. The December 11, 2026 order granted the petition outright for oral argument (consolidated with No. 26-348) with no question limitation.
2. **Initial distribution followed by one repeat distribution — two distributions total (central, specific, borne out).** Beyond merely noting that `relist-increment` starts at zero, the prose specifically committed to "a first conference distribution and, most likely, one repeat distribution before a grant: approximately two distributions in total." The docket recorded exactly two distributions (for the December 4 and December 11, 2026 Conferences) before the grant.
3. **No CVSG (secondary/structural, borne out).** Borne out (`cvsg_date: null`), though largely structural given a Solicitor General petitioner.
4. **No public dissent if denied (conditional, unresolved).** Untested because certiorari was granted.

Because the forecast committed clearly to both the unrestricted plenary grant route and the exact two-distribution conference sequence, it earns a high grade (`0.88`), sitting between the `0.75` and `1.0` anchors and short of the very top only because it offered fewer discriminating timeline/briefing specifics than a near-ceiling forecast could draw from the arrival record.

## Leakage audit

`retrieval_log.json` records `mode: "forward"` on September 27, 2026, more than ten weeks before the December 11, 2026 disposition. The case was genuinely open at prediction time; logged calls cover only provisioned inputs, committed statpack files, a directory check pruning `data/qp-topics/*`, and two general statutory queries to `uscode.house.gov` (`leakage_suspected = false`, `influenced_prediction = "not_applicable"`).
