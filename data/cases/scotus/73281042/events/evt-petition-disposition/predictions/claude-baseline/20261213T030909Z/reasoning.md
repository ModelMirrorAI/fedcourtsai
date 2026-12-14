# Reasoning — Saadeh v. New Jersey State Bar Association, No. 25-1002

**P(any grant) = 0.72; label `granted` (plenary).**

## What I read
Snapshot `2026-12-13.json`, `context.json`, the questions presented, the petition (skimmed), the brief in opposition (skimmed), the petitioner's Rule 32.3 lodging letter, and both supplemental briefs filed 8–9 December 2026 in response to the Solicitor General's invited brief. The invited brief itself (filed 24 Nov 2026) was **not provisioned** (`sg-invited-brief.txt` is absent), so my account of it is second-hand, from how both parties' supplemental briefs characterize and quote it. They agree on its substance: the United States says the decision below is "egregiously wrong," recommends that the Court grant and **summarily reverse**, alternatively says the Court "could grant plenary review," rejects the petitioner's claimed split with *Fearless Fund* (11th Cir.), and argues that standing is no obstacle.

## Anchor
`context.json` freezes band `high` (sal-v10), three distributions, CVSG of 22 June 2026, with `cert_anchor.rate` = 0.346 and an amicus-arm reference of 0.351 (5 cert-stage amicus briefs). The statpack CVSG cut (n=166 resolved) shows granted 29.5% + GVR 6.0%. Those figures pool every CVSG petition regardless of what the SG recommended; no committed table conditions on the recommendation.

## Adjustments
- **Up, strongly: the SG recommends a grant.** My understanding from general knowledge (not a committed table) is that the Court follows an invited SG recommendation to grant in a large majority of cases, on the order of three in four or more. This is the single biggest mover and takes me from ~0.35 to roughly 0.75–0.8 before case-specific discounts.
- **Up: the Court's own signals.** Respondent waived; the Court called for a response, then called for the SG's views instead of denying. Subject matter (racial set-asides defended on First Amendment grounds, post-*SFFA*) is one a majority of this Court has shown interest in; 18 States and several groups filed at the cert stage; experienced cert counsel.
- **Down: vehicle problems the respondent presses with some force.** (1) Article III standing was never litigated in the New Jersey courts, and the petitioner's showing rests partly on extra-record material lodged in this Court (he must be "able and ready" to seek a seat; eligibility criteria changed; his membership in a qualifying bar association is disputed). (2) The decision below is an unpublished intermediate state appellate opinion, and the state-law violation was never decided on appeal, so the judgment is interlocutory in effect. (3) The SG concedes no split and that this is the only appellate decision on the question — an error-correction posture. These are the kinds of problems that lead the Court to deny even against an SG recommendation, and the *Coalition for TJ* denial shows the Court sometimes passes on such cases with a dissent.
- Net: 0.72.

## Route
Conditional on a grant I put summary disposition at 0.25. The SG asked for it, but the petitioner himself suggests plenary review is the more natural course, the question is conceded to be one of first impression, and the contested standing issue is poorly suited to a per curiam. A GVR has no evident trigger. So plenary grant is the modal outcome (~0.54 unconditional), summary reversal ~0.18, denial/other ~0.28.

## Other claims
- `relist-increment` 0.5: the petition is set for the 8 January 2027 conference (the third distribution). A straight plenary grant off that conference is plausible (post-CVSG grants often come without a relist, and January grants fill the April calendar), but a summary reversal, a denial with a written dissent, or the Court's ordinary relist-before-grant habit would each produce another distribution. I cannot separate these well.
- `cvsg-increment` 0.01: a CVSG is already on the docket; the claim is vacuous here.
- `dissent-from-denial` 0.6 (given denial): a denial against the SG's "egregiously wrong" recommendation in a race-discrimination case would likely draw a writing from Justice Thomas or Justice Alito.
- `order-writers`: built from the three scenarios — Thomas/Alito mostly on the denial branch, Sotomayor/Jackson mostly on the summary-reversal branch; near zero for everyone on a plain plenary grant.

## Uncertainty / where to discount me
- I did not read the SG's brief itself. If it hedges more than the parties' quotations suggest, my number is too high.
- The "Court follows SG grant recommendations" rate is from memory, not from the statpack.
- The corpus query I ran returned no usable rows, so priors played no part.
- Standing is the real wildcard; I may be underweighting it.

No outcome information about this petition surfaced; the cell is forward mode and the docket shows it pending for the 8 January 2027 conference.
