# Evaluation — gemini-baseline

**Outcome:** petition denied 2026-12-07 (standard denial, no noted dissent, two distributions, no CVSG). Cert-stage cell, forward mode.

**Scores.** Predicted `denied` at P(grant) = 0.25 → `correct` = 1, `brier_score` = 0.25² = 0.0625. The segment base rate, basis and skill score are the harness's to stamp; the forecast sits far above the stamped segment base rate's neighbourhood, so on a denial it will score below the naive baseline. No vote accuracy and no semantic grades on a cert cell. The claims block is scored in code.

## Reasoning quality — 0.45

The rationale is a single paragraph. It names the right anchor (the prior-Term paid baseline band, about 5%) and the right uplift signals (three cert-stage amici, a response called for after waiver, experienced counsel). But the analysis of the split is taken from the petition at face value: it calls the conflict a "clear 1-5 circuit split" and "exactly the kind of deep doctrinal split the Court takes," without testing whether the circuits' formulations actually diverge in outcome, without noting that the Court has long left this methodological disagreement alone, and without weighing an opposition it had not seen. The one counter-consideration it offers — that the result might be the same under either test, making this a poor vehicle — is the right one and plausibly what happened, but it is mentioned in a closing sentence and does not visibly restrain the number. The result is a fivefold move off the anchor resting on advocacy-side framing, which the denial at the first post-response conference shows was overconfident. The label was right; the reasoning behind the probability was thin and one-sided.

## Predicted reasoning — 0.50

The forecast document commits to the procedural path only: at least one more distribution after the BIO (borne out), one to two further distributions (one occurred), no CVSG (borne out), no separate writing on denial (borne out). It never states the disposition it expects — the denial appears only as a conditional ("Should the Court deny") — and its framing ("as the Court weighs the deep circuit split") points toward more engagement than the Court showed: the petition was denied at its first post-response conference with no relist. The redistribution after a called-for response is close to entailed by the docket posture, and the no-CVSG/no-writing calls are the modal outcomes for any private-party petition. Right in direction but generic, with no timing and no committed disposition: the 0.5 anchor. The grant-conditional content (single QP as written, plenary not summary) is unresolved and earns neither credit nor penalty.

## Leakage

Forward cell; the case was open on 2026-10-08. The log's result capture is 0.0, so every call is graded on its query: provisioned inputs, the statpack, one subject-matter corpus query bounded before the run date. Nothing targets this petition's disposition. `not_applicable`.
