# Evaluation: claude-baseline, scotus/9526000859, evt-motion-disposition

**Outcome.** Application 26A859 (stay of a vexatious-litigant filing injunction, Gupta v. Walt Disney Co.) was denied by Justice Thomas alone on 2026-12-22, with no response request, no referral and no amicus filing. `interim_reading` is `denied`, `interim_granted` is 0.

**Scores.** Predicted `denied` at probability 0.01: `correct` = 1 (same side of the granted/ungranted line), `brier_score` = (0.01 - 0)^2 = 0.0001.

This is an **interim** cell. The baseline (`segment_base_rate`), `brier_skill_score` and `base_rate_basis` are the harness's to stamp from the committed statpack's interim pool; I wrote none of them and quote no rate of my own. If the stamped rate comes back null, the stamp's own refusal ground applies; I did not pool the section myself. `vote_accuracy` is omitted (not a merits cell), no `semantic_grades` block is written (no semantic set on an interim cell), and `claim_scores` is left to the harness. The prediction's `context.band` is null, the ordinary interim shape.

## Reasoning quality: 0.75

The rationale is concise and sound: correct pool and private/unmarked anchor, then a reasoned drop to 1% based on the vexatious-litigant posture, an unpublished factbound decision below, waived responses on the linked petition, a five-month-old mandate, and a non-urgent harm (a Rule 60 motion against a decade-old judgment). It is candid that its true belief is below 0.01 and about its limits (application skimmed in the appendix, no precedent checks). It is thinner than the others on the legal merits: the split is dismissed as 'asserted, not developed' without checking the cited cases, and the injunction's actual terms are not analysed. Its referral theory (renewal to a second Justice under Rule 22.4) is a real mechanism and was reasoned honestly as its least certain number, but 25% was generous given the January 8 conference it itself identified; no referral occurred before the event resolved.

## Predicted reasoning: 0.8

Central claims: denial by Thomas himself in December without opinion, no response, no first-submission referral, no amici or writing. All held. The document was specific on route and timing and correctly said Thomas would not refer. Its distinctive claim, a roughly one-in-four renewal under Rule 22.4, is a later contingency the staged record does not settle (no renewal appears as of the day after denial), so it is unresolved, earning neither credit nor penalty. Slightly less specific on timing than it could have been ('within a few weeks'), and the merits paragraph is unverifiable against a reasonless order.

## Leakage

Forward cell, run 2026-12-16, six days before the 2026-12-22 denial. Log fully captured: prompt/schema reads, provisioned record, statpack, and two corpus queries (26-5900, dated 2026-10-22; one refused usage error). No CourtListener or web calls. Nothing touches this application's disposition; reasoning states no knowledge of the outcome. Graded `not_applicable`; `leakage_suspected` = false.

## Big case: 0.03

Pro se application to stay a single-division vexatious-litigant filing injunction affirmed in an unpublished Eleventh Circuit opinion; denied by the Circuit Justice alone in 18 days with no response, referral, amicus or writing. No stakes beyond the applicant.
