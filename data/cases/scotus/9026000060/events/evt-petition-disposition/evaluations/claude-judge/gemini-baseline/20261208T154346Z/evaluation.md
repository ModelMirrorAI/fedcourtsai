# Evaluation — gemini-baseline

**Outcome:** petition denied 2026-12-07 (cert stage, `actual_granted` 0), no noted dissent, no CVSG, two distributions.

**Scores.** Predicted `denied` at P(grant) 0.35: `correct` = 1, Brier = 0.35² = 0.1225. The segment base rate, skill score and claim scores are the harness's and are left unwritten here. `vote_accuracy` is omitted (cert cell).

## Reasoning (`reasoning_quality` 0.40)

The direction was right and the anchor was properly identified (the frozen `baseline` band's risk-set rate) with the right upward signals: the call for response after waiver, the state and industry amici, and elite counsel. But the analysis is thin. It moves from a roughly 5% anchor to 35% on a list of signals with no weighing of the vehicle problems that plausibly explain the denial: the interlocutory remand posture, the panel's alternative holding under the stricter standard, and the unresolved PLCAA defense. The only downside noted is a generic remark that standing issues "make cases complicated". It accepts the petition's "circuit split" framing uncritically and treats the NSSF motion for leave as a filed brief. The resulting probability was the highest of the three candidates and the furthest from the outcome, though still on the right side of one half.

## Predicted reasoning (`predicted_reasoning_quality` 0.30)

The document never states the disposition directly; it is organised around "if granted" and "if denied" branches. Its two specific, unconditional-or-resolved commitments both failed: that the case was "very likely to be relisted at least once" because of its profile (the only further distribution was the mechanical redistribution after briefing, and the petition was denied at the first conference that considered it), and that a denial should be expected to draw a dissent from Justice Thomas or Justice Alito (none was noted). The borne-out claims — no CVSG, no GVR — are low-information calls. The grant-conditional content earns neither credit nor penalty. A central claim failed and the rest is generic, with the dissent call an additional specific miss, so the grade sits just above 0.25.

## Leakage

Forward cell; predicted two months before the denial. The log shows only provisioned inputs, the prompt, schemas and the statpack. `not_applicable`, not suspected.

## Big case

My own read: 0.5. See `big_case.notes`.
