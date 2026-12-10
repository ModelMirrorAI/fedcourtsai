# Retrieval log

- `metrics/statpack.md` (committed): relist-count, CVSG-status and amicus-count cuts (paid scored segment) and the per-Term salience band table.
- `uv run fedcourts query --help` — read the flags.
- `uv run fedcourts query --court scotus --disposition granted --era modern --limit 5` — usage error (returned help text; no rows).
- `uv run fedcourts query --court scotus --disposition granted --limit 5` — 5 rows of recent granted dockets, none on point. stderr: `ranged corpus reads: 39 GET(s), 10223616 byte(s)`.
- `uv run fedcourts query --court scotus --disposition denied --limit 5` — 5 rows of recent denied dockets, none on point. stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`.
- No CourtListener MCP lookups and no web searches.
