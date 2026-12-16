# Evaluation: claude-baseline — scotus/9026000097, evt-petition-disposition

Cert-stage cell, forward mode. Outcome: **denied** on 2026-12-14, after a call for a response, a brief in opposition, a reply and a second distribution; no noted dissent.

## Scores

- `correct` = 1: predicted `denied`, outcome `denied`.
- `brier_score` = (0.17 − 0)² = 0.0289.
- The segment base rate, skill score and claim scores are the harness's and are left unset.

## Reasoning quality: 0.72

- **Accurate record.** The reasoning reads the docket correctly: waiver, first distribution, a call for a response the next day, response due November 10, no brief in opposition yet. It says plainly that it has heard only one side.
- **Sound anchor.** It pools the risk-set ("reached") baseline rate over the nine prior Terms at about 5%, excluding its own Term. That matches the statpack build in force at its run (`statpack-at`, build eb6830084a18).
- **Reasonable adjustments, somewhat too far up.** The call for a response, seven amicus briefs with a 14-State brief, and experienced counsel justify moving above the anchor. The downward factors it names — a softer split than claimed, reluctance to extend a substantive-due-process right, the funding-choice framing from Maher and Harris, unknown vehicle problems in the brief in opposition — are the ones that plausibly carried the denial. Landing at 0.17 weighted the attention signals a little heavily given those weaknesses, and the "10–25%" rate for petitions with a response call and amici is asserted without a source.
- **Thin in one place.** It did not read the First Circuit opinion in depth and says so, which leaves the vehicle discussion general.

## Predicted reasoning: 0.8

Central claims: (1) denied — borne out; (2) a further distribution after the brief in opposition and reply, "most likely for a conference in early December 2026", with one or two distributions before a decision — borne out closely: distributed November 24 for the December 11 conference and denied on the next order list; (3) no CVSG — borne out; (4) no separate writing on denial more likely than not — borne out.

The timing call is specific and could have been wrong. The grant-conditional content (question taken as written, plenary route) never came into play and earns nothing either way. The document stops short of the top because the disposition itself is held at 0.17 rather than committed to firmly, and the denial ground is discussed as likelihood rather than forecast.

## Leakage

Forward cell; the case was open when predicted. The log is fully captured: provisioned record, petition, statpack, corpus CLI help. No CourtListener or web call. Nothing dated on or after the resolution. `influenced_prediction` = `not_applicable`.

## Big case

My own read is 0.4: a doctrinally significant question with amicus support from 14 States, but a narrow concrete dispute, denied without comment.
