# Retrieval log

- `uv run fedcourts query --court scotus --disposition granted --era roberts --limit 5` — rejected: unknown era token (usage error; printed the interface help).
- `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 5` — returned 5 granted priors (Abrams v. United States; Robinhood Markets v. Sodha; Mullin v. RAICES; Mullin v. Friends of the Ruidosa Church; Goldman Sachs v. Brown). stderr: `ranged corpus reads: 39 GET(s), 10158080 byte(s)`. Not on point; did not move the forecast.
- Read committed `metrics/statpack.md` (relist-count cut, CVSG cut, salience-band table).
- No CourtListener MCP calls and no web searches.
