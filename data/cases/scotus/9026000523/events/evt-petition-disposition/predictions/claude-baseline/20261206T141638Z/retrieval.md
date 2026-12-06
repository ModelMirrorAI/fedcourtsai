# Retrieval log

- `uv run fedcourts query --help` — read flags.
- `uv run fedcourts query --court scotus --disposition denied --era modern --limit 5` — usage error (bad `--era` value); no rows.
- `uv run fedcourts query --court scotus --disposition denied --limit 5` — `ranged corpus reads: 6 GET(s), 1507328 byte(s)`; returned recent capital-case denials (Hasan v. Sergent, Gonzalez v. Florida), not useful comparators.
- `metrics/statpack.md` — grepped the baseline band row (n=11,530: denied 97.3%, dismissed 1.3%, granted 0.8%, gvr 0.6%).
- No CourtListener MCP calls and no web searches.
