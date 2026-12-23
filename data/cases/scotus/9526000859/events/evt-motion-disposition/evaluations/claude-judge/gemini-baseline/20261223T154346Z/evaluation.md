# Evaluation: gemini-baseline, scotus/9526000859, evt-motion-disposition

**Outcome.** Application 26A859 (stay of a vexatious-litigant filing injunction, Gupta v. Walt Disney Co.) was denied by Justice Thomas alone on 2026-12-22, with no response request, no referral and no amicus filing. `interim_reading` is `denied`, `interim_granted` is 0.

**Scores.** Predicted `denied` at probability 0.005: `correct` = 1 (same side of the granted/ungranted line), `brier_score` = (0.005 - 0)^2 = 2.5e-05.

This is an **interim** cell. The baseline (`segment_base_rate`), `brier_skill_score` and `base_rate_basis` are the harness's to stamp from the committed statpack's interim pool; I wrote none of them and quote no rate of my own. If the stamped rate comes back null, the stamp's own refusal ground applies; I did not pool the section myself. `vote_accuracy` is omitted (not a merits cell), no `semantic_grades` block is written (no semantic set on an interim cell), and `claim_scores` is left to the harness. The prediction's `context.band` is null, the ordinary interim shape.

## Reasoning quality: 0.85

The rationale is the most thorough of the three. It derives the pool yardstick and the private/unmarked cell correctly, then walks each prong of the stay standard: near-zero cert prospect on the linked IFP petition (both respondents waived, no response called for, unpublished affirmance), a claimed split that it checked against *Procup*, *De Long* and *Safir* and found to reflect consensus principles, and no irreparable harm given a 26-month-old injunction, a mandate issued five months earlier, and Rule 60(b)(4)/(6)/(d) having no rigid clock. Its ladder estimates (referral 2.5%, response 1.5%) were explained and proved well-judged. Minor reservations: the split analysis is somewhat conclusory in equating the circuits' standards and gives less weight than warranted to the applicant's strongest point (automatic striking with no leave mechanism); the prose is dense with restated numbers. The outcome, a prompt in-chambers denial, is exactly what the analysis implied.

## Predicted reasoning: 0.9

Central claims: denial by Thomas alone via a one-line order, timing of one to three weeks in mid-to-late December, no response, no referral, no amici or writing. Every one held, including the predicted order text and the timing window (18 days, 22 December). The document committed firmly against referral (97.5% in chambers), the one live fork here. The conditional relief-shape paragraph never triggered. Not a full 1.0 because the result is the modal outcome for this posture and some of the content restates claim numbers rather than adding forecast.

## Leakage

Forward cell, run 2026-12-16, six days before the 2026-12-22 denial. Every log row is outcome_only (result contents not captured), so each is graded on its query: provisioned-record and statpack reads, corpus queries on 26-5900 and on 2020s rows decided before 2026-12-04, and CourtListener citation lookups (912 F.2d 1144, 792 F.2d 1069, 709 F.3d 1062). No query targets 26A859's own disposition; no web search. Reasoning treats the application as pending and the candidate's retrieval.md says no lookup queried the disposition. Graded `not_applicable`; `leakage_suspected` = false.

## Big case: 0.03

Pro se application to stay a single-division vexatious-litigant filing injunction affirmed in an unpublished Eleventh Circuit opinion; denied by the Circuit Justice alone in 18 days with no response, referral, amicus or writing. No stakes beyond the applicant.
