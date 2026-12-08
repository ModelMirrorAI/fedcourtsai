# Evaluation — codex-baseline, scotus/9026000441, evt-petition-disposition

**Outcome.** Cert-stage cell. The petition (*Rydberg v. United States*, No. 26-441) was denied on December 7, 2026, after a single distribution for the December 4 conference, with no CVSG and no noted dissent.

**Scores.** Predicted `denied` at P(grant) = 0.018; actual `denied` (`actual_granted` 0). `correct` = 1, `brier_score` = 0.018² = 0.000324. The segment base rate, skill score and claim scores are the harness's and are left unset. No vote accuracy on a cert cell; no semantic grades (none declared at this stage).

## Reasoning quality — 0.82

The most careful analysis of the three. It read the appendix and cited it by page (the panel's reliance on Anderson and Shah, the both-objects sufficiency holding at 3a, the government's position at 14a–18a, the absence of an en banc poll at 19a–20a). It separates things the other candidates blur: the reached-band anchor versus terminal-state cuts, a null amicus count versus an observed zero, a call for a response versus a CVSG, and a vehicle complication versus an independent ground that would defeat all relief. It declines to multiply overlapping marginal cuts and says its 1.8% is a judgmental adjustment. It is candid that the Anderson citation lookup returned nothing and that it therefore relied on the appendix. The substantive reasons for denial (no demonstrated conflict, a genuinely contested textual reading, unpublished decision, alternative route to affirmance, lenity dependent on first finding ambiguity) are the right ones.

Limits: the route from 5.15% to 1.8% is not decomposed, the 4% dissent-from-denial and 9% further-distribution figures were on the high side for this profile, and some of the population context (the whole modern docket rate) adds length without moving the number.

## Predicted reasoning — 0.8

Central claims: denial after the December 4 conference on the ensuing order list; no further distribution; no CVSG (with the correct distinction from a call for a response); no separate writing. All borne out. The content on which question would be taken and the plenary route is conditional on a grant and earns nothing either way. Specific and correct, but the modal course for this posture, so just above the 0.75 anchor.

## Leakage

Forward mode; the prediction ran on 2026-11-07 against a snapshot of that date, and the petition was not resolved until 2026-12-07. I scanned the captured log and the prose for this case's disposition surfacing as already decided and found none: the calls are provisioned-record reads, statpack reads, generic corpus queries, and precedent lookups. `influenced_prediction` = `not_applicable`, `leakage_suspected` = false.

## Big case — 0.1

A narrow statutory question about one federal benefits scheme, from an unpublished decision, with no split, no amici and a waived response; denied without comment. Low stakes beyond the parties and a niche set of DOL-OWCP fraud prosecutions.
