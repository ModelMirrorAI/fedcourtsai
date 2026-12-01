# Retrieval log

- `metrics/statpack.md` — read "The interim docket (applications)" and its "Substantive applications by applicant class" table.
- `uv run fedcourts query --help` — usage text.
- `uv run fedcourts query --court scotus --docket-number 26A753` — companion application row (Gonzalez v. Florida, capital, filed 2026-11-29, response filed 2026-11-30, no disposition, not referred). stderr: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`.
- `uv run fedcourts query --court scotus --disposition granted --era modern --include-applications --limit 5` — rejected: unknown era `modern` (usage text returned, no rows). Not retried.
- No CourtListener MCP calls and no web searches.
