# Reasoning — scotus/9026000520 (No. 26-520), Edstrom v. St. Nicks Alliance Corp.

**P(grant) = 0.003; call: denied.**

## What I read
- Snapshot `2026-12-06.json`: paid petition, docketed Oct 19 2026 (petition dated Mar 12 2026), from the New York Appellate Division, First Department (decision May 13 2021; Court of Appeals leave denied Dec 2025). Response was due Nov 18 2026; the docket shows no brief in opposition, no waiver entry, no amicus, no call for a response. One distribution (Dec 2 2026, for the Jan 8 2027 conference).
- `petition.txt` / `questions-presented.txt` (OCR-derived; I rely on them for the argument only). No BIO was provisioned because none is on the docket.
- `context.json`: forward mode, band `baseline`, `cert_anchor.rate` 0.0518, `cert_amicus_line` (arm `none`) 0.0269. `same-question.json` lists no matching petitions.
- `metrics/statpack.md` relist cut: petitions ending at relist bucket 0 resolve granted 1.3% / GVR 0.5%.

## Why far below the anchor
The band anchor (~5%) and the no-amicus line (~2.7%) describe the whole baseline population, which includes well-lawyered petitions with real splits. This one sits at the very bottom of it:

1. **No one asked for a response.** The petition went to conference with no BIO and no call for a response. The Court essentially never grants without a response, so a grant would first require a call for response (which would show as a further distribution). That has not happened in the pre-conference window so far.
2. **Drafting and presentation.** The body of the petition is roughly three pages. The questions presented are ungrammatical and framed largely in terms of state-law quiet enjoyment and New York Real Property Law § 235-b; the jurisdictional statement cites only "Article III" rather than 28 U.S.C. § 1257. The cover has typographical defects.
3. **State-law core, poor vehicle.** The questions ask whether a landlord has a duty under state and common law to police tenant-on-tenant harassment. The federal FHA hook is asserted but it is not clear from the petition that the state courts decided a federal question; the ruling under attack is a 2021 intermediate-court decision, reached here only after a remand judgment and a 2025 denial of leave.
4. **The claimed split is stale and thin.** The petition cites Wetzel (7th Cir. 2018) against Francis v. Kings Park Manor (2d Cir.), citing the 2019 panel opinion rather than the 2021 en banc decision. The Court has not taken this issue in the years since, and a state-court case resting on state landlord-tenant law is a weak place to take it up.
5. No amici, no repeat Supreme Court counsel, no federal or state party.

## Uncertainty / discounts
- I did not read the appendix opinions in detail; the lower-court reasoning is taken from the petition's own description.
- Residual probability covers a surprise call for response followed by a grant or GVR. I see no pending case that would make this a hold candidate (the same-question list is empty).
- One corpus query (2020s SCOTUS grants) was run for shape only; the returned grants were all professionally briefed cases with institutional parties, unlike this one. It did not move the number.

Secondary claims: relist-increment 0.03 (a call for response or reschedule is the main path); CVSG 0.002; summary route conditional on grant 0.4 (if anything happened it would as plausibly be a GVR as plenary review); dissent from denial 0.004.
