# Reasoning — scotus/9026000109, evt-petition-disposition (cert, moment: distribution, forward)

**P(any grant) = 0.72.**

## Inputs read
Snapshot `2026-12-07.json`; `questions-presented.txt`; `petition.txt` (front matter, QP, skim); `brief-in-opposition.txt` (introduction and vehicle section read, rest skimmed by keyword); `cert-reply.txt` (vehicle section); `related/26-96.json` (relation `Vide`); `context.json`; `same-question.json` (empty list — nothing to rest on). `appendix.txt` was not read; I relied on the briefs' descriptions of the opinions below. No `decision-below.txt` was staged.

## Anchors
- Frozen band `elevated`, `cert_anchor.rate` 0.2505. `cert_amicus_line` (arm `some`, 5 briefs) 0.399, n=771.
- Statpack relist cut: bucket 1 (two distributions) grant family ~13.6% (n=2530), but that is terminal count over all paid petitions.
- These anchors badly understate this petition because the band is read off this docket's caption (private petitioner). The decisive fact is on the related docket: the **Solicitor General filed his own petition (26-96)** on the same question. The statpack's `federal` band reached rate over OT2017–2025 runs roughly 48–96% per Term (pooled about 70%).

## Adjustments up
- SG petition, relisted once alongside this one (corpus row for 26-96 shows `distribution_count` 2, conference 2026-12-11; the staged related snapshot still showed one distribution, so the corpus row is fresher). Current practice is to relist at least once before a plenary grant, so a first relist of an SG petition is the ordinary pre-grant shape.
- Panel dissent (Bumatay) and multiple dissents from denial of rehearing en banc (Collins; Tung, joined by others) — per the petition; I did not verify in the appendix.
- Five cert-stage amicus briefs (Chamber, NAM/Fertilizer Institute, National Mining Association, Mountain States Legal Foundation, Idaho/Nevada/Utah executives). Top-tier counsel both sides.

## Adjustments down
- No circuit split; the BIO's "splitless, one statute, one parcel" point is fair.
- Interlocutory posture and three unreviewed alternative grounds (FLPMA ×2, NEPA) the district court gave for invalidating the exchange, so the QP may not be outcome-determinative.
- **Pending legislation.** The BIO cites a Senate NDAA FY2027 provision ratifying the exchange. Web search shows local reporting dated 2026-12-03 that the provision is in the proposed NDAA text. NDAAs are usually enacted in mid-to-late December. If enacted, the petition likely ends in a vacatur (counts as a grant under the `gvr` label) but could end in a plain denial; the Tribes might also dispute that ratification moots the case. This is my largest uncertainty, and it cuts both ways on route, modestly down on the grant family.
- The relist could instead mean a Justice is writing a dissent from denial. For an SG petition I weight that low.
- Companion risk specific to this docket: the Court could grant 26-96 and hold 26-109. Identical QPs usually get both granted and consolidated; I take off a few points.

## Decomposition (rough)
Plenary grant ~0.48; GVR/vacatur ~0.22; summary reversal ~0.02; denial ~0.28. Conditional summary-route share 0.24/0.72 ≈ 0.33, stated as 0.30.

## Other claims
- `relist-increment` 0.45: grant at the December 11 conference ends distributions; legislative watching or opinion-writing extends them.
- `cvsg-increment` 0.01: the United States is a petitioner.
- `dissent-from-denial` 0.40 conditional on denial: a denial after a relist of an SG petition with en banc dissents below is a setting where someone often writes.
- `order-writers`: small numbers, consistent with P(deny)×0.4 plus a little for writing on a contested vacatur.

## Where to discount me
I did not read the appendix or the government's own petition. The 0.72 rests mostly on the SG-petitioner base rate plus the relist, not on a deep merits read. I do not know the NDAA's actual status today. The related-docket snapshot and the corpus row disagree on 26-96's distribution count (timing of polls), flagged as info.

No forecast of this case by anyone else surfaced. No claim that the petition is already decided surfaced.
