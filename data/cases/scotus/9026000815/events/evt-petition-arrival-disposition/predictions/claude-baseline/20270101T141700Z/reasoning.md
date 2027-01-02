# Reasoning: P(grant) = 0.003

**What I read.** The snapshot `2027-01-01.json` (paid petition, docketed Dec 31, 2026, petitioner self-represented, one docket entry, no distribution), `context.json` (forward mode, band `baseline`, `cert_anchor.rate` 0.052, `cert_amicus_line` 0.027, zero amicus briefs), `decision-below.txt` and `lower-court-docket.txt`. No petition, questions presented or brief in opposition were provisioned (`same-question.json` has `petitions: null`), so I do not know what questions the petition actually raises; that is the main gap in my read.

**Anchor.** This is an arrival cell with a private caption, so the anchor is the `baseline` band's reached rate: the frozen `cert_anchor.rate` of 5.2% (per-Term rows 4.3%–6.0% for OT2017–OT2025). The no-amicus reference line is 2.7%.

**Why far below the anchor.** The baseline reached rate pools every paid private petition, counselled ones with real splits included. Everything observable here sits at the bottom of that population:

- The petitioner is pro se (listed as his own attorney, not counsel of record). Paid pro se petitions are granted at a rate close to zero.
- The decision below is an unpublished, summary-calendar, per curiam Fifth Circuit affirmance (Jones, Ho, Wilson) that decides no legal question: it finds the appeal "procedurally improper and frivolous," notes the petitioner had brought thirty-six appeals from the same bankruptcy proceedings with no success in any forum, and warns him of sanctions. I checked the provisioned opinion's caption and docket number (26-50245, filed Oct 29, 2026) against the SCOTUS docket's lower-court fields; they match.
- There is no reasoned holding to review, no conceivable circuit split arising from it, and no amicus support. Rehearing was denied in under three weeks.
- Fifth Circuit petitions overall show about 3.9% granted or GVR'd in the statpack; nothing here is on the favourable side of that.

The residual 0.3% covers a GVR from an unforeseen intervening decision touching bankruptcy appellate procedure, and the fact that I have not seen the petition.

**Other claims.** `relist-increment` 0.93: from a zero-distribution state the claim resolves true on the first distribution, which nearly every paid petition receives; the discount is for a dismissal or withdrawal before distribution. `cvsg-increment` 0.002. `summary-disposition-route` 0.6 conditional on a grant: a GVR is the only realistic path. `dissent-from-denial` 0.003, with `order-writers` kept consistent (each Justice 0.001–0.002).

**Stakes.** `big_case_score` 0.02: nothing beyond the parties.

**Where to discount me.** I forecast without the petition text. If it happens to raise a live bankruptcy-jurisdiction question pending before the Court, a hold-and-GVR would be more plausible than I price; the decision below gives no hint of that.
