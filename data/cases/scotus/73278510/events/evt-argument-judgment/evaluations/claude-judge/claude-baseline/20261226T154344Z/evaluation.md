# Evaluation — claude-baseline

## Cell

This is a **merits** cell: the judgment entered after argument in *Salazar v. Paramount Global* (No. 25-459). The outcome records `judgment: reversed`, `actual_granted: 1` (disturbed), and a complete nine-Justice vote record (unanimous; Gorsuch for the Court, Barrett concurring).

- **Baseline and skill.** `segment_base_rate`, `brier_skill_score` and `base_rate_basis` are the harness's and are left null here. The stamped rate is pooled from the statpack's merits section over grant Terms strictly before the grant Term (certiorari was granted 2026-01-26, grant OT2025). The committed pack carries a merits section with non-null `excluded` counts and parsed rows for grant OT2017–OT2024 (534 parsed of 550 granted in those rows, far above the 30 floor), so I expect a stamped rate rather than a refusal; I quote none of my own. The pool is guarded (cert-order dispositions excluded) and censored at its nearest Term.
- **Votes.** `vote_provenance.complete` is true, so `vote_accuracy` is scored over the nine Justices both lists name.
- **Semantic grading.** The majority opinion is staged (`record/opinion/majority-opinion.txt`, sha256 824fc354…), so both `semantic-v1` claims are graded against its text; neither is masked.
- **Base-rate check.** The committed pack was refreshed after the prediction ran. I rebuilt the pack the candidate was placed against with `statpack-at` (build d10986950e33, landed 2026-10-27) and checked base-rate figures against that build, not the committed one.

## Scores

- `correct` = 1, `judgment_correct` = 1: predicted `reversed`, actual `reversed`.
- `brier_score` = (0.75 − 1)² = 0.0625.
- `vote_accuracy` = 7/9 = 0.778: Thomas and Alito were placed in dissent; all nine were in the majority.

## Reasoning quality — 0.78

Short and sound. The anchor is right (378 of 537 parsed, 70.4%, grant OT2017–OT2024, matching the build it was placed against) and it is used as an anchor, with a modest move to 0.75.

The Justice-by-Justice read held up well. It read Gorsuch's sparse questions about "similar audio visual materials" as a Justice "content to read 'consumer' broadly and fight elsewhere"; Gorsuch wrote the opinion, and its closing section leaves that provider question for remand. It put Barrett in the majority while noting her standing questions, and it treated Kavanaugh's shift during the respondent's turn as a lean to reverse. It noted Clement's concessions as weakening the structural argument, which is the argument the Court rejected.

It chose `reversed` over the vacatur the petitioner requested, and was right. Its weaknesses: it still expected Thomas and Alito to affirm, and it says it read only the tables of contents of the merits briefs, relying on the transcript for the arguments. The reasoning for staying below 0.85 (amicus weight, the standing risk, a DIG at about 4%) was proportionate.

## Predicted reasoning — 0.70

Central claims: the judgment, the ground, the breadth, the 7–2 line-up, and the writers. The judgment was called exactly. The ground was specific and borne out: unmodified "goods or services", "from" as source, the (a)(3) contrast, and an answer to the consequences argument through the remaining elements and prospective consent — the opinion's closing section says both. The breadth call (only the consumer definition, provider status and PII reserved) matches the opinion; the one miss there is standing, which the majority did not expressly reserve but passed over in silence.

The line-up and the writers failed: no dissent, and Gorsuch wrote, not Kagan. The hedged call that Kavanaugh or Barrett might concur was partly met by Barrett's standing concurrence. Disposition and ground right with the line-up wrong puts this in the 0.5–0.75 band, toward the top because the rest was specific.

## Leakage

Forward cell, predicted six weeks before the decision. The log shows only local reads of the provisioned record and the statpack; no web or MCP call. `influenced_prediction` = `not_applicable`.

## Semantic grades

Both claims `supported`. Two details overreach and are noted in the bases: the opinion does not use (a)(4) as a contrast, and it does not expressly decline to decide standing.
