# claude-baseline · Green v. United States, No. 26-531

The Court denied certiorari on December 7, 2026. claude-baseline correctly predicted denial and assigned a 1% probability to any grant. With an actual grant value of 0, the Brier score is **0.0001**.

## Reasoning quality

**0.75 / 1.00.** The government’s waiver, the unpublished denial of a certificate of appealability, and the absence of a claimed circuit conflict give concrete reasons to expect denial. The rationale calls the timing question open but leaves the limit of *Clay* implicit. *Clay* concerned a defendant who did not petition for certiorari. Green and Selgas both petitioned. The rationale also says little about the second question. Appendix A recites *Slack*’s requirement that reasonable jurists could debate both the procedural ruling and the underlying constitutional claim. Both lower-court decisions were available in the petition’s appendix, even though the rationale relied on the petition’s description.

The candidate identifies the frozen band correctly. In the November 5 statpack build it used, `f0d231f812c5`, the zero-relist rate describes petitions that **ended** without a relist. Applying that rate to a petition still awaiting its first conference conditions on a fact the predictor could only forecast. The waiver supports a reduction, but the cited table offers limited support for its size. Completion of imprisonment also gives only a partial account of the stakes. Green reported supervised release during the collateral proceedings and continuing consequences from his conviction (petition p. 3 n.4).

## Predicted reasoning

**1.00 / 1.00.** The forecast committed to an observable sequence. The Court would leave the government’s waiver in place, keep the petition at one distribution, and deny it on the order list expected December 7. Each step matches the docket. A call for a response after the waiver or a relist would have defeated that forecast. No Justice published a separate writing in the staged record. The expected absence of a CVSG carried little independent weight with the United States as respondent. Denial left the choice of question and route on a grant unresolved.

## Leakage assessment

The November 6 forward run preceded the December 7 disposition. All logged calls have captured results. The corpus queries used a broad denied-disposition filter and an era, with no current-case identifier. The retrieval note describes unrelated applications. The expected December 7 order date follows from the December 4 conference already on the November docket. The rationale cites no disposing order.
