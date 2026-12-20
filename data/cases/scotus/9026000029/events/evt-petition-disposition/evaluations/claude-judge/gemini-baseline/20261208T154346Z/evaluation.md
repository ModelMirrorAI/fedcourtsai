# Evaluation — gemini-baseline, scotus/9026000029, evt-petition-disposition

Cert-stage cell (distribution moment). Outcome: **denied** on 2026-12-07 after a
second distribution (conference of 12/4/2026); no CVSG, no noted dissent;
Justice Alito took no part.

- Predicted `denied` at P(grant) = 0.025 → `correct` = 1, `brier_score` = 0.000625.
- The segment base rate and skill are the harness's to stamp; none is quoted here.
- No vote accuracy (cert stage) and no semantic grades (no set declared on a cert cell).

## Reasoning quality — 0.4

The call (denied) was right and the probability, 0.025, was the best-calibrated of the three. But the number rests on a docket state the record does not show. The document says respondents waived a response on October 9, that the petition was first distributed October 28 for a November 13 conference, and that no response had been called for; its leading downward factor is that waiver. The docket staged in my record shows the opposite, all dated before this candidate's snapshot: distribution August 19 for the September 28 conference, "Response Requested" on September 1, and an extension to October 30. The candidate's own frozen snapshot is not staged for me, so I cannot see what it was handed, but these entries pre-date its snapshot date and its frozen context matches the docket's one distribution. It also names one amicus brief where the docket carries four filings. A called-for response is the most informative pre-decision signal on this docket and the reasoning inverts it, so the low number was reached partly by a wrong premise that happened to point the right way.

What is good is real: the vehicle analysis is the most detailed of the three and anticipates the brief in opposition closely — the sworn Illinois principal-place-of-business filing, the Catalent packaging contract, the dual independent grounds, the interlocutory posture and the *Cox* fourth-category problem all appear in the BIO. The base-rate section pools only two prior Terms where the anchor calls for all strictly prior ones, a minor point. Strong legal analysis, materially wrong on the procedural facts it was given: 0.4.

## Predicted reasoning — 0.35

Central claims: denial; denial at the first distribution after a November 13 conference with no response called for; only an 11% chance of any further distribution; no CVSG; no separate writing. The disposition, the CVSG call and the no-writing call held. The procedural path — which the document leads with and gives the most weight — failed: a response had already been requested, a brief in opposition and reply were filed, and the petition was distributed a second time for the December 4 conference before denial. The specific part of the forecast is the part that failed, and what held is close to the generic denial shape; the if-granted scope discussion is conditional and earns nothing either way. Between the 0.25 and 0.5 anchors: 0.35.

## Leakage

Forward cell; prediction run 2026-10-29/30, event resolved 2026-12-07. Retrieval log shows only provisioned record, statpack, corpus queries and older precedent lookups; no retrieved_doc_date on or after resolution and no query for this petition's disposition. Reasoning treats the outcome as open. All rows are outcome_only (results not captured), so graded on queries: two CourtListener opinion searches for the decision below and a related district-court case, and three generic corpus queries; none reaches for this petition's disposition. Graded `not_applicable`; `leakage_suspected` false.

## Big case — 0.4

Due-process personal-jurisdiction limits (general jurisdiction at a former headquarters; specific jurisdiction over non-resident plaintiffs) in a large coordinated infant-formula mass tort in Illinois state court. Real commercial stakes, four cert-stage amicus filings and a call for a response, but an interlocutory, error-correction petition from an intermediate state court applying settled doctrine; denied without noted dissent (Justice Alito not participating), so it leaves no national rule.
