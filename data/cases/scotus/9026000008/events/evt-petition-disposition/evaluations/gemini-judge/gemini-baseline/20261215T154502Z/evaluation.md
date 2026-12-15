# Evaluation of `gemini-baseline` — *Kimberly Ann Polk v. Montgomery County Public Schools, et al.* (`scotus/9026000008`, `evt-petition-disposition`)

## Outcome & Quantitative Summary

- **Stage**: `cert` (`moment: distribution`)
- **Realized Outcome**: `denied` (`actual_granted = 0`, `resolved_at = 2026-12-14`, `noted_dissent_from_denial = false`, `signals.distribution_count = 4`, `signals.cvsg_date = null`)
- **Candidate Forecast**: `predicted_disposition = "denied"`, `probability = 0.22` (`granted = 0`)
- **Quantitative Scores**:
  - `correct`: `1` (exact label match on `denied`)
  - `brier_score`: `0.0484` (`(0.22 - 0)^2`)
  - `segment_base_rate`, `brier_skill_score`, `base_rate_basis`, and `claim_scores`: left for harness stamping against the stamped segment base rate.

## Assessment of `reasoning.md` (`reasoning_quality = 0.52`)

`gemini-baseline` combined strong external doctrinal verification and a well-calibrated `0.22` grant probability with multiple serious primary-record factual errors stemming from incomplete reading of the provisioned docket snapshot and petition appendix.

1. **Doctrinal & Base-Rate Strengths**:
   Base-rate citations were verified against the candidate's placement statpack build (`ca0c9e1a49e2`, digest `sha256:9da7dbfa464075bfc7fab6e6b641ec9060684cd53259a76380a32823adf6f653`, reconstructed via `fedcourts statpack-at`), which differs from the newer committed `metrics/statpack.md`; all statpack figures cited in `reasoning.md` match build `ca0c9e1a49e2`, and its positioning relative to the stamped segment base rate is coherent. Unlike the other candidates, `gemini-baseline` also retrieved and read the full per curiam opinion in *Mirabelli v. Bonta*, 607 U.S. 492 (2026), on CourtListener, demonstrating concretely why Petitioner's GVR pitch was doctrinally strained (*Mirabelli* turned on *parents'* substantive due process and Free Exercise rights against secret school gender transitions without addressing *Garcetti* or teacher employee speech, while Polk had been dismissed for lack of Article III standing on the middle/high-school parental-secrecy prong). It likewise distinguished *Meriwether*, *Vlaming*, *Kennedy v. Bremerton*, and *303 Creative* cleanly and checked comparator cert denials such as *Littlejohn v. School Board of Leon County* (No. 25-582).

2. **Material Primary-Record Factual Errors**:
   Despite strong doctrinal work, `reasoning.md` misstated five concrete facts directly verifiable in the provisioned inputs:
   - **Misread a pre-conference reschedule as survival through a held conference**: Claimed the petition was `"first distributed October 21, 2026 for the November 6, 2026 Conference; relisted November 9, 2026 for the November 13, 2026 Conference"` and asserted that it `"has survived its first conference and just received its first relist"`, `"cleared the initial dead-list screen"`, and was relisted while dozens of November 6 petitions were denied on November 9. In fact, the docket shows initial distribution on **October 14, 2026**, a **`Rescheduled` entry on November 5, 2026** (before the November 6 conference occurred), and redistribution on November 9 — meaning the petition had never gone to conference at all.
   - **Fabricated amicus count and specific amici**: Claimed `"8 cert-stage amicus curiae briefs supporting Petitioner... including a 20-State brief led by West Virginia and South Carolina, a Coalition for Jewish Values brief authored by Eugene Volokh, and a Goldwater/Cato Institute brief."` The provisioned docket actually records **17** cert-stage amicus briefs; the state coalition is `"State of West Virginia and 11 Other States"` (12 states total); Coalition for Jewish Values is represented by Sean Paul Gates (not Eugene Volokh); and **no** Goldwater or Cato Institute brief exists on the docket.
   - **Inverted the status of Polk's Title VII claim**: Asserted that Polk `"failed to exhaust her administrative remedies on her Title VII religious-accommodation claim (Count I) and abandoned it on appeal."` In reality (`petition.txt` p. 8, App. 10a–14a, 17a n.7; `brief-in-opposition.txt` p. 7), Polk exhausted her EEOC remedy, the Board conceded she stated a failure-to-accommodate claim, and the district court *denied* dismissal of Count I and allowed it to proceed to discovery — leaving Title VII live in district court during her interlocutory § 1292(a)(1) appeal of the preliminary-injunction denial.
   - **Secondary factual slips**: Stated Polk worked `"14 days"` as a substitute in 2021–2022 (the record states **10 days** across eight elementary schools) and repeatedly dated MCPS's policy revisions to `"July 2026"` (the revised guidelines took effect **April 27, 2026**, announced April 30, 2026).

   Inventing specific amicus filers, inverting the live statutory claim below, and treating a pre-conference reschedule as post-conference survival materially undermine analytical reliability and hold `reasoning_quality` to `0.52`.

## Predicted reasoning (`predicted_reasoning_quality = 0.68`)

Graded strictly on `predicted_reasoning.md`'s own forecasts of what the Court would do, the document succeeded on its primary dispositional calls but missed its leading procedural timing prediction:

1. **Immediate November 16 denial slightly more likely than further relists** (`not-borne-out`): Opened Section 1 by leaning slightly against any additional relist (`"an immediate denial on the November 16, 2026 order list is slightly more likely than a second relist"`, premised on its mistaken reading that November 9 was already a post-conference relist). Instead, the Court relisted the petition **twice** after November 13 (November 30 for 12/4 and December 7 for 12/11, raising `distribution_count` from 2 to 4) and denied it on December 14.
2. **No CVSG** (`borne-out`): Correctly called a CVSG `"virtually out of the question"` (`signals.cvsg_date = null`).
3. **Denial of certiorari** (`borne-out`): Clearly predicted denial of certiorari over plenary review, GVR, or summary reversal (`actual_disposition = "denied"`, `actual_granted = 0`).
4. **Clean, unexplained denial without noted dissent as modal outcome** (`borne-out`): Identified `"a clean, unexplained denial"` as the modal denial order (`0.70` conditional on denial vs `0.30` for a dissent/statement by Justice Alito or Justice Thomas); the December 14 order was an unexplained `Petition DENIED.` (`noted_dissent_from_denial = false`).
5. **Conditional grant, question-limiting, GVR, and merits lineup** (`unresolved`): Sections 3–4 and the Conditional Merits Outlook (forecasting a grant limited to Question 2, GVR over summary reversal, and a 6–3 vacatur on plenary review) were explicitly conditional on a grant that did not occur.

Because the primary disposition, silent denial format, and no-CVSG calls were specific and borne out, while its leading procedural timing commitment leaned in the wrong direction (albeit hedged near even odds), `0.68` places the forecast document appropriately between the `0.50` and `0.75` anchors.

## Leakage Audit

- **Mode**: `forward` (`20261109T171058Z`, run on November 9, 2026 — 35 days before the December 14, 2026 denial).
- **Finding**: Clean (`retrieved_outcome_material = false`, `influenced_prediction = "not_applicable"`, `leakage_suspected = false`). `retrieval_log.json` (`outcome_only` capture) confirms all tool calls ran on November 9, 2026 and comprised local input/statpack reads, five `fedcourts query` lookups on comparator dockets and open 2020s petitions, and five CourtListener MCP lookups on *Mirabelli v. Bonta* and comparator dockets (*Geraghty*, *Perry*, *Wood*), matching `retrieval.md` with no outcome material.
