# Retrieval log

- Read `metrics/statpack.md` (salience band table, relist-count and amicus-count cuts, originating-court cut).
- `uv run fedcourts query --help` — usage text.
- `uv run fedcourts query --court scotus --disposition granted --era modern` — refused: `Unknown era 'modern'` (usage error, vocabulary printed).
- `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 5` — returned 5 recent granted rows (Robinhood Markets v. Sodha; Mullin v. RAICES; Mullin v. Friends of the Ruidosa Church; Goldman Sachs Bank v. Brown; Scanlan v. Coalition for Open Democracy), none analogous. stderr: `ranged corpus reads: 35 GET(s), 9175040 byte(s)`.
- No CourtListener MCP calls and no web searches.
