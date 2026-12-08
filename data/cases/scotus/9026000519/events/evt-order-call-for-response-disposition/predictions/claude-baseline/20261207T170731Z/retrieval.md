# Retrieval log

- `metrics/statpack.md` — read the relist-count, CVSG-status and "Segment base rate by salience band (sal-v10)" sections.
- `uv run fedcourts query --help` — read the interface.
- `uv run fedcourts query --court scotus --disposition granted --era modern` — rejected with a usage message (the flag value was not accepted); no rows.
- `uv run fedcourts query --court scotus --disposition granted --limit 5` — returned 5 recent granted SCOTUS rows (Abrams v. United States, Robinhood Markets v. Sodha, two Mullin dockets, Goldman Sachs v. Brown), none related. stderr: `ranged corpus reads: 39 GET(s), 10158080 byte(s)`.
- No CourtListener MCP calls and no web searches.
