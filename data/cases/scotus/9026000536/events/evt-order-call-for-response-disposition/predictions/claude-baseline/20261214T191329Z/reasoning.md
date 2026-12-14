# Reasoning — Jester v. Get Loud Arkansas, No. 26-536 (response-requested moment)

**P(grant) = 0.34; call: denied.**

## What I read
- Snapshot `2026-12-11.json`: petition filed Oct 19, 2026; respondents waived Nov 23; one amicus brief (RNC and RITE) Nov 23; distributed Dec 2 for the Jan 8, 2027 conference; **response requested Dec 10 (due Jan 11, 2027)**. No response is on the record and I infer nothing about its content.
- `questions-presented.txt`, `petition.txt` (skimmed in full outline, key sections read), `appendix.txt` (en banc order), `decision-below.txt`, `lower-court-docket.txt`.
- `context.json`: band `state` (sal-v10), `cert_anchor.rate` 0.235, `cert_amicus_line.rate` 0.343 (arm `some`, n=201), distribution_count 1, forward mode.

## Anchor and adjustments
- Anchor: the frozen `state` band reached rate, 0.235. The amicus-arm reference is 0.343, which the prompt warns probably runs high for a weak band; I treat the pair as a 0.24–0.34 starting range.
- **Up — call for response.** Respondents waived and at least one Justice wanted a response. No committed table conditions on this; my own judgement is that it takes the petition out of the dead-list population but that most such petitions are still denied. For a state-officer petitioner this is a modest plus, not a transformation, because state petitions rarely sit on the dead list anyway.
- **Up — split and dissent.** The Eighth Circuit majority (Colloton, C.J., with Erickson) affirmed a preliminary injunction against Arkansas's wet-signature rule and said it "part[s] company" with the Fifth Circuit's reasoning in *Vote.org v. Callanen*, 89 F.4th 459, which upheld Texas's wet-signature rule under the same statute. Judge Stras dissented. The en banc order (App. E) shows five judges (Loken, Shepherd, Grasz, Stras, Kobes) would have granted rehearing — a close en banc vote, which is a meaningful cert signal. The question is a pure one of statutory construction on an election-law statute several Justices have shown interest in (the *Ritter v. Migliori* stay dissent).
- **Up — amicus.** RNC/RITE brief filed at the cert stage by experienced Supreme Court counsel.
- **Down — vehicle.** Interlocutory: review of a preliminary injunction, on a record the petition itself characterises as preliminary. The Fifth Circuit conflict is on similar but not identical facts (Texas's rule concerned faxed applications followed by a wet-signed copy), so respondents can argue the outcomes turn on differing records rather than a clean legal split. The petition frames "two three-way splits", which reads as somewhat inflated. Only one amicus brief and no multistate brief so far. Petitioners' counsel of record is a small private firm, not a state solicitor general's office.
- **Related case checked.** *RNC v. Mi Familia Vota*, No. 25-1017, was granted June 29, 2026 and argued Dec 8, 2026 (web search; corpus row confirms grant date). Its questions presented are NVRA preemption and a consent decree, not the Materiality Provision, so I do not treat it as a hold vehicle; it slightly raises my read of the Court's appetite for election-administration cases. This predates my snapshot and is ordinary forward signal.

Netting these, I land a little above the amicus-arm reference's lower neighbourhood: 0.34. I would not go to 0.5 — the interlocutory posture and factual distinguishability give a cautious Court an easy way out — nor below 0.25, given a state petitioner, an acknowledged conflict, a dissent, and five en banc votes.

## Other claims
- `relist-increment` 0.97: the petition will be redistributed once the response is in (masked on this moment anyway).
- `cvsg-increment` 0.07: a federal statute the United States enforces, so a CVSG is conceivable, but the Court seldom calls for the SG in state-official election cases with a mature split.
- `summary-disposition-route` 0.08 (given grant): no intervening decision visible that would prompt a GVR; a summary reversal of a published split-acknowledging opinion is unlikely.
- `dissent-from-denial` 0.14 (given denial): Thomas, Alito and Gorsuch have previously written on this provision; a noted dissent is plausible but not the norm.
- `order-writers`: small numbers concentrated on Thomas, Alito and Gorsuch, consistent with the above.

## Uncertainty / discounts
- I did not read the brief in opposition (none exists yet); vehicle objections I list are my own anticipation.
- I did not verify the Fifth Circuit opinion text independently; I relied on the decision below and petition for its holding.
- Retrieval surfaced two third-party tracker pages for this docket in search snippets; neither snippet carried a forecast and I opened neither.
- Corpus query used only for the required prior lookup and the 25-1017 row.
