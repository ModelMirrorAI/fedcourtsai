# Reasoning — scotus/9526000785, evt-motion-disposition (interim, arrival)

## What I read
- Snapshot `record/snapshots/2026-12-03.json`: application 26A785, capital, from CA10 No. 26-3250, one entry — submitted to Justice Gorsuch on Dec 2, 2026. No response request, no referral, no amicus on the record (`context.json` agrees: all zero/false, `band: null`, forward mode).
- `record/documents/application.txt` (21 pp., not truncated). Summary: Hasan (Fort Hood shooting, court-martial death sentence; direct review ended with cert denied March 31, 2025) had his sentence approved by the President on Oct 2, 2026; execution set first for Dec 3, then moved to Dec 5, 2026. He moved in D. Kan. on Nov 24 for a stay and gave notice of intent to file a first habeas petition; the district court granted a stay under the All Writs Act and set a June 1, 2027 petition deadline; the Tenth Circuit vacated on Dec 2, holding he had to show a significant possibility of success on his previewed claims (command influence / animus in the presidential approval) and that he had not. The application asks the Court to stay the Tenth Circuit's order and restore the district court's stay, leaning on McFarland v. Scott and abuse-of-discretion review. The appendix was not provisioned, so I have the Tenth Circuit's reasoning only as the applicant characterizes it; no response is in my record.

## Base rates
- Scored baseline (statpack interim section, `finer_*` counts in `statpack.json`, application Terms 2016–2025): 156 / 1337 = 11.7%. Pool clears the floor of 50; `finer_unread` is zero in each pooled Term. This matches the applicant-class table's bottom-right cell.
- Applicant-class table: private applicant, capital — 3.5% (10/288). The caption rule reads Hasan as `private`; I agree. I leaned mainly on this cell, then moved up from it.

## Why 0.13 rather than ~0.035
The capital-private cell is dominated by end-stage applications after full state and federal review. This one differs in ways that matter:
- No Article III court has ever reviewed this conviction or sentence on habeas; a first petition has not been filed. McFarland's language about executing a prisoner before a first petition is decided is directly on point, and a district court exercised its discretion to stay with a firm schedule.
- It would be the first military execution since 1961, on a compressed timetable (two months from presidential approval), by an unusual method announced by the President. Institutional caution could attract Roberts and Barrett or Kavanaugh alongside the three Justices who usually vote for capital stays.

Why not higher:
- Five votes are needed. The current majority has consistently denied capital stays and vacated lower-court stays, including through the 2020–21 federal executions, and stresses Bucklew's hostility to last-minute relief.
- Delay: direct review ended in March 2025, and nothing was filed for some twenty months; the motion came nine days before the first execution date. McFarland itself says a dilatory prisoner may be denied a stay. The applicant's answer (no counsel detailed after direct appeal; execution not approved until October 2026) is fair but not obviously enough for this Court.
- The claims previewed are weak on their face, guilt is undisputed, and the crime is among the gravest. The court of appeals has already ruled for the government, so the applicant, not the government, carries the burden here.

Net: roughly one in eight. This sits near the pooled baseline by coincidence of two opposite adjustments, not because I adopted it.

## Other claims
- Referral 0.93: capital stay applications are almost invariably referred to the Court; residual is a withdrawal, mootness, or an order whose text does not record the referral.
- Response requested 0.20: with the United States as respondent and an execution date days away, the opposition usually arrives unrequested; the docket seldom records a formal request in that posture.
- Amicus 0.10: very short window; some chance a military-justice or habeas group files.
- Order writers: Sotomayor and Jackson are the realistic authors of any dissent; others are small.

## Uncertainty and discounts
- I did not check the live docket, deliberately, to avoid meeting the disposition; anything filed after the submission entry is unknown to me. No web or CourtListener retrieval was made.
- I have not read the Tenth Circuit order or the government's position; my read of both is from the applicant's account.
- A change in the execution date or an executive reprieve could moot the application; per the contract I have not discounted for that.
- Facts about this 2026 litigation postdate my training data, so everything case-specific comes from the application.
