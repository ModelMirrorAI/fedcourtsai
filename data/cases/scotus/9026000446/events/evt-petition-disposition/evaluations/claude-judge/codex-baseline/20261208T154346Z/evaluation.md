# Evaluation: codex-baseline, scotus/9026000446, evt-petition-disposition

**Outcome.** Certiorari denied on December 7, 2026, after a single distribution for the December 4 conference, on the government's waiver, with no response request, no CVSG and no noted writing.

**Scores.** Cert-stage cell. Predicted `denied` at P(grant) = 0.06; `correct` = 1, `brier_score` = (0.06 - 0)^2 = 0.0036. The segment base rate, its basis and the skill score are the harness's to stamp; I leave them null. No vote accuracy on a cert cell.

**Reasoning quality: 0.76.** The rationale is careful and well disciplined about what each anchor can and cannot support: it starts from the frozen baseline-band anchor, treats the no-amicus reference as overlapping rather than as an independent multiplier, and explicitly refuses to assign the terminal zero-relist rate to a still-live petition. It checked the asserted split against the primary opinions (McCreight, Bart) and correctly concluded that the petition's shorthand overstates a real but qualified tension, and it identified the vehicle friction (unpublished judgment, district-court findings of no nexus, pro se presentation). It is honest about what it did not retrieve (the Ninth Circuit authorities, a truncated petition).

What holds it below the others on the headline number: it landed slightly *above* the band anchor. It noted that the waiver and first-distribution posture supply no affirmative signal, but did not carry through the structural point that a petition distributed on a waiver is essentially never granted without a response first being called for, so the grant path runs through a low-probability intermediate step. That decomposition would have pulled the number below the anchor rather than above it. The federal-sector provision issue is mentioned only in passing. The direction was right and the probability low, but 6% was the least well calibrated of the three for this posture.

## Predicted reasoning

**Grade: 0.8.** Central claims, in the document's order of weight: denial on the ordinary orders list after the December 4 conference; zero additional distributions; no CVSG; no separate writing. All four are borne out by the docket and `outcome.json`. The conditional material (QP scope, plenary route at 85%, merits reasoning) turns on a grant that did not happen and earns neither credit nor penalty. The document commits to concrete, checkable calls on timing and path, which lifts it above generic; it stays short of the top because the calls are the modal path for a waived, first-distribution petition, the CVSG call was close to given by the United States being the respondent, and it was marginally less committal on the date and mechanism (response request versus relist) than a fully specific forecast.

## Leakage

Forward mode; the prediction ran on 2026-11-15 and the petition was denied on 2026-12-07. I scanned the log and prose for this petition's own disposition surfacing as decided and found none. The single legible document date (2026-11-12) belongs to an unrelated denial returned by a generic corpus query. Two web-search rows are unobserved; graded on their queries, both target the Eleventh Circuit's McCreight opinion. `influenced_prediction` = `not_applicable`.

## Stakes

My own read is 0.2: a recurring but procedural Title VII preservation question, from an unpublished judgment, with no amicus interest, denied without a response.
