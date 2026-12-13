# Evaluation of `codex-baseline` — `scotus/9026000348` (`evt-petition-disposition`)

## Outcome and Quantitative Summary

On December 11, 2026, after one relist from the December 4, 2026 conference (`signals.distribution_count = 2`, `signals.cvsg_date = null`), the Supreme Court granted plenary certiorari in No. 26-348, granted certiorari in companion *United States v. Jackson* (No. 26-304), and consolidated both cases for one hour of oral argument without modifying either Question Presented (`actual_disposition = "granted"`, `actual_granted = 1`, `disposition_route = "plenary"`).

- **Disposition label (`correct = 0`):** `codex-baseline` predicted `gvr` (`0.54` GVR vs. `0.07` plenary review), which scores `0` against `actual_disposition = "granted"` on the exact-label cert axis.
- **Binary grant calibration (`brier_score = 0.1521`):** `codex-baseline` assigned `probability = 0.61` (`granted = 1`) to the grant family, achieving the best Brier score (`(0.61 - 1.0)^2 = 0.1521`) among the three candidates while still trailing the stamped segment base rate because it discounted from the federal anchor for the hold posture (`segment_base_rate`, `brier_skill_score`, `base_rate_basis`, and `claim_scores` are left null/absent for `stamp-cell`).

## Reasoning Quality (`reasoning_quality = 0.84`)

`codex-baseline` produced the strongest overall `reasoning.md` in the panel, combining 100% verified base-rate and record precision with sharp, economical legal analysis, limited mainly by not showing an explicit node-by-node arithmetic bridge to its `0.54 / 0.07` split:

1. **Exact verification against prediction-time statpack (`a0d62ae61654`):** Checked against the reconstructed prediction-time statpack build `a0d62ae61654` (`sha256:43224abac2bb0f0345ecf1f208a4c5c1229f4514030d2604ba6ab51a139bed19`, landed `2026-11-23T06:02:06Z`, rebuilt via `uv run fedcourts statpack-at` because the committed `HEAD` statpack reflects subsequent ingestion updates), every statistic `codex-baseline` cited matches `a0d62ae61654` to the single row: `155` grants in `212` resolved prior-Term federal petitions, the `n = 151` zero-amicus federal reference (paired with the astute structural point that prospective amici would naturally file in the lead vehicle *Jackson* rather than a trailing hold petition), the `sal-v9` JSON vs. `sal-v8` markdown heading distinction, `10,311` zero-relist vs. `3,529` relisted resolved paid-segment petitions (`2,546 + 498 + 485`), and `166` CVSG invitations out of `13,840` resolved paid-segment cases. Its corpus checks on companion `26-304` and prior held SG petitions *Sam* (`24-1249`) and *Daniels* (`24-1248`) were likewise exact.
2. **Substantive engagement with both merits questions and consolidation arguments:** In four tight paragraphs, `codex-baseline` captured Judge Park's textualist dissent on § 3345(a)(1) ("first assistant to the office") and § 3347(a) delegation, Respondent NYOAG's substantive distinction of *Arthrex* (delegation of one patent-rehearing function vs. wholesale transfer of an office's delegable powers), the remedial divergence between expired grand jury subpoenas and Sarcone's ongoing delegation-based disqualification, and NYOAG's two strongest consolidation arguments (confirmation of a Nevada U.S. Attorney potentially mooting *Jackson*, and contested immediate appealability of the Nevada disqualification order).
3. **Opaque quantitative decomposition and steep anti-plenary skew:** Unlike `gemini-baseline` and `claude-baseline`, `codex-baseline` did not write out explicit conditional probabilities (`P(Jackson grant)`, `P(consolidate | grant)`, `P(GVR | hold)`) showing how it arrived at `54` percentage points on GVR and `7` percentage points on plenary review (`summary-disposition-route = 0.89`). Assigning only `0.07` unconditional probability to plenary review — the lowest plenary share in the cohort — underweighted the very *Jackson* mootness and interlocutory-appeal risks `codex-baseline` itself identified in paragraph two.

## Predicted reasoning

`predicted_reasoning_quality = 0.32`.

`codex-baseline`'s brief two-paragraph `predicted_reasoning.md` committed firmly to a hold-and-GVR path: that the Court would hold No. 26-348 while hearing *Jackson* (`not-borne-out`) and then enter a post-*Jackson* GVR (`89%` conditional probability of summary disposition in the order itself, `not-borne-out`) so the Second Circuit could address the effect of *Jackson* on the expired subpoenas and ongoing disqualification. Instead, the Court granted plenary certiorari on December 11, 2026 and consolidated No. 26-348 with No. 26-304 for oral argument.

The document sits modestly above `0.25` (`0.32`) because its distribution-count expectation ("one or two further distributions", `borne-out` at `signals.distribution_count = 2`, alongside no CVSG, `signals.cvsg_date = null`) held numerically — albeit framed primarily around a post-*Jackson* conference return rather than a December 4 -> December 11 pre-grant relist — and its conditional plenary-review sentence accurately stated that if the Court heard the case, it would take the two statutory questions as presented alongside *Jackson* (`borne-out` by the unmodified December 11 consolidation grant).

## Leakage Assessment

- **Mode:** `forward` (`retrieved_outcome_material = false`, `influenced_prediction = "not_applicable"`, `leakage_suspected = false`).
- **Audit:** All 40 entries in `retrieval_log.json` ran on `2026-11-24T01:20:16Z–01:22:55Z`, 17 days before `resolved_at = 2026-12-11`. Queries consisted exclusively of local workspace/record reads and three `fedcourts query` calls (`26-304` open at `distribution_count = 1`, and June 29, 2026 denials `24-1249` and `24-1248`), with no external web fetches and zero outcome-revealing material.
