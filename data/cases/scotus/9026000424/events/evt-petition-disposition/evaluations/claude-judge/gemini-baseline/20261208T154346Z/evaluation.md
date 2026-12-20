# Evaluation: gemini-baseline, scotus/9026000424, evt-petition-disposition

Cert-stage cell (Boddie v. U.S. District Court for the District of Maryland, No. 26-424). Outcome: petition denied on 2026-12-07 after a single distribution for the December 4 conference, with no noted dissent or statement.

## Scores

- Predicted `denied` at P(grant) = 0.005; actual `denied` (`actual_granted` = 0). `correct` = 1, `brier_score` = 2.5e-05.
- `vote_accuracy` omitted: cert votes are never scored.
- The segment base rate, its basis and the Brier skill score are the harness's to stamp; I wrote none of them. The claims block is scored in code and no semantic set is declared on a cert cell.

## Reasoning (`reasoning_quality` = 0.85)

The most thoroughly researched of the three. It starts from the frozen baseline-band anchor and the amicus reference line, explains why neither population resembles this petition, and then identifies concrete vehicle defects, most of them verifiable in the staged petition and appendix: a pro se trustee filing for a trust (petition describes it as "an irrevocable trust governed by Nevada law"), only the district court named as respondent with the FTC and receiver expressly not parties to the petition, the ECF No. 1547 order pointing the petitioner to a separate-complaint procedure (quoted in the petition), the timeliness problems of a January 2026 Rule 60(b)(4) motion against 2022-2025 orders, and Question 2 never having been reached below. It went beyond the staged record to the Fourth Circuit's earlier Pukke decisions and the district docket, which supports the point that the post-AMG receivership question had already been litigated by the represented defendants. The path decomposition (a grant essentially requires a call for a response first) is sound cert-practice reasoning and yields a number, 0.005, appropriately far under the anchor.

Deductions: several assertions are stated with more certainty than the record supports (the Solicitor General's silence read as a "routine assessment" of negligible risk; "zero circuit conflict"; a few docket details I cannot verify from the staged record, and the ECF 1547 date is given as November 19 where the petition's appendix index says November 13). The jurisdictional-untimeliness argument is the predictor's own, not a ground the Fourth Circuit gave. None of this undermines the conclusion, which the outcome confirmed.

## Predicted reasoning (`predicted_reasoning_quality` = 0.85)

Central claims: denial at the first conference on the December 7 order list; no call for a response, relist or CVSG; no separate writing; and a conditional summary-route call on the grant branch. The first three are specific (a named order list, a named path, a flat statement that no Justice will write) and all were borne out by the docket and outcome. The fourth is conditional on a grant that never happened and earns nothing either way. The document commits firmly rather than hedging. It stops short of the top anchor because the path it called is the heavily modal one for a no-response pro se petition, so a competent reader would rarely have called it otherwise.

## Leakage

Forward mode; the prediction was made on 2026-11-16, three weeks before the denial. All calls are outcome_only (results not captured), so graded on queries: CourtListener searches target the underlying Fourth Circuit and D. Md. Sanctuary Belize litigation (Pukke, Yu Lin, No. 26-1130 docket entries, 1:18-cv-03309 entries), all pre-existing lower-court material and legitimate forward signal; no query for the Supreme Court docket's disposition. Graded `not_applicable`, `leakage_suspected` false.

## Big case

My own read is 0.07: Pro se nonparty trustee's petition from a three-page unpublished Fourth Circuit per curiam (intervention refusal affirmed; rest dismissed for lack of nonparty appellate standing) in the Sanctuary Belize FTC receivership. The due-process and Section 13(b) questions matter to the affected lot purchasers (one amicus brief from co-purchasers), but the questions were not reached below, no circuit conflict is developed, no response was filed or requested, and the petition was denied at its first conference without any noted writing. Low stakes beyond the parties.
