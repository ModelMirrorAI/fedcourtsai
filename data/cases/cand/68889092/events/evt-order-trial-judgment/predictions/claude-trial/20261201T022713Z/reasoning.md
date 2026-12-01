# Reasoning for my numbers

**Distribution:** no-merits-decision 0.65, mixed 0.15, defendant 0.13, plaintiff 0.07. Headline P(plaintiff or mixed) = 0.22; call = 0.

## What I read
- The provisioned snapshot (2026-12-01), forward mode. I listed the 2026 docket and read the docket text of the key entries: Anthropic's summary judgment motion (693), the order for supplemental briefs on Doe 1 v. GitHub and the section 1202(b) claims (909), the hearing minutes of 21 and 30 October 2026 (913, 926), the 2 September status conference (795), the related-case orders (792, 799, 938), and the jury trial setting of 25 January – 5 February 2027.
- I read in full the court's published pre-hearing questions (918). I did **not** read the summary judgment briefs themselves beyond confirming what they are; much is redacted. My view of the merits rests on the court's questions and general knowledge of the N.D. Cal. fair-use rulings of 2025 (Bartz, Kadrey), not on the briefs.
- No retrieval beyond the provisioned inputs. Nothing in the snapshot reads as a judgment or dismissal; the cross-motions appear still under submission.

## Why these numbers
- **Settlement prior is strong.** Most civil cases end without a merits judgment, and this defendant has settled a large authors' class action after a split fair-use ruling. Several related publisher suits (including a companion Concord case and newly related cases) are now before the same judge, which raises both the exposure and the value of a global deal. A split summary-judgment ruling typically leaves each side with risk, the classic settlement posture. Hence 0.65.
- **Against settlement:** both sides have litigated this for three years through full summary judgment, the plaintiffs are institutional repeat players who want precedent, and the defendant may want an appealable fair-use ruling. That keeps ~0.35 on a merits judgment.
- **Shape of a merits judgment.** The court's questions show an inclination to analyse four uses separately and pointed scepticism of the market-dilution theory, while treating verbatim outputs and derivative outputs as possibly for a jury. That makes a clean sweep by either side less likely than a split. A full defence judgment (0.13) requires fair use or no liability on outputs too, or plaintiffs abandoning the residue to appeal — the latter is realistic (a stipulated judgment after an adverse training ruling to take an appeal would be recorded as defendant or possibly no-merits). A pure plaintiff judgment (0.07) needs wins on training or a trial win with nothing material for the defence. Mixed (0.15) is the modal merits outcome.

## Where to discount me
- I have not read the transcript of the hearing or the briefs; the court's questions are probes, not rulings.
- How the resolver labels a judgment after a split SJ ruling plus trial (mixed vs plaintiff vs defendant) is uncertain, as is how a consent judgment or a stipulated judgment entered to enable appeal would be coded.
- The January 2027 trial date may move given the coordination of related cases; timing does not affect the score.
