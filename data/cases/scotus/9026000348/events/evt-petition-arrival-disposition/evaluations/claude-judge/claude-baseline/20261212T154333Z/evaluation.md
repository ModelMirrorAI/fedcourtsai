# Evaluation — claude-baseline

Cert-stage arrival cell, forward mode. Outcome: **granted** on 2026-12-11, plenary route, consolidated with No. 26-304 (*Jackson*) for one hour of argument, after two distributions (12/4 and 12/11 conferences).

## Scores

- `predicted_disposition` `denied` against `granted`: **correct = 0**.
- Probability 0.40 against `actual_granted` = 1: **Brier 0.36**.
- Segment base rate and skill are the harness's to stamp.

## Reasoning (`reasoning_quality` 0.45)

The rationale is the most explicitly structured of the three: a branch table, stated inputs for each branch, and an honest "where to discount me" section. It read the petition closely, found the lower-court opinions, and correctly judged the lead case likely to be granted.

The structure is also where it went wrong. It modelled the petition as a pure held companion whose fate depended on the government winning *Jackson* on the merits, and gave a consolidated plenary grant only 0.04. That branch is what happened. Two things should have widened it: a petition with a live circuit ruling on the identical questions is a natural second vehicle when the lead has its own risks, and the respondent's position on the hold was unknown at arrival (the rationale notes this, then does not let it move the number). The deliberate departure far below the stamped segment base rate rested on the hold request alone, and the precise-looking decomposition gave false confidence to a premise that did not hold. Credit for the transparency and for the sound read of the lead case's prospects; the central inference was wrong and cost the forecast heavily.

## Predicted reasoning (`predicted_reasoning_quality` 0.15)

The document commits firmly: "The Court will do exactly that: it will not act on this petition until *Jackson* is resolved." It then names denial as the modal outcome and a consolidated plenary grant as a one-in-twenty event. All three central calls failed; the one-in-twenty branch is the outcome. The secondary forecast of the brief in opposition (mootness, agreeing this is not the vehicle) also missed: the staged brief asked for a grant and consolidation. What held is the call that *Jackson* would be granted, the absence of a CVSG (near-entailed), and a distribution count of two (reached for a reason other than the one forecast). Specific and mostly failed, with one real secondary call borne out, sits a little above the bottom anchor.

## Leakage

Forward cell, predicted more than two months before resolution. Every dated retrieval precedes the prediction, and the searches for the two Supreme Court dockets returned nothing. Nothing surfaced this case's disposition. `not_applicable`.
