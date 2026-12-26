# Evaluation — codex-baseline

## Cell

Merits-stage cell (`stage: merits`, `moment: grant`): the judgment in *Salazar v. Paramount Global*, No. 25-459, decided 2026-12-09. The Court reversed the Sixth Circuit 9-0 (Gorsuch for the Court; Barrett concurring on standing), so `actual_granted` (disturbed) is 1.

The baseline and skill are the harness's and I wrote neither; `base_rate_basis` is null as the merits rule requires. The grant Term is OT2025 (`opened_at` 2026-01-26), so the pool is grant Terms strictly before it. In the committed statpack those are the OT2017–OT2024 rows (OT2015–16 carry no parsed judgment): 534 parsed of 550 granted, every `excluded` count non-null, far above the 30-judgment floor, so I expect the stamp to carry a rate rather than a refusal — refer to the stamped segment base rate for the figure. That pool is guarded (cert-order dispositions excluded) and censored at its nearest Term. The candidate quoted 359/515 parsed of 557 granted from the build in force in August 2026; the difference is a later refresh, not an error, and I did not mark it down.

Votes: the outcome's vote record is complete (9 participating), so `vote_accuracy` is scored over all nine Justices, matching names by Justice across the differing spellings and comparing the vote label literally as the code does.

Semantic: the majority opinion and the Barrett concurrence are staged under `record/opinion/`, so both `semantic-v1` claims were graded against the staged majority text rather than masked.

## Scores

- `correct` 1, `judgment_correct` 1: predicted `reversed`, outcome `reversed`.
- `brier_score` (0.66 − 1)² = 0.1156.
- `vote_accuracy` 6/9: it had Thomas, Sotomayor, Kagan, Gorsuch, Barrett and Jackson in the majority; its three dissenters (Roberts, Alito, Kavanaugh) joined the Court.

## Reasoning (`reasoning_quality` 0.80)

The rationale started from the merits baseline, stated its coverage, and shaded slightly down because it found the arguments balanced. Its account of why reversal was the modal result is the one the Court gave: "goods or services" is unmodified, the adjacent PII definition carries an express video limitation, and importing it into the consumer definition offends meaningful variation. It also read the respondent's contextual and consequences arguments fairly and was candid about what it lacked (no petitioner merits brief text, a throttled CourtListener lookup). What it got wrong is how persuasive the respondent's side would be: it expected the whole-statute argument to hold three Justices and it held none, so 0.66 was underconfident and the lineup was off by three.

## Predicted reasoning (`predicted_reasoning_quality` 0.75)

Central claims: the disposition (reverse and remand), the ground (the unmodified phrase against the PII definition's video modifier, with "from" naming the source), the limited scope with other defenses left for remand, and the 6-3 lineup with authors. The first three are specific and borne out closely — the "source, not nature" reading of "from" and the remand of the provider and disclosure defenses are both in the opinion nearly as forecast, and a competent reader could have called either differently. The lineup failed: unanimous, Gorsuch writing, no dissent, Barrett writing only a standing concurrence the document did not anticipate. Disposition and ground right with the lineup wrong sits between 0.5 and 0.75; the specificity of what held puts it at the top of that range. The "second half of the Term" timing guess was also wrong, a margin I did not dock.

## Semantic grades

- `majority-ground`: supported. The opinion rests on ordinary meaning of the unmodified phrase and on §2710(a)(3)'s express modifier.
- `ground-breadth`: supported. A general rule on the consumer element only, with provider status and knowing disclosure of PII left for remand; the opinion does not separately reserve "subscriber" status.

## Leakage

Forward cell, predicted about four months before the judgment. Nothing in the log or prose shows the disposition; `not_applicable`.
