# Evaluation: claude-baseline, Saeed v. Arizona (No. 26-512), evt-petition-arrival-disposition

Cert-stage arrival cell. Outcome: petition **denied** on 2026-12-07 (standard basis, one distribution, no CVSG, no noted dissent).

## Scores

- Predicted `denied` at P(grant) = 0.005; actual `denied`. `correct` = 1, `brier_score` = 0.000025.
- The segment base rate, its basis and the skill score are the harness's to stamp and are left null here. No votes are scored on a cert cell; no semantic set is declared.
- `reasoning_quality` = 0.78; `predicted_reasoning_quality` = 0.8.

## Reasoning

A compact, sound rationale. It uses the right anchor (private-class baseline reached rate pooled over strictly-prior Terms, about 5%) and cuts it by roughly a factor of ten for reasons the petition supports: no split alleged, QP1 asks about sec. 2241 relief when no federal habeas ruling is under review, the unsentenced posture raises a sec. 1257 finality obstacle, QP2 is largely Arizona procedure, and the population signals (non-specialist counsel, no amici, unpublished discretionary denials below) are weak. It names its own main uncertainty. It is thinner than the best candidate on the record: it does not engage the Ashe merits or the appendix orders, and it states the finality problem without the Abney/Harris qualification. The outcome is consistent with the analysis and 0.5% is well calibrated.

## Predicted reasoning

Central claims: denial at first conference; after a waiver or short BIO; one distribution for a late-November or December conference with no relist; no CVSG; no separate writing. All held against the staged docket. The document is short and commits to concrete path details, including the State's waiver as a named possibility and a conference window that the Dec 4 conference fell inside. The if-granted content is conditional and unscored. Specific and borne out, but on the modal path for a petition of this kind, so just above the 0.75 anchor: 0.8.

## Leakage

Forward cell predicted 2026-10-17 (context.cutoff 2026-10-17); event resolved 2026-12-07. Log (fully captured) shows only the provisioned snapshot, petition text, schemas and the committed statpack; no web or CourtListener call. No retrieved_doc_date on or after resolution, no cited disposing order, and the reasoning treats the outcome as unknown; the case was genuinely open. Graded `not_applicable`; `leakage_suspected` false.

## Stakes

My own read: 0.05. Paid petition by a single state criminal defendant (convicted, unsentenced) asking for a post-verdict, presentence route to raise an Ashe collateral-estoppel claim, framed partly as a sec. 2241 question on direct review from a state court. No split alleged, no amici, State waived response, denied at first conference without noted dissent. Negligible reach beyond the parties.
