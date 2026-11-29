# Reasoning — scotus/9026000541, evt-petition-disposition (cert, moment: distribution, forward)

**Number: P(any grant) = 0.55, label `gvr`.**

## What I read
- Snapshot `record/snapshots/2026-11-29.json`: paid petition from CA1 (No. 25-1817, judgment July 21, 2026); filed Oct 15, docketed Oct 22; Massachusetts waived Oct 26; distributed Oct 28 for the Nov 13 conference; **response requested Nov 6** (due Dec 7). One distribution, no CVSG, no amici.
- `record/context.json`: band `baseline` (sal-v9), `cert_anchor.rate` 0.0518, amicus line (`none` arm) 0.0269, mode `forward`, no cutoff.
- `questions-presented.txt` and `petition.txt` (read the front matter, the Second Amendment section's framing, and the closing section). No BIO exists yet. `decision-below.txt` (CA1 opinion, Aframe, J., with Lynch and Dunlap) and `lower-court-docket.txt`; the opinion matches the judgment the petition describes. `same-question.json` lists no matches (empty list).

## Why far above the anchor
The band anchor (about 5%) and the statpack cuts (relist-bucket 1: granted 8.3% + gvr 5.3%, n=2546) describe ordinary petitions. This one is not ordinary in one specific way: its first question is the very question the Court granted on June 30, 2026 in Nos. 25-238 and 25-566 (whether the Second and Fourteenth Amendments protect possession of AR-15-platform and similar semiautomatic rifles). I confirmed the grant through the corpus (`fedcourts query --docket-number` shows both rows `granted`, `date_cert_granted` 2026-06-30, merits briefing under way) and a web search (argument set for Dec 2, 2026). The CA1 decision below disposed of the Second Amendment claim only by applying *Capen v. Campbell* as law of the circuit, and *Capen* upheld Massachusetts's ban on reasoning of the same family as the decisions under review. That is the textbook posture for a hold and, if the lead cases come out for the challengers, a GVR. This public, pre-snapshot fact about the lead cases is the decisive input to my number.

The call for a response after a waiver supports that reading: it shows someone at the Court wants the petition handled properly rather than denied off the waiver list — though the bar for a call is low and I do not weight it heavily on its own.

## Arithmetic
- P(the petition is held rather than denied outright before the lead decision) ≈ 0.90. The discount is for vehicle defects the State will press: a facial challenge dismissed on the pleadings, the as-applied theory held waived, no rehearing sought, a thin counselled petition that expressly declines to repeat the lead cases' arguments and leans on a militia/military-arms theory. The Court's hold practice is generous, and a GVR does not need a good vehicle, so the discount is small.
- P(the lead decision disturbs the judgments below in a way that undermines *Capen*) ≈ 0.68. Four Justices have publicly signalled doubt about AR-15 bans (the *Snope* denial writings), and a grant after years of declining suggests they expect a fifth vote; but that is inference, the argument has not happened, and a pending suggestion of mootness in No. 25-238 adds procedural noise (the consolidated Connecticut case should still let the Court reach the question).
- P(GVR | held and lead disturbed) ≈ 0.90.
- Product ≈ 0.55. Plenary grant contributes nothing material.

## Other claims
- `relist-increment` 0.97: one distribution on record and a response called for; a second distribution follows the response almost mechanically. The residual is a dismissal or withdrawal first.
- `cvsg-increment` 0.01.
- `summary-disposition-route` 0.97 (conditional on grant): any grant here is a GVR.
- `dissent-from-denial` 0.04 (conditional on denial); `order-writers` kept consistent, a few percent at most per Justice, Thomas highest.

## Where to discount me
- The whole number rides on the lead cases' outcome, which I am estimating without the argument. If the Court affirms, this is a denial and I am on the wrong side at 0.55.
- I have not seen the State's response. If it identifies an independent ground (e.g. the waiver or pleading defects make the lead decision irrelevant), the Court could deny even after a challenger win; I priced that at about 10% of that branch.
- The Court could decide the lead cases narrowly (e.g. vacate on methodology) — that still usually yields a GVR here, which is why 0.68 is P(disturbed), not P(bans struck down).
- I did not check whether *Capen* itself has a pending or held petition.
- No forecast of this case by anyone else surfaced; I did not look for one.
