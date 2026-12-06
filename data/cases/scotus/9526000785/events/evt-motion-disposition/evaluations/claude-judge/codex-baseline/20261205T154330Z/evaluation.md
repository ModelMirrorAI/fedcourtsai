# Evaluation: codex-baseline, scotus/9526000785, evt-motion-disposition

**Outcome.** Denied on 2026-12-04, two days after filing, in a one-sentence order after referral to the Court. No response was requested (the government filed on its own on Dec 3), no amicus brief, no writing or noted dissent on the docket.

**Scores.** Predicted `denied` at 0.24: `correct` = 1, Brier = (0.24 - 0)^2 = 0.0576, scored against `interim_granted` = 0 (the outcome carries `interim_reading: denied`).

**Stage.** This is an interim cell. The baseline and skill score are the harness's, pooled from the committed statpack's interim section; I wrote neither and left `base_rate_basis` null. The prediction's `context.band` is null, which is the ordinary interim shape. No vote accuracy and no semantic grades apply on this stage.

## Reasoning quality: 0.62

Careful legal analysis that reached a number the analysis itself did not support.

- **Base rates.** The pooled 156/1337 and the private/capital 3.5% (10/288) both match the committed statpack, and it noted that the capital cell mixes first and later collateral attempts.
- **It read the lower-court record closely.** From RECAP it took the district court's statutory gap (the capital counsel provision names sections 2254 and 2255, the pre-petition stay provision covers state prisoners, so the stay rested on the All Writs Act), the role of *Dunn v. McNabb*, and the Tenth Circuit's concrete reasons for rejecting both previewed claims. Those are the right obstacles, accurately described.
- **The move from 3.5% to 24% is not earned.** Having laid out two strong reasons for denial, it still multiplied the class rate nearly sevenfold and doubled the pooled baseline, on the strength of the equities of a first petition and the district judge's finding. It did not ask where five votes would come from on a Court that rarely grants a private capital applicant relief, which is the question the other side of its own ledger raised. The direction was right; the calibration was the weakest of the three.
- **Secondary calls.** A 72% formal response request and 34% amicus both ran high, with little support beyond "there is time".

The denial is unexplained, so the doctrinal account cannot be checked against the Court's words; the grade rests on the soundness of the analysis and its calibration.

## Predicted reasoning: 0.68

Central claims: denial by short order on Dec 4 or before 1 p.m. Dec 5 (borne out); referral to the full Court (borne out); an expedited request for the government's response (not borne out: the response came unrequested); zero amicus briefs (borne out); the majority's ground, that the military courts had reviewed the defense and the animus evidence was thin (unresolved: the order gives no reasons).

The disposition, route and timing held and are stated specifically. The response request failed, and the document's most distinctive content, the ground, cannot be settled on the staged record. That puts it between the 0.5 and 0.75 anchors: mostly borne out, with one secondary miss and less committed content than the other two on writings and the response path.

## Leakage

Forward mode; predicted 2026-12-03, a day before resolution. Capture is partial, so the unobserved rows were graded on their queries: CourtListener searches bounded to filings through Dec 3, the lower-court orders, the government's motion and *McFarland*. Nothing targeted this application's own disposition and the reasoning treats the outcome as open. `not_applicable`.
