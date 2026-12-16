# Retrieval log

- `uv run fedcourts query --help` — read the flags.
- `uv run fedcourts query --court scotus --disposition summary-reversal --limit 8` — stderr: `ranged corpus reads: 1155 GET(s), 302776320 byte(s)`; no rows displayed in my output. Re-run with `--limit 5`: stderr `ranged corpus reads: 1120 GET(s), 293601280 byte(s)`, again no rows returned.
- `metrics/statpack.md` — CVSG-status cut, amicus-count cut, band table (committed file).
- `websearch` `web_search`: "Saadeh v. New Jersey State Bar Association 25-1002 Solicitor General brief summary reversal" — returned the supremecourt.gov link to petitioner's Dec. 8, 2026 supplemental brief (snippet: petitioner agrees summary reversal is appropriate), the Manhattan Institute amicus page, and three copies of the Appellate Division opinion. No disposition and no forecast surfaced.
- No CourtListener MCP calls.
