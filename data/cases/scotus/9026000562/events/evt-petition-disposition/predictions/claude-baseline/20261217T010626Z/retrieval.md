# Retrieval

- Read `metrics/statpack.md` ("Segment base rate by salience band (sal-v10)").
- `uv run fedcourts query --help`
- `uv run fedcourts query --court scotus --disposition denied --era modern --limit 5` — usage error (flag form rejected); no rows.
- `uv run fedcourts query --court scotus --disposition denied --limit 5` — 5 rows of recent denied petitions; stderr: `ranged corpus reads: 8 GET(s), 2097152 byte(s)`. Generic; not used in the number.
- No CourtListener MCP lookups and no web searches.
