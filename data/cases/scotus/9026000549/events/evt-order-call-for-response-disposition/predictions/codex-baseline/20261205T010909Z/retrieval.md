Consulted the committed `metrics/statpack.md` cert tables and the prior-Term baseline pools in `metrics/statpack.json` (sal-v9 and sal-v10). Both versions give 656 grant-family outcomes in 12,668 reached private-petitioner baseline cases.

**Corpus**

- `uv run fedcourts query --help` listed the structured filters.
- `uv run fedcourts query --court scotus --citation '605 U.S. 395' --limit 1` returned no row for *Martin*. The service reported sparse reporter-citation coverage. It reported `ranged corpus reads: 10 GET(s), 2621440 byte(s)`.
- `uv run fedcourts query --court scotus --docket-number 24-362 --limit 1` returned *Martin v. United States*, with a January 2025 cert grant and June 2025 merits vacatur. The holding cited in the rationale comes from the staged petition and appendix. The service reported `ranged corpus reads: 21 GET(s), 5505024 byte(s)`.

**CourtListener MCP**

- Opinion search, Ninth Circuit, case name `Gasho`, citation `39 F.3d 1420`, limit 1. Two hits, first result *Gasho v. United States*, opinion 6932793.
- Opinion search, Fifth Circuit, case name `Jeanmarie`, citation `242 F.3d 600`, limit 1. One hit, opinion 772359.
- `search_document` on opinion 6932793 for `not persons` returned the passage distinguishing the aircraft seizure from the owners’ arrests and describing the government’s concession.
- `search_document` on opinion 772359 for `Gasho` returned the Fifth Circuit’s discussion of arrest-related claims and its express agreement with *Gasho*.
- Opinion search, Southern District of California, case name `Castellanos`, citation `438 F. Supp. 3d 1120`, limit 1. Returned opinion 11664624.
- `search_document` on opinion 11664624 for `had nothing to do with` returned “No text is available for this document.”
- Opinion search, Ninth Circuit, `"Gasho" AND "2680(c)" AND ("assault" OR "battery")`, filed after January 1, 1995 and before December 3, 2026, limit 8. Returned *DaVinci Aircraft* and *Snyder & Associates*.
- Opinion search, Southern District of California, case name `Castellanos`, `"had nothing to do with" AND "inspection"`, filed before December 31, 2020, limit 3. Returned the same February 2020 decision and an opening snippet reporting denial of summary judgment.
- Repeated the Ninth Circuit search with the opinions field to obtain IDs for the two results.
- `search_document` on opinions 4405975 and 4178351 for `Gasho` returned passages about seizure of antennas and tax assessment or collection. Neither furnished a closer personal-injury comparison.
