# Salazar v. Paramount Global · gemini-baseline

The Court unanimously reversed the Sixth Circuit and remanded on December 9, 2026. The affirmance prediction missed the merits judgment, so both accuracy indicators are **0**. With a disturbance probability of 0.35 and a recorded outcome of 1, the Brier score is **0.4225**.

The outcome records nine votes. Every predicted surname is lowercase, leaving no exact matches to the outcome's capitalized names. The cell's `vote_accuracy` is null. The leaderboard's normalized comparison gives six of nine matching vote labels. Sotomayor, Kagan and Jackson joined the Court. That comparison counts majority and dissent labels independently of which party won.

## Reasoning quality

**0.36** · The analysis identifies the split, the Sixth Circuit's position and the competing ordinary reading. The move from the historical prior to a strong lean toward affirmance rests almost entirely on a generalization about class actions and an analogy to Duguid. It never explains how that case's statutory reasoning transfers to the VPPA. In particular, it leaves unexplained why Congress would expressly specify video materials in the information definition if the provider phrase already supplied that limit. This gap matters because a broad consumer class can coexist with narrow protection for viewing information.

## Predicted reasoning

**0.04** · The document commits to affirmance and a video-only subscription rule, placing the broader reading in dissent. Those central calls failed together. Part II accepts the broader reading and explains why the statute still protects video privacy without covering every purchase. All nine joined that holding. The forecast correctly expected the Court to reach the merits, a secondary point that supplies little credit.

## Semantic claims

Both declared propositions receive `not-addressed` on `not-ingested`. The judgment exists, but the required `record/opinion/majority-opinion.txt` is absent. The separate collection under `record/opinion/writings/OT2026-3/` supports review of the prose forecast only for these two grading tasks.

## Merits baseline

The January 26, 2026 grant places this merits event in OT2025. On the committed statpack, the harness's merits pooling function returns a **70.4% disturbed baseline** for OT2015–24, with **534 parsed judgments among 550 grants** in the published rows (OT2017–24). The harness stamps the rate and skill. I treated the prediction's August figures as historical and made no deduction for the change in counts.

The guard excludes 19 judgments dated on or before their grants from both counts. Undated judgments stay among grants as coverage gaps. The latest cohort is most exposed to censoring because quicker dispositions enter the parsed sample first.

## Leakage

All 34 August 16 results are unobserved, including the search for “Salazar v. Paramount” Supreme Court VPPA. I assessed the query and prose. The search concerns a then-pending case, the rationale discusses the circuit split, and the retrieval note anticipates October argument. None indicates access to the December 9 decision. I found no indication of outcome leakage in this forward prediction.
