# Evaluation: codex-baseline, scotus/9526000859, evt-motion-disposition

**Outcome.** Application 26A859 (stay of a vexatious-litigant filing injunction, Gupta v. Walt Disney Co.) was denied by Justice Thomas alone on 2026-12-22, with no response request, no referral and no amicus filing. `interim_reading` is `denied`, `interim_granted` is 0.

**Scores.** Predicted `denied` at probability 0.003: `correct` = 1 (same side of the granted/ungranted line), `brier_score` = (0.003 - 0)^2 = 9e-06.

This is an **interim** cell. The baseline (`segment_base_rate`), `brier_skill_score` and `base_rate_basis` are the harness's to stamp from the committed statpack's interim pool; I wrote none of them and quote no rate of my own. If the stamped rate comes back null, the stamp's own refusal ground applies; I did not pool the section myself. `vote_accuracy` is omitted (not a merits cell), no `semantic_grades` block is written (no semantic set on an interim cell), and `claim_scores` is left to the harness. The prediction's `context.band` is null, the ordinary interim shape.

## Reasoning quality: 0.85

The rationale anchors on the interim pool and the private/unmarked applicant cell, then explains the drop to 0.3% through the stay standard: no fixed deadline or demonstrated refusal of the proposed Rule 60 motion (weak irreparable harm), a claimed split that turns on how this particular order operates, and a factbound record dispute. It reads the injunction's operative paragraphs closely and concedes the applicant's best point (no leave mechanism for related suits, cf. *Safir*), which makes the analysis more discriminating than a bare 'pro se applications lose'. Cited authorities were checked. The weak spot is the 32% referral estimate, resting on the applicant's express request and the linked petition's conference date; Thomas denied alone. That mis-weighting is secondary to the disposition analysis, which was sound and well calibrated.

## Predicted reasoning: 0.85

Central claims: single-Justice denial by Thomas via short order in December, no response request, no amici, no writing. All four held (denied by Justice Thomas 2026-12-22; no escalation signals). The document committed to the individual-denial route over referral, a call that could have gone the other way, and to the month. The stated ground cannot be checked against a reasonless order, and the conditional referral branch never triggered (no credit, no penalty). Short and committed; docked slightly because the ground is unverifiable and the timing is given only to the month.

## Leakage

Forward cell, run 2026-12-16, six days before the 2026-12-22 denial. Captured log shows provisioned-record reads, statpack reads, corpus queries on the linked petition 26-5900 and the applicant's earlier applications (18A1230, 21A190, 21A312), and CourtListener lookups of cited circuit precedent and the lower-court dockets; dated results are 1986-2022. Several MCP rows are unobserved and graded on their queries, none of which targets this application's disposition. Reasoning treats the application as pending. Graded `not_applicable`; `leakage_suspected` = false.

## Big case: 0.03

Pro se application to stay a single-division vexatious-litigant filing injunction affirmed in an unpublished Eleventh Circuit opinion; denied by the Circuit Justice alone in 18 days with no response, referral, amicus or writing. No stakes beyond the applicant.
