# Evaluation — codex-baseline, scotus/9026000199, evt-petition-disposition

## Outcome

Cert-stage cell (`stage: cert`, `moment: distribution`). The petition was distributed for the December 4, 2026 conference, redistributed on December 7 for the December 11 conference, and granted on December 11, 2026. The order limits the grant to the enforcement-provisions question as the petition wrote it, consolidates the case with No. 26-201, and allots one hour for argument. `outcome.json` records `granted`, route `plenary`, no CVSG, two distributions.

The segment base rate, the skill score and the claim scores are the harness's and are left unwritten here. No `vote_accuracy` (cert stage) and no `semantic_grades` (no semantic set is declared on a cert cell).

## Scores

- `correct` = 1: predicted `granted`, actual `granted`.
- `brier_score` = (0.92 − 1)² = 0.0064.
- `reasoning_quality` = 0.85.

## Reasoning

The rationale is careful about what each input can and cannot support. It states the frozen anchor, declines to re-band the petition because of the government's separate filing, and treats the statpack's relist and amicus cuts as cross-checks, noting that terminal relist buckets do not give a hazard for a further distribution. Its amicus count (two briefs, the Volokh group and Repole Stable) matches the docket.

The five grounds for the move to 0.92 are each tied to a place in the record: the question presented, the appendix opinion, the pages of the responses that concede the conflict and favour review, the related 26-201 docket, and the failed earlier GVR. It is candid that the `vided-amicus` relation is weak on its own and says what independently establishes the companion relationship. The residual risk (a grant of only the FTC petition or the Sixth Circuit vehicle) is the right one. It also states the limits of its sources: a truncated appendix, an empty CourtListener result for the Sixth Circuit citation, and web attempts that returned nothing.

Marks off: the jump from a 5% anchor to 92% is described as judgment rather than estimated, which is honest but leaves the size of the move less argued than the direction, and the document is longer than its content needs.

## Predicted reasoning

`predicted_reasoning_quality` = 0.85. Central claims: a plenary grant on the question as written, consolidated with No. 26-201 and without the added questions; one more distribution before the grant, with a decision in December or January; no summary route; no separate writing. All held. The relist forecast was slightly less committed than it could have been ("one or two additional distributions are the central forecast"), where the docket shows exactly one. The no-CVSG call held but was barely at issue. The document committed to nothing on the cross-petitions' own fate.

## Leakage

Forward cell, predicted 2026-11-10. The log has 30 calls, 28 captured. The two hosted web-search rows are unobserved; graded on their queries, both sought the 2025 *Consumers' Research* opinion, which is general precedent and not this petition. One CourtListener search targeted the Sixth Circuit reporter citation. Corpus queries were bounded at 2026-11-10 and the two legible document dates predate resolution. No `data/qp-topics/` read. `influenced_prediction` = `not_applicable`, `leakage_suspected` = false.

## Big case

My read is 0.7: a facial invalidation of an Act of Congress on private-nondelegation grounds, with an acknowledged split and a plenary grant alongside the Solicitor General's petition. The doctrinal stakes are high; the regulated industry is narrow.
