# Retrieval record

I read the cert sections of `metrics/statpack.md` and checked the Term, fee, band and South Carolina counts in `metrics/statpack.json`. Local setup used `uv run fedcourts paths --court scotus --docket 9026000562 --event evt-petition-disposition --role predictor` to confirm the event path and `uv run fedcourts query --help` for filter syntax.

## Corpus

1. `uv run fedcourts query --court scotus --citation "541 U.S. 509" --citation "424 U.S. 319" --limit 3` returned no rows for the access and due process precedents. The service reported sparse citation coverage, with 195 rows carrying citations.

   `ranged corpus reads: 10 GET(s), 2621440 byte(s)`

2. `uv run fedcourts query --court scotus --era 2020s --disposition denied --decided-before 2026 --limit 3` returned Brumley (25-1360), GEO Group (25-828) and Pheasant (25-6911). All had repeated distributions and federal appellate origins. I gave them no weight as direct comparators.

   `ranged corpus reads: 26 GET(s), 6815744 byte(s)`

## CourtListener MCP

1. `search` for opinions by case name `Key v. Currie`, court `sc`, returned one match, 305 S.C. 115 (1991).
2. `read_document` on opinion 1354673 returned the order explaining the extraordinary circumstances needed for original jurisdiction.
3. `search` for opinions by case name `Adams v. Robertson`, court `scotus`, filed after 1997-01-01 and before 1997-05-01, returned one match, 520 U.S. 83 (1997).
4. `read_document` on opinion 1088003 returned the per curiam ruling dismissing the writ for failure to show proper presentation of the particular federal claim.
5. `search` for opinions filed before 2026-05-21 with `"pro se" AND ("right to file electronically" OR "constitutional right to e-file" OR "right to electronic filing")` returned zero results.
6. `search` for opinions filed before 2026-05-21 in ca1 through ca11, cadc, cafc and sc with `"electronic filing" AND "pro se" AND ("equal protection" OR "due process") AND ("scanned" OR "scanning") AND "exhibits"` returned zero results.

No web searches.
