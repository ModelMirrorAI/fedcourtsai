# Retrieval log

- `uv run fedcourts query --help`: read the interface.
- `uv run fedcourts query --court scotus --disposition reversed --era roberts`: refused (unknown disposition and era labels); printed the valid vocabularies.
- `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 8`: stderr `ranged corpus reads: 24 GET(s), 6291456 byte(s)`. Returned eight granted dockets, all recent and pending (this case, its companion 26-109, and six unrelated). Not used in the forecast.
- `metrics/statpack.md`: merits-docket section and per-Justice votes section (committed file).
- No CourtListener MCP calls. No web searches.
