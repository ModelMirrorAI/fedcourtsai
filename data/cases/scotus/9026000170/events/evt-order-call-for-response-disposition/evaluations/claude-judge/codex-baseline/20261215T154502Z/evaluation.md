# Evaluation: codex-baseline

**Outcome.** Certiorari denied on December 14, 2026, with no noted dissent (cert-stage cell, `response-requested` moment).

**Scores.** Predicted `denied` at P(grant) = 0.12. `correct` = 1; Brier = (0.12 - 0)^2 = 0.0144. Base rate and skill are the harness's to stamp; no vote accuracy on a cert cell; no semantic grades on a cert cell.

## Reasoning (`reasoning_quality` 0.72)

The rationale is disciplined about its information set: it reads the August 29 snapshot, says plainly that no response text was available, and separates what the petition asserts from what a court found. The anchor is computed from the statpack's risk-set fields for the frozen band over strictly prior Terms, and the candidate is candid that the lift to 12% for the response request is a judgment call with no table behind it. It also correctly refuses to apply the terminal relist-0 rate to a petition that was certain to be redistributed, and it treats the VLSI counsel listing as not an amicus filing, which the later docket bears out (the brief was not accepted).

The legal read held up. The downward factors it named, that the panel applied existing Federal Circuit precedent with a plausible Cuozzo/Thryv basis and that the Director's policy change reduced urgency, are the themes the briefs in opposition pressed. What keeps the score from higher is the net weighting: having listed "substantial" downward considerations, it still more than doubled the anchor, and it identified no vehicle-specific weakness beyond the policy change. The denial is consistent with a 12% forecast, so this is a mild calibration reservation, not an error.

## Predicted reasoning (`predicted_reasoning_quality` 0.72)

Central claims: denial after the response, no separate writing, the distribution path (one more distribution, zero or one true relists), autumn timing with possible extension, and no CVSG. All were borne out on the docket: the SG took an extension, both oppositions were filed, the petition was distributed for December 4, rescheduled, redistributed for December 11 and denied December 14 with no writing.

The document commits to its calls without hedging, which earns it more than the middle of the scale. It stays below the top because the timing and procedural path are stated loosely ("autumn", "zero or one relists") and it did not forecast what the responses would say. The grant-conditional content (question as presented, plenary route) earns neither credit nor penalty.

## Leakage

Forward cell, predicted October 29, 2026, about six weeks before the denial. The log shows no retrieval of this docket's later history: one general-precedent web search (result unobserved, query aimed at Thryv/SAS rather than this petition), one throttled CourtListener search for Thryv, and corpus commands returning unrelated dockets. `influenced_prediction` = `not_applicable`.

## Stakes

My own read is 0.3: a technical reviewability question confined to inter partes review practice, with no accepted amicus support and a prospective agency fix already in place.
