# Retrieval log

- `uv run fedcourts query --help` — read the filter surface.
- `uv run fedcourts query --court scotus --disposition granted --era roberts --limit 5` — refused: usage error (`roberts` is not an era token).
- `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 5` — returned 5 recent granted SCOTUS rows, none bearing on this case. `ranged corpus reads: 39 GET(s), 10223616 byte(s)`.
- Read `metrics/statpack.md` (merits docket section and per-Justice merits votes section).
- No CourtListener MCP lookups and no web searches.
