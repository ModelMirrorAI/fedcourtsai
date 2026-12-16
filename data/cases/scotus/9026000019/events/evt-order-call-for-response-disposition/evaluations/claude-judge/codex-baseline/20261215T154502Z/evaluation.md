# Evaluation — codex-baseline

**Cell.** Cert stage, `response-requested` moment, forward mode. Outcome: petition denied 2026-12-14, standard order, no noted dissent, after a second distribution (conference of 12/11/2026) and no CVSG.

**Scores.** Predicted `denied` at P(grant) = 0.12: `correct` = 1, Brier = (0.12 − 0)² = 0.0144. The segment base rate, basis and skill are the harness's to stamp; the claims block is scored in code. No vote accuracy on a cert cell.

## Reasoning (`reasoning_quality` 0.80)

The strongest rationale of the cell on substance. It states its information set carefully (September 9 snapshot, one distribution that was not a considered conference, amicus field null rather than zero), pools the frozen-band risk-set rate itself, and says plainly that the move from the anchor to 12% is judgment because no response-request-conditioned rate is published. It checked *Blanton* and *Andersen* in primary sources and read *Andersen* accurately (the state-law firearm ban was what mattered; the earlier federal-ban holding went the other way).

Its vehicle analysis held up best against the later record. It was the one candidate to spot, from App. 12a, that the petitioner already had a prior aggravated-battery conviction and so might not be newly deprived of firearm rights by this misdemeanor. That is exactly the lead "poor vehicle" argument of Louisiana's brief in opposition (Part I). It also flagged the law-of-the-case posture, the resentencing remand and the thin conflict showing, and correctly distinguished the Louisiana Fifth Circuit Court of Appeal from the federal Fifth Circuit.

What holds it short of the top: having listed four independent vehicle problems, it still set the number at more than twice the anchor. The call for a response after a waiver is a real signal, but the rationale's own findings argued for a smaller lift, and 0.12 was the least accurate probability of the three (though still a good Brier).

## Predicted reasoning (`predicted_reasoning_quality` 0.70)

Central claims: denial after the response; one further distribution with decision in a late-October-to-December window; no CVSG; no separate writing. All four were borne out by the docket and outcome. The grade stops at 0.70 because the commitments were soft: the timing window spans three months and expressly leaves room for an additional relist, and denial without writing is the modal path for a baseline-band petition. The "if granted" framing and the 25% summary-route share are conditional on a grant that did not happen and earn neither credit nor penalty.

## Leakage

Forward cell, run 2026-10-29, before the brief in opposition was even filed. The log shows provisioned-record reads, statpack arithmetic, a corpus citation lookup, CourtListener reads of *Blanton* and *Andersen*, and two web searches whose results were unobserved but whose queries name only *Blanton*. Nothing reveals this petition's disposition. `influenced_prediction` = `not_applicable`.

## Big case

My own read is 0.20: a narrow state-misdemeanor jury-trial question with some systemic reach if decided, but no amicus interest, a compromised vehicle, and a silent denial.
