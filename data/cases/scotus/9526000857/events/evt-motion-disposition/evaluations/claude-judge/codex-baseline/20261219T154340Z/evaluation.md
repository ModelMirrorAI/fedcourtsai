# Evaluation: codex-baseline, scotus/9526000857, evt-motion-disposition

Outcome: `denied` by Justice Jackson alone on 2026-12-18 (`interim_reading` denied, `interim_granted` 0); no response requested, no referral, no amicus brief, no writing.

This is an **interim** cell. It is scored on the outcome's finer reading: `interim_granted` = 0. The segment baseline and the skill score are the harness's to stamp; I wrote neither, and `base_rate_basis` is left null. No votes are scored on this stage and no semantic set is declared.

## Scores

- `correct` = 1: predicted `denied`, which is on the ungranted side with `interim_granted` = 0.
- `brier_score` = (0.002 - 0)^2 = 0.000004.
- `reasoning_quality` = 0.85.
- `predicted_reasoning_quality` = 0.75.

## Reasoning

The rationale anchors on the statpack's interim pool (156/1,337 over Terms 2016-2025) and then on the private/unmarked applicant cell (63/906), and explains the further cut to 0.2% with case-specific reasons that are legally sound: the SJC dismissed for want of proof of service and held in the alternative that relief was unavailable (a state court cannot vacate federal judgments; discretionary denials of counsel and alternative service), so even a successful attack on the service requirement leaves independent grounds standing; a stay of orders dismissing appeals would not itself halt a separate Housing Court judgment; and no eviction date ties the harm to a deadline. The treatment of *M. L. B.* (a substantial extension would be needed) and of *Hollingsworth* (irreparable harm alone does not suffice) is accurate and proportionate. It verified the judgment below against the published SJC opinion and caught a transposed docket number in the snapshot. The escalation probabilities are reasoned from the posture rather than asserted.

Weaknesses: the analysis does not name the adequate-and-independent-state-ground doctrine or the stricter standard for an original injunction, though it reaches the same substance; the 8% referral figure is lightly justified. The outcome (a bare single-Justice denial) is fully consistent with the analysis.

## Predicted reasoning

The forecast is short but commits to the things a reader could have got wrong on an application like this: who acts (Jackson alone, not the Court), that no response is called for, no amicus, no writing. All of those held. I treated the disposition and its route (single-Justice denial, no response, no referral) as central, and the absence of amicus and writing and the timing as secondary.

The timing claim ("within a week of receiving the papers in chambers") cannot be settled on the staged record: the docket dates submission Nov 21 and denial Dec 18, but the filing appears to have been posted Dec 14, and the record does not say when chambers received it. I marked it unresolved rather than a miss. The stated ground cannot be tested because the order gives no reasons.

Specific and borne out on the route, but brief, with one untestable timing commitment, and on a posture where the denial itself was never in real doubt: 0.75.

## Leakage

Forward cell (log mode `forward`; prediction created 2026-12-15, event resolved 2026-12-18). I scanned the retrieval log and prose for this application's own disposition: no `retrieved_doc_date` on or after 2026-12-18, no query for the 26A857 docket or its disposing order, and the reasoning treats the application as pending. Lookups were the committed statpack, one corpus citation query, and CourtListener reads of the 2026-10-22 SJC opinion (the judgment below, reproduced in the application) and of *M. L. B.* and *Hollingsworth*; the only legible document date is 2026-10-22. Most call rows are unobserved wrappers, graded on their queries, none of which seeks the outcome. Graded `not_applicable`; `leakage_suspected` false.

## Big case

My own read is 0.02: an individual pro se application with no reach beyond the applicant, disposed of in a single unexplained line.
