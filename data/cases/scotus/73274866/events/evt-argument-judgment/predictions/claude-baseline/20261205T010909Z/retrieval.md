# Retrieval log

- `uv run fedcourts query --court scotus --era modern --disposition reversed --limit 5` — refused: usage error (unknown disposition `reversed`; `modern` is not an era token). Printed the interface help.
- `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 5` — returned 5 granted 2020s rows (Abrams v. United States; Robinhood Markets v. Sodha; two Mullin matters; Goldman Sachs Bank USA v. Brown). stderr: `ranged corpus reads: 35 GET(s), 9043968 byte(s)`. None bore on this case; not used.
- `metrics/statpack.md` — read the merits-docket section and the per-Justice votes section for the base rate.
- No CourtListener MCP calls and no web searches.
