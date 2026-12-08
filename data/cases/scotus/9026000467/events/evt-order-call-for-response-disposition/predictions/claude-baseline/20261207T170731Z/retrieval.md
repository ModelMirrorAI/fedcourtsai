# Retrieval log

- Read committed `metrics/statpack.md` ("Segment base rate by salience band (sal-v10)" table; grep for a call-for-response cut — none exists).
- `uv run fedcourts query --help` — usage text.
- `uv run fedcourts query --court scotus --disposition granted --era modern --limit 5` (run twice) — rejected: unknown era `modern`; printed usage. No transfer line.
- `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 5` — 5 generic granted priors (not arbitration-specific); stderr: `ranged corpus reads: 39 GET(s), 10158080 byte(s)`. Did not move the forecast.
- No CourtListener MCP calls, no web searches.
