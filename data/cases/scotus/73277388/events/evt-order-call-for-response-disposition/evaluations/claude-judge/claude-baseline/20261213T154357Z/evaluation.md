# Evaluation — claude-baseline

**Cell:** scotus/73277388, `evt-order-call-for-response-disposition` (stage `cert`, moment `response-requested`). Outcome: `dismissed` (Rule 46 stipulated dismissal, 2026-12-10), `actual_granted` 0.

## Scores
- `correct` = 0: predicted `denied`, actual `dismissed`. Exact label match is the rule; neither cert exception applies.
- `brier_score` = (0.20 − 0)² = 0.04.
- `vote_accuracy` omitted (cert stage). Segment base rate, skill and basis are the harness's; left null.
- No `semantic_grades` (cert cell, no declared semantic set).

## Reasoning quality — 0.55
A compact, honest rationale: correct band anchor, a sensible refusal to stack the amicus cut on top of the response-request signal, and a fair account of the vehicle problems (unpublished per curiam, untimely en banc petition, a split that may dissolve into Maryland law). Its weakest step is the use of the companion's fate. It found that *Continental Finance v. Johnson*, No. 25-34 — the controlling published decision on the same issue — had been dismissed with zero distributions, "probably by agreement", and read that only as making this petition the sole remaining vehicle, nudging the grant probability up. The more natural inference, that a parallel dispute on the same rule had settled out and this one might too, was not drawn, and that is the path the case took. The document also notes that the cell runs almost a year after its snapshot without asking what a year without a disposition implies. The "severalfold" multiplier for a call for a response is asserted rather than supported, and 0.20 overshot. Candid about uncertainty (10–30% range).

## Predicted reasoning — 0.3
Central claims: (1) denial once the brief in opposition arrives — not borne out on route or label (no BIO; Rule 46 dismissal), no-grant direction held; (2) redistribution for a January/February 2026 conference and denial at the first post-response conference — specific and failed (six extensions to November 2026, no second distribution); (3) CVSG unlikely — borne out, low-discrimination; (4) no separate writing — unresolved, framed on a denial. The forecast of the BIO's arguments and the conditional merits content cannot be tested. Right in direction only; the specific procedural path it committed to failed and no settlement path was contemplated. Slightly above the 0.25 anchor for the correct no-grant direction and no-CVSG call.

## Leakage
Forward cell; the docket confirms the case was open at prediction time. One captured call carries `retrieved_doc_date` 2026-05-07 — the companion petition's dismissal, disclosed in the prose. That is a companion ruling predating this event's resolution: legitimate forward signal, not leakage. No own-case outcome material surfaced. `influenced_prediction` = `not_applicable`.

## Big case — 0.25
Sectoral FAA-preemption question on an unpublished affirmance; ended by private stipulation.
