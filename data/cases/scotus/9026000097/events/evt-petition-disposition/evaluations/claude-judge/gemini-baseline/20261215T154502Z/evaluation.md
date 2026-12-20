# Evaluation: gemini-baseline — scotus/9026000097, evt-petition-disposition

Cert-stage cell, forward mode. Outcome: **denied** on 2026-12-14, after a call for a response, a brief in opposition, a reply and a second distribution; no noted dissent.

## Scores

- `correct` = 1: predicted `denied`, outcome `denied`.
- `brier_score` = (0.015 − 0)² = 0.000225.
- The segment base rate, skill score and claim scores are the harness's and are left unset.

## Reasoning quality: 0.2

The label is right and the probability was the lowest staged, but the analysis reached it from a record that does not match the docket.

- **The procedural premise is wrong.** The reasoning says respondents waived on September 24, the petition was distributed October 7 for an October 23 conference, and no response was requested — and calls the missing call for a response "decisive". The docket shows the waiver filed August 13, distribution August 19 for the September 28 conference, and **"Response Requested" on August 20**, with the response deadline then extended to November 10. Those entries all predate the prediction (2026-10-26). The document's main capping factor was therefore the opposite of the fact.
- **Lower-court details are wrong.** It cites the decision below as 168 F.4th 255 (Feb. 20, 2026), by Barron, Lynch and Kayatta. The petition and appendix give 171 F.4th 69, decided March 20, 2026, before Gelpí, Thompson and Montecalvo.
- **Base-rate figures do not match the build it ran against.** I rebuilt the statpack in force at its run (`statpack-at`, build eb6830084a18, the only candidate build). The per-Term baseline figures it quotes (for example OT2025 "1.0% (14/1,467)") appear in neither the terminal nor the reached column of that table, and the roughly 0.9% anchor is a terminal-style rate; a cell with a frozen band is placed against the risk-set ("reached") figure, which runs several times higher.
- **What holds up.** The doctrinal sketch — no square conflict on the Pierce question, the subsidy/penalty line from Maher and Harris, the absence of a Free Exercise claim — is a fair account of why the petition was weak, and the mechanical claims are internally consistent.

A low number was the right call, but it was calibrated on a mistaken belief that the Court had shown no interest. With the call for a response correctly read, this reasoning gives no account of why the probability should still be 1.5%.

## Predicted reasoning: 0.3

Central claims, in the order the document weights them: (1) denial without comment — borne out; (2) denial at or shortly after the first conference, on a waiver with no call for a response, which the document names "the most decisive institutional indicator" — not borne out, since the Court had already requested a response and denied only after full briefing on December 14; (3) a further distribution unlikely (about 22%) — not borne out, a second distribution followed on November 24; (4) no CVSG — borne out; (5) no noted writing on denial — borne out.

The direction is right and two secondary calls held, but the specific procedural path the document committed to failed, and it failed on the claim the document itself treated as central. That places it just above the 0.25 anchor.

## Leakage

Forward cell; the case was open when predicted. Every logged call is `unobserved`, so I graded the queries: provisioned files, statpack and docs, one corpus query for this docket number, two CourtListener opinion searches for the decision below. Nothing reaches the December disposition and the prose treats the case as pending. `influenced_prediction` = `not_applicable`.

## Big case

My own read is 0.4: a doctrinally significant question with amicus support from 14 States, but a narrow concrete dispute, denied without comment.
