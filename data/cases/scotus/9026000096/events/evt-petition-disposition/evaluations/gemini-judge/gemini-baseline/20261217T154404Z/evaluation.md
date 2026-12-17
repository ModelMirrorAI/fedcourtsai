# Evaluation of `gemini-baseline` — `scotus/9026000096` (`evt-petition-disposition`)

## Outcome and quantitative summary

On December 16, 2026, after one relist from the December 4 conference to the December 11 conference (`signals.distribution_count = 2`, `cvsg_date = null`), the Supreme Court granted certiorari in No. 26-96 and companion No. 26-109, consolidating the two petitions for plenary review and one hour of oral argument (`actual_disposition = "granted"`, `actual_granted = 1`, `disposition_route = "plenary"`).

- **`correct`:** `1` (`predicted_disposition = "granted"` matched `actual_disposition = "granted"`).
- **`brier_score`:** `0.1089` (`(0.67 - 1)^2 = 0.10889999999999997`).
- **Baseline & skill:** Cert-stage `segment_base_rate`, `base_rate_basis`, and `brier_skill_score` are left `null` for `stamp-cell` to stamp. Because `gemini-baseline` adjusted downward (`0.67`) below the stamped segment base rate on a granted federal petition, its forecast sits slightly worse than the naive segment baseline.

## Reasoning quality (`reasoning_quality`: `0.76`)

`gemini-baseline`'s `reasoning.md` combines the deepest substantive legal and procedural analysis among the three candidates with a clear statistical fabrication in its statpack citation and a minor probability-accounting slip. Base-rate citations were checked against the prediction-time statpack build reconstructed via `uv run fedcourts statpack-at` (`ca0c9e1a49e2`, digest `sha256:9da7dbfa464075bfc7fab6e6b641ec9060684cd53259a76380a32823adf6f653`) rather than the later committed `sal-v10` pack.

- **Doctrinal and factual strengths:** `gemini-baseline` made effective forward use of CourtListener MCP and web search to retrieve the full April 21, 2026 Ninth Circuit order denying rehearing en banc (correctly identifying both the seven dissenting judges—Judges Collins and Tung, joined by Callahan, Bennett, R. Nelson, Bumatay, and VanDyke—and the five dissenting judges who addressed the district court's alternative FLPMA/NEPA holdings) and to verify that Senate cloture on S. 4784 had failed in July 2026 with no counterpart language in House H.R. 8070. Its legal analysis of the statutory harmonization framework (*Epic Systems*, *Dorsey*, FLPMA § 1702(e)'s two express exclusions, FLPMA § 701(f)'s anti-implied-repeal clause, and Judge Collins's point concerning FLPMA's express repeal of the 1926 Fort Hall disposal statute) and of the Indian-law clear-statement canon (*Mille Lacs*, *Herrera*, and the 1898 Agreement's "so long as ... public domain" proviso versus unilateral Section 5 of the 1900 Act) is thorough and legally precise.
- **Statistical error and calibration weaknesses:**
  1. *Misquoted / fabricated OT2025 statpack row:* In Section II.1 of `reasoning.md`, `gemini-baseline` cites a non-existent section heading (`*Cert grant base rates (OT2016–OT2025)*`) in `metrics/statpack.md` and claims the federal-petitioner grant rate was **`81.0%` (`17 / 21`) in OT2025**. Checked against build `ca0c9e1a49e2` (`sha256:9da7dbfa464075bfc7fab6e6b641ec9060684cd53259a76380a32823adf6f653`), the `sal-v8` band table spans nine pre-2026 Terms (`2017–2025`, plus partial `2026`), the OT2025 `federal` reached rate is **`57.1%` (`n = 28`, i.e., `16 / 28`)**, and no Term in the `federal` column carries `17 / 21` (`81.0%`). (`retrieval_log.json` indicates `gemini-baseline` wrote `reasoning.md` before reading lines 1–250 of `metrics/statpack.md` and never corrected the invented OT2025 figure.)
  2. *Binary probability definition slip:* In Sections I and V, `gemini-baseline` states an explicit categorical breakdown of `granted: 0.67`, `denied: 0.30`, `gvr: 0.01`, `other: 0.02`, setting `prediction.json`'s `probability` to `0.67` (`P(plenary grant)`) rather than `0.68` (`P(any grant)` including GVRs, as cert-stage `probability` is defined).
  3. *Over-discounting below the federal baseline:* Adjusting downward from the stamped segment base rate to `0.67` overweighted the absence of a circuit split and the § 1292(b) interlocutory posture relative to the combined strength of an SG public-lands petition, a seven-judge en banc dissent, five cert-stage amicus briefs, and a coordinated companion petition.

Balancing `gemini-baseline`'s strong legal analysis and primary-source verification against the fabricated OT2025 statpack statistic and probability-definition slip yields `0.76`.

## Predicted reasoning (`predicted_reasoning_quality`: `0.88`)

Graded strictly on `predicted_reasoning.md` alone (which contains no statpack error), `gemini-baseline` delivered a specific, well-structured forecast whose testable central claims were all borne out:

1. **Relist trajectory (`borne-out`):** Forecast at least one additional distribution (`0.55`) across one to two December 2026 or early January 2027 conferences, articulating both routine pre-grant vehicle/consolidation scrutiny and December NDAA monitoring; the Court relisted once (December 7 for the December 11 conference) and granted on December 16.
2. **No CVSG (`borne-out`):** Correctly forecast no CVSG (`0.01`) given Solicitor General representation (true, though non-discriminating).
3. **Grant on the unmodified QP and consolidation with No. 26-109 (`borne-out`):** Specifically committed to a grant on the single Question Presented in the government's petition—leaving the unreviewed FLPMA/NEPA holdings for remand—and consolidation of No. 26-96 with J.R. Simplot Co.'s companion petition in No. 26-109, matching the December 16, 2026 consolidation order.
4. **High-conviction plenary route (`borne-out`):** Committed decisively (`95%` plenary vs. `5%` summary/GVR) that a grant would proceed to full briefing and oral argument rather than summary reversal or a legislative-mootness GVR, grounded in the July 2026 cloture failure on S. 4784.
5. **Conditional merits ground (`unresolved`):** Its specific merits forecast (harmonizing FLPMA §§ 1702(e) and 1716(a) with Section 5 of the 1900 Act, reinforced by FLPMA's repeal of the 1926 Act) cannot be settled by a cert-stage grant order with no merits opinion in the staged record.

Because every testable procedural and substantive claim held—with notably sharper specificity and conviction on plenary review (`95%`) and joint consolidation than its peers, offset only by moderate caution (`0.55` / `0.67`) on the relist and grant probabilities—the forecast earns `0.88`.

## Leakage and big-case notes

- **Leakage (`not_applicable`, `leakage_suspected = false`):** `retrieval_log.json` records a `forward` run on November 10, 2026 (`result_capture_coverage = 0.0`, `outcome_only` engine telemetry). Inspecting every logged query confirms that retrieval was limited to pre-decision provisioned files, two corpus queries (`26-109` and 2020s granted priors), CourtListener reads of the 2025-08-22 panel opinion and 2026-04-21 en banc denial order, and one web query on pending S. 4784 § 1091(b), with no access to `data/qp-topics/`.
- **Big-case read (`0.58`):** Assessed independently at `0.58`—an above-average consolidated statutory public-lands and Indian-cession merits grant with substantial regional and industry consequences, below top-tier constitutional or nationwide structural cases.
