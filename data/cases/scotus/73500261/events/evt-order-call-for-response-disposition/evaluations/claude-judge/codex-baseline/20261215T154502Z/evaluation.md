# Evaluation — codex-baseline

Cert-stage cell (`moment: response-requested`). Outcome: petition **denied** on 2026-12-14, no noted dissent, no CVSG, three distributions.

## Scores

- `correct` = 1: predicted `denied`, outcome `denied`.
- `brier_score` = (0.22 - 0)^2 = 0.0484.
- Segment base rate and skill are the harness's to stamp; none written here.

## Reasoning (`reasoning_quality` 0.68)

The rationale is careful and accurate about what it held. It identified the right anchor (the state band's risk-set rate over strictly prior Terms), computed it transparently, and correctly refused to substitute terminal relist or CVSG buckets for it. It read the petition correctly: Louisiana prevailed below on ripeness, the petition is expressly protective and conditional on a Nathan grant, and the ripeness/preliminary-injunction posture makes it a weak standalone vehicle. Its docket facts (May 21 filing, July 8 distribution) match the record, and it was candid about the truncated appendix and failed retrievals.

The weakness is calibration of the adjustment. Having listed two strong downward factors (a prevailing party asking the Court to deny, and dependence on a separate case being granted) against one soft upward factor (the response request, which it conceded has no measured multiplier), it moved only from about 23.8% to 22%. The stated considerations supported a larger discount from a band anchor built mostly on States that lost below. It also declined to model the Nathan contingency explicitly, which was the main driver of the outcome probability.

## Predicted reasoning (`predicted_reasoning_quality` 0.72)

Central claims: denial; no separate writing; at least one more distribution with possible further redistribution; timing in late 2026 or early 2027; no CVSG. All five are borne out by the outcome and the docket (distributions Nov 4 and Nov 24, denial Dec 14, no writing noted). The timing and the "possible further redistribution" calls are specific and held. The grant-conditional content (question focus, summary route) earns neither credit nor penalty. The document stops short of the top because the disposition and no-CVSG calls are the modal expectation for this posture, and it commits to no account of how the related Texas petition would bear on the order, which the record could not have settled anyway.

## Leakage

Forward cell, case open when predicted (2026-10-29 vs. resolution 2026-12-14). The log shows no retrieval of this docket's later history; web queries targeted Kennedy and Mahmoud opinions and returned nothing observed. `influenced_prediction`: not_applicable.
