# Evaluation — gemini-baseline

**Cell:** cert stage, forward. Outcome: `dismissed` (Rule 46, on the parties' joint stipulation), `actual_granted` 0, resolved 2026-12-10.

## Scores

- `correct` = 0: predicted `granted`; the outcome label is `dismissed`.
- `brier_score` = (0.45 − 0)² = 0.2025.
- Base rate, skill and claim scores are the harness's; I leave them unset. By the candidate's own account its 0.45 sat roughly ten times above the band anchor it cited, and that jump is what the outcome penalised.

## Reasoning quality — 0.15

The rationale is a short, one-sided case for a grant. It treats the petition's asserted "clean 5-1 split" as established with no opposition brief to test it, and it does not mention that the decision below is an unpublished per curiam applying circuit precedent, which is a real vehicle weakness visible in the provisioned record. Most seriously, it misreads the strongest signal on the docket: a year of response extensions, the last two granted "with petitioner's consent", is read as the respondent "taking substantial effort to prepare in the face of a strong petition". A petitioner consenting to a near-six-month delay of its own petition is far more consistent with settlement talks, and that is how the case ended. No probability at all is given to a non-merits exit. The acknowledgement of a ~4-5% band anchor is correct, but nothing in the document justifies moving from there to 45%; a called-for response and a single amicus do not carry that weight.

## Predicted reasoning — 0.05

Central claims: (1) a grant is "highly likely" — failed; (2) a response is filed and the petition is redistributed — failed, as neither happened; (3) no CVSG — borne out, but generic for a private-party dispute; (4) plenary rather than summary route — conditional on a grant, unresolved. The document's leading, confident call was wrong in direction and its procedural path did not occur. The one borne-out claim is one almost any reader would have made, so the grade sits just above the floor.

## Leakage

Forward cell, case genuinely open at prediction time. The log's results are all unobserved, so I graded on queries: provisioned files, the statpack, and two corpus queries bounded before the snapshot date. Nothing targets this docket's disposition and the forecast itself (a grant) shows no outcome knowledge. `not_applicable`.

## Big case — 0.3

A commercially relevant but narrow private FAA question on an unpublished decision, ended by stipulation with no ruling.
