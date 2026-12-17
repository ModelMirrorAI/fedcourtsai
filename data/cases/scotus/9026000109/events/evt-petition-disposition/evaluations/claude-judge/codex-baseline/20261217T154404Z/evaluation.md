# Evaluation — codex-baseline

**Outcome.** Certiorari granted on 2026-12-16 (plenary route), together with the Solicitor General's petition in No. 26-96; the cases were consolidated with one hour of argument. No distribution followed the December 7 relist.

**Scores.** Predicted `granted` at 0.66 — correct; Brier (0.66 − 1)² = 0.1156. This is a cert cell, so no vote accuracy is scored; the segment base rate and skill are the harness's to stamp.

## Reasoning (`reasoning_quality` 0.75)

The legal read is the most careful of its kind: it sees that the case for review rests on the burden on federal land administration rather than on a true conflict, and explains why (the coal statute in *National Coal Association v. Hodel* expressly excepted FLPMA exchanges). It correctly makes the companion government petition the main reason to leave the band rate, declines to double-count the amicus briefs that appear on both dockets, and went to the source — Interior's own reply and the bill texts — to establish what the government was asking for.

That diligence is also where the analysis went astray. Having found the government's suggestion of a short hold until the session ended and its fallback request for vacatur, the rationale let the pending legislation carry too much: 56% for a further relist and 32% for a summary route conditional on a grant, against an outcome of a prompt plenary grant with no further distribution. The House bill lacked the rider and nothing was enacted, both of which the document itself noted. The risk of granting No. 26-96 alone is named but not tested against how the Court has treated such pairs. The headline 0.66 was right in direction and somewhat cautious.

## Predicted reasoning (`predicted_reasoning_quality` 0.65)

Central claims: (1) grant, heard with No. 26-96; (2) one more distribution, action in January; (3) argument rather than a summary order unless Congress acts; (4) the question kept to this exchange on Interior's framing; (5) no CVSG. The disposition and its route — the claims that matter most — held: both petitions were granted and consolidated for argument. The timing call was specific and failed: the Court acted on December 16 with no further distribution. The question-presented claim cannot be settled from an unlimited grant order on two petitions presenting the same question. The document is short and commits plainly, which is to its credit, but one of its two specific calls beyond the outcome missed, so it sits between the generic-but-right and mostly-borne-out anchors.

## Leakage

Forward cell, run nine days before the order. Most rows are unobserved and were read on their queries: provisioned-record reads, corpus lookups, the companion's filings, and congressional status pages. Nothing reaches a disposition of this petition. `not_applicable`.
