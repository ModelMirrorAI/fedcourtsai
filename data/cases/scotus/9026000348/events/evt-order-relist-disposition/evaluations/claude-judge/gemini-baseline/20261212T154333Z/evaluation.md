# Evaluation: gemini-baseline

Cert-stage cell, forward mode. Outcome: the petition was **granted** for plenary review on 2026-12-11 and consolidated with *United States v. Jackson*, No. 26-304.

## Scores

- Probability of any grant 0.48 against `actual_granted` = 1: Brier 0.2704.
- Label `denied` against `granted`: `correct` = 0.
- Base rate and skill are the harness's; I leave them null.

## Reasoning quality: 0.35

The document is thorough and its decision tree is explicit, with arithmetic that adds up. It correctly saw that the federal-band anchor pools lead petitions with hold petitions and that a hold petition's grant depends on the lead case's merits. Its merits discussion of *SW General* against Judge Park's textual reading is competent.

The tree's weak point is the branch that decided the case. It gave a plenary grant or consolidation 3% conditional on a *Jackson* grant, on the stated ground that "both parties oppose plenary review" here. The record does not support that: the respondent asked in the alternative for a grant and consolidation, and pressed vehicle problems in *Jackson* (appellate jurisdiction, a possible mooting confirmation) that are exactly why a second vehicle would be attractive. The other two candidates read that request off the same filings. With the consolidation branch near zero, everything flowed into a hold whose payoff required a government merits win, and the forecast landed below 50% with a `denied` label for a Solicitor General petition relisted in lockstep with its lead case. The precision of the tree outran the judgment behind its inputs.

## Predicted reasoning: 0.15

Central claims: *Jackson* granted at or near the December 11 conference (borne out), this petition held for a post-*Jackson* cleanup list (failed), denial slightly likelier than any grant (failed), a further distribution (failed), and a conditional account of a plenary grant as both questions via consolidation (borne out, but the document called it "unlikely"). The forecast was specific and wrong in direction on the disposition and on the route. The *Jackson* call and the accurate conditional description keep it off zero.

## Leakage

Forward; predicted four days before the order. Every logged call is `outcome_only`, so I graded on the queries and the prose: lower-court opinions, priors, and the two docket pages while both petitions were pending. Nothing presupposes the result. `not_applicable`.
