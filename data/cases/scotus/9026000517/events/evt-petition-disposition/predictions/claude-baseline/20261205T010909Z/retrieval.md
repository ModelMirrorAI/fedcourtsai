# Retrieval log

- `uv run fedcourts query --help`: read the flags.
- `uv run fedcourts query --court scotus --disposition denied --era modern --limit 5`: usage error (`modern` is not an era value; eras are decades).
- `uv run fedcourts query --court scotus --disposition denied --era 2020s --limit 5`: `ranged corpus reads: 6 GET(s), 1441792 byte(s)`. Returned five denied priors (capital-case applications and a petition: Hasan v. Sergent; Gonzalez v. Florida; Gonzalez v. Comerford). Unrelated to this case; not used.
- `metrics/statpack.md`: read the `baseline` band row and the band-table caption.
- No CourtListener MCP calls and no web searches.
