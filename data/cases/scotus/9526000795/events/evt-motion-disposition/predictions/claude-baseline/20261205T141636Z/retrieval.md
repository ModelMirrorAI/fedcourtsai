# Retrieval log

- Read committed `metrics/statpack.md`, "The interim docket (applications)" section and its applicant-class table (base rates).
- `uv run fedcourts query --court scotus --disposition denied --include-applications --limit 5` — returned 5 recently denied SCOTUS rows (unrelated matters); stderr: `ranged corpus reads: 6 GET(s), 1441792 byte(s)`.
- No CourtListener MCP calls. No web searches.
