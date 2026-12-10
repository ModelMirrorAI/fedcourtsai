# Retrieval log

- `uv run fedcourts query --court scotus --disposition granted --era modern` — usage error (unknown era token); printed the interface help.
- `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 5` — `ranged corpus reads: 39 GET(s), 10223616 byte(s)`; five granted priors returned, none on this question; not used in the number.
- Read `metrics/statpack.md` (relist-count cut and salience-band table) for base rates.
- No CourtListener MCP calls and no web searches.
