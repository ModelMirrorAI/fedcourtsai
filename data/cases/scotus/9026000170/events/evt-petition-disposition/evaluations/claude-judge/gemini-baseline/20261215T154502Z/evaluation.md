# Evaluation — gemini-baseline, scotus/9026000170, evt-petition-disposition

Cert-stage cell (petition for certiorari, `moment: distribution`), graded blind from the staged alias.

Outcome: petition denied 2026-12-14 (standard denial, no noted dissent, distribution_count 3: Aug 26; Nov 17 for the Dec 4 conference; rescheduled Dec 3; Dec 7 for the Dec 11 conference). The United States filed a brief in opposition on Oct 28, 2026; petitioner replied Nov 12.

## Scores

- Predicted `denied` at P(grant) = 0.08; actual `denied` (`actual_granted` 0). `correct` = 1; `brier_score` = 0.08² = 0.0064.
- `vote_accuracy` omitted (cert stage). Segment base rate, skill and basis are the harness's to stamp and are left null; the prediction froze `band: baseline` under `sal-v4`, so I refer only to the stamped segment base rate. `claim_scores` is likewise the harness's. No `semantic_grades` (cert cell, no semantic set declared).

## Reasoning quality — 0.45

The number and the label are right, but the rationale behind them is thin and contains errors. It states the baseline band 'carries a base grant rate of ~0.9% for private petitioners': in the statpack build the cell was placed against (`statpack-at`, build 1c4f550b7b75) 0.9% is the single-Term (OT2025) *terminal* figure for the baseline band, not the risk-set rate a cell with a frozen band is placed in (3.9% for that Term; about 5% pooled over prior Terms), and it is one Term rather than a pool. The jump from ~0.9% to 8% is then attributed wholesale to the call for a response with no sizing. It says VLSI 'filed an amicus brief in support of the petitioner, adding to the vehicle's viability'; the docket as it now stands shows that brief was not accepted for filing (the Oct 6 snapshot may have shown the entry differently, so I treat this lightly), and in any case an amicus submission does not bear on vehicle quality. What it gets right: the call for a response after two waivers as the signal that lifts the petition off the floor, the absence of any circuit conflict, the pull of Cuozzo and Thryv toward unreviewability, and the purely procedural character of the coming redistribution and the absence of a CVSG. It does not discuss the rescinded policy, the government's likely position, or the vehicle arguments in the opposition, and gives no reasoning for its summary-route or dissent figures.

Base-rate use was checked against the statpack build the candidate was placed against (`uv run fedcourts statpack-at`, build 1c4f550b7b75, landed 2026-09-28), not the currently committed pack.

## Predicted reasoning — 0.45

Central claims: a further distribution in late 2026; one or two further relists beyond it; no CVSG; no separate writing on denial. Notably the document never states the disposition it expects — denial appears only as a condition ('Should the Court deny review') — so its forecast of what the Court would do with the petition commits to process rather than result. The process calls held: the redistribution was, as it says, procedurally certain (so it carries little discriminating weight); 'one or two further relists' loosely matches the one extra distribution that followed a rescheduling; no CVSG and no writing are both right but were the expected defaults. Right in direction and largely generic, with one modestly specific call that approximately held. Grade 0.45.

## Leakage

Forward cell (context.mode forward, cutoff null, snapshot 2026-10-06; prediction created 2026-10-06, event resolved 2026-12-14). result_capture_coverage is 0.0 — every row unobserved, which is a standing capture shape and not a defect — so the grade rests on the queries: all are local reads of the prompt, the provisioned snapshot/documents, the statpack and the schema, plus the cell's own file writes. No web or MCP call, no query for this docket's disposition, no path under data/qp-topics. Reasoning cites nothing later than the snapshot. Graded `not_applicable`; `leakage_suspected` false.

## Big case — 0.2

Single reviewability question under 35 U.S.C. 314(d) (does the no-appeal bar cover the PTAB's refusal to decide a 312(a)(2) real-party-in-interest dispute). Matters to the patent bar and the PTO, and drew a call for a response, but there is no circuit conflict (Federal Circuit only), no accepted cert-stage amicus, the Office had already withdrawn the challenged policy, the relief sought was a remand for one RPI determination, and the petition was denied without noted dissent.
