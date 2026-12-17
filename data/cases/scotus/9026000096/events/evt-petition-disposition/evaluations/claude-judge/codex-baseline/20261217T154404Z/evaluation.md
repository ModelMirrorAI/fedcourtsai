# Evaluation: codex-baseline — scotus/9026000096, evt-petition-disposition

Cert-stage cell (moment: distribution). Outcome: **granted**, plenary route, on 2026-12-16 after one further distribution (conference of 12/11/2026); No. 26-109 granted and consolidated.

- Predicted `granted` at P = 0.79 → `correct` = 1, `brier_score` = 0.0441.
- `vote_accuracy` omitted (cert cell). The segment base rate, skill and claim scores are the harness's and are left unset.
- `reasoning_quality` = 0.85; `predicted_reasoning_quality` = 0.8.

## Reasoning

Right in direction and the best-calibrated of the three (granted, P=0.79; Brier 0.0441), the only call above the frozen federal-band anchor. `reasoning.md` is disciplined about populations: it reproduces the anchor from the statpack (155/212), explains why the whole-docket, Ninth Circuit, relist, CVSG and amicus cuts are not substitutes or independent multipliers, and treats terminal relist rates as descriptions rather than forward hazards. It read the decision below and both sides' briefs with page cites, discounts the government's acreage claim on the Tribes' showing while still crediting the administrative uncertainty, and makes the key structural point that the pending ratification rider lowers the chance of plenary argument more than the chance of any grant. It is candid that its web checks returned nothing and that the corpus lookup was empty. Weaknesses: long, with much contract-compliance narration that adds no analysis; the justification for moving up (rather than down) from the anchor is brief relative to the space given to the headwinds; the 0.32 summary-route figure overweights enactment of a rider the reply said lacked a House counterpart.

The candidate's base-rate figure matches the `cert_anchor` frozen in its own context, so no statpack rebuild was needed to grade its base-rate use.

## Predicted reasoning

Central claims: a grant at 79% with plenary the likelier route, one or two further distributions (72%), the statutory question taken substantially as presented without the unreached alternative grounds, and coordination with the Simplot companion. All borne out: one further distribution, plenary grant on Dec 16, companion granted and consolidated. The headline and relist calls were the most confident of the three and the 'one or two' count was exact. It sits below the top because the route call was the most hedged (32% on a summary route that did not happen), 'coordinated' stops short of calling consolidation, and it says nothing on timing. The CVSG call is entailed by the posture. Conditional-on-denial content earned neither credit nor penalty.

## Leakage

Forward cell: prediction created 2026-11-10 with one distribution on the docket; the petition was granted 2026-12-16. No retrieved_doc_date on or after resolution, no query for the disposing order, no read under data/qp-topics/, and the reasoning treats the Dec 4 conference as future. Log 92% captured (37 calls): provisioned files, statpack md/json, one corpus citation lookup for two cited precedents (no rows). Three web-search rows are unobserved; their queries are general statutory text (43 U.S.C. 1702/1716, FLPMA 701(f)) and do not name the case; retrieval.md says none returned a readable response. Graded `not_applicable`; `leakage_suspected` false.

## Big case

Evaluator read 0.55: Solicitor General petition on whether FLPMA disposal/exchange authority reaches ceded Fort Hall lands despite the 1900 Act's 'only' clause; the government claims effects on millions of acres under analogous statutes (contested by the Tribes), five cert-stage amici including three Western governors, a divided Ninth Circuit, tribal usufructuary rights at stake. Granted and consolidated for argument. Significant public-lands and Indian-law statutory case, specialised rather than a top-tier national controversy.
