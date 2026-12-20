# Retrieval log

- Read `metrics/statpack.md` (relist-count cut, CVSG cut, salience-band tables).
- `uv run fedcourts query --help`: printed usage.
- `uv run fedcourts query --court scotus --disposition granted --era roberts`: refused, unknown era token; no rows.
- `uv run fedcourts query --court scotus --disposition summary-reversal --era 2020s --limit 6`: `ranged corpus reads: 1151 GET(s), 301596672 byte(s)`; I saw no rows in the output I kept and relied on none.
- `uv run fedcourts query --court scotus --docket-number 25-1323`: `ranged corpus reads: 19 GET(s), 4980736 byte(s)`; returned an unrelated docket (City of Bossier City v. Hersh), a mistaken lookup using the help text's example number; not used.
- No CourtListener MCP calls and no web searches.
