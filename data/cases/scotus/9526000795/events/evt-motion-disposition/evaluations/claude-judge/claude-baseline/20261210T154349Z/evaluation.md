# Evaluation: claude-baseline, scotus/9526000795, evt-motion-disposition

## Outcome and scoring

This is an **interim** cell (a stay application, 26A795). The application was submitted to Justice Gorsuch on December 1, 2026 and "denied as moot by Justice Gorsuch" on December 9, 2026. `outcome.json` records `actual_disposition: denied` with the finer `interim_reading: dismissed-moot`, and carries no `interim_granted` value (omitted while null). Under the interim rule a moot disposition leaves the cell **unscored**, so `correct` and `brier_score` are both null. That is the rule's answer, not a miss by the candidate.

For reference only: the candidate predicted `denied` at probability 0.01. No relief issued, so the call was on the ungranted side, as the outcome was.

The baseline and skill (`segment_base_rate`, `brier_skill_score`) are the harness's on an interim cell and are left null here, as is `base_rate_basis`. The claims block is scored in code and is not graded here. No votes are scored on an interim cell. No semantic set is declared, so there is no `semantic_grades` block.

## Reasoning quality: 0.65

`reasoning.md` reaches a sensible number by a sound route: the statpack interim pool, the private/unmarked cell, then a large case-specific discount because that cell mixes counselled applications with pro se filings like this one. It correctly observes that staying a discretionary, without-prejudice dismissal "would accomplish little", that no coherent federal question is tied to a reviewable judgment, and that the application was misaddressed to Justice Thomas as Circuit Justice "for the Eleventh Circuit". Its explanation of the referral number (a first denial is not a referral; referral follows a Rule 22.4 renewal) shows real knowledge of chambers practice. The limits are disclosed and real: it read only the cover, party list and table of contents of a 50-page application that was not truncated, so it missed facts in the body that bear on the analysis (the applicant's own account of prior summary denials by the same Justice, the bond and fee figures, the separate state petition filed November 30). It did not check the related Supreme Court dockets. Its description of the enforcement at stake ("special-master proceedings and related orders") is looser than the record, which centres on a fee award and supersedeas bond. It does not consider a moot or other non-merits disposition. Sound but thin.

## Predicted reasoning: 0.5

Central claims: a one-line denial by Gorsuch alone with no opinion by mid-December (held: Dec 9); no response (held); no first-instance referral (held; the renewal contingency is outside the record and was given low odds); no amicus, no conversion, no writing (held); the ground is no reasonable probability of certiorari (not borne out: the entry says "denied as moot"). The document is crisp and commits to each rung of the ladder, but those calls are the default path for an application like this. The ground, the one contested call, missed. Graded 0.5.

Checked against the staged record only: Docket entry of Dec 09 2026: 'Application (26A795) denied as moot by Justice Gorsuch.'; outcome.json interim_reading dismissed-moot, interim_signals all zero/false.

## Leakage

Forward cell, predicted 2026-12-05, before the 2026-12-09 disposition. Log fully captured: provisioned record, statpack, and one corpus query for recently denied SCOTUS rows (retrieved_doc_date 2026-12-03, unrelated matters, predating this event's resolution). No CourtListener or web calls. Nothing about this application's own disposition surfaced. Graded `not_applicable`; `leakage_suspected` false.

## Big case: 0.02

Pro se application to stay a Colorado Supreme Court order dismissing, without prejudice, a state certiorari petition and stay motion in a dispute over a roughly $46k attorney-fee award and a $58k supersedeas bond. Disposed of as moot by the Circuit Justice alone in eight days, with no response, referral, amicus or writing. No doctrinal or public stakes beyond the parties.
