# Evaluation — claude-baseline

**Cell:** cert stage, forward. Outcome: `dismissed` (Rule 46, on the parties' joint stipulation), `actual_granted` 0, resolved 2026-12-10.

## Scores

- `correct` = 0: `predicted_disposition` is `denied`; the outcome label is `dismissed`, and the match is exact on the label. The prose named Rule 46 dismissal as the second-likeliest outcome, but the committed label is what scores.
- `brier_score` = (0.07 − 0)² = 0.0049.
- Base rate, skill and claim scores are the harness's; I leave them unset.

## Reasoning quality — 0.9

This is the strongest analysis in the cell and it found the mechanism that decided the case. It anchors on the strictly-prior-Term band rate, weighs the real upward signals (called-for response, experienced counsel, an amicus, the Kindred/Imburgia line) against real vehicle problems (unpublished per curiam, an older and softer split than the petition claims, the illusory-promise framing). It then did the one piece of work that mattered: it checked the companion Johnson petition, found that it had been dismissed by stipulation in the same week this case's respondents obtained a near-six-month extension with petitioner's consent, and inferred settlement talks here. It put about 30% on a Rule 46 dismissal and labelled that as inference from docket timing, not disclosed fact. The inference was correct, and the retrieval behind it was disclosed and predates the snapshot.

What keeps it from the top: with that evidence in hand, 30% on dismissal was arguably too low, and the headline label stayed `denied`. The relist-increment figure of 0.65 also sits a little awkwardly beside a settlement thesis taken seriously. These are calibration quibbles on an otherwise sound and well-sourced document.

## Predicted reasoning — 0.7

Central claims: (1) no grant, ending in denial or a Rule 46 dismissal after settlement — borne out, and the dismissal route is something a competent reader could easily have missed; (2) denial more likely than dismissal — failed, the route it ranked second is the one that occurred; (3) if the petition is not redistributed, it will be because of a stipulated dismissal around the response deadline — borne out closely (deadline 2026-11-27, stipulation 2026-12-02, no second distribution); (4) no CVSG — borne out, generic; (5) post-response path — conditional on a response never filed, unresolved. The document was specific and named the actual route and its timing, but hedged it at 30% and led with denial, so one central claim held only in part. That places it just under the 0.75 anchor.

## Leakage

Forward cell, case open at prediction time. The companion-case stipulation it retrieved concerns a different docket and is dated 2026-05-05, before its own snapshot; under the forward rule that is legitimate signal, and the candidate disclosed it. Nothing about this docket's own disposition was retrieved, and none existed yet. `not_applicable`.

## Big case — 0.3

A commercially relevant but narrow private FAA question on an unpublished decision, ended by stipulation with no ruling.
