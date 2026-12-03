# Retrieval log

- `uv run fedcourts query --help` — read the flags.
- `uv run fedcourts query --court scotus --disposition granted --era modern --limit 5` — returned usage/help text only (no rows; the `--era` value was apparently not accepted). No transfer line printed.
- `uv run fedcourts query --court scotus --disposition granted --limit 5` — 5 recent granted rows (Robinhood Markets v. Sodha; Mullin v. RAICES; Mullin v. Friends of the Ruidosa Church; Goldman Sachs Bank USA v. Brown; Scanlan v. Coalition for Open Democracy). stderr: `ranged corpus reads: 35 GET(s), 9175040 byte(s)`. Not similar to this case; not used.
- `uv run fedcourts query --court scotus --disposition denied --limit 3` — 3 recent denied rows (Gonzalez v. Florida and two related applications). stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`. Not used.
- `metrics/statpack.md` — salience band table, relist-count cut, CVSG cut, originating-court cut.
- No CourtListener MCP calls, no web searches.
