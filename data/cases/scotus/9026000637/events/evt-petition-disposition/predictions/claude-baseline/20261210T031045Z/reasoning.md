# Reasoning — Vermont Information Processing, LLC v. NLRB (No. 26-637)

**P(grant) = 0.01; predicted disposition: denied.**

## What I read
- Snapshot `2026-12-10.json`: paid petition from the D.C. Circuit (decision May 26, 2026; rehearing denied Aug. 12, 2026), filed Nov. 10, 2026; the NLRB (through the Solicitor General) **waived its response** on Dec. 2; distributed once, for the Jan. 8, 2027 conference. No amicus briefs, no call for a response, no CVSG.
- `petition.txt` (body read in full; the appendix is truncated by the pipeline cap, so I relied on the petition's own description of the decision below rather than the opinion text) and `questions-presented.txt`.
- `context.json`: band `baseline`, `cert_anchor.rate` 0.052, `cert_amicus_line` (arm `none`) 0.027. `same-question.json` lists no matches.

## Anchor and adjustments
The frozen band anchor is about 5.2%, and the no-amicus arm about 2.7%. The statpack's relist cut shows petitions that end at a single distribution are granted or GVR'd about 1.8% of the time (n = 10,328 resolved). I go well below the band anchor, to about 1%, because nearly every case-specific signal points down:

1. **Response waived, no call for a response yet.** The Court essentially never grants without a response; a grant would first require a Justice to call for one. The government's waiver signals that it sees the petition as unthreatening.
2. **Vehicle problem conceded by the petition's own structure.** The D.C. Circuit majority did not reach the Thryv remedy's legality; it held the statutory challenge unpreserved under 29 U.S.C. § 160(e) and the Seventh Amendment challenge unpreserved as well (the petition admits the latter was not in its exceptions and relies on "extraordinary circumstances"). QP 1 is therefore a fact-bound dispute over how to read one party's exceptions; the claimed "split" on preservation is a comparison of different records (the petition itself says the "preservation records ... differ"). QP 2, the real split (3d/5th/6th vs. 9th), was not decided below. QP 3 is a fact-bound substantial-evidence complaint.
3. **The Court has just passed on the same underlying question twice.** Per the petition and confirmed in the corpus: *Macy's Inc. v. NLRB*, No. 25-627 (Paul Clement for petitioner, amici, two distributions) was denied June 15, 2026, and *PG Publishing v. NLRB*, No. 25-1192 (a Thryv case with a preservation holding) was denied Oct. 5, 2026 after one distribution. A better-lawyered, better-supported vehicle on the merits question failed months ago.
4. **This Court already denied the petitioner's stay application** (Sept. 16, 2026, per the petition), which required at least an implicit look at the prospects for certiorari.
5. **Shifting agency position.** The petition says the Board "has declined to defend" Thryv in this Court and that Board members are open to reconsidering it — which reduces the need for the Court to step in and makes the issue likely to resolve administratively.
6. **Small practical stakes.** One employee who promptly found new work; the Board itself says Thryv relief is unlikely to be meaningful.

Upward factors, which keep me above zero: a dissent by Judge Walker reaching both preservation and merits; a genuine circuit split on the merits question; a majority of Justices plausibly sceptical of the Thryv remedy; and a small chance the government changes posture (e.g., the Board abandons Thryv and the Court GVRs).

## Sub-claims
- **relist-increment 0.06**: a further distribution would most likely come from a call for a response (I put that at roughly 4–5%) or a relist for a writing; otherwise the petition is denied off the Jan. 8 conference list.
- **cvsg-increment 0.002**: the federal government is the respondent; a CVSG is essentially unavailable.
- **summary-disposition-route 0.35 (conditional on grant)**: if anything happens here, a GVR following a change in the Board's position or an intervening decision is about as plausible as plenary review of a preservation question; plenary still slightly favoured given the split and the dissent below.
- **dissent-from-denial 0.03**: Justices Gorsuch or Thomas could note something on the Thryv question, but they did not obviously do so on better vehicles, and the preservation barrier makes this a poor occasion.

## Uncertainty and discounts
- I did not read the D.C. Circuit opinion itself (appendix truncated; no `decision-below.txt` staged); my account of it comes from the petitioner, who has every incentive to make preservation look close.
- I do not know whether any Justice wrote on the *Macy's* denial; I did not look it up.
- No forecast of this case by anyone else was sought or seen. No outcome information surfaced.
