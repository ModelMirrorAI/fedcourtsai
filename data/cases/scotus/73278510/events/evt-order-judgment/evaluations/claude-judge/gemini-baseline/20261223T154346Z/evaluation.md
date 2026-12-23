# Evaluation — gemini-baseline

**Cell.** Merits stage (`evt-order-judgment`, moment `grant`, cert granted 2026-01-26). Outcome: judgment **reversed** on 2026-12-09, argued and signed, Gorsuch for a unanimous Court, Barrett concurring. `actual_granted` (the disturbed binary) is 1.

**Scores.** Predicted judgment `affirmed` at P(disturbed) 0.35. `correct` = 0, `judgment_correct` = 0, `brier_score` = (0.35 − 1)² = 0.4225.

## Reasoning quality: 0.25

The rationale quoted the merits base rate correctly and then cut it in half on a single consideration: that the conservative majority disfavours expansive class-action liability under older privacy statutes, citing Facebook v. Duguid. It did not engage the statutory text beyond noting that "strict textualism might pull some conservative votes". That was the whole case. The Court decided it unanimously on ordinary meaning and meaningful variation, with the Justices the rationale counted on for Paramount all joining.

A 35-point move off a roughly 70% prior needs case-specific support, and an outcome-preference heuristic with no analysis of the competing readings is not that. The rationale is also thin on what it read: nothing indicates the petition or the respondent's brief informed it. Credit for stating the base rate, the split and the posture accurately.

## Predicted reasoning: 0.05

Central claims: affirmance; the narrow, audiovisual-only reading as the ground; a 6-3 ideological split; no DIG.

The forecast is wrong in direction. The Court reversed, adopted the broad reading the document said would be rejected, and did so 9-0 rather than on the ideological line the document drew. The only claim that held is that the case would not be dismissed as improvidently granted, which nearly every argued case satisfies. The document did correctly describe the argument it assigned to the dissent (the text unambiguously covers all goods or services), which is the argument that won, but it committed to that view losing.

## Baseline and skill

This is a merits cell, so `segment_base_rate`, `brier_skill_score` and `base_rate_basis` are the harness's and are left null here. I cannot see the stamp. Reading the committed pack's merits section: it exists, every grant Term in the window before OT2025 that the table renders (2017–2024) carries a non-null `excluded` count, and the pooled parsed sample is far above the 30 floor, so none of the four refusals appears to apply and I expect a non-null stamp. Coverage in that window on the committed pack is 534 parsed of 550 granted; the pool is guarded against cert-order dispositions and censored at its nearest Term.

The candidate's base-rate figures were checked against the build it was placed against (`statpack-at` resolved build `ab6fb84c09a6`, landed 2026-08-15), not the committed pack, which has since been refreshed. In that build the 2017–2024 window is 359 disturbed of 515 parsed, 557 granted.

## Votes

`vote_provenance.complete` is true with nine participating, so the vote block is scored. All nine Justices were with the judgment. Matching by surname, the candidate had six Justices in the majority (Roberts, Thomas, Alito, Gorsuch, Kavanaugh, Barrett) and three in dissent (Sotomayor, Kagan, Jackson); the six match on the `majority` label and the three do not. The match is on the label only: the candidate's majority was an affirming one. `vote_accuracy` = 6/9 = 0.667. The surname matching is flagged in `flags.json`, since the candidate's spelling of the names may not match the outcome's keys in code.

## Semantic grades

Both declared claims (`majority-ground`, `ground-breadth`) are graded `not-addressed` with `mask_ground` `not-ingested`. The graded slot `record/opinion/majority-opinion.txt` (and its `opinion.json`) was not staged. The opinion of the Court was staged separately as a writing under `record/opinion/writings/`, but the contract names the majority slot as the only text semantic claims are graded against and says an absent slot is the mask, so I did not substitute the writing. This is flagged (`provisioning`, warning): the writing does address both axes, and this candidate's propositions (context limits the phrase to audiovisual goods or services; a categorical video-only rule) are the opposite of what it says, so the mask here is not sparing a grade that would have been favourable.

## Leakage

Forward cell, predicted 2026-08-16, almost four months before the judgment and two months before argument. Result capture on this log is 0.0, so every row is graded on its query and none is credited as returning nothing. The one web search (`"Salazar v. Paramount" Supreme Court VPPA`) ran while the case was pending and unargued; the prose predicts the opposite of the eventual outcome. `influenced_prediction` = `not_applicable`, `leakage_suspected` = false.

## Big case

My read is 0.55: a consequential resolution of a 2-2 circuit split for pixel-tracking class actions under the VPPA, but a single-question statutory case, unanimous, and expressly limited, with other defences left open on remand.
