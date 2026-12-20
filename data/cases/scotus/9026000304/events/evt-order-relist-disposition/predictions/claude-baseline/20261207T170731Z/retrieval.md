# Retrieval log

- `uv run fedcourts query --help` — read the filter surface.
- `uv run fedcourts query --court scotus --docket-number 26-348` — the same-question companion (United States v. Office of the New York State Attorney General, CA2). Returned one row: pending, distribution_count 2, distributed for conference 2026-12-11. stderr: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`.
- `uv run fedcourts query --court scotus --disposition granted --era roberts` — usage error (`Unknown era 'roberts'`); not retried.
- `metrics/statpack.md` — relist-count cut and the salience band table.
- Repository-local pipeline summaries for this docket and for 26-348 (`data/cases/scotus/9026000304/summaries/2026-11-23.md`, `data/cases/scotus/9026000348/summaries/2026-11-24.md`) — neutral case summaries, no forecasts.
- No CourtListener MCP calls and no web searches.
