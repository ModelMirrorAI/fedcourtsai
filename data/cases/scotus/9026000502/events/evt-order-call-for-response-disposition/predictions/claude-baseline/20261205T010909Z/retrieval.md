# Retrieval log

- Read committed `metrics/statpack.md` (relist-count cut, salience-band table, segment base rate by band).
- `uv run fedcourts query --help` (usage).
- `uv run fedcourts query --court scotus --disposition granted --era modern --limit 5` — usage error (printed help; no rows).
- `uv run fedcourts query --court scotus --disposition granted --limit 5` — `ranged corpus reads: 35 GET(s), 9043968 byte(s)`; five recent granted rows (Abrams v. United States, Robinhood Markets v. Sodha, two Mullin dockets, Goldman Sachs v. Brown), none relevant; not used.
- No CourtListener MCP calls and no web searches.
