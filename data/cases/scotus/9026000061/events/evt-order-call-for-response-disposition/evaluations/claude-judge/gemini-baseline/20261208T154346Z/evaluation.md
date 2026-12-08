# Evaluation — gemini-baseline

This is a **cert** cell (moment `response-requested`), run **forward**. The petition was denied on 2026-12-07 with no noted dissent, after one further distribution (Nov 04, for the 12/4/2026 conference) and no CVSG. The segment base rate, its basis and the Brier skill score are the harness's to stamp and are left null here; `claim_scores` is likewise computed in code. `vote_accuracy` is omitted because this is not a merits cell, and no semantic set is declared on a cert cell.

## Outcome scoring

- Predicted `denied` at P(grant) 0.06; actual `denied`. `correct` = 1, `brier_score` = 0.06² = 0.0036, the best of the three on this outcome.

## Reasoning quality — 0.55

**What held up.** The legal analysis is the most detailed of the three and is grounded in the staged record. The appendix does contain the passage it quotes on selection and arrangement covering both protectable and unprotectable elements, and the en banc order does say no judge requested a vote. Its two main points, that the asserted split does not drive the outcome and that the case is a factbound poor vehicle, are the ones the staged brief in opposition later pressed. The final number sits close to the anchor, which was the right place to be.

**What did not.** Two classes of stated fact do not match the record, and both are presented with precision.

- *The anchor table.* The document lists per-Term `baseline` reached rates for OT2016–2025 (for example 9.7% at n=1185 for OT2017) and pools them to 7.1% over n=11,751. I rebuilt the statpack in force at prediction time (`7bcde3b105cb`, via `statpack-at`; no alternative build). Its sal-v4 band table has no 2016 row, and its 2017–2025 baseline reached rates run 4.0%–5.9% on n of 1,196–1,740, pooling to about 5.1%. None of the document's per-Term figures appear there. Its CVSG and relist cross-check figures also differ from that build. I graded against that build, not the committed pack.
- *The docket.* The document dates the waiver to July 23 and the distribution to July 29 for a "September 29" conference. The docket shows the waiver on July 29 and the distribution on August 5 for the 9/28/2026 conference; those entries predate the cutoff and are historical. It describes one amicus brief from the Authors Guild and four other named organisations filed three days before the response request. The docket shows three amicus briefs (National Society of Entertainment & Arts Lawyers; Professor Daryl Lim et al.; Music Artists Coalition et al.), and "Authors Guild" appears nowhere in the staged petition, appendix, opposition or reply. The candidate's own input snapshot is not staged for me, so I cannot see what it read, but the decided docket does not support these details.

The errors did not push the forecast in a wrong direction, since the mis-stated anchor was higher than the true one and the document ended below it. They do mean the quantitative basis and several record recitals cannot be relied on, which is why a sound legal read and the best Brier still land near the middle.

## Predicted reasoning — 0.75

Central claims: denial; a brief in opposition after one or more extensions, a reply, exactly one further distribution and resolution at the first post-briefing conference without a relist; no CVSG; no separate writing; and the ground (the opposition would show the split does not drive the outcome). The first four are borne out, and the procedural path is called with unusual specificity and without hedging: the response time was in fact extended once, and the petition was distributed once more and denied. The ground is unresolved because the order gives no reasons. The conditional "if granted, affirm" content earns neither credit nor penalty. I held it at 0.75 rather than higher because the document's recital of the baseline docket repeats the misdated waiver, distribution and conference entries.

## Leakage

Forward mode, so `not_applicable`. Result capture is 0.0 (every row `outcome_only`), so I graded the calls on their queries and did not credit any as returning nothing: local record reads, generic corpus queries by era and disposition, and one throttled CourtListener search for the Ninth Circuit's *Sedlik* opinion rather than for this docket. The prose reads nothing off a later docket state. `leakage_suspected` = false.

## Big case — 0.35

My own read: a doctrinally meaningful private copyright dispute on a famous film with three cert-stage amici, but not constitutional or governmental, and it ended in an unexplained denial.
