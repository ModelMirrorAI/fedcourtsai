# Evaluation — gemini-baseline

## Cell

This is a **merits** cell: the judgment entered after argument in *Salazar v. Paramount Global* (No. 25-459). The outcome records `judgment: reversed`, `actual_granted: 1` (disturbed), and a complete nine-Justice vote record (unanimous; Gorsuch for the Court, Barrett concurring).

- **Baseline and skill.** `segment_base_rate`, `brier_skill_score` and `base_rate_basis` are the harness's and are left null here. The stamped rate is pooled from the statpack's merits section over grant Terms strictly before the grant Term (certiorari was granted 2026-01-26, grant OT2025). The committed pack carries a merits section with non-null `excluded` counts and parsed rows for grant OT2017–OT2024 (534 parsed of 550 granted in those rows, far above the 30 floor), so I expect a stamped rate rather than a refusal; I quote none of my own. The pool is guarded (cert-order dispositions excluded) and censored at its nearest Term.
- **Votes.** `vote_provenance.complete` is true, so `vote_accuracy` is scored over the nine Justices both lists name.
- **Semantic grading.** The majority opinion is staged (`record/opinion/majority-opinion.txt`, sha256 824fc354…), so both `semantic-v1` claims are graded against its text; neither is masked.
- **Base-rate check.** The committed pack was refreshed after the prediction ran. I rebuilt the pack the candidate was placed against with `statpack-at` (build d10986950e33, landed 2026-10-27) and checked base-rate figures against that build, not the committed one.

## Scores

- `correct` = 0, `judgment_correct` = 0: predicted `vacated`, actual `reversed`. (The prediction's `predicted_disposition` is `granted`, not `other`; a merits cell is scored on the judgment, so this does not change the score.)
- `brier_score` = (0.72 − 1)² = 0.0784.
- `vote_accuracy` = 7/9 = 0.778: Thomas and Alito were placed in dissent; all nine were in the majority.

## Reasoning quality — 0.62

The argument analysis is thorough and mostly right. It quoted the Kagan exchange that became the Court's ground, read Gorsuch's (a)(4) question as a sign he would not narrow "goods or services", put Barrett and Roberts in the majority, and identified meaningful variation against (a)(3) as the decisive step.

The base-rate section is weaker. It pooled only OT2020–OT2024 on the docket Term, not the registered ten-Term lookback on the grant Term. Its pooled figure (about 70.2%) is close to the right one, but the per-Term rates it quotes (56.5% for OT2022, 79.7% for OT2020, 74.2% for OT2024, 71.7% for OT2023) do not match the merits table in the build it was placed against (69.9%, 82.4%, 67.1%, 62.5%), and I could not trace them to that table. The Sixth Circuit "elevated disturbance rate" claim cites no figure.

On the outcome, it chose `vacated` with confidence, calling it "the standard disposition" for this posture; the Court reversed. It expected a 7–2 split and elevated Kavanaugh as the likely concurrence writer; the decision was unanimous and Barrett wrote the concurrence, on standing. Its probability of 0.72 barely moved off the anchor despite a reading of the argument that found seven votes.

## Predicted reasoning — 0.55

Central claims: the judgment class, the majority's textual ground, the structural separation of consumer status from PII with the remand reservations, the 7–2 line-up with Kagan writing and an Alito dissent, and a Kavanaugh concurrence. The ground was the most specific of the three documents and largely borne out: ordinary meaning at enactment, meaningful variation against (a)(3), "from" as source, and the point that (a)(3) uses the same trailing phrase yet adds "video" — the opinion makes each. Some of the added reasoning (the marketing exception, subsections (d) and (e), *Russello* and *Pulsifer*) is not in the opinion, which is a margin.

The judgment class missed. The document committed in detail to an Alito dissent joined by Thomas and to a Kavanaugh concurrence, and neither exists; the author was wrong. The ground earns the credit; the disposition label and every writing call failed, so this sits just above the middle.

## Leakage

Forward cell, predicted six weeks before the decision. Every log row is `unobserved`, so the calls are graded on their queries: all are local reads of the provisioned record, schemas, pipeline source and the statpack. No web or MCP query appears. `influenced_prediction` = `not_applicable`.

## Semantic grades

Both claims `supported`; the bases quote the opinion passages relied on.
