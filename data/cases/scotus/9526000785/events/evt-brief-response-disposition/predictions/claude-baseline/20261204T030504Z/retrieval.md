# Retrieval log

- Read `metrics/statpack.md`, "The interim docket (applications)" section and its applicant-class table (base rates).
- `uv run fedcourts query --help` (usage).
- `uv run fedcourts query --court scotus --disposition granted --include-applications --era modern --limit 8` — usage error (`modern` is not a valid era); no rows.
- `uv run fedcourts query --court scotus --disposition granted --era 2020s --include-applications --limit 6` — 6 rows, all time-extension applications from this week; not used. stderr: `ranged corpus reads: 5 GET(s), 1179648 byte(s)`.
- No CourtListener MCP calls and no web searches.
