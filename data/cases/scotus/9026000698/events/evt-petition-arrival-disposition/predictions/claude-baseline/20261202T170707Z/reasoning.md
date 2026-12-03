# Reasoning — No. 26-698, Hiller v. Marin Municipal Water District (arrival)

**P(grant) = 0.015; call: denied.**

## What I read
- Snapshot `2026-12-03.json`: paid petition, filed Nov 24 2026, docketed Dec 2 2026, response due Jan 4 2027. One docket entry; no distribution, no response, no amicus. From the California Court of Appeal, First District (A171271; opinion May 13 2026, published June 2 2026; Cal. Supreme Court review denied Aug 26 2026).
- `petition.txt`, `questions-presented.txt` in full; `appendix.txt` skimmed for the due-process passage of the opinion below. No BIO exists yet (arrival moment), so I have only the petitioner's side.
- `context.json`: forward mode, band `baseline`, `distribution_count` 0, `cert_anchor.rate` 0.0518, `cert_amicus_line.rate` 0.0269 (arm `none`, n=10,350).

## Anchor
The frozen anchor for a private-caption arrival petition is the `baseline` reached rate, 5.2%. The no-amicus arm line is 2.7% (a floor in principle, since briefs could still arrive). The statpack's originating-court cut is lower still for California state courts (Cal. Ct. App. 2d Dist.: 0.3% granted + 2.3% GVR, n=311; Cal. Supreme Court: 0 grants of 295). Respondent here is a municipal water district, not a State, so I treat the caption as `private`/`baseline`.

## Adjustments (down from 5.2% to ~1.5%)
- **No split claimed.** The petition rests on Rule 10(c): an asserted conflict with Mullane, Mennonite, Tulsa v. Pope, Jones v. Flowers and Richards v. Jefferson County. It cites two circuit cases only as examples of correct application, not as one side of a division. That is an error-correction ask against a state intermediate appellate court, the weakest cert posture.
- **Vehicle problems the petition itself acknowledges.** The court below held the facial challenge to publication notice "foreclosed" for failure to raise it in the validation action (Part IV of the petition argues that is not an adequate and independent state ground). The petitioner was represented, had received a rate notice stating the 120-day window, and the state court's reasoning turns on California's validation statutes (CCP §§ 860–870, Gov. Code § 53759) — state-law entanglement a BIO will press. The relief sought is also arguably a collateral attack on a judgment in a different proceeding.
- **Counsel and support.** Counsel is a California firm without a visible Supreme Court practice; no amici at filing. Respondent may well waive.
- **What cuts the other way.** The fact pattern is fairly clean on the "known claimant, publication only" point, the opinion below is published, and the statement that the court was "aware of none" of the authority for individualized notice is the sort of line that occasionally draws a summary reversal or a call for a response. Richards v. Jefferson County is a real analogue. This keeps me above the California-state-court historical rate (~0.5–2.5%) rather than at its floor; I price a call for a response at perhaps 15–20% and a grant-family outcome at 1.5%, with a meaningful share of that being summary disposition.

## Other claims
- `relist-increment` 0.97: counted from the zero-distribution state, so it is essentially P(the petition is ever distributed for conference); the complement is early dismissal/withdrawal (Rule 46) or a procedural defect.
- `cvsg-increment` 0.003: no federal interest; purely state procedure.
- `summary-disposition-route` 0.35 (conditional on grant): an error-correction petition on settled notice precedent is more likely than average to be handled by per curiam summary reversal/vacatur if the Court acts at all.
- `dissent-from-denial` 0.01; `order-writers` kept consistent (each Justice well under 1%).

## Uncertainty and discounts
- I have only the petitioner's account of the opinion below; I did not read the whole appendix closely.
- The statpack's band table is headed `sal-v9` while my context says `sal-v10`; I used the frozen `cert_anchor` (pooled under my version) rather than the table and flagged the mismatch.
- No web or CourtListener retrieval was done; I did not verify the cited 2026 Eleventh Circuit decision. One corpus query was run (generic granted priors, not informative for this case).
