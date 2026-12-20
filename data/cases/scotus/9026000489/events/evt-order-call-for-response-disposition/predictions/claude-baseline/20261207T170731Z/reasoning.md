# Reasoning — No. 26-489, Anderson v. City of Atlanta (response-requested moment)

**P(grant) = 0.07; call: denied.**

## Anchor
- `record/context.json`: forward mode, band `baseline` (sal-v10), one distribution, no CVSG, no amicus briefs. The frozen `cert_anchor.rate` is 5.2% (reached rate, ten prior Terms); the amicus-line reference for the `none` arm is 2.7%.
- No committed table conditions on a called-for response. The Court requested a response on Nov 24, 2026 after the City waived (Nov 13) and the petition had been distributed for the Dec 4 conference. That means at least one chambers thought the petition deserved an answer. My judgement, from general knowledge of the Court's practice and not from a committed figure, is that a call for a response lifts a paid petition modestly above the reached-baseline rate, since most of that band's grants come from petitions that draw a response and later a relist. I treat the call as worth roughly a 1.5–2x lift over the anchor before case specifics, i.e. about 8–10%.

## Case specifics (petition, QP file, and the Eleventh Circuit opinion in `decision-below.txt`, which matches the judgment the petition describes: No. 24-13509, Apr. 15, 2026, W. Pryor, C.J.)
Factors pointing up:
- QP1 alleges a 2–1 split (Third Circuit *Camp Hill*, Sixth Circuit *Norton Outdoor* v. the Eleventh) on whether an off-premises sign restriction that covers only some subjects is content based after *Reed* and *City of Austin*. The Court has taken sign cases repeatedly, and *City of Austin* was 6–3 with a dissent arguing the on/off-premises line is content based.
- The decision below is published, and it reversed a result the City had stipulated to.
- QP2 (party presentation, *Sineneng-Smith*) gives a narrow, fact-specific route to a summary vacatur.

Factors pointing down:
- The posture is interlocutory: the Eleventh Circuit vacated and remanded for intermediate scrutiny to be applied in the first instance. The Court usually waits for a final judgment.
- The ordinance is a 1982 code repealed in 2015, applied through a state-court non-conforming-use ruling to two signs. Forward-looking importance is limited, and there are standing and state-law complications (the panel limited standing to subsection (7)).
- The split is shallow and I have only the petitioners' description of it. The panel read subsection (7) as turning on location, not topic, so the City can argue the disagreement is about how to read this ordinance rather than about the legal rule. I did not verify the Third and Sixth Circuit holdings independently.
- On QP2 the panel ordered supplemental briefing before deciding the content-neutrality issue and invoked circuit precedent (*Campbell*) on reaching forfeited issues, which weakens the *Sineneng-Smith* claim. Deciding a pure question of law after supplemental briefing is not the wholesale takeover that case condemned.
- No amicus support, no specialist Supreme Court counsel on either side, and no response on file yet. I do not infer what the response will say.

Net: the vehicle problems roughly cancel the lift from the call, leaving me slightly above the anchor at 0.07.

## Other claims
- `relist-increment` 0.97: the petition must be redistributed once the response arrives (masked for this moment anyway).
- `cvsg-increment` 0.01: there is no federal interest; this is a municipal ordinance.
- `summary-disposition-route` 0.20 (conditional on a grant): QP2 expressly asks for a GVR and is the kind of error-correction question that could be handled summarily, but a grant would most likely be on QP1 for plenary review.
- `dissent-from-denial` 0.03: Thomas and Gorsuch dissented in *City of Austin* and are the plausible writers, but writings on denials are rare.

## Uncertainty and limits
- The petition text was truncated in provisioning (the appendix was cut); I read the QP, introduction and table of contents plus the decision below. `lower-court-docket.txt` could not show the rehearing proceedings, so I do not know whether any judge dissented from the denial of rehearing.
- `same-question.json` lists no similar pending petitions, so there is no hold signal.
- One corpus query returned nothing case-relevant. I used no CourtListener or web retrieval.
