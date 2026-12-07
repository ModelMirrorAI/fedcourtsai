# Retrieval log

- `uv run fedcourts query --help` — read the interface.
- `uv run fedcourts query --court scotus --disposition granted --era modern` — refused: unknown era token.
- `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 5` — returned 5 recent granted SCOTUS rows (Abrams v. United States; Robinhood Markets v. Sodha; Mullin v. RAICES; Mullin v. Friends of the Ruidosa Church; Goldman Sachs v. Brown); none on point. stderr: `ranged corpus reads: 39 GET(s), 10158080 byte(s)`.
- `metrics/statpack.md` — salience-band tables (base rates).
- `docs/*.md` grep for how a direct appeal's dispositions map to outcome labels.
- No CourtListener MCP calls and no web searches.
