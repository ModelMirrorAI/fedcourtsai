# Evaluation: gemini-baseline, scotus/9026000103, evt-petition-disposition

Cert-stage cell (`stage: cert`, `moment: distribution`), graded blind from the staged alias.

Outcome: `Petition DENIED` on the 2026-12-07 order list, after a single distribution (for the 12/4/2026 conference), with no relist, no CVSG, and no noted dissent or separate writing.

## Scores

- Predicted `denied` at P(grant) = 0.015; actual `denied` (`actual_granted` = 0). `correct` = 1.
- `brier_score` = (0.015 - 0)^2 = 0.000225.
- `vote_accuracy` omitted (cert cell). `segment_base_rate`, `brier_skill_score`, `base_rate_basis` and `claim_scores` are left to the harness stamp; no `semantic_grades` block (none is declared on a cert cell).

## Reasoning (`reasoning_quality` = 0.85)

The strongest of the three rationales on the record itself. It anchors on the frozen risk-set rate and the no-amicus reference, explains why the no-amicus figure is close to final here (already distributed, none filed), and then works the petition against the brief in opposition point by point: Rife and Davila-Mendoza and Weingarten each distinguished with pin cites, the stipulated-judgment/Microsoft v. Baker finality problem traced to the district court's own supplemental-briefing order in the appendix, the statutory framing, and the alternative Article I powers. It also identifies correctly that the Thomas/Gorsuch hook raises the chance of a relist or writing more than the chance of four votes. That analysis is sound given a first-conference denial without comment. Marks off: a few assertions go beyond what the record shows or what it verified (the petitioner having 'waived' a reply when the same document later concedes one could still arrive; the inference from Judge Katsas not writing separately; 'zero-amicus baseline petitions ... relist at roughly half that rate' is asserted, not sourced; the Rule 37.2 timing is stated loosely), and the 18% conditional summary-route figure rests on a speculative Baker vacatur path. Its 1.5% was the lowest and best-scoring probability. I did not rebuild the statpack it was placed against and do not mark any of its quoted base-rate figures wrong.

## Predicted reasoning (`predicted_reasoning_quality` = 0.8)

Central claims: denial on the order list right after the December 4 conference with no relist; no CVSG; no separate writing. All three were borne out by the docket and outcome.json. The document committed to the timing and route (first-conference denial, routine order list, unsigned) rather than only to 'denied', which is what lifts it above a generic forecast. The grant-conditional paragraph (question taken, Baker threshold issue, plenary review, likely affirmance) is unresolved and earns nothing either way. It stays below the top anchor because a first-conference unsigned denial of a baseline paid petition is the default path; a competent reader would rarely have called it otherwise.

## Leakage

Forward cell (context.mode and the log's mode both `forward`, cutoff null): prediction written 2026-11-18, event resolved 2026-12-07. Every call is `outcome_only` (coverage 0.0), so graded on queries: reads of the provisioned record, statpack and amicus-line metrics, generic corpus queries, and CourtListener searches for Foreign Commerce Clause authorities (Baston, Rife, Davila-Mendoza, Corrigan Clay) plus docket-entry pulls for one CourtListener docket (apparently the court-of-appeals docket found by its number 24-5218). None targets a disposition of this petition, none could have returned one three weeks before it existed, and the reasoning nowhere presupposes the result. Not a mis-provisioned decided case. Graded `not_applicable`, `leakage_suspected` false.

## Big case

My own read is 0.3: A genuinely open doctrinal question (whether the Foreign Commerce Clause reaches wholly foreign commerce that merely affects the United States, as raised in Justice Thomas's Baston dissent) in a roughly $50M in rem forfeiture of sanctioned Iranian oil. But the petition drew no cert-stage amicus, came on a stipulated-judgment posture with a contested finality question, and was denied at first conference with no relist and no separate writing, so the case itself left no mark; stakes are those of a notable-but-ordinary paid petition against the United States.
