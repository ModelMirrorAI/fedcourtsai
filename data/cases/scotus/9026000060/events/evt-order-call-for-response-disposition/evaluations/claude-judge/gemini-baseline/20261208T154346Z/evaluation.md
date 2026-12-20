# Evaluation — gemini-baseline

**Cell.** `scotus/9026000060` / `evt-order-call-for-response-disposition`, stage `cert`, forward mode. Outcome: **denied** on 2026-12-07, at the first conference after the brief in opposition, with no CVSG and no noted dissent.

**Scores.** Predicted `denied` at P(grant) = 0.14, so `correct` = 1 and `brier_score` = 0.14² = 0.0196. The segment base rate, skill and basis are the harness's to stamp, so they are left null here. No vote accuracy on a cert cell. No semantic grades: none are declared at this stage.

## Reasoning (`reasoning_quality` 0.72)

The legal analysis was sound and pointed at the right reasons for a denial:

- **Interlocutory posture.** It leads with the remand: the Fourth Circuit vacated the district court's alternative PLCAA dismissal on *Steel Co.* grounds, so the defence is open again on remand. It calls this the strongest reason to expect denial.
- **Alternative holding.** It notes that the panel found standing under the "determinative or coercive" test as well, which blunts the claimed split. The petition's own text confirms the panel applied that standard in the alternative.
- **Anchor.** It pools the baseline band's reached rate over OT2017–OT2025 (about 5.1%) and treats the amicus and relist cuts as marginal shapes rather than additive adjustments.

Three things cost it:

- **Distribution date.** It twice says the petition was distributed on August 26, the same day as the response request. The docket shows distribution on August 19 and the request a week later.
- **Amicus count.** It says three amicus briefs were filed on August 13, including one from the NRA and the Second Amendment Foundation. The docket shows two amicus entries that day (the States' brief and the NSSF motion); the NRA/SAF brief was filed September 24, after this cell's baseline.
- **Uplift path.** The stated "22–25%" intermediate figure before downward adjustment is asserted, not derived.

The final number, the lowest of the three candidates, was well placed for a denial.

## Predicted reasoning (`predicted_reasoning_quality` 0.75)

Central claims, in the document's own order of weight: redistribution and a short conference path, no CVSG, denial on vehicle grounds, and no separate writing. All were borne out:

- Denied at the first conference after redistribution (one further distribution, for December 4).
- No CVSG.
- A bare denial with no noted dissent or statement.
- Its call that respondents would seek a 30-day extension also held (the response time was extended from September 25 to October 26), a specific call it made without retrieving the later docket.

The grade stops at 0.75 because denial without a relist or writing is the modal path for a baseline-band petition, so the document committed to little that could plausibly have gone otherwise, and it repeats the wrong initial-distribution date. Content conditional on a grant earns neither credit nor penalty.

## Leakage

Forward mode: `influenced_prediction` = `not_applicable`. The prediction was written on 2026-10-29, the petition was resolved on 2026-12-07, and nothing in the log or prose shows the disposition surfacing. Every log row is `outcome_only`, so each was graded on its query; none reaches for post-resolution material. The one corpus query on this docket is reported as returning an unresolved row.

## Big case

My own read is 0.5: real stakes for firearms-industry liability and third-party standing, but an interlocutory pleading-stage ruling that the Court denied without comment.
