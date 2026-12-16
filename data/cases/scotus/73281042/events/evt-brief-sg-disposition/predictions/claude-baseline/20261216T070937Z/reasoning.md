# Reasoning — Saadeh v. New Jersey State Bar Association, No. 25-1002 (sg-brief moment)

**P(any grant) = 0.84; label `summary-reversal`.**

## What the record shows
- Snapshot `2026-11-25.json`: paid petition from the N.J. Appellate Division (unpublished, interlocutory-appeal decision of Dec. 20, 2024). Respondent waived; the Court requested a response (Mar. 23, 2026); four cert-stage amicus briefs for petitioner (SFFA et al., America First Legal, West Virginia and 17 other States, Manhattan Institute); two distributions (4/2/2026 and 6/18/2026 conferences); CVSG on June 22, 2026; the Solicitor General's brief filed Nov. 24, 2026.
- `sg-invited-brief.txt` (read in full at its opening, and its sections B–C and conclusion): **the Solicitor General recommends summary reversal.** The brief calls the decision below "egregiously wrong", says plenary review is possible but unnecessary (settled law, undisputed facts, an unpublished outlier decision), and argues there is no Article III impediment: petitioner's standing suffices on a reasonable-factfinder standard, Carney v. Adams is distinguishable, and the Bar's policy change does not moot the damages or injunctive claims. Its formal conclusion asks the Court to grant, vacate and remand.
- QP: whether the First Amendment (expressive association, Boy Scouts v. Dale) overrides antidiscrimination law where the discrimination furthers the defendant's "diversity" message. The BIO leans on vehicle points (standing, the policy change, the unpublished and interlocutory posture) which I took mainly from the SG brief's account of them and the party letter of June 8, 2026 (the Rule 32.3 lodging request on petitioner's readiness to apply).

## Base rates and adjustment
- `context.json` band `high`, `cert_anchor.rate` 0.346; `cert_amicus_line` (arm `some`) 0.351.
- Statpack CVSG cut (paid scored segment, pools all Terms): cvsg n=186, 167 resolved — granted 29.3%, gvr 6.0% (grant family ≈35%), denied 62.3%.
- No committed table splits CVSG petitions by the SG's recommendation. My large upward move rests on judgement: the Court follows an SG recommendation to grant (in any form) in a large majority of invited-brief cases; here the recommendation is in the strongest form, from an SG whose views this Court's majority has tended to credit, on a question (race-based set-asides defended as expression) where six Justices are very likely to think the decision below wrong after SFFA and Rumsfeld v. FAIR. The petition already drew a call for response, a CVSG and a state-amicus coalition, so several Justices are evidently interested.
- Reasons I stop at 0.84: (1) standing and voluntary-cessation questions are real vehicle doubts in a state-court case, and the Court CVSG'd in June rather than acting, which suggests hesitation; (2) the decision is unpublished and non-precedential, so a denial (perhaps with a statement) is a cheap exit; (3) the judgment is interlocutory in form (though it directs dismissal with prejudice).

## Route
Conditional on a grant I put 0.55 on a cert-order disposition (summary reversal/vacatur) versus plenary review. For summary: the SG and petitioner (per a web-search snippet of petitioner's Dec. 8 supplemental brief, which agrees with the SG) both ask for it, the opinion below is unpublished, and the legal error is framed as a misapplication of settled precedent. For plenary: the question is significant and contested nationally, summary reversal over likely dissent on a race-discrimination/First Amendment issue is a heavier lift, and the standing question may call for briefing. This is close; the `summary-reversal` label is a slim plurality call, and a reader should discount the label more than the grant probability.

## Other claims
- `relist-increment` 0.98: the petition must be redistributed after the invited brief; it shows two distributions now.
- `cvsg-increment` 0.01: vacuous, CVSG already issued.
- `dissent-from-denial` 0.6: a denial against the SG's summary-reversal recommendation and 18 States would probably draw a writing from Thomas or Alito.
- `order-writers`: mixes the denial scenario (Thomas/Alito) and the summary-reversal scenario (Sotomayor/Jackson dissent most likely; possible concurrence).

## Retrieval and caveats
Forward cell. One web search (docket filings only; it surfaced petitioner's Dec. 8, 2026 supplemental brief, which post-dates the baseline but is ordinary forward material). The corpus query returned no rows to my terminal beyond its transfer line, so I relied on the statpack. I did not read the full BIO or petition closely; my account of the opposition comes largely from the SG's and reply's characterisation. I did not open the `summaries/` files in the case directory and saw no one else's forecast.
