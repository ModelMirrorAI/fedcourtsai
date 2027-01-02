# Reasoning — Grubbs v. Edwards, No. 26-692 (cert, distribution moment, forward)

**P(any grant) = 0.22; label `denied`.**

## What I read
- Snapshot `2027-01-02.json`: paid petition filed Nov 23 2026 (Troutman, Misha Tseytlin); respondent **waived** response Dec 22; distributed once, for the Jan 15 2027 conference; two amicus briefs submitted (National Police Association; State of Alabama et al.). No CVSG, no call for a response yet.
- `questions-presented.txt` and the opening/statement of `petition.txt` (I did not read the whole body).
- `decision-below.txt` (11th Cir., June 30 2026 substituted opinion, published): the majority's facts, its qualified-immunity section, footnote 4, and Judge Newsom's partial dissent. It matches the judgment the petition describes. `lower-court-docket.txt`: rehearing en banc petition filed; the snapshot says rehearing was denied Aug 25 2026; no recorded dissent from that denial.
- No brief in opposition exists (waiver), so my view of the respondent's side is inferred from the majority opinion.

## Anchor
`context.json` freezes band `baseline` (sal-v10), `cert_anchor.rate` = 0.052; the amicus reference line (`some` arm) is 0.163 (n=2,325 resolved). The statpack amicus cut for 2+ briefs shows granted 18.1% + GVR 4.4% (n=1,486 resolved), though that is read at disposition and mixes in stronger bands.

## Adjustments up
- Classic profile of this Court's qualified-immunity error correction: a police officer held personally liable ($21M), the "clearly established" holding rests on *Garner* read at a level the Court has repeatedly called too general (*Brosseau*, *Mullenix*, *White*, *Kisela*), and the panel's real analogue (*Bradley v. Benton*, 2021) postdates the 2018 conduct.
- A pointed dissent by Judge Newsom saying exactly that, and the majority's own footnote 4 conceding that the Eighth Circuit's *Stewart v. Garcia* is inconsistent with *Bradley*.
- The petition cites a March 2026 per curiam summary reversal on qualified immunity (*Zorn v. Linton*, 607 U.S. 568); I confirmed on CourtListener that a SCOTUS decision of that name and date exists, but a rate limit stopped me reading it, so I take the petition's characterization of it as an advocate's.
- Experienced Supreme Court counsel; a multistate amicus brief plus a police amicus within the 30-day window.

## Adjustments down
- The respondent waived, and the Court does not grant or summarily reverse without first calling for a response. The near-term event is therefore a response request, not a grant; many petitions that draw a response request are still denied.
- Posture: post-jury-verdict Rule 50(b) review, all facts and inferences read for the plaintiff. The jury was entitled to find the officer could see the steep embankment. That is a worse summary-reversal vehicle than an interlocutory summary-judgment appeal, and the officer never sought immunity before trial.
- Sympathetic facts for the respondent: a 65-year-old unarmed panhandler suspected of a misdemeanor, tased in the back without warning, left quadriplegic and later died; body camera not recording.
- QP2 is weakly presented: the majority says it relies on *Garner*, not *Bradley*, as the source of clearly established law, so the Court could view the "post-conduct precedent" question as not squarely decided.
- No en banc dissent noted below despite a dissenting panel judge.

Net: roughly four times the band anchor and a little above the amicus reference line. I put the chance the Court calls for a response at about 0.8, and the chance of a grant (mostly summary reversal) given a response at about 0.27.

## Other claims
- `relist-increment` 0.82: a response request pulls the case from the Jan 15 conference and forces a later redistribution; add a small chance of an ordinary relist.
- `cvsg-increment` 0.01: no federal interest.
- `summary-disposition-route` 0.65 (given a grant): the petition itself asks for summary reversal and that is how the Court usually acts on these; plenary review is live because of the acknowledged split and the trial posture.
- `dissent-from-denial` 0.07 (given a denial); `order-writers` loads on Sotomayor and Jackson (dissent from a summary reversal) and lightly on Thomas/Alito (dissent from denial).

## Where to discount me
I did not read a BIO (none exists) or the amicus briefs, and my sense of how often the current Court summarily reverses post-verdict qualified-immunity denials is judgment, not a committed rate. The CourtListener lookup on *Stewart v. Garcia* failed on a rate limit; I rely on the panel's own footnote for the split.
