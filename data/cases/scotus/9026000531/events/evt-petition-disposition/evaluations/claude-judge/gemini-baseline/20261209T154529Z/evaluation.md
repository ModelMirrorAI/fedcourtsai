# Evaluation — gemini-baseline

Cert-stage cell (`moment: distribution`), forward mode. Outcome: **denied** on 2026-12-07 after a single distribution for the 12/4/2026 conference; no CVSG, no noted dissent.

## Scores

- `correct` = 1: predicted `denied`, actual `denied`.
- `brier_score` = (0.005 − 0)² = 0.000025.
- Base rate, skill and basis are the harness's to stamp; I wrote none. No `vote_accuracy` (cert cell), no `semantic_grades` (no semantic set on a cert cell).

## Reasoning quality — 0.82

A thorough, well-organized rationale whose four reasons for moving far below the frozen anchor are the right ones, in the right order.

- It leads with the waiver and explains why it matters structurally: a petition distributed on a waiver must first draw a call for response before a grant is realistic.
- It reads the whole record, including the appendix: the single-judge order by Judge Jones applying *Slack* (confirmed in the staged petition), the district court's opinion, and the March 2023 transmittal letter noting the mandate had already issued.
- Its doctrinal account is the most developed of the cell: *Clay*'s finality rule applied to Green's own January 2023 denial, and the Rule 12.4 / Rule 13.3 contrast answering the petition's rehearing analogy.
- It flags a possible custody/collateral-consequences vehicle issue from the six-month sentence and supervised release, which the petition supports.

Marks off for a few claims stated more firmly than the evidence behind them. "Lower courts uniformly hold" rests on a single CourtListener search returning mostly district-court orders — fair support for "no split", thinner for uniformity. The empty same-question list is read as "indicating no companion or pending split petitions", more than a thresholded similarity index can show. The anchor is described as a ten-Term window pooled over nine Terms without comment. None of this affects the conclusion.

## Predicted reasoning — 0.7

Central claims: no further distribution or relist; denial on the order list immediately following the December 4 conference; no CVSG; a routine denial with no dissent or statement; and a conditional account of a grant (QP1, textual ground, plenary somewhat likelier). The first four are all borne out by the outcome and docket. The conditional grant content never came into play and earns neither credit nor penalty.

The forecast is specific about the procedural path and gives reasons for each step, and all of it held, which puts it above the generic midpoint. It does not reach the top of the scale because that path is the heavily modal one for a waived, once-distributed, unsplit petition, and the no-CVSG call is close to entailed by the United States being the respondent.

## Leakage

Forward cell; `influenced_prediction` = `not_applicable`, `leakage_suspected` = false. I confirmed rather than assumed. Every call in this log is `outcome_only`, so no result was observed and the absence of a late document date proves nothing by itself; I graded on the queries. They target the provisioned record, the two 2023 direct-review dockets (22-508, 22-729) whose denials are already reproduced in the petition appendix, two reporter citations, and lower-court § 2255(f)(1) decisions. None reaches for this docket's disposition, and the prediction was written a month before that disposition existed. No `data/qp-topics/` read.

## Big case — 0.05

A self-described very narrow, unsplit limitations question from an unpublished COA denial, with a waived response and no amici; stakes are confined to this petitioner.
