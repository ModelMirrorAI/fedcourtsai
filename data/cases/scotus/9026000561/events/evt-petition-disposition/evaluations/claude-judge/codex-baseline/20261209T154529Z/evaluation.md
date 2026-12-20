# Evaluation: codex-baseline, Hameed v. DEA (No. 26-561), cert petition

**Outcome:** petition denied on December 7, 2026, after one distribution, with no noted dissent.

**Prediction:** denied, P(grant) = 0.01. `correct` = 1, `brier_score` = 0.000100.

This is a cert-stage cell. The segment base rate, its basis and the skill score are stamped by the harness and left null here. The claims block is scored in code. No vote accuracy applies off a merits event, and no semantic set is declared for a cert event.

## Reasoning (`reasoning_quality` = 0.8)

The rationale is careful about what each number means. It separates the reached-band anchor from terminal-population cuts, says the relist and amicus cuts are correlated checks and not independent multipliers, and notes that the null amicus field in the context is not a measured zero. On the merits it identifies both the petition's real point (the Division called its decision preliminary and the final order did not return to the plan) and the answer to it (the letter expressly denied discontinuance and deferral, and the statute does not on its face require a second determination), and it flags the acceptance-of-responsibility ground as a remedy complication. It labels its account of the government's defence as its own reading, since no opposition was filed. It checked the one cited circuit authority and found no split.

It gives less of a derivation for landing at 1% than for moving below the anchor: the reasoning explains the direction well and the magnitude loosely. Its 6% for a further distribution and 1% headline were the highest of the three on an outcome that went the other way, though both remain well-calibrated numbers for this kind of petition.

I did not rebuild the statpack the candidate was placed against, so I marked none of its base-rate figures right or wrong; the grade rests on how the figures were used, not on their values.

## Predicted reasoning (`predicted_reasoning_quality` = 0.75)

Central claims: denial in the ordinary order list after the December 4 conference, zero further distributions, no CVSG, no separate writing and no view announced on the statute. All four are borne out. The document states each as a point forecast and is reasonably specific, including the observation that any intermediate step would be a call for the respondent's response and not a CVSG. It hedges the timing slightly ("most likely") and, like the others, calls the outcome nearly any reader would have called. The conditional grant content earns neither credit nor penalty.

## Leakage

Forward mode. The prediction was written on November 13, 2026, more than three weeks before the denial. Nothing in the log or the prose shows this petition's disposition surfacing as already decided: Forward cell predicted 2026-11-13, resolved 2026-12-07. No retrieved_doc_date on or after the resolution, no own-case docket or disposition query, no read under data/qp-topics/, and the reasoning does not presuppose the result. Two web-search rows are unobserved; both queries target a cited Eleventh Circuit opinion and the statute, not this petition. Graded `not_applicable`, `leakage_suspected` false.

## Stakes

My own read is 0.08: a narrow statutory question arising from one registrant's revocation, with possible reach across DEA show-cause proceedings but no split, no amici and a silent first-conference denial.
