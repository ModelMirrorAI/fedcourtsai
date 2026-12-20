# Evaluation: claude-baseline, scotus/9026000424, evt-petition-arrival-disposition

Cert-stage arrival cell. Outcome: **denied** on 2026-12-07 (`actual_granted` 0), after one distribution (Nov 10, 2026, for the Dec 4 conference), with no CVSG, no response on the docket, one amicus brief (Sanctuary Belize Lot Purchasers, Oct 28), and no noted dissent.

## Scores

- Predicted `denied` at P(grant) = 0.004. `correct` = 1; `brier_score` = 0.004^2 = 1.6e-05.
- `vote_accuracy` omitted (cert stage). Segment base rate, skill and basis are left to the harness stamp; the claims block is scored in code and not here. No semantic set is declared on a cert cell.
- `reasoning_quality` = 0.85.

## Reasoning

The rationale anchors on the frozen band's class floor, then explains a large downward adjustment with case-specific facts it went and found: the Fourth Circuit matter is an original mandamus proceeding (In re Beckie Boddie) resolved by an unpublished per curiam, the underlying case is the FTC's Sanctuary Belize receivership, the petitioner is pro se, and the Solicitor General appears only as counsel for a nominal respondent. Each of those is a sound reason for a near-floor number, and the posture point (cert from a mandamus denial) is the strongest single driver and correctly identified. It is candid that it had no petition text and that the pro se discount is judgement rather than a published figure, and it labels its caption scan as illustrative rather than a computed rate.

Weaknesses: it characterizes the grievance as dissatisfaction with how the court handled her "correspondence", which undersells what the petition actually presented (a nonparty property owner's due-process and s. 13(b) questions, per the questions presented now in the record). It did flag that exact risk in its uncertainty paragraph and noted the vehicle would still be poor, which is right. It did not anticipate the amicus brief from other lot purchasers. Neither changes the soundness of the call.

## Predicted reasoning

`predicted_reasoning_quality` = 0.85.

Central claims taken: disposition and timing, the one-distribution/no-relist path, the response waiver, no CVSG, no separate writing. The document was specific where it could have been wrong: it named the month window (December 2026 or January 2027) and committed to denial at the first conference after exactly one distribution, and both held (distributed Nov 10 for Dec 4, denied Dec 7). No CVSG and no writing also held. The waiver forecast is unresolved on the staged docket, which shows no waiver entry and no response. Its account of the question as one about a claimant's correspondence was thinner than the petition's actual questions, a margin rather than a central miss. Conditional grant-route content earned nothing either way. Graded 0.85: specific and borne out, short of the top because the calls, while concrete, were the modal path for a petition of this kind and one secondary claim is unverifiable.

## Leakage

Forward cell. Log (37 calls, all captured) shows CourtListener lookups of the Fourth Circuit mandamus docket and the D. Md. receivership docket only; every legible retrieved_doc_date (2018-10-31 to 2026-05-12) predates the prediction, and the SCOTUS docket search returned nothing. No material on this petition's disposition, which did not exist until 2026-12-07. A `git status | grep -v qp-topics` call filters a status listing and opens no file under data/qp-topics/. Graded `not_applicable`; `leakage_suspected` false.

## Big case

My own read: 0.06. Pro se cert petition from an unpublished Fourth Circuit per curiam (No. 26-1130) arising out of the FTC's Sanctuary Belize receivership; the questions presented (due process for a nonparty property owner; scope of FTC Act s. 13(b) redress orders) are framed broadly and drew one amicus brief from other lot purchasers, but the vehicle is a single claimant's grievance, no response was filed, and the petition was denied at its first conference without any noted writing.
