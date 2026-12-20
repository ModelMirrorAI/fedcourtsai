# Evaluation — codex-baseline

**Cell:** cert stage, relist moment, forward. Outcome: petition granted on 2026-12-11 (plenary route), limited to a reworded question, consolidated with No. 26-199.

## Scores

- `correct` = 1: predicted `granted`, actual `granted`.
- `brier_score` = (0.94 − 1)² = 0.0036.
- Base rate and skill are the harness's to stamp; I left them null.

## Reasoning quality — 0.85

A compact rationale that reads the record closely. It anchors on the federal-band and amicus-line rates, then gives the substantive reason to go above both: an expressly acknowledged conflict on the same provisions after both circuits had reconsidered, which makes a second remand unlikely. It engages the merits positions with pinpoint cites to the petition and responses, notes that all three respondent groups accept review of enforcement, and identifies the vehicle choice (the finality dispute and the Oklahoma fallback) as the main discount. It also flags that the relist cut mixes petitioner types and includes rescheduling before applying it, and lands on 0.30 for a further distribution. What it lacks is an explicit accounting of the 6% non-grant mass and any mention of the 2024 stay or the mandate consequences of a denial.

## Predicted reasoning — 0.95

Every central claim is a flat commitment, and each one the record can test held: grant for argument, consolidation with No. 26-199, action on December 11 with no further relist, and the question taken in neutral wording. That last one is the most discriminating; the Court did restate the question without the government's contested parenthetical. The plenary route held too. The claim that the cross-petitions' questions stay outside the argument fits the order but the staged record does not show those petitions' dispositions, so I marked it unresolved. The if-denied line is conditional and earns nothing either way.

## Leakage

Forward cell, predicted four days before resolution. The log's inner commands are unobserved, so I graded those on their queries: provisioned files, the statpack, corpus queries on the earlier-round and Sixth Circuit dockets, and one date-bounded CourtListener search. Nothing reaches the resolution date and the reasoning treats the outcome as open. `not_applicable`.
