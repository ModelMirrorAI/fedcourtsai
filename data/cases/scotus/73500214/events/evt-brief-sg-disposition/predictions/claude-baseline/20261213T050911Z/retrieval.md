# Retrieval log

- Read `metrics/statpack.md` (CVSG-status cut, salience band table heading) for base rates.
- `uv run fedcourts query --help` — usage text.
- `uv run fedcourts query --court scotus --docket-number 25-1004` — returned Citizens Bank, N.A. v. Conti (cert denied 2026-04-20; companion named in the SG brief). stderr: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`.
- `uv run fedcourts query --court scotus --disposition granted --era modern` — refused (unknown era token); no rows.
- `uv run fedcourts query --court scotus --disposition granted --era 2020s` — returned recent granted petitions (general context only, not used for the number). stderr: `ranged corpus reads: 45 GET(s), 11599872 byte(s)`.
- No CourtListener MCP calls and no web searches.
