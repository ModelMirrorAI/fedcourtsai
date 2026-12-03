# Retrieval log

- `uv run fedcourts query --help` — read the flag surface.
- `uv run fedcourts query --court scotus --era modern --disposition granted --limit 5` — output was piped through a tail and the rows were not captured usefully; re-issued without `--era`.
- `uv run fedcourts query --court scotus --disposition granted --limit 5` — stderr: `ranged corpus reads: 35 GET(s), 9175040 byte(s)`. Returned five recent granted dockets (Robinhood Markets v. Sodha; Mullin v. RAICES; Mullin v. Friends of the Ruidosa Church; Goldman Sachs Bank USA v. Brown; Scanlan v. Coalition for Open Democracy). None bears on this petition; not used.
- Read committed `metrics/statpack.md`: salience-band tables and the originating-court cut (California courts).
- No CourtListener MCP calls, no web searches.
