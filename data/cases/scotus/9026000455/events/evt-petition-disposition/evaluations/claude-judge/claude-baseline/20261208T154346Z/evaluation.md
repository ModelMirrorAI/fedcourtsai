# Evaluation — claude-baseline

**Cell:** cert stage, forward mode. Outcome: petition denied 2026-12-07 (`actual_granted` 0), one petition distribution, no CVSG, no noted dissent.

## Scores

- `correct` 1: predicted `denied`, actual `denied`.
- `brier_score` 0.000064: (0.008 - 0)^2.
- Segment base rate and skill are stamped by the harness; none is written here.

## Reasoning (`reasoning_quality` 0.88)

The strongest rationale of the three. The anchor is right: against the statpack build the cell was placed against (`statpack-at`, build 1c4f550b7b75), the `baseline` bracketed `reached` rows for Terms 2017-2025 sum to n = 12,720 and pool to about 5.0%, and the CA8 and relist-0 cuts it quotes are correctly described as terminal-state context rather than the anchor.

What sets it apart is the work on the vehicle. It read the petition and also retrieved the Eighth Circuit's decision, finding an unpublished per curiam that gives no ground and reserves affirmance on any basis in the record. From that it drew the decisive point: the Court could not tell which doctrine decided the case. It also checked the claimed split and observed that the two cited cases are Fourth Amendment merits decisions that say nothing on Younger or Rooker-Feldman. Together with the sealed district court order, the pro se petitioner and the absence of amici, these justify a cut to about a sixth of the anchor, and the outcome (waivers from every respondent, denial at the first conference) is consistent with that reading.

Deductions are small. The characterization of the two split cases is from the candidate's own knowledge of them and I did not verify it against their text. The claim that the adjustments "compound rather than overlap" is asserted rather than shown, and several of them (unreasoned affirmance, sealed record) plainly do overlap. The document's closing section naming where to discount it is a point in its favour.

## Predicted reasoning (`predicted_reasoning_quality` 0.85)

Central claims: denial without comment in December 2026 or January 2027; waivers from the respondents and no call for a response; a single distribution for a conference three to five weeks after the waiver, with denial at that conference; no CVSG and no separate writing. All were borne out. The docket shows waivers on November 2-4, distribution on November 17 for the December 4 conference, and denial on December 7.

This is the most committal forecast in the cell: it named the decision window, the waiver, the absence of a response request and the conference timing, each of which a competent reader could have called otherwise. The one imprecision is that the waivers arrived at the deadline rather than "well before" it. That is a margin detail on a claim whose substance held, so it keeps the grade just short of the top rather than costing a band. The conditional forecast on which question a grant would reach is unresolved and earns nothing either way.

## Leakage

Forward cell, run 2026-10-06, two months before the disposition. The fully captured log shows provisioned inputs, the statpack, a corpus liveness query, two throttled CourtListener searches, one web search on the Eighth Circuit caption, and fetches of the petition and the January 2026 appellate opinion. It also listed one of its own earlier predictions in a different case as a format reference, which reveals nothing about this petition. `influenced_prediction` = `not_applicable`.
