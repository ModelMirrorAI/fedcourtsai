# Retrieval log

- `uv run fedcourts query --court scotus --disposition denied --include-applications --case-name "Rynn"` — refused with a usage error (`--case-name` is served only with `--merits-judgment`); no rows.
- `uv run fedcourts query --help` — read flags.
- `uv run fedcourts query --court scotus --disposition denied --era modern --include-applications --limit 5` — usage error (era value not accepted); no rows.
- `uv run fedcourts query --court scotus --disposition denied --include-applications --limit 5` — 5 rows of recently denied SCOTUS applications (mostly self-represented, zero amici). `ranged corpus reads: 6 GET(s), 1572864 byte(s)`.
- Read `metrics/statpack.md` (interim section, applicant-class table) and `metrics/statpack.json` (`interim.terms`).
- No CourtListener MCP calls, no web searches.
