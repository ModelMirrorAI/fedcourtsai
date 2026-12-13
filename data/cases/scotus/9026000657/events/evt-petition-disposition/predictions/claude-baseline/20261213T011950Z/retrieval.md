# Retrieval log

- `uv run fedcourts query --help` — read usage.
- `uv run fedcourts query --court scotus --disposition granted --era modern --limit 5` — usage error (bad `--era` value); no rows.
- `uv run fedcourts query --court scotus --disposition granted --limit 5` — 5 recent granted priors (mostly federal-petitioner cases; not informative for this petition). stderr: `ranged corpus reads: 35 GET(s), 8978432 byte(s)`.
- `metrics/statpack.md` — relist-count, CVSG, amicus-count cuts and the sal-v10 band table.
- websearch `web_search`: "equipoise rule" sufficiency of the evidence circuit split petition for certiorari denied Vargas-Ocampo — returned background pages on *Vargas-Ocampo* and the petition PDF itself; nothing about this case's disposition and no forecast.
- No CourtListener MCP calls.
