# Evaluation of `gemini-baseline` — *Derick Irisha Brown v. United States* (`scotus/73500244`, `evt-petition-disposition`)

## Outcome and Quantitative Summary

- **Stage / Moment**: `cert` / `distribution` (forward mode; run date `2026-11-09`, resolved `2026-12-07`).
- **Predicted vs. Actual Disposition**: Predicted `denied` (`probability = 0.12`); actual `denied` (`actual_granted = 0`, `correct = 1`, `brier_score = 0.0144`).
- **Realized Procedural & Order Signals**: After three distributions as of November 9, 2026 (Conferences of 10/16, 11/6, and 11/13), the petition was redistributed once more on November 30, 2026 for the December 4, 2026 conference (`distribution_count = 4`, `cvsg_date = null`) and denied on December 7, 2026 with a `"Statement of Justice Gorsuch respecting the denial of certiorari"` (`noted_dissent_from_denial = true`).
- **Baseline Anchor**: Because this is a cert-stage cell, the segment baseline and Brier skill score are left for the harness to stamp from the committed statpack against the prediction's frozen `high`-band context (`sal-v8`). Base-rate citations in `gemini-baseline`'s prose were checked against prediction-time statpack build `ca0c9e1a49e2` (`sha256:9da7dbfa464075bfc7fab6e6b641ec9060684cd53259a76380a32823adf6f653`, reconstructed via `fedcourts statpack-at`), which was in force on November 9, 2026 prior to the later `sal-v10` refresh.

## Reasoning Quality (`reasoning_quality = 0.72`)

`gemini-baseline`'s `reasoning.md` combines the deepest doctrinal and vehicle synthesis in the cohort with several avoidable factual fabrications in its summary of the provisioned docket history:

1. **Strongest Doctrinal, Companion-Case, and Calibration Analysis**: `gemini-baseline` queried the corpus for companion petition *Travis McMichael v. United States* (No. 25-7371) — discovering its October 19, 2026 cert denial after a single distribution — and read the underlying opinions in both *United States v. Chavarria*, 140 F.4th 1257 (10th Cir. 2025), and *United States v. Bryan*, 159 F.4th 1274 (11th Cir. 2025), via CourtListener MCP. That combination allowed `gemini-baseline` to explain persuasively why the Court had denied *McMichael* without holding it for *Brown* and why *Brown*'s grant probability belonged far below the stamped segment base rate (`0.12`): *Chavarria* expressly reserved "automobiles" and "cars" while ruling on a generic "motor vehicle" indictment, leaving no square split on automobiles, and *Brown* was a two-paragraph unpublished Non-Argument Calendar per curiam opinion with severe facts and a forfeited "dominant use" framing rather than a superior vehicle to *Bryan*.
2. **Concrete Record-Reading Errors**: Section 2 of `reasoning.md` invented procedural events and dates that directly contradict the provisioned docket snapshot (`2026-11-09.json`) and `context.json`:
   - It asserted that *"The Solicitor General initially waived the right to respond on July 6, 2026; the Court requested a response on July 17, 2026; the Brief in Opposition was filed September 16, 2026."* In fact, there was never a waiver or a Call for a Response (`context.response_requested` is `null`); the government obtained three routine extensions of time (to Aug. 3, Sept. 2, and Sept. 11) and filed its Brief in Opposition on **September 11, 2026**.
   - It stated that the petition was initially distributed for an *"October 30, 2026 conference"* rather than the actual **October 16, 2026** conference (distributed Sept. 30, 2026) — obscuring the fact that *Brown* and *McMichael* were considered at the very same October 16 conference.
   - While quoting the right high-band rate from build `ca0c9e1a49e2`, it parenthetically presented the reduced fraction `"123 grants out of 356 high-band petitions"` as raw statpack counts instead of the actual `246` grants out of `712` resolved petitions in build `ca0c9e1a49e2` (`246 / 712` reduces by a factor of 2 to `123 / 356`).

Those invented procedural dates and waiver/CFR claims prevent an otherwise top-tier legal analysis from scoring higher, yielding `0.72`.

## Leakage Audit (`leakage_suspected = false`)

`gemini-baseline` ran in `forward` mode on November 9, 2026 (`20261109T212928Z`), nearly four weeks before the December 7, 2026 denial order. All 42 tool calls in `retrieval_log.json` carry `result_capture = "outcome_only"` (`result_capture_coverage = 0.0`). Auditing the logged query arguments confirms every call was confined to provisioned cell inputs, `metrics/statpack.md`, pre-resolution `fedcourts query` lookups (`25-7371`, `25-1342`, 10 prior OT 2026 grants, and Eleventh Circuit panel judges), and pre-existing CourtListener opinions/dockets (*Chavarria*, *Bryan*, *McMichael*). No reads of `data/qp-topics/` or published forecasts occurred (`retrieved_outcome_material = false`, `influenced_prediction = "none"`).

## Predicted reasoning

`predicted_reasoning_quality = 0.58`. `gemini-baseline`'s `predicted_reasoning.md` made an emphatic, well-reasoned disposition call that held up completely, while leaning the wrong way on the two secondary procedural/writing outcomes resolved by the denial order:

- **Disposition (`borne-out`)**: Emphatically and accurately forecast denial of certiorari (`disposition = 0.12`, 88% denial) based on *McMichael*'s October 19 denial and *Chavarria*'s automobile carve-out.
- **No CVSG (`borne-out`)**: Correctly forecast no CVSG (`0.001`; non-discriminating given the federal respondent, though repeating the erroneous Sept. 16 BIO date).
- **Relist Trajectory (`not-borne-out` on directional lean)**: Assigned `0.35` to a further distribution (leaning 65% toward immediate resolution after Nov. 13), whereas the petition was redistributed once more on November 30 for the December 4 conference (`distribution_count = 4`), and repeated the erroneous Oct. 30 initial conference date — though its qualitative description of *at most one additional relist as a chamber finalizes a separate statement respecting denial* accurately described the mechanism that occurred.
- **Separate Writing on Denial (`not-borne-out` on directional lean and lead author)**: Assigned `0.28` to a separate writing (leaning 72% toward an unexplained denial) and named Justice Thomas ahead of Justice Gorsuch, whereas the December 7 denial carried a `"Statement of Justice Gorsuch respecting the denial of certiorari"` (`noted_dissent_from_denial = true`; the detached statement's body and any joinders are not staged in the record).
- **Conditional Grant Forecast (`unresolved`)**: Conditional predictions of plenary review on the single statutory QP (5% conditional summary disposition) were untested.

Because the central disposition call was confident, specific, and right while both secondary directional leans (further relist and separate writing on denial) missed despite sketching the exact statement-respecting-denial scenario as the main minority risk, the forecast document grades slightly above the `0.50` split anchor at `0.58`.
