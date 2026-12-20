# Retrieval log

- Read `metrics/statpack.md` (merits docket section; per-Justice merits votes section).
- `uv run fedcourts query --help` (usage text).
- `uv run fedcourts query --court scotus --docket-number 26-304` — returned one row: United States v. Devonte Devon Jackson, et al., from ca9, `disposition: granted`, `date_cert_granted: 2026-12-11`, no merits fields. stderr: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`.
- `uv run fedcourts query --court scotus --citation "580 U.S. 288"` — no rows; printed the coverage-gap note for the citations filter. stderr: `ranged corpus reads: 9 GET(s), 2359296 byte(s)`.
- `uv run fedcourts query --court scotus --disposition granted --era modern` — refused: unknown era `modern`. Not retried.
- No CourtListener MCP calls and no web searches.
