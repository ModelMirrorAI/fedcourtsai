# Retrieval log

- `uv run fedcourts query --help`: read the filter surface.
- `uv run fedcourts query --court scotus --disposition granted --era roberts --limit 5`: usage error (`roberts` is not an era token); nothing returned.
- `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 5`: `ranged corpus reads: 23 GET(s), 6029312 byte(s)`. Returned five recent granted dockets, including this case and its companion 26-96; I read only the truncated captions and used none of it in the forecast.
- `metrics/statpack.md`: merits-docket section and per-Justice votes section (base rates).
- No CourtListener MCP lookups. No web searches.
