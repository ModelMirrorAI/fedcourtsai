# Evaluation — codex-baseline

**Cell.** `scotus/9026000060` / `evt-order-call-for-response-disposition`, stage `cert`, forward mode. Outcome: **denied** on 2026-12-07, at the first conference after the brief in opposition, with no CVSG and no noted dissent.

**Scores.** Predicted `denied` at P(grant) = 0.18, so `correct` = 1 and `brier_score` = 0.18² = 0.0324. The segment base rate, skill and basis are the harness's to stamp, so they are left null here. No vote accuracy on a cert cell. No semantic grades: none are declared at this stage.

## Reasoning (`reasoning_quality` 0.85)

The most careful rationale of the three:

- **Anchor.** It computes the baseline band's reached rate from the full-precision statpack entries (660 / 12,913, about 5.1%), excludes the current Term, and explains why the terminal rate is the wrong figure. It treats the amicus, relist and CVSG cuts as selection effects, not transition probabilities.
- **Docket facts.** It counts the August 13 amicus entries correctly (the States' brief plus the NSSF motion, counted once) and declines to infer a third brief from attorney metadata. It also distinguishes the initial distribution from a post-conference relist.
- **Vehicle analysis.** It identifies the alternative holding under the stricter test and explains why that turns a standards dispute into a fact-bound pleading dispute. It adds a point the others miss: the question presented overstates the record, because the complaints do allege generalized exposure to the advertising. It also notes that the vacated PLCAA ruling is not an intact alternative ground but that the open defences still make waiting plausible.
- **Limits.** It discloses that external corroboration failed and that the legal characterisation rests on the petition and its appendix.

What holds it below the top:

- The jump from about 5% to 18% is described as discretionary and is not decomposed.
- 18% was the highest probability of the three for a petition denied without comment.
- The 0.35 conditional summary-route figure sits a little oddly beside its own argument that the exposure allegations weaken the case for summary correction.

## Predicted reasoning (`predicted_reasoning_quality` 0.8)

Central claims: denial after the response and one redistribution, no prolonged relist sequence, no CVSG, and no separate writing. All were borne out:

- One further distribution (November 10, for the December 4 conference), then denial.
- No CVSG.
- A bare denial with no noted dissent.

The document is accurate on the record facts (it gives the August 19 distribution date correctly) and commits to a single further distribution as the modal path, which is specific enough to have failed. It made these calls without retrieving the later docket. The grade stops at 0.8 because the outcome it called is the modal one for this band. Its grant-conditional forecast (narrowed traceability question, plenary over summary) is unresolved and earns neither credit nor penalty.

## Leakage

Forward mode: `influenced_prediction` = `not_applicable`. The prediction was written on 2026-10-29 and the petition was resolved on 2026-12-07. The web-search rows are `unobserved`, so they were graded on their queries: all target the 2024 *FDA v. Alliance for Hippocratic Medicine* opinion, not this case. The one CourtListener call was throttled. Nothing in the log or prose shows this petition's disposition.

## Big case

My own read is 0.5: real stakes for firearms-industry liability and third-party standing, but an interlocutory pleading-stage ruling that the Court denied without comment.
