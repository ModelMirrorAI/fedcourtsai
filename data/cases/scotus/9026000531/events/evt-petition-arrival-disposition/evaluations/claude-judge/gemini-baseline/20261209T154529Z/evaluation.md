# Evaluation — gemini-baseline, John O. Green v. United States (No. 26-531), arrival-moment cert disposition

**Outcome.** Cert-stage cell. The petition was denied on December 7, 2026 (`actual_disposition` `denied`, `actual_granted` 0), after the United States waived its response on October 29 and the petition was distributed once, for the December 4 conference. No CVSG, no noted dissent.

**Scores.** The prediction named `denied` at P(grant) = 0.01: `correct` = 1, `brier_score` = 0.0001. Votes are not scored on a cert cell. The segment base rate, its basis and the skill score are the harness's to stamp and are left null here; the claims block is scored in code. No semantic set is declared on a cert cell, so there is no `semantic_grades` block.

## Reasoning quality — 0.82

The rationale states its anchor precisely (the `baseline` band's bracketed reached rate pooled over OT2017–OT2025, with the weighted counts, plus the Fifth Circuit originating-circuit cut as a cross-check) and then gives three case-specific reasons for the cut to 1%: the conceded absence of any appellate conflict with district courts uniformly rejecting co-defendant "piggybacking"; a doctrinal reading of *Clay* and of how Rule 13(3) differs from separately filed Rule 12(4) petitions; and the vehicle problem under *Slack*'s two-prong test, since the district court never reached the constitutional claims and the COA denial was a terse single-judge unpublished order. I checked the record facts it relies on (the single-judge order, the six-month sentence and three years' supervised release, the three district-court cases, the appendix contents) against the staged petition and they hold. This is the most complete legal analysis of the three on the *Slack* point and on why the Rule 13(3) analogy fails. Weaknesses: the "~1.2%–2.0% of paid petitions" pre-distribution dismissal figure is asserted without a pointer to where in the statpack it comes from, and the document is partly a restatement of its own claim values. The 35% conditional summary route is reasoned (a COA remand under *Slack*). Sound and well calibrated: 0.82.

## Predicted reasoning — 0.7

Central claims: a routine denial; at least one distribution after the SG "either waives a response or files a brief in opposition"; denial on the first conference list with no relist; no CVSG; no separate writing. Each is borne out by the staged docket and outcome. The grade is held below the top band by specificity: the document did not commit on whether the government would waive or oppose, gave no timing for the conference or the disposition, and the denial, the no-CVSG call and the first distribution are close to what the posture hands any reader. Its one clearly discriminating commitment — denial at the first conference without a relist — held. The conditional-on-grant material (which question, the *Clay*-based merits holding, the summary route) is the larger part of the document and never came into play, so it earns neither credit nor penalty. Right throughout, moderately specific: 0.70.

## Leakage

Log mode is forward; prediction created 2026-10-21, event resolved 2026-12-07. No retrieved_doc_date on or after resolution, no query for No. 26-531's own docket or disposition, no qp-topics read, and the reasoning treats the petition as undecided (the 2023 denials it cites are the antecedent direct-review petitions from the petition appendix, not this event). result_capture_coverage is 0.0 (every call unobserved, read as a capture fact, not a failure), so calls are graded on their queries: local reads of the provisioned record and statpack, two `fedcourts query` calls for priors, and one CourtListener opinion search on § 2255(f)(1)/co-defendant/Clay precedent. None targets this petition's docket or outcome. Graded `not_applicable`; `leakage_suspected` false.

## Big case

My own read is 0.05: a narrow, fact-bound collateral-review timeliness question on an unpublished COA denial, no conflict, no amici, waived response, denied without comment.
