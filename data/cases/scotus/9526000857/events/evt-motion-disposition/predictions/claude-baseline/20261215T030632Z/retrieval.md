# Retrieval log

- `metrics/statpack.md` (committed), section "The interim docket (applications)" and its applicant-class table.
- `uv run fedcourts query --help`.
- `uv run fedcourts query --court scotus --disposition denied --era roberts --include-applications --limit 8`: usage error (`roberts` is not an era token); nothing returned.
- `uv run fedcourts query --court scotus --disposition denied --era 2020s --include-applications --limit 6`: stderr `ranged corpus reads: 6 GET(s), 1572864 byte(s)`; six denied rows (cert petitions, e.g. Brumley v. Roake, Nguyen v. Louisiana), none comparable to this application.
- No CourtListener MCP lookups and no web searches.
