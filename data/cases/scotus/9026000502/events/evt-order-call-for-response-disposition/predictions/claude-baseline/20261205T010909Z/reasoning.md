# Reasoning — P(grant) = 0.05

**Inputs read.** Snapshot `2026-12-02.json`, `context.json` (forward mode, band `baseline`, sal-v10, `cert_anchor.rate` 0.0518, amicus line 0.027 for the no-amicus arm), `questions-presented.txt` and `petition.txt` (OCR-derived; I rely on it for the argument only, not for figures). No brief in opposition exists yet: both respondents (the State and the child's counsel) waived, and the Court requested a response on December 1, 2026, due December 31. `same-question.json` lists no similar petitions.

**Anchor.** The frozen band anchor is about 5.2% (baseline band, reached rate, prior ten Terms). The statpack's band table is headed sal-v9 while my context says sal-v10; I use the frozen `cert_anchor` rather than the table and note the heading mismatch in `flags.json`. The no-amicus reference line is 2.7%.

**Adjustment up: the call for a response.** A response request after a waiver means at least one chambers wants the petition answered, and a petition cannot be granted without one. No committed table conditions on it; from general knowledge, paid petitions with a called-for response are granted at a rate several times the overall paid rate, but still mostly denied. On its own this would move me to roughly 7–9%.

**Adjustment down: the petition itself.**
- The petition concedes there is no split on QP 1: its own heading says the lower courts are uniform "because none has asked the question". It argues conflict with this Court's penalty cases (Garrity, Spevack, Turley, Cunningham) and a too-broad reading of Baxter v. Palmigiano, which is an error-correction pitch.
- The decision below is an unpublished Oklahoma Court of Civil Appeals opinion; the state supreme court denied review (one dissent noted).
- The posture is messy: a termination motion is pending, the criminal prosecution is pending, the record is partly sealed, and the adverse inference may not have been outcome-determinative given other evidence. A response can easily raise harmlessness and preservation.
- Justice Gorsuch denied the linked stay application (26A715) alone, without referral, three days after it was filed. That is a weak negative signal about how one Justice views the urgency, though the stay standard differs.
- No amici, non-specialist counsel.

**What keeps it from being lower.** QP 2 asserts a conceded total absence of notice of the emergency custody hearing, which is the kind of plain error on parental rights that occasionally draws a summary disposition; and someone did ask for a response within a week of the second distribution.

Net: 0.05, essentially the band anchor — the response request and the weak-vehicle features roughly cancel. 

**Other claims.** `relist-increment` 0.97: a further distribution after the response is nearly automatic (the harness masks this claim on this moment). `cvsg-increment` 0.01. `summary-disposition-route` 0.35 conditional on a grant, because the notice question fits a summary vacatur better than argument. `dissent-from-denial` 0.03; `order-writers` kept consistent with it at small per-Justice values.

**Uncertainties and discounts.** I have not seen the opinion below beyond the petition's description, and the response does not exist yet. `context.json` records `distribution_count: 1` while the docket shows two DISTRIBUTED entries (10/9 and 12/11 conferences); I take the frozen value as the harness's and do not re-derive the band. The corpus query I ran returned generic granted priors that did not bear on this case; I did not use the CourtListener MCP server.
