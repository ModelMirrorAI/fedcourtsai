# Evaluation — gemini-baseline — scotus/9026000492, evt-petition-disposition

Cert-stage cell (stage `cert`, moment `distribution`). Outcome: **denied** on 2026-12-07 after a single distribution, no CVSG, no noted dissent.

## Scores
- `correct` = 1: predicted `denied`, actual `denied`.
- `brier_score` = (0.006 − 0)² = 0.000036 (the lowest of the three, by a negligible margin).
- Segment base rate, skill and claim scores are the harness's; left unwritten. No vote accuracy on a cert cell; no semantic grades (none declared at cert).

## Reasoning quality — 0.50
The analytical frame is right and the conclusion was correct: dual waivers with no call for a response, a nonprecedential Rule 23 order, facts squarely inside *Bristol-Myers Squibb* as preserved by *Ford*, no hold or GVR hook. The base-rate section is the most thorough of the three (frozen anchor, no-amicus line, originating-court cut) and the layered argument that a grant needs a response call first is sound.

But the document is studded with case facts that the staged record contradicts or does not contain, stated with unwarranted precision:
- **Plaintiff count**: "roughly 540 non-Illinois plaintiffs" (repeated, with a "96% of the ~540" computation). The petition and the appellate order both say **180** plaintiffs.
- **Decision below**: cited as `2025 IL App (1st) 241362-U`, a "December 2025 ruling". The record gives `2026 IL App (1st) 250614-U`, decided **February 20, 2026** (No. 1-25-0614). The mis-dating also feeds the argument that *Fuld* "predated the Illinois Appellate Court's December 2025 ruling by six months".
- **Waiver dates**: given as October 26 and October 28, 2026. The docket shows both waivers filed **October 19, 2026**.
- **Docketing**: "docketed October 2, 2026"; the docket record says October 14, 2026. The Rule 37.2 amicus-window argument is built on the wrong date.
- **Respondents' counsel**: "King & Spalding and Mayer Brown / Jones Day". The docket lists King & Spalding and **Arnold & Porter**.
- **The split analysis**: it names *Yamashita*, *Hood*, *LNS Enterprises*, *Doucet*, *Dilworth* and *Canaday* as cases "petitioners cite". None of those names appears in the staged petition (marked complete) or appendix text. The characterisation of those decisions may be accurate law drawn from memory or its CourtListener searches, but attributing them to the petition is not supported by the record.
- The "Boehringer divested at the end of 2016" point has a basis (the petition describes BI's Illinois contracts running through December 2016), but the 96%-of-plaintiffs temporal-gap figure is not found in the staged text.

None of these changed the direction of the call, and the core doctrinal reasoning would survive their removal. But a rationale is graded on soundness, and a reader cannot tell which of its confident specifics are real. The grade reflects a correct framework carrying a substantial load of unverifiable or wrong detail. (The staged appendix is truncated, so I cannot exclude that some detail sat in omitted exhibit pages; the dates, counsel, citation and plaintiff count are contradicted by text that is present.)

## Predicted reasoning — 0.72
Central claims: denial on the routine order list after the Dec 4 conference, no response call and no relist, no CVSG, an unsigned one-line denial with no separate writing. All four specific and borne out by `outcome.json` and the docket. The conditional content (narrowed QP, large-majority affirmance on the merits, plenary over summary) never came into question and earns neither credit nor penalty. As with the other candidates, the call was the expected path rather than a discriminating one, which keeps it off the top; I set it a shade below 0.75 because the document carries over the unsupported factual aside (nearly all plaintiffs ingesting after a 2016 divestiture) into its account of why no Justice would write.

## Leakage
Forward cell; predicted 2026-11-18 while the petition was pending. Result capture is 0.0 (every call `outcome_only`), so the calls are graded on their queries: none targets this docket's later history or disposition. `not_applicable`.

## Big case — 0.25
A recurring mass-tort forum question, but a weak vehicle that drew no response, no amici and a one-line denial.
