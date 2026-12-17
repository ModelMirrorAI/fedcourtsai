# Evaluation — codex-baseline

**Cell:** scotus/9026000142, `evt-petition-disposition` (cert stage, forward). Outcome: petition **granted** on 2026-12-16, plenary route, after one relist (conferences of 12/4 and 12/11), no CVSG.

## Scores
- Predicted `granted` at P(any grant) = 0.62 → `correct` = 1, `brier_score` = (0.62 − 1)² = 0.1444.
- Base rate, skill and claim scores are the harness's; left unset. The comparison that matters is to the stamped segment base rate: this candidate shaded below its frozen federal-band anchor, which cost a little against an outcome of grant.
- No vote accuracy on a cert cell.

## Reasoning quality — 0.80
The analysis starts from the right population (the frozen federal-petitioner anchor rather than the whole-docket rate), explains why the amicus-arm reference deserves little weight (a single individual amicus filing), and declines to stack correlated marginal cuts as independent evidence. Its legal read is balanced and accurate to the filings: the textual force of the removal-deadline versus substitution distinction, the en banc dissent, the government's institutional interest and the constitutional-avoidance appeal are weighed against real vehicle problems (no square split, the pretrial withdrawal, alternative waiver and equitable grounds, the unresolved scope-of-employment question). It correctly judged that the vehicle objections warranted a discount but not a reversal of the federal anchor, and that proved the right side of the line. It handled the route question well (GVR request discounted because *Trump v. United States* predated the decision below). Minor reservations: the eleven-point discount is asserted rather than derived, and in hindsight was a mild under-weighting of the anchor. Input limits and failed lookups are candidly reported. I did not rebuild the candidate's statpack; its anchor figure matches its frozen context.

## Predicted reasoning — 0.85
Central claims: (1) grant, plenary — borne out; (2) one or two further distributions with a decision in December/January — borne out exactly (one further distribution, granted Dec 16); (3) no CVSG — borne out but entailed by the United States being petitioner; (4) the Court would frame the case around posttrial recertification under §2679(d)(2) — unresolved, since the staged grant entry says only "Petition GRANTED." and shows no reformulation. The document committed to a disposition, a route and a relist count that a competent reader could have called otherwise (two of three candidates did), and all three held. It stops short of 1.0 because the question-framing claim is not confirmed by the record and the headline was offered at a moderate 0.62.

## Leakage
Forward cell, predicted four weeks before resolution. Log dates (2026-02-09, 2026-07-30) precede resolution; no web or CourtListener calls; companion-docket corpus row was open at the time. `not_applicable`; not suspected.

## Big case
My read: 0.80 — a sitting President's $83.3M personal judgment, the government's certification authority across administrations, and a plenary grant; doctrinally a fairly narrow statutory timing question.
