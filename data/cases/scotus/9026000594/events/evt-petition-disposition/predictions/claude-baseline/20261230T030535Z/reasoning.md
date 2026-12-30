# Reasoning — Citibank, N.A. v. Climate United Fund (No. 26-594)

**P(any grant) = 0.58.**

## What I read
Snapshot `2026-12-30.json`; `context.json` (forward mode, band `baseline`, one distribution, no CVSG, 0 cert-stage amici on this docket); the petition, QP, cert reply, the en banc D.C. Circuit judgment (`decision-below.txt`, which matches the judgment the petition describes: Aug. 4, 2026, Nos. 25-5122/25-5123), the headings and structure of the two briefs in opposition (skimmed, not read in full), and the related `Vide` docket 26-589 (*Zeldin v. Climate United Fund*, the Solicitor General's petition from the same judgment).

## Why the frozen anchor is a poor fit
The frozen `cert_anchor` for a baseline-band petition is 5.2% (amicus-none line 2.7%). I depart from it sharply, because this petition's fate is almost entirely derivative of the government's companion petition, No. 26-589 (relation `Vide`), and the petition itself says so: Citibank "takes no position" on the underlying dispute and asks the Court to grant "if the Court accepts the government's request." The reply notes no respondent argues for denial of this petition if the government's is granted. Both petitions are distributed for the same conference (Jan. 8, 2027).

## The chain
1. **P(26-589 granted) ≈ 0.72.** Federal-petitioner petitions sit in the statpack's `federal` band, whose reached rate over prior Terms runs roughly 48–96% per Term (e.g. OT2025 57.1% n=28, OT2024 62.5% n=16, OT2023 86.7% n=30). Case-specific pluses: an en banc D.C. Circuit judgment against the government, about $20 billion at stake, two amicus briefs supporting the government (West Virginia et al.; Senator Capito et al.), and the Court's two interim-docket rulings (*Department of Education v. California*, *NIH v. APHA*) siding with the government on Tucker Act channeling of grant-termination claims — a question the SG calls recurring. Minuses: the posture is a preliminary injunction; the en banc judgment is fractured (6–4 on paragraph two on an IRA ground, the rest affirmed by an equally divided court), the grant structure is concededly unusual (funds already disbursed into grantee-titled accounts), and the OBBBA repeal complicates the vehicle. I have not read the government's petition or the BIO in 26-589 beyond search snippets.
2. **Given a grant in 26-589:** I put ~0.65 on the Court granting this petition too and consolidating (the usual treatment of a co-defendant's petition from the same judgment, and Citibank's Tucker Act/derivative-injunction issue would need resolving), ~0.25 on a hold followed by a GVR if the government prevails (≈0.75) or a denial if not, and ~0.10 on an outright denial as factbound (the grantees' lead BIO argument).
3. **Given a denial in 26-589:** this petition is denied (≈0.98).

0.72 × (0.65 + 0.25 × 0.75) ≈ 0.60; shaded slightly to 0.58 for the unread government-side papers and for the possibility that the Court limits review to the government's questions.

## Other claims
- `relist-increment` 0.45: the docket shows one distribution. A straight grant on Jan. 8 (the last conferences that fill the April calendar often grant without a relist, and the SG waived the 14-day period to make this conference) adds none; a relist-before-grant, a hold (redistributed after the lead case), or a lingering denial with a writing adds one.
- `cvsg-increment` 0.01: the United States is already a party.
- `summary-disposition-route` 0.25 (conditional on grant): the hold-then-GVR path as a share of the grant family.
- `dissent-from-denial` 0.15 (conditional on denial): a denial of both petitions could draw a noted dissent given the interim-docket history; a denial of only this one would not.
- `order-writers`: low single digits across the bench.

## Where to discount me
The whole number rests on my estimate for a companion I have read only through its docket and snippets. No same-question list was provisioned. `lower-court-docket.txt` is thin (no rehearing data, as expected for an en banc judgment) and did not move the forecast.
