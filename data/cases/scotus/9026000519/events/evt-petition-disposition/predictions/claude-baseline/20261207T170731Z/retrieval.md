# Retrieval log

- Read committed `metrics/statpack.md` (salience-band tables, sal-v10).
- `uv run fedcourts query --help` — usage text.
- `uv run fedcourts query --court scotus --disposition granted --era roberts` — rejected: unknown era (usage error listing the vocabulary).
- `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 5` — `ranged corpus reads: 39 GET(s), 10158080 byte(s)`; five recent granted rows, none related to this question; not used.
- `uv run fedcourts query --court scotus --docket-number 15-1194` (Packingham v. North Carolina, cited in the petition) — `ranged corpus reads: 765 GET(s), 200474624 byte(s)`; returned a sparse row with no disposition fields; not used.
- No CourtListener MCP calls and no web searches.
