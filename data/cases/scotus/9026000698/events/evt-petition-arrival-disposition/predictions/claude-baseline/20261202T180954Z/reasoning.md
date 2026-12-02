# Reasoning — No. 26-698, Hiller v. Marin Municipal Water District (arrival cell)

**P(grant) = 0.012; call: denied.**

## What I read
- Snapshot `2026-12-03.json`: paid petition filed Nov 24 2026, docketed Dec 2 2026, from the California Court of Appeal (First District, Div. One, No. A171271); response due Jan 4 2027. No distribution, no waiver, no response, no amicus — the arrival moment's defining state, not a data gap.
- `record/documents/questions-presented.txt` and `petition.txt` (read in full through Part II and the table of contents for the rest); `appendix.txt` was provisioned and I relied on the petition's own description of the opinion below rather than reading the appendix closely.
- `record/context.json`: forward mode, band `baseline`, `cert_anchor.rate` 0.0518, `cert_amicus_line` (arm `none`) 0.0269. `same-question.json` lists no similar pending petition.

## Anchor
Private petitioner against a local water district (a municipal entity, not a State or federal party), so the caption class is private and the arrival anchor is the `baseline` class floor. The frozen `cert_anchor.rate` is 5.2% (reached-baseline, ten prior Terms), which matches my own read of the statpack table's bracketed baseline figures (roughly 4.2–6.0% per Term for 2017–2025). The statpack table's heading says `sal-v9` while my context says `sal-v10`; I flag the mismatch, but the fallback the prompt prescribes for a private caption is the same baseline floor, so the anchor is unchanged. The no-amicus line (2.7%) is a floor-ish cross-check.

## Why I go well below the anchor
The 5% floor includes every paid petition that later climbs (relists, CVSGs, amici, elite counsel, federal circuit splits). This petition has the features of the large mass that never climbs:
1. **No split alleged.** The petition invokes Rule 10(c) only: a claimed conflict between a state intermediate appellate decision and Mullane / Mennonite / Tulsa / Jones v. Flowers. The two circuit cases cited are offered as consistent applications of settled law, not as one side of a division. This is an error-correction request.
2. **State intermediate court; state high court denied review.** State-court petitions in the statpack's originating-court cut grant at well under the federal-circuit rate.
3. **Vehicle problems the petition itself concedes.** The Court of Appeal said the challenge to publication notice was foreclosed because it was not raised in the validation action, and the petition devotes a section (IV) to arguing that this forfeiture holding is not an adequate and independent state ground. A petition that has to argue past a state procedural bar is a poor vehicle. The court below also relied on the pre-adoption rate notice and on counsel's presumed diligence — fact-bound rationales — and the petitioner filed a claim with the District but was not a party to anything when the validation action was filed.
4. **State-specific stakes.** The question turns on California's validation statutes (Code Civ. Proc. §§ 860–870, Gov't Code § 53759); the petition's importance argument is mostly about California water and sewer rate challenges.
5. **Counsel** is a California firm without an evident Supreme Court practice; no amicus support at filing.

Countervailing: the opinion below is published, the due-process argument is not frivolous (Tulsa is a fair analogue for a known claimant bound through a court-supervised proceeding on publication alone), and the Court occasionally summarily corrects a state court on Mullane-type notice. That is what keeps the number at ~1% rather than a fraction of it. Most of the residual grant mass I place is on a summary route (hence 0.35 conditional), though with no intervening decision for a GVR the summary path here would be a per curiam reversal, which is rare.

## Other claims
- `relist-increment` 0.96: the record shows zero distributions; a paid petition is almost always distributed for conference at least once. The residual is dismissal/withdrawal (e.g., Rule 46 settlement) before distribution. I read the claim as "any distribution beyond the zero shown".
- `cvsg-increment` 0.003: no federal interest in a California rate-validation notice question.
- `dissent-from-denial` 0.01 and small per-Justice `order-writers` figures: nothing here suggests a Justice would write.
- Likely path: the District waives its response; the petition is distributed in January and denied at the first conference. A call for a response would move me up somewhat but is not expected.

## Retrieval and caveats
One generic corpus query (granted SCOTUS priors); it returned recent grants with federal or elite-bar petitioners and nothing topically close — it informs nothing beyond confirming the profile contrast. No CourtListener MCP or web retrieval; I did not read the Court of Appeal opinion independently, so my characterization of the forfeiture holding is the petitioner's own account. Discount me if the opinion below is weaker than the petition lets on in a way that would attract a summary reversal.
