# Reasoning — scotus/9026000662, evt-petition-disposition (cert, moment: distribution, forward)

**P(grant) = 0.012.**

## What I read
- Snapshot `record/snapshots/2026-12-06.json`: paid petition No. 26-662 filed Nov 18, 2026 (docketed Nov 20); respondent Highland **waived** its right to respond Nov 24; distributed Dec 2 for the Jan 8, 2027 conference. No call for a response, no amici, no CVSG.
- `questions-presented.txt` and the petition (truncated at the cap; I read the QPs and skimmed the argument headings, not the full body).
- `decision-below.txt`: a published Fifth Circuit opinion (Graves, J., with Stewart and Wilson), substituted on denial of panel rehearing on Sept 16, 2026, affirming $825,940.55 in inherent-power sanctions against HCRE. It matches the judgment the petition describes (same case number 25-11185, same date, same sanction). `lower-court-docket.txt` shows an en banc petition was filed; its disposition was not found, and no dissent is noted. I rely on the opinion for the character of the ruling: unanimous, heavily fact-driven (the bankruptcy court's findings that the proof of claim was known to be baseless and that withdrawal was sought to dodge depositions), and it treats the fee award as causally tied to the misconduct under an abuse-of-discretion review.
- `same-question.json`: empty list — no pending or granted petition on a similar question, so no hold theory.

## Anchor and adjustments
- `context.json` freezes band `baseline` with `cert_anchor.rate` = 5.18% (reached rate, 10 prior Terms) and `cert_amicus_line` (arm `none`) = 2.69%. The statpack's relist cut shows petitions ending at zero relists granting ~1.8% (granted+gvr, n=10,328 resolved), and the zero-amicus bucket ~3.7% (n=11,215).
- I go well below these because of the single strongest fact on the docket: the respondent waived and the petition was distributed without the Court calling for a response. The Court practically never grants without first requesting a response, so a grant requires (a) a call for response — uncommon for a paid, waived petition — and then (b) a grant from that still-weak position. I put (a) around 6–7% and (b) around 15–20%, giving roughly 1%.
- Case-specific factors, mostly negative: the questions are fact-bound (QP 1 quarrels with a clear-and-convincing bad-faith finding; QP 2 with the application of *Goodyear*'s but-for standard, which the Fifth Circuit purported to apply); the panel was unanimous; the claimed circuit conflict on QP 1 is framed at a high level of generality; and Dondero-affiliated entities are frequent, mostly unsuccessful, petitioners out of the Highland bankruptcy. Mildly positive: published opinion, competent counsel, and QP 2 touches a recurring sanctions-causation issue. Net: slightly above the floor for waived petitions, hence 1.2% rather than ~0.5%.

## Other claims
- `relist-increment` 0.07: resolves on any further distribution; essentially the probability of a call for response (after which redistribution is automatic) plus a small reschedule chance.
- `cvsg-increment` 0.003: private-party sanctions dispute.
- `summary-disposition-route` 0.35 (conditional on grant): close to the general cert-order share of grants; no intervening decision identified, but a *Goodyear*-based summary vacatur is a conceivable form for a grant here.
- `dissent-from-denial` 0.01 and small per-Justice `order-writers` numbers consistent with it.

## Caveats
- The statpack's rendered band table is headed `sal-v9` while my context says `sal-v10`; I used the frozen `cert_anchor` (pooled under my version by the harness) and noted the mismatch in `flags.json`. The baseline-class floor and the frozen anchor are about the same number, so nothing turns on it.
- I did not read the full petition body, so my read of the claimed split's strength rests on the QP framing and the decision below. No brief in opposition exists to test it.
- No CourtListener MCP or web retrieval was used; corpus queries added nothing case-specific.
