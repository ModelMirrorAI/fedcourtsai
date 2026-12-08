# gemini-baseline — evaluation

**Cell:** cert stage, arrival moment, forward mode. Outcome: **denied** (Dec 7, 2026), one distribution, no CVSG, no noted dissent.

## Scores
- `correct` = 1 (predicted `denied`, actual `denied`).
- `brier_score` = (0.01 − 0)² = 0.0001.
- Base rate, skill and claim scores are the harness's; not written here.

## Reasoning quality — 0.5
The rationale is a single paragraph. It names the right anchor family (the baseline band's reached rate for a private petitioner, about 5%) and adjusts down to 1% for sound reasons: self-represented filing, state-law unemployment dispute, generalized equal-protection claim, no split, poor vehicle. All of that is consistent with the outcome. But it is thin: the log shows the questions-presented file was read and not the petition itself, there is no engagement with the lower-court posture or with why the federal-statute theory fails, and the size of the downward adjustment is asserted rather than argued. I did not re-pool the anchor figure; the "~5%" is stated loosely and I take it as stated, neither crediting nor docking its precision. Right direction, adequate, shallow.

## Predicted reasoning — 0.5
Central claims: denial; no distribution beyond the first conference; no CVSG; no separate writing. All four were borne out by the docket and outcome. But each is the default path for an unremarkable paid petition — the document commits to nothing beyond the outcome and the absence of signals (no timing, no call on the response, no account of the route). The conditional "if granted" content never came into play and earns neither credit nor penalty. Right in direction and generic: the 0.5 anchor.

## Leakage
Forward cell, predicted 2026-09-27, resolved 2026-12-07. The transcript's results are unobserved throughout, so I graded each call on its query: provisioned record, statpack, schema, and two corpus queries bounded before 2026-09-23. Nothing sought or reflects this petition's disposition. `not_applicable`.
