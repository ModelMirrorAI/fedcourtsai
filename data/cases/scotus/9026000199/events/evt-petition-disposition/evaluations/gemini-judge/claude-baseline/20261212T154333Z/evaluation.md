# Evaluation — `claude-baseline` (`scotus/9026000199`, `evt-petition-disposition`)

## Quantitative scoring

- **Stage & outcome:** Cert-stage petition disposition (`stage: cert`, `moment: distribution`). On December 11, 2026 (`resolved_at: "2026-12-11"`), the Supreme Court granted certiorari for plenary review (`actual_disposition: "granted"`, `actual_granted: 1`, `disposition_route: "plenary"`), consolidating No. 26-199 with the Federal Trade Commission's companion petition in No. 26-201 for one hour of oral argument on the private-nondelegation enforcement question, after two conference distributions (`signals.distribution_count: 2`, `cvsg_date: null`).
- **Disposition accuracy (`correct`):** `1` (`predicted_disposition: "granted"` matches `actual_disposition: "granted"`).
- **Brier score (`brier_score`):** `(0.90 - 1)^2 = 0.01`. This represents substantial positive skill relative to the stamped segment base rate; `segment_base_rate`, `brier_skill_score`, `base_rate_basis`, and `claim_scores` are left to the harness stamp and mechanical claims scorer per the evaluation contract.

## Reasoning quality (`reasoning_quality = 0.87`)

`claude-baseline`'s `reasoning.md` is concise, accurate, and analytically sound. Rebuilding the statpack in force at prediction time via `uv run fedcourts statpack-at` (`build_sha: ca0c9e1a49e292692bdc5b092cd9f868561169b8`, digest `sha256:9da7dbfa464075bfc7fab6e6b641ec9060684cd53259a76380a32823adf6f653`) confirms that `claude-baseline`'s characterization of its frozen `sal-v8` `baseline` anchor and prior-Term reached range matches that historical pack, and `claude-baseline` clearly explains why a mechanical caption rule bands the private nonprofit Authority as `baseline` even though the Solicitor General filed a parallel petition from the same judgment.

Substantively, `claude-baseline` identifies every major cert driver without padding: (1) the Fifth Circuit's June 11, 2026 post-GVR facial invalidation of an Act of Congress; (2) the acknowledged square split with the Sixth Circuit (*Oklahoma v. United States*, 163 F.4th 294 (6th Cir. 2025)) alongside the 2–1 Eighth Circuit division; (3) unanimous party support for certiorari across the Solicitor General (`No. 26-201`) and all three respondent groups (quoting NHBPA, Texas, and Gulf Coast from the record); (4) the Court's prior emergency stay (`24A287`) and GVR; and (5) synchronized December 4, 2026 conference distribution across `26-201`, `26-332`, and `26-335` while the Sixth Circuit petition (`No. 25-1325`) sat distributed from October 9, 2026 without disposition. It also rightly pinpoints the primary docket-specific residual risk (~10%)—that the Court might grant `26-201` alone and hold `26-199`—and invokes the *Consumers' Research* consolidation precedent (`24-354` and `24-422`) to explain why dual grant and consolidation was far likelier.

The analysis falls slightly short of the very top of the scale only in depth of primary-document verification: `claude-baseline` candidly notes it skimmed `petition.txt` and did not read `appendix.txt` in depth, loosely mentions "cross-petitions (26-332, 26-335 and a third)" without identifying the third docket, and does not engage with the finality objection on abandoned claims addressed in the cert reply or distinguish prospective distribution hazards from terminal statpack cuts as rigorously as the strongest brief in the cohort.

## Predicted reasoning (`predicted_reasoning_quality = 0.93`)

`claude-baseline`'s `predicted_reasoning.md` is crisp, specific, and borne out across every testable central commitment:

1. **Grant and consolidation with No. 26-201 (`borne-out`):** Committed to certiorari being granted in No. 26-199 together with the Solicitor General's parallel petition in No. 26-201 and consolidated. On December 11, 2026, the Court granted both No. 26-199 and No. 26-201 and consolidated them (`2026-12-12.json`). (Its ancillary remark that *Oklahoma*, No. 25-1325, would probably be held is outside `26-199`'s staged docket snapshot.)
2. **One relist after December 4, 2026 followed by grant at the next conference (`borne-out`):** Specifically forecast "one relist and then a grant at the following conference, in December 2026 or early January 2027" (with a direct December 4 grant as the main alternative). The docket was relisted once on December 7 for the December 11, 2026 Conference (`distribution_count: 2`) and granted on December 11, 2026.
3. **No CVSG (`borne-out`):** Committed to no CVSG because the United States is already a petitioner (`cvsg_date: null`).
4. **Question taken without cross-petition expansion (`borne-out`):** Forecast that the Court would take the petition's single private-nondelegation enforcement question as written without adding the cross-petitions' Appointments Clause or rulemaking questions (noting a limited grant on rulemaking only as a minority possibility). The December 11, 2026 order granted No. 26-199 unconditionally on its single question, limited No. 26-201 to that exact verbatim question, and consolidated only those two petitions.
5. **Plenary review rather than summary disposition (`borne-out`):** Forecast plenary review for oral argument rather than a GVR or summary order (`disposition_route: "plenary"`, one hour of oral argument allotted).

Because `claude-baseline` made discriminating, falsifiable calls on consolidation, the exact single-relist trajectory, scope limitation against the cross-petitions, and plenary route—all of which held—while hedging modestly on timing alternatives and a minority rulemaking-grant possibility, it earns `0.93`.

## Leakage assessment

- **Mode:** `forward` (`leakage_suspected: false`, `retrieved_outcome_material: false`, `influenced_prediction: "not_applicable"`).
- **Audit:** The prediction was generated on `2026-11-10` (`run_id: 20261110T032227Z`), 31 days before the petition was granted on `2026-12-11`, while the case was genuinely unresolved at its first conference distribution. All 11 tool calls in `retrieval_log.json` (`result_capture_coverage: 1.0`, all `captured`) read provisioned cell files, `metrics/statpack.md`, or companion/prior corpus metadata via `fedcourts query`. No post-resolution material existed or surfaced, and `data/qp-topics/` was never accessed.

## Big-case assessment (`evaluator_score = 0.78`)

Formed independently from the record and the realized plenary grant, this case carries high constitutional and administrative-law salience (`0.78`). It reviews the Fifth Circuit's facial invalidation of the enforcement regime of a federal statute (the Horseracing Integrity and Safety Act) under the private-nondelegation doctrine, resolves an acknowledged circuit split with the Sixth Circuit (*Oklahoma v. United States*) after a prior Supreme Court stay and *Consumers' Research* GVR, involves a consolidated Solicitor General petition (`No. 26-201`) and State respondents, and tests structural principles governing federal agency oversight of private self-regulatory enforcement bodies beyond thoroughbred racing, while sitting slightly below once-in-a-decade nationwide blockbusters in direct public footprint.
