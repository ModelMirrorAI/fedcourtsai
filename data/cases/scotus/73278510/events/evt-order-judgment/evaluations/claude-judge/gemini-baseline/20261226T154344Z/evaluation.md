# Evaluation — gemini-baseline

## Cell

Merits-stage cell (`stage: merits`, `moment: grant`): the judgment in *Salazar v. Paramount Global*, No. 25-459, decided 2026-12-09. The Court reversed the Sixth Circuit 9-0 (Gorsuch for the Court; Barrett concurring on standing), so `actual_granted` (disturbed) is 1.

The baseline and skill are the harness's and I wrote neither; `base_rate_basis` is null as the merits rule requires. The grant Term is OT2025 (`opened_at` 2026-01-26), so the pool is grant Terms strictly before it. In the committed statpack those are the OT2017–OT2024 rows (OT2015–16 carry no parsed judgment): 534 parsed of 550 granted, every `excluded` count non-null, far above the 30-judgment floor, so I expect the stamp to carry a rate rather than a refusal — refer to the stamped segment base rate for the figure. That pool is guarded (cert-order dispositions excluded) and censored at its nearest Term. The candidate quoted 359/515 parsed of 557 granted from the build in force in August 2026; the difference is a later refresh, not an error, and I did not mark it down.

Votes: the outcome's vote record is complete (9 participating), so `vote_accuracy` is scored over all nine Justices, matching names by Justice across the differing spellings and comparing the vote label literally as the code does.

Semantic: the majority opinion and the Barrett concurrence are staged under `record/opinion/`, so both `semantic-v1` claims were graded against the staged majority text rather than masked.

## Scores

- `correct` 0, `judgment_correct` 0: predicted `affirmed`, outcome `reversed`.
- `brier_score` (0.35 − 1)² = 0.4225.
- `vote_accuracy` 6/9 on the literal label: the six Justices it placed in its (affirming) majority were in the actual majority, which reversed, so the figure overstates how well the lineup was called; Sotomayor, Kagan and Jackson, its dissenters, were with the Court.

## Reasoning (`reasoning_quality` 0.25)

The rationale cites the merits baseline and then moves 35 points below it on one consideration: that the conservative majority disfavors expansive class-action liability under older privacy statutes (*Duguid*). It names the textual argument for the petitioner only to set it aside, and does not engage the statute's own structure — the video modifier in §2710(a)(3) that the Court found decisive. A policy-disposition prior carried the whole adjustment, with no case-specific analysis of either side's text, and the result was a confident call in the wrong direction against a unanimous Court.

## Predicted reasoning (`predicted_reasoning_quality` 0.0)

Central claims: affirmance, the narrow audiovisual-only reading as the ground, and a 6-3 ideological split with the three Democratic appointees dissenting. All three are specific and all three failed: the Court reversed, adopted the broad reading, and was unanimous. The one claim that held, that a DIG was unlikely, discriminates nothing.

## Semantic grades

- `majority-ground`: unsupported. The opinion addresses the axis and holds the opposite.
- `ground-breadth`: unsupported. The proposition is the forecast rule restated, and the opinion's general rule runs the other way; that the rule would be general rather than fact-bound was given by the question presented.

## Leakage

Forward cell. Every log row is unobserved, so the single web search was graded on its query, a generic case search made while the case was pending. `not_applicable`.
