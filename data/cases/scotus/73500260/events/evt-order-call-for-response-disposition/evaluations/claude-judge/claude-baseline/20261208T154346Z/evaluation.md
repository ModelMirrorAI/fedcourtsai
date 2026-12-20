# Evaluation — claude-baseline

**Cell:** scotus/73500260, `evt-order-call-for-response-disposition` (stage `cert`, moment `response-requested`). Outcome: **denied** on 2026-12-07 (`actual_granted` 0), after one further distribution (for the 12/4/2026 conference), no CVSG, no noted dissent.

## Scores

- Predicted `denied` at P(grant) = 0.12 → `correct` = 1, `brier_score` = (0.12 − 0)² = 0.0144.
- `vote_accuracy` omitted (cert stage). Base rate, skill and claim scores are the harness's; left null/absent.

## Reasoning (`reasoning.md`) — 0.6

A coherent, honest rationale with the right direction and a defensible structure: band anchor, an explicit uplift for the called-for response (candidly labelled judgment rather than a committed rate), the amicus and counsel signals, and sensible discounts — the split is a level-of-generality dispute a respondent can recast as consistent application of *NOPSI*, and Younger grants are rare. The brief in opposition did argue exactly that there is no split.

The weaknesses are omissions the petition's own appendix made available. The rationale never mentions that the decision below is unpublished and non-precedential, nor the prior published *Weissmann* ruling against the same parties (cert. denied), nor the parallel Fourth Circuit litigation — the three vehicle facts that most undercut the petition and that the opposition later relied on. The "companion CA5 petition" is counted as an upward factor (two vehicles) without weighing that a second, also-abstaining circuit weakens rather than strengthens the conflict. Without those, a ~2.3x uplift over the anchor was not offset as much as the record warranted, and 0.12 was on the high side for what proved a first-conference denial. The uncertainty section is well judged and it correctly declined to guess the opposition's content. I did not independently re-derive the quoted statpack figures; nothing in the grade turns on them.

## Predicted reasoning — 0.8

Central claims: (1) denial; (2) redistribution for a late-November or December 2026 conference; (3) decision at that first post-response conference or after at most one relist; (4) no CVSG; (5) no dissent from denial. All were borne out: the petition was distributed on Nov 17 for the 12/4 conference and denied Dec 7 with no writing. The conference-window call is specific and correct (it drew on the disclosed, legitimately available extended response deadline). Claim (3) holds but is hedged across two paths rather than committing to a first-conference denial, and the headline denial was carried at only 0.88, so the document sits a little below the most committed forecast in the cell. The conditional grant-route content never triggered and earns neither credit nor penalty.

## Leakage

Forward mode; predicted 2026-10-29, resolved 2026-12-07. The log is fully captured. The candidate read and disclosed the committed case summary dated 2026-10-25 — later than its 2026-07-30 baseline but well before resolution, and showing only that the response deadline had been extended. That is ordinary forward signal, and the disclosure is a point for the cell. No outcome material. `influenced_prediction` = `not_applicable`.

## Big case

My own read: 0.2 — a narrow abstention question on an unpublished affirmance, denied without comment.
