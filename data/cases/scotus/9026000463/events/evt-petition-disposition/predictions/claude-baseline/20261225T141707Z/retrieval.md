# Retrieval log

- Read `metrics/statpack.md` (salience-band table, originating-court cut).
- `uv run fedcourts query --help` (usage).
- `uv run fedcourts query --court scotus --era modern --disposition denied --case-name "United States"` — refused: `--case-name` requires `--merits-judgment`.
- `uv run fedcourts query --court scotus --disposition denied --era modern --limit 5` — usage error (printed help).
- `uv run fedcourts query --court scotus --disposition denied --limit 5` — returned 5 recent denied rows, none relevant. `ranged corpus reads: 4 GET(s), 1048576 byte(s)`.
- No CourtListener MCP call and no web search: the forecast turns on posture the petition and BIO agree on (no split, unpublished affirmance under circuit precedent), so no lookup would have moved the number.
