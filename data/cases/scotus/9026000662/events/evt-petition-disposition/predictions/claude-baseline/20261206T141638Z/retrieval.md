# Retrieval log

- Read `metrics/statpack.md` (originating-circuit, relist-count, CVSG, amicus-count cuts; salience band table).
- `uv run fedcourts query --help` — usage text.
- `uv run fedcourts query --court scotus --era modern --disposition granted --limit 5` — usage error (`modern` is not an era token); no rows.
- `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 5` — `ranged corpus reads: 6 GET(s), 1507328 byte(s)`; five recent capital-case rows, nothing relevant.
- `uv run fedcourts query --court scotus --docket-number 22-631` — `ranged corpus reads: 21 GET(s), 5505024 byte(s)`; returned the earlier Highland Capital Management v. NexPoint Advisors row (a different, prior petition from the same bankruptcy); I read only the caption and counsel fields of the truncated output and did not rely on it.
- No CourtListener MCP calls and no web searches.
