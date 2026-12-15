# Evaluation: codex-baseline, scotus/9026000110, evt-petition-disposition

**Outcome:** petition denied on 14 December 2026 (cert stage; `actual_granted` 0), after a second distribution on 24 November for the 11 December conference. No CVSG and no noted dissent.

**Prediction:** denied, P(grant) = 0.025.

| Field | Value |
| --- | --- |
| correct | 1 |
| brier_score | 0.000625 |
| reasoning_quality | 0.85 |
| predicted_reasoning_quality | 0.8 |
| leakage | forward, not applicable |

The label matches and the probability was close to zero, so the Brier score is near its floor. The segment base rate, its basis and the skill score are the harness's to stamp; I wrote none of them, and I did not score the claims block. No vote accuracy on a cert cell, and no semantic grades (none are declared at this stage).

## Reasoning quality (0.85)

The rationale leads with the right thing: the First Department's unchallenged alternative holding that the complaint fails to plead a taking under the total-loss rule and *Penn Central*, which neither question presented reaches, so a win on ripeness would not change the judgment. It then gives the petition's best case fairly (the *Pakdel* argument that hardship relief is already capped) and explains why the record is a poor one for it. The base-rate handling is careful: it starts from the frozen band anchor, treats the amicus-line figure as an upper reference that counts briefs through disposition, and discounts it because several briefs are joint filings with *Walls*. It reads the called-for response correctly as a reason to expect one more distribution and not as evidence of four votes, and it uses the 9 November denial of *Walls* (the cleaner, federal-court companion) as the decisive comparison. Every step is tied to a cited source in the staged record. The one thin spot is the 2.5% figure itself, which is asserted after the discussion and not built up from the anchors. The denial on 14 December after a single post-response distribution is what the analysis predicted.

## Predicted reasoning (0.8)

Short and committed. I treated four claims as central: denial, exactly one further distribution with decision at that conference, no CVSG, and no separate writing. All four held: the petition was distributed once more on 24 November for the 11 December conference and denied on 14 December with no noted writing. The timing claims are the discriminating content, since a second relist or a statement from a Justice was a live possibility for a rent-stabilization takings petition with five amici. The document does not date the conference, which keeps it a little below the most specific forecast possible, and denial itself was the expected outcome. The conditional content on a grant (Question 2, plenary route) was never tested and earns neither credit nor penalty.

## Leakage

Forward cell run 2026-11-19; event resolved 2026-12-14. 72 logged calls, 36% result capture. Shell reads of the provisioned record and statpack plus two CourtListener opinion searches bounded to 2024 (74 Pinehurst) and 2021 (Pakdel); the only legible document dates are 2024-02-20 and 2021-06-28. Uncaptured rows graded on their queries: none targets this docket past the run date. The 9 Nov 2026 denial of companion No. 26-107 predates the run and is legitimate forward signal. No sign of this petition's disposition in the log or prose.

Graded `not_applicable`, `leakage_suspected` false.

## Big case (0.3)

One small building, a short state intermediate appellate order, and threshold ripeness questions. The amicus support and the called-for response show interest in the legal issue, but the Court denied without comment.
