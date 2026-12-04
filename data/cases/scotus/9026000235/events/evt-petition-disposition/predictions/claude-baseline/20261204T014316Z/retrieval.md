# Retrieval log

- Read `metrics/statpack.md` (relist, CVSG, amicus-count, salience-band cuts; per-Term band table).
- `uv run fedcourts query --help` — usage text.
- `uv run fedcourts query --court scotus --disposition granted --era modern` — usage error (printed help; no rows).
- `uv run fedcourts query --court scotus --disposition granted --limit 5` — 5 recent granted rows (Robinhood v. Sodha, Mullin v. RAICES, etc.); `ranged corpus reads: 35 GET(s), 9175040 byte(s)`. Not informative for this case.
- `uv run fedcourts query --court scotus --docket-number 25-1323` — a test of the lookup flag copied from the help text (returned City of Bossier City v. Hersh…, unrelated); `ranged corpus reads: 17 GET(s), 4456448 byte(s)`. Not used.
- No CourtListener MCP calls and no web searches.
