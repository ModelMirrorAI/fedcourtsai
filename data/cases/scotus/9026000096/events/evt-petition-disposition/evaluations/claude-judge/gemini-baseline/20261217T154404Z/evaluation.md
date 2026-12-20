# Evaluation: gemini-baseline — scotus/9026000096, evt-petition-disposition

Cert-stage cell (moment: distribution). Outcome: **granted**, plenary route, on 2026-12-16 after one further distribution (conference of 12/11/2026); No. 26-109 granted and consolidated.

- Predicted `granted` at P = 0.67 → `correct` = 1, `brier_score` = 0.1089.
- `vote_accuracy` omitted (cert cell). The segment base rate, skill and claim scores are the harness's and are left unset.
- `reasoning_quality` = 0.78; `predicted_reasoning_quality` = 0.85.

## Reasoning

Right in direction (granted, P=0.67; Brier 0.1089), and like the other sub-anchor call it sits below the frozen federal-band anchor it cites. `reasoning.md` is the most thorough of the three on the legal substance: it lays out the FLPMA / 1900 Act harmonisation dispute, the express repeal of the 1926 Act, the Indian-canon argument and the SG's answer, the vehicle objections and the government's rejoinders, and the NDAA rider with its legislative status. It read the en banc dissents directly rather than through the briefs. The itemised adjustments sum correctly to the stated number, though the point values are false precision and the net-negative result under-weighted a seven-judge en banc dissent plus SG sponsorship, as the outcome suggests. Minor slips: the amicus brief is from three governors, described as 'States ... (and their Governors)'; the 'OT2016-OT2025' label on the anchor is loose (the pool is Terms strictly before 2026). The gvr mass of 0.01 in prose is thin given its own discussion of Munsingwear, but that is internally consistent with its 0.05 summary-route claim.

The candidate's base-rate figure matches the `cert_anchor` frozen in its own context, so no statpack rebuild was needed to grade its base-rate use.

## Predicted reasoning

Central claims: a further distribution in December/early January, grant on the QP as written with consolidation of the companion, and plenary rather than summary treatment at 0.95. All borne out on the docket. This document committed hardest on route (0.95 plenary) and named consolidation explicitly, both of which a reader of the pre-decision record could have called otherwise given the pending ratification rider. The relist call itself was only 55%, and the document is organised around claim probabilities rather than a flat forecast, which keeps it under the top anchor. The CVSG call is entailed by the posture and earns nothing. Conditional-on-denial content and the conditional merits ground earned neither credit nor penalty.

## Leakage

Forward cell: prediction created 2026-11-10 with one distribution on the docket; the petition was granted 2026-12-16. No retrieved_doc_date on or after resolution, no query for the disposing order, no read under data/qp-topics/, and the reasoning treats the Dec 4 conference as future. Log is outcome_only throughout (coverage 0.0, the engine's standing shape), so calls are graded on their queries: provisioned files, statpack, corpus queries for the companion docket 26-109 and recent grants, CourtListener reads of the Ninth Circuit en banc denial order (April 2026, pre-event), and one web search on the status of the NDAA rider S. 4784 s.1091(b) / 'Shoshone-Bannock' 2026. That search names the case but ran five weeks before resolution; legislative status is legitimate forward signal, and the candidate disclosed it in retrieval.md. Graded `not_applicable`; `leakage_suspected` false.

## Big case

Evaluator read 0.55: Solicitor General petition on whether FLPMA disposal/exchange authority reaches ceded Fort Hall lands despite the 1900 Act's 'only' clause; the government claims effects on millions of acres under analogous statutes (contested by the Tribes), five cert-stage amici including three Western governors, a divided Ninth Circuit, tribal usufructuary rights at stake. Granted and consolidated for argument. Significant public-lands and Indian-law statutory case, specialised rather than a top-tier national controversy.
