# Evaluation — claude-baseline, John O. Green v. United States (No. 26-531), arrival-moment cert disposition

**Outcome.** Cert-stage cell. The petition was denied on December 7, 2026 (`actual_disposition` `denied`, `actual_granted` 0), after the United States waived its response on October 29 and the petition was distributed once, for the December 4 conference. No CVSG, no noted dissent.

**Scores.** The prediction named `denied` at P(grant) = 0.01: `correct` = 1, `brier_score` = 0.0001. Votes are not scored on a cert cell. The segment base rate, its basis and the skill score are the harness's to stamp and are left null here; the claims block is scored in code. No semantic set is declared on a cert cell, so there is no `semantic_grades` block.

## Reasoning quality — 0.82

The rationale anchors on the frozen `baseline` band's bracketed reached rate pooled over Terms strictly before 2026 (it excludes its own Term), then explains a cut to 1% on features it read from the petition itself: review of an unpublished COA denial in a time-barred § 2255 case, the petition's own concession that the question "has not yet arisen" in these "narrow circumstances" with only district-court authority (all against it in the analogous posture), *Clay* tying finality to the defendant's own cert denial, and a fact-bound, one-person dispute. I checked those against the staged petition text and they are accurate. The residual 1% is tied to a named mechanism (an SG confession of error leading to a GVR), which also explains the conditional summary-route figure, so the numbers cohere. It is candid about limits: no BIO, § 2255 filing date not verified but inferred from the district case number. The only soft spots are small: the Rule 13(3) argument is dismissed mostly by "no lower court is divided" rather than on its merits, and the *Slack* two-prong COA obstacle is not discussed. Compact, accurate, well calibrated given the outcome: 0.82.

## Predicted reasoning — 0.85

Central claims: denial; an SG waiver with no call for a response; a single conference in late 2026/early 2027 with denial there and no relist; no CVSG; no separate writing. All were borne out by the staged docket (waiver Oct 29, distributed Nov 4 for the Dec 4 conference, denied Dec 7, no noted dissent). The denial itself and the no-CVSG call carry little discriminating content for a baseline-band petition against the United States, so they do not earn the top on their own. What lifts the document is that it committed to the procedural path a reader could have got wrong: it said outright that the government would waive (rather than hedging between waiver and a brief in opposition) and that the denial would come at the first conference. The conditional-on-grant content (QP 1, summary route) never came into play and earns neither credit nor penalty. Specific and fully borne out, though on a routine path: 0.85.

## Leakage

Log mode is forward; prediction created 2026-10-21, event resolved 2026-12-07. No retrieved_doc_date on or after resolution, no query for No. 26-531's own docket or disposition, no qp-topics read, and the reasoning treats the petition as undecided (the 2023 denials it cites are the antecedent direct-review petitions from the petition appendix, not this event). All 8 calls captured: local shell/file reads of the provisioned record and statpack only; no MCP or web retrieval. Graded `not_applicable`; `leakage_suspected` false.

## Big case

My own read is 0.05: a narrow, fact-bound collateral-review timeliness question on an unpublished COA denial, no conflict, no amici, waived response, denied without comment.
