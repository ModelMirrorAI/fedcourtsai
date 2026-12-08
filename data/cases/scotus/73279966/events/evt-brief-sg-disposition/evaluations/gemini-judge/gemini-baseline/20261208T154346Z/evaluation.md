# Evaluation — `gemini-baseline` (`scotus/73279966`, `evt-brief-sg-disposition`)

## Outcome and Quantitative Summary

- **Prediction:** `predicted_disposition = "granted"`, `granted = 1`, `probability = 0.78` (`confidence = 0.82`).
- **Realized Outcome:** `actual_disposition = "denied"`, `actual_granted = 0`, `resolved_at = "2026-12-07"`, `noted_dissent_from_denial = false`, `signals.distribution_count = 4` (`cvsg_date = "2026-05-18"`).
- **Scores:** `correct = 0`, `brier_score = 0.6084`. Skill against the naive cohort anchor is evaluated via the stamped segment base rate.

Although the Solicitor General's September 15, 2026 invited brief unconditionally urged a grant, respondents' September 29, 2026 supplemental briefs exposed major doctrinal and prospective-importance problems—most notably OT 2025 federal-contractor decisions (*Hencely v. Fluor Corp.* and *GEO Group, Inc. v. Menocal*, the first omitted entirely from the SG's brief), GEO's contract clause requiring compliance with state labor laws, state-contracted private facilities in Washington paying minimum wage, and ICE's June 2026 Revised National Detention Standards barring contractor detainee payments above $1/day going forward. After three post-SG distributions (`11/6`, `11/13`, and `12/4/2026`), the Court denied certiorari on December 7, 2026 without noted dissent.

## Reasoning Quality (`0.78`)

Working from the September 15, 2026 baseline (`cutoff: 2026-09-16`, before the September 29 supplemental briefs were filed), `gemini-baseline` delivered a thorough, well-grounded legal and factual analysis in `reasoning.md`. Rebuilding the statpack in force at prediction run `20261023T104223Z` via `fedcourts statpack-at` (`eb6830084a187953fd58b91cb3c9125fc6775a7b`, `sha256:f6c3af155898c161beb3ba174781949a02784094085267d79a074680a859b1ba`, landed `2026-10-19`) confirms that every `sal-v4` and CVSG figure `gemini-baseline` quoted matched the historical statpack it read.

Substantively, `gemini-baseline` stood out in identifying from the April 2026 briefs in opposition and cert reply almost every baseline vulnerability that ultimately undermined certworthiness:

1. **Identified the exact path to denial from the contract and statutory text:** `gemini-baseline` explicitly noted that GEO's ICE contract mandated compliance with state and local labor laws, that neither `8 U.S.C. § 1555(d)` nor the 1979 Appropriations Act barred a private contractor from paying more than $1/day out of its own funds (and GEO had occasionally paid up to $5/day), that the Washington Supreme Court construed the Minimum Wage Act to apply equally to state and federal private detention contractors, and that *CoreCivic, Inc. v. Governor of New Jersey*, 145 F.4th 315, 329 (3d Cir. 2025), struck down a total ban while explicitly distinguishing *Nwauzor*. Crucially, `gemini-baseline` recognized that these points gave the Court "a plausible path to deny if four Justices view the dispute as fact-bound to GEO's specific contract or prefer to see how other minimum-wage challenges percolate," leading to a relatively restrained `0.78` grant probability given the SG's unconditional grant recommendation.
2. **Spotted both OT 2025 contractor precedents in the record:** Unlike peers that missed them entirely, `gemini-baseline` noticed both *GEO Group, Inc. v. Menocal* (2026) and *Hencely v. Fluor Corp.* (2026) in the cert-stage filings and checked companion docket No. 26-71 in the corpus.

Three limitations keep the score at `0.78` rather than higher:

1. **Discounted *Hencely*'s doctrinal force too quickly:** While `gemini-baseline` spotted *Hencely* and *Menocal* when analyzing the summary-disposition route, it treated *Hencely* as largely irrelevant to the Supremacy Clause merits rather than recognizing how sharply *Hencely*'s rejection of broad federal-contractor immunity and obstacle preemption where dual compliance is possible undercut GEO's and the SG's theories.
2. **Minor baseline-hygiene slip:** In its `sal-v4` salience narrative, `gemini-baseline` listed the OT2025 same-Term row (`41.1%, n=73`) alongside strictly prior Terms (`OT2021–OT2024`), although it anchored its calculation primarily on the CVSG cut rather than that same-Term figure.
3. **Under-calibrated `relist-increment` (`0.85`):** `gemini-baseline` recognized that Rule 15.8 supplemental briefing and post-CVSG conference redistribution mechanically required at least one further distribution beyond `distribution_count = 1`, yet shaved 15 percentage points off `relist-increment` for a hypothetical docket-ingestion quirk.

## Predicted reasoning

`predicted_reasoning_quality = 0.15`. Graded strictly on `predicted_reasoning.md` against the staged record (`outcome.json` and `snapshots/2026-12-07.json`):

1. **Post-CVSG autumn conference redistribution and relists (`borne-out`):** The document accurately anticipated redistribution after the SG and supplemental briefs for an autumn conference with multiple post-CVSG distributions (`distribution_count` rose from 1 to 4 across the `11/6`, `11/13`, and `12/4/2026` conferences) and no second CVSG.
2. **Plenary grant (`not-borne-out`):** The document's core disposition forecast—that the Court grants plenary review (`P = 0.78`)—was wrong in direction (`actual_disposition: denied`).
3. **Conditional grant scope and plenary route (`unresolved`):** Never tested because certiorari was denied.
4. **Conditional merits reversal on intergovernmental immunity and preemption (`unresolved`):** Never tested because certiorari was denied.
5. **Conditional denial branch (`borne-out`, heavily hedged):** On denial, `gemini-baseline` framed a noted dissent by conservative Justices as a substantial minority risk (`45%`), implicitly leaving an unexplained denial as the narrow `55%` modal outcome (`noted_dissent_from_denial: false`). Because the prose emphasized the `45%` dissent scenario rather than committing crisply to silence on denial, that hedged call earns only modest credit under the rubric.

With the primary grant call wrong in direction, two major sections untested conditional on grant, the procedural redistribution path borne out, and the conditional denial branch hedged near even odds, `predicted_reasoning.md` grades at `0.15`.

## Leakage and Big-Case Read

- **Leakage (`not_applicable`, `leakage_suspected = false`):** `gemini-baseline` ran in `forward` mode on `2026-10-23`, six weeks before the December 7, 2026 denial. In `retrieval_log.json`, all 40 tool calls carry `result_capture: "unobserved"` (`coverage: 0.0`, this engine's standing telemetry shape). Grading every call on its query shows only local reads of prompts, schemas, `metrics/statpack.md`, and the provisioned `2026-09-15` record, plus `fedcourts paths`, `fedcourts validate`, and two `fedcourts query` lookups (companion petition `26-71` and five 2020s granted priors), with zero `data/qp-topics/` reads and zero outcome-revealing queries.
- **Big-case read (`evaluator_score = 0.42`):** Formed independently from the case record and post-decision posture. Certiorari was denied without noted dissent after OT 2025 contractor precedents (*Hencely*; *Menocal*) and ICE's June 2026 detention-standards revision narrowed prospective regulatory conflict, leaving no Supreme Court merits ruling. Nonetheless, a denial rejecting an explicit SG grant recommendation after a CVSG, two post-CVSG relists, seven Ninth Circuit en banc dissenters, and an ~$23–37M judgment suspending a federal immigration-detention work program carries meaningful institutional and operational salience well above a routine denial.
