# Evaluation — codex-baseline

**Outcome.** Certiorari denied on December 14, 2026, at the first conference: one distribution, no relist, no CVSG, no noted dissent or statement.

**Scores.** Predicted `granted` at P(grant) = 0.60 → `correct` = 0, Brier = (0.60 − 0)² = 0.36. Cert-stage cell; the segment base rate, skill and claim scores are the harness's and are left unset.

## Reasoning (`reasoning_quality` 0.35)

The document is clear, well cited to the briefs, and identified the same two obstacles that plausibly explain the denial: no post-*Kennedy* circuit conflict with an Eighth Circuit case already argued, and doubt about who would defend the statute. It also handled the base rates properly, noting that the amicus buckets count briefs at disposition and include petitions that advanced farther, and it sensibly discounted the shared conference date with the Louisiana petition.

The failure is in the weighing. Having called these "genuine reasons to pass", it still put a grant above even odds, about twelve times the band anchor, on the strength of the lower court's treatment of *Stone* alone. It never worked through who would supply four votes: the side that won below had no reason to seek review, and the Justices most likely to object to the ruling had reason to fear a grant. That omission is the difference between this document and a sound one, and it drove the wrong label. The secondary estimates were mixed: the low probability of a writing on denial was the best of the panel on what happened, while the 70% relist figure failed.

## Predicted reasoning (`predicted_reasoning_quality` 0.10)

Central claims: (1) a grant after one further distribution — failed on both halves, the Court denied with no relist; (2) no CVSG — borne out, but nearly given by the nature of the dispute; (3) a grant confined to the first question with full briefing and argument — stated as an expectation rather than a conditional, and failed with the disposition; (4) if denied, no public dissent or statement — borne out, and a real call that others on this record made the other way. The forecast was specific and wrong in direction on the disposition and the route, which puts it at the bottom anchor; the correct no-writing call on the denial branch earns a little above zero.

## Leakage

Forward cell, predicted 2026-11-26 against a 2026-12-14 resolution. The CourtListener rows are unobserved in the log and were graded on their queries, which are bounded at the prediction date and directed at the Eighth Circuit docket. Nothing shows this petition's disposition. `not_applicable`.
