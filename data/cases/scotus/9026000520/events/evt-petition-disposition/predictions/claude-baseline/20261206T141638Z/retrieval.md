# Retrieval log

- Read committed `metrics/statpack.md` (relist-count cut, paid scored segment).
- `uv run fedcourts query --court scotus --era modern --disposition denied` — refused: usage error (`modern` is not an era token); printed the interface help.
- `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 5` — returned 5 granted priors (Abrams v. United States; Robinhood Markets v. Sodha; Mullin v. RAICES; Mullin v. Friends of the Ruidosa Church; Goldman Sachs Bank USA v. Brown). stderr: `ranged corpus reads: 35 GET(s), 9109504 byte(s)`.
- No CourtListener MCP calls and no web searches.
