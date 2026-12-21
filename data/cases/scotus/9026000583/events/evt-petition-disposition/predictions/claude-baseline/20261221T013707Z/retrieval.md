# Retrieval

- Read `metrics/statpack.md` (salience band table, relist-count cut).
- `uv run fedcourts query --court scotus --disposition denied --era modern` — usage error (unknown era token); printed help.
- `uv run fedcourts query --court scotus --disposition denied --era 2020s` — `ranged corpus reads: 11 GET(s), 2883584 byte(s)`; returned a generic list of recent denied petitions, nothing specific to this case.
- No CourtListener MCP lookups and no web searches.
