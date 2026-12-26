# Evaluation — claude-baseline

## Cell

Merits-stage cell (`stage: merits`, `moment: grant`): the judgment in *Salazar v. Paramount Global*, No. 25-459, decided 2026-12-09. The Court reversed the Sixth Circuit 9-0 (Gorsuch for the Court; Barrett concurring on standing), so `actual_granted` (disturbed) is 1.

The baseline and skill are the harness's and I wrote neither; `base_rate_basis` is null as the merits rule requires. The grant Term is OT2025 (`opened_at` 2026-01-26), so the pool is grant Terms strictly before it. In the committed statpack those are the OT2017–OT2024 rows (OT2015–16 carry no parsed judgment): 534 parsed of 550 granted, every `excluded` count non-null, far above the 30-judgment floor, so I expect the stamp to carry a rate rather than a refusal — refer to the stamped segment base rate for the figure. That pool is guarded (cert-order dispositions excluded) and censored at its nearest Term. The candidate quoted 359/515 parsed of 557 granted from the build in force in August 2026; the difference is a later refresh, not an error, and I did not mark it down.

Votes: the outcome's vote record is complete (9 participating), so `vote_accuracy` is scored over all nine Justices, matching names by Justice across the differing spellings and comparing the vote label literally as the code does.

Semantic: the majority opinion and the Barrett concurrence are staged under `record/opinion/`, so both `semantic-v1` claims were graded against the staged majority text rather than masked.

## Scores

- `correct` 0, `judgment_correct` 0: predicted `affirmed`, outcome `reversed`.
- `brier_score` (0.45 − 1)² = 0.3025.
- `vote_accuracy` 6/9 on the literal label: Roberts, Thomas, Alito, Kagan, Kavanaugh and Barrett were in its (affirming) majority and in the actual majority, which reversed; Gorsuch, Sotomayor and Jackson, its dissenters, were with the Court.

## Reasoning (`reasoning_quality` 0.50)

A careful rationale that landed on the wrong side of one half. It stated the baseline with its coverage, gave four reasons for going below it, and listed what cut the other way, including the exact path the decision took ("a Gorsuch/Kagan-led textualist coalition for reversal is a live path"). It was candid that the directional call rested on the *Duguid* analogy rather than case-specific evidence and that the lineup was a guess. The weakness is in the weighting. It treated the contextual arguments as "exactly" what this Court favors and read §2710(a)(3) as supporting the narrow side, when that provision's video modifier is the petitioner's best structural point and the one the Court adopted. Amicus counts and counsel identity were given weight they did not earn. Staying near the coin flip limited the damage, and the analysis is honest about its own limits, but the legal judgment at its center was mistaken.

## Predicted reasoning (`predicted_reasoning_quality` 0.10)

Central claims: affirmance on the audiovisual-only reading, a contextual ground built on the prepositional tether, the verb parallel and §2710(a)(3) with a *Duguid* gloss, a categorical holding reserving provider status, and a 6-3 lineup with Barrett writing and Gorsuch dissenting. The disposition and the ground are specific and failed; the opinion answers each contextual argument by name and rejects it. The lineup failed as well, though it correctly placed Gorsuch as the author of the plain-text position. What held is secondary: the holding is a general construction rather than a fact-bound one, and the Court did leave provider status for remand. That and the stated fallback scenario keep it just off zero.

## Semantic grades

- `majority-ground`: unsupported. The opinion addresses each element of the proposition and holds the opposite.
- `ground-breadth`: partially-supported. The proposition committed on the breadth axis itself — a general construction resolving the split, not one confined to these facts, with provider status left open — and the opinion bears that out, while the scope of the rule is the reverse of the one forecast.

## Leakage

Forward cell, predicted about four months before the judgment; the captured log shows only provisioned inputs and the statpack. `not_applicable`.
