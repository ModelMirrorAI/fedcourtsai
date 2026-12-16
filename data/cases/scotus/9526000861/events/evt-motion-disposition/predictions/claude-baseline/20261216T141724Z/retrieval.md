# Retrieval log

- Read `metrics/statpack.md`, "The interim docket (applications)" section and its applicant-class table (base rates).
- `uv run fedcourts query --court scotus --disposition denied --era modern --include-applications` — usage error (`modern` is not an era token); no rows.
- `uv run fedcourts query --court scotus --disposition denied --era 2020s --include-applications` — returned generic denied SCOTUS rows (cert petitions and one substantive application); none comparable enough to move the forecast. stderr: `ranged corpus reads: 12 GET(s), 3145728 byte(s)`
- No CourtListener MCP calls and no web searches.
