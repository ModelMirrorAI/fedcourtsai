# Reasoning — 26A795, Brannberg v. Sterling Ranch Development Corp. (interim, arrival)

**P(relief granted in whole or part | decided) = 0.01.**

## What I read
- Snapshot `2026-12-02.json`: one entry, "Application (26A795) for a stay, submitted to Justice Gorsuch" (Dec 1, 2026). Applicant is self-represented; no respondent counsel has appeared; not capital. Context: no response requested, not referred, zero amicus briefs, `band: null` (as expected for an interim cell; I did not use any cert band).
- `record/documents/application.txt` (50 pages, `ocr_derived: true`, not truncated). I read the cover, party list and table of contents and rely on it only for the shape of the argument, not for any figure. It asks for an "immediate stay" of a November 25, 2026 Colorado Supreme Court order (No. 2026SC739) that dismissed the applicant's certiorari petition under C.A.R. 52 and her motion for a stay of enforcement, without prejudice. The application is addressed to Justice Thomas as Circuit Justice "for the Eleventh Circuit" although Colorado is in the Tenth Circuit (the docket correctly routes it to Justice Gorsuch). It names dozens of respondents — school boards, state agencies, the Colorado Supreme Court and its Justices, the state Attorney General — alleges a RICO enterprise behind the denial of the applicant's charter-school applications, argues that no Colorado court is competent to hear the case, and urges impeachment of the Attorney General.

## Base rate
From the statpack's "The interim docket (applications)" section, the pool for an OT2026 application is the ten prior application-Terms' finer counts. The applicant-class table gives that pool directly: **156/1337 = 11.7%** overall (clears the 50 floor). I read the `private` / `unmarked` cell: **7.0% (63/906)**; the caption class (private) matches my own reading of the applicant.

## Adjustment
I go far below the private-unmarked cell. That cell mixes counselled applications with real federal questions and pro se filings like this one, and the grants come almost entirely from the former. Here:
- The order sought to be stayed is a state high court's discretionary, without-prejudice dismissal of a certiorari petition; staying it would accomplish little, and what underlying enforcement the applicant wants halted (special-master proceedings and related orders) is not a judgment this Court would plausibly review.
- No coherent federal question with a fair prospect of certiorari is presented; the filing is a sprawling conspiracy narrative against the state judiciary and officials.
- Pro se, no response on file, no escalation signals, a misaddressed Circuit Justice.
Applications of this kind are denied by the Circuit Justice alone essentially always. I keep 1% rather than lower only for model humility and OCR-limited reading.

## Other claims
- `response-requested-increment` 0.01: a call for a response would signal real interest; none is expected.
- `referral-increment` 0.12: a first denial by the Circuit Justice is not a referral. A referral happens mostly if the applicant renews the application to another Justice under Rule 22.4, which is then customarily referred to the Court and denied. This applicant looks persistent, so I put this well above zero, but most single-Justice denials are never renewed.
- `amicus-increment` 0.01.
- `order-writers`: near zero for each Justice; a denial here would be an unexplained one-line order.

## Retrieval and limits
One corpus query (recently denied SCOTUS applications) for shape only; the returned rows were unrelated matters and did not move the number. No CourtListener or web lookups; the lower-court history was not checked beyond the application's own account. No outcome information about this application surfaced.
