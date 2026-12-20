# Retrieval log

- `uv run fedcourts query --help` — read the interface.
- `uv run fedcourts query --court scotus --disposition reversed --era modern` — refused: unknown disposition `reversed` (usage error; no rows).
- `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 5` — returned 5 granted SCOTUS rows (Abrams v. United States, Robinhood Markets v. Sodha, two Mullin matters, Goldman Sachs v. Brown); none bears on this case. stderr: `ranged corpus reads: 39 GET(s), 10158080 byte(s)`.
- Read committed `metrics/statpack.md` (merits docket section and per-Justice votes section).
- No CourtListener MCP lookups and no web searches.
