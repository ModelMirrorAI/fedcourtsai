# Evaluation — gemini-baseline

**Cell:** scotus/73277388, `evt-order-call-for-response-disposition` (stage `cert`, moment `response-requested`). Outcome: `dismissed` (Rule 46 stipulated dismissal, 2026-12-10), `actual_granted` 0.

## Scores
- `correct` = 0: predicted `denied`, actual `dismissed`. Exact label match is the rule; neither cert exception applies.
- `brier_score` = (0.08 − 0)² = 0.0064.
- `vote_accuracy` omitted (cert stage). Segment base rate, skill and basis are the harness's; left null.
- No `semantic_grades` (cert cell, no declared semantic set).

## Reasoning quality — 0.72
The rationale anchors on the frozen band's pooled risk-set figure, then makes itemised, modest adjustments: up for the call for a response, counsel, the trade-association amicus and the Court's FAA docket; down for the unpublished two-paragraph per curiam resting on *Johnson* and *Noohi*, the untimely en banc petition, and the contract-specific choice-of-law and change-of-terms issues visible in the district court opinion. It ends lowest of the cell at 8%, the best-calibrated number against a no-grant outcome. Most notably, it is the only rationale that names the path the case actually took: a "non-trivial probability of a bilateral settlement and Rule 46 dismissal prior to or after briefing". It did not carry that insight into the disposition label (it gave no probability for it and called `denied`), and the additive "+4%/+3%" adjustments are judgement dressed as arithmetic. The companion-docket lookup was disclosed and declared unused. Sound, specific analysis; marked down for not weighting the settlement risk it identified.

## Predicted reasoning — 0.5
Central claims: (1) denial after the brief in opposition — not borne out on route or label (no BIO was ever filed; Rule 46 dismissal), though the no-grant direction held; (2) redistribution at least once more *unless the parties stipulate to dismiss under Rule 46 before redistribution* — the stated exception is exactly what happened, so the claim as committed held, though its 0.88 headline expectation did not; (3) no CVSG — borne out, but low-discrimination; (4) no separate writing on a denial — unresolved, the condition never occurred. The conditional merits-ground and summary-route content earns neither credit nor penalty. A specific forecast split between borne out and not: the central disposition route failed, but the document distinctively named the realized alternative. That sits at the 0.5 anchor.

## Leakage
Forward cell; the docket confirms the case was open at prediction time (extensions through November 2026; stipulation 2026-12-02). No own-case outcome material in the log or prose. The disclosed lookup of companion No. 25-34's dismissal (2026-05-07) is a companion ruling predating this event's resolution — legitimate forward signal. Log results are `outcome_only`, so this rests on queries and prose. `influenced_prediction` = `not_applicable`.

## Big case — 0.25
Sectoral FAA-preemption question on an unpublished affirmance; ended by private stipulation.
