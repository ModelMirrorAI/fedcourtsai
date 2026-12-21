# Reasoning — P(grant) 0.85

**Mode and inputs.** Forward cell, distribution moment, no cutoff. I read the snapshot `2026-12-21.json`, the Vide companion's snapshot (`record/related/25-967.json`, relation `Vide`), `questions-presented.txt`, the Solicitor General's invited brief (QPs, the cert-worthiness and vehicle sections, conclusion), the Eakin respondents' post-CVSG supplemental brief, the relevant part of the RNC's supplemental brief, `party-letter.txt`, and `lower-court-docket.txt`. I did not read the petition, BIOs, reply, appendix or decision below in full; I relied on the SG brief's and the supplemental briefs' accounts of them, which a reader should discount accordingly.

**Anchor.** `context.json` freezes band `high` (sal-v10) with `cert_anchor.rate` 0.346 and an amicus-line reference of 0.351 (arm `some`, 501 resolved). The statpack's paid-segment CVSG cut is 29.3% granted + 6.0% GVR of 167 resolved; the relist cut at 2 and 3+ is about 37–42% grant family. These are the starting point.

**Why far above the anchor.**
- The Solicitor General's invited brief recommends granting both petitions and resolving the case this Term. No committed table splits CVSG petitions by recommendation, so the size of this step is my judgment: the Court follows a grant recommendation in a clear majority of cases, and I treat that alone as moving the number to roughly 0.75–0.8.
- The Commonwealth of Pennsylvania is itself a petitioner (25-967) defending its own statute, which was held unconstitutional by a federal court of appeals. Invalidations of state election statutes are a classic grant category.
- The Third Circuit denied rehearing en banc 7–6 with a noted dissent (lower-court docket record; the SG brief cites Judge Bove's dissent).
- The Court has shown escalating interest on its own motion: response requested after universal waivers, then a CVSG rather than a denial.
- The SG brief lays out circuit disagreement on whether Anderson-Burdick reaches mail-voting rules (Seventh Circuit against most others) and on how demanding non-severe-burden review is. Five cert-stage amicus entries, including a multistate brief.

**Why not higher.**
- *Baxter v. Philadelphia Board of Elections* is pending in the Pennsylvania Supreme Court on a state-constitutional challenge to the same date requirement. The Eakin respondents press it as a mootness risk; the Commonwealth's own supplemental brief (seen in a web-search snippet from the Court's site) asks, in the alternative, that the petition be held for Baxter. The two web searches I ran surfaced no Baxter decision as of mid-December 2026. A hold delays rather than defeats a grant, and a mooting decision could produce a Munsingwear vacatur (which counts on the grant side) as readily as a denial, but this is the main path to a non-grant.
- The SG's reformulation is aggressive (confining Anderson-Burdick to ballot access). Some Justices may think this record a poor fit for it, though the Court can simply grant on narrower questions.
- Small residual: the Court grants only the Commonwealth's petition and holds this one. The SG recommended granting both and the two have moved in lockstep, so I put this at a few percent; a held petition would in any case likely end in a grant-family disposition.

**Other claims.**
- `relist-increment` 0.42: three distributions shown. A grant off the 1/8/2027 conference ends the count; one more distribution to settle the questions, or a Baxter hold with later redistribution, raises it. The pressure to make the April sitting argues for a prompt grant.
- `cvsg-increment` 0.01: a CVSG is already on the docket, so the claim is vacuous here.
- `summary-disposition-route` 0.08 (conditional on grant): essentially the Munsingwear-after-Baxter path; the SG opposes the Coalfield Justice GVR that Pennsylvania floated.
- `dissent-from-denial` 0.55 (conditional on denial): a denial over an SG grant recommendation in a politically salient election case would likely draw a noted dissent, tempered by the chance that the denial is a quiet mootness-driven one.
- `order-writers`: low for everyone, since a plain grant carries no writing; the mass sits on the Justices likeliest to write on a denial or a hold.

**Corpus.** One `fedcourts query` for recent granted SCOTUS priors returned generic recent grants (several SG-involved); it did not move the number. A second lookup of the companion by docket number failed on a usage error and I used the provisioned related snapshot instead.

**Forecast independence / leakage.** No forecast of this case surfaced. Nothing indicated the petition has been decided.
