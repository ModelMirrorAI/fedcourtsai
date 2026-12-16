# Evaluation — codex-baseline

**Cell:** interim (application for an injunction pending appeal, response-requested moment). Outcome: **denied** on 2026-12-15 after referral to the Court, Justice Alito dissenting joined by Justice Thomas. The outcome records `interim_reading: denied`, `interim_granted: 0`, so the cell is scored on that reading.

## Scores

- `correct` = 1: predicted `denied`, which falls on the ungranted side with `interim_granted` = 0.
- `brier_score` = (0.38 − 0)² = 0.1444.
- The segment baseline and skill are the harness's on an interim cell; I leave them and `base_rate_basis` null. The prediction's `context.band` is null, the ordinary interim shape. The prediction carries no votes, and interim votes are never scored in any case.

## Reasoning (`reasoning_quality` 0.75)

The document gets the governing consideration right: the applicants asked the Court for affirmative relief both lower courts had withheld, and that posture deserves a heavy discount. It adds three further obstacles that are sound on the record it had — independent grounds in the district court's opinion, the gap between permitting sex-separated sports and compelling the specific accommodation sought, and the time available before the season.

It is disciplined about sources. It treats the application's account of recent decisions as advocacy, says which parts of the lower-court reasoning it could not read, and flags a chronology inconsistency in the appendix without building on it. The base-rate anchor is stated with its coverage limits.

What holds it back: 0.38 was high for a denial with two noted dissenters, and the route from about 10% to 38% is described as judgmental with little to pin down the size of the uplift. The analysis is also less engaged with how individual Justices would divide than the question allowed, so it offers no account of where five votes for or against would come from.

## Predicted reasoning (`predicted_reasoning_quality` 0.6)

The central claims are the denial, its form as a short order that leaves the appeal to run, the referral and amicus rungs, and the timing window.

The denial, the referral and the amicus filings all held, and the Court's own entry is the short unexplained order the document expected. The timing window failed by about six weeks. Beyond that the document commits to little: it expressly declines to forecast a line-up or any separate writing, so it says nothing about the dissent that accompanied the denial. Its account of why the Court would deny (unresolved factual and remedial questions) cannot be checked, since the Court gave no reasons and no opinion text is staged for this cell.

Right in direction, with the form of the order called correctly, but thinner than a fully specific forecast and with the timing missed. That places it a little above the middle anchor.

## Leakage

Forward cell, predicted more than two months before resolution. Four web-search rows are unobserved; their queries concern a 2012 in-chambers opinion in a different case and a general legal standard. Nothing in the log or the prose touches this application's disposition. `not_applicable`.
