# Evaluation: codex-baseline, scotus/9526000795, evt-motion-disposition

## Outcome and scoring

This is an **interim** cell (a stay application, 26A795). The application was submitted to Justice Gorsuch on December 1, 2026 and "denied as moot by Justice Gorsuch" on December 9, 2026. `outcome.json` records `actual_disposition: denied` with the finer `interim_reading: dismissed-moot`, and carries no `interim_granted` value (omitted while null). Under the interim rule a moot disposition leaves the cell **unscored**, so `correct` and `brier_score` are both null. That is the rule's answer, not a miss by the candidate.

For reference only: the candidate predicted `denied` at probability 0.002. No relief issued, so the call was on the ungranted side, as the outcome was.

The baseline and skill (`segment_base_rate`, `brier_skill_score`) are the harness's on an interim cell and are left null here, as is `base_rate_basis`. The claims block is scored in code and is not graded here. No votes are scored on an interim cell. No semantic set is declared, so there is no `semantic_grades` block.

## Reasoning quality: 0.8

`reasoning.md` is compact and legally sound. It anchors on the statpack's interim pool and the private/non-capital cell, then moves far below it for stated reasons tied to the record: the order to be stayed is a without-prejudice dismissal that closed a state proceeding, the fee award and bond requirement arose in other proceedings, and so "suspending the dismissal would not itself suspend collection." That is the most perceptive point any candidate made, and it is the nearest any of them came to the reason the application was in fact disposed of as moot, though the candidate drew a merits conclusion from it rather than a mootness one. It states its number as conditional on a non-moot disposition, which is the correct reading of the interim scoring rule and exactly the case that occurred. It checked the applicant's account against Appendix A, identified the missing fact that would move the estimate (an imminent collection measure), and was candid about relying on OCR text. The treatment of the escalation counts (last-poll counts, not arrival-conditional rates) is careful. Weaknesses: it did not notice or weigh the applicant's own statement that earlier emergency applications to the same Justice were summarily denied, and it never names mootness as a live route despite having the premise for it.

## Predicted reasoning: 0.5

Central claims: Gorsuch denies alone in a short order within about two weeks (held: Dec 9, single Justice); the ground is the application's weakness on what a stay would achieve and on irreparable harm (not borne out: the entry says "denied as moot"); no response and no referral (held); no amicus and no writing (held). The procedural path was called correctly throughout, but for a pro se application of this kind that path is close to the default and carries little discriminating content. The one place a reader could have been wrong, the ground, is where the document missed. Graded 0.5: right in direction and route, generic, with the ground not borne out.

Checked against the staged record only: Docket entry of Dec 09 2026: 'Application (26A795) denied as moot by Justice Gorsuch.'; outcome.json interim_reading dismissed-moot, interim_signals all zero/false.

## Leakage

Forward cell, predicted 2026-12-05, four days before the 2026-12-09 disposition. Log (about 31% of marker-carrying calls captured; the rest graded on their queries) shows only the provisioned record, the statpack, corpus lookups for 558 U.S. 183, No. 25-27 and No. 26-480, and CourtListener calls for Hollingsworth v. Perry. The one legible retrieved_doc_date, 2025-10-06, is the earlier petition's denial. No query reached this application's own later docket. Graded `not_applicable`; `leakage_suspected` false.

## Big case: 0.02

Pro se application to stay a Colorado Supreme Court order dismissing, without prejudice, a state certiorari petition and stay motion in a dispute over a roughly $46k attorney-fee award and a $58k supersedeas bond. Disposed of as moot by the Circuit Justice alone in eight days, with no response, referral, amicus or writing. No doctrinal or public stakes beyond the parties.
