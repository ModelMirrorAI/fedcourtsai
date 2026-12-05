# Retrieval log

- `uv run fedcourts query --help` — read the interface.
- `uv run fedcourts query --court scotus --disposition reversed --era modern` — refused: `Unknown disposition 'reversed'` (usage error; printed the valid flags).
- `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 5` — returned 5 recent granted SCOTUS rows (Abrams v. United States, Robinhood Markets v. Sodha, two Mullin matters, Goldman Sachs v. Brown); none relevant, not used. stderr: `ranged corpus reads: 35 GET(s), 9043968 byte(s)`.
- Read committed `metrics/statpack.md` (merits docket section; per-Justice merits votes section).
- No CourtListener MCP calls and no web searches.
