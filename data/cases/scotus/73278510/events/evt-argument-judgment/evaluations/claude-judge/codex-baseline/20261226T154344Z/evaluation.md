# Evaluation — codex-baseline

## Cell

This is a **merits** cell: the judgment entered after argument in *Salazar v. Paramount Global* (No. 25-459). The outcome records `judgment: reversed`, `actual_granted: 1` (disturbed), and a complete nine-Justice vote record (unanimous; Gorsuch for the Court, Barrett concurring).

- **Baseline and skill.** `segment_base_rate`, `brier_skill_score` and `base_rate_basis` are the harness's and are left null here. The stamped rate is pooled from the statpack's merits section over grant Terms strictly before the grant Term (certiorari was granted 2026-01-26, grant OT2025). The committed pack carries a merits section with non-null `excluded` counts and parsed rows for grant OT2017–OT2024 (534 parsed of 550 granted in those rows, far above the 30 floor), so I expect a stamped rate rather than a refusal; I quote none of my own. The pool is guarded (cert-order dispositions excluded) and censored at its nearest Term.
- **Votes.** `vote_provenance.complete` is true, so `vote_accuracy` is scored over the nine Justices both lists name.
- **Semantic grading.** The majority opinion is staged (`record/opinion/majority-opinion.txt`, sha256 824fc354…), so both `semantic-v1` claims are graded against its text; neither is masked.
- **Base-rate check.** The committed pack was refreshed after the prediction ran. I rebuilt the pack the candidate was placed against with `statpack-at` (build d10986950e33, landed 2026-10-27) and checked base-rate figures against that build, not the committed one.

## Scores

- `correct` = 0, `judgment_correct` = 0: predicted `vacated`, actual `reversed`. Both disturb, but the label is an exact match.
- `brier_score` = (0.78 − 1)² = 0.0484.
- `vote_accuracy` = 6/9 = 0.667: Thomas, Alito and Barrett were placed in dissent; all nine were in the majority.

## Reasoning quality — 0.70

The rationale is careful and honest about its limits. The base rate is right: 378 disturbed of 537 parsed (70.4%), 537 of 553 granted, 66 excluded, over grant OT2017–OT2024 — every figure matches the build the candidate was placed against. It correctly kept the cert band and relist count out of a merits forecast.

The legal read identified the ground the Court adopted: the (a)(3) modifier contrast and the source reading of the provider phrase. It gave the respondent's integrated-transaction argument real weight instead of dismissing it, and it read Kavanaugh's later exchanges as a lean toward a bounded ruling, which is how the Court came out. It flagged Barrett's standing questions and said she might write separately on jurisdiction, which she did.

Two things cost it. It placed Barrett in dissent (flagged as its least secure call) and expected three dissenters in a case that was unanimous, so it over-read hostile questioning from Thomas, Alito and Barrett as votes. And it made `vacated` the modal judgment at 0.47 against 0.30 for `reversed`, leaning on the petitioner's prayer for vacatur; the Court reversed. The 0.78 probability was a modest, reasonable move off the anchor.

## Predicted reasoning — 0.55

Central claims: the judgment class, the ground, the breadth and standing path, the 6–3 line-up with an Alito dissent, and Kagan's authorship. The ground and the breadth were specific and borne out: the document said the Court would separate consumer status from protected information, read the provider phrase as source, reject the same-transaction theory, point to consent, and reserve provider status and PII. The opinion does each of these. It also said the Court would reach the merits despite standing, which it did.

The judgment class missed (vacated, not reversed), the line-up missed by three votes including a dissent that was never written, and the author was wrong. With the ground right, the disposition right in direction only, and the line-up and writers wrong, this sits a little above the middle of the scale.

## Leakage

Forward cell, predicted six weeks before the decision. Nothing in the log or prose shows this case's disposition. The candidate disclosed a web search for the statute's text that surfaced pre-decision argument coverage; that is legitimate forward signal and the disclosure counts for the cell. `influenced_prediction` = `not_applicable`.

## Semantic grades

Both claims `supported`; the bases quote the opinion passages relied on.
