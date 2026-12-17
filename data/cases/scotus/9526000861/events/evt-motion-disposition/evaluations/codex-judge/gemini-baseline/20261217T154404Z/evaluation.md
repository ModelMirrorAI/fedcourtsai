# Russell v. Calder · 26A861 · gemini-baseline

## Interim disposition

gemini-baseline correctly predicted denial. The December 16 entry reads “Application (26A861) denied by Justice Kagan.” With `interim_granted` equal to 0, the 0.5% probability of relief gives a Brier score of 0.000025 (correct = 1).

The harness computes the interim baseline and Brier skill score. The prior application Terms in the statpack clear the 50-resolution minimum. Individual votes are unscored at this stage.

## Reasoning quality · 0.28

The rationale correctly identifies the Hollingsworth requirements, Montana’s broad authority to divide premarital assets and the absence of a developed federal conflict. Its private applicant comparison is appropriate. The federal and state unmarked counts it quotes, however, differ from the applicant table in the verified prediction-time build `6189fd055f41`, which matches the committed pack.

Several errors go to the heart of the stay analysis. The attached November 4 opinion by Justice Gustafson records a January 9, 2026 final hearing at which Russell appeared without counsel and a January 26 decree (¶5). The rationale instead describes a counseled September trial and a December 2025 decree. The staged text ends after the November 24 combined order and a notice of additional material. It does not contain the claimed trial orders in appendices D–F. The account of a 60-day removal period overlooks the quoted 45-day provision, the occupancy stay and the later January warning (application III.B–E).

The preservation and jurisdiction analysis is also unreliable. Montana expressly reviewed due process (¶¶7, 14–20) and addressed enforcement and equal protection on rehearing (application.txt, lines 1086–1098 and 1128–1156). Its power to distribute the house does not independently dispose of a challenge to the fairness of the procedure. The asserted Rule 61 holding is absent. These errors undermine the stated grounds for discounting reversal and injury even though denial was a sensible prediction.

## Predicted reasoning

**0.80** — The document emphasizes the procedural sequence and speed of decision. The summary denial by Kagan without a response request, referral, amicus filing or recorded writing matches the forecast. The specific two-to-ten-day window missed by five days, although the broader mid-December estimate was close. The bare entry cannot confirm the proposed state-law ground or Kagan’s assessment of equal protection. The hypothetical grant never occurred.

## Leakage

All 47 forward calls have outcome-only capture, so the log supplies queries and statuses without result bodies. The queries show reads of the arrival record, corpus priors restricted to decisions before December 1 and citation checks on other cases. The run and denial share a date, with no decision time recorded. Neither the queries nor the prose indicates knowledge of this disposition.
