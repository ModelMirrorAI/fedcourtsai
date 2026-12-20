# Reasoning — No. 26-681, Doe v. SEC (cert, distribution moment, forward)

**P(any grant) = 0.01.**

## What I read
- Snapshot `2026-12-11.json`: petition filed Nov 20, 2026 (after an extension granted by the Chief Justice); the SEC (Solicitor General) **waived** its right to respond Dec 2; distributed Dec 9 for the Conference of Jan 8, 2027. One distribution, no relist, no CVSG, no amici, no call for a response.
- `questions-presented.txt` and `petition.txt` (94 pp., not truncated). No BIO exists (waiver). `same-question.json` lists no matching petitions. No decision-below file was staged; I relied on the petition's description of Doe v. SEC, 176 F.4th 32 (D.C. Cir. 2026) and did not independently read the opinion.

## Anchor
- `context.json`: band `baseline`, `cert_anchor.rate` 0.052 (reached rate, sal-v10, prior 10 Terms); `cert_amicus_line` for the no-amicus arm 0.027.
- Statpack relist cut (paid scored segment): petitions ending with 0 relists resolve denied 96.9%, granted 1.3%, GVR 0.5% (n=10,328 resolved).

## Adjustments (all downward from the 5.2% band anchor)
1. **Waiver, no call for response so far.** The Court essentially never grants without a response; a grant requires at least one Justice to call for a response first. The petition sits on a first-conference list after a waiver — the modal dead-list posture. This alone puts the petition well below the band's reached rate, which pools petitions that drew BIOs and relists.
2. **The question presented is pure error correction.** The QP literally asks whether, "in light of the D.C. Circuit's gross error," the Court should vacate and remand. The Court's Rule 10 disfavors this, and a GVR needs an intervening decision; Loper Bright (2024) predates the D.C. Circuit's 2026 decision, so there is nothing "intervening" to GVR on.
3. **The claimed conflict is weak.** The petition says every circuit applied Loper to pending cases, but the D.C. Circuit did not refuse to apply Loper as a standard of review — per the petition's own account it held that the plain-meaning challenge to the SEC's "voluntarily" rule was not raised before the agency (issue exhaustion/forfeiture), and that the deference regime on judicial review is irrelevant to what must be presented to the agency. That is a case-specific exhaustion ruling, not a split on Loper retroactivity. The secondary claim (the panel used Chevron-style logic on "original information") is a fact-bound characterization dispute.
4. **Summary-reversal analogies are inapt.** The petition leans on habeas/AEDPA summary reversals (Klein v. Martin, Andrew v. White, Clark v. Sweeney); a private whistleblower-award claimant's forfeiture ruling is not the sort of lower-court defiance that draws one.
5. Mild positives: experienced whistleblower counsel; published D.C. Circuit opinion; some Justices are interested in policing Loper's implementation and in futility exceptions to exhaustion. These keep the number off zero.

Net: about 1%. I'd put ~8% on a call for a response, and conditional on one, maybe 8–10% grant-family outcome.

## Other claims
- `relist-increment` 0.06: a further distribution happens mainly if a Justice calls for a response (redistribution after the BIO) or the petition is rescheduled/relisted; rare for a waived petition.
- `cvsg-increment` 0.002: the United States is already the respondent; a CVSG is not an available move in substance.
- `summary-disposition-route` 0.6 (conditional on grant): the petition asks only for vacatur and remand, so a grant would most likely be a GVR or summary vacatur rather than plenary review; plenary on the exhaustion/futility question is the alternative.
- `dissent-from-denial` 0.01 and `order-writers` near the floor: nothing here suggests a writing; slightly higher for Gorsuch/Thomas (Loper interest).

## Retrieval and limits
One corpus query (GVR priors) returned generic recent GVRs (criminal cases against the United States, held petitions) — not informative for this case, consistent with GVRs needing an intervening decision. No CourtListener or web lookups; I judged the posture decisive. A reader should discount my characterization of the decision below, which rests on the petitioner's account only.
