# Evaluation of `claude-baseline` — `scotus/9026000097` (`evt-petition-disposition`)

## 1. Stage, Outcome, and Quantitative Summary

- **Stage & Event**: `cert` stage, `evt-petition-disposition` (`moment: distribution`), *Hellman v. Craven*, No. 26-97.
- **Outcome (`2026-12-14`)**: `actual_disposition = "denied"`, `actual_granted = 0`, `noted_dissent_from_denial = false`, `signals.distribution_count = 2`, `signals.cvsg_date = null`. After Massachusetts waived (Aug. 13, 2026) and the petition was initially distributed on August 19 for the September 28 conference, the Court requested a response on August 20, 2026 (extended to Nov. 10, 2026). All three predictions ran in `forward` mode on October 26, 2026 (`2026-10-26.json`) before the BIO was filed. Following the BIO (Nov. 10) and cert reply (Nov. 23), the petition was redistributed on November 24 for the December 11, 2026 conference (`distribution_count = 2`) and denied without comment on December 14, 2026.
- **Quantitative Scores**:
  - `correct`: **`1`** (`predicted_disposition: "denied"` matched `actual_disposition: "denied"`).
  - `brier_score`: **`0.0289`** (`(0.17 - 0)^2`).
  - **Base-rate & mechanical claim fields**: Per the evaluation contract, `segment_base_rate`, `brier_skill_score`, `base_rate_basis`, `claim_scores`, and related anchor metadata are left `null` for `stamp-cell` to compute mechanically against the stamped segment base rate. `claude-baseline`'s base-rate methodology was verified against the prediction-time statpack build reconstructed via `fedcourts statpack-at` (`eb6830084a18`, `sha256:f6c3af155898c161beb3ba174781949a02784094085267d79a074680a859b1ba`, landed `2026-10-19`, rather than the currently committed `sal-v10` pack).

## 2. Reasoning Quality (`reasoning.md`): `0.82`

`claude-baseline` delivered a concise, factually accurate, and analytically perceptive cert-stage assessment:

1. **Accurate procedural reading & base-rate discipline**: `claude-baseline` parsed the full `ProceedingsandOrder` history in `2026-10-26.json`, correctly identifying the August 13 waiver, the August 19 initial distribution for the September 28 conference, the August 20 Call for Response that pulled the petition off that conference, and the partial extension setting the BIO due November 10, 2026. Checked against build `eb6830084a18`, `claude-baseline` properly anchored on the `sal-v4` `baseline` risk-set (`reached`) column across strictly-prior Terms OT2017–OT2025 (explicitly excluding OT2026), aligning with the population behind the stamped segment base rate, and astutely noted that `sal-v4` did not elevate the frozen band for a CFR—justifying an explicit upward adjustment from the band prior.
2. **Prescient anticipation of the BIO's vehicle and doctrinal arguments**: Although writing two weeks before the BIO was filed—and candidly noting that it had not read the First Circuit's `171 F.4th 69` opinion in `appendix.txt` in depth—`claude-baseline` accurately diagnosed every major weakness that Respondents' November 10 BIO subsequently pressed: (a) the softness of Petitioners' asserted split (heavily reliant on older and state-court decisions plus an Eighth Circuit opinion merely "flagging" the issue); (b) the current Court's reluctance to widen heightened scrutiny around an unenumerated substantive-due-process right (*Pierce*); (c) the *Maher*/*Harris*/*Norwood* framing of the regulation as a choice about where state-funded services are delivered; and (d) the underlying Massachusetts state-law predicate ("state-law questions about what Mass. Gen. Laws ch. 71B guarantees. The First Circuit's reading of state law sits underneath the federal question").
3. **Coherent auxiliary claim calibration**: Recognizing that the August 20 CFR had pulled the initial distribution off the September 28 conference, `claude-baseline` set `relist-increment = 0.96` because a post-BIO redistribution was procedurally near-automatic (borne out when `distribution_count` moved from `1` to `2`), kept `cvsg-increment` low (`0.05`) given pure state-law administration by state officials, and kept per-Justice `order-writers` weights internally consistent with `dissent-from-denial = 0.18`.
4. **Limitations**: Skipping a deeper read of `appendix.txt` meant `claude-baseline` did not highlight as sharply as `codex-baseline` that the Place Regulation applies equally to secular and religious private schools with Free Exercise expressly unpleaded, and its upward adjustment to `P(grant) = 0.17` was moderately generous given the split and state-law vehicle obstacles it identified—though entirely defensible ex ante for an IJ-litigated, 7-amicus (14-state) petition with an active CFR and unseen BIO.

## 3. Forecast Document Quality (`predicted_reasoning.md`): `0.88`

Graded strictly against the staged record (`outcome.json` and `snapshots/2026-12-14.json`), every testable central claim in `claude-baseline`'s `predicted_reasoning.md` was borne out with striking precision:

- **Disposition**: Correctly forecast `denied`.
- **Redistribution timing and relist path**: Specifically forecast on October 26 that after the November 10 BIO and reply window, the petition was near-certain (`~0.96`) to be distributed again "most likely for a conference in early December 2026," with a post-BIO relist occurring only if a grant were in play. In fact, after the Nov. 10 BIO and Nov. 23 reply, the petition was redistributed on Nov. 24 for the **December 11, 2026** conference (`distribution_count = 2`) and denied on December 14 with zero post-BIO relists.
- **No CVSG & no separate writing on denial**: Both borne out (`signals.cvsg_date = null`, `noted_dissent_from_denial = false`).
- **Conditional claims**: Its conditional grant-scope/route (`~0.05` summary route if granted) and conditional dissent-author predictions (Alito, Gorsuch, or Thomas if a writing occurred) were properly framed conditionally and are `unresolved` (not misses) on an unexplained denial.

Because all four resolved central claims held up cleanly—including the exact post-BIO procedural sequence and early-December conference window—`predicted_reasoning.md` earns **`0.88`**.

## 4. Leakage Check

- **Mode**: `forward` (`retrieval_log.json`, run `20261026T092709Z`, `result_capture_coverage: 1.0`).
- **Assessment**: `leakage_suspected = false`, `retrieved_outcome_material = false`, `influenced_prediction = "not_applicable"`. All 10 captured tool calls occurred on October 26, 2026—seven weeks before the December 14, 2026 denial—and touched only provisioned case files, `metrics/statpack.md`, and a local `fedcourts query --help` / syntax probe (no CourtListener or web searches). No outcome existed or surfaced.

## 5. Big-Case Read

My independent `big_case.evaluator_score` is **`0.28`**. While *Hellman* attracted top-tier appellate advocacy (Institute for Justice), seven cert-stage amicus briefs (including 14 States), and a CFR on a doctrinally ambitious *Pierce* / unconstitutional-conditions question, the concrete dispute centered on off-site delivery logistics entangled with Mass. Gen. Laws ch. 71B and ended in a clean first-post-BIO-conference denial without relist or dissent. `claude-baseline`'s `big_case_score` of `0.50` explicitly balanced the nationwide reach across state no-aid amendments against the narrow two-student service-location posture, landing closer to my read than the other two candidates.
