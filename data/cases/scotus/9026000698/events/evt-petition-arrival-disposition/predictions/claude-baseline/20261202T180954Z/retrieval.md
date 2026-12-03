# Retrieval log

- Committed `metrics/statpack.md` — salience-band tables (terminal and per-Term "Segment base rate by salience band (sal-v9)") and originating-court cut.
- `uv run fedcourts query --help` — read usage.
- `uv run fedcourts query --court scotus --disposition granted --era modern` — output appeared to be a usage/help message (no rows seen); re-issued without `--era`.
- `uv run fedcourts query --court scotus --disposition granted --limit 5` — 5 rows (Robinhood Markets v. Sodha; Mullin v. RAICES; Mullin v. Friends of the Ruidosa Church; Goldman Sachs Bank USA v. Brown; Scanlan v. Coalition for Open Democracy). stderr: `ranged corpus reads: 35 GET(s), 9175040 byte(s)`.
- No CourtListener MCP calls and no web searches.
