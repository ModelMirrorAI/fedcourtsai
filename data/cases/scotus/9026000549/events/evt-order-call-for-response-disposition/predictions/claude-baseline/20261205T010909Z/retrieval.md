# Retrieval log

- `uv run fedcourts query --help` — read the interface.
- `uv run fedcourts query --court scotus --era modern --disposition granted --limit 5` — refused: `Unknown era 'modern'` (usage error; no rows).
- `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 5` — stderr: `ranged corpus reads: 35 GET(s), 9043968 byte(s)`. Returned five recent granted SCOTUS rows (Abrams v. United States; Robinhood Markets v. Sodha; Mullin v. Refugee and Immigrant Center; Mullin v. Friends of the Ruidosa Church; Goldman Sachs Bank USA v. Brown). None bears on this question; not used in the number.
- `metrics/statpack.md` — read the "Segment base rate by salience band" table (headed sal-v9) for the baseline band's reached rates.
- No CourtListener MCP calls and no web searches.
