# Retrieval log

- `uv run fedcourts query --help` (usage text).
- `uv run fedcourts query --court scotus --disposition granted --era modern`: refused, unknown era token; printed the interface description.
- `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 8`: returned 8 granted rows; stderr `ranged corpus reads: 41 GET(s), 10682368 byte(s)`. Generic priors, not used in the number.
- Read `metrics/statpack.md` (relist-count, CVSG and amicus cuts).
- Read repository source (`src/fedcourtsai/pipeline/cert_signals.py`, `src/fedcourtsai/schemas.py`) to confirm how a direct appeal's dispositions map to labels.
- No CourtListener MCP calls and no web searches.
