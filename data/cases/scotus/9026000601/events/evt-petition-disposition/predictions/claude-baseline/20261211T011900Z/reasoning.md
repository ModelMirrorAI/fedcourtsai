# Reasoning — NP Red Rock LLC v. NLRB (No. 26-601)

**P(grant) = 0.012; call: denied.**

## What I read
- Snapshot `2026-12-11.json`: paid petition from an unpublished D.C. Circuit judgment (June 10, 2026; rehearing denied Aug. 6, 2026). Both respondents — the union (Nov. 17) and the federal respondent (Dec. 2) — waived their right to respond. Distributed once, for the Jan. 8, 2027 conference. One cert-stage amicus brief (Manhattan Institute) submitted Dec. 9.
- `questions-presented.txt` and `petition.txt` (truncated in the appendix; the petition body and the D.C. Circuit judgment were readable). No BIO exists (waivers), no `decision-below.txt` was staged; I read the judgment from the petition appendix.
- `same-question.json`: empty list — no pending look-alike petition to hold for.
- `context.json`: band `baseline`, `cert_anchor.rate` 0.052, `cert_amicus_line` (arm `some`) 0.163.

## Anchor and adjustments
The frozen band anchor is ~5.2% (reached rate for the baseline band). The statpack relist cut shows paid petitions ending with no relist grant about 1.3% plus 0.5% GVR. I go well below the band anchor, toward and below the never-relisted rate, because the case-specific signals are all negative:

1. **Both respondents waived**, including the Solicitor General. The Court essentially never grants without a response; a grant would first require a call for a response, and none has issued.
2. **The decision below is an unpublished Rule 36 judgment** that sets no circuit precedent.
3. **Forfeiture pervades the vehicle.** The D.C. Circuit held the Seventh Amendment argument forfeited for want of any legal argument in the opening brief, and noted a Section 10(e) jurisdictional bar for arguments not raised before the Board. The petition itself concedes the preservation problem in a footnote and asks the Court to excuse it under Freytag. Several of the Gissel-related arguments were likewise held forfeited.
4. **QP1 (Gissel "hallmark" violation) is fact-bound** and the asserted split is old and soft; the petition's body on it is short (about 12 pages in total for both questions).
5. **QP2 (Seventh Amendment / Thryv remedies)** is the question with real interest at the Court, but the petition itself cites the Court's 2026 denial in Macy's Inc. v. NLRB, where a properly presented version of the issue was denied over a separate writing. A forfeited version in an unpublished judgment is a worse vehicle than the one the Court already passed on.

The `cert_amicus_line` rate of 16% for petitions with an amicus brief I discount almost entirely: a single think-tank brief on a waived petition is weak evidence, and the prompt itself warns the `some` arm runs high in a weak band.

Residual probability (about 1%) covers: a call for response followed by a grant or a GVR/hold in light of some other pending case about Board remedies that I am not aware of. I did not search for one; `same-question.json` shows none.

## Other claims
- `relist-increment` 0.10: the only realistic path to another distribution is a call for a response (some Justice interested in the Thryv/Seventh Amendment issue requesting the Board's views), after which the petition is redistributed. The amicus brief and the Macy's writing make that non-trivial, the forfeiture makes it unlikely.
- `cvsg-increment` 0.002: the United States is already a party; a CVSG is inapplicable.
- `summary-disposition-route` 0.30 (given a grant): a grant here would more likely be plenary on QP2, but a GVR in light of an intervening decision is a meaningful share of any unlikely grant.
- `dissent-from-denial` 0.03: a Justice wrote in Macy's on the same issue, but the forfeiture here makes a repeat writing unlikely. `order-writers` puts most of that mass on Gorsuch and Thomas; I am inferring who wrote in Macy's from the petition's quotation only and did not verify the author.

## Uncertainty / discounts
- I relied on the petition's characterization of Macy's (citation 146 S. Ct. 2722) without reading that order.
- The appendix text is heavily truncated (Board decision omitted); I did not need it for the cert call.
- Corpus queries were used only as a tooling check; the committed statpack supplied the base rates.
