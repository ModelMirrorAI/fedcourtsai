# Reasoning — Flagstar Bank, N.A. v. Kivett, No. 25-1350 (sg-brief moment)

**P(any grant) = 0.55; label `gvr`.**

## What the record shows
- Snapshot `2026-12-09.json` (forward mode, date cut 2026-12-09): petition filed 1 Jun 2026; respondents waived; the Court requested a response (15 Jun); BIO 30 Jul; reply 19 Aug; distributed for the 28 Sep 2026 conference (two distribution entries, one a reschedule); CVSG 5 Oct 2026; the Solicitor General's brief filed 8 Dec 2026, marked VIDED. One private amicus brief (Bank Policy Institute et al.) plus the SG's.
- QP: whether the National Bank Act preempts state interest-on-escrow laws such as Cal. Civ. Code § 2954.8(a). The Ninth Circuit (published, Oct. 2025) held California's law not preempted after the 2024 remand in *Cantero v. Bank of America*, 602 U.S. 205.
- `sg-invited-brief.txt` (read in full for its recommendation; it is a single brief covering Nos. 25-1004, 25-1313 and 25-1350). **The Solicitor General recommends: grant the petition in *Cantero* (No. 25-1313, the Second Circuit's post-remand decision finding preemption) and HOLD this petition (and the rehearing petition in *Citizens Bank v. Conti*, No. 25-1004) pending *Cantero*, then dispose of it as appropriate.** On the merits the United States sides with the banks (the Act preempts these laws), agrees the 1st/9th v. 2d Circuit conflict is real and important, and says *Flagstar* is the weaker vehicle because the Ninth Circuit mostly asked whether its own *Lusnak* precedent survived *Cantero* rather than doing the comparative analysis.
- `record/related/25-1313.json` (relation `vided-amicus`, 1 shared brief — I read the docket and it is a true companion: same CVSG date, same SG brief): *Cantero* is fully briefed, CVSG'd the same day, with state and state-bank-supervisor amici.
- BIO and reply skimmed for the vehicle dispute: respondents urge denying all three; petitioner argues Flagstar is the ideal vehicle.

## How I got to 0.55
Anchors: `cert_anchor.rate` 0.346 (band `high`, sal-v10); the statpack CVSG cut (paid scored segment, n=166 resolved): granted 29.5% + GVR 6.0% = 35.5% grant family; the amicus-line reference 0.351. No committed table splits by the SG's recommendation, so the rest is my judgement, built as a path decomposition:

1. **The Court takes the question via *Cantero* and holds this petition (~0.76).** The SG's grant recommendations are followed in the large majority of cases, the split is acknowledged by the United States, and the Court took exactly this route in 2023–24 (granted *Cantero*, held *Flagstar*, then GVR'd it — that history is my recollection, corroborated by the SG brief's account of the prior round). A held petition is then resolved by the merits result: if the Court holds interest-on-escrow laws preempted (the SG's position, the Second Circuit's result) or announces a refined standard, the Ninth Circuit's judgment gets a GVR; if the Court holds no preemption, this petition is denied. I put P(GVR-warranting result | Cantero decided) at about 0.60: the United States and OCC support preemption and the 2024 opinion's emphasis on comparing against *Franklin*/*Fidelity*/*Barnett Bank* reads somewhat bank-friendly, but that opinion was unanimous in vacating a pro-bank ruling, two circuits have since found no preemption, and several Justices are sceptical of broad preemption. → ~0.46 via GVR.
2. **The Court grants this petition outright, alongside or instead of *Cantero* (~0.09).** Opposite judgments on near-identical 2% statutes make a consolidated grant plausible, and petitioner presses the vehicle point, but the SG argues against it and the Court took only one vehicle last time.
3. **The Court denies everything (~0.15)**, e.g. to let the post-*Cantero* case law percolate (respondents' position; note the Court already denied *Citizens* in April 2026 before the Second Circuit's remand decision completed the split).

Sum ≈ 0.09 + 0.46 = 0.55. The label is `gvr` because it is the single most probable grant-family route (~0.46) and slightly more probable than a denial (~0.45, counting both the deny-all path and the post-merits denial).

## Uncertainty / where to discount me
- The number is dominated by a merits forecast of a case not yet granted; my 0.60 could reasonably be 0.45–0.70, moving the bottom line between ~0.43 and ~0.62.
- Resolution will be slow (likely mid-2027 or later) if the hold happens.
- I did not read the decision below or the petition in full; I relied on the QP, the SG brief's description of the three decisions, and the vehicle sections of the BIO and reply.
- Increment claims: the docket shows 2 distribution entries; a post-SG-brief redistribution is near-certain (0.97). The CVSG claim is vacuous here (already issued). Summary route | grant = 0.82 (GVR share of my grant mass). Dissent/statement | denial = 0.04.

Retrieval: one corpus docket lookup (No. 25-1004) and one filtered query; no web or CourtListener MCP calls. See `retrieval.md`.
