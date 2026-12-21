# Retrieval

## Corpus and local references

- `uv run fedcourts paths --court scotus --docket 73500251 --event evt-brief-judgment --role predictor` resolved the event and corpus paths.
- `uv run fedcourts query --help` supplied the structured filter syntax.
- `uv run fedcourts query --court scotus --merits-judgment any --case-name Howell --limit 3` returned no judged match. The earliest judged decision in scope was November 6, 2017, after *Howell*.
  `ranged corpus reads: 120 GET(s), 31457280 byte(s)`
- `uv run fedcourts query --court scotus --merits-judgment any --case-name Rudisill --limit 1` returned *Rudisill v. McDonough*, No. 22-888, reversed April 16, 2024, without an opinion body.
  `ranged corpus reads: 117 GET(s), 30670848 byte(s)`
- Read the merits and Justice vote sections of `metrics/statpack.md`, pooled prior Terms from `metrics/statpack.json` including authorship, and checked `metrics/README.md` for coverage and `october_term_year` in `src/fedcourtsai/supremecourt.py` for the October boundary.

## CourtListener MCP

Each search below used opinions, the court indicated, a case name and calendar-year filing bounds unless more specific dates are given. Each numbered opinion read used `read_document`. I reviewed the pertinent passages. No web searches.

| Call | Result |
| --- | --- |
| search, scotus, Howell v. Howell, 2017, limit 2 | The first two results concerned other parties. |
| search, scotus, Mansell v. Mansell, 1989, limit 2 | Found the May 30 opinion. |
| search, scotus, American Airlines v. Wolens, 1995, limit 2 | Found the January 18 opinion. |
| search, scotus, Howell, 2017, query retirement | Two Howell entries, including the combined opinion. |
| read_document 4168364 | *Howell* on reimbursement, with Thomas’s separate opinion. |
| read_document 112267 | *Mansell* on the settlement, statutory limits and state finality rules. |
| read_document 117890 | *Wolens* on privately undertaken obligations under airline deregulation. |
| search, nd, Marschner, March 3–5, 2026 | The March 4 decision below, 2026 ND 66. |
| read_document 11270617 | Full North Dakota opinion and concurrence, filling the gap in Appendix A. |
| search, scotus, McCarty, 1981, query retired | June 26 decision. |
| search, scotus, Ridgway, 1981, query insurance | Three entries including the November 10 decision. |
| search, va, Yourko, 2023, query indemnification | March 30 Virginia decision. |
| search, ariz, Howell, 2015, query indemnify | December 2 Arizona decision. |
| read_document 110552 | *McCarty* on personal entitlement and attachment for property settlements. |
| read_document 110578 | *Ridgway* on insurance proceeds and a possible separate estate claim. |
| read_document 11744175 | *Yourko* enforcing a negotiated payment guarantee. |
| read_document 3159362 | Arizona treated the later *Howell* order as modifying the decree. |
| search, scotus, Hillman, 2013, query Maretta | Three results including the June 3 decision. |
| search, scotus, Rudisill, 2024, query McDonough | Two records of the April 16 decision. |
| read_document 873660 | *Hillman* majority and separate views on federal benefits preemption. |
| read_document 11066688 | Jackson’s *Rudisill* opinion concerns separate GI Bill entitlements, of little relevance here. |
| search, scotus, Hunter, 2026, query waiver | HTTP 429, throttled. |
| search, scotus, Hunter, 2026, query waiver, retry | Two versions of the June 18 decision. |
| read_document 11345144 | Revised *Hunter* opinion, including Gorsuch’s discussion of prospective waivers. |
