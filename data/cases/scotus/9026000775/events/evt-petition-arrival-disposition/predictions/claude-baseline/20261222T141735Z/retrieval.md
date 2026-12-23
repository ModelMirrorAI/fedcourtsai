# Retrieval log

- Read committed `metrics/statpack.md` (salience-band tables, sal-v10 segment base rates).
- `uv run fedcourts query --help` (usage).
- `uv run fedcourts query --court scotus --disposition granted --era modern --limit 5` — usage error (bad `--era` value); no rows.
- `uv run fedcourts query --court scotus --disposition granted --limit 5` — `ranged corpus reads: 23 GET(s), 6029312 byte(s)`; returned five recent unrelated grants (Shoshone-Bannock, Simplot, US v. Carroll, Davenport v. ANJRPC, Horseracing Authority); not informative for this case.
- No CourtListener MCP calls and no web searches.
