# Retrieval log

- `metrics/statpack.md` (committed): relist-count, CVSG, amicus-count cuts and the sal-v10 band table.
- `uv run fedcourts query --help` — usage read.
- `uv run fedcourts query --court scotus --disposition granted --era modern --limit 5` — usage error (bad `--era` value); no rows.
- `uv run fedcourts query --court scotus --disposition granted --limit 5` — 5 generic granted priors (Abrams v. United States, Robinhood v. Sodha, Mullin v. RAICES, Mullin v. Friends of the Ruidosa Church, Goldman Sachs v. Brown); stderr: `ranged corpus reads: 39 GET(s), 10158080 byte(s)`. Not used in the forecast.
- No CourtListener MCP calls and no web searches.
