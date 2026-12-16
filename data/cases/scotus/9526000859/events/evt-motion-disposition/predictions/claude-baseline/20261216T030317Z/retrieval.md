# Retrieval log

- Read `metrics/statpack.md`, section "The interim docket (applications)" and its applicant-class table.
- `uv run fedcourts query --court scotus --docket-number 26-5900` — returned the linked cert petition's row (pending, distributed once for the 2027-01-08 conference, no response requested). stderr: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`.
- `uv run fedcourts query --court scotus --disposition denied --era roberts --limit 3` — refused as a usage error (`roberts` is not an era token); returned no rows. Not retried.
- No CourtListener MCP calls and no web searches.
