# Evaluation — `codex-baseline` (`scotus/73279966`, `evt-brief-sg-disposition`)

## Outcome and Quantitative Summary

- **Prediction:** `predicted_disposition = "granted"`, `granted = 1`, `probability = 0.86` (`confidence = null`).
- **Realized Outcome:** `actual_disposition = "denied"`, `actual_granted = 0`, `resolved_at = "2026-12-07"`, `noted_dissent_from_denial = false`, `signals.distribution_count = 4` (`cvsg_date = "2026-05-18"`).
- **Scores:** `correct = 0`, `brier_score = 0.7396`. Skill against the naive cohort anchor is evaluated via the stamped segment base rate.

Following the Solicitor General's September 15, 2026 invited brief recommending certiorari, respondents' September 29, 2026 supplemental briefs underscored OT 2025 federal-contractor precedents (*Hencely v. Fluor Corp.* and *GEO Group, Inc. v. Menocal*), GEO's contract clause requiring compliance with state labor laws, state-contracted private detention facilities in Washington subject to the Minimum Wage Act, and ICE's June 2026 Revised National Detention Standards prospectively prohibiting contractor detainee wage payments above $1/day. After three post-SG distributions (`11/6`, `11/13`, and `12/4/2026`), the Court denied certiorari on December 7, 2026 without noted dissent.

## Reasoning Quality (`0.76`)

Working from the September 15, 2026 baseline (`cutoff: 2026-09-16`, prior to the September 29 supplemental briefs), `codex-baseline` wrote a disciplined, methodologically careful `reasoning.md`. Rebuilding the statpack in force at prediction run `20261023T104223Z` via `fedcourts statpack-at` (`eb6830084a187953fd58b91cb3c9125fc6775a7b`, `sha256:f6c3af155898c161beb3ba174781949a02784094085267d79a074680a859b1ba`, landed `2026-10-19`) verifies every figure `codex-baseline` cited—both the CVSG cut (`57/164`) and its strict prior-Term `sal-v4` cross-check (`OT2017–OT2024`, properly excluding the case's own Term). `codex-baseline` also clearly separated empirical statpack anchors from its subjective judgment of the SG recommendation's weight rather than asserting an unverified external recommendation-following percentage.

Doctrinally and procedurally, `codex-baseline` showed strong analytical rigor:

1. **Perceptive analysis of the preemption, comparator, and split limits:** `codex-baseline` verified *United States v. Washington*, 596 U.S. 832, 838–39 (2022), via CourtListener to frame the line between discriminatory burdens and neutral indirect contractor costs; noted that GEO's contract required compliance with applicable labor laws, that Congress capped reimbursement rather than payment, and that the SG had to concede literal dual compliance was possible and fall back on an obstacle/federal-decisionmaker theory; highlighted that the Washington Supreme Court's certified interpretation formally covered state and federal private contractors alike; and explained why *CoreCivic, Inc. v. Governor of New Jersey*, 145 F.4th 315 (3d Cir. 2025), reflected contested doctrinal tension (ban vs. wage obligation) rather than a square wage split.
2. **Transparent record audit and strong secondary-claim calibration:** `codex-baseline` explicitly noted where the staged combined opposition truncated the detainee respondents' brief mid-sentence on printed page 17, calibrated `relist-increment` (`0.99`) and `cvsg-increment` (`0.00`) cleanly, and—alone among the panel—kept `dissent-from-denial` low (`0.24`), explicitly anticipating an unexplained order if review were denied.

Two substantive weaknesses prevent a higher `reasoning_quality` score:

1. **Disconnect between identified doubts and the `0.86` headline probability:** Despite cataloging serious vehicle, contract-clause, comparator, and split weaknesses in its "Why not near certainty" section, `codex-baseline` pushed `P(grant)` all the way to `0.86`—insufficiently weighting the very pathways to denial its own legal analysis uncovered, producing the largest Brier penalty (`0.7396`) on the cell.
2. **Missed OT 2025 Supreme Court contractor precedents in `cert-reply.txt`:** Even though `codex-baseline` inspected `cert-reply.txt` and `brief-in-opposition.txt`, it did not discuss *Hencely v. Fluor Corp.* (Apr. 22, 2026) or *GEO Group, Inc. v. Menocal* (2026)—both already debated in the April 2026 filings—or spot the SG brief's conspicuous omission of *Hencely*.

## Predicted reasoning

`predicted_reasoning_quality = 0.22`. Graded strictly on `predicted_reasoning.md` against the staged record (`outcome.json` and `snapshots/2026-12-07.json`):

1. **Plenary grant (`not-borne-out`):** The document's leading commitment—that the Court will grant plenary review of GEO's Supremacy Clause challenge—was wrong in direction (`actual_disposition: denied`).
2. **Post-SG multi-distribution trajectory and fall-2026 resolution without hold (`borne-out`):** `codex-baseline` specifically predicted a post-SG conference distribution plus further relist consideration (`P = 0.99`, modal two additional distributions) resolving in fall 2026 or early 2027 rather than an extended hold, with no new CVSG. The petition recorded three post-SG distributions (`11/6`, `11/13`, and `12/4/2026`, `distribution_count: 4`) and resolved on December 7, 2026 without a hold or further CVSG.
3. **Conditional grant question formulation, plenary route, and anti-discrimination merits focus (`unresolved`):** Because certiorari was denied, these grant-conditioned predictions were never tested and earn neither credit nor penalty.
4. **Conditional denial branch — no separate writing (`borne-out`):** Unlike forecasts expecting or hedging near even odds on a written dissent from denial, `codex-baseline` committed cleanly: "If review is denied, expect no separate writing" (`P(any such writing | denial) = 0.24`). That discriminating call held up cleanly against the unadorned December 7, 2026 denial order (`noted_dissent_from_denial: false`).

Because the headline grant forecast failed in direction, the document sits below `0.25`, but its specific, borne-out commitments on both the fall-2026 multi-distribution resolution trajectory and the absence of any separate writing upon denial earn `0.22`.

## Leakage and Big-Case Read

- **Leakage (`not_applicable`, `leakage_suspected = false`):** `codex-baseline` ran in `forward` mode on `2026-10-23`, six weeks before the December 7, 2026 denial order issued. In `retrieval_log.json`, 49 of 51 calls are `captured` (`coverage: 0.9608`); the two `unobserved` `web-search` calls queried only the 2022 *United States v. Washington* (No. 21-404, 596 U.S. 832) opinion/PDF, and the captured CourtListener MCP lookups inspected only *United States v. Washington* (opinion ID 6351405) and *CoreCivic* (`145 F.4th 315`). Local file searches (`rg --files -g AGENTS.md data .github`) opened no files in `data/qp-topics/`, and no outcome-revealing material existed or was retrieved.
- **Big-case read (`evaluator_score = 0.42`):** Formed independently from the case record and post-decision posture. Certiorari was denied without noted dissent after OT 2025 contractor precedents (*Hencely*; *Menocal*) and ICE's June 2026 detention-standards revision narrowed prospective regulatory conflict, leaving no Supreme Court merits precedent. Even as a denial, turning down an explicit SG grant recommendation after a CVSG, two post-CVSG relists, seven Ninth Circuit en banc dissenters, and an ~$23–37M judgment halting a federal immigration-detention work program gives the event high cert-stage significance well above a routine denial.
