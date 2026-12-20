# Evaluation — codex-baseline

**Cell:** cert stage, forward mode. Outcome: petition denied 2026-12-07 (`actual_granted` 0), one petition distribution, no CVSG, no noted dissent.

## Scores

- `correct` 1: predicted `denied`, actual `denied`.
- `brier_score` 0.000625: (0.025 - 0)^2.
- Segment base rate and skill are stamped by the harness; none is written here.

## Reasoning (`reasoning_quality` 0.75)

This is a careful, well-disciplined rationale. The anchor is right: against the statpack build the cell was placed against (`statpack-at`, build 1c4f550b7b75), the `baseline` bracketed `reached` rows for Terms 2017-2025 sum to n = 12,720 and pool to about 5.0%, as stated. The candidate correctly separated the distribution of sealing motion 26M8 from a distribution of the petition, and correctly refused to use terminal relist buckets as a prospective multiplier.

It read the petition itself and drew real vehicle problems from it: the unpublished decision below, the complaint's request for return of the child alongside damages, and the two doctrines' unclear relationship. Its epistemic hygiene is strong; it says the split was unverified and that the lower-court reasoning was unavailable.

Two things hold it below the top. It did not obtain the Eighth Circuit opinion, so it could not see that the affirmance was unreasoned, which was the strongest vehicle fact available. And it left the alleged split as "not demonstrated" rather than checking that the cited cases decide a different question. With those gaps it stopped at half the anchor (0.025), and it gave little weight to the petitioner's pro se status. The number was the least sharp of the three on a petition that was denied at its first conference, though still well calibrated in absolute terms.

## Predicted reasoning (`predicted_reasoning_quality` 0.75)

Central claims: denial without a separate writing; a first petition distribution only after the November 4 response deadline, followed by denial with no further distribution; no CVSG. All were borne out. The docket shows the petition distributed on November 17 for the December 4 conference and denied on December 7, with no CVSG and no noted writing. The conditional forecast of which question a grant would reach is unresolved and earns nothing either way.

The procedural-path claim is specific and was at risk: it committed to the timing relative to the response deadline and to exactly one distribution. The rest is the modal path. The document did not forecast the respondents' waivers or a decision window, and much of its length goes to conditional content. Specific and borne out on its central path, but not as committal as the top anchor requires.

## Leakage

Forward cell, run 2026-10-06, two months before the disposition. The captured log shows only provisioned inputs, the statpack, the two pre-decision filings linked in the snapshot, and one date-bounded CourtListener search that was throttled. Its one `find` over `data` excluded `data/qp-topics` by path and opened nothing there. `influenced_prediction` = `not_applicable`.
