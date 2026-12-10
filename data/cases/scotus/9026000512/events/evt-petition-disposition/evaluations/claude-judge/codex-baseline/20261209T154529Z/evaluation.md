# Evaluation: codex-baseline, scotus/9026000512, evt-petition-disposition

**Cell.** Cert stage, distribution moment, forward mode. *Muhammad Saeed v. Arizona*, No. 26-512. Outcome: petition denied on 2026-12-07 after a single distribution for the December 4 conference; no CVSG, no noted dissent.

**Scores.** Predicted `denied` at P(grant) = 0.01; actual `denied` (`actual_granted` 0). `correct` = 1; `brier_score` = 0.01^2 = 0.0001. The segment base rate, its basis and the skill score are the harness's to stamp and are left null here, as are the claim scores. No vote accuracy and no semantic grades apply on a cert cell.

## Reasoning quality: 0.86

The strongest rationale of the three. It starts from the frozen reached-band anchor, explicitly distinguishes it from terminal cuts (and declines to multiply overlapping terminal cuts as independent likelihoods), and discounts its own corpus lookup as selected-on-outcome. The case-specific analysis is careful where care was needed: it identifies the mismatch between a section 2241 habeas question and a section 1257 direct-review vehicle, treats finality as a substantial obstacle rather than a categorical bar (correctly reading *Abney* as a section 1291 case whose discussion still leaves room for pretrial double-jeopardy review), notes that the fugitive-based November order was vacated and is not the operative holding, and reads the trial court's estoppel ruling as fact-intensive without adjudicating it. It discloses the truncated petition and the absence of a brief in opposition. The only reservations are modest: 1% is a slightly less sharp number than the record supported given a waived response with no call for one (a point this rationale gives less weight than it deserves), and the 6% further-distribution figure is on the generous side.

## Predicted reasoning: 0.72

Central claims: denial without explanation around the order list after the December 4 conference; no further distribution; no CVSG; no separate writing. All four were borne out by the docket (denied December 7, one distribution, no CVSG, no noted dissent). The conditional grant-route content never came into play and earns nothing either way. The document commits to specifics on timing and trajectory, but softens them ("a short delay into a later December order list is more likely than prolonged consideration") and what it called is the overwhelmingly expected path for a waived, unresponded baseline petition, so a competent reader would rarely have called it otherwise. Graded just under the 0.75 anchor.

## Leakage

Forward cell (log mode forward, context.cutoff null, run 2026-11-10; event resolved 2026-12-07). Scanned the log and prose for this petition's own disposition surfacing as decided: none. Only dated retrieval is 2026-11-09 (corpus priors denied that day) and Abney (1977) via CourtListener; two web-search rows are unobserved but their queries target the text of 28 U.S.C. 1257, not this case. The prose states it did not retrieve the live docket or disposition. Graded `not_applicable`; `leakage_suspected` false.

## Big case: 0.05

Single-defendant Arizona state prosecution; counselled paid petition asking for a novel post-verdict, pre-sentence double-jeopardy remedy, framed as a 28 U.S.C. 2241 question on direct review under 1257. Respondent waived, no amicus, no response requested, one distribution, denied without noted dissent. Negligible stakes beyond the parties.
