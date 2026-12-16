# Evaluation: gemini-baseline, scotus/9026000110, evt-petition-disposition

**Outcome:** petition denied on 14 December 2026 (cert stage; `actual_granted` 0), after a second distribution on 24 November for the 11 December conference. No CVSG and no noted dissent.

**Prediction:** denied, P(grant) = 0.008.

| Field | Value |
| --- | --- |
| correct | 1 |
| brier_score | 6.4e-05 |
| reasoning_quality | 0.85 |
| predicted_reasoning_quality | 0.85 |
| leakage | forward, not applicable |

The label matches and the probability was close to zero, so the Brier score is near its floor. The segment base rate, its basis and the skill score are the harness's to stamp; I wrote none of them, and I did not score the claims block. No vote accuracy on a cert cell, and no semantic grades (none are declared at this stage).

## Reasoning quality (0.85)

The most thorough of the rationales. It separates the scored risk-set anchor from the amicus-conditioned reference and explains why the latter overstates here (the arm pools petitions that later climbed bands, and four of the five amicus briefs are joint VIDED filings with No. 26-107, which the docket confirms). It then gives five case-specific reasons for going far below the anchor: the 9 November denial of *Walls*, a cleaner federal-court vehicle from the same counsel; the mismatch between an Article III question and a state-court judgment; non-preservation of both questions below; the unchallenged alternative merits holding; and a weak split with no administrative application on file. Those are the considerations that explain the denial. It also reads the coming second distribution as the routine post-opposition circulation and not as a relist signal. Two reservations. First, 0.8% is very confident for a petition where the Court called for responses over two waivers, and the split into 0.44% plenary and 0.36% summary is false precision. Second, several details about *Walls* and the earlier rent-stabilization denials (a footnote in the Fourth Circuit opinion, 'five cleaner federal-court petitions') come from the candidate's own retrieval and I could not check them against the staged record; they are supporting detail and the conclusion does not depend on them. The document is also long relative to what it adds.

## Predicted reasoning (0.85)

The most specific forecast of the three. Central claims: denial on the order list right after the first post-opposition conference in December 2026; one more distribution in late November taking the count from 1 to 2; no further relist; no CVSG; no noted dissent or statement. Every one held, and the timing was called closely: distribution on 24 November, conference on 11 December, denial on 14 December. I hold it short of the top anchor because denial with no relist was the modal path for this petition, so the document was specific but not contrarian. The conditional sections (which question would be taken, the summary-versus-plenary split, what a Thomas statement would say) were never tested and earn nothing either way; length earns nothing.

## Leakage

Forward cell run 2026-11-19; event resolved 2026-12-14. 66 logged calls, none with captured results (all outcome_only), so graded on queries: file reads of the provisioned record, and seven CourtListener calls searching for the Fourth Circuit Walls opinion and the 74 Pinehurst statement and reading two opinions. No query targets this docket's own disposition, and every call is timestamped 2026-11-19, 25 days before the denial existed. The Walls denial of 9 Nov 2026 predates the run. The reasoning treats the reply brief and second distribution as still to come.

Graded `not_applicable`, `leakage_suspected` false.

## Big case (0.3)

One small building, a short state intermediate appellate order, and threshold ripeness questions. The amicus support and the called-for response show interest in the legal issue, but the Court denied without comment.
