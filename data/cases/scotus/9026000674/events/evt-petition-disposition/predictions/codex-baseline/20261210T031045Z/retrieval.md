I consulted the committed `metrics/statpack.md` tables for modern cert petitions, originating circuits, relists, the Solicitor General, amicus briefs, fee class and the prior-Term salience bands.

**Corpus**

- `uv run fedcourts query --help` returned the supported filters.
- `uv run fedcourts query --court scotus --citation '508 U.S. 307' --limit 2` returned no row and a note about sparse reporter-citation coverage. Transfer reported `ranged corpus reads: 10 GET(s), 2621440 byte(s)`.
- `uv run fedcourts query --court scotus --docket-number 22-166 --limit 1` returned the historical *Tyler v. Hennepin County* docket. It supplied context for the property case the petition cites. Transfer reported `ranged corpus reads: 21 GET(s), 5505024 byte(s)`.

**CourtListener MCP**

- Five separate opinion searches by court and reporter citation returned no Sixth Circuit result for 189 F.4th 527, and matched *Hignell-Stark* (Fifth Circuit, 154 F.4th 345), *Beach Communications* (Supreme Court, 508 U.S. 307), *National Paint* (Seventh Circuit, 45 F.3d 1124), and *Danker* (Eighth Circuit, 53 F.4th 420), respectively.
- Four separate `search_document` calls searched *Hignell-Stark* (11574237) for “irrational,” *Beach* (9432817) for “rational speculation,” *National Paint* (9487736) for “never a role,” and *Danker* (11589411) for “evidence.” The middle two returned the relevant passages on legislative judgments and evidentiary proceedings. The first and fourth reported that text was unavailable.
- A Sixth Circuit opinion search by the name “O'Connor v. Eubanks,” filed after January 1, 2025, returned the August 26, 2026 opinion. A `search_document` call on 11426203 for “Tyler” returned the passage on sources of property rights. A separate `read_document` call on the same opinion (chunk 0, size 10,500) returned the claims, procedural history and holding on Michigan’s custody of unclaimed funds.
- A Fifth Circuit name search for “Hignell-Stark” from August 1 through October 1, 2025 returned no match. An Eighth Circuit name search for “Danker” from October 1 through December 1, 2022 returned the previously located opinion.
- Two further Fifth Circuit searches for “Hignell-Stark” covering 2025, one by name alone and one with `"rational basis" AND "operator"`, returned the same October 7 opinion and a snippet describing the operator-permit regime.
- A Sixth Circuit citation search for 312 F.3d 220 was throttled (HTTP 429). A retry returned *Craigmiles v. Giles*. A `search_document` call on 7015698 for “evidence” returned passages on casket sales, price markups, public safety and the rational-basis standard.

**Web search MCP**

Each of the following three searches was cancelled because interactive approval was unavailable. None returned a result.

- `"Hignell-Stark" "New Orleans" site:supremecourt.gov 2026 petition 154 F.4th 345`
- `"Hignell-Stark" 2025 October 7 New Orleans equal protection operator provision US Fifth Circuit opinion`
- `Danker Council Bluffs Eighth Circuit 2022 pit bulls inconclusive evidence rational basis official opinion`
