# Retrieval log

- Read `metrics/statpack.md`, "The interim docket (applications)" section and its applicant-class table (base rates).
- `uv run fedcourts query --court scotus --disposition denied --include-applications` (run twice to separate stdout from stderr) — returned recent denied SCOTUS application rows (first: 26A859, Gupta v. Walt Disney Co., pro se substantive application, denied 2026-12-22, no response requested, not referred). stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`.
- No CourtListener call: the forecast does not lean on any precedent, lower-court opinion or claimed split that needed reading; the application and base rates answer it.
- No web search.
