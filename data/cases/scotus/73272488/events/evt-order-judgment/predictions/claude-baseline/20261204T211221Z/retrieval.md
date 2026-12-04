# Retrieval log

- Read committed `metrics/statpack.md` (merits docket section; per-Justice merits votes section).
- `uv run fedcourts query --help` (usage only).
- `uv run fedcourts query --court scotus --disposition granted --limit 5` — stderr: `ranged corpus reads: 35 GET(s), 9043968 byte(s)`. Returned five recently granted SCOTUS dockets (this case's own row among them, plus Robinhood Markets v. Sodha, two Mullin matters, Goldman Sachs v. Brown); none bore on the question and none was used.
- No CourtListener MCP calls and no web searches.
