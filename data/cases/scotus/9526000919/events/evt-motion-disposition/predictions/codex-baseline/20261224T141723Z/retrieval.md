### Local sources and corpus

- `uv run fedcourts paths --court scotus --docket 9526000919 --event evt-motion-disposition --role predictor` resolved the case and event paths.
- Read the interim section and applicant table in `metrics/statpack.md` and pooled OT2016–25 from `metrics/statpack.json`.
- `uv run fedcourts query --help` returned the filter and date options.
- `uv run fedcourts query --court scotus --era 2020s --disposition denied --decided-before 2026 --limit 25` returned 25 rows without an application number. No useful interim comparison.
  - `ranged corpus reads: 41 GET(s), 10747904 byte(s)`
- `uv run fedcourts query --court scotus --era 2020s --decided-before 2026-08-31 --limit 35` returned 35 rows including 26A264 and 26A212, both denials with no response request, referral or amici. Used for procedural context only.
  - `ranged corpus reads: 9 GET(s), 2359296 byte(s)`
- `uv run fedcourts query --court scotus --era 2020s --decided-before 2025-08-31 --limit 25` returned 25 rows including the private civil examples 25A211 and 25A152 and a partial grant in 25A103.
  - `ranged corpus reads: 46 GET(s), 12058624 byte(s)`

### CourtListener MCP

1. Opinion search for `Adams v. Adams` in `fladistctapp`, filed after 2026-08-15 and before 2026-09-30. Four of six matches returned, including Michelle Adams v. Max Adams, September 2.
2. Opinion search for `Hollingsworth v. Perry` in `scotus` before 2011-01-01. Two matches, including 09A648.
3. `read_document` opinion 11432418 returned the Florida Third District affirmance and its account of notice, sanctions and the scope of the filing restrictions.
4. `read_document` opinion 9413203 returned the Supreme Court stay opinion, including the standard on page 190.
5. Opinion search for `Boddie v. Connecticut` in `scotus` after 1970-12-31 and before 1972-01-01 returned 401 U.S. 371.
6. Opinion search for `Internationale Rogers` in `scotus` after 1958-01-01 and before 1958-12-31 returned 357 U.S. 197.
7. `read_document` opinion 108281 returned Boddie, including the limits of its divorce-access holding.
8. `read_document` opinion 105721 returned Société Internationale, including the Rule 37 holding on inability to comply.

### Web search

One `websearch.web_search` attempt for `"2017-021563-CA-01" "Adams" Miami-Dade "show cause" January site:jud11.flcourts.org OR site:miamidadeclerk.gov` to check the local hearing schedule was cancelled because interactive approval was unavailable. No results.
