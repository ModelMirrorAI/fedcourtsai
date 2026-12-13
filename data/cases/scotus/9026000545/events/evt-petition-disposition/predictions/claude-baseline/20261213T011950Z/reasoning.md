# Reasoning — Lugo v. Birmingham Jefferson County Transit Authority (No. 26-545)

**P(grant) = 0.003.** Predicted disposition: denied.

## What I read
- Snapshot `2026-12-13.json`: paid petition filed Oct 21, 2026 by a self-represented petitioner; no response, no waiver entry, no amicus brief, no call for a response; distributed once (Dec 9) for the Conference of Jan 8, 2027.
- `questions-presented.txt`, and the opening of `decision-below.txt` (CA11 No. 25-11476, unpublished per curiam on the non-argument calendar, Newsom/Grant/Brasher, affirming summary judgment for the employer on discrimination and retaliation claims). I skimmed rather than read the petition and OCR'd appendix in full; nothing in my forecast leans on a figure or citation from the OCR text.
- `context.json`: band `baseline`, `cert_anchor.rate` 0.052, `cert_amicus_line` (arm `none`) 0.027, `distribution_count` 1, no CVSG. `same-question.json` lists no matching petitions.
- Statpack relist cut (paid scored segment): relist-0 petitions resolve 96.9% denied, 1.3% granted, 0.5% GVR (n=10,328 resolved).

## Why far below the anchor
The band anchor (about 5%) pools all paid baseline petitions, most of them counseled. This one sits at the bottom of that population:
- **Pro se petitioner** against a local transit authority; pro se paid petitions are granted almost never.
- **Respondent did not respond and the Court has not called for a response.** The Court essentially never grants plenary review without a response, so with the petition already set for conference the path to a grant would have to run through a call for response and a redistribution first. None has issued.
- **Unpublished, non-argument-calendar, fact-bound decision below.** The questions assert circuit splits (the "similarly situated in all material respects" comparator standard; third-party advocacy as ADA protected activity; summary-judgment review), but the decision applies settled circuit law to this record, and QP2 is plain error correction. The comparator question has been pressed in many petitions since Lewis v. City of Union City without success.
- No amicus support, no related or same-question petition pending that could prompt a hold.

The only non-trivial grant path is a hold-and-GVR if the Court were to take a case on the Title VII comparator standard or McDonnell Douglas at summary judgment; I know of no such pending granted case that this petition would be held for, and the same-question list is empty. I leave about 0.3% for that and for the unknown.

## Other claims
- `relist-increment` 0.02: a further distribution would need a call for response or a hold; both are unlikely.
- `cvsg-increment` 0.002: no federal interest squarely presented and no response.
- `summary-disposition-route` 0.6 (conditional on grant): if anything were granted here it would most likely be a GVR rather than plenary review.
- `dissent-from-denial` 0.003, with correspondingly small per-Justice writing odds.

## Discounts
I did not verify the claimed splits against other circuits' decisions; for a petition in this posture that would not move the number materially. One `fedcourts query` returned generic denied priors of no specific use. MCP and web search were not used.
