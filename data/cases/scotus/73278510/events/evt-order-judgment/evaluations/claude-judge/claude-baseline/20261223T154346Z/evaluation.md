# Evaluation — claude-baseline

**Cell.** Merits stage (`evt-order-judgment`, moment `grant`, cert granted 2026-01-26). Outcome: judgment **reversed** on 2026-12-09, argued and signed, Gorsuch for a unanimous Court, Barrett concurring. `actual_granted` (the disturbed binary) is 1.

**Scores.** Predicted judgment `affirmed` at P(disturbed) 0.45. `correct` = 0, `judgment_correct` = 0, `brier_score` = (0.45 − 1)² = 0.3025.

## Reasoning quality: 0.50

This is a careful rationale that reached the wrong side. It stated the base rate and its coverage accurately, read the respondent's merits brief and the petition, described the split correctly, and listed four reasons for going well below the prior: the Duguid pattern of narrow readings for repurposed statutes, the weak directional signal of a grant taken to resolve a 2-2 split, the strength of the contextual arguments, and the advocacy and amicus imbalance.

Each was reasonable to raise and each turned out not to matter. The decisive error is in the third: it judged the verb parallel and prepositional tether to be "exactly the contextual arguments this Court's majority has favored", and treated the meaningful-variation point from the PII definition as support for the narrow reading. The Court read that same provision the other way, as proof Congress knew how to say "video" and chose not to, and dismissed the other contextual arguments in a paragraph each. The amicus count and counsel quality are weak evidence, as the rationale itself said, and the Duguid analogy substituted a pattern for the text.

It keeps half credit because the hedging was honest and correctly placed. It stayed near a coin flip, named "a Gorsuch/Kagan-led textualist coalition for reversal" as the live alternative, said the directional call rested on an analogy rather than case-specific evidence, and said a later cell could reasonably land on the other side. That alternative is what happened, with Gorsuch writing.

## Predicted reasoning: 0.10

Central claims: affirmance on the audiovisual-only reading; a contextual ground invoking Duguid; a 6-3 lineup with Barrett writing and Gorsuch dissenting; the provider question reserved; no DIG.

The document is specific and its central claims failed. The judgment was reversed, the ground was ordinary meaning rather than context, each contextual argument it expected the majority to adopt was rejected, Duguid does not appear, and there was no dissent. By the anchors that is the bottom of the scale.

Two things keep it just off zero. It correctly forecast that the Court would leave open whether Paramount is a video tape service provider, which the opinion does on remand. And it assigned the plain-text, meaningful-variation position to Justice Gorsuch as author, naming a Gorsuch-led reversal as the main alternative path; he wrote that reasoning, though for the Court rather than in dissent. Neither rescues a forecast wrong in direction. The possible concurrence it mentioned (on the PII definition limiting liability) is not the one that was written; Barrett's concerned standing.

## Baseline and skill

This is a merits cell, so `segment_base_rate`, `brier_skill_score` and `base_rate_basis` are the harness's and are left null here. I cannot see the stamp. Reading the committed pack's merits section: it exists, every grant Term in the window before OT2025 that the table renders (2017–2024) carries a non-null `excluded` count, and the pooled parsed sample is far above the 30 floor, so none of the four refusals appears to apply and I expect a non-null stamp. Coverage in that window on the committed pack is 534 parsed of 550 granted; the pool is guarded against cert-order dispositions and censored at its nearest Term.

The candidate's base-rate figures were checked against the build it was placed against (`statpack-at` resolved build `ab6fb84c09a6`, landed 2026-08-15), not the committed pack, which has since been refreshed. In that build the 2017–2024 window is 359 disturbed of 515 parsed, 557 granted.

## Votes

`vote_provenance.complete` is true with nine participating, so the vote block is scored. All nine Justices were with the judgment. Matching by surname, the candidate had six Justices in the majority (Roberts, Thomas, Alito, Kagan, Kavanaugh, Barrett) and three in dissent (Gorsuch, Sotomayor, Jackson); the six match on the `majority` label and the three do not. The match is on the label only: the candidate's majority was an affirming one. `vote_accuracy` = 6/9 = 0.667. The surname matching is flagged in `flags.json`, since the candidate's spelling of the names may not match the outcome's keys in code.

## Semantic grades

Both declared claims (`majority-ground`, `ground-breadth`) are graded `not-addressed` with `mask_ground` `not-ingested`. The graded slot `record/opinion/majority-opinion.txt` (and its `opinion.json`) was not staged. The opinion of the Court was staged separately as a writing under `record/opinion/writings/`, but the contract names the majority slot as the only text semantic claims are graded against and says an absent slot is the mask, so I did not substitute the writing. This is flagged (`provisioning`, warning): the writing does address both axes, and this candidate's propositions (a contextual-textualist affirmance; a categorical audiovisual-only rule) are contradicted by it on the ground, while its breadth proposition's categorical framing and reserved provider question partly track it, so the mask here hides a mixed result rather than a favourable one.

## Leakage

Forward cell, predicted 2026-08-16, almost four months before the judgment and two months before argument. The captured log shows provisioned record reads, statpack reads and one corpus query that failed on usage; no web or CourtListener call. The prose discloses training-time knowledge of the cert-stage history only, and predicts the opposite of the eventual judgment. `influenced_prediction` = `not_applicable`, `leakage_suspected` = false.

## Big case

My read is 0.55: a consequential resolution of a 2-2 circuit split for pixel-tracking class actions under the VPPA, but a single-question statutory case, unanimous, and expressly limited, with other defences left open on remand.
