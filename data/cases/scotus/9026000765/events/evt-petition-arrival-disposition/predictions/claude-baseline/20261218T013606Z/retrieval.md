# Retrieval

- `uv run fedcourts query --court scotus --disposition denied --era modern` — rejected: unknown era token `modern` (usage text returned, no rows).
- `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 5` — `ranged corpus reads: 23 GET(s), 6029312 byte(s)`; returned five granted OT2026 petitions (federal- and state-petitioner cases, unrelated to this one). Not used in the number.
- Read `metrics/statpack.md` (salience-band tables, originating-court cut).
- No CourtListener MCP calls and no web searches.
