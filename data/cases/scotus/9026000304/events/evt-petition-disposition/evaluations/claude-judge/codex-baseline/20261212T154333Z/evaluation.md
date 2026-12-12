# Evaluation — codex-baseline

**Cell:** scotus/9026000304, evt-petition-disposition (cert stage, forward). **Outcome:** certiorari granted on 2026-12-11 after one relist, plenary route, consolidated with No. 26-348.

## Scores

- `correct` = 1: predicted `granted`, actual `granted`.
- `brier_score` = (0.88 - 1)^2 = 0.0144.
- Segment base rate, skill and basis are the harness's to stamp; left null. No votes are scored on a cert cell.

## Reasoning (`reasoning_quality` 0.82)

The rationale starts from the frozen federal-band anchor (73.1%, 155 of 212) and the no-amicus line (68.9%), both of which match the prediction's frozen context, and explains why the missing amicus support matters little for a Solicitor General petition. The statpack figures it quotes (the Ninth Circuit paid row of 5,671 resolved, the relist and CVSG counts) are consistent with the committed pack where I checked them.

Its strongest move is the vehicle analysis: it checked the companion docket, found the government asking the Court to hold No. 26-348 for Jackson, noted the New York case's mootness problems, and observed that respondents' own alternative (grant and consolidate) also entails a grant here, so both live paths led to a grant in this case. That is exactly the structure the outcome followed. It also weighed the real discounts (interlocutory disqualification appeal, pending Nevada nominee) and explained why each was limited. The adjustment above the anchor to 0.88 was justified and proved well placed. The document is compact and does not explore the unanimous-circuit headwind on question 1 in much depth, which keeps it short of the top.

## Predicted reasoning (`predicted_reasoning_quality` 0.72)

Central claims: a plenary grant on both questions as presented (borne out), one further distribution before the grant (borne out: redistributed Dec 7 for the Dec 11 conference), and the Court hearing Jackson while holding No. 26-348 (not borne out: the Court granted 26-348 too and consolidated). The no-CVSG claim was entailed by the United States being the petitioner and earns nothing. The document is brief and specific; the disposition, route, scope and relist calls all held, and the one specific miss is the companion's handling, a secondary claim about a different docket. That places it a little under the 0.75 anchor.

## Leakage

Forward cell, predicted 2026-11-23, resolved 2026-12-11. Nothing in the log or prose shows this petition's disposition surfacing; much of the log is unobserved and was graded on its queries. `not_applicable`, not suspected.
