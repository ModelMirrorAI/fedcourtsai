# Reasoning: scotus/9526000895, evt-motion-disposition (interim, arrival)

**Number: P(relief granted in whole or part | not disposed of as moot) = 0.01.**

## What I read
- Snapshot `2026-12-11.json`: one entry, "Application (26A895) for a stay, submitted to Justice Thomas" (Dec 10, 2026). Pro se applicant, not capital, from the Court of Appeals of Georgia, linked with No. 26-6312. No response requested, no referral, no amicus.
- `record/documents/application.txt` (63 pages, `ocr_derived: true`, not truncated). I rely on it for the argument only, not for any figure.
- No response or reply was provisioned; none is expected at arrival.

## Base rate
- Statpack interim section, pool for an OT2026 application = the ten prior application-Terms (2016-2025), finer counts: 156 granted of 1337 resolved, **11.7%**. This clears the floor of 50. It is the scored baseline.
- Applicant-class table: `private` / `unmarked` cell is 63 of 906, **7.0%**. That cell is the one I read; it moved me from 11.7% to 7% before case specifics.
- That cell still pools counselled, high-stakes private applications (election, religious-liberty, commercial stays) with pro se ones. Pro se civil stay applications from state courts are almost never granted; I know of no committed cut for them, so the further drop to about 1% is my judgement, not a published rate.

## Case specifics, all pointing down
- The ask is a stay of a county magistrate court's writ of possession in an ordinary nonpayment eviction (judgment about $6,357).
- The judgment under review is a procedural dismissal: the Georgia Court of Appeals held a discretionary application was required, and the Superior Court had earlier dismissed for a missed seven-day deadline. Both are independent state grounds.
- The application itself concedes that the federal due-process claim was not expressly raised as a Fourteenth Amendment claim below, that the state grounds are "substantial obstacles to federal review", and that the account dispute supplies no federal question. It does not argue a split or any question of wider importance.
- The related petition is in forma pauperis (26-6312). A stay pending certiorari needs a reasonable probability of a grant; that probability here is close to nil.
- Irreparable harm (loss of a home) is real but does not carry an application with no cert prospect.
- The Clerk already returned an earlier version under Rule 23.3.

## Uncertainties
- The stamped receipt date on the staged PDF (December 17) is later than the docket's December 10 entry and later than the stated December 11 eviction date, so the eviction may already have happened. The probability is conditional on a non-moot disposition, so I did not discount for that; in practice the Court denies such applications rather than dismissing them as moot.
- Referral increment (0.06) prices a Rule 22.4 renewal to another Justice followed by referral. Persistent pro se filers do this, and this applicant has refiled once already, but most stop after the Circuit Justice's denial, especially once the eviction has occurred.
- Response-requested (0.015) and amicus (0.005) are near floor.
- `order-writers` is near zero for every Justice; slightly higher for Sotomayor and Jackson, who are the likeliest to note anything on an eviction-related denial, and for Thomas only as Circuit Justice.

## Retrieval
Two corpus queries (one empty docket-number lookup for the linked petition, one sample of 2020s denied rows, which returned recent pro se substantive applications all denied). No CourtListener or web lookups: nothing in the forecast turns on a precedent's text. I did not look up the live docket.

A reader should discount nothing for degraded inputs; the record is complete for this moment. The residual 1% is tail risk, not a reason I can name.
