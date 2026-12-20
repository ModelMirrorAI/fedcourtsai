# Evaluation — gemini-baseline

**Cell.** `scotus/73279966`, `evt-brief-sg-disposition` (stage `cert`, moment `sg-brief`). Outcome: petition **denied** on 2026-12-07 after three further conference distributions; no noted dissent from denial.

## Scores

- Predicted `granted` at P = 0.78 against a denial: `correct` = 0, `brier_score` = (0.78 − 0)² = **0.6084**.
- `vote_accuracy` omitted (cert stage). The segment base rate, skill score and basis are the harness's to stamp; `claim_scores` is computed in code.
- No `semantic_grades` block: a cert cell declares no semantic set.

## Reasoning quality — 0.33

What was sound: correct identification of the SG's unqualified grant recommendation, the right committed anchor (CVSG cut, with the band table beside it), and a fair summary of respondents' four counterarguments, including that *CoreCivic* itself distinguished this case.

What was weak: the adjustment is presented as an additive ledger (+35pp, +5pp, +5pp, −2pp) whose precision nothing supports. The SG-follow and SG-recommendation-share figures are stated as "empirical Supreme Court practice" with no source and no caveat that they are recollection. The +5pp for lower-court division and +5pp for stakes and counsel are features the SG-grant conditional already reflects, so they are counted twice, while the whole of respondents' case — which the document itself describes as "a plausible path to deny" — is worth 2 points. The 0.82 confidence compounds this. Small internal slips: the en banc dissenters are seven in one place and six in the forecast; the "$17+ per hour" wage and the Rule 15.8 window are asserted rather than drawn from the record; `relist-increment` at 0.85 reserves 15% for "a quirk in docket ingestion" in the same sentence that calls the redistribution virtually certain. The result is the lowest of the three probabilities, but the reasoning that produced it is the least disciplined.

## Predicted reasoning — 0.10

Central claims: (1) grant for plenary review — failed; (2) at least one and likely two further distributions — borne out on the count (three occurred), though forecast as the run-up to a grant; (3) the single QP taken unreformulated, plenary route — no question was taken; (4) on denial, a 45% chance of a noted dissent by a named group of Justices — none was noted, a mild miss given the hedge; (5) reversal on the discrimination prong if granted — conditional, unresolved. The lead call is wrong in direction and the document commits little on the denial branch that did occur; the distribution forecast is the only thing borne out.

## Leakage

Forward cell; prediction written 2026-10-23, before resolution. The log captured no results (coverage 0.0, the engine's standing shape), so the calls are graded on their queries: provisioned files, the statpack, and corpus queries that include the related petition No. 26-71 named in the SG brief — legitimate forward context, and not this petition. Nothing in the prose reads an outcome. `influenced_prediction` = `not_applicable`, `leakage_suspected` = false.

## Big case

My read 0.58: a real federalism question with operational weight for federal detention contracting and an SG grant recommendation, ending in an unaccompanied denial.
