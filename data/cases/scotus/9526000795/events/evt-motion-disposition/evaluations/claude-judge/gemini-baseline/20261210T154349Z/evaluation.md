# Evaluation: gemini-baseline, scotus/9526000795, evt-motion-disposition

## Outcome and scoring

This is an **interim** cell (a stay application, 26A795). The application was submitted to Justice Gorsuch on December 1, 2026 and "denied as moot by Justice Gorsuch" on December 9, 2026. `outcome.json` records `actual_disposition: denied` with the finer `interim_reading: dismissed-moot`, and carries no `interim_granted` value (omitted while null). Under the interim rule a moot disposition leaves the cell **unscored**, so `correct` and `brier_score` are both null. That is the rule's answer, not a miss by the candidate.

For reference only: the candidate predicted `denied` at probability 0.003. No relief issued, so the call was on the ungranted side, as the outcome was.

The baseline and skill (`segment_base_rate`, `brier_skill_score`) are the harness's on an interim cell and are left null here, as is `base_rate_basis`. The claims block is scored in code and is not graded here. No votes are scored on an interim cell. No semantic set is declared, so there is no `semantic_grades` block.

## Reasoning quality: 0.8

`reasoning.md` is the most thoroughly grounded of the three. It reproduces the interim pool Term by Term, picks the private/unmarked cell and explains why the neighbouring margins are the wrong comparison, then discounts on record facts it actually verified: it read the whole application, matched the November 25 order against Appendix A, and confirmed in the corpus that three earlier petitions by the same litigant in the same dispute were denied and that a companion petition was set for the December 4 conference. It caught the applicant's own statement that Justice Gorsuch summarily denied her earlier emergency applications in 2024, 2025 and 2026, which I confirmed in the staged application text and which is the strongest single predictor of how this one would be handled. The legal analysis (finality under section 1257, the weakness of a recusal theory built on naming the judges as defendants, a bond on a money award as non-irreparable) is sound. It is also the only candidate to say expressly that an "intervening state-court development" could produce a non-merits disposition and that a moot outcome would fall outside the scored side, which is what happened. Marks against: the document is heavily padded with restated field names and numbers, "fails under the rule of necessity and settled precedent" is asserted without a cited authority, and the two comparator applications are anecdotes rather than a rate. It gave the moot route no probability of its own.

## Predicted reasoning: 0.55

Central claims: Gorsuch keeps the application despite the recusal demand (held); a one-line denial within two to ten days with no writing (held: day eight, the tightest timing window of the three); no response and no referral (held); amicus count stays at zero (held); the ground is no fair prospect of certiorari or reversal (not borne out: the entry says "denied as moot"). The conditional paragraph on what a grant would rest on earns neither credit nor penalty, since no grant occurred. The document is somewhat more specific than a bare default call, in its timing window and in addressing the recusal demand, but the path it calls is still the expected one and the ground missed. Note that the moot possibility appears in this candidate's `reasoning.md`, not in the forecast document, so it earns nothing here. Graded 0.55.

Checked against the staged record only: Docket entry of Dec 09 2026: 'Application (26A795) denied as moot by Justice Gorsuch.'; outcome.json interim_reading dismissed-moot, interim_signals all zero/false.

## Leakage

Forward cell, predicted 2026-12-05, before the 2026-12-09 disposition. The log's calls are outcome_only (no result content captured), so graded on queries: provisioned record, statpack, corpus queries by docket number for the applicant's related petitions (26-480, 25-27, 23-1292, 22-1106) and for recent 2020s granted/denied rows. None targets 26A795's own later docket; retrieval.md says no such lookup was attempted. The companion petition's Dec 4 conference distribution is legitimate forward signal. Graded `not_applicable`; `leakage_suspected` false.

## Big case: 0.02

Pro se application to stay a Colorado Supreme Court order dismissing, without prejudice, a state certiorari petition and stay motion in a dispute over a roughly $46k attorney-fee award and a $58k supersedeas bond. Disposed of as moot by the Circuit Justice alone in eight days, with no response, referral, amicus or writing. No doctrinal or public stakes beyond the parties.
