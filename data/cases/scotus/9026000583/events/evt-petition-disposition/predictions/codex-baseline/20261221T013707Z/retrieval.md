# Retrieval

## Local and corpus sources

- `uv run fedcourts paths --court scotus --docket 9026000583 --event evt-petition-disposition --role predictor` resolved the case, corpus and event paths.
- `uv run fedcourts query --help` returned structured filters and usage.
- Read `metrics/statpack.md` for modern cert dispositions, circuit, paid relists, CVSG, amicus counts, fee classes and sal-v10 reached rates.
- `uv run fedcourts query --court scotus --citation '503 U.S. 131' --limit 2` returned no rows and a sparse citation coverage notice. `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
- `uv run fedcourts query --court scotus --era 2020s --disposition denied --decided-before 2026 --limit 3` returned Brumley (25-1360), GEO Group (25-828) and Pheasant (25-6911), with three, four and seven distributions respectively. `ranged corpus reads: 26 GET(s), 6815744 byte(s)`

## CourtListener MCP

Each numbered entry records a separate call. Opinion searches used case name and court.

1. `search` for Willy v. Coastal, scotus, 1992 returned two entries, including 504 U.S. 935.
2. `search` for Hyde v. Irish, ca11, 2020 returned 962 F.3d 1306.
3. `search` for Luis v. Zang, ca6, 2016 returned 833 F.3d 619.
4. `search` for Epstein v. Epstein, ca7, 2016 returned 843 F.3d 1147.
5. `search` for Willy v. Coastal, scotus, with citation 503 U.S. 131 isolated the merits opinion.
6. `read_document` opinion 112700 returned Willy on collateral Rule 11 authority.
7. `read_document` opinion 11687211 returned Hyde on sanctions after jurisdictional dismissal.
8. `read_document` opinion 9835539 returned Luis on the WebWatcher allegations.
9. `read_document` opinion 9870316 returned Epstein on forwarding and timing evidence.
10. `search` for Bell v. Hood, scotus, 327 U.S. 678 returned the case and three opinion IDs.
11. `search` for Pharmatrak, ca1, 329 F.3d 9 returned two records for the case.
12. RECAP `search` for Shaikh, flmd, 6:24-cv-01894, document number "67" failed argument validation because the number was sent as a string.
13. RECAP `search` with the same filters and integer 67 returned the March 7, 2025 opposition entry, text unavailable.
14. `read_document` opinion 104272 (Bell) returned HTTP 429.
15. `read_document` opinion 200460 returned Pharmatrak on simultaneous communications.
16. `read_document` opinion 104272 on retry returned Bell, including the insubstantiality exception.
17. RECAP `search` for Shaikh, flmd, 6:24-cv-01894, document 58 returned the February 24, 2025 sanctions entry, text unavailable.

No web searches.
