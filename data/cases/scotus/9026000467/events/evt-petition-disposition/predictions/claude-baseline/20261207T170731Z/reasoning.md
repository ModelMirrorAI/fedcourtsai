# Reasoning — No. 26-467, W6LS, Inc. v. Harris (cert, distribution moment, forward)

**P(grant) = 0.04; call: denied.**

## Inputs read
- Snapshot `2026-12-07.json`: paid petition from CA7 (No. 24-2056, amended opinion and rehearing denial June 5, 2026). Respondents waived; distributed Nov 4 for the Dec 4 conference; **response requested Nov 5**; response time extended to Jan 6, 2027. No amicus briefs, no CVSG. One distribution.
- `questions-presented.txt`, `petition.txt` (statement and reasons sections), `decision-below.txt` (opening; published, Kolar, J.; I saw no separate writing), `lower-court-docket.txt` (en banc reading not available; the petition itself says rehearing en banc was denied with an amended opinion adding a footnote). No brief in opposition exists yet, so my read of the opposition is inference.
- `context.json`: band `baseline` (sal-v10), `cert_anchor.rate` 0.052, amicus line (`none` arm) 0.027. `same-question.json` lists no similar petitions.

## Anchor and adjustments
- Anchor: the baseline band's reached rate, 5.2% (frozen `cert_anchor`). With no amicus brief, the harness reference line is 2.7%, which is a floor since briefs can still arrive.
- **Up:** a Justice called for a response after a waiver. That is an affirmative sign somebody read the petition; no committed table conditions on it, and my own judgement is that called-for-response petitions are granted at a rate a few times the bare paid-petition rate, but most are still denied. The QP is a clean-sounding FAA severability/delegation question (Rent-A-Center, Buckeye, Coinbase v. Suski), an area the Court revisits regularly, and the panel decided on a formation theory it raised itself via supplemental briefing.
- **Down:** (1) The decision rests on contract *formation* (mutual assent), which Rent-A-Center and Buckeye expressly reserve for courts, and applies state-law definiteness principles to an unusual contract (tribal law that did not yet exist) — fact-bound. (2) The claimed split leans on an unpublished Eleventh Circuit decision (Dunn) and general statements in other circuits; several circuits (CA2, CA3, CA4, CA7, CA9) have refused to enforce tribal-lender arbitration clauses and the Court has consistently denied lenders' petitions in this line. (3) No amicus support, and the cert-stage counsel is not a specialist Supreme Court practice. (4) The petition's first argument is partly a preservation/party-presentation complaint, which is error-correction. (5) Petitioners' second extension request was denied, a small sign of no special solicitude.
- Net: the call for a response roughly offsets the weak-vehicle features relative to the band anchor; I land slightly below the anchor at 0.04.

## Other claims
- `relist-increment` 0.97: the petition was distributed once before the response was requested; once the response is filed (due Jan 6, 2027) it will be distributed again almost as a matter of course. The residual is dismissal/withdrawal (e.g., settlement) before redistribution.
- `cvsg-increment` 0.01: private parties, state consumer statutes and the FAA; no evident federal interest.
- `summary-disposition-route` 0.20 (conditional on grant): a grant here could be a summary vacatur over the party-presentation/severability point, or a GVR if an intervening FAA decision arrives; plenary review is still likelier given a grant.
- `dissent-from-denial` 0.03: slight chance a Justice interested in FAA enforcement writes; `order-writers` numbers are kept consistent and small.

## Uncertainty / discounting
I have not seen the opposition, and I read only part of the decision below. The size of the bump from a called-for response is my judgement, not a committed base rate. The corpus query I ran was a broad structured filter and added nothing case-specific.
