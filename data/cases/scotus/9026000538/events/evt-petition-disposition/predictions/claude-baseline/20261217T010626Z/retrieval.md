# Retrieval log

- `uv run fedcourts query --help` — read usage.
- `uv run fedcourts query --court scotus --disposition granted --era modern` — usage error (printed help; no rows).
- `uv run fedcourts query --court scotus --disposition denied --limit 3` — 3 rows returned (unrelated recent denials; not used). stderr: `ranged corpus reads: 8 GET(s), 2097152 byte(s)`
- `metrics/statpack.md` — read the "Segment base rate by salience band" table and the baseline row of the band disposition table.
- No CourtListener MCP calls and no web searches.
