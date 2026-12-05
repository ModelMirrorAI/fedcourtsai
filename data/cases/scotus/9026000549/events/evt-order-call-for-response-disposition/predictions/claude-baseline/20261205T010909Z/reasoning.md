# Reasoning — No. 26-549, Allyn-Feuer v. Doe (response-requested moment)

**P(grant) = 0.11; call: denied.**

## What I read
- Snapshot `2026-12-04.json`: paid petition from the Fifth Circuit (No. 25-40204), filed Oct 19 2026; the United States waived its response Nov 19; distributed Nov 24 for the Dec 11 conference; **response requested Dec 3 (due Jan 4, 2027)**. One distribution, no amicus briefs, no CVSG, no Vide links.
- `petition.txt` and `questions-presented.txt` (full text, not truncated). No response is on the record, and I infer nothing about what it will say.
- `lower-court-docket.txt` held only case numbers and dates (no opinion, no en banc reading), so my read of the decision below comes from the petition and its appendix.
- `same-question.json`: empty list — no pending or granted petition on a matching question, so no hold theory.

## Anchor
`context.json` freezes band `baseline` (sal-v10) with `cert_anchor.rate` = 0.052 (reached rate, ten prior Terms). The amicus-line reference (arm `none`) is 0.027. The committed `metrics/statpack.md` band table is headed sal-v9, not sal-v10, so by the prompt's rule it is no anchor for the band by name; the fallback is the private class floor, which is `baseline`'s reached rate — about 4–6% per Term in the rows shown, i.e. the same figure as the frozen anchor. I flagged the version mismatch (info).

## Adjustments
No committed table conditions on a called-for response, so this is judgement:
- **Up — the call itself.** The government waived, and at least one Justice wanted an answer before the conference. That removes the petition from the mass of baseline petitions denied unread. My own sense of the population is that a called-for response lifts a paid petition to roughly the high single digits to low teens; that is a remembered order of magnitude, not a committed base rate.
- **Up — the petition's substance.** One clean statutory question (does 28 U.S.C. § 2680(c)'s detention-of-goods exception bar intentional-tort claims covered by § 2680(h)'s law-enforcement proviso), decided on the pleadings, outcome-determinative. The panel itself, per the petition, called the consequence "troubling" (agents may have "carte blanche" at checkpoints), and Judge Oldham concurred in the judgment only. The Court recently and unanimously took up the proviso in *Martin v. United States* (2025). Counsel is a law-school Supreme Court clinic. The petition's point that *Egbert* closes the Bivens route raises the importance.
- **Down — the split is thin.** It is the Fifth Circuit's *Jeanmarie* line against one 1994 Ninth Circuit decision (*Gasho*), where the petition itself concedes the government apparently conceded the point and where *Jeanmarie* described itself as consistent with *Gasho*. A two-circuit, 30-year-old conflict of arguable depth is easy for the Solicitor General to minimise.
- **Down — vehicle.** The decision below is an unpublished per curiam. The facts are mild (a shove toward a bench, a 25-minute detention), and the government can argue the claims fail on other grounds.
- **Down — the respondent is the United States.** The Solicitor General's oppositions are effective; most petitions with a called-for response are still denied.

Net: roughly double the frozen anchor, 0.11.

## Other claims
- `relist-increment` 0.97: the petition will be redistributed once the response is in (the harness masks this at this moment).
- `cvsg-increment` 0.005: the United States is the respondent; there is nobody to invite.
- `summary-disposition-route` 0.15 (conditional on grant): a GVR would need the government to confess error or an intervening decision; possible but not the main path. A grant would most likely be plenary.
- `dissent-from-denial` 0.06 (conditional on denial): above the tiny background rate because of the remedy-gap theme that Justices Gorsuch, Sotomayor and Jackson have written on, but separate writings on denials remain rare. `order-writers` is consistent with this.
- `big_case_score` 0.35: meaningful for federal law-enforcement accountability at the border, but a narrow statutory question.

## Where to discount me
The lift for a called-for response is my judgement with no committed table behind it. I did not read the Fifth Circuit opinion or *Gasho* independently; the split characterisation comes from the petition, which is advocacy. One corpus query returned only generic recent grants and did not inform the number. No forecast by anyone else was sought or seen.
