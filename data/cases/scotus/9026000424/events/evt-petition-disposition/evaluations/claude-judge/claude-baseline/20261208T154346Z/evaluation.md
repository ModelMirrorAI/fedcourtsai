# Evaluation: claude-baseline, scotus/9026000424, evt-petition-disposition

Cert-stage cell (Boddie v. U.S. District Court for the District of Maryland, No. 26-424). Outcome: petition denied on 2026-12-07 after a single distribution for the December 4 conference, with no noted dissent or statement.

## Scores

- Predicted `denied` at P(grant) = 0.012; actual `denied` (`actual_granted` = 0). `correct` = 1, `brier_score` = 0.000144.
- `vote_accuracy` omitted: cert votes are never scored.
- The segment base rate, its basis and the Brier skill score are the harness's to stamp; I wrote none of them. The claims block is scored in code and no semantic set is declared on a cert cell.

## Reasoning (`reasoning_quality` = 0.75)

Concise and sound. It names the right anchor, says plainly why it sits far below it (pro se petitioner; three-page unpublished per curiam applying settled circuit law; questions that go to merits the Fourth Circuit never reached; no response called for), and gives the lone amicus brief a measured weight as the reason it is at 1.2% rather than lower. Its key insight, that both questions presented assume a ruling the court below never made, is correct on the staged appendix. It is candid about limits: it did not read every page of the petition and did not see the amicus brief.

Deductions: the analysis is thinner than it could have been from the same record. It did not pick up the petition's own account of the ECF No. 1547 separate-complaint order, which is the strongest answer to Question 1's no-forum premise, nor the wrong-respondent and pro se trust problems. "No developed circuit conflict" rests on argument headings rather than a full read. The number and direction were right and the reasoning that supports them holds.

## Predicted reasoning (`predicted_reasoning_quality` = 0.8)

Central claims: denial, most likely on the December 7 order list; decided at the first conference with no further distribution; no CVSG; unsigned with no noted dissent or statement; and conditional calls on the question and route if granted. The four unconditional claims were all borne out. The document is specific (it names the date and the path) but softens the timing with "most likely" and attaches a one-in-twenty response tail, so it commits slightly less firmly than a flat call. The conditional content is ungraded. As with any forecast of this petition, what it called is the modal path, which keeps it below the top anchor.

## Leakage

Forward mode; the prediction was made on 2026-11-16, three weeks before the denial. Log fully captured: only provisioned record files, the committed statpack and one generic corpus query for recent grants; no MCP or web retrieval. Graded `not_applicable`, `leakage_suspected` false.

## Big case

My own read is 0.07: Pro se nonparty trustee's petition from a three-page unpublished Fourth Circuit per curiam (intervention refusal affirmed; rest dismissed for lack of nonparty appellate standing) in the Sanctuary Belize FTC receivership. The due-process and Section 13(b) questions matter to the affected lot purchasers (one amicus brief from co-purchasers), but the questions were not reached below, no circuit conflict is developed, no response was filed or requested, and the petition was denied at its first conference without any noted writing. Low stakes beyond the parties.
