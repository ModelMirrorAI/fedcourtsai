# Evaluation — codex-baseline

Cert-stage cell (`stage: cert`, moment `distribution`), forward mode. Outcome: **petition denied** on 2026-12-07, standard basis, no noted dissent, no CVSG, two distributions in total.

## Scores

- `correct` = 1: predicted `denied`, actual `denied`.
- `brier_score` = (0.12 − 0)² = 0.0144.
- Segment base rate, skill and basis are the harness's to stamp; left null. No `vote_accuracy` on a cert cell, and no semantic set is declared.

## Reasoning quality — 0.80

The most thorough legal analysis of the record among the candidates:

- **Anchor is explicit and checks out.** 643/12,877 = 4.99% for the sal-v4 `baseline` risk-set rate over Terms 2017–2025, computed from the JSON rather than rounded percentages. I checked it against the statpack build the candidate was placed against (`statpack-at`, build `886549a3ac32`): the denominators sum to 12,877. It correctly declines to treat terminal relist/CVSG cuts as prospective hazards.
- **Vehicle analysis from the appendix itself.** It read the appellate opinion and found that it preserves a due-weight requirement rather than discarding it, that footnote 2 records a waiver of a developed challenge to admitting the later evidence, and that the petition concedes the LRE-test disagreement likely would not change the outcome. Those are the concrete reasons a petition like this is denied, and it treats the petition's split claims as advocacy rather than verified holdings.
- **Careful about its information boundary.** It notes the advertised conference date had passed and refuses to read anything into that.

What holds it short of the top: having assembled a strong case against the vehicle (waiver, unpublished fact-bound decision, non-dispositive secondary issue), it still more than doubles the anchor to 12% on the response request alone, described as a judgmental adjustment with no stated basis for its size. The analysis argues for a number closer to the anchor than the one it chose, and the outcome agrees. The prose is also long relative to what it commits to.

## Predicted reasoning — 0.90

Central claims taken: denial after the requested response; one further distribution and then denial, most likely in November or December 2026, without multiple substantive relists; no CVSG; a bare denial with no separate writing. All are borne out: redistributed Nov 17 for the Dec 4 conference, denied Dec 7, unexplained order, no invitation. The path-and-timing call is specific and could have gone otherwise. It is slightly less committed than it might be — the timing carries an "extensions could push disposition into early 2027" hedge, and the central claims are stated as probabilities — so it sits a little below the top. The "if granted" framing and route content is conditional on a grant that did not happen and earns neither credit nor penalty.

## Leakage

Forward; prediction made 2026-10-14. Captured calls are local provisioned reads and the statpack. Three web-search rows are result-unobserved and were graded on their queries: a Rule 10 search and two opens of the Court's rules PDF — general, not case-specific, and the candidate discloses them as having returned nothing usable. Nothing surfaces the disposition. `not_applicable`.
