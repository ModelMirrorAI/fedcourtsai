# Retrieval log

- Read `metrics/statpack.md` (salience band tables).
- `uv run fedcourts query --help` (twice, for the flag vocabulary).
- `uv run fedcourts query --court scotus --era modern --disposition granted --limit 5` — usage error (`modern` is not an era token); no rows.
- `uv run fedcourts query --court scotus --era 2020s --disposition summary-reversal --limit 6` — printed `ranged corpus reads: 1148 GET(s), 300810240 byte(s)` and no rows.
- No CourtListener MCP calls and no web searches.
