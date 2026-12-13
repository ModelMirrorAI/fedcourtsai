# Evaluation — gemini-baseline

**Cell:** cert stage, relist moment, forward. Outcome: petition granted on 2026-12-11 (plenary route), limited to a reworded question, consolidated with No. 26-199.

## Scores

- `correct` = 1: predicted `granted`, actual `granted`.
- `brier_score` = (0.92 − 1)² = 0.0064.
- Base rate and skill are the harness's to stamp; I left them null.

## Reasoning quality — 0.8

This is the most thorough rationale of the three. It takes the amicus-line rate as the starting point, explains why it does not double-count amicus presence, and then halves the non-grant residual on four record-based grounds: facial invalidation of a federal statute, the post-GVR Fifth/Sixth Circuit split, the 2024 stay plus the mandate stay that dissolves on denial, and unanimous respondent acquiescence. The non-grant mass is decomposed path by path (hold behind Oklahoma, cluster denial, dismissal), and the hold analysis correctly notes that most of that path still resolves as a grant on the binary axis. The mandate-dissolution point is a real insight the other rationales lack.

Two things hold it back. The 0.46 on a further relist rests on a statistic conditioned on the outcome from a population the document had just said was the wrong one, and it overstated the chance. And the allowances for a cluster-wide denial (4.5%) and a dismissal (1%) are generous given that every party asked for review. The decimal-level precision on small tail paths claims more than the evidence supports.

## Predicted reasoning — 0.7

Central claims: grant with consolidation; action on December 11; the question taken as the government framed it; one hour of consolidated argument; plenary route. The grant, consolidation, one-hour allotment and plenary route are borne out and were specific. The question-presented call failed: the document committed to the Court granting on the petition's framing rather than redrafting, and the order limits the grant to a restated question that drops the contested parenthetical. The relist call was right in direction but hedged to nearly even. The fate of the cross-petitions and Oklahoma is not in the staged record. One central claim failed in a document that was otherwise specific and right, so it sits a little under 0.75. Conditional merits and if-denied content earns neither credit nor penalty.

## Leakage

Forward cell, predicted four days before resolution. Every call in the log is `outcome_only`, so I graded on queries alone: provisioned files, corpus and CourtListener lookups on sibling and lower-court dockets, and web searches on the petitions. None could have returned a disposition that did not yet exist, and the reasoning treats the outcome as open. `not_applicable`.
