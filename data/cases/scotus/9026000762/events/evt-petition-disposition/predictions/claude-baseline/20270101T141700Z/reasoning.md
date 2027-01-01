# Reasoning

**Call: denied; P(any grant) = 0.015.**

## What I read
- Snapshot `2027-01-01.json`: paid petition from the Federal Circuit (Nos. 2025-1580, -1605), docketed Dec. 16, 2026; both respondent groups filed waivers on Dec. 18; distributed Dec. 30 for the Jan. 15, 2027 conference. No response requested, no amicus briefs, no CVSG. One distribution.
- `questions-presented.txt` and `petition.txt` (front matter, table of contents and the passages on *Neely*/*Weisgram*); `decision-below.txt` (opening and conclusion); `lower-court-docket.txt`. No brief in opposition exists (waived), so there is nothing to weigh the petition against.
- `same-question.json`: empty list, so no pending or granted petition on the same question and no hold candidate.
- `context.json`: band `baseline`, `cert_anchor.rate` 0.052, `cert_amicus_line` (arm `none`) 0.027.

## Anchor and adjustments
- The frozen anchor for the `baseline` band (reached) is about 5.2%; the no-amicus arm is about 2.7%. The statpack's relist-0 terminal bucket is 1.8% granted+GVR (n=10,431 resolved).
- I go below the amicus-line figure because of the posture: every respondent waived and the petition was distributed on the waivers. The Court almost never grants without first calling for a response, so a grant requires (a) a Justice requesting a response and then (b) a grant after full briefing. I put (a) near 8-9% and (b) conditional on (a) near 12-15%, plus a sliver for other routes: roughly 1.5%.
- Merits of the ask. The decision below (Dyk, joined by Reyna and Taranto; precedential, unanimous; rehearing en banc denied with no noted dissent) reversed denial of JMOL on trade-secret claims because the asserted secrets were generally known. QP1 is a claim that the panel misapplied the settled *Reeves* JMOL standard, alleged as a circuit conflict but really error-correction on a record; the Federal Circuit applies regional-circuit law to JMOL in non-patent issues, which weakens any claim of a Federal Circuit-specific rule. QP2 asks the Court to overrule *Neely* (1967). I checked *Weisgram v. Marley Co.*, 528 U.S. 440 (2000), on CourtListener: a unanimous Court reaffirmed that a court of appeals may direct entry of judgment as a matter of law on sufficiency grounds without violating the Seventh Amendment. The petition itself concedes it asks the Court to "revisit *Neely*". An overruling request with no split, and no amicus support, is a weak cert candidate, though its originalist framing (citing *Jarkesy*, *Erlinger*) gives it a small chance of attracting a call for a response.
- Petitioner's counsel is a capable patent-litigation firm but not a repeat Supreme Court specialist shop; no amici at the cert stage.

## Other claims
- `relist-increment` 0.09: essentially the chance a response is requested (which causes a redistribution) plus a small chance of a rescheduling.
- `cvsg-increment` 0.003: no federal interest.
- `summary-disposition-route` 0.12 (conditional on a grant): no intervening decision for a GVR; summary reversal unlikely; well below the prior-Term cert-order share of grants because the only plausible grant here is a plenary one on QP2.
- `dissent-from-denial` 0.02 and `order-writers`: small; highest for Gorsuch given his Seventh Amendment interest.

## Uncertainty
- I did not read the whole petition body or appendix; I did not verify whether the Seventh Amendment argument (QP2) was pressed below, which would matter if a response were requested. The lower-court docket record shows an en banc petition denied without noted dissent.
- My main risk is underestimating the appeal of the QP2 historical argument to one or two Justices. Even so, that mostly raises the response-request and separate-writing numbers, not the grant number.
- I know nothing about this case's outcome; forward mode, conference not yet held.
