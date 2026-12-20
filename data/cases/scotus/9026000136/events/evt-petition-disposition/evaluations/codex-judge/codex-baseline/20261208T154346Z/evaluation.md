# codex-baseline — Tesla v. Granite Vehicle Ventures

The Court denied certiorari on December 7, 2026. codex-baseline correctly predicted denial. Its 18% grant probability gives a Brier score of 0.0324 against the recorded grant indicator of zero.

## Reasoning quality

**0.88.** codex-baseline distinguishes a court’s power to hear a statutory challenge from Tesla’s ability to show a clear and indisputable right to a writ. The Federal Circuit’s order (petition appendix, pp. 2a–3a) treats expected trial timing as a matter of resource allocation. The rationale explains how that ground could sustain the result even if Tesla prevailed on the threshold question of reviewability. It also fairly presents Tesla’s reply that the Court could resolve the legal issue and remand. Its reading of the prediction-time statpack (build `eb2335247f8a`) correctly treats the terminal relist and CVSG tables as overlapping populations and discounts a redistribution that occurred before any scheduled conference.

The main weakness concerns the 18% estimate. A remand in light of another petition accounts for most of the proposed summary-disposition path. Yet the candidate relied on descriptions of the other petitions in Tesla’s July petition and October reply and expressly left their November status unchecked. Whether those petitions were still live was material to that estimate. The rationale explains how a remand could happen, but gives little evidence for how often the sequence would hold.

## Predicted reasoning

The document called a denial without a separate writing after the December 4 conference, with no further distribution or CVSG. The December 7 entry and the outcome bear out those public features. The strongest call was that the pre-conference reschedule would be the last change in scheduling. The document still gave another distribution nearly even odds, which limits the grade to 0.93. Denial left the conditional mandamus question and grant route unresolved.

## Leakage

The November 4 forward run preceded the December 7 denial. CourtListener calls identify the 2021 Mylan precedent. The three web calls have unobserved results, but their queries concern Thryv or its historical opinion. The rationale treats Tesla’s petition as pending and identifies no disposing order. The transcript and prose give no indication of outcome exposure.
