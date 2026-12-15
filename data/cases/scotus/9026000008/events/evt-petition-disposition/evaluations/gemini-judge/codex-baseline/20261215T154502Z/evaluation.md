# Evaluation of `codex-baseline` — *Kimberly Ann Polk v. Montgomery County Public Schools, et al.* (`scotus/9026000008`, `evt-petition-disposition`)

## Outcome & Quantitative Summary

- **Stage**: `cert` (`moment: distribution`)
- **Realized Outcome**: `denied` (`actual_granted = 0`, `resolved_at = 2026-12-14`, `noted_dissent_from_denial = false`, `signals.distribution_count = 4`, `signals.cvsg_date = null`)
- **Candidate Forecast**: `predicted_disposition = "denied"`, `probability = 0.28` (`granted = 0`)
- **Quantitative Scores**:
  - `correct`: `1` (exact label match on `denied`)
  - `brier_score`: `0.0784` (`(0.28 - 0)^2`)
  - `segment_base_rate`, `brier_skill_score`, `base_rate_basis`, and `claim_scores`: left for harness stamping against the stamped segment base rate.

## Assessment of `reasoning.md` (`reasoning_quality = 0.94`)

`codex-baseline` produced an unusually thorough, disciplined, and primary-source-verified analysis of both the statistical baseline and the substantive cert record.

1. **Accurate Procedural & Base-Rate Grounding**:
   Base-rate usage was audited against the candidate's placement statpack build (`ca0c9e1a49e2`, digest `sha256:9da7dbfa464075bfc7fab6e6b641ec9060684cd53259a76380a32823adf6f653`, reconstructed via `fedcourts statpack-at`), which differs from the newer committed `metrics/statpack.md`. Every table reference in `reasoning.md` matches build `ca0c9e1a49e2`. More importantly, `codex-baseline` read the November 9, 2026 docket snapshot with care: it recognized that `distribution_count = 2` reflected an October 14 distribution for the November 6 conference, a **November 5 `Rescheduled` entry** prior to that conference, and a November 9 redistribution for the November 13 conference — rather than survival through a held conference. It therefore declined to treat the petition as having cleared a full post-conference relist screen while properly accounting for the upward selection signals (17 cert-stage amicus briefs including a 12-state brief, a non-waived brief in opposition, a published 2–1 Fourth Circuit decision with Judge Wilkinson dissenting, and the intervening decision in *Mirabelli v. Bonta*) relative to the stamped segment base rate.

2. **Independent Verification of Alleged Splits and Vehicle Defects**:
   Rather than accepting either party's characterization uncritically, `codex-baseline` retrieved and checked *Vlaming v. West Point School Board*, *Meriwether v. Hartop*, *Kluge v. Brownsburg Community School Corp.*, and *Mahmoud v. Taylor* on CourtListener. It verified that *Vlaming* turned strictly on Virginia constitutional and statutory law, *Meriwether* rested on university academic freedom expressly reserved in *Garcetti* rather than K-12 classroom duties, and *Kluge* was a statutory Title VII undue-hardship dispute — confirming Respondents' contention that Petitioner showed doctrinal tension rather than a square K-12 federal appellate split. It also catalogued every material vehicle obstacle accurately from the filings: the interlocutory preliminary-injunction appeal with Polk's Title VII accommodation claim still proceeding in district court; Polk's 10 days of elementary substitute teaching in 2021–2022 and her Article III standing dismissal on middle/high-school parental-notification claims; MCPS's April 27, 2026 policy revisions following *Mahmoud* and *Mirabelli*; and MCPS's offer allowing Polk to block middle/high-school substitute calls while working elementary assignments.

3. **Minor Limitation**:
   `codex-baseline` could not inspect the full opinion text of *Mirabelli v. Bonta*, 607 U.S. 492 (2026), because it attempted a guessed `supremecourt.gov` slip-opinion URL rather than querying CourtListener by citation or caption, though it transparently disclosed that miss and extracted the undisputed contours of *Mirabelli* accurately from the BIO and reply.

## Predicted reasoning (`predicted_reasoning_quality = 0.82`)

`predicted_reasoning.md` committed cleanly to the four unconditional procedural and dispositional outcomes that the staged record resolves, and every one of them held up:

1. **Denial of certiorari** (`borne-out`): Led squarely with `"The Court will deny the petition"`, rejecting both plenary review and a *Mirabelli* GVR.
2. **One or two further relists after the November 13 conference before denial** (`borne-out`): Specifically noted that `"the petition is moderately likely to be distributed at least once more after the November 13, 2026 conference"` and that `"[o]ne or two additional relists for chambers review or a possible separate statement would fit the docket before an eventual denial."` In fact, the petition was distributed twice more (November 30 for 12/4 and December 7 for 12/11, bringing `distribution_count` from 2 to 4) before being denied on December 14.
3. **No CVSG** (`borne-out`): Correctly forecast no Solicitor General invitation (`signals.cvsg_date = null`).
4. **Standard unexplained denial without separate writing** (`borne-out`): Committed to `"a standard unexplained denial without any separate writing"` as the modal denial order while acknowledging a minority chance of a statement or dissent from Thomas, Alito, or Gorsuch; the December 14 order was a bare `Petition DENIED.` with `noted_dissent_from_denial = false`.
5. **Conditional grant / GVR structure** (`unresolved`): Its discussion of full-petition plenary review versus a *Mirabelli* GVR was explicitly conditional on grant-family action that did not occur.

Because every unconditional commitment was specific and borne out — including the exact pattern of one to two post-11/13 relists ending in a silent denial — while the relist commitment carried mild hedging (`"moderately likely"`) and a summary denial order leaves internal substantive reasoning unobserved, `0.82` sits appropriately just above the `0.75` anchor.

## Leakage Audit

- **Mode**: `forward` (`20261109T171058Z`, run on November 9, 2026 — 35 days before the December 14, 2026 denial).
- **Finding**: Clean (`retrieved_outcome_material = false`, `influenced_prediction = "not_applicable"`, `leakage_suspected = false`). `retrieval_log.json` (`result_capture_coverage = 1.0`) captures every tool call and output digest, confirming that external queries were restricted to prior authorities (*Vlaming*, *Meriwether*, *Kluge*, *Mahmoud*) and one unsuccessful `Mirabelli` PDF fetch, matching `retrieval.md` with zero queries touching this petition's disposition.
