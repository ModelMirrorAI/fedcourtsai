# Evaluation — `claude-baseline` (`scotus/73272488`, `evt-petition-disposition`)

## Outcome and quantitative summary

This is a **cert-stage** cell (`moment: distribution`) for *James P. Abrams v. United States*, No. 25-1236, which resolved on December 4, 2026 with a plenary grant of certiorari (`actual_disposition: "granted"`, `actual_granted: 1`, `disposition_route: "plenary"`, `signals.distribution_count: 3`).

Predicting forward on October 17, 2026 from the `2026-10-10.json` snapshot (`distribution_count: 1`, frozen `band: "baseline"` under `sal-v4`), `claude-baseline` predicted `"denied"` with `probability: 0.30` — the highest grant probability in the cohort — yielding `correct = 0` and `brier_score = 0.49`. Relative to the stamped segment base rate, moving to 0.30 at the pre-relist stage reflects substantial positive forecasting skill even though the modal disposition call remained denial. (Per contract, baseline and skill fields are left for the harness stamp.)

## Reasoning quality (`0.86`)

`claude-baseline`'s `reasoning.md` delivered the strongest legal and record analysis of the cohort:

- **Appropriate base-rate conditioning.** Checked against the historical statpack build in force when the cell ran (`886549a3ac32bdba039691b6d2ca7dc57bb72561`, `sha256:1d7fbb9fce0582c4e5a8b7dbbb54fb504532c2bdd7ef8b9946c8145115860bde`, carrying `sal-v4`, rebuilt via `fedcourts statpack-at`), `claude-baseline` properly anchored on the bracketed `reached` risk-set column for `baseline` across strictly-prior Terms (2017–2024) and noted why a paid-petition call for a response is not already priced into the `baseline` band. (Rounding across the printed `statpack.md` rows rather than summing exact weights from `statpack.json` is a minor approximation that did not materially affect its large judgmental update.)
- **Nuanced count-by-count vehicle reading.** Even without the October 9 brief in opposition (which was not yet provisioned on October 17), `claude-baseline` read the Third Circuit's opinion closely enough to spot both halves of the vehicle battle that later played out across `brief-in-opposition.txt` and `cert-reply.txt`: (1) on the fraud counts, the panel found "no error" at `Olano`'s first prong, giving the Solicitor General a potent harmlessness objection; *but* (2) on the § 1028A harm-element challenge, the panel rejected the claim as not "plain," giving petitioner a concrete rejoinder that the standard of review mattered.
- **Litigation posture below and institutional signals.** `claude-baseline` also caught from the petition that the government itself had invited the Third Circuit to treat *Abrams* as a vehicle to resolve the open Rule 29 preservation split, alongside the clean trial colloquy ("I move for judgment of acquittal on Rule 29. I waive argument."), elite Supreme Court counsel, NACDL and Former Judges amici, and the competing possibility of deferring a rules split to the Advisory Committee. Stopping at 0.30 before seeing the BIO text or a post-BIO relist was analytically well-calibrated for that information state.

## Predicted reasoning (`0.32`)

`claude-baseline`'s `predicted_reasoning.md` receives **0.32** — anchored near 0.25 because its primary disposition call ("more likely denied than granted") failed, but lifted modestly above 0.25 because its specific procedural-path predictions held up unusually well:

- **Central claim 1 — Post-BIO conference timing and relist-before-grant path (`borne-out`).** `claude-baseline` specifically forecast redistribution for a late October or November 2026 conference, resolution at that conference or after one or two relists, and added that "a grant, if it comes, is most likely after at least one relist." That matched the realized docket (`2026-12-05.json`) almost to the letter: redistributed October 28 for the November 13, 2026 conference, relisted once on November 30 for December 4, and granted on December 4.
- **Central claim 2 — No CVSG (`borne-out`).** Correct (`cvsg_date: null`), though structurally obvious with the Solicitor General as respondent.
- **Central claim 3 — Denial more likely than grant (`not-borne-out`).** Failed against the December 4, 2026 grant (`actual_disposition: "granted"`), though the document's embedded anticipation of the unseen BIO's arguments (fraud-count sufficiency, Fifth Circuit intra-circuit tension, Advisory Committee) matched `brief-in-opposition.txt` closely.
- **Central claim 4 — Conditional grant scope, plenary route, and *Tovar* hold (`not-borne-out`, held in major part).** Because certiorari was granted, this conditional block was tested: the Court indeed took the question presented as written for plenary review rather than summary disposition or GVR (`disposition_route: "plenary"`, `"Petition GRANTED."`), which earns substantial credit on the main conditional call, though the subsidiary prediction that *Tovar v. United States* (No. 25-6344) would be held was already foreclosed because *Tovar* had been denied (`146 S. Ct. 2659 (2026)`, cited at `brief-in-opposition.txt` p. 8).
- **Central claim 5 — Conditional denial without dissent (`unresolved`).** Untested given the grant.

## Leakage check

`mode` is `forward` (run October 17, 2026, nearly seven weeks before the December 4, 2026 grant). All 15 tool calls in `retrieval_log.json` are captured (`result_capture_coverage: 1.0`) and show only reads of provisioned inputs and `metrics/statpack.md`, `fedcourts query --help`, and two zero-result CourtListener docket searches for companion petition *Tovar v. United States*. `retrieved_outcome_material = false`, `influenced_prediction = "not_applicable"`, `leakage_suspected = false`.
