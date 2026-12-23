# Evaluation — codex-baseline

**Cell:** scotus/9526000890, `evt-motion-disposition`, stage `interim` (stay application 26A890, *In re Dependency of M.R.*).

## Outcome and scores
The outcome records the finer interim reading: `interim_reading: denied`, `interim_granted: 0`. Justice Kagan denied the application on 2026-12-21, with no response request, no referral and no amicus filing.

- Prediction: `denied`, probability 0.002. `correct = 1`.
- `brier_score = (0.002 - 0)^2 = 0.000004`.
- This is an interim cell: the segment base rate, the skill score and `base_rate_basis` are the harness's to stamp and are left null here; `claim_scores` and `vote_accuracy` are not written. The prediction's frozen `context.band` is null.

## Reasoning quality — 0.8
The rationale lays out the ten-Term pool row by row (156/1337), takes the private/unmarked cell (63/906) and explains why. Its case analysis is the most balanced of the three on the merits: it identifies the applicants' best point (restrictions reaching family members who were not parties to the proceeding where the findings were made), tests it against *De Long v. Hennessey*, which it read, and explains why that analogy does not get to a stay. The irreparable-harm discussion relies on features of the orders themselves (fee-waiver route, an opportunity to respond before the full state court). It is candid that the OCR text gives inconsistent response dates and that it did not confirm whether a stay was sought below.

Docked for a thinner treatment of jurisdiction and finality than the record supported, and for a referral figure (9%) justified mainly by four sampled denials it concedes are illustrative only. As with the other candidates, 0.002 is tight.

## Predicted reasoning — 0.85
Central claims: Kagan denies the stay herself, no response, no referral, no outside briefs, a short order with no opinion, in late December 2026, with a short account of why the notice claim would not justify a stay. Every claim the record can settle held, including the single-Justice route and the timing, which the other documents missed. The document is short and its account of the reasons cannot be checked against a one-line order, so it stops short of the top anchor.

## Leakage
Mode is `forward`, but the event resolved on 2026-12-21 and the prediction ran on 2026-12-22, so I checked rather than passing on the default. Corpus queries were bounded before 2026 and before 2026-06-30; CourtListener lookups were for *Hollingsworth*, *De Long* and the June 2026 Arizona appellate decision below (which returned nothing); there was no web search. Rows marked `unobserved` are wrapper echoes of the captured calls and were graded on their queries. The accurate "late December" timing is what a cell running on 22 December against a docket it was handed as open would say, and the rationale calls timing its least certain element; I do not read it as evidence of outcome knowledge. `influenced_prediction: not_applicable`, `leakage_suspected: false`.

## Big case — 0.03
A self-represented collateral dispute affecting one family, disposed of in a one-line chambers denial.
