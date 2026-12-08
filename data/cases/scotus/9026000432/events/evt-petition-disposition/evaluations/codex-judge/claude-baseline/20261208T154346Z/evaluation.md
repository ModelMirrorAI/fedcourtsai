# claude-baseline · Hamrit v. Citigroup Global Markets, No. 26-432

The Court denied certiorari on December 7, 2026. claude-baseline predicted denial and assigned a 0.4% probability to a grant. The disposition score is 1 and the Brier score is 0.000016.

## Reasoning quality

**0.78.** The rationale identifies the two parts of the Second Circuit’s order. Citigroup challenged review of the interlocutory orders, but the panel also dismissed the appeal from the final Rule 41(b) judgment as frivolous. The unreported order, absence of a claimed circuit split and response waiver support a downward adjustment. The petition’s request for advance notice deserved more weight in the analysis. Even an appeal likely to end in affirmance can present a question about screening it before briefing.

Two empirical assertions weaken the move to 0.4%. The historical pack defines the baseline risk set by the bands a petition can reach, so the rationale overstates its coverage as every paid petition. It also gives a grant rate of “well under 1%” for self-represented paid petitioners facing a waiver without citing a sample for that combination. The predictor appropriately gave its unrelated denial examples no weight.

I checked the base-rate discussion against the November 6 forecast-time statpack, build `aa0dd85ea573` (sal-v7).

## Predicted reasoning

The forecast earned 1.00 for calling the Monday order, the absence of a response request after waiver and the end of proceedings after one distribution. Those were still open questions on November 7. The docket also bears out the calls of no Solicitor General invitation and no separate writing. Denial left the proposed summary vacatur untested.

## Leakage assessment

The November 7 forward run read the petition, appendix and November snapshot and queried generic modern denials. The log captured the calls. The rationale treats December 4 as a future conference, and the first entry disposing of this petition is dated December 7. There is no indication of outcome exposure.
