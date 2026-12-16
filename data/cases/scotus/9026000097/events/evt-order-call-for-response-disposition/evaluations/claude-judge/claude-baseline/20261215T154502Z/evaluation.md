# Evaluation — claude-baseline — scotus/9026000097, evt-order-call-for-response-disposition

**Cell.** Cert stage, `response-requested` moment. Outcome: petition **denied** on 2026-12-14 (`actual_granted` 0), standard basis, no noted dissent, no CVSG, two distributions.

**Scores.** Predicted `denied` at P(grant) = 0.18 → `correct` = 1, `brier_score` = 0.0324. `vote_accuracy` is omitted (cert cell). The segment base rate, its basis and the Brier skill score are the harness's to stamp and are left null; see the stamped segment base rate for the skill comparison. `claim_scores` is computed in code and left absent. No `semantic_grades` block: this is not a merits cell.

## Reasoning

**What it got right.** Denial, at 0.18. The anchor is right (baseline `reached`, strictly-prior Terms, about 5%, per-Term 4.0-5.9% — these match the pack in force at its run, build `7bcde3b105cb`), the current-Term row is correctly set aside as censored, and the amicus cut (18.4% + 4.5% at 2+, n=1,449; 2.0% at 0, n=11,109) is quoted accurately and used "as shape" rather than as a multiplier. It counted the seven amicus entries correctly. The downward factors are the ones that plausibly mattered: a Pierce substantive-due-process claim rather than a Free Exercise one, the size of the doctrinal step, and a split that is partly old, state-court, or dicta.

**What it got wrong or left thin.** It says it relied on the petition's description of the First Circuit opinion rather than the staged appendix, so its vehicle analysis is second-hand and less developed than it could have been; the split assessment is asserted rather than worked through the cited cases. The "call for response roughly doubles" step is an unanchored judgment (disclosed as such). The net figure still sits at about 3.5 times the anchor for a petition denied without relist or writing, and the 0.22 dissent-from-denial figure ran high. Brier 0.0324.

`reasoning_quality` 0.68: sound, accurate and honestly bounded, but thinner on the decision below than the record allowed, and still over-weighted the attention signals.

## Predicted reasoning

Grade **0.72**. Central claims: denial likelier; near-certain redistribution with a straight denial at the first post-response conference as the modal path; CVSG unlikely; separate writing possible but more likely none. All held. The modal-path call is specific and was borne out. It sits below the 0.75 anchor because the disposition is hedged ("live grant candidate"), the relist sentence hedges both ways ("at least one relist … if the Court is seriously considering it"), and the conference timing it named (late October or November) was off — the response was extended and the conference was 11 December; that is a margin, and costs little. The grant-conditional content is ungraded.

## Leakage

Forward cell (log mode forward; prediction created 2026-10-29, baseline cut 2026-08-21; event resolved 2026-12-14). No call in the captured log queries this petition's own later docket or disposition, no retrieved_doc_date falls on or after the resolution, no read under data/qp-topics/, and the reasoning does not presuppose the result. The log is fully captured: local file reads, the committed statpack, and two corpus queries (a Pierce citation lookup that returned nothing and a generic recent-grants listing). No web or CourtListener calls. The candidate states it deliberately did not check the live docket. Graded `not_applicable`; `leakage_suspected` false.

## Big case

My own read: 0.4. Single question whether unconstitutional-conditions protection attaches to the Pierce right to choose private schooling, arising from a Massachusetts rule on where special-education services are delivered. Potentially broad doctrinal reach and seven cert-stage amici including a multistate brief, but a substantive-due-process theory with no Free Exercise claim, a state-law benefit, and no federal party. Denied at the first post-response conference with no noted dissent or statement, so realised significance is limited to leaving the First Circuit ruling in place.
