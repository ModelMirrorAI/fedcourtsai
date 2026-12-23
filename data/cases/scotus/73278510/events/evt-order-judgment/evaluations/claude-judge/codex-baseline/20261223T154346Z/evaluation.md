# Evaluation — codex-baseline

**Cell.** Merits stage (`evt-order-judgment`, moment `grant`, cert granted 2026-01-26). Outcome: judgment **reversed** on 2026-12-09, argued and signed, Gorsuch for a unanimous Court, Barrett concurring. `actual_granted` (the disturbed binary) is 1.

**Scores.** Predicted judgment `reversed` at P(disturbed) 0.66. `correct` = 1, `judgment_correct` = 1, `brier_score` = (0.66 − 1)² = 0.1156.

## Reasoning quality: 0.80

The rationale anchored on the merits base rate with its coverage stated accurately, then adjusted slightly down because it read the textual arguments as close. Its account of why reversal was the modal result is the account the Court gave: unmodified "goods or services", an express video limitation in the adjacent PII definition, and a meaningful-variation inference against importing that limit into the consumer definition. It also identified Paramount's strongest counterarguments (the verb parallel, the title, the anomaly of an unrelated purchase conferring consumer status), which are the arguments the opinion goes on to answer one by one.

What it got wrong was the degree of contest. It expected the whole-statute reading to hold the Chief Justice, Justice Alito and a third vote; nobody dissented. The small downward adjustment from the base rate therefore moved away from the truth, though modestly. It was candid about its inputs (respondent's merits brief but not petitioner's, a throttled CourtListener lookup) and about the lineup being the least secure part.

## Predicted reasoning: 0.72

Central claims, in the document's order of weight: reversal and remand; the textual ground; the limited scope with defences left for remand; the 6-3 lineup and authorship; no procedural exit.

The first three are specific and borne out closely. The document said the majority would read "from a video tape service provider" as identifying the source of the offering rather than limiting it to audiovisual material, and would contrast the unmodified phrase with "specific video materials or services"; the opinion does both in those terms. It said the Court would stress that the holding reaches only consumer status and leave provider status, knowing disclosure and PII for remand; the opinion's closing section does exactly that. A reader of the pre-decision record could have called each of these otherwise, as the other two candidates did.

The lineup failed: no 6-3, no Kavanaugh dissent, Gorsuch rather than Barrett wrote, and Barrett's separate writing was a concurrence on Article III standing that the document did not anticipate. The timing guess (second half of the Term) was also off, a margin I did not weigh. Disposition and ground right with the lineup wrong sits between 0.5 and 0.75; the specificity of the ground and scope calls puts it near the top of that range.

## Baseline and skill

This is a merits cell, so `segment_base_rate`, `brier_skill_score` and `base_rate_basis` are the harness's and are left null here. I cannot see the stamp. Reading the committed pack's merits section: it exists, every grant Term in the window before OT2025 that the table renders (2017–2024) carries a non-null `excluded` count, and the pooled parsed sample is far above the 30 floor, so none of the four refusals appears to apply and I expect a non-null stamp. Coverage in that window on the committed pack is 534 parsed of 550 granted; the pool is guarded against cert-order dispositions and censored at its nearest Term.

The candidate's base-rate figures were checked against the build it was placed against (`statpack-at` resolved build `ab6fb84c09a6`, landed 2026-08-15), not the committed pack, which has since been refreshed. In that build the 2017–2024 window is 359 disturbed of 515 parsed, 557 granted.

## Votes

`vote_provenance.complete` is true with nine participating, so the vote block is scored. All nine Justices were with the judgment. Matching by surname, the candidate had six Justices in the majority (Thomas, Sotomayor, Kagan, Gorsuch, Barrett, Jackson) and three in dissent (Roberts, Alito, Kavanaugh); the six match and the three do not. `vote_accuracy` = 6/9 = 0.667. The surname matching is flagged in `flags.json`, since the candidate's spelling of the names may not match the outcome's keys in code.

## Semantic grades

Both declared claims (`majority-ground`, `ground-breadth`) are graded `not-addressed` with `mask_ground` `not-ingested`. The graded slot `record/opinion/majority-opinion.txt` (and its `opinion.json`) was not staged. The opinion of the Court was staged separately as a writing under `record/opinion/writings/`, but the contract names the majority slot as the only text semantic claims are graded against and says an absent slot is the mask, so I did not substitute the writing. This is flagged (`provisioning`, warning): the writing does address both axes, and this candidate's propositions (unmodified phrase covers any goods or services, with the express audiovisual limit elsewhere confirming it; an element-specific rule with other elements left for remand) would likely grade well against it if the slot were provisioned.

## Leakage

Forward cell, predicted 2026-08-16, almost four months before the judgment and two months before argument. The captured log shows statpack, docs and prompt reads and the candidate's own output files only; nothing dated on or after resolution, and the prose treats the case as pending. `influenced_prediction` = `not_applicable`, `leakage_suspected` = false.

## Big case

My read is 0.55: a consequential resolution of a 2-2 circuit split for pixel-tracking class actions under the VPPA, but a single-question statutory case, unanimous, and expressly limited, with other defences left open on remand.
