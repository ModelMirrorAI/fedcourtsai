# Reasoning — No. 26-199, HISA v. National Horsemen's Benevolent & Protective Ass'n (relist moment)

**P(any grant) = 0.93; label `granted` (plenary).**

## What the record shows
- Snapshot `2026-12-07.json`: paid petition from the Fifth Circuit (No. 23-10520, judgment June 11, 2026). Distributed for the 12/4/2026 conference, then redistributed on Dec. 7 for 12/11/2026 — a true post-conference relist, two distributions in all. Two cert-stage amicus briefs. No CVSG (the United States is itself a petitioner in the companion).
- QP (`questions-presented.txt`): whether the enforcement provisions of the Horseracing Integrity and Safety Act are facially unconstitutional under the private-nondelegation doctrine.
- The decision below (per the petition, reply and `decision-below.txt` header material) reissued, after this Court's 2025 GVR, the Fifth Circuit's holding that HISA's enforcement provisions are facially unconstitutional; the Sixth Circuit on remand upheld them again (Oklahoma v. United States, 163 F.4th 294). The reply says the Court earlier stayed the Fifth Circuit's mandate on this same question (No. 24A287).
- `cert-reply.txt` and `brief-in-opposition.txt`: all three respondent groups (NHBPA, Texas, Gulf Coast) acquiesce in review of the enforcement question; their dispute is only about adding the questions in their own cross-petitions.
- `record/related/`: No. 26-201 (FTC v. NHBPA — the Solicitor General's parallel petition from the same judgment, relation `vided-party`, 3 shared briefs), and Nos. 26-332 and 26-335 (the Gulf Coast and Texas cross-petitions, relation `vided-amicus`, same lower-court number so I treat them as true companions). All four were distributed for 12/4 and all four relisted together for 12/11.
- Corpus lookup: No. 25-1325 (Oklahoma v. United States, the Sixth Circuit side of the split) is also pending with a distribution count of 2 and no disposition.

## Base rates and adjustment
- Frozen anchor (`context.json`): band `elevated`, `cert_anchor.rate` 0.25; amicus-line (some-amicus arm) 0.40. Statpack relist cut, bucket 1+: relist-1 granted 8.3% + gvr 5.3% (n=2530 resolved); relist-2 28.5% + 13.1% (n=498); 3+ 23.1% + 14.0% (n=485).
- I go far above these because this petition carries nearly every traditional grant marker at once: a court of appeals has held an Act of Congress facially unconstitutional; the Solicitor General has petitioned from the same judgment; the circuit conflict is square, acknowledged by both courts, and survived a GVR round; the Court has already stayed the mandate; and every respondent agrees review is warranted. The first relist is consistent with the Court's now-routine relist-before-grant practice, and with needing to sort five related petitions.
- Residual ~7% for non-grant: (a) the Court picks a single vehicle (the SG's 26-201, or Oklahoma 25-1325) and merely holds this petition, which would later most likely end in a GVR or a grant anyway but could end in a denial; (b) something unforeseen (mootness, legislative change). When the Government and a private co-party petition from one judgment, the Court ordinarily grants both and consolidates, so I weight (a) modestly. A hold-then-GVR still resolves as a grant, which is why the grant-family probability stays high.

## Other claims
- `relist-increment` 0.25: I expect the grant to come out of the 12/11 conference. Further distribution happens if the Court needs more time to select vehicles/reformulate questions across the five petitions, or if this docket is held.
- `cvsg-increment` 0.01: the United States is already a petitioner on the same judgment.
- `summary-disposition-route` 0.04 (conditional on grant): the only route is hold-for-vehicle then GVR; no intervening decision calls for a GVR now.
- `dissent-from-denial` 0.08 (conditional on denial): a denial here would almost surely be housekeeping after another vehicle was taken, which rarely draws a writing.
- `order-writers`: all low; slightly higher for Justices who have written on nondelegation or on the earlier stay order.

## Uncertainty / discounts
- I read the reply in full and skimmed the BIOs and petition; I did not read the appendix. The decision-below match is consistent with the petition's description (CA5 No. 23-10520, June 11, 2026).
- One web search (for the status of No. 25-1325) returned only pre-existing material (SG's response in 25-1325, coverage of the 2025 GVR and 2024 stay); nothing claimed a disposition of this petition, and I saw no third-party forecast.
- Big-case score 0.72: significant structural-constitutional question with spillover to other private self-regulatory schemes, though the industry directly affected is narrow.
