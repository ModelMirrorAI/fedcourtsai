# Salazar v. Paramount Global — gemini-baseline

## Merits judgment and votes

The Court unanimously reversed the Sixth Circuit and remanded on December 9, 2026. The prediction of `affirmed` scores 0 for both judgment fields. With P(disturbed) = 0.35 and recorded actual_granted = 1, the Brier score is 0.4225.

The outcome records all nine votes. Lowercase surnames in the prediction have no exact matches to the outcome's capitalized keys, so the cell's vote_accuracy is null. The leaderboard's separate normalization yields six of nine matching majority/dissent labels. Sotomayor, Kagan and Jackson all joined. Matching labels do not imply a correct prediction of the winning party.

## Rationale

I scored reasoning.md 0.36. The rationale identifies the lower court's rule, correctly maps the split and recognizes the risk that textualists would favor Salazar. But the large move toward affirmance depends almost entirely on an asserted judicial preference against class liability. The Duguid analogy needs a textual link between the statutes to carry that weight. The rationale never explains how “from a video tape service provider” limits the product or why Congress expressly said “video” only in the neighboring information definition. It also overlooks how that definition independently limits liability even when consumer status is broad. Those gaps leave the main inference weak even before considering the unanimous result.

## Predicted reasoning

I scored the forecast 0.00. The document commits to an affirmance based on a video-only subscription rule and assigns the broad reading to a three-Justice dissent. All of those central calls failed. Part II embraces the reading assigned to the dissent and explains why it fits the statute's privacy purpose. The expectation that the Court would reach the merits was sound but incidental to the predicted resolution of the split.

## Semantic grades

The staged majority addresses both axes. References are to lines in majority-opinion.txt.

- **Majority ground (unsupported).** Part II, lines 156–188 and 265–276, treats the express video modifier in §2710(a)(3) as evidence against implying it in §2710(a)(1). The Act's title cannot narrow plain language.
- **Breadth (unsupported).** Lines 249–264 apply the unqualified phrase to subscribers generally, and lines 288–319 explain how a nonvideo transaction suffices. The forecast's categorical exclusion of people subscribing only to nonvideo services reverses the boundary the Court drew.

## Merits baseline

The January 26, 2026 grant falls in OT2025. The harness sets the stamped segment base rate and skill using disturbed judgments among parsed judgments in OT2015–OT2024. The committed merits table has 534 parsed judgments across 550 grants in the represented Terms (OT2017–OT2024), above the 30-case floor. All rows report exclusions. The guard puts 19 judgments dated on or before their grants outside the grant count. Undated judgments stay among grants as coverage gaps. Recent cohorts can favor faster decisions, especially OT2024 with 77 of 79 grants parsed. I used this coverage to check eligibility and treated the August forecast's figures as historical.

## Leakage

All August 16 results are marked unobserved, including the web search for “Salazar v. Paramount” Supreme Court VPPA. The query and prose concern the lower judgment and split. The search results themselves are unknown. The docket confirms that argument took place October 14 and judgment followed December 9. I found no evidence of outcome exposure. Influence is inapplicable for this forward prediction.
