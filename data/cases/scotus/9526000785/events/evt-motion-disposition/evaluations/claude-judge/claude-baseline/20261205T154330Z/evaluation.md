# Evaluation: claude-baseline, scotus/9526000785, evt-motion-disposition

**Outcome.** Denied on 2026-12-04, two days after filing, in a one-sentence order after referral to the Court. No response was requested (the government filed on its own on Dec 3), no amicus brief, no writing or noted dissent on the docket.

**Scores.** Predicted `denied` at 0.13: `correct` = 1, Brier = (0.13 - 0)^2 = 0.0169, scored against `interim_granted` = 0 (the outcome carries `interim_reading: denied`).

**Stage.** This is an interim cell. The baseline and skill score are the harness's, pooled from the committed statpack's interim section; I wrote neither and left `base_rate_basis` null. The prediction's `context.band` is null, which is the ordinary interim shape. No vote accuracy and no semantic grades apply on this stage.

## Reasoning quality: 0.76

A compact, well-judged rationale that worked from less material than it could have.

- **Base rates.** The pooled 156/1337 and the private/capital 3.5% (10/288) both match the committed statpack. It leaned on the capital cell and moved up, and it said plainly that landing near the pooled baseline was a coincidence of two opposing adjustments.
- **The adjustments were the right ones.** Upward: no Article III court had ever reviewed the conviction, *McFarland* speaks to exactly that, and a district judge had exercised discretion to stay. Downward: five votes from a Court that has consistently denied capital stays, twenty months of delay that *McFarland* itself says can defeat a stay, weak previewed claims, undisputed guilt, and the burden sitting on the applicant after the court of appeals ruled for the government.
- **Limits.** It read only the application, so it had the Tenth Circuit's reasoning as the applicant described it and missed the statutory point (section 3599 not reaching court-martial prisoners, *Dunn v. McNabb* on the All Writs Act) that the lower-court orders turned on. It disclosed this. The upward move to 0.13 leaned on Roberts, Barrett or Kavanaugh being drawn by institutional caution, which was the thinnest part of the argument and did not happen.
- **Secondary calls.** The 0.20 on a response request, reasoned from the government usually filing unprompted with an execution days away, was right for the right reason.

## Predicted reasoning: 0.80

Central claims: denial leaving the Tenth Circuit's vacatur in place (borne out); referral and a short unsigned order with no majority opinion (borne out); the government opposing on its own initiative with no docketed request (borne out, and the one procedural call a reader could easily have made the other way); the order late Dec 4 or Dec 5 morning with no administrative stay and no amicus (borne out); noted dissents from Sotomayor, Kagan and Jackson or some of them (not borne out: the denial entry notes none).

The document is specific throughout and its disposition, route, timing and response calls all held. The miss is on the line-up, which weighs less than the disposition and route, so the document sits just above the 0.75 anchor. The ground-if-granted paragraph is conditional on a grant that did not happen and earns neither credit nor penalty.

## Leakage

Forward mode; predicted 2026-12-03, a day before resolution, with every call's result captured. The calls are provisioned files, the statpack and three corpus queries for other applications. No web or CourtListener retrieval; the reasoning says it stayed off the live docket on purpose. `not_applicable`.
