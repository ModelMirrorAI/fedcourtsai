# Reasoning: scotus/9026000521, evt-petition-disposition (cert, moment: distribution, forward)

**P(grant) = 0.012.**

## Inputs read
Snapshot `2026-12-06.json`; `context.json` (band `baseline`, sal-v10, 1 distribution, no CVSG, 0 cert-stage amicus briefs, paid); `questions-presented.txt`; the petition (front matter, jurisdiction statement, structure); the brief in opposition (table of contents, Part IV vehicle section, and the conflict discussion); the cert reply (front matter, introduction). `same-question.json` lists no matching petitions. No `related/`, no decision-below file.

## Anchor
- `cert_anchor.rate` = 5.18% (baseline band, reached, 10 prior Terms). The table's baseline reached column for OT2017-2025 is 4.2%-6.0%.
- `cert_amicus_line` (arm `none`, n=10,350 resolved) = 2.69%. This is the better-conditioned reference: the petition has no amicus support, and with the reply filed and the case distributed, new cert-stage amici are now very unlikely, so the "floor" caveat hardly applies.
- Statpack cuts: amicus count 0 -> granted 1.9% + gvr 1.8% (n=11,215 resolved); relist bucket 0 -> granted 1.3% + gvr 0.5% (n=10,328 resolved), the latter being a terminal-count figure that understates a live petition's prospects.

## Adjustments (down, to about 1.2%)
1. **Posture.** The order under review is the California Court of Appeal's unreported summary denial of a petition for a writ of mandate, followed by the California Supreme Court's unexplained denial of review. There is no reasoned, precedential appellate opinion. The BIO does not contest section 1257 jurisdiction (Cox Broadcasting / Shaffer) but presses the summary posture as a prudential vehicle problem, which is the kind of argument the Court routinely credits.
2. **Weak split showing.** The petition's own framing is that Walden "requires" a threshold step and that courts "disagree" when they begin with the product's path; the BIO says no court has adopted or rejected the proposed sequencing rule, so the petition seeks a new rule rather than resolution of a square conflict. The Court has left the Asahi/Nicastro stream-of-commerce question alone for years despite repeated petitions.
3. **Fact-bound record.** The BIO says the lower courts relied on contract terms (filed under seal, not in the petition appendix) containing forum-directed undertakings, and that the petition's narrative rests on a declaration the trial court struck. A sealed, contested record makes the case unattractive. I did not see the sealed material; I take the BIO's characterization as an advocate's but note the reply does not, from what I read, deny that the contracts are absent from the appendix.
4. **Uniform results in parallel cases.** Several other writ panels and courts rejected the same petitioner's argument on the same contracts, which suggests fact-bound application rather than confusion.
5. **No amicus support, no CVSG prospect, no federal party.** Counsel is competent but not a repeat-player Supreme Court boutique signal.
6. **GVR channel is nearly closed:** I know of no pending merits case on stream-of-commerce jurisdiction that would support a hold. I did not search for one; that is a residual uncertainty and is most of what keeps the number above 1%.

Offsetting slightly: a real response and reply were filed (the respondent did not waive), the question is a recognized open doctrinal issue, and it recurs for this petitioner.

## Other claims
- `relist-increment` 0.04: baseline petitions at a first conference are rarely distributed again; this allows for a reschedule, a hold, or a true relist.
- `cvsg-increment` 0.002: no federal interest.
- `summary-disposition-route` 0.20 (conditional on grant): absent an intervening decision a GVR is unlikely, though across grants in the baseline population the cert-order share is material, so I do not go lower.
- `dissent-from-denial` 0.012 and `order-writers`: writings on a denial like this are rare; marginally more weight on the Justices who have written on personal jurisdiction (Gorsuch, Alito, Thomas).

## Where to discount me
I skimmed rather than read every page of the 70-page BIO and the petition body. I did not use CourtListener or web retrieval; the forecast rests on the provisioned documents and the statpack. The BIO cites an earlier petition, Audi AG v. L.W., No. 25-349, raising a related question; I did not look up its disposition.
