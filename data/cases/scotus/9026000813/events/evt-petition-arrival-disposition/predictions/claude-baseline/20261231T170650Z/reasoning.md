# Reasoning — Griffith v. United States, No. 26-813 (arrival moment)

**P(any grant) = 0.012.**

## What I read
- Snapshot `2027-01-01.json`: paid petition, docketed Dec. 31, 2026, from an unpublished D.C. Circuit judgment (No. 25-3023, July 31, 2026); response due Feb. 1, 2027; no distribution, no amicus, no response yet. Private petitioner (Georgetown appellate clinic) against the United States.
- `questions-presented.txt` / `petition.txt`: one question — whether 18 U.S.C. § 922(g)(1) violates the Second Amendment as applied to petitioner. The petition claims a split over whether Heller's dicta forecloses as-applied challenges and over method among circuits that allow them.
- `decision-below.txt`: per curiam unpublished judgment (Henderson, Walker, Garcia). It matches the judgment the petition describes. The Second Amendment claim was disposed of in a few paragraphs as foreclosed by Medina v. Whitaker (D.C. Cir. 2019); the predicate is attempted robbery (the petition's appendix also mentions a prior weapon-possession conviction).
- `lower-court-docket.txt`: no en banc petition found in the entries read.

## Anchor
`context.json` freezes band `baseline` (sal-v10) with `cert_anchor.rate` = 0.052 — the private-caption arrival floor on the reached denominator, pooled over prior Terms. The amicus-line reference (`none` arm) is 0.027. I start there and move well down.

## Adjustments (all downward)
1. **The Court has repeatedly passed on this exact question, very recently.** Retrieval shows cert denied in Zherka (2d Cir.) and Duarte (9th Cir. en banc) on Jan. 20, 2026; Hemani (June 18, 2026) decided § 922(g)(3) and, per a later filing quoting it, declined to address § 922(g)(1); and on Oct. 5, 2026 the Court denied the *government's own* petition in United States v. Hembree (No. 25-1219; corpus row confirms denied after one distribution), which a CRS sidebar describes as leaving the split unresolved. A Court that denied the Solicitor General's request on a preserved, published § 922(g)(1) as-applied holding three months ago is unlikely to take a private petition from an unpublished judgment.
2. **Weak vehicle.** Unpublished, precedent-bound disposition with no historical analysis; the predicate is attempted robbery, a violent-type offense on which petitioner would lose under essentially every circuit's test (including the Third, Fifth and Sixth), so the split is not outcome-determinative. The petition itself notes that the D.C. Circuit later, in a published decision (Richardson), assumed Medina does not resolve such challenges — which makes this a poor case to review the circuit's rule.
3. **Federal respondent.** The government will likely waive or oppose; dozens of similar § 922(g)(1) petitions are filed every Term and are denied in bulk.

## What keeps it above zero
- The question is important and the split acknowledged; the Court may eventually take a § 922(g)(1) case. If it grants a different vehicle while this petition is pending, this one would probably be held and later GVR'd — which counts as a grant. That hold-then-GVR path is most of my 1.2%.
- A plenary grant in this case specifically I put at well under half a percent.

## Claims
- `relist-increment` 0.97: the frozen count is zero distributions; nearly every paid petition is distributed at least once, so the increment from zero is near-certain (short only for dismissal/withdrawal). A true relist past the first conference I put near 4%.
- `cvsg-increment` 0.002: the United States is a party; a CVSG does not occur.
- `summary-disposition-route` 0.6 (conditional on grant): the dominant grant path is a hold followed by GVR.
- `dissent-from-denial` 0.015: Hembree's denial reportedly drew no noted dissent; mass § 922(g)(1) denials have not drawn writings.
- `order-writers`: small numbers, highest for Thomas and Gorsuch.

## Uncertainty / discount
I did not read the Hemani opinion text itself; my characterization of its scope rests on a search snippet of a brief quoting it, and on the petition's own citation. The news of Hembree's denial comes from search snippets plus the corpus row. I found no sign of a pending granted § 922(g)(1) case, but my searches could have missed a very recent grant; if one exists the GVR path would be much more likely.
