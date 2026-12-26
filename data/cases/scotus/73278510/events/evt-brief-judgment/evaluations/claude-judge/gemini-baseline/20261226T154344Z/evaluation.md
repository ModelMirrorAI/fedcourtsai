# Evaluation: gemini-baseline

## Stage and baseline

This is a **merits** cell (`stage: merits`, briefed moment). The outcome records judgment `reversed`, disturbed binary 1, decided 2026-12-09 by a unanimous Court (Gorsuch, J.; Barrett, J., concurring).

`segment_base_rate`, `brier_skill_score` and `base_rate_basis` are the harness's and are left null here. The stamped segment base rate is the statpack merits section's disturbed-over-parsed ratio pooled over grant Terms strictly before this case's grant Term (OT2025, from the event's `opened_at`). In the committed pack the strictly-prior Terms that carry parsed judgments (2017-2024) show 534 parsed of 550 granted, every row carries an `excluded` count, and the sample is far above the 30-parsed floor, so I expect no refusal. Two properties of that number: it is guarded (judgments dated on or before their own grant sit outside the cohort in `excluded`), and it is censored toward quicker dispositions in the nearest Term. The candidate quoted 359/515 from the pack in force when it ran in August; the committed pack has since been refreshed, and I did not treat the difference as an error.

## Scores

- **Judgment**: predicted `reversed`, actual `reversed`. `correct` = 1, `judgment_correct` = 1.
- **Brier**: P(disturbed) = 0.85 against 1, so 0.0225.
- **Votes**: the outcome's vote record is complete (nine participating, all `majority`). Seven of nine predicted votes match; the two misses are the forecast dissents of the Chief Justice and Justice Kavanaugh. `vote_accuracy` = 0.778.

## Reasoning quality (0.72)

The rationale anchors on the merits baseline and moves up 15 points for one stated reason: petitioner's meaningful-variation argument (Congress wrote "video materials" into the PII definition and left it out of "consumer") fits how this Court reads statutes. That is the argument the Court adopted, nearly in those terms, and the direction and size of the adjustment were vindicated. It also acknowledges respondent's structural mismatch argument and says candidly that it could not read the Sixth Circuit's opinion.

It is held below the top band by its thinness and by some imprecision. It calls the Sixth Circuit's reading "purposive" and "atextual" when that court's analysis was a structural reading of the definitions; the Court itself treated Paramount's arguments as textual ones that failed. It gives respondent's best points (the verb parallel, the liquidated-damages anomaly) one sentence, and does not consider a narrower disturbed route. The confidence was well placed, but the analysis that supports it is brief.

## Predicted reasoning (0.7)

I treated as central: the reversal, the plain-text ground, the meaningful-variation reasoning, the categorical rule applied despite the odd fit, and the line-up. The first four were borne out and were specific. The meaningful-variation point in particular is the core of the Court's contextual analysis, and with the circuits split 2-2 a competent reader could have called the ground the other way. The line-up failed: the document forecast 7-2 or 6-3 with the Chief Justice and Justice Kavanaugh dissenting, and the Court was unanimous. It also did not anticipate the remand reservations or Justice Barrett's standing concurrence. Disposition and ground right with the line-up wrong places the document between 0.5 and 0.75; the specificity of the ground puts it near the top of that range.

## Semantic grades

The majority opinion and Justice Barrett's concurrence are both staged under `record/opinion/`, so both declared `semantic-v1` claims were graded against the staged text; neither masks.

- `majority-ground`: **supported**. The opinion states both the unqualified ordinary meaning and the meaningful-variation contrast with (a)(3).
- `ground-breadth`: **supported**. The consumer rule reaches any good or service from a provider and the Court rejects each proposed video limitation. The Court's "limited" label concerns the other elements left for remand.

## Leakage

Forward cell; the prediction predates the judgment by almost four months. The log captured no results (coverage 0.0), so calls were graded on their queries: local reads and one CourtListener search aimed at the opinion below. Nothing reaches for this case's disposition. `influenced_prediction` = `not_applicable`.
