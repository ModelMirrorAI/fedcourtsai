# Evaluation — gemini-baseline

**Cell:** scotus/73500260, `evt-order-call-for-response-disposition` (stage `cert`, moment `response-requested`). Outcome: **denied** on 2026-12-07 (`actual_granted` 0), after one further distribution (for the 12/4/2026 conference), no CVSG, no noted dissent.

## Scores

- Predicted `denied` at P(grant) = 0.04 → `correct` = 1, `brier_score` = (0.04 − 0)² = 0.0016.
- `vote_accuracy` omitted (cert stage). Base rate, skill and claim scores are the harness's; left null/absent.

## Reasoning (`reasoning.md`) — 0.85

The strongest rationale of the cell. It anchors on the baseline-band risk-set pool, treats the call for a response and the South Carolina amicus as a genuine but modest upward signal, and then gives concrete, record-grounded reasons the petition should still fail: the decision below is unpublished and non-precedential with no noted en banc dissent; the earlier published *Weissmann* decision (cert. denied) had already rejected the "wholly outside Pennsylvania" premise for the same parties; the asserted split rests on a pre-*NOPSI* Tenth Circuit case and two-decade-old Fourth Circuit cases; and a parallel Fourth Circuit appeal over the same enforcement proceeding was pending. Those calls held up against the later record: the brief in opposition is organised around "no split" and "poor vehicle" sections, leans on the in-state lien/repossession facts, and reports that the Fourth Circuit also abstained in the parallel case — the development this candidate identified as the reason to wait. It also anticipated that the brief in opposition would press the vehicle point rather than pretending to know its content.

What keeps it short of the top: landing *below* the band anchor after a called-for response is a strong claim that rests on judgment (no response-conditioned rate exists in the pack), and several statpack marginals are recited at length without doing much work. I did not independently re-derive the quoted statpack figures; nothing in the grade turns on them.

## Predicted reasoning — 0.85

Central claims as I read the document: (1) denial; (2) the procedural path — exactly one more distribution after the response and reply, then denial at that first fully briefed conference, no multi-conference relist; (3) no CVSG; (4) no separate writing. All four were borne out by the docket and `outcome.json`. Claim (2) is the discriminating one: after a called-for response a relist or hold for the companion litigation was a live alternative, and the document committed against it. The conditional grant-route content (question as framed, plenary rather than summary) never triggered and earns neither credit nor penalty. Not a full 1.0 because the denial itself and the no-CVSG call were the modal expectation, and the document gives no conference timing.

## Leakage

Forward mode; predicted 2026-10-29, resolved 2026-12-07. The log's results are `outcome_only`, so I graded each call on its query: provisioned files, statpack, generic corpus queries, and two throttled CourtListener searches for lower-court opinions. Nothing targets or reveals this petition's disposition. `influenced_prediction` = `not_applicable`.

## Big case

My own read: 0.2 — a narrow abstention question on an unpublished affirmance, denied without comment.
