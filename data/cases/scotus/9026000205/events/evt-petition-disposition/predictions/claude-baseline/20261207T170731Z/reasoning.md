# Reasoning — No. 26-205, USF College Republicans v. Lutnick

**P(grant) = 0.30; call: denied (i.e., summary affirmance).**

## What this docket is
This is not a cert petition but a **direct appeal** from a three-judge district court (M.D. Fla.) under § 209 of Pub. L. 105-119. The appellants (Florida voters, groups, and Rep. Donalds) challenge the Census Bureau's 2020 use of whole-person imputation; the district court dismissed (standing and the four-year limitations period of 28 U.S.C. § 1658(a)), with one judge (Merryday) dissenting, per the reply's citation. On the project's reading, "granted" means probable jurisdiction noted/postponed, or a vacatur/summary reversal; a summary affirmance resolves as `denied` and a dismissal as `dismissed`.

## Inputs used
Snapshot `2026-12-07.json`; `questions-presented.txt`; the appellants' opposition to the motions to affirm (`cert-reply.txt`, read in full); the two motions to affirm (`brief-in-opposition.txt`, skimmed for structure and the grounds urged); `petition.txt` only via its QP section. `same-question.json` lists no matches. No lower-court opinion file was staged; I rely on the parties' descriptions.

## Anchor and adjustments
- Frozen band `high`, `cert_anchor.rate` = 0.349; amicus line (`some`, 3 briefs) = 0.350. Those pools are overwhelmingly discretionary cert petitions, so they fit a mandatory-jurisdiction appeal only loosely.
- **Up:** three distributions (11/13, 12/4, 12/11) — the Court has not simply affirmed at first look. Mandatory jurisdiction means a summary affirmance is a merits ruling, so the Court is somewhat more willing to hear direct appeals than cert petitions. A dissent below. Florida and Texas as amici. The federal appellees themselves concede the limitations holding has "some force" against it and decline to defend it, so one of the two grounds below is shaky.
- **Down:** the Solicitor General (for the federal appellees) moves to affirm on standing and laches; a summary affirmance affirms only the judgment, so the Court can affirm on standing/redressability without endorsing the limitations ruling. The practical posture is poor: relief would mean redoing 2020 apportionment data late in the decade, with at most the 2028 election left by the time of any decision. The repeated redistribution is at least as consistent with a Justice writing or noting a dissent from summary affirmance as with a noting of probable jurisdiction.
- Net: slightly below the anchor, 0.30.

## Other claims
- `relist-increment` 0.45: with a third conference set for 12/11, the matter may resolve on the 12/14 order list; if a writing is in progress it could carry into January.
- `cvsg-increment` 0.01: the United States is already a party.
- `summary-disposition-route` 0.25 (given a grant): a vacate-and-remand (e.g., on the conceded limitations point) or the summary reversal the appellants ask for is possible, but a grant most likely means plenary review.
- `dissent-from-denial` 0.60 (given summary affirmance): the relists and the subject suggest one or more Justices would note that they would note probable jurisdiction; `order-writers` puts the weight on Thomas, Gorsuch and Alito, with small numbers elsewhere. A bare notation may not count as "writing", so the per-Justice numbers are lower than the existence claim.

## Uncertainty
I did not read the district court's opinion and only skimmed the motions to affirm. The base rate for relisted direct appeals is not published in the statpack; my adjustment is judgment. I ran no web search and know nothing of this case's outcome.
