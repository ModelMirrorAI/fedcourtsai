# Evaluation: codex-baseline, scotus/9026000424, evt-petition-disposition

Cert-stage cell (Boddie v. U.S. District Court for the District of Maryland, No. 26-424). Outcome: petition denied on 2026-12-07 after a single distribution for the December 4 conference, with no noted dissent or statement.

## Scores

- Predicted `denied` at P(grant) = 0.02; actual `denied` (`actual_granted` = 0). `correct` = 1, `brier_score` = 0.0004.
- `vote_accuracy` omitted: cert votes are never scored.
- The segment base rate, its basis and the Brier skill score are the harness's to stamp; I wrote none of them. The claims block is scored in code and no semantic set is declared on a cert cell.

## Reasoning (`reasoning_quality` = 0.8)

Careful and well calibrated in method. It verifies the frozen anchor arithmetically against the statpack, distinguishes terminal cuts from the odds facing a petition before its first conference, and explicitly declines to multiply correlated marginal cuts. It treats the amicus reference line as evidence to weigh rather than dismiss, and gives a reasoned account of why the brief (from purchasers in the same receivership, text not provisioned) earns only part of the uplift. On the law it gives the petition its strongest reading (the bound-but-unheard trap, AMG's limit on Section 13(b)) before explaining why the vehicle fails: an unpublished application of intervention and nonparty-appeal doctrine, no concrete split, Sky Cable's participation exception checked against the primary text, and the petition's own account of the November 2024 separate-complaint order undercutting the no-forum premise. Its statement of limits (appendix documents not independently read, no BIO) is accurate and honest.

Deductions: it gives no weight to the pro se status of the petitioner or the trust-representation and wrong-respondent problems, which are among the strongest predictors on this record. The 12% further-distribution figure looks high for a no-response pro se petition, and the final 2% is the least sharp of the three, though still well under the anchor and on the right side.

## Predicted reasoning (`predicted_reasoning_quality` = 0.7)

Central claims: denial in a routine December orders list after the December 4 conference; modal path of no further distribution; no CVSG; no explanation or separate writing; and conditional calls about the question and route on a grant. The unconditional claims were all borne out. The document is right throughout but commits less than the others: the timing is "during December 2026" rather than a named order list, the no-redistribution call carries a 12% tail, and the writing call is "most likely". Much of its length is conditional grant-branch content that the outcome never tested. That places it between the generic-but-right anchor and the specific-and-borne-out one.

## Leakage

Forward mode; the prediction was made on 2026-11-16, three weeks before the denial. Captured calls show provisioned record files, statpack reads, corpus queries bounded with --decided-before 2026, and CourtListener lookups of cited authorities (Sky Cable, 886 F.3d 375; AMG Capital, 593 U.S. 67). Two web-search rows are unobserved; graded on their queries, which target the AMG opinion on supremecourt.gov and Rule 10, not this case. The only legible document dates (2018-03-28, 2021-04-22, 2026-02-09) precede the event's resolution. Graded `not_applicable`, `leakage_suspected` false.

## Big case

My own read is 0.07: Pro se nonparty trustee's petition from a three-page unpublished Fourth Circuit per curiam (intervention refusal affirmed; rest dismissed for lack of nonparty appellate standing) in the Sanctuary Belize FTC receivership. The due-process and Section 13(b) questions matter to the affected lot purchasers (one amicus brief from co-purchasers), but the questions were not reached below, no circuit conflict is developed, no response was filed or requested, and the petition was denied at its first conference without any noted writing. Low stakes beyond the parties.
