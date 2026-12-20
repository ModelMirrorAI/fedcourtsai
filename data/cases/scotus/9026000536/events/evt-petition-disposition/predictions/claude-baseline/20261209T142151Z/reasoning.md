# Reasoning — Jester v. Get Loud Arkansas, No. 26-536 (cert, distribution moment)

**P(any grant) = 0.30; label: denied.**

## What I read
- Snapshot `2026-12-09.json`: paid petition by Arkansas election officials (state caption class), docketed 22 Oct 2026; respondents **waived** a response on 23 Nov 2026; one cert-stage amicus brief (RNC and RITE) the same day; distributed once, for the 8 Jan 2027 conference. No CVSG, no call for a response yet.
- `questions-presented.txt` and `petition.txt`: one question — whether a wet-signature requirement on voter-registration applications violates the Materiality Provision, 52 U.S.C. § 10101(a)(2)(B). The petition claims the Eighth Circuit expressly rejected the Fifth Circuit's *Vote.org v. Callanen* (2023), which upheld a similar Texas rule, and claims two wider three-way splits (what counts as a "qualification"; the test for materiality) involving the Third, Ninth and Eleventh Circuits.
- `decision-below.txt` (matches the petition's description: 8th Cir. No. 24-2810, 31 Mar 2026, published, Judge Stras dissenting) and `lower-court-docket.txt` (rehearing en banc denied 22 May 2026, no dissent noted in the entries read). The majority does part company with *Callanen* in terms, so the conflict is real rather than asserted. No brief in opposition exists; the waiver means I have only one side's account of the vehicle.
- `same-question.json`: empty list — no pending look-alike petition, so no hold signal from it.

## Anchor and adjustments
- `context.json` band `state`, `cert_anchor.rate` 0.235 (reached rate, ten prior Terms). The frozen amicus line (`some` arm, n=201) is 0.343; I weigh it but it likely runs high, since many "some"-arm petitions drew briefs after escalating.
- **Up:** an acknowledged conflict on an essentially identical rule between two circuits; a published dissent; a State defending its own election rule; an amicus from a national party committee; several Justices have signalled interest in this statute before (the separate writing at the stay stage in *Ritter v. Migliori*, cited in the petition).
- **Down:** interlocutory posture (review of a preliminary injunction, with the Eighth Circuit resting partly on the evidentiary record about what clerks actually do); the wet-signature conflict is only 1–1, and the broader "three-way splits" look like differences in formulation more than outcome-determinative conflicts; the petition is filed by private counsel for the Board rather than by a state solicitor general's office; an unaddressed private-right-of-action question lurks (not contested below); and the Court has passed on Materiality Provision petitions in recent Terms (my recollection, not re-verified by retrieval).
- Net: a little above the band anchor, below the amicus line → 0.30.

## Related case checked
The Ninth Circuit's *Mi Familia Vota v. Fontes*, which the petition cites for its materiality holding, is before the Court (No. 25-1017, granted 29 June 2026, argued 8 Dec 2026 — corpus row and web search). The questions granted there, as reported, concern the NVRA and a consent decree, not the Materiality Provision, so I do not treat this petition as a likely hold-and-GVR candidate. That is why `summary-disposition-route` is low (0.07). I did not read the granted QPs in full text, so discount that somewhat; the companion dockets 25-1019 and 25-1022 show no disposition in the corpus.

## Other claims
- `relist-increment` 0.82: a response waiver on a state petition with an acknowledged split, a dissent and an amicus is the classic set-up for a call for a response, after which the petition is necessarily redistributed. The residual is a straight denial on the January order list.
- `cvsg-increment` 0.10: the statute is federally enforced and the United States appeared as amicus below, but the Court rarely invites the SG where a State petitions against private plaintiffs on a split it can assess itself.
- `dissent-from-denial` 0.15 (conditional on denial): Justices Thomas, Alito and Gorsuch are the plausible writers; `order-writers` reflects that and is kept consistent.

## Uncertainty
Biggest unknown is the brief in opposition I expect to be called for: whether the Board's fraud-evidence showing makes this fact-bound, and whether Arkansas law has changed since the injunction. Retrieval was light (two corpus queries plus companion lookups, three web searches); no CourtListener MCP call was needed because the decision below was provisioned. One web snippet showed a third-party site's retrospective cert estimate for a *different* case (25-1017); it is not a forecast of this case and played no role.
