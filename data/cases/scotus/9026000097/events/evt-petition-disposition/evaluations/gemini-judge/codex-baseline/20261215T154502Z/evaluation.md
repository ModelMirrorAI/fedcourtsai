# Evaluation of `codex-baseline` — `scotus/9026000097` (`evt-petition-disposition`)

## 1. Stage, Outcome, and Quantitative Summary

- **Stage & Event**: `cert` stage, `evt-petition-disposition` (`moment: distribution`), *Hellman v. Craven*, No. 26-97.
- **Outcome (`2026-12-14`)**: `actual_disposition = "denied"`, `actual_granted = 0`, `noted_dissent_from_denial = false`, `signals.distribution_count = 2`, `signals.cvsg_date = null`. After an August 13 waiver and an August 19 initial distribution for the September 28 conference, the Court requested a response on August 20, 2026 (subsequently extended to November 10, 2026). All three predictions ran in `forward` mode on October 26, 2026 (`2026-10-26.json`) before the BIO was filed. Following the BIO (Nov. 10) and cert reply (Nov. 23), the petition was redistributed on November 24 for the December 11, 2026 conference (`distribution_count = 2`) and denied without comment on December 14, 2026.
- **Quantitative Scores**:
  - `correct`: **`1`** (`predicted_disposition: "denied"` matched `actual_disposition: "denied"`).
  - `brier_score`: **`0.0576`** (`(0.24 - 0)^2`).
  - **Base-rate & mechanical claim fields**: Per the evaluation contract, `segment_base_rate`, `brier_skill_score`, `base_rate_basis`, `claim_scores`, and related anchor metadata are left `null` for `stamp-cell` to stamp mechanically against the stamped segment base rate. `codex-baseline`'s base-rate methodology was verified against the prediction-time statpack build reconstructed via `fedcourts statpack-at` (`eb6830084a18`, `sha256:f6c3af155898c161beb3ba174781949a02784094085267d79a074680a859b1ba`, landed `2026-10-19`, rather than the currently committed `sal-v10` pack).

## 2. Reasoning Quality (`reasoning.md`): `0.88`

`codex-baseline` produced the deepest and most rigorous legal, procedural, and base-rate analysis among the three candidates:

1. **Exact base-rate & procedural discipline**: Checked against build `eb6830084a18`, `codex-baseline` pooled the exact `sal-v4` `baseline` risk-set (`reached`) fields (`prefix_weighted_resolved` and `prefix_est_grant_rate`) across strictly-prior Terms OT2017–OT2025 from `metrics/statpack.json`, matching the population definition behind the stamped segment base rate, while distinguishing terminal relist/CVSG tables from forward transition hazards. On the docket (`2026-10-26.json`), `codex-baseline` traced the August 19 distribution, the August 20 CFR after waiver, and the November 10 extended BIO due date—explicitly recognizing why the already-passed September 28 conference date reflected the pending response rather than a silent conference hold, and flagging the `as-stored` forward-mode moment-conditioning nuance without double-counting by upgrading the salience band.
2. **Direct engagement with the First Circuit opinion and external precedent**: Unlike the other candidates, `codex-baseline` both read the relevant pages of the First Circuit opinion in `appendix.txt` (`17a–25a`) and ran a targeted CourtListener verification of *Barrett v. Steubenville City Schools*, 388 F.3d 967 (6th Cir. 2004) (`opinion_id=788318`). That primary-source work enabled `codex-baseline` to identify every core doctrinal and vehicle obstacle Respondents later emphasized in their BIO:
   - Confirming that *Barrett* genuinely links *Pierce* parental choice with public-employment retaliation while distinguishing employment retaliation from state special-education service-delivery administration, and noting why *Traverse City School District v. Attorney General*, 185 N.W.2d 9 (Mich. 1971), is distinguishable by age and state framework.
   - Identifying directly from the First Circuit opinion (`17a–25a`) that the court below construed Massachusetts law as not guaranteeing on-site services (and noting Petitioners' alternative peer-integration reply).
   - Highlighting the First Circuit's express observation (`24a–25a`) that Petitioners brought **no Free Exercise claim** because the Place Regulation applies equally to secular and religious private schools, preventing a straightforward extension of *Espinoza*/*Carson* religious-status precedent.
3. **Calibration caveat**: The one substantive limitation holding `reasoning_quality` at `0.88` rather than higher is calibration between the qualitative vehicle critique and the final `0.24` probability (`brier_score = 0.0576`). Having uncovered an entangled state-law predicate, no federal benefit-administration split, and an unpleaded Free Exercise posture asking the Court to expand substantive due process, pushing `P(grant)` nearly to 1-in-4 overweighted the CFR and seven cert-stage amicus briefs. Its auxiliary claims (`relist-increment: 0.96`, transparently explained as an increment in docket distributions driven by the post-BIO redistribution rather than a 96% forecast of a substantive post-consideration relist; `cvsg-increment: 0.05`; `summary-disposition-route: 0.14`; `dissent-from-denial: 0.18`) were thoroughly and accurately reasoned.

## 3. Forecast Document Quality (`predicted_reasoning.md`): `0.86`

Graded strictly against the staged record (`outcome.json` and `snapshots/2026-12-14.json`), all four testable central claims in `codex-baseline`'s `predicted_reasoning.md` were borne out:

- **Modal unexplained denial after BIO and redistribution**: Borne out (`actual_disposition = "denied"`, `disposition_basis = "standard"` on `2026-12-14` following the Nov. 10 BIO, Nov. 23 reply, and Nov. 24 redistribution).
- **Single post-BIO redistribution rather than a substantive relist chain**: Expressly forecast that the modal path was "the redistribution needed to put the completed briefing before the Court, not necessarily a substantive relist after actual consideration, ... followed by denial." `outcome.json` confirms `signals.distribution_count = 2` (up from `1`), with denial issuing immediately after the December 11 post-BIO conference and zero post-BIO relists.
- **No CVSG & no separate writing on denial**: Both borne out (`signals.cvsg_date = null`, `noted_dissent_from_denial = false`).
- **Conditional claims**: Conditional grant-route (`0.86` plenary vs. `0.14` summary), conditional merits framing, and conditional dissent-author rankings (Thomas or Alito, followed by Gorsuch) were cleanly marked conditional and land `unresolved` on an unexplained denial.

Because every testable central claim matched the realized procedural and dispositive record, `predicted_reasoning.md` earns **`0.86`**.

## 4. Leakage Check

- **Mode**: `forward` (`retrieval_log.json`, run `20261026T092709Z`, `result_capture_coverage: 0.931`—27 of 29 calls captured; the two `web-search` calls carry `unobserved` capture).
- **Assessment**: `leakage_suspected = false`, `retrieved_outcome_material = false`, `influenced_prediction = "not_applicable"`. The prediction ran on October 26, 2026, seven weeks before the December 14, 2026 denial. External queries consisted of three CourtListener precedent lookups (*Kimmel*/*Konik*, *Barrett*/*Steubenville*, and `search_document` on Sixth Circuit *Barrett*, `opinion_id=788318`) plus general web searches for the 2020 *Espinoza* and 2022 *Carson* Supreme Court PDFs. (One minor logging discrepancy: `retrieval.md` lists three general-precedent web-search queries, whereas `retrieval_log.json` recorded two `web-search` tool calls; none named *Hellman v. Craven* or returned target-case material.) No outcome existed or surfaced.

## 5. Big-Case Read

My independent `big_case.evaluator_score` is **`0.28`**. While *Hellman* combined Institute for Justice representation, seven cert-stage amicus briefs (including 14 States), and an August 20 CFR on a broad *Pierce* / unconstitutional-conditions question, the immediate controversy involved off-site special-education delivery logistics intertwined with Massachusetts ch. 71B statutory construction and ended in a first-post-BIO-conference denial without relist or dissent. `codex-baseline`'s `big_case_score` of `0.66` weighted potential doctrinal reach on a hypothetical merits grant much more heavily than the realized cert-stage footprint.
