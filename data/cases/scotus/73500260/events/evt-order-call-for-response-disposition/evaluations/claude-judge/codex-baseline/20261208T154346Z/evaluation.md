# Evaluation — codex-baseline

**Cell:** scotus/73500260, `evt-order-call-for-response-disposition` (stage `cert`, moment `response-requested`). Outcome: **denied** on 2026-12-07 (`actual_granted` 0), after one further distribution (for the 12/4/2026 conference), no CVSG, no noted dissent.

## Scores

- Predicted `denied` at P(grant) = 0.18 → `correct` = 1, `brier_score` = (0.18 − 0)² = 0.0324.
- `vote_accuracy` omitted (cert stage). Base rate, skill and claim scores are the harness's; left null/absent.

## Reasoning (`reasoning.md`) — 0.6

Methodologically careful: it distinguishes risk-set from terminal rates, refuses to multiply overlapping marginal cuts, says plainly that no response-conditioned rate exists and that the move to 18% is judgment, and is scrupulous about what it did and did not retrieve. It also identifies most of the right offsets from the appendix — the decision below is expressly non-precedential, its reasoning is more fact-bound than the question presented (earlier TitleMax litigation, 5,000+ Pennsylvania borrowers, state-forum review), the split draws on older precedents and a distinctive Indian-law case, and the administrative posture is shifting.

The problem is the weighing. Having catalogued "substantial offsets" of exactly the kind that sink called-for-response petitions, the rationale still lands at roughly 3.4x the anchor — the highest number in the cell — without explaining why the response request outweighs an unpublished, fact-bound affirmance that follows prior circuit precedent against the same parties. The 0.30 conditional summary route built on a hypothetical companion-driven GVR is speculative. The conclusion does not follow from the analysis as tightly as the analysis itself deserves, and the outcome (first-conference denial, no writing) sits with the offsets rather than the uplift. I did not independently re-derive the quoted statpack figures; nothing in the grade turns on them.

## Predicted reasoning — 0.7

Central claims: (1) denial after the response; (2) one further distribution then denial without an extended series of relists; (3) resolution in autumn 2026; (4) no CVSG; (5) no separate writing. All were borne out on the docket and `outcome.json`. The document is right throughout but commits less than it could: "without an extended series" leaves room for a relist or two, the timing window is a season rather than a conference (and Dec 7 is at its late edge), and it frames denial as "most likely" against a stated 0.18 grant probability. The conditional content (reformulated question, 0.30 summary route via a companion hold) never triggered and earns neither credit nor penalty. Mostly specific, fully borne out, moderately hedged.

## Leakage

Forward mode; predicted 2026-10-29, resolved 2026-12-07. The three web-search rows are `unobserved`, so I graded them on their queries: all seek *Sprint Communications v. Jacobs* (2013), general precedent, not this petition. The one dated retrieval (2025-03-24) is a generic corpus row. Nothing targets this case's disposition. `influenced_prediction` = `not_applicable`.

## Big case

My own read: 0.2 — a narrow abstention question on an unpublished affirmance, denied without comment.
