# Evaluation of `claude-baseline` (`scotus/73500260` — `evt-petition-disposition`)

## Quantitative Outcome Summary

- **Stage:** `cert` (`kind: petition`, `moment: distribution`)
- **Predicted disposition / probability:** `"denied"`, `P(grant) = 0.09`
- **Actual outcome:** `"denied"` (`actual_granted = 0`, `resolved_at = "2026-12-07"`, `noted_dissent_from_denial = false`, `distribution_count = 2`, `cvsg_date = null`)
- **Accuracy (`correct`):** `1`
- **Brier score (`brier_score`):** `0.0081`

## Base-Rate Verification and Rationale Assessment (`reasoning_quality = 0.73`)

Base-rate usage was verified via `fedcourts statpack-at` against prediction-time statpack build `eb6830084a187953fd58b91cb3c9125fc6775a7b` (`sha256:f6c3af155898c161beb3ba174781949a02784094085267d79a074680a859b1ba`), which governed run `20261025T012628Z`. Against that build, `claude-baseline` properly selected the `sal-v4` `baseline` risk-set (`[reached]`) rows over Terms strictly prior to Term 2025 (OT2017–OT2024) and quoted the exact per-Term range from that table, though it eyeballed a rounded summary figure rather than computing the denominator-weighted average that underlies the stamped segment base rate.

In `reasoning.md`, `claude-baseline` identified the core upward signals (the post-waiver Call for Response, South Carolina's state amicus brief, and Supreme Court specialist counsel) and rightly discounted the softness of the claimed split—observing that the Fourth Circuit's *Harper*/*Life Partners* line and the Tenth Circuit's 1989 *Seneca-Cayuga* decision rested on predominant federal interests (interstate commerce or IGRA) rather than establishing a square rule against *NOPSI*'s generic-proceeding inquiry, and that respondent's forthcoming Brief in Opposition would readily reframe the case as fact-bound.

However, `reasoning.md` was noticeably thinner than a thorough reading of the provisioned Petition supported and contained an imprecise procedural reading:

1. **Mischaracterization of the April 2026 State Rulings:** `claude-baseline` cited "ongoing" parallel "administrative/Commonwealth Court proceedings (the petition cites an April 2026 Commonwealth Court decision)." In fact, the April 21, 2026 Commonwealth Court decision cited at Pet. 14 (*TitleMax of Del., Inc. v. Dep't of Banking & Sec.*, `2026 WL 1077707`) *dismissed* Petitioners' premature interlocutory appeal for *lack of appellate jurisdiction*, while the very next paragraph (Pet. 14–15) disclosed that the agency's **hearing examiner** had issued an April 2026 proposed report and order **dismissing the Order to Show Cause in Petitioners' favor**—missing the sharpest vehicle defect in the record (that Petitioners had prevailed before the hearing examiner and might win before the Banking Commission without needing federal intervention).
2. **Omitted Lower-Court Posture and Prior Cert History:** `reasoning.md` did not note that the Third Circuit's opinion below was unpublished/non-precedential, nor that the Third Circuit had already rejected TitleMax's dormant Commerce Clause extraterritoriality theory in a published subpoena-stage opinion (*Weissmann*, 24 F.4th 230) where certiorari had been denied (`No. 21-1262`). `claude-baseline` also abandoned its single `fedcourts query` attempt after passing an invalid `--text` flag rather than re-issuing with valid structured filters.

## Predicted reasoning

`predicted_reasoning_quality = 0.84`. Graded solely on `predicted_reasoning.md`, every testable central claim was borne out, with notably crisp procedural specificity on the conference path:

- **First-post-response-conference resolution:** `claude-baseline` committed specifically that once the November 2 response arrived, the petition would be redistributed for a conference in **late November or early December 2026** and **decided at that first post-response conference** without a further relist. That matched the actual docket trajectory (`Nov 02 2026` BIO, `Nov 17 2026` distribution for the `Dec 04 2026` conference, and immediate disposition on `Dec 07 2026` at terminal `distribution_count = 2`).
- **Denial, no CVSG, and no noted dissent:** `claude-baseline` forecast denial after the BIO contested the Fourth/Tenth Circuit split (`actual_disposition = "denied"`), no CVSG (`cvsg_date = null`), and no noted dissent or statement respecting denial (`noted_dissent_from_denial = false`), all borne out. Its conditional grant claim (plenary review on the single QP) is `unresolved`. Only a minor margin slip—repeating that the state enforcement action was "already under review in the Commonwealth Court" rather than pending on exceptions before the Banking Commission—tempers an otherwise sharp and specific forecast document.

## Leakage Review

- **Mode:** `forward` (`2026-10-25` run and snapshot; resolved `2026-12-07`).
- **Assessment:** `retrieved_outcome_material = false`, `influenced_prediction = "not_applicable"`, `leakage_suspected = false`. Every tool call in `retrieval_log.json` is captured (`result_capture_coverage = 1.0`): local reads of the prompt, statpack, and provisioned files, one rejected `fedcourts query --text` call, and one CourtListener docket search for companion *TMX Finance Corporate Services* district-court dockets (`retrieved_doc_date = "2024-08-13"`). No outcome material existed or was retrieved.
