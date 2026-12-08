# Evaluation — gemini-baseline

**Cell:** cert stage, forward mode. Outcome: petition denied 2026-12-07 (`actual_granted` 0), one petition distribution, no CVSG, no noted dissent.

## Scores

- `correct` 1: predicted `denied`, actual `denied`.
- `brier_score` 0.000025: (0.005 - 0)^2.
- Segment base rate and skill are stamped by the harness; none is written here.

## Reasoning (`reasoning_quality` 0.40)

The direction and the size of the number were right, and the anchor was quoted accurately: I rebuilt the statpack the cell was placed against (`statpack-at`, build 1c4f550b7b75) and the 2025 bracketed `reached` rate for `baseline` is 3.9% as stated. It used a single prior Term rather than the pooled prior Terms, which is a thinner anchor but not a wrong figure.

The analysis behind the adjustment is weak. The candidate never read the petition, although the snapshot linked it, and so never identified the questions presented (Younger abstention and Rooker-Feldman). It inferred the nature of the case from a web search on the petitioner's name that turned up a 2025 arrest record, and guessed "a routine civil rights or tort claim". The big-case rationale then calls the case one "regarding an arrest", which the record does not support: the suit concerns a warrantless child removal. The pro se observation is sound and carries most of the weight. The document is candid that it rests on docket metadata alone, which is to its credit, but the downward adjustment to 0.005 is a pro se heuristic plus a speculation, not legal analysis of the vehicle.

## Predicted reasoning (`predicted_reasoning_quality` 0.50)

Central claims: denial at the first conference without a relist; no call for a response and no CVSG; no separate writing. All three were borne out by the docket (waivers Nov 2-4, one distribution for the Dec 4 conference, denied Dec 7). The conditional paragraph on a grant never came into play and earns nothing either way.

The forecast is right in direction but generic. It commits to nothing beyond the modal path of any unremarkable paid petition: no timing, no waiver forecast, no account of why this petition in particular would go nowhere. That is the 0.5 anchor.

## Leakage

Forward cell, run 2026-10-06, two months before the disposition. The log's results are unobserved, so I graded the calls on their queries: provisioned inputs, the statpack, a date-bounded corpus query, one CourtListener search and two web searches on the caption. None could have returned a disposition that did not yet exist, and the reasoning presupposes none. `influenced_prediction` = `not_applicable`.
