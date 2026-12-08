# Evaluation — claude-baseline

Cert-stage cell (`moment: response-requested`), TMX Finance Corporate Services v. Spicher. Outcome: petition **denied** on 2026-12-07 after one further distribution (count 2), no CVSG, no noted dissent.

- Predicted `denied`, P(grant) = 0.09 → `correct` = 1, `brier_score` = 0.0081.
- The segment base rate, its basis and the skill score are the harness's to stamp and are left null here. Votes are not scored on a cert cell; no semantic set is declared.

## Reasoning (`reasoning_quality` = 0.75)

The call was right: `denied` at P(grant) 0.09 against a denial (Brier 0.0081). The rationale anchors on the frozen band's strictly-prior reached rate, says plainly that the response-request lift is judgment, and then does the one thing the other analyses did not: it builds the estimate around the companion petition from the same Pennsylvania proceeding, reasoning that most of this petition's grant mass runs through a hold behind No. 25-1359 and showing the arithmetic (companion grant ~12% x ~0.65 plus a small independent term). The up/down factors are well chosen (unpublished opinion, old and distinguishable split cases, ongoing state proceeding, the Third Circuit case as the better vehicle). Weaknesses: the "received wisdom" figure for called-for-response grants is unsourced, and the companion grant probability is asserted rather than derived. The companion-docket read was disclosed and is ordinary forward context.

## Predicted reasoning (`predicted_reasoning_quality` = 0.8)

Central claims: the denial; joint handling with the companion and denial of both; redistribution late in 2026 after the briefs, likely after an extension; one or two more conferences; no CVSG and no writing. The procedural path is where this document committed to something checkable, and it held: the response deadline was extended twice to November 2, the petition was distributed once more in mid-November, and it was denied after that single conference. The joint-handling claim is unresolved because the companion's docket is not in the staged record, so it neither helps nor hurts. Specific central claims mostly borne out with one unresolved: 0.8.

## Leakage

Forward cell (log mode forward; prediction created 2026-10-29, event resolved 2026-12-07). Checked the log and prose for this petition's own disposition surfacing as decided: none. The candidate fetched the supremecourt.gov docket of the companion petition No. 25-1359 on 2026-10-29 and queried the corpus for that docket (retrieved_doc_date 2026-06-08); both concern a different docket, showed no disposition, and were disclosed in reasoning.md and retrieval.md. That is legitimate forward signal. It states it did not open this case's own live docket, and the log shows no such call. Graded `not_applicable`; `leakage_suspected` false.

## Big case

My own read is 0.3: a narrow abstention question from an unpublished decision, with no amici on this docket and a silent denial.
