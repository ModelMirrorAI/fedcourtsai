# Evaluation: gemini-baseline, scotus/9526000857, evt-motion-disposition

Outcome: `denied` by Justice Jackson alone on 2026-12-18 (`interim_reading` denied, `interim_granted` 0); no response requested, no referral, no amicus brief, no writing.

This is an **interim** cell. It is scored on the outcome's finer reading: `interim_granted` = 0. The segment baseline and the skill score are the harness's to stamp; I wrote neither, and `base_rate_basis` is left null. No votes are scored on this stage and no semantic set is declared.

## Scores

- `correct` = 1: predicted `denied`, which is on the ungranted side with `interim_granted` = 0.
- `brier_score` = (0.003 - 0)^2 = 0.000009.
- `reasoning_quality` = 0.85.
- `predicted_reasoning_quality` = 0.75.

## Reasoning

The rationale reproduces the interim pool arithmetic (156/1,337) and the private/unmarked cell (63/906) correctly, declines the cert band as the stage requires, and then gives four well-organised reasons for the cut to 0.3%: the unescalated pro se posture, the adequate-and-independent state procedural ground (Mass. R. A. P. 13 service), the untenable superintendence ask (a state court asked to vacate federal decisions), and the vehicle mismatch that turns the request into an original injunction requiring an indisputably clear right. Each is a correct statement of the governing doctrine and fits the record; the distinction of *Boddie* and *Caperton*, with *Kras* and *Ortwein* as limits, is apt. It verified the judgment below and the prior federal suit independently and handled the OCR and date-stamp oddities with care, correctly reading them as docketing lag. The escalation numbers are each argued, and the 3% referral figure is decomposed.

Weaknesses: the document is long and partly restates its own JSON; a few supporting figures (for example the 36.4% grant rate at the response-request cut) are quoted from the statpack and I did not re-derive them, though they carry little weight in the result. The bare single-Justice denial matches the analysis.

## Predicted reasoning

The forecast commits rung by rung: no response, no referral (Jackson alone under Rule 22), no amicus, a one-line denial with no writing. All four held, and they are the document's central claims.

It also committed to timing, "several days to two weeks of docketing". On the docket's face the denial came 27 days after the Nov 21 entry, so that secondary claim failed. It would hold only if measured from the apparent Dec 14 posting, which is not the reference the document uses.

The conditional section on the stay standard and the grounds cannot be tested against an order that gives no reasons, and earns neither credit nor penalty. Central claims specific and borne out, one secondary claim failed: 0.75.

## Leakage

Forward cell (log mode `forward`; prediction created 2026-12-15, event resolved 2026-12-18). I scanned the retrieval log and prose for this application's own disposition: no `retrieved_doc_date` on or after 2026-12-18, no query for the 26A857 docket or its disposing order, and the reasoning treats the application as pending. Lookups were the committed statpack, era-scoped corpus queries (returning unrelated OT2026 rows decided on or before 2026-12-14), and CourtListener searches for the SJC opinion below and the applicant's earlier D. Mass. suit (terminated 2025-02-20). All call rows are `outcome_only`, so they are graded on their queries; none targets the 26A857 docket or its disposition. The candidate's own note that the application appendix carries an 11/30/2026 printout footer and a 2026-12-14 posting stamp describes paper-docketing lag, earlier than the resolution, read from provisioned input. Graded `not_applicable`; `leakage_suspected` false.

## Big case

My own read is 0.02: an individual pro se application with no reach beyond the applicant, disposed of in a single unexplained line.
