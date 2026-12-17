# Evaluation: claude-baseline — scotus/9026000096, evt-petition-disposition

Cert-stage cell (moment: distribution). Outcome: **granted**, plenary route, on 2026-12-16 after one further distribution (conference of 12/11/2026); No. 26-109 granted and consolidated.

- Predicted `granted` at P = 0.66 → `correct` = 1, `brier_score` = 0.1156.
- `vote_accuracy` omitted (cert cell). The segment base rate, skill and claim scores are the harness's and are left unset.
- `reasoning_quality` = 0.72; `predicted_reasoning_quality` = 0.82.

## Reasoning

The call was right in direction (granted, P=0.66; Brier 0.1156) but landed below the frozen federal-band anchor the candidate itself cited, so it will not show skill over the stamped segment base rate. The analysis in `reasoning.md` is compact and sound: it identifies the SG's selectivity as the driver of the anchor, lists the real headwinds (no split, interlocutory posture, unreached alternative FLPMA/NEPA holdings, the pending NDAA rider), and correctly sees that the legislation cuts both ways on the binary because a Munsingwear vacatur still counts as a grant. Its weaknesses: it admits not reading the decision below and relying on the petition's account; the downward net adjustment is asserted rather than weighed (the up-factors it lists are at least as strong as the down-factors, and the outcome suggests the headwinds were over-weighted); and the Gorsuch aside is speculative. Honest about its uncertainty and about making no web check of the NDAA.

The candidate's base-rate figure matches the `cert_anchor` frozen in its own context, so no statpack rebuild was needed to grade its base-rate use.

## Predicted reasoning

Central claims: grant in plenary form, a further distribution before action, QP as written with consolidation of 26-96 and 26-109, no summary route. All four were borne out by the docket (redistributed for the Dec 11 conference, granted Dec 16, consolidated, argument time allotted). The consolidation and December-or-January timing calls are specific and could have gone otherwise. What holds it short of the top: the headline was hedged at two in three with a live GVR alternative, the relist call was only 'more likely than not', and its stated mechanism (waiting out the NDAA) cannot be checked on the record. Conditional content (dissent from denial, merits ground) earned neither credit nor penalty.

## Leakage

Forward cell: prediction created 2026-11-10 with one distribution on the docket; the petition was granted 2026-12-16. No retrieved_doc_date on or after resolution, no query for the disposing order, no read under data/qp-topics/, and the reasoning treats the Dec 4 conference as future. Log fully captured (16 calls): provisioned files, statpack, two corpus queries for recent granted rows as a sanity check; no web or CourtListener calls. Graded `not_applicable`; `leakage_suspected` false.

## Big case

Evaluator read 0.55: Solicitor General petition on whether FLPMA disposal/exchange authority reaches ceded Fort Hall lands despite the 1900 Act's 'only' clause; the government claims effects on millions of acres under analogous statutes (contested by the Tribes), five cert-stage amici including three Western governors, a divided Ninth Circuit, tribal usufructuary rights at stake. Granted and consolidated for argument. Significant public-lands and Indian-law statutory case, specialised rather than a top-tier national controversy.
