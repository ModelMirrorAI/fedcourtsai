# Reasoning — No. 26-430, NHBPA v. Horseracing Integrity and Safety Authority (relist moment)

**P(any grant) = 0.27; label `denied`.**

## What the record shows
- Mode `forward`; snapshot `2026-12-07.json`. Two distributions: conference of 12/4/2026, then redistributed 12/7 for 12/11/2026 (first relist). Band `elevated` (sal-v10), `cert_anchor.rate` 0.2505; `cert_amicus_line` 0.399 (arm `some`, 3 cert-stage amicus briefs, n=771).
- This is a **cross-petition**. The Fifth Circuit (June 11, 2026, published; Duncan, Engelhardt, King — matches the petition's description) on remand after the 2025 GVR in light of *FCC v. Consumers' Research* again held HISA's enforcement provisions unconstitutional under the private nondelegation doctrine but upheld the rulemaking provisions. The Authority (26-199) and the FTC/Solicitor General (26-201) petitioned on the enforcement holding. The challengers filed their own petitions: this one (rulemaking; QP2 as numbered by petitioners), Texas (26-335, rulemaking) and Gulf Coast (26-332, Appointments Clause).
- `record/related/` (all four rows relation `Vide`): all four companions were distributed for 12/4 and redistributed on 12/7 for 12/11, exactly as this docket was. A corpus lookup shows the Sixth Circuit vehicle, *Oklahoma v. United States*, No. 25-1325, also at distribution count 2 with the 12/4 conference — so the whole HISA cluster was relisted together.
- Opposition (both the SG's memorandum and the Authority's brief, read from `brief-in-opposition.txt`): the challengers agree the government's petitions should be granted, but the SG says the additional questions do not warrant review — the Fifth and Sixth Circuits agree post-*Consumers' Research* that the rulemaking provisions are valid, and the asserted conflicts involve other statutes. The reply (`cert-reply.txt`) argues the Fifth Circuit case is the better vehicle and that the Court should grant the Horsemen's and Texas's petitions with the government's.
- `same-question.json`: empty list — nothing to lean on.

## How I got to the number
1. **Anchor**: 0.25 (band reached rate). Cross-check: statpack relist-count cut, buckets 1+ pooled (n≈3,513 resolved): roughly 20% grant family (granted+gvr); bucket 1 alone is 13.6% (n=2,530), bucket 2 is 41.6% (n=498). The dist count here is 2, which under the cut's counting sits between those buckets. Amicus line 0.40.
2. **Case specifics, downward**: the cluster relist is driven by the government's petitions (a federal statute's enforcement scheme held unconstitutional; SG petitioning; all parties acquiescing), which I think are ~90% to be granted. That makes the relist a weak signal about *this* petition specifically. The SG opposes the cross-petitions; there is no post-*Consumers' Research* split on rulemaking; the three *Consumers' Research* dissenters need a fourth vote to add the rulemaking question; and if the Court wants that question it has cleaner sovereign-petitioner vehicles (Texas, Oklahoma). The Court's usual handling of a cross-petition beside a granted government petition is to deny it outright or hold it and deny it after the merits decision.
3. **Case specifics, upward**: the rulemaking question is the other half of the same constitutional challenge to the same statute, and the Court may prefer to settle HISA's validity once. A grant of this petition alongside 26-199/26-201 (or a limited grant) is realistic — I put it near 20%. A hold followed by a GVR after the merits decision counts as a grant here; I give that path ~6–7%.
4. Sum ≈ 0.27, essentially at the band anchor and well below the amicus line, which I discount because the amicus briefs (Repole Stable, NAARV, Dilworth) are industry participants filing across the cluster rather than signals specific to this question.

## Uncertainty / where to discount me
- The split between "granted with the lead", "denied with the lead" and "held" is my judgment; no committed table conditions on cross-petition status.
- I did not read the full decision below or appendix; I relied on the petition, QP, opposition and reply, and on the related docket snapshots.
- My knowledge of the earlier round (the 2025 GVRs of the HISA petitions) comes from training and from a web snippet; it predates the snapshot and is not outcome material for this petition.
- No outcome for this petition surfaced in any retrieval.
