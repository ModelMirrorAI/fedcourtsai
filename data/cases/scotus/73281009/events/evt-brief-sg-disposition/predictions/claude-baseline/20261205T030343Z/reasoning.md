# Reasoning

**Number: P(any grant) = 0.80.**

## What I read
Snapshot `2026-12-03.json`; `context.json` (forward mode, band `high`, 2 distributions, CVSG 2026-06-29); the related `Vide` docket `record/related/25-962.json` (RNC's petition, same trajectory); `questions-presented.txt`; `sg-invited-brief.txt` (table of contents, questions presented, section C and the conclusion in full; the rest skimmed); the Eakin brief in opposition for its vehicle points; `party-letter.txt`; `lower-court-docket.txt`. I did not read the appendix or the decision below in full, and relied on the petition's and the SG's descriptions of the Third Circuit ruling.

## What the Solicitor General recommended
**Grant both petitions**, with the questions presented reformulated into two: (1) whether the *Anderson-Burdick* framework applies to nondiscriminatory time/place/manner rules for casting ballots, and (2) if so, what scrutiny applies to a non-severe burden. The brief says the decision below is wrong, calls the case an excellent vehicle, asks that it be resolved this Term, expressly opposes a GVR in light of *Coalfield Justice*, and answers the mootness objection based on the pending state case *Baxter*.

## Anchors
- `cert_anchor.rate` for the `high` band: 0.346. `cert_amicus_line` (`some` arm, n=501): 0.351.
- Statpack CVSG cut (paid scored segment): 166 resolved, granted 29.5% + GVR 6.0% = 35.5% grant family. It pools every CVSG whatever the SG said.

No committed table splits by the SG's recommendation, so the move from ~0.35 to 0.80 is my judgement. It rests on:
1. General knowledge (not a committed figure) that the Court follows an invited SG recommendation to grant in a large majority of cases, roughly four in five.
2. The petitioner is a State defending its own election statute, supported by the RNC's parallel petition, three cert-stage amicus entries here and more on 25-962 (including a multistate brief).
3. The Court's own conduct: it called for a response after every respondent waived, then called for the SG rather than deny.
4. Rehearing en banc was denied over two dissents, and the petition alleges a circuit conflict on scrutiny levels under *Anderson-Burdick*.
5. Three Justices already wrote on this same date requirement in *Ritter v. Migliori* (2022), albeit on a statutory theory.

## Why not higher
- *Baxter*, the pending Pennsylvania Supreme Court case on the state constitution, could remove the date requirement and complicate or moot the case; the Court might hold the petitions or deny. A web search found no decision in *Baxter* yet, consistent with the SG brief.
- The respondents argue the split is shallow and the ruling fact-bound; the SG's reformulated questions are broader than what was litigated below, which some Justices may find unattractive.
- A grant family outcome via GVR or vacatur still counts as a grant for `probability`, so those do not lower the number, only the label's accuracy.

## Other claims
- `relist-increment` 0.97: after an invited brief the petition must be redistributed before any order; only a withdrawal or dismissal would prevent it.
- `cvsg-increment` 0.01: already called for; vacuous.
- `summary-disposition-route` 0.12 (conditional on grant): see the forecast document; the SG opposes GVR.
- `dissent-from-denial` 0.50 (conditional on denial): high because a denial against the SG and a State on an election law that three Justices have already written about would likely draw a writing; tempered because a denial driven by mootness would not.
- `order-writers`: unconditional and small; roughly P(deny) × P(writing) concentrated on Alito, Thomas and Gorsuch, with a little mass on Sotomayor and Jackson for a dissent from a summary disposition.

## Where to discount me
The follow-the-SG rate is from memory rather than the statpack. The corpus query I ran returned only generic granted priors and did not inform the number. I did not check the Court's live docket page; nothing I saw claims this petition has been decided.
