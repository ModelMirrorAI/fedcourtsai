# Evaluation — gemini-baseline — scotus/9026000109 / evt-order-relist-disposition

**Outcome.** Cert-stage cell (moment: relist). On December 16, 2026 the Court granted the petition, granted the companion petition in No. 26-96, and consolidated the two with one hour for argument (`actual_disposition: granted`, route `plenary`, no CVSG, two distributions in all).

**Scores.** Predicted `granted` at P = 0.70 → `correct` = 1, `brier_score` = 0.0900. The segment base rate, skill score and claim scores are the harness's and are left unset; no votes are scored on a cert cell and no semantic set is declared.

## Reasoning (`reasoning_quality` = 0.8)

The call (granted, P=0.70) was right on the label and well above the stamped segment base rate in the right direction. The reasoning identifies the decisive feature — the Solicitor General's vided companion petition from the same judgment, relisted in lockstep — and backs the consolidation expectation with checked corpus precedents of paired SG/private petitions. It weighs the BIO's vehicle objections (§ 1292(b) interlocutory posture, unreached NEPA and equal-value grounds, contested split) fairly, and it surfaced a real case-specific risk the filings themselves raise: the pending NDAA ratification rider and the SG's own invitation to hold. The scenario tree is explicit and its branches sum coherently. Weaknesses: the branch probabilities are stated to two decimals on little evidence, and the legislative-mootness and hold branches were weighted heavily enough (roughly 0.39 on a hold into January) to pull the headline down and nearly even the relist call, when the Court in fact granted promptly. The prose is denser than it needs to be. Sound, well-sourced analysis with some false precision: 0.80.

## Predicted reasoning (`predicted_reasoning_quality` = 0.85)

Central claims: grant plus consolidation with 26-96 (the lead claim), the relist trajectory, no CVSG, plenary route, and the question taken as framed. The lead claim was specific and borne out to the letter — the order granted both petitions, consolidated them and allotted one hour, which is exactly what the document said, and it expressly rejected the grant-one-hold-the-other alternative. No CVSG, plenary route and an unmodified question also held. The one soft spot is the relist trajectory: the document put 48% on a further distribution and 52% on action out of the December 11 conference, so it committed to neither; the Court acted without another distribution. The denial-branch and merits content is conditional on events that did not happen or are not yet resolved and earns nothing either way. Specific and borne out on the disposition and route, hedged on timing: 0.85.

## Leakage

Forward cell, predicted on 2026-12-07, nine days before the event resolved. Forward cell: prediction created 2026-12-07, event resolved 2026-12-16. Log (78 calls, results outcome_only, graded on queries) shows provisioned-file reads, corpus queries on 26-96 and historical paired SG/private petitions, CourtListener lookups of the Ninth Circuit opinions, and web searches/fetches on the FY2027 NDAA rider and the SG's filings in 26-96 - all pre-resolution forward signal, disclosed in retrieval.md. No sign of this petition's disposition surfacing as already decided; the reasoning treats the outcome as open. Graded `not_applicable`; `leakage_suspected` = false.

## Big case

My own read is 0.55: a statutory public-lands and Indian-law question with reach across other cession statutes and real stakes for the Tribes, the agency and a domestic phosphate producer, backed by an SG petition and state and industry amici, but statute-specific rather than a nationwide constitutional question.
