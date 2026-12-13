# Evaluation — codex-baseline

**Cell:** cert stage, forward. Outcome: `dismissed` (Rule 46, on the parties' joint stipulation), `actual_granted` 0, resolved 2026-12-10.

## Scores

- `correct` = 0: predicted `denied`; the outcome label is `dismissed`, and the match is exact on the label.
- `brier_score` = (0.22 − 0)² = 0.0484.
- Base rate, skill and claim scores are the harness's; I leave them unset.

## Reasoning quality — 0.6

This is a careful, well-disciplined rationale. It states its information set and its limits (no opposition, no appendix), derives a strictly-prior-Term anchor transparently, and treats the petition's split count as advocacy and not as fact. Its list of downward considerations is sound and specific: unpublished follower decision, the Johnson petition as the likelier lead vehicle, the unilateral change-of-terms clause supporting a general illusory-promise defence. It also says in terms that some non-grant probability belongs to dismissal or withdrawal.

Two things hold it back. First, the upward move from about 5% to 22% is large for a called-for response plus one amicus on an unpublished decision, and the document concedes it is judgmental. Second, it declines to draw any inference from the most informative docket fact — a year of extensions, the last with petitioner's consent — writing "I do not infer their reason", and it chose not to check the companion petition it had itself identified as mattering. That caution is defensible as method but it left the settlement path, which is what happened, as an unquantified aside, and it led to an 88% forecast of another distribution. The 60% conditional summary-route figure rests on a hold theory the document admits it did not verify.

## Predicted reasoning — 0.3

Central claims: (1) denial as the primary forecast — the label failed (dismissed), though the no-grant direction held; (2) 88% on another distribution after a response — failed, with no response and no second distribution; (3) no CVSG — borne out, generic; (4) disposition in late 2026 or early 2027 — borne out on timing, but by a route the document did not forecast; (5) conditional summary route — unresolved. The document is specific and right in direction on the grant question, but its confident procedural path (response, redistribution, then denial) did not occur, and the dismissal path appears only as a passing complement. A central procedural claim failed with the rest mixed, which puts it a little above the 0.25 anchor.

## Leakage

Forward cell, case open at prediction time. Retrieval was confined to provisioned inputs, the statpack and a 2017 precedent. Nothing touched this docket's later history. `not_applicable`.

## Big case — 0.3

A commercially relevant but narrow private FAA question on an unpublished decision, ended by stipulation with no ruling.
