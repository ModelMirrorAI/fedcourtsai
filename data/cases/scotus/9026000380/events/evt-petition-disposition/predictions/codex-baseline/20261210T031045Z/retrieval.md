I consulted the modern-cert, circuit, paid-segment relist, CVSG, amicus and salience-band tables in `metrics/statpack.md`. I ran `uv run fedcourts paths --court scotus --docket 9026000380 --event evt-petition-disposition --role predictor` to resolve the event path and `uv run fedcourts query --help` to check the lookup syntax. Neither command produced a transfer line.

**Corpus lookups**

- `uv run fedcourts query --court scotus --docket-number 26-530 --limit 1` returned *Khalil*, pending with zero distributions as last polled December 8. `ranged corpus reads: 0 GET(s), 0 byte(s)`
- `uv run fedcourts query --court scotus --docket-number 26-426 --limit 1` returned *DHS v. D.V.D.*, granted September 29 with merits briefing recorded. `ranged corpus reads: 20 GET(s), 5242880 byte(s)`
- `uv run fedcourts query --court scotus --citation '583 U.S. 281' --limit 1` returned no row for *Jennings* and reported sparse reporter-citation coverage. `ranged corpus reads: 10 GET(s), 2621440 byte(s)`

**CourtListener MCP**

- Opinion search for `Khalil`, Third Circuit docket 25-2162, returned the January 15 decision and May 22 rehearing record. The nested opinion ID field was unavailable in this search.
- Opinion search for Third Circuit docket 25-2162, January 14–16, 2026, returned the January 15 *Khalil* entry and a second caption. The sibling IDs were 11241527 and 11824399/11824400, respectively.
- Document search for `repackages` in opinion 11241527 reported that text was unavailable.
- Opinion search for `164 F.4th 259` in the Third Circuit returned no match.
- Opinion search for `583 U.S. 281` in the Supreme Court returned *Jennings v. Rodriguez*, opinion 4248498.
- Document search for `to detain them in the first place` in opinion 4248498 returned the plurality's explanation of the limits of its § 1252(b)(9) analysis.
- One document search for `repackages` in opinions 11824399 and 11824400 returned text-unavailable responses for both. A separate read of chunk zero of 11824399 also returned no text.
- RECAP search for an opinion entered January 14–16, 2026, in Third Circuit docket 25-2162 returned the January 15 precedential opinion, entry 132, document 465219028.
- Document search for `repackages` in RECAP document 465219028 returned the panel's explanation that Khalil's claims depended on the same defect in the removal ground and that detention-specific claims could remain reviewable.

**Web searches**

- `site:supremecourt.gov "26-530" "Khalil" response December 2026 January` was cancelled because interactive approval was unavailable. No results returned.
- `site:supremecourt.gov "26-426" "ARGUMENT" December 9 2026 "jurisdiction" transcript` was cancelled for the same reason. No results returned.
