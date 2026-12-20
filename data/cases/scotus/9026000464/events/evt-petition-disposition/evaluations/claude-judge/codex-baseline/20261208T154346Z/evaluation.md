# Evaluation — codex-baseline, scotus/9026000464, evt-petition-disposition

**Cell.** Cert stage, distribution moment. *Hamp's Construction, LLC v. Telle*, No. 26-464. Outcome: petition **denied** on 2026-12-07 after a single distribution for the December 4 conference; no call for a response, no CVSG, no noted dissent.

**Scores.** Predicted `denied` at P(grant) = 0.006 → `correct` = 1, `brier_score` = 0.000036. The segment base rate, its basis and the Brier skill score are the harness's to stamp and are left null here. No `vote_accuracy` (cert cell) and no `semantic_grades` (no semantic set is declared off a merits event). The claims block is scored in code and is not graded here.

## Reasoning (`reasoning_quality` = 0.85)

The rationale is the most carefully verified of the three. It starts from the frozen reached-band anchor and the no-amicus reference, states clearly why the terminal buckets are not forward transition probabilities and why the correlated cuts are not multiplied, and discounts its own corpus query because it selected on denials. The case-specific move below the anchor rests on a reading of the decision below itself (the panel expressly disclaimed a bright-line distance rule, relied on west-bank soil differences and the contractor's own expert, and held the traffic-drawing and omitted-boring arguments forfeited), cross-checked against the appendix (the Board treated the defective-specification theory as abandoned) and against *H.B. Mac* through CourtListener. That is the right diagnosis: a petition whose questions presented describe a categorical rule the opinion did not adopt, with preservation defects, a waiver and no amici. It is also careful about what it does not know — it declines to infer from a two-entry lower-court docket summary that rehearing was never sought. The 0.6% figure is a judgment rather than a derivation, and the step from "below the 2.68% reference" to 0.6% is asserted more than quantified, which is the main thing holding the grade short of the top.

## Predicted reasoning (`predicted_reasoning_quality` = 0.7)

Central claims: denial after the December 4 conference on the next order list, no further distribution, no CVSG, no separate writing. All four are borne out by the docket and the outcome. The conditional content (which questions, plenary versus summary) rests on a grant that did not happen and earns nothing either way. The document is specific on timing and count but slightly less committed than it could have been: it says "likely on the next regular order list" without naming the date and does not commit on whether a response would be called for, folding that into the 6.5% redistribution figure. Everything it committed to held, but a first-conference denial of a waived, amicus-less petition is the modal path, so the forecast called little that a competent reader would have called otherwise. That places it between the 0.5 and 0.75 anchors, nearer the latter: 0.7.

## Leakage

Forward cell run 2026-11-15, three weeks before the 2026-12-07 denial. Log (93% captured) shows provisioned files, statpack, one corpus query (latest doc date 2026-06-03), a CourtListener lookup of H.B. Mac (1998), and two general-law web requests (Rule 10; unobserved results, graded on query — not case-specific). Nothing dated on or after resolution; reasoning does not presuppose the outcome. Graded `not_applicable`; `leakage_suspected` = false.

## Big case

My own read is 0.06: a fact-bound federal construction-contract dispute of about $4M, denied without a response or any writing; limited sectoral interest only.
