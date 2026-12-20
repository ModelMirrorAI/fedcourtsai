# Evaluation: codex-baseline, evt-order-cvsg-disposition (scotus/73279966)

**Outcome:** petition denied December 7, 2026, with no noted dissent. **Prediction:** granted, P(grant) 0.58.

- `correct` = 0 (predicted `granted`, actual `denied`).
- `brier_score` = (0.58 - 0)^2 = 0.3364.
- Cert-stage cell: no vote accuracy, no semantic grades. The segment base rate, skill and claim scores are the harness's and are left unset.

## Reasoning quality: 0.60

The rationale is the most disciplined of the cell on the pre-brief record. It anchored on the strictly-prior high-band pool and the CVSG cut, and said plainly that the two are not independent boosts. It then did the one piece of independent legal checking that mattered: it read the Third Circuit's CoreCivic opinion and found that the majority expressly distinguished the Ninth Circuit's Nwauzor decision as a burden on a contractor rather than a contracting ban, so the claimed circuit conflict was soft. It also gave real weight to the respondents' points (the contract's state-law compliance clause, the neutral-wage-law framing, no preemption split). Those are the considerations most consistent with a denial over a government grant recommendation.

What it got wrong is the size of the upward move. From an anchor of about 0.35 it went to 0.58 chiefly on an anticipated SG grant recommendation it did not yet have, while its own analysis had just undercut the split. The SG forecast was right, and the Court denied anyway. The number was the least wrong of the three, and the document was honest that it was "judgmental" and that denial was "entirely plausible", but the direction of the final call failed. The candidate also wrote in mid-September without checking the docket for the SG brief filed three days earlier, which forward mode allowed; that left available signal unused, though here the signal pointed the wrong way.

## Predicted reasoning: 0.30

Central claims and how they fared:

- Grant for plenary review: failed. This is the document's lead call.
- United States will support review: held, and it was a real call when made on the May baseline.
- One or two more distributions before disposition: failed on the range (there were three), though the at-least-one floor held.
- Disposition in late 2026 or the first half of 2027: held (December 7, 2026).
- If denied, an unexplained order with no separate writing: held.

The lead disposition call failed, which costs most of the grade. The document sits a little above the 0.25 anchor because the secondary claims that the record resolves were mostly right and the denial-branch forecast (a plain denial, no writing) matched what happened. The conditional content on the merits ground and the summary route never came into play and earns nothing either way.

## Leakage

Forward cell, predicted about eleven weeks before the denial. The log shows provisioned inputs, the statpack, two rule lookups that returned nothing usable, and CourtListener searches for the CoreCivic opinion. Nothing about this petition's disposition was retrieved or could have been. `influenced_prediction` = `not_applicable`.

## Big case: 0.60

A substantial federal-state dispute over detainee labor at contractor-run immigration facilities, with a roughly $37 million judgment and a government grant recommendation, but confined to one State's statute and ended by an unexplained denial.
