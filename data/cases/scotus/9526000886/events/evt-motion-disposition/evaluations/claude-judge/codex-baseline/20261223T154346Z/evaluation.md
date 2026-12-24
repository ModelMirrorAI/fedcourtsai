# Evaluation: codex-baseline, scotus/9526000886, evt-motion-disposition

## Cell and scoring

This is an **interim** cell (a stay application to the Circuit Justice, No. 26A886). The outcome records the finer interim reading (`interim_reading: denied`, `interim_granted: 0`): Justice Kagan denied the application alone on 2026-12-22, five days after submission, with no response requested, no referral and no amicus filing. `correct` is scored on the granted/ungranted side and `brier_score` against `interim_granted`. The segment baseline and the skill score are the harness's to stamp, so `segment_base_rate`, `brier_skill_score` and `base_rate_basis` are left null here; if the stamped rate comes back null, the cause is in the statpack's interim section rather than in this grading (the candidate's own sum of the ten prior application-Terms was well above the registered floor of 50 resolved, so a thin pool is not what I would expect). No votes are scored on an interim cell and no semantic set is declared, so `vote_accuracy` and `semantic_grades` are absent. The candidate's `context.band` is null, the ordinary interim shape.

- Predicted `denied` at P(granted) = 0.005; outcome denied. `correct` = 1, `brier_score` = 0.000025, the lowest of the three.

## Reasoning (`reasoning_quality` 0.85)

A disciplined rationale that leads with the right insight: the applicants "could win their proposed legal argument and still lose this case". It anchors on the correct pool and the private / non-capital cell (both match the committed statpack) and explains why neither margin fits as well. It reads the appendix closely: the district judge reserved the categorical question and gave independent reasons (the lapsed deadline to challenge the award in China, and the need for an evidentiary hearing with overseas witnesses), which I confirmed in the staged application. It checked the two closest analogues and distinguishes them accurately: *AIG Baker* involved an undisputed payment on a domestic award, *Thai-Lao Lignite* an award set aside at the seat.

It also gives the applicants' best point fair weight (money distributed abroad may be unrecoverable) and identifies the gap in it: the Ni declaration gives no fixed distribution date and the mandate does not itself direct a transfer. Deductions: the move from 7.0% to 0.5% is asserted as a single "6.5 points on the record" step without a decomposition, and 0.5% is an aggressive figure for an arrival-moment forecast, though the outcome and the analysis both support confidence. The Epic Games comparison is used appropriately narrowly.

## Predicted reasoning (`predicted_reasoning_quality` 0.80)

Central claims: denial by Justice Kagan in a short order with no administrative pause or opinion; no response request and no referral; no additional amicus; denial within days, most likely by Dec 21. The first three are borne out exactly. On timing, "within days" held (day five), while the "most likely by December 21" refinement missed by one day; I treat that as a minor detail on a claim that otherwise held. The document is brief and commits clearly. Its last paragraph explains the denial and does not forecast further events, and an unexplained one-line order leaves it untestable, so it earns nothing either way. As with the others, the main path was the modal one, which keeps the grade short of the top anchor.

## Leakage

Forward cell, predicted the day before the denial. Queries cover the provisioned record, the statpack, two corpus queries (pre-2026 denials; docket 23A78 from 2023) and CourtListener reads of 2009 and 2017 circuit opinions. The unobserved rows are wrapper echoes of calls whose queries are legible. Nothing reaches for this docket's disposition. `not_applicable`.

## Big case

My read is 0.05: a private judgment-debt dispute from an unpublished memorandum, disposed of by one Justice in five days with no response. This candidate's own score sits above the other two candidates' and above mine.
