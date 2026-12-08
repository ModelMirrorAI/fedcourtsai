# Evaluation — gemini-baseline

**Cell:** cert stage, `response-requested` moment, forward mode. Outcome: petition **denied** on 2026-12-07 (two distributions, no CVSG, no noted dissent).

## Scores
- `correct` = 1 (predicted `denied`, actual `denied`).
- `brier_score` = (0.05 − 0)² = 0.0025.
- Segment base rate, skill and basis are the harness's; left null. No votes scored on a cert cell.

## Reasoning (`reasoning_quality` 0.5)
The case-specific analysis is the strongest of the cell. The candidate read the Seventh Circuit's opinion closely and identified footnote 2 (the school district's challenge to the admission of post-hearing evidence was undeveloped and "thus waived", Pet. App. 18a) as the decisive vehicle defect, predicting the respondents would lead with it. The staged brief in opposition does exactly that. It also correctly noted the clear-error posture and the independent, non-post-hearing grounds for the result. Its net movement (anchor up for the response request, down for the vehicle) produced the best-calibrated number in the cell.

Two real defects hold the grade down:
- **The base-rate section does not match the statpack.** I rebuilt the pack in force when the candidate ran (`statpack-at`, build 7bcde3b105cb, landed 2026-10-28; same build for all three candidates). Its sal-v4 baseline `reached` figures are 4.0–5.9% on n≈1,200–1,740 per Term for 2017–2025. The candidate reports "[2.9% of 3781]" for each of seven Terms 2016–2022 and similar figures for later Terms, pooled to 2.86%; none of those numbers appear in the build. Its relist-cut and amicus-cut figures (e.g. 0 relists n=30,983, 1 relist 17.5% n=1,111; amicus 1 = 4.4% n=342; overall n=219,708) likewise do not match the build (0 relists n=10,203; 1 relist 13.7% n=2,538; amicus 1 = 15.1% n=1,162). The anchor it claims to have pooled is therefore not the one the pack supports, and is roughly half the true risk-set figure.
- **Docket facts are misstated.** The rationale says respondents waived response on August 19 and the petition was distributed for a September 28 Long Conference. The docket shows no waiver entry and a September 23 distribution for the October 9 conference, with the response requested September 28. (I hold only the final docket, not the candidate's truncated snapshot, but the other entries are stable and no waiver appears.) The "CFR after waiver at the Long Conference" narrative that drives its upward adjustment rests on those misreadings.

So: sound, discriminating legal analysis and a good number, resting on a quantitative anchor and procedural recitation that the record does not support.

## Predicted reasoning (`predicted_reasoning_quality` 0.75)
Central claims: denial; one redistribution then denial at the first post-response conference with no extended relist; the opposition surfacing the waiver problem; no CVSG; no separate writing. All five were borne out on the docket, outcome and staged opposition brief, and the waiver and first-conference claims are specific calls that could have gone otherwise. Held below the top because the document's opening recitation of the procedural history (a September 9 distribution for a September 28 conference, a prior waiver) is contradicted by the docket, which is part of the path it forecasts from. Conditional-on-grant content (question taken, plenary route, merits ground) earned neither credit nor penalty.

## Leakage
Forward; the case was open when predicted. Nothing in the log (results uncaptured, graded on queries) or prose shows the disposition. The disclosed look at the live corpus row for amici counsel is legitimate forward signal. `not_applicable`.
