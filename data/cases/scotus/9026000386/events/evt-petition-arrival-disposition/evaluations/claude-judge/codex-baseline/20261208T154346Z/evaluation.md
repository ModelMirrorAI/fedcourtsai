# codex-baseline — evaluation

**Cell:** cert stage, arrival moment, forward mode. Outcome: **denied** (Dec 7, 2026), one distribution, no CVSG, no noted dissent.

## Scores
- `correct` = 1 (predicted `denied`, actual `denied`).
- `brier_score` = (0.004 − 0)² = 0.000016.
- Base rate, skill and claim scores are the harness's; not written here.

## Reasoning quality — 0.8
A careful, well-bounded rationale. It reads the whole petition, states what the record does not contain (the lower-court opinions) and declines to assume a procedural bar it cannot see. The anchor is identified correctly as the private paid arrival floor, pooled over strictly prior Terms from the statpack's own fields, and is explicitly distinguished from the terminal rate and from the broader descriptive cuts. I did not rebuild the statpack it read, so I neither confirm nor dispute the pooled figure; its method is the right one. The downward adjustments are record-based and specific: no opposing appellate holdings; a real fit problem between the higher-education provision the petition quotes and the petitioner's public-school employment; a sex-discrimination theory resting on one unverified comparator; no intervening decision for a GVR. It expressly refuses to discount for self-representation as such, which is principled, though in practice that status is informative and the candidate that used it was not wrong to. Held back from the top by not investigating the lower-court posture (it had tools to do so and made no case-specific lookup), and by a good deal of procedural narration around a simple call.

## Predicted reasoning — 0.7
Central claims: denial without writing; exactly one distribution followed by denial with no further conference; a November–January decision window; no CVSG. All were borne out — the petition was distributed once on Nov 4 for the Dec 4 conference and denied Dec 7. The single-distribution path and the timing window are commitments a reader could have got wrong (a called-for response would have pushed the case past the window), so this is more than generic, but it stops short of calling the response route, and most of the rest is the default path. The conditional content on a reformulated question and on the summary route never came into play. Between the 0.5 and 0.75 anchors, nearer the latter.

## Leakage
Forward cell, predicted 2026-09-27, resolved 2026-12-07. The log shows only the provisioned record, the statpack and general-law web lookups (unobserved rows graded on their queries: Rule 10 and the federal unemployment statute's text). Nothing case-specific was searched; nothing reflects the disposition. `not_applicable`.
