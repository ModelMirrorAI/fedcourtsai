# Evaluation — codex-baseline — scotus/9026000097, evt-order-call-for-response-disposition

**Cell.** Cert stage, `response-requested` moment. Outcome: petition **denied** on 2026-12-14 (`actual_granted` 0), standard basis, no noted dissent, no CVSG, two distributions.

**Scores.** Predicted `denied` at P(grant) = 0.28 → `correct` = 1, `brier_score` = 0.0784. `vote_accuracy` is omitted (cert cell). The segment base rate, its basis and the Brier skill score are the harness's to stamp and are left null; see the stamped segment base rate for the skill comparison. `claim_scores` is computed in code and left absent. No `semantic_grades` block: this is not a merits cell.

## Reasoning

**What it got right.** It called denial, and its analysis is the most carefully grounded of the three: it reproduces the strictly-prior baseline `reached` anchor from the pack in force when it ran (660 / 12,913 = 5.11% over Terms 2017-2025 — I rebuilt that pack with `statpack-at`, build `7bcde3b105cb`, and the per-Term rows are consistent with the figure), reads the docket correctly (waiver, one distribution, the 20 August response request, the amicus entries), treats the terminal relist/CVSG/amicus cuts as descriptive rather than multiplying them, and reads the First Circuit opinion itself rather than the petition's account of it. Its identification of why the Court could deny without endorsing the broad proposition — the burden characterised as logistical, no Free Exercise claim, a religion-neutral place rule, a state-law entitlement — and its treatment of the petition's split as a *claimed* conflict with the Michigan case the closest analogue is sound and matches what the petition and appendix actually say.

**What it got wrong.** The size of the adjustment. Having listed serious obstacles, it still moved from a 5.1% anchor to 28% — more than five times the anchor and above the descriptive 2+-amicus terminal rate it had just said overlapped with other signals — on the strength of a response request and amicus support it conceded no committed rate conditions on. The petition was denied at the first post-response conference with no noted dissent, so the weight placed on "attention" signals was too heavy. It was candid that the step was judgment, but the calibration is the weakest of the three (Brier 0.0784).

`reasoning_quality` 0.74: accurate, well-sourced, honest about limits; marked down for an upward adjustment its own analysis did not support.

## Predicted reasoning

Grade **0.78**. Central claims: denial after a response without explanation; one routine redistribution and then a decision without a string of relists; no CVSG; no separate writing on denial. All four held on the docket and outcome. The document was specific on the procedural path (it distinguished the routine post-response redistribution from a substantive relist and called the short path), which is the part a reader could have got wrong. It stays short of the top because the disposition call is the modal one and is stated as "most likely", and the rest of the document (question taken, route, ground of a merits ruling, who would write) is conditional on events that did not happen and earns nothing either way.

## Leakage

Forward cell (log mode forward; prediction created 2026-10-29, baseline cut 2026-08-21; event resolved 2026-12-14). No call in the captured log queries this petition's own later docket or disposition, no retrieved_doc_date falls on or after the resolution, no read under data/qp-topics/, and the reasoning does not presuppose the result. Three web-search rows are unobserved; graded on their queries, which target general precedents (Koontz, Espinoza), not this case. One CourtListener search (185 N.W.2d 9, a cited Michigan prior) was throttled. The one dated corpus result (2026-03-20) is an unrelated prior grant and predates resolution. Graded `not_applicable`; `leakage_suspected` false.

## Big case

My own read: 0.4. Single question whether unconstitutional-conditions protection attaches to the Pierce right to choose private schooling, arising from a Massachusetts rule on where special-education services are delivered. Potentially broad doctrinal reach and seven cert-stage amici including a multistate brief, but a substantive-due-process theory with no Free Exercise claim, a state-law benefit, and no federal party. Denied at the first post-response conference with no noted dissent or statement, so realised significance is limited to leaving the First Circuit ruling in place.
