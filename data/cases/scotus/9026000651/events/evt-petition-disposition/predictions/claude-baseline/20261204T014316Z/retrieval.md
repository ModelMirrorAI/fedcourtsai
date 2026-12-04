# Retrieval log

- `uv run fedcourts query --help` — read the flag surface.
- `uv run fedcourts query --court scotus --disposition granted --era modern --limit 5` — refused: unknown era token (usage text returned).
- `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 5` — 5 rows (recent granted SCOTUS dockets, e.g. Robinhood Markets v. Sodha; not topically related). stderr: `ranged corpus reads: 35 GET(s), 9175040 byte(s)`.
- `metrics/statpack.md` — salience-band table and the relist-count cut (paid scored segment).
- No CourtListener MCP calls and no web searches.
