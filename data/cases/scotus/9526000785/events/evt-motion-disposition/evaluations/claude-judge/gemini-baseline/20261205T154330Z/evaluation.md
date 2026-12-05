# Evaluation: gemini-baseline, scotus/9526000785, evt-motion-disposition

**Outcome.** Denied on 2026-12-04, two days after filing, in a one-sentence order after referral to the Court. No response was requested (the government filed on its own on Dec 3, and the applicant replied the same day), no amicus brief, no writing or noted dissent on the docket.

**Scores.** Predicted `denied` at 0.08: `correct` = 1, Brier = (0.08 - 0)^2 = 0.0064, scored against `interim_granted` = 0 (the outcome carries `interim_reading: denied`).

**Stage.** This is an interim cell. The baseline and skill score are the harness's, pooled from the committed statpack's interim section; I wrote neither and left `base_rate_basis` null. The prediction's `context.band` is null, which is the ordinary interim shape. No vote accuracy and no semantic grades apply on this stage.

## Reasoning quality: 0.82

The strongest rationale of the three, and the best-calibrated number.

- **Base rates used well.** It pooled the scored interim baseline (156/1337, which I confirmed against the committed `statpack.json`), then moved to the private/capital cell (3.5%, 10/288, also confirmed) and explained why the all-capital margin misleads: it is pulled up by government applications to vacate stays. One figure, the private/all margin of 57/1068, does not match the committed pack (73/1194); I did not rebuild the candidate's own pack, so I did not count it as an error and it carried no weight in the number.
- **It read the lower-court record.** It pulled the district court's stay order and the Tenth Circuit's vacatur from RECAP, rather than relying on the applicant's account, and identified what turned out to be the natural reason for denial: section 3599's pre-petition counsel provision does not reach court-martial prisoners, so the stay rested on the All Writs Act alone, which *Dunn v. McNabb* says does not excuse the likelihood-of-success finding. It added the narrow *Burns v. Wilson* scope of military habeas and the delay after certiorari was denied in March 2025.
- **Honest about limits.** It flagged that the Solicitor General's opposition was not yet filed and that sealed material was out of reach.
- **Weak spot.** The 0.55 for a formal response request ran against its own evidence: it found 5 of 5 recent capital stay denials with no docketed request, then argued this case was different. It was not.

The denial is unexplained, so the doctrinal account cannot be confirmed against the Court's words; the grade rests on the soundness of the analysis and its calibration.

## Predicted reasoning: 0.75

Central claims, in the document's order of weight: denial by unsigned order after referral (borne out); a formal response request at 0.55 (not borne out, though hedged at 45% the other way); briefing closed by Dec 4 with an opposition and a reply, ruling Dec 4 or Dec 5 morning (borne out, and the reply was a specific call); zero amicus briefs (borne out); modal outcome of no separate writing (borne out).

The document is specific on route, timing and writings, and nearly all of it held. The one miss is the response request, which it led its procedural ladder with. Its doctrinal account is expressly conditional on the Court explaining itself, which it did not, so that earns neither credit nor penalty.

## Leakage

Forward mode; predicted 2026-12-03, a day before resolution. The log's results are `outcome_only`, so I graded the queries: lower-court dockets and filings, precedents, and corpus queries for other applications. Nothing targeted this application's own disposition and nothing in the reasoning reads the outcome as known. `not_applicable`.
