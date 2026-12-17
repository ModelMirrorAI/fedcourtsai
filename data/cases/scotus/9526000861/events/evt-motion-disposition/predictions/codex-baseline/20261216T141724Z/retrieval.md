# Retrieval beyond the record

- `uv run fedcourts paths --court scotus --docket 9526000861 --event evt-motion-disposition --role predictor` confirmed the event path. `uv run fedcourts query --help` supplied the filter syntax.
- Read the interim application and applicant-class tables in `metrics/statpack.md` and summed the OT2016–25 rows of `interim.terms` in `metrics/statpack.json`. The finer counts gave 156 grants in 1,337 resolutions.
- `uv run fedcourts query --court scotus --citation '558 U.S. 183' --limit 1 --full` returned no row and reported sparse citation coverage. No opinion body was returned.
  - `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
- CourtListener MCP `search` with type `o`, court `scotus`, citation `558 U.S. 183`, limit 1, fields caseName, citation, dateFiled and opinions identified *Hollingsworth v. Perry*, including lead opinion 9413203.
- `uv run fedcourts query --court scotus --era 2020s --decided-before 2026 --limit 8` returned eight petition rows, no useful interim comparisons.
  - `ranged corpus reads: 29 GET(s), 7602176 byte(s)`
- `uv run fedcourts query --court scotus --era 2020s --decided-before 2026 --limit 350` returned 350 rows with no populated application kind.
  - `ranged corpus reads: 16 GET(s), 4194304 byte(s)`
- `uv run fedcourts query --court scotus --era 2020s --decided-before 2026-08-15 --limit 100` returned 100 rows. Filtering locally for application numbers found summer dispositions including 26A132, 26A145 and 25A1385. Used for examples of referral and other docket activity only.
  - `ranged corpus reads: 19 GET(s), 4980736 byte(s)`
- Websearch MCP `web_search` for `"Hollingsworth v. Perry" "fair prospect" "558" stay pending certiorari 2010 irreparable harm site:supremecourt.gov/opinions/` (maximum 3 results) was cancelled because interactive approval was unavailable. No results.
- CourtListener MCP `search_document` for `fair prospect` in opinion 9413203 with 750 characters of context returned three matches. Page 190 states the requirements for a stay pending certiorari.
