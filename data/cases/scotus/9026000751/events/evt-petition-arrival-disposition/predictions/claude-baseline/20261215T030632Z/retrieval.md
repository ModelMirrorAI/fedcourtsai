# Retrieval log

- Read committed `metrics/statpack.md` (salience-band table, sal-v10; originating-court cut).
- `uv run fedcourts query --docket-number 25-1374` — refused: needs `--court`.
- `uv run fedcourts query --court scotus --disposition denied --era modern` — refused: unknown era token.
- `uv run fedcourts query --court scotus --docket-number 25-1374 --include-open` — `ranged corpus reads: 21 GET(s), 5505024 byte(s)`. Returned Trimble v. United States (related case named in the petition): denied 2026-10-05, one distribution.
- `uv run fedcourts query --court scotus --disposition denied --era 2020s --limit 3` — `ranged corpus reads: 4 GET(s), 1048576 byte(s)`. Three unrelated denied petitions; not used.
- No CourtListener MCP calls and no web searches.
