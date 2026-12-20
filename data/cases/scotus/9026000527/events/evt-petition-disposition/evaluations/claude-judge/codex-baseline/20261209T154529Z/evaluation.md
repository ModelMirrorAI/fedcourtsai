# Evaluation — codex-baseline

Cert-stage cell, forward mode. Outcome: petition **denied** on 2026-12-07 (one distribution, no CVSG, no noted dissent).

## Scores
- `correct` = 1 (`denied` predicted, `denied` realized).
- `brier_score` = (0.025 − 0)² = 0.000625.
- Segment base rate, skill and basis are the harness's to stamp; none written here. `vote_accuracy` omitted (cert stage). No `semantic_grades` (cert cell).

## Reasoning (`reasoning_quality` 0.85)
Careful and accurate throughout. The docket state is read correctly (waiver October 30, one distribution for the December 4 conference). The anchoring is disciplined: it starts from the frozen reached-band anchor, explains why it is not the terminal rate, and uses the relist / CVSG / amicus cuts as cross-checks rather than multiplying overlapping marginals. I checked those figures against the build the cell was placed against (`statpack-at`, build `eb2335247f8a`, matching the frozen digest): relist-0 10,204 resolved at ~1.8% grant family, relist-1 2,532 at 13.5%, relist-2 495 at 41.2%, 3+ 482 at 37.1%, zero-amicus 11,109 at ~3.8% — all match.

The legal analysis is balanced and honest about the petition's strongest point (QP2: whether a use merely narrower than an unrestricted application can defeat preclusion) before explaining why review was still unlikely: unpublished non-precedential summary order, remand posture, alleged conflict with this Court's precedent rather than a developed circuit split, a panel that engages B&B Hardware rather than defying it, and a record-bound dispute over what the TTAB decided. Those are the features that most plausibly account for the bare denial. It is also candid about retrieval degradation (web returns empty, a 502 on the opinion text) and about what a denial-filtered corpus sample cannot show.

Two things keep it short of the top: it did not pick up the full Court's denial of the petitioner's stay application (26A263, disclosed in the petition), a strong case-specific negative signal; and partly as a result its 2.5% and 18% further-distribution figures sat somewhat high for a waived, interlocutory, summary-order petition.

## Predicted reasoning (`predicted_reasoning_quality` 0.75)
Central claims: denial without explanation shortly after the December 4 conference, in early December (borne out — denied December 7); zero further distributions and no response request (borne out); no CVSG (borne out); no separate writing (borne out). Conditional-on-grant content (QP2 focus, summary-reversal route) earns nothing either way. Every central claim held and the timing commitment was specific and correct. It stops short of the top anchor because the path it called is the modal one for a waived, once-distributed petition — little here could plausibly have been called otherwise by a competent reader — and the probabilities attached to the non-modal branches were hedged upward.

## Leakage
Forward; the case was open when predicted (created 2026-11-05, resolved 2026-12-07). The captured log shows no query aimed at this petition's disposition and no document dated on or after resolution. `not_applicable`.

## Big case
0.12 — private trademark-preclusion dispute, unpublished order below, bare denial.
