# Evaluation — gemini-baseline — scotus/9026000097, evt-order-call-for-response-disposition

**Cell.** Cert stage, `response-requested` moment. Outcome: petition **denied** on 2026-12-14 (`actual_granted` 0), standard basis, no noted dissent, no CVSG, two distributions.

**Scores.** Predicted `denied` at P(grant) = 0.04 → `correct` = 1, `brier_score` = 0.0016. `vote_accuracy` is omitted (cert cell). The segment base rate, its basis and the Brier skill score are the harness's to stamp and are left null; see the stamped segment base rate for the skill comparison. `claim_scores` is computed in code and left absent. No `semantic_grades` block: this is not a merits cell.

## Reasoning

**What it got right.** The number. 0.04 was the best-calibrated forecast of the three (Brier 0.0016), and the substantive reasons it gave for staying near the anchor are good ones drawn from the staged First Circuit opinion: *Norwood* and *Maher* cut against a subsidy-equality reading of *Pierce*, the petitioners brought no Free Exercise claim so the *Carson*/*Espinoza* line does not transfer directly, the place rule is religion-neutral, and the theory depends on a state-law entitlement both courts below read against the petitioners. It also treated the response request soberly — a low bar that leaves most such petitions denied — which is what happened.

**What it got wrong.** Several load-bearing factual statements do not match the record it was given, and `reasoning_quality` grades the soundness of the analysis, not only where the number landed.

- *Base rates.* It reports a pooled baseline `reached` anchor of 3.38% from per-Term figures (e.g. "Term 2024: 44 grants / 1,277.6 est. N = 3.4% [n=509]") over Terms 2021-2025 only. The pack in force when it ran (rebuilt with `statpack-at`, build `7bcde3b105cb`; no alternative build) shows baseline `reached` of 4.0-5.9% for those Terms with n of roughly 1,200-1,500, and renders ten Terms, not five. Its "modern discretionary" (244 + 68 over 16,380.1), First Circuit (2.5%, n=83) and zero-amicus (1.9%, n=1,865) figures likewise match nothing in that build (the build shows ca1 n=888 resolved and 0-amicus n=11,109). I graded against that rebuilt build, not the currently committed pack. The anchor it stated is therefore not one the pack supports; that it is lower than the true one happened to help the Brier score.
- *Amicus count.* It states that zero amicus briefs had been docketed at the 21 August cut. The docket carries seven amicus entries dated 19-20 August, inside its baseline, including a multistate brief. A material upward signal was missed entirely rather than weighed and discounted.
- *The split.* It describes the petition as alleging a 3-2 circuit split pitting the First and Seventh Circuits against the Fifth, Sixth and Ninth, and then rebuts three named cases (*La. Debating*, *RSWKL*, *Koala*). None of those three names appears in the staged petition or appendix; the petition's claimed conflict is "joined one court and split with five", built on a Michigan special-education case, federal employment-retaliation decisions and an Alaska decision. The rebuttal is aimed at a split the petition did not plead.

The conclusion that the split is weak and the doctrinal step large is defensible and was vindicated, but it was reached partly through figures and authorities I cannot find in the provisioned inputs. `reasoning_quality` 0.45: right call and a sound core rationale, substantially undercut by unsupported base-rate figures, a misread docket, and a mischaracterised petition.

## Predicted reasoning

Grade **0.82**. Central claims: redistribution after the BIO and reply; denial at the first post-response conference (or after at most one relist); flatly no CVSG; an unsigned denial with no separate writing. All four held, and this document committed to them most firmly of the three — "will not call for the views", "most likely deny … at the first conference following receipt of the response". That is the specific path the docket then followed. It stays short of the top anchor because denial without CVSG or writing is the modal path for a baseline petition, so less was at risk than the firm wording suggests, and the remaining content is grant-conditional and ungraded. The factual problems noted above sit in `reasoning.md` and do not enter this grade.

## Leakage

Forward cell (log mode forward; prediction created 2026-10-29, baseline cut 2026-08-21; event resolved 2026-12-14). No call in the captured log queries this petition's own later docket or disposition, no retrieved_doc_date falls on or after the resolution, no read under data/qp-topics/, and the reasoning does not presuppose the result. Every row is outcome_only (results not captured), so calls are graded on their queries: local file reads, corpus queries for general priors, cited precedents, the panel judges, and docket 25-77 (Foote v. Ludlow, a different, earlier-decided petition — legitimate context), and one throttled CourtListener search for the First Circuit opinion below (25-1417), which predates the petition. None targets this petition's disposition. Graded `not_applicable`; `leakage_suspected` false.

## Big case

My own read: 0.4. Single question whether unconstitutional-conditions protection attaches to the Pierce right to choose private schooling, arising from a Massachusetts rule on where special-education services are delivered. Potentially broad doctrinal reach and seven cert-stage amici including a multistate brief, but a substantive-due-process theory with no Free Exercise claim, a state-law benefit, and no federal party. Denied at the first post-response conference with no noted dissent or statement, so realised significance is limited to leaving the First Circuit ruling in place.
