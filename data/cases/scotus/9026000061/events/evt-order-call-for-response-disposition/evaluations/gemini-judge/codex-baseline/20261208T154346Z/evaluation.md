# Evaluation of `codex-baseline` — `scotus/9026000061` (`evt-order-call-for-response-disposition`)

## 1. Quantitative Summary

- **Outcome (`outcome.json`):** `actual_disposition = "denied"`, `actual_granted = 0`, `resolved_at = "2026-12-07"`, `noted_dissent_from_denial = false`, `signals.distribution_count = 2`, `signals.cvsg_date = null`.
- **Prediction (`codex-baseline`):** `predicted_disposition = "denied"` (`granted = 0`), `probability = 0.18`.
- **Disposition Accuracy (`correct`):** `1` (`"denied"` matches `"denied"`).
- **Brier Score (`brier_score`):** `(0.18 - 0)^2 = 0.0324`.
- **Baseline & Mechanical/Semantic Blocks:** Per the cert-stage contract, `segment_base_rate`, `brier_skill_score`, `base_rate_basis`, `base_rate_salience_version`, and `claim_scores` are left to the harness stamp (skill is measured against the stamped segment base rate). Because this is a `cert`-stage cell where no semantic claim set is declared, no `semantic_grades` block and no `vote_accuracy` field are written.
- **Comparative Quantitative Placement:** Among the three blinded candidates (`codex-baseline` at `P(grant) = 0.18`, `Brier = 0.0324`; `claude-baseline` at `P(grant) = 0.08`, `Brier = 0.0064`; `gemini-baseline` at `P(grant) = 0.06`, `Brier = 0.0036`), all three got the binary denial call right (`correct = 1`), while `codex-baseline` incurred the highest Brier penalty due to assigning nearly triple the grant probability of `gemini-baseline` and more than double that of `claude-baseline`.

---

## 2. Base-Rate Audit (Against Reconstructed Statpack Build `7bcde3b105cb`)

Because the committed repository statpack has advanced from `sal-v4` to `sal-v10` since prediction run `20261029T142045Z`, `fedcourts statpack-at` was used to reconstruct the exact statpack build in force when `codex-baseline` ran (`build_sha = 7bcde3b105cb212283905eda17b827efc188e80c`, `digest = sha256:84feb6798b6407fea2a17fed92c36d8a8db71d12850a967d840f018295ba4641`).

Graded against build `7bcde3b105cb`, `codex-baseline`'s quantitative anchoring is exact to the last digit:
- Matching `context.salience_version = "sal-v4"` and `context.band = "baseline"`, `codex-baseline` pooled the unrounded `segments` entries in `statpack.json` over every displayed strictly prior Term (`2017–2025`, excluding `2026`), obtaining **660** weighted grant-family equivalents over **12,913** weighted resolved petitions (`5.111%`).
- Every auxiliary paid-segment cross-check cited in `reasoning.md` also matches build `7bcde3b105cb` verbatim: terminal `relist = 0` (`10,203` resolved, `1.8%` grant+GVR), `relist = 1` (`2,538`, `13.7%`), `relist = 2` (`495`, `41.2%`), `CVSG` (`164`, `34.8%` vs. `13,556`, `6.4%` without CVSG), and `amicus 2+` (`1,449`, `22.9%`).
- Crucially, `codex-baseline` explicitly avoided compounding correlated marginal terminal rates or mistaking terminal relist buckets for response-requested transition hazards.

---

## 3. Reasoning Quality (`reasoning.md`) — `0.84`

### Strengths
1. **Accurate Record and Procedural Command:** `codex-baseline` read `2026-08-17.json`, `questions-presented.txt`, `petition.txt`, and `appendix.txt` accurately, recording every baseline docket fact correctly (Paramount's July 29 waiver, the August 5 first distribution for the September 28 conference, three separately docketed petitioner-side amicus briefs, and the August 17 call for a response due September 16). It properly treated the absence of a Brief in Opposition as expected for the `response-requested` moment rather than inferring unseen arguments.
2. **Thorough Legal and Vehicle Analysis:** `codex-baseline` engaged carefully with both sides of the cert calculus visible ex ante: the recurring national friction between the Ninth Circuit's two-step extrinsic/intrinsic summary-judgment test and the Second/Third/Fifth/Seventh/D.C. Circuits' ordinary-observer formulation, weighed against the concrete vehicle obstacles in Judge Miller's published opinion (`appendix.txt`) — namely that the panel explicitly addressed selection-and-arrangement similarity, that comparing Ehud Yonay's 1983 nonfiction magazine article (*"Top Guns"*) to the 2022 fictional sequel *Top Gun: Maverick* turned heavily on unprotectable historical facts under *Feist* and stock military-aviation tropes, and that the Ninth Circuit had already granted en banc rehearing in *Sedlik v. Von Drachenberg* (`163 F.4th 667`, reh'g en banc granted, `177 F.4th 964`) to re-examine its substantial-similarity framework.

### Weaknesses
1. **Upward Over-Calibration on Grant (`0.18`) and CVSG (`0.15`):** Starting from a `5.11%` risk-set anchor, lifting `P(grant)` more than threefold to `0.18` (and `cvsg-increment` to `0.15`) gave too much upward weight to the Call for Response and three amicus briefs relative to two severe downward forces `codex-baseline` itself documented: (a) the anchor circuit was *actively* reconsidering the challenged extrinsic/intrinsic framework en banc in *Sedlik*, giving the Supreme Court every institutional reason to let the Ninth Circuit clean its own house first rather than grant plenary review or hold for a lower-court en banc proceeding; and (b) the stark factual gap between a 1983 nonfiction magazine piece and a fictional movie sequel made outcome-determinativeness across circuits weak once adversarial briefing arrived. Similarly, a `15%` CVSG forecast in a purely private motion-picture copyright/contract dispute with no federal statutory-validity, registration, or treaty hook — and an active circuit en banc pending — was substantially too high (`claude-baseline` at `0.08` grant / `0.04` CVSG was much better calibrated to the same true signals).

---

## 4. Forecast-Document Review (`predicted_reasoning.md`) — `0.78`

Graded strictly on `predicted_reasoning.md` alone against `outcome.json` and `record/snapshots/2026-12-07.json`:
- **Disposition and separate writings (`borne-out`):** Correctly forecast that the Court would deny the petition without a separate writing or publicly ascertainable vote lineup (`actual_disposition = "denied"`, `noted_dissent_from_denial = false`, bare `"Petition DENIED."` order on December 7, 2026).
- **Modal post-response conference trajectory (`borne-out`):** Specifically identified the modal path as one additional distribution after the response cycle followed by denial at the first fully briefed conference (`distribution_count` rose from `1` to `2` via the November 4, 2026 distribution for the December 4, 2026 conference, followed immediately by denial on December 7, 2026 with zero relists and no hold for *Sedlik*).
- **No CVSG and late-2026/early-2027 timing (`borne-out`):** Correctly forecast no Solicitor General invitation (`cvsg_date = null`) and disposition in late 2026 (`resolved_at = "2026-12-07"`).
- **Grant-conditioned scope and plenary-vs.-summary route (`unresolved`):** Untested because certiorari was denied.

Every testable central claim in `predicted_reasoning.md` was borne out, including the non-trivial procedural call that the Court would deny at the first fully briefed post-response conference rather than holding for *Sedlik* or relisting. The grade sits at `0.78` rather than near `1.0` because the forecast document's prose hedges noticeably across alternatives (carrying an 18% grant probability and 15% CVSG probability while keeping holds and genuine relists open as plausible alternatives) and leans primarily on procedural mechanics rather than stating the decisive substantive/vehicle rationale directly in the forecast document (unlike `claude-baseline`).

---

## 5. Leakage Assessment

- **Mode:** `forward` (`run_id = 20261029T142045Z`, executed October 29, 2026 against the August 17, 2026 dated snapshot, 39 days before the December 7, 2026 denial order).
- **Audit of `retrieval_log.json` and Prose:** All 43 logged calls were inspected (`result_capture_coverage = 0.9302`; 40 captured, 3 `web-search` calls `unobserved`). The three unobserved web searches queried only historical circuit decisions cited in the petition (*Tanksley v. Daniels*, 902 F.3d 165 (3d Cir. 2018), and *Skidmore v. Led Zeppelin*, 952 F.3d 1051 (9th Cir. 2020) / `16-56057.pdf`); the one CourtListener MCP call searched *Tanksley* and was throttled; and the three `fedcourts query` calls enforced `--decided-before 2026` (latest `retrieved_doc_date = 2026-03-20`, retrieving unrelated prior grants and `20-142` *Skidmore*). No `data/qp-topics/` paths or post-cutoff materials on *Yonay* were touched.
- **Verdict:** `retrieved_outcome_material = false`, `influenced_prediction = "not_applicable"`, `leakage_suspected = false`.

---

## 6. Independent Big-Case Read — `0.48`

Independently assessed at **`0.48`** (near the `0.50` anchor for a meaningful statutory/doctrinal question affecting a major industry or recurrent class of litigants): how courts filter unprotectable elements versus comparing works as a whole at summary judgment is a recurring, consequential Copyright Act question across the Ninth and Second Circuits (the primary national venues for film, music, and publishing litigation), presented here by elite Supreme Court counsel with three amicus briefs, a call for response, and high cultural visibility (*Top Gun: Maverick*). It sits slightly below `0.50` because it raises no constitutional or public-law question, arrived on a heavily fact-bound nonfiction-article record while the Ninth Circuit was already reconsidering the underlying framework en banc in *Sedlik*, and ended in a clean first-conference denial without dissent. (`codex-baseline`'s pre-decision `big_case_score = 0.62` was somewhat generous relative to the non-constitutional scope and vehicle posture.)
