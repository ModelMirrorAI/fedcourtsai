# Evaluation — codex-baseline — scotus/9026000492, evt-petition-disposition

Cert-stage cell (stage `cert`, moment `distribution`). Outcome: **denied** on 2026-12-07 after a single distribution, no CVSG, no noted dissent.

## Scores
- `correct` = 1: predicted `denied`, actual `denied`.
- `brier_score` = (0.015 − 0)² = 0.000225 (the highest of the three, though all are tiny).
- Segment base rate, skill and claim scores are the harness's; left unwritten. No vote accuracy on a cert cell; no semantic grades (none declared at cert).

## Reasoning quality — 0.85
The most record-grounded rationale of the three. It actually read the decision below and uses it: the order is an unpublished Rule 23 order; it recognises the disjunctive arise-out-of-or-relate-to test and discusses *Ford*'s rejection of strict causation, so the petition's "causation-only" portrayal overstates the conflict; ¶34 finds no evidence these plaintiffs bought product handled by the Illinois packagers; ¶¶35–36 reject the Walgreens theory and insist on jurisdiction over each defendant. I checked those paragraph cites against the staged appendix and they are accurate. That tracing gap is the real vehicle problem, and this candidate is the one that found it in the record rather than asserting it. Docket facts are right (waivers Oct 19, 180 plaintiffs, the 26M24 distribution correctly set aside as a sealing motion).

Its statistical handling is careful: it notes the no-amicus line conditions on terminal amicus status, that terminal relist buckets are not forward transition probabilities, and that overlapping cuts must not be multiplied. It discloses what the truncated appendix prevented and that its corpus queries returned nothing useful.

Minor reservations: 1.5% and a 2.5% dissent-from-denial probability are somewhat generous for a double-waiver petition with no response call, and the petition-side case ("keeps the probability above a negligible value") is given a little more weight than the posture warranted. These are calibration quibbles on an analysis that was sound.

## Predicted reasoning — 0.70
Central claims: denial on the first order list after the Dec 4 conference, zero further distributions, no CVSG, no noted dissent or statement. All borne out by `outcome.json` and the docket. The conditional grant-side forecast (narrowed QP, registration theory not added, plenary over summary) is unresolved and earns nothing. The document commits to each call but wraps each in a probability and is slightly less concrete than the others (no date named); and, as for all three, the path it called was the expected one. Mostly-borne-out specific claims without discriminating content: 0.70.

## Leakage
Forward cell; predicted 2026-11-18 while the petition was pending. Nothing in the log or prose surfaces this case's disposition; the only dated retrieval (2026-04-30) precedes it. `not_applicable`.

## Big case — 0.25
A recurring mass-tort forum question, but a weak vehicle that drew no response, no amici and a one-line denial.
