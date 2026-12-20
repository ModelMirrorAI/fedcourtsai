# Evaluation: codex-baseline, scotus/9026000386, evt-petition-disposition

Cert-stage cell. Outcome: **denied** on 2026-12-07 after a single distribution, with no CVSG and no noted dissent.

## Scores

- Predicted `denied` at P(grant) = 0.003; outcome `denied`. `correct` = 1, `brier_score` = 0.000009.
- No `vote_accuracy` (cert stage) and no `semantic_grades` (none declared at cert). The base rate, skill score and claim scores are the harness's and are left unset.

## Reasoning (`reasoning_quality` = 0.88)

The strongest reading of the decision below among the candidates. It ties each question presented to what the Sixth Circuit actually did with it: due-process arguments treated as forfeited, the sex-discrimination theory never pleaded, section 421.27(i)(5) held inapplicable to a public-school bus driver, and the Public Law 91-373 citation found not to cure the pleading defects. It says plainly that the mismatch between the questions and the judgment, not self-representation, drives the discount. Its handling of the base rates is careful: it keeps the frozen reached-band anchor separate from terminal-population cuts and declines to multiply marginal rates. It is also candid about record limits (the waiver covers only the Michigan respondents; the amicus count is unverified). It is longer and more caveated than the question needed, and the final number is asserted rather than built up, but the analysis is sound and the outcome matched it.

## Predicted reasoning (`predicted_reasoning_quality` = 0.72)

Central claims: denial after the Dec. 4 conference, no further distribution, no CVSG, no separate writing. All held. The document is slightly more hedged than the others ("most likely" on both the timing and the absence of a writing), and much of its length goes to conditional content on a grant that did not happen, which earns nothing either way. Borne out, but with nothing a competent reader could have called otherwise, so just under 0.75.

## Leakage

Forward cell (log mode forward, context.cutoff null, snapshot 2026-11-08; prediction created 2026-11-08, event resolved 2026-12-07). No call queries this petition's disposition; no retrieved_doc_date on or after the resolution date; reasoning treats the conference as still ahead. 23 of 26 calls captured (coverage 0.885). The three unobserved calls are a web search and two page opens for general Rule 10 / Supreme Court rules guidance; graded on their queries, none targets this petition, and the prose discloses them as returning nothing usable. Two captured calls carry retrieved_doc_date 2026-11-05, before the resolution. Graded `not_applicable`; `leakage_suspected` false.

## Big case

My own read is 0.02: an individual benefits dispute with no doctrinal reach, denied without comment.
