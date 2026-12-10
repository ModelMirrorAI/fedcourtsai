# Evaluation — codex-baseline

**Cell:** scotus/9026000529, `evt-petition-disposition` (stage `cert`, forward). Outcome: petition **denied** on 2026-12-07 after a single distribution, no CVSG, no noted dissent.

## Scores

- `correct` = 1: predicted `denied`, actual `denied`.
- `brier_score` = (0.012 − 0)² = 0.000144.
- `vote_accuracy` omitted (cert cell). Segment base rate, skill, basis and `claim_scores` are the harness's and are left unset; no `semantic_grades` (cert cell, no declared semantic set).

## Reasoning quality — 0.80

The strongest rationale of the three on fidelity to the record and on statistical discipline.

- **Anchor handling.** It reproduces the frozen risk-set anchor from the pack's own counts, explicitly distinguishes the risk-set rate from the terminal and whole-docket rates, and warns that the terminal relist/amicus/CVSG cuts describe selection and cannot be multiplied together or substituted for the anchor. It also declines to treat three denial-filtered corpus rows as evidence. That is the correct reading of those tables.
- **Record accuracy.** I checked its account against the staged appendix and it holds: the NMCCA recognised the hearsay error but conducted its own Rule 403 analysis resting on temporal remoteness (App. 103–104); the military judge noted the defense expert had access to the messages and had already discussed the decedent's mental-health history (App. 201–202); and the staged NMCCA text is cut mid-analysis at about App. 104. The candidate stated that limitation plainly rather than filling the gap.
- **Legal analysis.** The distinction between the categorical rule struck down in *Holmes* and an individualized remoteness/confusion balancing is the right reason the "conflict with this Court's precedent" framing is weak, and it gave the petition's best point (the asymmetry with the prosecution's not-suicidal evidence) a fair hearing.

What it under-weights: the waiver. It notes that no response was requested but never states the practical rule that the Court virtually never grants without first calling for a response, which is the most decisive signal on this docket and the main reason the true probability sat nearer the floor than 1.2%. The point estimate is described as judgmental with no visible path from 5.17% to 1.2%. Minor, and the direction and magnitude were both right.

## Predicted reasoning — 0.65

Central claims: denial, most likely without writing; no further distribution and no response call, with denial shortly after the December 4 conference; no CVSG. All borne out. The document commits to the same modal path the others do but frames each element probabilistically ("most likely", "modal path", "most likely in December 2026") and spends much of its length on alternative branches, so it commits to somewhat less than a flat forecast would. Right in direction and reasonably specific on the route, hence above the generic midpoint, but not at the level of a document that simply called the first-conference denial. Grant-conditional content is unresolved and earns neither credit nor penalty.

## Leakage

Forward cell, predicted 2026-11-14, resolved 2026-12-07. Legible document dates in the log (2026-06-03, 2006-05-01) predate resolution. The two web-search rows are unobserved and are graded on their queries, which concern *Holmes* and the military-review statute rather than this docket. The candidate's own disclosure that a broad file listing exposed path names but no file contents counts for the cell's integrity; the case was unresolved at the time in any event. No `data/qp-topics/` read. `influenced_prediction` = `not_applicable`.

## Big case

Own read 0.08: fact-bound evidentiary dispute in one court-martial, denied without comment.
