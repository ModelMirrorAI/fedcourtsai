# Evaluation of `codex-baseline` (`scotus/9026000071`, `evt-order-relist-disposition`)

## Outcome and Quantitative Summary

- **Event:** Cert-stage disposition after first post-conference relist (`stage: cert`, `moment: relist`).
- **Actual outcome (`2026-12-07`):** `actual_disposition = "denied"` (`actual_granted = 0`), `disposition_basis = "standard"`, `noted_dissent_from_denial = false`, `signals.cvsg_date = null`, `signals.distribution_count = 4` (reflecting one additional conference distribution on `Nov 30 2026` for the `12/4/2026` conference after the `2026-11-09` prediction baseline).
- **Candidate call:** `predicted_disposition = "gvr"`, `granted = 1`, `probability = 0.62`.
- **Scores:** `correct = 0` (`"gvr" != "denied"`), `brier_score = (0.62 - 0)^2 = 0.3844` (skill relative to the stamped segment base rate is harness-stamped).

## Reasoning Quality (`reasoning_quality = 0.87`)

`codex-baseline` missed the final disposition because it leaned toward a companion-case hold and GVR tied to *The GEO Group, Inc. v. Nwauzor*, No. 25-828, rather than outright denial. Evaluated ex ante on the quality of `reasoning.md` alone, however, `codex-baseline` delivered the most rigorous, thoroughly verified, and error-free analysis in the panel:

1. **Base-rate discipline (verified against reconstructed statpack build `ca0c9e1a49e2`):** Because the committed `metrics/statpack.md` advanced after `2026-11-09`, base-rate citations were checked via `fedcourts statpack-at` against build `ca0c9e1a49e292692bdc5b092cd9f868561169b8` (`sha256:9da7dbfa464075bfc7fab6e6b641ec9060684cd53259a76380a32823adf6f653`, `sal-v8`, landed `2026-11-09T14:37:29+00:00`). Every figure `codex-baseline` cited matches that build exactly: the prior-Term `high`-band denominator (`n = 772` across OT2017–OT2025 excluding OT2026), the paid-segment terminal relist buckets (`13.5%` at `1` on `n = 2532`, `41.2%` at `2` on `n = 495`, `37.3%` at `3+` on `n = 483`, and `~20.7%` pooled across `n = 3510`), the CVSG cut (`6.4%` on `n = 13550` without CVSG vs. `34.8%` on `n = 164` with CVSG), and the cert-amicus cut (`3.8%` at `0` on `n = 11109`, `14.9%` at `1` on `n = 1159`, `22.7%` at `2+` on `n = 1446`). Just as importantly, `codex-baseline` correctly explained why `distribution_count = 3` reflected one pre-conference reschedule (`Oct 06`) plus one true post-conference relist (`Nov 09`), treated the terminal cuts strictly as non-multiplicative cross-checks rather than replacements for the stamped segment base rate, and decomposed its route probabilities transparently (`0.400` GVR + `0.186` plenary grant + `0.034` summary reversal = `0.620` grant-family; `0.370` denial; `0.010` dismissal/other).
2. **Factual and legal verification:** Every factual claim checks out against the staged briefs and appendices (`petition.txt`, `brief-in-opposition.txt`, `cert-reply.txt`, `documents.json`). Unlike peers who relied solely on petitioner's reply brief to characterize the United States' position in *Nwauzor*, `codex-baseline` retrieved the official `25-828` docket and read the Solicitor General's September 15, 2026 amicus brief directly, accurately reporting both its grant recommendation and its discussion of No. 26-71 as a companion or hold candidate. It also gave balanced weight to Washington's BIO arguments (*CoreCivic* alignment, contractual health-and-safety compliance clauses, *Hencely*, *Menocal*, and the interlocutory remand / post-remand appeal posture) and noted `documents.json`'s truncation metadata on `petition.txt`.
3. **Calibration:** Keeping a `37%` denial probability prevented severe overconfidence, and its secondary trajectory probabilities (`relist-increment = 0.72`, `cvsg-increment = 0.04`, `dissent-from-denial = 0.17`) were exceptionally well calibrated. The sole substantive deduction from the `0.90+` tier is moderate upward miscalibration in moving to `0.62` any-grant: even with federal support in *Nwauzor*, an interlocutory preliminary-injunction remand with an active second Ninth Circuit appeal under a superseded/updated contract faced substantial risk of outright denial whether *Nwauzor* was denied (as occurred) or narrowed.

## Predicted reasoning

**Grade: `predicted_reasoning_quality = 0.46`**

`predicted_reasoning.md` stated clear, falsifiable commitments rather than hedging both branches:

1. **Hold for *Nwauzor* followed by GVR (`not-borne-out`):** The document's lead forecast was that the Court would hold No. 26-71 pending *Nwauzor* and then GVR. In fact, the Court denied certiorari outright on December 7, 2026 (`outcome.json`: `actual_disposition = "denied"`).
2. **At least one further conference distribution beyond three (`borne-out`):** `codex-baseline` was the only candidate in the panel to assign `> 0.50` (`0.72`) to at least one additional distribution, specifically forecasting "most plausibly one or two more." That commitment was borne out when the petition was redistributed once more on `Nov 30 2026` for the `12/4/2026` conference (`signals.distribution_count = 4`).
3. **No separate CVSG (`borne-out`):** Correctly forecast no CVSG (`0.04`; `signals.cvsg_date = null`).
4. **Grant-side QP narrowing and conditional summary-route share (`unresolved`):** Untested because certiorari was denied.
5. **Unexplained denial order without separate writing conditional on denial (`borne-out`):** Expressly forecast that if review were denied, the most likely order would be unexplained and without separate writing (`0.17` conditional dissent probability), matching `disposition_basis = "standard"` and `noted_dissent_from_denial = false`.

Missing the primary hold-and-GVR call keeps the forecast document below the `0.50+` mixed/borne-out tiers, while hitting all three resolved procedural trajectory and order-form claims—most notably the fourth conference distribution—places it at `0.46`.

## Leakage and Big-Case Notes

- **Leakage (`not_applicable`, `leakage_suspected = false`):** Forward cell executed on `2026-11-09`, 28 days prior to the `2026-12-07` denial. Inspection of `retrieval_log.json` confirms all file reads, corpus queries, and companion-docket web lookups occurred between `17:24:57Z` and `17:28:39Z` on `2026-11-09` (including a candidly disclosed web-search hit surfacing unrelated cases' prediction snippets that carried no information on this unresolved petition).
- **Big-case read (`0.58`):** Recorded identically across all evaluations for this event.
