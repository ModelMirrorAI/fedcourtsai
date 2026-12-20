# Evaluation — codex-baseline

**Cell:** scotus/73279966, `evt-petition-disposition` (stage `cert`). **Outcome:** petition denied on 2026-12-07 after four distributions, with no noted dissent or statement.

## Scores

- `correct` = 0. The prediction named `granted`; the outcome is `denied`.
- `brier_score` = (0.68 − 0)² = 0.4624.
- The segment base rate, its basis and the skill score are the harness's to stamp; I left them null. Against the stamped segment base rate this forecast will score poorly, since it moved well above its own stated anchor and the petition was denied.
- No vote accuracy and no semantic grades: this is a cert cell.

## Reasoning (`reasoning_quality` = 0.60)

The rationale is the most disciplined of the three even though it landed on the wrong side. It anchored explicitly on a pooled strictly-prior high-band rate of about 35% and on the CVSG cut, and said plainly that the move to 0.68 was a judgmental adjustment, not a fitted figure. It read the Solicitor General's brief itself and identified the grant recommendation as the main upward driver. It also gave real weight to the counter-evidence that, with hindsight, plausibly mattered: the respondents' point that the June 2026 detention standards narrow the case's prospective reach, the disputed comparator facts, the contract's state-law compliance clause, the contested split, and Washington's reliance on Hencely. It named "whether the Justices view the revised standards and disputed comparator facts as making this a poor vehicle despite federal support" as its largest uncertainty, and it refused to treat the SG's brief as near-dispositive.

What holds the score down is the size of the adjustment. Having listed substantial vehicle objections, the rationale still nearly doubled its anchor on the strength of one signal, and the result was a confident miss. It was candid about what it had not verified (the revised standards, Hencely, the truncated briefs), which is a point for it, but those unverified items were the ones cutting against its number.

## Predicted reasoning (`predicted_reasoning_quality` = 0.30)

The central claims I graded, in the document's own order of weight: a plenary grant; one further distribution as the modal path; action in November or December 2026; an unexplained denial without separate writing if the Court denied; and the revised-standards argument as the principal route to denial.

The lead call, a grant for plenary review, failed, and that costs most of the grade. The procedural path was specific and held: the document forecast at least one more distribution (two followed), put the decision in November or December 2026 (December 7), and said a denial would most likely come without a writing (it did). Its identification of the vehicle argument as the main alternative path cannot be checked against an unexplained denial. The question-presented and summary-route content was conditional on a grant that never came and earns neither credit nor penalty. A failed central call with specific secondary claims borne out sits a little above the 0.25 anchor.

## Leakage

Forward cell, run 2026-10-08, about two months before resolution. The captured log shows only local inputs, the committed statpack, and three filings fetched from the docket's own links, all dated before the snapshot. Nothing dated on or after 2026-12-07 was retrieved and the prose treats the outcome as unknown. `influenced_prediction` = `not_applicable`; `leakage_suspected` = false.

## Big case

My own read is 0.50: a real federalism and immigration-detention question with a $37 million judgment and the United States supporting review, but a narrow wage issue that the Court declined to hear without comment.
