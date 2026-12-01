# Retrieval log

- Read committed `metrics/statpack.md`, "The interim docket (applications)" section and its applicant-class table.
- `uv run fedcourts query --court scotus --disposition granted --era modern --limit 5` — usage error (printed help; `modern` not accepted as passed). No rows.
- `uv run fedcourts query --court scotus --disposition denied --include-applications --limit 5` — returned 5 rows (recent denied applications/petitions, two capital). stderr: `ranged corpus reads: 4 GET(s), 1048576 byte(s)`.
- No CourtListener MCP calls. No web searches. No fetch of the live docket.
