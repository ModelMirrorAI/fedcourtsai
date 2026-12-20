# Reasoning — City of Santa Maria v. Cardenas, No. 26-94 (relist moment)

**P(any grant) = 0.52; label `summary-reversal`.**

## Anchor
`context.json` freezes band `high` (sal-v10), `cert_anchor.rate` 0.349 (reached rate pooled over prior Terms); the amicus line (`some` arm, n=545) is 0.350. Cross-check from the statpack relist-count cut (paid scored segment, all Terms): bucket 1 grant family 13.6% (n=2530), bucket 2 41.6% (n=498), 3+ 37.1% (n=485). The docket shows five distribution entries, so on the stored count this sits in the 3+ bucket, though two of those are pre-conference reschedules.

## What the record shows (snapshot 2026-12-07.json)
- Paid petition, Gregory Garre (Latham) for the City and officer; one cert-stage amicus brief (IMLA / League of California Cities).
- Distributed for the 9/28 long conference; the Court **requested a response** on 9/3 (respondent had not filed one). BIO 10/5, reply 10/20.
- Distributed for 11/6, **rescheduled**; distributed for 11/13, **rescheduled**; distributed for 12/4; then on 12/7 **redistributed for 12/11** — a true relist after a conference that considered it.
- Supplemental brief 11/30 on the Ninth Circuit's en banc decision in King v. Villegas (Nov. 24, 2026).

## Why above the anchor
1. The petition (per the BIO's own description, and the QP) asks for summary reversal or at least vacatur of an unpublished, divided Ninth Circuit memorandum. The procedural trail — called-for response, two reschedules, then a relist — is the pattern that usually precedes either a per curiam summary disposition or a dissent from denial, not a routine denial. Both the band and the relist cut count reschedules as relists, so they read low for a petition that was actually relisted after conference.
2. The merits of the error-correction pitch are unusually strong for a cert-stage paper: Judge Koh's separate opinion (decision-below.txt) catalogues respondent's counsel's repeated concessions, including at oral argument, that the whole police report formed the factual basis for the plea, and says the majority's contrary reading of the record is wrong. The panel's alternative ground rested solely on the King panel opinion, since vacated; the en banc court declined to reach Rule 410 (confirmed by a web search snippet of the en banc opinion). So the judgment now rests on a record reading a panel member rejected. The petition frames this as a party-presentation problem under recent per curiams (Clark v. Sweeney; Margolin).
3. The Court has a track record of summarily correcting Ninth Circuit rulings against police officers.

## Why not higher
- The decision is unpublished, non-precedential, and fact-bound; no circuit split survives on the plea-clarity holding. Summary reversal effectively needs six votes; a relist is equally the signature of one or two Justices writing a dissent from denial.
- The BIO has a respectable answer: counsel's statement that the report "formed the factual basis" does not concede that every act in it underlies the misdemeanor count, and the plea form only said the court "may consider" the report. Olivier v. City of Brandon (2026) reads Heck narrowly.
- King en banc (6-5) is the far better plenary vehicle for nolo-plea/Heck questions; the Court might prefer to wait for a petition there and deny or hold here. A hold ending in a GVR would still count as a grant; a simple denial would not.
- The reschedules might have been only to await the King en banc ruling rather than a sign of a draft opinion.

## Label
Conditional on a grant I put roughly 55% on a per curiam summary reversal/vacatur on the merits, 38% on a GVR (e.g., in light of King en banc or after a hold), and under 10% on plenary review. Denial is the single most likely discrete outcome (~48%), but the grant family together exceeds it, so `granted=1` with the modal grant route. A reader should discount the label: if the grant comes as a GVR, the label is wrong even though the binary is right.

## Uncertainty
This is near a coin flip. I did not read the full petition appendix or the amicus brief; the BIO and reply were read in part. The corpus query for summary-reversal priors returned no rows, so the route split rests on general knowledge, not corpus data. No outcome information for this case surfaced.
