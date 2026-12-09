# Evaluation — gemini-baseline, scotus/9026000441, evt-petition-disposition

**Outcome.** Cert-stage cell. The petition (*Rydberg v. United States*, No. 26-441) was denied on December 7, 2026, after a single distribution for the December 4 conference, with no CVSG and no noted dissent.

**Scores.** Predicted `denied` at P(grant) = 0.008; actual `denied` (`actual_granted` 0). `correct` = 1, `brier_score` = 0.008² = 6.4e-05. The segment base rate, skill score and claim scores are the harness's and are left unset. No vote accuracy on a cert cell; no semantic grades (none declared at this stage).

## Reasoning quality — 0.76

The most detailed of the three, and the most confident (0.008), which the outcome rewarded. Its strengths: it read the appendix opinion itself, laid out the statpack cuts with their denominators, and gave a clear chain from the anchor to its number (about 3.5% chance of a call for a response, times roughly 20–25% conditional grant). The vehicle analysis (unpublished per curiam, dual-object conspiracy with a conceded BCBS object, record-intensive harmless-error dispute) is accurate to the petition.

Weaknesses. It asserts that "no federal court of appeals or district court has ever agreed with petitioner's reading" and that other circuits "uniformly" treat such programs as covered, citing First and Second Circuit cases, yet its own retrieval note says the CourtListener follow-up calls were rate-limited, so that sweep was not actually verified in the run; the claim is stated more strongly than the retrieval supports. It also reaches its own merits conclusion that FECA "comfortably qualifies", which is advocacy more than forecasting, although it is offered as a reason for denial and is plausible. The statpack digest it quotes does not match the one frozen in its own context block (a transcription slip; the rate itself is quoted correctly). The closing line "No material information was missing" sits awkwardly beside the throttled lookups.

## Predicted reasoning — 0.8

Central claims: denial on the order list right after the December 4 conference with no call for a response; no relist; no CVSG; no separate writing. All borne out. The fifth listed claim (QP I taken, affirmance on plain text) is conditional on a grant and is unresolved; it earns neither credit nor penalty. As with the other candidates, the document is specific and correct but called the modal course, so it sits just above the 0.75 anchor and not at the top.

## Leakage

Forward mode; the prediction ran on 2026-11-07 against a snapshot of that date, and the petition was not resolved until 2026-12-07. I scanned the captured log and the prose for this case's disposition surfacing as already decided and found none: the calls are provisioned-record reads, statpack reads, generic corpus queries, and precedent lookups. `influenced_prediction` = `not_applicable`, `leakage_suspected` = false.

## Big case — 0.1

A narrow statutory question about one federal benefits scheme, from an unpublished decision, with no split, no amici and a waived response; denied without comment. Low stakes beyond the parties and a niche set of DOL-OWCP fraud prosecutions.
