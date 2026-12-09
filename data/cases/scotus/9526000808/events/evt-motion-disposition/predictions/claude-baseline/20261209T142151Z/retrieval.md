# Retrieval

- `uv run fedcourts query --court scotus --disposition denied --era modern --limit 5`: usage error (printed help); no rows.
- `uv run fedcourts query --court scotus --disposition denied --limit 5`: 5 rows (generic cert denials, e.g. GEO Group v. Nwauzor, Pheasant v. United States); stderr `ranged corpus reads: 8 GET(s), 2097152 byte(s)`. Not informative for this application.
- Read committed `metrics/statpack.md`, "The interim docket (applications)" section and its applicant-class table.
- No CourtListener MCP calls, no web searches.
