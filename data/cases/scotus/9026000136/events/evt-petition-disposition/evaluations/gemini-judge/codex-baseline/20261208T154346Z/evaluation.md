# Evaluation of `codex-baseline` — *Tesla, Inc. v. Granite Vehicle Ventures LLC, et al.* (`scotus/9026000136`, `evt-petition-disposition`)

## Outcome and Quantitative Summary

On December 7, 2026—the Monday order list following the December 4, 2026 Conference—the Supreme Court granted Unified Patents LLC's motion for leave to file an amicus brief and denied certiorari without noted dissent (`actual_disposition: "denied"`, `actual_granted: 0`, `distribution_count: 2`, `cvsg_date: null`, `noted_dissent_from_denial: false`).

`codex-baseline` predicted `"denied"` (`correct = 1`) with grant probability `0.18`, producing `brier_score = 0.0324`—beating the stamped segment base rate, though less sharply calibrated than a full check of the companion dockets supported.

## Assessment of `reasoning.md` (`reasoning_quality = 0.74`)

`codex-baseline`'s base-rate references were graded against its prediction-time statpack build `eb2335247f8a` (`sha256:25e503d614f67cd9f396993ea846302b54a24c202e68287b7c893383385e55e2`, reconstructed via `fedcourts statpack-at`), which differs from the newer committed `metrics/statpack.md`.

**What `codex-baseline` got right:**
- **Disciplined statistical treatment of the anchor and statpack cuts:** `codex-baseline` properly anchored on the stamped segment base rate and accurately checked the modern-cert, Federal Circuit, relist-count (`relist_bucket = 1` at `~13.5%` over `2,532` resolved cases, plus buckets `2` and `3+`), and `cvsg = none` cuts in statpack build `eb2335247f8a`. It clearly explained why terminal relist cuts are distinct from reached risk-set rates and why an October 22 reschedule prior to the first scheduled conference could not be read as a post-conference relist by the Justices.
- **Thoughtful doctrinal and vehicle analysis:** Reading the operative February 27, 2026 Federal Circuit order in the petition appendix alongside the Solicitor General's opposition and *Mylan Laboratories Ltd. v. Janssen Pharmaceutica, N.V.*, 989 F.3d 1375 (Fed. Cir. 2021) (verified via CourtListener), `codex-baseline` lucidly separated jurisdiction to entertain mandamus over alleged statutory violations from entitlement to the writ under the "clear and indisputable right" standard, and noted the alternative district-court and reexamination avenues as well as prior *Fintiv* denials.

**Material investigative gap that inflated the probability (`0.18`):**
- **Omission of corpus queries on named companion petitions:** Tesla's petition and October 13, 2026 reply prominently relied on overlapping petitions—expressly naming *Google LLC v. VirtaMove, Corp.* (No. 25-1230) and *Intel Corp. v. Squires* (No. 26-73)—and requested at least a hold. Although `codex-baseline` had the `fedcourts` CLI working once it set `UV_CACHE_DIR=/tmp/uv-cache`, it ran no `fedcourts query` lookups on those companion dockets, stating instead that it relied solely on their then-pending descriptions in the briefs.
- Had `codex-baseline` queried docket `25-1230` in the corpus, it would have seen that *Google v. VirtaMove*—another Federal Circuit mandamus challenge to PTAB discretionary denials—had already been **denied on October 19, 2026** (six days after Tesla's reply and sixteen days before this prediction run) without being held for *Intel*. Missing that development led `codex-baseline` to allocate roughly `10.8%` absolute probability to a companion-driven summary/GVR route (on top of `7.2%` plenary grant, totaling `0.18`) and `0.42` to `relist-increment`, substantially over-weighting a hold/spillover pathway that the *VirtaMove* denial had already severely weakened.

## Predicted reasoning

`predicted_reasoning_quality = 0.80` (grades `predicted_reasoning.md` alone).

Five central claims define `codex-baseline`'s forecast document, in the order presented:
1. **Denial of certiorari in an unsigned order unaccompanied by separate writing (`borne-out`):** Correctly called an unsigned denial leaving the Federal Circuit's mandamus denial intact.
2. **Modal forecast of zero additional distributions, with denial following the December 4, 2026 conference (`borne-out`):** Correctly identified zero additional distributions and post-December 4 conference denial as the modal path (`distribution_count` stayed `2` and denial issued December 7, 2026), though hedged heavily by assigning `42%` to at least one further distribution.
3. **No CVSG (`borne-out`):** Specifically and accurately assigned near-zero (`0.5%`) probability to a CVSG given the federal respondent's existing opposition.
4. **Conditional grant scope and 60%/40% preference for a companion-driven summary/GVR route over plenary review (`unresolved`):** Well-reasoned conditional framing distinguishing mandamus entitlement from abstract statutory reviewability, untested because certiorari was denied.
5. **No dissent or statement respecting denial as primary forecast (`borne-out`):** Correctly forecast a silent denial while hedging slightly (`10%` separate-writing probability, naming Justice Gorsuch first and Justices Alito or Thomas second).

Every resolved modal call in `predicted_reasoning.md`—denial right after the December 4 conference, zero further distributions, no CVSG, and no separate writing—was borne out by the December 7, 2026 docket. The grade (`0.80`) sits above `0.75` for getting both the disposition and the immediate zero-additional-distribution procedural exit right, while sitting below higher-commitment forecasts because of the heavy `42%` hedge on further distributions and generic treatment of overlapping petitions without distinguishing pending companions from the already-denied *VirtaMove* petition.

## Leakage Check

`codex-baseline` ran in `forward` mode on November 4, 2026 (`result_capture_coverage: 0.9`), 33 days before the December 7, 2026 denial. Captured calls inspected provisioned inputs, `metrics/statpack.md`, and CourtListener opinion `4667257` (*Mylan*, 2021); the three `unobserved` `web-search` calls queried only 2018–2020 Supreme Court precedents (*Thryv*, *SAS Institute*). No outcome material for `26-136` existed or was queried (`influenced_prediction = "not_applicable"`, `leakage_suspected = false`).
