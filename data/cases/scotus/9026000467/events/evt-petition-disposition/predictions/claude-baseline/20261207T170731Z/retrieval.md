# Retrieval log

- `uv run fedcourts query --help` — read the interface.
- `uv run fedcourts query --court scotus --era modern --disposition granted` — refused: unknown era `modern` (usage text returned).
- `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 5` — returned 5 recent granted rows (Abrams v. United States; Robinhood Markets v. Sodha; Mullin v. RAICES; Mullin v. Friends of the Ruidosa Church; Goldman Sachs Bank USA v. Brown); none bears on this petition. stderr: `ranged corpus reads: 39 GET(s), 10158080 byte(s)`.
- `metrics/statpack.md` — read the salience-band and originating-court tables (baseline band reached rates; ca7 row).
- No CourtListener MCP calls and no web searches.
