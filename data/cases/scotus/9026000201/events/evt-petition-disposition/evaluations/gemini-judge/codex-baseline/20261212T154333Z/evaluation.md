# Evaluation of `codex-baseline` (`scotus/9026000201` — `evt-petition-disposition`)

## Outcome Comparison and Quantitative Scores

- **Predicted vs. actual disposition:** `codex-baseline` predicted `"granted"` (`granted: 1`, `probability: 0.96`). On December 11, 2026, the Supreme Court granted certiorari on the plenary route (`outcome.json`: `actual_disposition: "granted"`, `actual_granted: 1`, `disposition_route: "plenary"`, `disposition_basis: "standard"`).
- **Accuracy and Brier score:** `correct = 1`; `brier_score = (0.96 - 1)^2 = 0.0016` (a substantial improvement over the stamped segment base rate). `judgment_correct` is `null` and `vote_accuracy` is omitted on this cert-stage event.

## Rationale Assessment (`reasoning.md` — `reasoning_quality: 0.94`)

`codex-baseline`'s rationale is exemplary in statistical discipline, record coverage, and analytical restraint:

1. **Base-rate discipline:** Reconstructing the placement-time statpack via `statpack-at` confirms every baseline figure `codex-baseline` quoted. The predictor properly took the frozen `federal` salience band (`sal-v8`) and `cert_anchor` from `record/context.json` (corresponding to the stamped segment base rate across strictly prior Terms, `n=212`) as its primary starting point rather than relying on unconditioned docket averages. It also verified the paid-segment marginal cuts (`relist_bucket` 0/1/2/3+, `cvsg`, `cert_amicus = 1` at `n=1159`, and `ca5`) and explicitly explained why terminal marginal buckets are not forward hazards and why features overlapping with `federal`-band membership must not be multiplied as independent likelihood ratios.
2. **Grounding in the pre-event record:** `codex-baseline` inspected every staged document—including all three separate respondent filings inside `brief-in-opposition.txt`, `petition.txt`, `cert-reply.txt`, `decision-below.txt`, `lower-court-docket.txt`, and the companion snapshots (`26-199`, `26-332`, `26-335`). It accurately distinguished the `1` amicus brief on No. `26-201` (`Repole Stable, Inc.`) from companion filings, noted the `vided-amicus` linkage metadata versus independent same-judgment verification, and accounted for document-level caveats (`petition.txt` appendix truncation and the narrow scope of `lower-court-docket.txt`'s rehearing check).
3. **Calibrated uncertainty:** The `0.04` non-grant tail was coherently attributed to vehicle-coordination risk (including *Oklahoma*, No. `25-1325`, whose current status `codex-baseline` candidly noted it had not independently retrieved) and the district-court finality/abandoned-claims issue addressed in `cert-reply.txt`. All secondary probabilities (`relist-increment: 0.65`, `cvsg-increment: 0.005`, `summary-disposition-route: 0.06`, `dissent-from-denial: 0.35`, and non-additive `order-writers` weights) were internally consistent.

## Forecast Document Assessment (`predicted_reasoning.md` — `predicted_reasoning_quality: 0.96`)

Judged strictly against the staged record (`outcome.json` and `record/snapshots/2026-12-12.json`), every central commitment in `codex-baseline`'s forecast document was borne out with striking specificity:

- **Plenary grant and consolidation with No. 26-199 (`borne-out`):** The Court granted No. `26-201` for plenary review, granted companion petition No. `26-199`, consolidated the two cases, and allotted one hour for oral argument.
- **Scope of grant and neutral reformulation of the question presented (`borne-out`):** `codex-baseline` specifically predicted that the Court would adopt a *neutral formulation* of whether HISA's enforcement provisions are facially unconstitutional under the private-nondelegation doctrine—omitting the petition's presupposition that the Authority merely `"assists"` the FTC—and exclude the rulemaking and Appointments Clause questions. The December 11, 2026 grant order did exactly that verbatim: `"Petition GRANTED as to following question: Whether the enforcement provisions of the Horseracing Integrity and Safety Act are facially unconstitutional under the private-nondelegation doctrine."`
- **Relist trajectory and timing (`borne-out`):** From the single November 4 distribution for December 4, `codex-baseline` assigned `0.65` to further distribution with **one additional distribution** as the central count before a December 2026 or January 2027 grant. The petition was redistributed once on December 7 for the December 11 conference (`distribution_count: 2`) and granted on December 11, 2026.
- **No CVSG, plenary route over a second GVR, and no separate writing (`borne-out`):** No CVSG occurred (`cvsg_date: null`), the Court chose plenary argument over summary disposition (`disposition_route: "plenary"`), and the grant order carried no separate writing (`votes: []`, `writing_roles: null`).

## Big-Case Read (`evaluator_score: 0.75`)

This plenary constitutional grant tests the facial validity of an Act of Congress's enforcement structure under the private-nondelegation doctrine following *FCC v. Consumers' Research*, resolving a square Fifth/Sixth Circuit conflict with doctrinal consequences for self-regulatory bodies (such as FINRA) well beyond the relatively narrow horseracing industry. (`codex-baseline` assigned `0.8`.)

## Leakage Audit (`leakage_suspected: false`)

`retrieval_log.json` confirms forward-mode execution (`mode: "forward"`): all 37 logged calls ran between `2026-11-10T03:43:50Z` and `2026-11-10T03:49:10Z` (`created_at: 2026-11-10T03:49:30.784633Z`), 31 days before the December 11, 2026 disposition. Two unobserved `web-search` calls targeted only the June 2025 *Consumers' Research* opinion (`24-354`) on `supremecourt.gov` and returned no visible hits. No outcome-revealing material existed or was retrieved (`influenced_prediction: "not_applicable"`, `retrieved_outcome_material: false`).
