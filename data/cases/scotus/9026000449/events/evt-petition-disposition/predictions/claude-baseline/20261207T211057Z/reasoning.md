# Reasoning for my numbers

**P(any grant) = 0.30; call: denied.**

## What I read
- Snapshot `2026-12-07.json`: paid petition, pro se petitioner, from the Florida Second DCA (per curiam affirmance without opinion, June 3, 2026; rehearing denied June 26). Supplemental brief filed Nov 2; distributed Nov 17 for the Dec 4 conference; **response requested Nov 19** (due Dec 21). Respondent had not responded before that.
- `questions-presented.txt`, `petition.txt` (front matter, introduction, statement), `supplemental-brief.txt` (in full), and the opening of `appendix.txt` (the PCA and the order list). No brief in opposition exists yet. I did not read the whole appendix.
- `context.json`: forward mode, band `baseline`, `cert_anchor.rate` 0.052, amicus-line `none` arm 0.027, distribution_count 1.

## Anchor and adjustment
The baseline-band reached rate (about 5%) is the starting point. I move far off it for one reason: the petition's Question 1 is, on its face, the question the Court granted in *Marschner v. Marschner*, No. 25-1349, on October 1, 2026. I verified that grant with one web search (Bloomberg/NAAG/other summaries; argument reported set for January 19, 2027) rather than relying on the petitioner's supplemental brief alone. It predates my snapshot and is legitimate forward signal; it was decisive.

The Court's request for a response two days after distribution is consistent with the Court treating the petition as a live hold candidate rather than a routine pro se denial. The statpack has no cut conditioned on a called-for response; my reading is judgment.

So the forecast decomposes as:
- P(petition is held for *Marschner*) ≈ 0.85. Discount for a response showing an independent state ground, a preservation defect, or a material difference in the agreement. The trial court's Oct 3, 2025 order, as the petition describes it, squarely adopted the "parties may contract around *Howell*" rationale, which helps.
- P(*Marschner* comes out in the veteran's favor, i.e. enforcement preempted) ≈ 0.38. The Court granted a former spouse's petition from a state supreme court ruling for the veteran, after denying veterans' petitions on the same split (*Yourko*, *Martin*, *Tronsrue*, per the petition's own table of authorities). The Court reverses more often than it affirms, and a reversal there makes the Florida judgment here correct, which means a denial. Against that: *Howell* was unanimous and said "regardless of their form," and *Mansell* is strict about the statutory text. I hold this estimate loosely.
- P(GVR | held and veteran-favorable rule) ≈ 0.8, plus a few points for a GVR after a narrow or mixed *Marschner* ruling.

0.85 × (0.38 × 0.8 + ~0.04) ≈ 0.29, rounded to 0.30. A GVR counts as a grant here, which is why the number sits well above band while the label is still `denied`.

## Other claims
- `relist-increment` 0.96: a petition with a called-for response is redistributed once the response is in or the time runs; the residual is withdrawal/dismissal.
- `cvsg-increment` 0.02: the question is already under plenary review.
- `summary-disposition-route` 0.96 (conditional on grant): any grant here is a GVR.
- `dissent-from-denial` 0.03 and low `order-writers` numbers: post-hold denials and GVRs are almost never accompanied by writing.

## Where to discount me
- The *Marschner* merits estimate drives everything and I have not read the *Marschner* briefs; the respondent there reportedly argues the order did not enforce a settlement agreement at all, so a vehicle-specific outcome is possible.
- I am inferring the Florida appellate rationale from an unreasoned PCA, as the petitioner concedes one must.
- Petition text comes from a scanned-looking PDF with minor OCR noise; I relied on it for argument, not for figures.
- Corpus `query` returned nothing case-specific (structured filters only; a docket-number lookup failed on my own usage error and I did not retry). Base rates came from the committed statpack and the frozen context.
