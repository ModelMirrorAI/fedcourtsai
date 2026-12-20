# Retrieval log

- Read the committed `metrics/statpack.md` (relist-count, CVSG-status and amicus-count cuts, paid scored segment).
- `uv run fedcourts query --help` (usage only).
- `uv run fedcourts query --court scotus --disposition denied --era modern --limit 5` — returned usage text only (no rows; flag form not accepted).
- `uv run fedcourts query --court scotus --disposition denied --limit 5` — 5 denied SCOTUS rows, none specific to this question. stderr: `ranged corpus reads: 6 GET(s), 1572864 byte(s)`.
- No CourtListener MCP calls and no web searches.
