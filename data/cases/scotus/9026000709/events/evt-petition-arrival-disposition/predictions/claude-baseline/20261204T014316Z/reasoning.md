# Reasoning — Gann v. Oklahoma ex rel. Oklahoma Corporation Commission (No. 26-709)

**P(grant) = 0.012.** Arrival-moment cert cell, forward mode, band `baseline`, zero distributions, no CVSG, no amicus briefs.

## What I read
- Snapshot `2026-12-04.json`: paid petition docketed Dec. 3, 2026, from the Supreme Court of Oklahoma (judgment Apr. 21, 2026; rehearing denied June 29, 2026); response due Jan. 4, 2027; one extension from Justice Gorsuch. No other proceedings.
- `questions-presented.txt` and `petition.txt` (truncated at the cap; I read the front matter, the argument headings and skimmed the Oklahoma opinion in the appendix). No brief in opposition exists yet; that is the moment's definition, not a gap.

## Anchor
- `context.json` freezes `cert_anchor.rate` = 0.052 (baseline band, reached, prior ten Terms) and `cert_amicus_line.rate` = 0.027 (no amicus briefs). The petitioner is a private individual, so the `baseline` class floor is the right one.
- The committed statpack's band table is headed sal-v9 while my context says sal-v10; I relied on the frozen `cert_anchor` rather than re-pooling the table (the sal-v9 baseline `reached` rows, 4.2%–6.0% for 2017–2025, agree with it). Flagged as info.

## Why well below the anchor
1. **No split, error-correction ask.** The petition's only cert reason is that the Oklahoma decision conflicts with this Court's due-process precedents (Mullane, Logan, Hansberry, Memphis Light). It alleges no conflict among lower courts and expressly asks for summary reversal. That is the weakest category of petition.
2. **Adequate-and-independent-state-ground problem.** The Oklahoma Supreme Court refused to reach the claims on a state issue-exhaustion / preservation rule. The petition frames the application of that rule as itself the due-process violation, but the Court would have to get past a state procedural holding, and it is unclear from what I read how squarely the federal claim was pressed before the rehearing stage.
3. **State-law heavy and fact-bound.** QP1 asks whether Oklahoma law creates a protected interest — an Oklahoma-specific question. The notice timing facts are particular to one rate case.
4. **State-court originating bucket.** State-court petitions from private parties grant at well below the paid average.
5. Small upside: competent counsel, a sympathetic "notice after the intervention deadline" story, and Logan v. Zimmerman Brush is a real analogue; a summary reversal is not impossible. That keeps me above ~0.5%.

## Other claims
- `relist-increment` 0.97: from zero distributions, any distribution for conference counts; nearly certain unless the petition is withdrawn or dismissed first.
- `cvsg-increment` 0.003: no federal interest.
- `summary-disposition-route` 0.45 (conditional on grant): if the Court acts at all, a summary reversal/vacatur on the notice point or a GVR is about as likely as plenary review, since the case is not a natural argued case.
- `dissent-from-denial` 0.01; `order-writers` kept consistent with it.
- `big_case_score` 0.12: regional ratepayer stakes, little national doctrinal weight.

## Uncertainty / discounts
- I did not read the full 193-page filing; the text is truncated and my view of preservation below is partial.
- The respondents' position is unknown; a waiver is likely.
- Corpus query for 2020s summary reversals returned no rows (only the transfer line), so priors came from the statpack and the frozen context only. No CourtListener or web retrieval was made.
