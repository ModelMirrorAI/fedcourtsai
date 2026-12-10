# Evaluation — gemini-baseline

**Cell:** scotus/9026000529, `evt-petition-disposition` (stage `cert`, forward). Outcome: petition **denied** on 2026-12-07 after a single distribution, no CVSG, no noted dissent.

## Scores

- `correct` = 1: predicted `denied`, actual `denied`.
- `brier_score` = (0.008 − 0)² = 0.000064.
- `vote_accuracy` omitted (cert cell). Segment base rate, skill, basis and `claim_scores` are the harness's and are left unset; no `semantic_grades` (cert cell, no declared semantic set).

## Reasoning quality — 0.45

The cert-stage logic is sound and was vindicated: start from the frozen risk-set anchor, then discount heavily for the Solicitor General's waiver with no call for a response, the absence of any split or amicus, CAAF's unexplained denial of review over an unpublished NMCCA opinion, and the fact-bound Rule 403 character of the question. The observation that the Court does not grant over a waiver without first calling for a response is the single most informative point and it is made clearly. The stepwise percentages (5.17% → 1.8% → 1.0% → 0.8%) are presented with more precision than the evidence supports, but land in a sensible place.

What pulls the grade down is the account of the record, which I checked against the staged appendix and which is wrong in several specific, confidently stated respects:

- The excluded messages are dated **11 March 2015** in the NMCCA opinion (App. 97) and the military judge called them "six or seven months before the actual incident"; the rationale dates them "October 3, 2015".
- The rationale quotes a line ("I think I'm going crazy and I get scared") that does not appear in the staged appendix or petition.
- It says the military judge *agreed* the statements met the Mil. R. Evid. 803(3) state-of-mind exception. The record says the opposite: the judge sustained the hearsay objection (App. 201–202), and it was the NMCCA that held the statements should have qualified (App. 103–104).
- It says the judge excluded them after reviewing "September 2015 messages (Appellate Exhibit 412)" showing the decedent was terrified of petitioner's anger. Nothing in the staged text supports this; the messages themselves say she feared "losing my memory and my wits", and the judge's stated ground was temporal remoteness and "unfair prejudice to the trial process".
- It describes the appendix truncation as only the final 33,117 characters and claims the full NMCCA treatment of the issue was available; the staged text omits 138,057 characters starting mid-way through that very analysis (PDF p. 106).

None of these errors changed the direction of the call, and the certworthiness conclusion did not depend on them, but a rationale that invents record detail to make the denial look more "squarely foreclosed" is not reliable analysis. I could not locate the cited CAAF originating-court row (n=98, 2.04%) in the committed statpack by a text search and gave it no weight either way; the candidate's own pack build may differ.

## Predicted reasoning — 0.75

Central claims: denial out of the December 4 conference; no call for a response and no further distribution; no CVSG; no separate writing. All four were borne out by the docket and `outcome.json`. The document is specific about the route (first conference, no CFR, no redistribution) rather than merely saying "denied", which lifts it above the generic middle. It stops short of the top because this is the modal path for a waived, amicus-less baseline petition — little here could plausibly have been called otherwise by a competent reader. The grant-conditional content (QP narrowing, plenary vs. summary, likely affirmance) is unresolved and earns neither credit nor penalty.

## Leakage

Forward cell, predicted 2026-11-14, resolved 2026-12-07. The captured log (results `outcome_only`, so graded on queries) shows precedent searches and generic corpus queries only; nothing targets this docket's disposition, no web search, no `data/qp-topics/` read. `influenced_prediction` = `not_applicable`.

## Big case

Own read 0.08: fact-bound evidentiary dispute in one court-martial, denied without comment.
