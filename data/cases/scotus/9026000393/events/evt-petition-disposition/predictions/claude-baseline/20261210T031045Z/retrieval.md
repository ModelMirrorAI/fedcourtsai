# Retrieval log

- `uv run fedcourts query --help` (read the interface).
- `uv run fedcourts query --court scotus --disposition granted --era modern` — rejected: unknown era `modern`.
- `uv run fedcourts query --court scotus --disposition granted --era 2020s` — returned generic recent granted rows; stderr: `ranged corpus reads: 46 GET(s), 12058624 byte(s)`. Not used in the forecast.
- Read `metrics/statpack.md` (salience-band table, relist-count and amicus-count cuts).
- No CourtListener MCP calls and no web searches.
