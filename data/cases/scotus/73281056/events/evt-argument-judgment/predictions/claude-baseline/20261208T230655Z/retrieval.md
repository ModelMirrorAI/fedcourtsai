# Retrieval log

- `uv run fedcourts query --court scotus --era modern --disposition reversed` - rejected (usage error: unknown disposition 'reversed'); printed the help text.
- `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 5` - returned 5 unrelated granted dockets; stderr: `ranged corpus reads: 39 GET(s), 10223616 byte(s)`. Not used in the forecast.
- Read `metrics/statpack.md` (merits docket section; per-Justice votes section headings).
- No CourtListener MCP calls and no web searches.
