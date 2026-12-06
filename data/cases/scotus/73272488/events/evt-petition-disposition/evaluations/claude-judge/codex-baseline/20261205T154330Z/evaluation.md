# Evaluation — codex-baseline

**Cell:** scotus/73272488, `evt-petition-disposition` (stage `cert`). Outcome: certiorari **granted** on 2026-12-04, plenary route, three distributions, no CVSG.

## Scores

- `correct` = 0: predicted `denied`; actual `granted`.
- `brier_score` = (0.24 − 1)² = 0.5776.
- Base rate, skill and claim scores are the harness's; left unset. No `vote_accuracy` (cert stage) and no semantic block (not a merits cell).

## Reasoning (`reasoning_quality` 0.62)

The analysis is careful and the factors it identified are the ones that mattered: an acknowledged conflict that the decision below itself recognised, a response called for after the government's waiver, two cert-stage amici, and a clean record of the general Rule 29 motion. It correctly declined to read the three extensions as relists. Its anchor is sound: the pooled prior-Term `baseline` risk-set figure (593 / 11,580) reproduces from the statpack build in force when it ran (`statpack-at` build 886549a3ac32, not the committed pack), and it moved almost five-fold above the stamped-type anchor for case-specific evidence.

What held it down was a vehicle objection it constructed from the appended opinion — that the evidence was strong enough for the standard of review not to matter — while candidly noting it had not seen the opposition. That concern was reasonable ex ante but weighed too heavily against a called-for response on an express split, and the Court granted. The reasoning is honest about its limits and states which probabilities are conditional. Sound method, wrong side of the line, under-weighted its strongest signals.

## Predicted reasoning (`predicted_reasoning_quality` 0.25)

Central claims: denial without a writing (failed); one further distribution then denial (the distribution came, but there were two and the path ended in a grant — failed as a path); no CVSG (borne out, though nearly entailed by the United States being the respondent); and, conditionally, a grant on the question as written with plenary review (borne out). The document was specific, which is to its credit, but its confident lead call and its modal path both failed. The conditional-on-grant content that did hold is fairly generic for a clean split. The conditional-on-denial writing forecast earns nothing either way.

## Leakage

Forward cell; nothing in the log or prose shows this petition's disposition surfacing. Two web-search rows are unobserved and are graded on their queries, which are generic (Rule 10; the Court's rules PDF) and do not name the case. A `find` that excludes `data/qp-topics/` is not a read. `not_applicable`.
