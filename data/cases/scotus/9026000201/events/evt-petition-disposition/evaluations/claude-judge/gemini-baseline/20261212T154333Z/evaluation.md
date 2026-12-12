# Evaluation — gemini-baseline

**Cell:** scotus/9026000201, `evt-petition-disposition` (stage `cert`, moment `distribution`). **Outcome:** certiorari granted on 2026-12-11 (plenary route), after one relist, limited to a rewritten enforcement question and consolidated with No. 26-199.

## Scores

- `correct` = 1: predicted `granted`, actual `granted`.
- `brier_score` = (0.94 − 1)² = 0.0036.
- `vote_accuracy` omitted (cert stage). The segment base rate, skill and basis are the harness's to stamp; `claim_scores` likewise.

## Reasoning (`reasoning.md`) — 0.78

A well-organised rationale that anchors on the frozen federal-band rate (reproducing the per-Term rows behind it) and explains why the paid-segment cuts are the wrong yardstick. The lift is argued from four features, three of them solid: facial invalidation of a federal statute, a conflict that survived the 2025 GVRs in both circuits so that a further GVR cannot resolve it, and express acquiescence by all three respondent groups, cited to the responses themselves. The October 2024 stay of the Fifth Circuit's mandate, confirmed by corpus lookup, is a useful point the other candidates did not make. The decomposition of the residual risk — roughly 0.04–0.05 for the Court granting only one lead petition and 0.01–0.02 for the finality objection — is explicit and sensible.

One factual assertion does not match the record: the document says the snapshot "records 10 cert-stage amicus briefs supporting the petitioners (filed on September 17–18, 2026)". The docket I hold shows a single amicus brief on this petition, Repole Stable's, filed Sep 16 2026, and the cell's context counts one. I cannot see the snapshot the candidate read, but entries are not removed from a docket, so this reads as a miscount, and "heavy amicus support" was offered as part of a reason to move above the anchor. The same document quotes the paid-segment "2+ amicus" cut beside it. The error did not change the direction of a forecast already well supported, but it is an unsupported fact in the evidentiary chain and costs the grade. The reporter citations for the lower-court opinions are not checkable from the staged record and I gave them no weight either way.

## Predicted reasoning — 0.88

Central claims, in the document's order: (1) a relist more likely than not, most likely once and **to the December 11, 2026 conference** — borne out exactly; the docket shows redistribution on Dec 7 for the Dec 11 conference and the grant that day; (2) grant of No. 26-201 consolidated with No. 26-199 for briefing and argument, limited to the single enforcement question — borne out (the Court rewrote the question's wording, which the document did not anticipate, but the scope is as called); (3) the cross-petitions' rulemaking and Appointments Clause questions not taken and Oklahoma held — unresolved on this cell's record, which carries only this docket; (4) plenary review, not a second GVR, and no CVSG — borne out; (5) no separate writing on the order — borne out. The relist-to-Dec-11 call and the limited, consolidated grant are specific claims a competent reader could have called otherwise. Held below the top by the 0.55/0.45 framing of the relist (a lean rather than a commitment) and by missing the rewording of the question. The long merits passage is conditional on a later stage and earns nothing either way.

## Leakage

Forward mode; prediction made 2026-11-10. Every call in the log is `outcome_only` (coverage 0.0), so I graded the calls on their queries and did not credit any as having returned nothing. The queries target the companion Oklahoma petition, the 2025 GVR dockets, the 2024 stay application, a generic grant sample and a CourtListener opinion search for *Walmsley* filed after 2025-07-01 — none is a search for this petition's disposition, and the prediction predates that disposition by a month. No read under `data/qp-topics/`. `influenced_prediction` = `not_applicable`, `leakage_suspected` = false.

## Big case

My read: 0.8 — an Act of Congress held facially invalid, an acknowledged circuit conflict, and a private-nondelegation question reaching other privately administered regulatory schemes.
