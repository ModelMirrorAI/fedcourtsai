# Retrieval log

- `uv run fedcourts query --help` — read the interface.
- `uv run fedcourts query --court scotus --disposition granted --era modern` — usage error (`modern` is not an era token).
- `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 5` — 5 recent granted rows (Abrams v. US, Robinhood v. Sodha, Mullin v. RAICES, Mullin v. Friends of the Ruidosa Church, Goldman Sachs v. Brown); none on point. `ranged corpus reads: 39 GET(s), 10158080 byte(s)`
- `metrics/statpack.md` — relist-count and CVSG-status cuts (paid scored segment), baseline band row.
- No CourtListener MCP calls and no web searches.
