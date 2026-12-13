# Retrieval log

- `uv run fedcourts query --help` — read usage.
- `uv run fedcourts query --court scotus --disposition granted --era modern --limit 5` — usage error (flag value rejected; help text returned), no rows.
- `uv run fedcourts query --court scotus --disposition granted --limit 5` — 5 granted SCOTUS priors returned (generic; not decisive). stderr: `ranged corpus reads: 35 GET(s), 8978432 byte(s)`.
- Read `metrics/statpack.md` (CVSG-status and amicus-count cuts, paid scored segment).
- No CourtListener MCP calls and no web searches.
