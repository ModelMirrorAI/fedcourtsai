# Reasoning — Marfil v. City of New Braunfels (No. 26-674)

**P(grant) = 0.02; predicted disposition: denied.**

## What I read
- Snapshot `2026-12-10.json`: petition filed Nov 18 2026; the City **waived** its right to respond on Dec 3; distributed once (Dec 9) for the Jan 8 2027 conference. No call for a response, no amicus briefs, no CVSG, no relist. `record/same-question.json` lists no similar pending petitions; no `related/` dockets.
- `questions-presented.txt` and `petition.txt` (truncated; I read the QPs, introduction, the split section and the opening of the Fifth Circuit opinion in the bound appendix). No brief in opposition exists. No separate `decision-below.txt` was staged; I relied on the petition's appendix copy.
- `context.json`: band `baseline` (sal-v10), `cert_anchor.rate` 0.052, `cert_amicus_line` (arm `none`) 0.027.

## Anchors and adjustments
- The frozen anchor (5.2%) is the rate for all petitions that ever reached the baseline band, including those that later drew responses, relists and amici. The no-amicus line is 2.7%. The statpack relist cut shows petitions ending at one distribution (bucket 0) granted or GVR'd about 1.8% (n = 10,328 resolved).
- Downward: the respondent waived and, as the docket stands, no Justice has asked for a response. The Court essentially never grants without a response, so a grant requires a call for response first; most waived petitions are denied at their first conference. No amici at the cert stage.
- Downward on the merits of certworthiness: the decision below (Higginson, joined by Willett and Engelhardt; rehearing en banc denied, no dissent noted in what I read) applies ordinary Beach Communications rational-basis review to a zoning rule that predated the petitioners' purchases. The claimed split on QP2 (whether evidence can rebut a rational basis) is loose: the cases cited mostly show differences in emphasis, and the "split" includes an asserted intra-circuit conflict, which the Court does not resolve. QP1's conflict rests on one 2026 Sixth Circuit decision (O'Connor v. Eubanks) in a different setting. The due-process holding also rested partly on Texas-law characterizations of the property interest, and the facial challenge was found unbriefed — vehicle wrinkles.
- Upward, modestly: experienced public-interest counsel (Texas Public Policy Foundation), a property-rights theme some Justices (Thomas, Gorsuch) have shown interest in, and a real chance (~10%) that a chambers calls for a response, which would reopen the trajectory.

Net: about 2%, below the band anchor, roughly at the single-distribution terminal rate.

## Other claims
- `relist-increment` 0.13: mostly the chance of a call for response (which leads to redistribution), plus a small chance of a true relist or reschedule.
- `cvsg-increment` 0.005: no federal interest.
- `summary-disposition-route` 0.15 (conditional on grant): no intervening decision I know of makes a GVR likely; a grant here would most likely be plenary. I did not find a pending granted case on the same question.
- `dissent-from-denial` 0.02 and `order-writers`: small; Thomas or Gorsuch are the likeliest to write if anyone does.

## Uncertainty / discount
I did not read the full Fifth Circuit opinion or independently verify the cited circuit cases; my split assessment is from the petition's own descriptions. One generic corpus query was run for priors; it returned nothing specific to this question and did not shape the number.
