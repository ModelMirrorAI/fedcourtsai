# Reasoning — scotus/9026000568 (No. 26-568), response-requested moment

**P(any grant) = 0.58; label `gvr`.**

## What the record shows

- Snapshot `2026-12-01.json`: the Solicitor General's petition was filed Oct 28, 2026; respondent waived a response Nov 16; the petition was distributed Nov 24 for the Dec 11 conference; on Nov 30 the Court requested a response, due Dec 30, 2026. One distribution, no CVSG, no amicus briefs.
- `petition.txt` / `questions-presented.txt`: a single question — whether 8 U.S.C. 1225(b)(2)(A) mandates detention pending removal proceedings of noncitizens present without admission. The petition's "reasons for granting" section is one paragraph: it asks the Court only to **hold** the petition pending *Rhoney v. Barbosa da Cunha*, No. 26-104 (cert. granted Oct 1, 2026), and then dispose of it "as appropriate". It does not ask for plenary review.
- `decision-below.txt` / the petition's statement: a published, divided Ninth Circuit opinion (Judge Bea dissenting) affirmed a class-wide declaratory judgment against the government's reading. The Ninth Circuit itself stayed its mandate pending *Barbosa da Cunha*. `lower-court-docket.txt` adds nothing decisive (no en banc petition found; the petition says the court's sua sponte en banc briefing order was withdrawn).
- `same-question.json`: lists No. 26-104 at score 1.0, status granted. I confirmed with `fedcourts query --docket-number 26-104` that it is the government's petition from the Second Circuit, granted Oct 1, 2026 on one distribution, not yet decided. My forecast rests on that row; it is a same-question text match, not a `Vide` link, but the petition itself names 26-104 as the lead case.

## How I got the number

This is a hold petition, so its disposition is almost entirely derivative of 26-104:

- If the government prevails in *Barbosa da Cunha* (even in part), the Ninth Circuit's contrary judgment gets a GVR — a grant for scoring purposes.
- If the government loses, this petition is denied.

So P(grant) is roughly P(the government wins the lead case, or the lead opinion otherwise warrants a remand here). I put the government's chance in the lead case at somewhat better than even, about 0.55. For the government: the textual argument that every "applicant for admission" under 1225(a)(1) is "seeking admission", the description of 1225(b)(2) as a catchall in *Jennings v. Rodriguez*, the Fifth and Eighth Circuits and Judge Bea's dissent, and this Court's general record of siding with the government on immigration-detention statutes. Against: most circuits and the great majority of district courts have rejected the reading; it departs from roughly three decades of agency practice; and it arguably renders the 2025 Laken Riley Act amendment to 1226(c) and the phrase "seeking admission" superfluous. I add about 0.03 for a GVR on some other ground (a narrower or jurisdictional/class-relief ruling in the lead case that still unsettles this class-wide declaratory judgment).

**Base rates.** `context.json` gives band `federal` with `cert_anchor.rate` 0.731 and the `none`-amicus arm at 0.689 (n=151). I sit below both. The federal band's rate reflects the SG's selectivity in filing petitions he expects to win outright; a pure hold petition's fate is instead tied to one coin-flip-ish merits case in which the government is defending a novel position that most lower courts rejected. The band is the right starting point (it is why I am near 0.6 rather than at the paid-docket rate of a few percent), but the case-specific structure is more informative than the pool.

**The call for a response.** No committed table conditions on it. Here I give it almost no weight either way: the respondent waived, and the Court does not GVR or otherwise grant without giving the respondent a chance to respond, so calling for a response to an SG hold petition is close to routine housekeeping rather than a signal of interest. It is mildly consistent with the Court keeping the GVR option open, which it would anyway.

## Other claims

- `relist-increment` 0.97: the petition must be redistributed once the response is in (and again after the lead case is decided).
- `cvsg-increment` 0.005: the United States is the petitioner.
- `summary-disposition-route` 0.95 (conditional on grant): a grant here would almost certainly be a GVR. The residual is a late plenary grant/consolidation, unlikely since the lead case is already granted and the SG asked only for a hold.
- `dissent-from-denial` 0.03 (conditional on denial): a denial would follow a government loss in the lead case, where any dissenters would already have written.
- `order-writers`: near zero for each Justice for the same reason.
- `big_case_score` 0.5: the legal question is among the most consequential immigration questions pending, but this docket will not be the vehicle.

## Uncertainty and where to discount me

- The whole number is a merits guess about another case I have not read the briefing in; my 0.55 for the government could reasonably be anywhere from 0.4 to 0.7.
- The response (due Dec 30) is not on my record; respondent could raise case-specific grounds (the named plaintiff's individual claim is moot; class and declaratory-relief issues) that might lead to a denial even after a government win, or conversely to a Munsingwear-type vacatur. I have not tried to predict its content.
- The decision-below text is truncated at the cap; I relied on the petition's description of it.
- Resolution is likely months away (after the lead case is decided, probably by end of June 2027).

Retrieval: corpus lookups only (see `retrieval.md`); no web search and no CourtListener MCP call. I did not read the case-level `summaries/` files, which are not among the named inputs.
