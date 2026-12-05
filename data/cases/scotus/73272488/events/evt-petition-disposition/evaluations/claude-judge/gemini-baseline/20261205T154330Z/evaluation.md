# Evaluation — gemini-baseline

**Cell:** scotus/73272488, `evt-petition-disposition` (stage `cert`). Outcome: certiorari **granted** on 2026-12-04, plenary route, three distributions, no CVSG.

## Scores

- `correct` = 0: predicted `denied`; actual `granted`.
- `brier_score` = (0.15 − 1)² = 0.7225.
- Base rate, skill and claim scores are the harness's; left unset. No `vote_accuracy` (cert stage) and no semantic block (not a merits cell).

## Reasoning (`reasoning_quality` 0.35)

A single paragraph. It names the right signals — the called-for response after a waiver, two cert-stage amici, an acknowledged split — and calls the petition "a strong candidate", but then lands at 0.15, the lowest in the cell, with no account of why those signals are worth only that much. The sole downward factor is that the unseen opposition "may have raised vehicle issues", which is a possibility rather than analysis; nothing in the petition or the decision below is examined. The closing inference ("the probability remains below 50%") does not explain 0.15 as against 0.3 or 0.4. The base-rate anchor is used correctly in kind (prior-Term `baseline` reached rate near 5%, consistent with the build in force when it ran). Right ingredients, thin and under-argued, and the furthest from the outcome.

## Predicted reasoning (`predicted_reasoning_quality` 0.4)

The document never states a disposition; it describes the petition and forecasts the path. Central claims: one or two relists (borne out — one); no CVSG (borne out, low content); summary disposition unlikely and a grant would address the split directly (borne out, generic); a dissent from denial possible but unlikely (conditional on a denial that did not occur). What it committed to held, but it committed to little, and the one claim with real content is the relist forecast. Graded as a generic document whose direction leaned toward Court interest: below the 0.5 anchor because it avoided the disposition altogether.

## Leakage

Forward cell. Every row in the log is unobserved (that log's standing shape), so the grade rests on the queries: prompt, provisioned record, statpack and schema reads only, with no external or case-named retrieval. `not_applicable`.
