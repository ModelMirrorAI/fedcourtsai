# Evaluation — codex-baseline

**Cell:** scotus/73500261, `evt-petition-disposition`, stage `cert` (moment `distribution`). Outcome: **denied** on 2026-12-14 (`actual_granted` 0), standard route, no noted dissent, three distributions, no CVSG.

## Scores

- `correct` = 1: predicted `denied`, outcome `denied`.
- `brier_score` = (0.22 − 0)² = 0.0484.
- `vote_accuracy` omitted (cert cell). The segment base rate, its basis and the skill score are the harness's to stamp; I wrote none.

## Reasoning quality — 0.75

The rationale identifies the feature that mattered: this is the prevailing State's *conditional* protective petition from a ripeness vacatur, asking for a grant only if a petition out of the Texas companion case is granted, so the ordinary state-petitioner rate overstates its prospects. It anchors explicitly on the frozen band's pooled prior-Term rate, says what population that rate does and does not describe, and treats the petition's characterisations of precedent and circuit consensus as advocacy. It is candid about its limits (truncated petition, no opposition yet, failed external lookups).

What holds it below the top: the adjustment is a stated wash ("these effects roughly offset"), so the final number is essentially the anchor rather than a worked estimate, and the rationale never establishes the state of the companion docket on which, by its own account, everything depended. Its reading of the post-waiver response request as a countervailing positive was reasonable ex ante but the downward factors were the ones that carried. The 40% conditional summary-route figure is weakly motivated. Sound, calibrated and honest, but thin on the decisive contingency.

## Predicted reasoning — 0.8

Central claims: the denial itself; the distribution path (at least one more distribution after briefing, a second possible, with the next entry reflecting briefing and rescheduling rather than a true relist); timing (late 2026 or early 2027); no CVSG; no writing on denial. All five are borne out by the staged docket and outcome. The distribution forecast is the most discriminating piece: the docket shows exactly a redistribution after the opposition, a "Rescheduled" entry, and one more distribution before denial, which is very close to what the document described. The conditional-on-grant content (QP selection, plenary vs. cert-order split) never came into play and earns neither credit nor penalty.

It does not reach the top because the headline call is the modal outcome for the posture, held at 78%, and the document commits to little about *why* or *how* the denial would come (nothing on the companion petition's fate), so part of what it got right was low-risk.

## Leakage

Forward cell; `not_applicable`. Prediction made 2026-10-05/06, more than two months before the denial. Nothing in the log or prose shows this petition's disposition; the two unobserved web-search rows target the *Kennedy* opinion by query. `leakage_suspected` false.

## Big case

My own read is 0.7: a nationally significant Religion Clauses controversy carried on a derivative, conditional vehicle that ended in a silent denial.
