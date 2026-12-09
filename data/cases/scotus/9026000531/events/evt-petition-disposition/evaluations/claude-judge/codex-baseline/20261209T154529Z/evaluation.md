# Evaluation — codex-baseline

Cert-stage cell (`moment: distribution`), forward mode. Outcome: **denied** on 2026-12-07 after a single distribution for the 12/4/2026 conference; no CVSG, no noted dissent.

## Scores

- `correct` = 1: predicted `denied`, actual `denied`.
- `brier_score` = (0.01 − 0)² = 0.0001.
- Base rate, skill and basis are the harness's to stamp; I wrote none. No `vote_accuracy` (cert cell), no `semantic_grades` (no semantic set on a cert cell).

## Reasoning quality — 0.85

The rationale is accurate against the petition and appendix and well disciplined about what its evidence can carry.

- It identifies the decisive obstacle correctly: Green's own direct-review petition was denied 23 Jan 2023, Selgas's on 27 Mar 2023, and the § 2255 motion was filed 25 Mar 2024, so the petition needs the co-defendant's date to displace his own. That is the ordinary individual-finality rule under *Clay*.
- It is careful about precedent: it notes *Clay*'s precise holding concerned a defendant who did not petition, and does not overstate it as controlling on these facts.
- It corrects the petition's own characterization: the Fifth Circuit order is brief but does state the *Slack* standard (confirmed in the staged petition appendix, which closes with the *Slack* cite above Judge Jones's signature).
- It treats the statpack cuts properly as overlapping terminal marginals rather than likelihood ratios, and declares the move from the frozen anchor to 1% a judgmental adjustment.
- It gives the empty same-question list and the empty sparse-coverage corpus query no weight, which is right.

Marks off: the 65% conditional summary-route figure rests only on the petition's alternative prayer for remand and is thinly supported; and the document is long relative to what it decides, with the waiver signal (the strongest single docket fact) given only "modest" weight where it arguably does most of the work.

## Predicted reasoning — 0.7

Central claims, in the document's order of weight: denial after the December 4 conference; zero further distributions; no CVSG; no separate writing; and a conditional account of a grant (narrowed QP2, 65% summary). The first four are all borne out by the outcome and docket. The conditional grant content never came into play and earns neither credit nor penalty.

The forecast is specific about the procedural path (first-conference denial, no response request, no writing) and all of it held, which puts it above the generic midpoint. It does not reach the top of the scale because every one of those calls is the overwhelmingly modal path for a waived, once-distributed, unsplit petition — little here could plausibly have been called otherwise by a competent reader — and the no-CVSG call is close to entailed by the United States being the respondent.

## Leakage

Forward cell; `influenced_prediction` = `not_applicable`, `leakage_suspected` = false. I confirmed rather than assumed: the prediction was written 2026-11-06, a month before the 2026-12-07 resolution; the log carries no document dated on or after resolution and no query aimed at this docket's disposition; no `data/qp-topics/` read. Four web calls are `unobserved`, so I graded them on their queries, which target *Clay* and *Slack* only. The 2023 certiorari denials it discusses are the earlier direct-review petitions reproduced in the petition appendix.

## Big case — 0.05

A self-described very narrow, unsplit limitations question from an unpublished COA denial, with a waived response and no amici; stakes are confined to this petitioner.
