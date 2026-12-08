# Evaluation — gemini-baseline

Cert-stage cell (`stage: cert`, moment `distribution`), forward mode. Outcome: **petition denied** on 2026-12-07, standard basis, no noted dissent, no CVSG, two distributions in total.

## Scores

- `correct` = 1: predicted `denied`, actual `denied`.
- `brier_score` = (0.12 − 0)² = 0.0144.
- Segment base rate, skill and basis are the harness's to stamp; left null. No `vote_accuracy` on a cert cell, and no semantic set is declared.

## Reasoning quality — 0.45

The direction is right and the main driver is correctly identified: a response request after the first distribution is a real signal, and the petition's evidentiary question is plausibly fact-bound. But the rationale is a single paragraph with little support:

- The key quantitative step — "the overall grant rate even with a response requested remains modest (typically 10-15%)" — is asserted without a source. The statpack it read has no response-request cut, so this figure is recalled rather than anchored.
- It says it anchors on "the baseline band rate (which is very low)" without stating the rate or the pool, so the size of the adjustment cannot be checked.
- "A circuit split on IDEA LRE tests" is taken from the petition without noting that the LRE tests are not the question presented.
- No engagement with the decision below (unpublished, fact-heavy, waiver of the admissibility objection), which is where the vehicle problems were.

The 0.12 itself is defensible for a called-for-response petition; the grade reflects thin support rather than a wrong conclusion.

## Predicted reasoning — 0.45

Central claims taken: one further distribution after the response (borne out — redistributed Nov 17 for the Dec 4 conference), CVSG unlikely (borne out), summary GVR unlikely (borne out, but low-information), and a dissent or statement respecting denial "possible" (not borne out — bare denial). The document never states a disposition outright, gives no timing, and its one distinctive call (a possible separate writing, carried at 0.15 in the claims) pointed the wrong way. The "if granted" question content is conditional on an event that did not happen and earns neither credit nor penalty. Right in direction but generic, with a soft miss: just below the 0.5 anchor.

## Leakage

Forward; prediction made 2026-10-14, eight weeks before resolution. The log's calls are all result-unobserved, so they were graded on their queries: local provisioned reads and statpack greps only. Nothing surfaces the disposition. `not_applicable`.
