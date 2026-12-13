# Reasoning — Theiler v. United States, No. 26-657 (cert stage, distribution moment)

**P(grant) = 0.03.** Forward cell; snapshot `2026-12-13.json`.

## What the record shows
- Paid petition from the Fifth Circuit (180 F.4th 806, rehearing denied without a poll or dissent), filed Nov 16 2026 by an experienced Supreme Court advocate (Daniel Geyser).
- The United States **waived** its response on Dec 4; the petition was distributed Dec 9 for the Jan 8, 2027 conference. One distribution, no relist, no CVSG, no amicus briefs.
- Documents read: `questions-presented.txt`, `petition.txt` (through the split section), and the docket. `appendix.txt` (the decision below) was skimmed only via the petition's description. No BIO exists. `same-question.json` lists no matching petitions.
- QP: whether a conviction must be reversed when circumstantial evidence gives equal support to guilt and innocence (the "equipoise rule"), which the en banc Fifth Circuit abandoned in *Vargas-Ocampo* (2014) and which the petition says the 1st, 6th, 7th, 8th, 10th and 11th Circuits apply.

## Anchors
- `context.json`: band `baseline`, `cert_anchor.rate` 0.052 (reached rate, prior ten Terms); `cert_amicus_line` (no amicus arm) 0.027.
- Statpack relist cut: petitions ending at a single distribution grant ~1.8% (granted+gvr, n=10,328 resolved); CVSG none ~6%.

## Adjustments
- **Down:** the government waived. The Court does not grant without a response, so a grant requires a call for response (CFR) first; absent one by the Jan 8 conference the petition is denied on Jan 11. The split is old (the Fifth Circuit's rule dates to 2014) and the Court has let it stand; the government will say the "equipoise" formulation is a gloss on *Jackson v. Virginia* with no practical difference, and that the evidence here was not in equipoise anyway — the panel listed six factors and never framed the evidence as evenly balanced, so the question may not be outcome-determinative (vehicle problem). No amici. Rehearing drew no dissent.
- **Up:** capable counsel, an at-least-colourable acknowledged conflict (*Goldesberry* footnote, 10th Cir. 2025), a clean single question, and a Justice (Gorsuch) who wrote *Lovern* applying the rule. These make a CFR plausible — I put it near 30% — but conditional on a CFR and BIO I would put a grant at only ~8–10%.
- 0.3 × ~0.09 ≈ 0.03, between the amicus-line reference (0.027) and the band anchor (0.052), which I shade below because a waived, un-relisted petition is the weaker part of the baseline band.

## Other claims
- `relist-increment` 0.30: essentially P(CFR), since a CFR produces a second distribution; a straight relist without CFR is rare.
- `cvsg-increment` 0.002: the United States is the respondent; a CVSG does not arise.
- `summary-disposition-route` 0.10 (given grant): no pending merits case on point that I know of to support a GVR hold; a small allowance for an unforeseen GVR.
- `dissent-from-denial` 0.02; order-writers small, slightly higher for Gorsuch, Sotomayor and Jackson.

## Uncertainty / where to discount me
- I did not read the full appendix opinion, so my vehicle assessment rests on the petition's own account. The CFR probability is judgment, not a published rate. One web search and one corpus query (generic granted priors, not informative) were run; no CourtListener lookup. The web search returned only background on the equipoise rule and the petition itself; no forecast or outcome surfaced.
