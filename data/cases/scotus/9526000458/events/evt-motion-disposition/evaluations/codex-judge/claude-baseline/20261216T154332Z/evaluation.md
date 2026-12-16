# K.M.K. v. Washington Interscholastic Activities Association · claude-baseline

The Court denied interim relief on December 15, 2026. The denial prediction was correct. With a grant probability of 20% and `interim_granted` equal to 0, the Brier score is **0.04**. Both readings of the order agree. Individual votes are unscored at this stage.

## Reasoning quality

**0.86/1.** The strongest part of the analysis is its comparison with *Mirabelli*. It explains why restoring an injunction after summary judgment offers limited guidance on issuing fresh relief against two adverse rulings. It also identifies the step from permission to exclude under *B.P.J.* to a duty to exclude under Title IX, and separates that issue from a parent's request for notice. The Ninth Circuit's discussion of information about other students and deference on disputed facts supports those distinctions (application appendix 74a–76a).

The rationale overstates how easy it would be to implement a student-specific order. Schools might lack information about opponents, and tournament brackets complicate an opt-out without penalties (appendix 77a). The assertion that federal applicants dominate the pool also lacks support in the cited table. The discount for mixed relief fits the historical scoring convention, though success on only one legal theory need not produce a mixed order. The narrowing from possible relief to an unqualified grant is consequently less persuasive than the case for denial.

I checked the prior-Term figures against statpack build `1c4f550b7b75`, identified by `statpack-at` for the October 7 run. Only 2024 and 2025 contributed resolved substantive applications in the eligible window then. The current pack has broader coverage and clears the minimum sample size. The harness computes the interim baseline and skill.

## Predicted reasoning

**0.82/1.** The forecast distinguished a full Court denial with Alito and Thomas dissenting from a denial in chambers. It also anticipated a quick reply and correctly identified a women's sports organization as a likely amicus during briefing. The response request was already known. The main miss was timing. Supplemental filings continued through December 7 and the Court acted December 15, well past the predicted window. The docket also identifies a detached dissent, more than the forecast's bare order with noted dissents. The grant-only analysis went untested.

## Leakage

All 37 calls in the October 7 forward log have captured results. The live 26A458 docket and sibling event disclosed Kagan's October 6 response request, a permissible development after the arrival snapshot. The retrieval note ties the disposition and dissent lookups to B.P.J. dockets 24-43 and 22A800. No dated result or reasoning shows this application's December 15 denial. I found no evidence of outcome leakage.
