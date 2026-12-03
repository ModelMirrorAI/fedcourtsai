# Reasoning — scotus/9026000700 (No. 26-700, Mullin v. Buele Morocho), arrival moment

**P(any grant) = 0.55; predicted route: GVR.**

## What I had
- Snapshot `2026-12-03.json`: a paid petition by the Solicitor General (federal petitioners), filed Nov 25 2026, docketed Dec 2 2026, from the Third Circuit (Nos. 26-1150, 26-1454, judgment Aug 28 2026). Zero distributions, no CVSG, response due Jan 4 2027. The docket is paper-only (Rule 34.6), so no petition, questions presented, or opposition was staged; `same-question.json` has `petitions: null`. I am forecasting from the docket, the decision below, and related dockets — not from the petition's own text.
- `decision-below.txt` (CourtListener match; caption, case numbers and date agree with the SCOTUS docket, so I treat it as the judgment under review). A precedential 2–1 Third Circuit opinion (Shwartz, joined by McKee; Mascott dissenting) affirming habeas grants: noncitizens who entered without inspection years ago are not "seeking admission" and so are not subject to no-bond detention under 8 U.S.C. § 1225(b)(2)(A); the opinion's opening says the detentions violated both the INA and due process. The opinion itself catalogues the split: 1st, 2d, 6th, 7th, 9th, 10th, 11th Circuits against the government; 5th and 8th for it; and notes cert petitions pending in Nos. 25-1415, 26-43 and 26-104.
- `lower-court-docket.txt`: no en banc petition found. Not material to my number.

## What retrieval added (forward mode), and it was decisive
- Corpus lookup and the Court's own docket page show **No. 26-104, Rhoney v. Barbosa da Cunha (CA2), the government's petition on the same statutory question, was GRANTED on Oct 1 2026**; the government's merits brief was filed Nov 30 2026. This predates my snapshot and is legitimate forward signal.
- Corpus rows for the two sibling petitions on the same question — No. 25-1415 (government petition from CA6, Lopez-Campos) and No. 26-43 (noncitizens' petition from CA5, Buenrostro-Mendez) — show each distributed for the same Sept 28 conference, with no disposition and no further distribution as of late November. That is the signature of petitions being held for the lead case.

So this petition is almost certainly a protective/hold petition. Its fate tracks the merits result in Rhoney: if the government prevails (even partly) on the statute, the Court should grant, vacate and remand here; if the government loses, this petition is denied.

## Anchor and adjustment
- Frozen band `federal`, `cert_anchor.rate` = 0.731 (sal-v10, ten prior Terms). The statpack's rendered band table is headed sal-v9, not my context's sal-v10 (flagged, info); the federal class floor is the anchor either way, and the frozen rate is what I used. The amicus-line reference (`none` arm) is 0.689.
- I move **down** from 0.73 to 0.55 because here the grant probability collapses almost entirely into "does the government win the lead case," not into the SG's usual selectivity. My estimate of that is close to a coin flip, slightly favouring the government:
  - For the government: the Court took the government's petition; § 1225(a)(1)'s "deemed" applicant-for-admission definition gives a serious textual argument that several Justices will likely accept; Jennings v. Rodriguez called § 1225(b)(2) a catchall for applicants for admission; SG-as-petitioner historically wins well over half the time; dissents below (e.g. Judge Mascott here) show the position has traction.
  - Against: seven-plus circuits, across ideological lines, reject the reading; Jennings also described § 1226 as covering aliens already in the country; decades of contrary agency practice; the superfluity argument (mandatory-detention provisions in § 1226(c) would do little work).
- Small additions on the grant side: a narrow or mixed ruling could still lead to a GVR; the Third Circuit also rested on due process, but a statutory reversal would still ordinarily produce a GVR. Small subtractions: mootness or dismissal (respondents were released; removal proceedings may end), and the possibility the Court simply denies after a splintered decision.

## Other claims
- `relist-increment` 0.97: the snapshot shows zero distributions; a paid petition is distributed at least once unless withdrawn/dismissed first.
- `cvsg-increment` 0.005: the United States is the petitioner.
- `summary-disposition-route` 0.95 (given a grant): a grant here is overwhelmingly a GVR in light of Rhoney, not plenary review; the residual is consolidation or a separate grant on the due-process holding.
- `dissent-from-denial` 0.03 (given denial): a denial would follow a government loss in the lead case; noted dissents on such follow-on denials are rare.
- `order-writers`: small per-Justice numbers, consistent with the above.

## Where to discount me
- I never saw the petition or its questions presented (paper-only docket); I infer from the decision below and the sibling dockets that it presents the same § 1225(b)(2)(A) question and asks to be held. If it instead presses something distinct, the hold logic weakens.
- The lead-case merits estimate is judgment, not a base rate, and it drives nearly the whole number.
- I did not look for, and did not see, anyone's forecast of this petition or of the lead case's outcome. A web-search summary mentioned the lead-case grant, which I verified on the Court's docket.
