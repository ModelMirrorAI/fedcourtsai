# Retrieval log

- `uv run fedcourts query --help` (usage text).
- `uv run fedcourts query --court scotus --disposition reversed --era modern` -> usage error (unknown disposition label); no rows.
- `uv run fedcourts query --court scotus --docket-number 26-348 --include-open --limit 3` -> one row, United States v. Office of the New York State Attorney General (ca2), granted 2026-12-11. `ranged corpus reads: 21 GET(s), 5505024 byte(s)`.
- `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 5` -> five granted rows (including this case and 26-348); no merits judgments. `ranged corpus reads: 30 GET(s), 7667712 byte(s)`.
- Read `metrics/statpack.md`, merits docket and per-Justice votes sections.
- No CourtListener MCP calls and no web searches.
