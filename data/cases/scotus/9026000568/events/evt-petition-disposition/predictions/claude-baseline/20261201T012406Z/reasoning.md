# Reasoning for my numbers

**P(any grant) = 0.62; predicted disposition `gvr`.**

## What I read
- Snapshot `2026-12-01.json`: SG petition filed Oct 28, 2026; respondent waived Nov 16; distributed Nov 24 for the 12/11/2026 conference; **response requested Nov 30** (due Dec 30). Paid, non-capital, from CA9 (No. 25-6842, judgment July 30, 2026).
- `petition.txt` and `questions-presented.txt`: one QP, whether 8 U.S.C. 1225(b)(2)(A) mandates detention pending removal proceedings of noncitizens present without admission. The petition's "reasons for granting" section is a single paragraph: the Court already granted certiorari on this question in *Rhoney v. Barbosa da Cunha*, No. 26-104, and the government asks only that this petition be **held** and then disposed of as appropriate.
- `same-question.json`: lists 26-104 at score 1.0, status `granted`. I confirmed with `fedcourts query --docket-number 26-104` (granted 2026-10-01, from CA2, federal petitioner, not yet decided). This row is a text match, not a `Vide` link, but the petition itself names the case, so I rely on it. This is decisive for the forecast.
- `decision-below.txt` (truncated) and `lower-court-docket.txt`: a published, divided CA9 opinion affirming class-wide judgment against the government; per the petition, CA9 withdrew a sua sponte en banc briefing order and stayed its mandate pending *Barbosa da Cunha*. The petition's appendix text records that other circuits are split in both directions.
- No brief in opposition exists yet (response requested, not filed).

## Anchors
- `context.json`: band `federal`, `cert_anchor.rate` 0.731; amicus-line reference (arm `none`) 0.689. Statpack federal-band `reached` rates by Term range 48%-96%.
- These are rates for SG petitions generally. I do not adopt them wholesale because this petition's fate is tied almost one-for-one to the lead case's merits outcome.

## How I got to 0.62
The petition's outcome is essentially: GVR if the government wins (or the Court vacates/reasons in a way that unsettles CA9's decision) in *Barbosa da Cunha*; denial if the Court affirms CA2 on the same reading CA9 adopted.
- For the government: it is the petitioner in the lead case and the Court took its petition; the Court reverses in roughly two-thirds of argued cases and the SG as petitioner does better; the textual argument (1225(a)(1) deems anyone present without admission an "applicant for admission", and 1225(b)(2)(A) says such persons "shall be detained") has real appeal to the textualist majority; two circuits have accepted it.
- Against: most courts that have reached the question rejected the government's reading; it departs from decades of agency practice; it strains "seeking admission" and renders parts of 1226(c) (including the recent Laken Riley Act amendment) largely superfluous; the Court took the case because of a square split, which says little about direction.
- I put the government's chance of prevailing in the lead case near 0.57-0.60, and add a little for GVR-on-other-grounds scenarios (a narrow or partial ruling, a jurisdictional or remedial holding relevant to the class judgment here), net of a small chance of dismissal/mootness. Result: 0.62, somewhat below the 0.73 band anchor.

## Other claims
- `relist-increment` 0.97: a response was just called for; the petition must be redistributed once it is in, and again after the lead case is decided.
- `cvsg-increment` 0.003: the United States is the petitioner.
- `summary-disposition-route` 0.96 (conditional on grant): a held follower is GVR'd, not argued. Residual is for a plenary grant if the lead case washes out.
- `dissent-from-denial` 0.03 (conditional on denial) and low `order-writers` numbers: writings on held-case clean-up orders are rare; slightly higher numbers for the Justices most likely to write on an immigration-detention order either way.
- `big_case_score` 0.5: the legal question is very big; this docket is a follower.

## Where to discount me
- The number is mostly a forecast of the merits in a case whose briefs and argument I did not read; I did not retrieve the lead case's briefing or live docket.
- I rely on my own recollection of the circuit landscape beyond what the petition appendix states; I have not verified counts.
- The call for a response after a waiver is the Court's usual step before it may grant relief (including a GVR) against a party; I read it as consistent with a hold and not as independent evidence of a plenary grant. No committed table conditions on it.
- Timing: resolution likely not until mid-2027.
