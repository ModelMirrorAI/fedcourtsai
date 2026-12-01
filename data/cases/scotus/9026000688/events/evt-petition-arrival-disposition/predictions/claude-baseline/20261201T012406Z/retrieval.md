# Retrieval log

- Read committed `metrics/statpack.md` (salience-band tables, sal-v9).
- `uv run fedcourts query --court scotus --disposition granted --era modern --limit 5` (run twice) — usage error: unknown era `modern`; no rows.
- `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 5` — `ranged corpus reads: 35 GET(s), 9175040 byte(s)`; five recent granted rows (Robinhood Markets v. Sodha; two Mullin dockets; Goldman Sachs Bank USA v. Brown; Scanlan v. Coalition for Open Democracy), none on point.
- `uv run fedcourts query --help` — read.
- No CourtListener MCP calls and no web searches.
