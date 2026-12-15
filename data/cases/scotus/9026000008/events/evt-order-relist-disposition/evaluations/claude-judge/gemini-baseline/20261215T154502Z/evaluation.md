# Evaluation — gemini-baseline

**Outcome.** Cert stage. The petition was denied on 2026-12-14 with no noted dissent or statement, no CVSG, and no distribution after the one already on the docket for the 12/11 conference.

**Scores.** Predicted `denied` at P(grant family) = 0.22. `correct` = 1; `brier_score` = 0.0484, the best of the three candidates. The segment base rate and skill are the harness's to stamp; the forecast moved well below the frozen band rate in the right direction.

## Reasoning (`reasoning_quality` 0.6)

The strongest substantive analysis of the three on the headline question. It identified the decisive signal: in *Mirabelli* the Court granted relief to parents only and, on the document's account, only two Justices would have extended it to teachers, which makes four votes for plenary review or five for a GVR in a teacher-only case uphill. It backed that with comparator petitions on school gender policies denied after many distributions, and with the absence of a K-12 circuit split on the *Garcetti* question. The decomposition from anchor to 0.22 is explicit and the direction was right.

Three things hold the grade down.

- **The docket was misread.** The document says the four distributions were for the 10/16, 11/6, 11/13 and 12/4 conferences and that a fifth, for 12/11, was still to come. The docket shows no 10/16 distribution: the entries are Oct 14 (for 11/6, rescheduled Nov 5), Nov 9 (for 11/13), Nov 30 (for 12/4) and Dec 7 (for 12/11). The 12/11 distribution was already among the four frozen in the count. The 0.94 `relist-increment` rests entirely on this error, and "survival past four conferences" overstates what had happened (two conferences actually considered the petition).
- **Some vehicle facts are not in the staged briefs.** The claims that Polk moved to Missouri and was administratively deactivated for inactivity do not appear in the petition, brief in opposition or reply staged for me; the brief in opposition instead says the district reinstated her eligibility and offered the accommodation. The candidate may have drawn them from the decision below or the district-court docket, which I do not hold, so I treat them as unverified rather than wrong. The count of "22 other States" on the multi-State brief also differs from what the other record sources suggest. I cannot settle either from the staged record.
- **The writing call failed.** 0.62 on a dissent or statement at denial, though the document did discount for *Foote* being denied silently.

Net: sound and well-evidenced on why the Court would deny, careless on the procedural state it was forecasting from.

## Predicted reasoning (`predicted_reasoning_quality` 0.4)

Central claims: denial; only after further relisting (two to five more distributions into early 2027); accompanied by a dissent or statement, Alito the likeliest author; no CVSG. The disposition held and it was a call a competent reader could have made otherwise, as another candidate did. But the document led with a specific procedural path and a specific form of denial, and both failed: the Court denied on the next order list with no writing. No CVSG held but was never in doubt. A right disposition with a failed route and a failed secondary claim sits a little under the middle anchor. The question-presented and summary-route sections are conditional on a grant and are not graded.

## Leakage

Forward cell, predicted a week before resolution. Every call in the log is `outcome_only`, so I graded on queries: all target comparator cases or the district-court docket, none this petition's disposition. The forecast of further relists and a writing is inconsistent with any knowledge of the outcome. `influenced_prediction` = `not_applicable`.
