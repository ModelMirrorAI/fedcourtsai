# Retrieval log

- `uv run fedcourts query --help` — read the interface.
- `uv run fedcourts query --court scotus --disposition denied --era modern --limit 5` — usage error (`Unknown era 'modern'`); no rows.
- `uv run fedcourts query --court scotus --disposition gvr --era 2020s --limit 5` — 5 rows (recent GVRs, mostly federal criminal petitions; e.g. Anthony v. United States, Casarez v. Irigoyen Farms). stderr: `ranged corpus reads: 36 GET(s), 9371648 byte(s)`. Not informative for this case.
- `metrics/statpack.md` — read the "Cert petitions by relist count (paid scored segment)" cut.
- No CourtListener MCP calls and no web searches.
