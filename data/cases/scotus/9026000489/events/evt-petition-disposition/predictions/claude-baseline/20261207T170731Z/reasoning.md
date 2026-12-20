# Reasoning — No. 26-489, Anderson v. City of Atlanta

**P(grant) = 0.09; call: denied.**

## What I read
- Snapshot `2026-12-07.json`: paid petition from the Eleventh Circuit, filed Oct 8 2026; the City waived (Nov 13); distributed Nov 17 for the Dec 4 conference; **response requested Nov 24** (due Dec 24, 2026). No amicus briefs, no CVSG, no BIO yet.
- `questions-presented.txt` and `petition.txt` (body read; appendix truncated by the pipeline cap).
- `decision-below.txt` (published CA11 opinion, W. Pryor, C.J., joined by Abudu and Tjoflat) — it matches the judgment the petition describes (No. 24-13509, Apr. 15 2026, 172 F.4th 1286 per the petition). `lower-court-docket.txt` adds nothing on en banc voting; the petition says rehearing en banc was denied June 10 2026, with no dissent mentioned.
- `same-question.json`: empty list — no similar pending or granted petition, so no hold theory.
- `context.json`: band `baseline`, `cert_anchor.rate` 0.052, amicus line (`none` arm) 0.027.

## Anchor and adjustments
- Anchor: 0.052 (baseline band, reached rate, prior ten Terms). The no-amicus line of 0.027 is a floor per the prompt.
- **Up — the call for a response.** The band was frozen as `baseline` and `context.response_requested` is null, yet the docket shows the Court requested a response after a waiver. At least one chambers thought the petition deserved an answer. No committed table conditions on this; my judgement (general knowledge, not a statpack figure) is that it roughly doubles a paid petition's chance, though most called-for responses still end in denial.
- **Up — the petition's substance.** QP1 claims a 3d/6th v. 11th Circuit conflict (Camp Hill, Norton) over whether an off-premises rule that covers only some subjects is content based after Reed and City of Austin. The panel resolved the point in two paragraphs while "assuming" the provision skips signs about persons, which gives the petition a real target. QP2 (party presentation, Sineneng-Smith) offers a cheap exit: the City stipulated the code was content based and appealed only on mootness. My recollection is the Court summarily reversed on party-presentation grounds in Clark v. Sweeney (2025), so that line is live; I did not verify that citation in this cell.
- **Down — vehicle.** The judgment is interlocutory (vacated and remanded for intermediate scrutiny); petitioners could still win on remand. The split is contestable: Norton turned on an express public-service exemption and Camp Hill on temporary/holiday sign categories, not on an underinclusive off-premises definition, and the City will say the 1982 definition tracks commercial advertising. The code is a repealed 1982 ordinance that matters only through a nonconforming-use clause — limited prospective importance. On QP2, the panel ordered supplemental briefing, the issue is purely legal, and courts are not bound by parties' stipulations of law, so this is a weaker party-presentation case than Sineneng-Smith. No amici; counsel is a capable Georgia firm, not a Supreme Court specialist bar.
- Net: 0.09. Roughly 0.065 plenary grant, 0.025 GVR/summary disposition on QP2.

## Other claims
- `relist-increment` 0.96: with a response called for, the petition will be redistributed once the response is in; only a withdrawal/settlement or a data quirk avoids it.
- `cvsg-increment` 0.02: municipal ordinance, no federal party; the Highway Beautification Act angle is faint.
- `summary-disposition-route` 0.25 (given a grant): the petition itself asks for a GVR in the alternative.
- `dissent-from-denial` 0.04 (given denial); Thomas (Austin dissenter) and Gorsuch are the likeliest writers, both small.

## Uncertainty
The BIO is not in yet; a strong vehicle showing (or a weak one) would move me. My read of the split's depth rests on the petition's own description of Norton and Camp Hill. Corpus query returned generic recent grants, not informative on this question; the MCP and web tools were not used.
