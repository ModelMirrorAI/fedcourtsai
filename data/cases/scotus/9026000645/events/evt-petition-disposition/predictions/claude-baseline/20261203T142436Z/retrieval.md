# Retrieval log

- Read committed `metrics/statpack.md` (salience-band table, relist-count cut).
- `uv run fedcourts query --help` (usage only).
- `uv run fedcourts query --court scotus --docket-number 24-1180` — returned the *Thomas v. Humboldt County* row (denied 2025-10-14, distribution_count 3). stderr: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`.
- No CourtListener MCP calls and no web searches.
