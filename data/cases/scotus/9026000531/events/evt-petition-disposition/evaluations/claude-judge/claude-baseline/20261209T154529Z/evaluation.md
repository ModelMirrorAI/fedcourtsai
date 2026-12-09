# Evaluation — claude-baseline

Cert-stage cell (`moment: distribution`), forward mode. Outcome: **denied** on 2026-12-07 after a single distribution for the 12/4/2026 conference; no CVSG, no noted dissent.

## Scores

- `correct` = 1: predicted `denied`, actual `denied`.
- `brier_score` = (0.01 − 0)² = 0.0001.
- Base rate, skill and basis are the harness's to stamp; I wrote none. No `vote_accuracy` (cert cell), no `semantic_grades` (no semantic set on a cert cell).

## Reasoning quality — 0.72

A compact rationale that picks the right factors and weights them sensibly.

- It leads with the strongest docket signal: the Government waived, and the grant path therefore runs through a call for response that had not happened.
- It names the vehicle problem (unpublished COA denial on a § 2255 limitations ruling), the petition's own concession that the question is narrow and unsplit, and *Clay* as the governing finality rule — all accurate against the staged petition.
- It notes the 0-relist terminal bucket alongside the frozen anchor, a reasonable cross-check, though it presents that terminal figure as "closer to where a waived, once-distributed petition actually sits" without acknowledging that it describes where petitions ended rather than a forward risk set.

Marks off for depth. The candidate says it did not read the Fifth Circuit order or district-court opinion "separately", although both sit in the petition appendix it was provisioned; its log shows it read only the first 400 lines of the 1,009-line petition. So its account of the lower-court reasoning is second-hand from the petitioner. *Clay* is stated somewhat more firmly than its holding supports on these facts. The conclusions are sound, but they rest on less of the record than was available.

## Predicted reasoning — 0.72

Central claims: denial at the December 4 conference, on the order list expected Monday 7 December; no further distribution; no CVSG; no separate writing. All borne out — the denial was entered on exactly 7 December, after one distribution, with no noted dissent. The conditional content (QP1 as the question, plenary somewhat likelier than summary) never came into play and earns neither credit nor penalty.

The document is terse but commits cleanly, including to the order-list date. It stays short of the top of the scale because the path it called is the heavily modal one for a waived, once-distributed, unsplit petition, the date follows mechanically from the conference date, and the no-CVSG call is close to entailed by the United States being the respondent.

## Leakage

Forward cell; `influenced_prediction` = `not_applicable`, `leakage_suspected` = false. I confirmed rather than assumed: the prediction was written 2026-11-06, a month before resolution; every logged call is captured and none reaches outcome material; there were no web or CourtListener calls; no `data/qp-topics/` read.

## Big case — 0.05

A self-described very narrow, unsplit limitations question from an unpublished COA denial, with a waived response and no amici; stakes are confined to this petitioner.
