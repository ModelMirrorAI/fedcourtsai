# Retrieval log

- Read `metrics/statpack.md` (relist-count, CVSG, amicus cuts; salience-band table).
- `uv run fedcourts query --court scotus --disposition summary-reversal --limit 8` — returned no rows. stderr: `ranged corpus reads: 1151 GET(s), 301596672 byte(s)`.
- `uv run fedcourts query --court scotus --disposition gvr --era modern --limit 6` — rejected (unknown era token `modern`); usage text printed, no rows, no transfer line.
- `websearch` `web_search`: "King v. Villegas en banc Ninth Circuit Heck nolo contendere November 2026" — returned the Justia summary and Ninth Circuit PDF snippet of the en banc opinion (filed Nov. 24, 2026; reverses, does not reach Rule 410; dissent by Judge Collins), plus links to filings on this docket (amicus brief, supplemental brief, extension application). Used only to confirm the supplemental brief's description of King. Nothing about this petition's disposition, and no third-party forecast, surfaced.
- No CourtListener MCP calls.
