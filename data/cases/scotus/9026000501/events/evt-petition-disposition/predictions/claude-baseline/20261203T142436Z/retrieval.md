# Retrieval log

Beyond the provisioned inputs:

1. `metrics/statpack.md` and `metrics/statpack.json` (committed base rates): modern cert dispositions, originating-circuit cut, relist/CVSG/amicus cuts, salience band tables, per-Term table. Also grepped `statpack.json` for the salience versions it carries.
2. `uv run fedcourts query --help` — read the flag list.
3. `uv run fedcourts query --court scotus --disposition granted --era modern --limit 5` — refused: `Unknown era 'modern'` (usage error).
4. `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 5` — returned 5 recent granted rows (Robinhood Markets v. Sodha; Mullin v. RAICES; Mullin v. Friends of the Ruidosa Church; Goldman Sachs Bank USA v. Brown; Scanlan v. Coalition for Open Democracy). stderr: `ranged corpus reads: 35 GET(s), 9175040 byte(s)`. Not similar to this case; did not inform the number.

No CourtListener MCP calls and no web searches were made.
