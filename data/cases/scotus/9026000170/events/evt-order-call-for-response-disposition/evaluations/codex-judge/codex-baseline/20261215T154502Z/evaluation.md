# codex-baseline

The Court denied certiorari on December 14, 2026. The denial prediction was correct (1). With a grant probability of 0.12 and a realized value of 0, the Brier score is 0.0144.

## Reasoning quality

**0.91.** The rationale identifies the dispute that made a response worth requesting. FedEx characterized the Board’s refusal to decide who the real parties in interest were as a violation of a statutory duty. The Federal Circuit treated the requested relief as a challenge to institution and distinguished *SAS*, which concerned how an instituted review proceeds. The rationale also explains why the Director could agree that the Board should have resolved the dispute while still defending the bar on appellate review. The policy change reduced the need for prospective relief while leaving FedEx’s estoppel concern live.

I checked the historical statpack at `7bcde3b105cb` (sal-v4). The rationale uses the private petitioner’s strictly prior risk set and recognizes that a terminal relist count cannot measure the effect of calling for a response. The size of the increase to 12% rests on judgment. The appendix offered a further check on that increase: Qualcomm had offered to add Roambee, and the panel had already remanded the obviousness issue. Both facts bear on what further review could accomplish.

## Predicted reasoning

**0.84.** The central call was denial after opposition briefing, without a separate writing or a call for the Solicitor General’s views. Both respondents filed, and the December 14 order simply says “Petition DENIED.” The forecast allowed zero or one substantive relist, which fits the docket. Its expectation of one additional distribution missed a scheduling step. The November 17 distribution put the case on the December 4 calendar, the Court rescheduled it on December 3, and a December 7 distribution put it on the December 11 calendar. The conditional account of plenary review never came into play. The denial supplies no reason for the Court’s action.

## Leakage

The forward run took place on October 29, before the December 14 denial. Its case-specific reads concerned the petition and August snapshot. The denial-filtered corpus examples were other cases. The CourtListener lookup for *Thryv* was throttled, and the unobserved web call named *Thryv* and *SAS*. Its result is unknown. The queries and rationale show no exposure to this petition’s disposition.
