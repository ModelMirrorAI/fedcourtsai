# Retrieval log

Beyond the provisioned inputs:

1. `uv run fedcourts query --help` — read the filter surface.
2. `uv run fedcourts query --court scotus --docket-number 25-627` — *Macy's Inc. v. NLRB*: denied 2026-06-15, distribution_count 2, no CVSG. stderr: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`.
3. `uv run fedcourts query --court scotus --docket-number 25-1192` — *PG Publishing Co. v. NLRB*: denied 2026-10-05, distribution_count 1, no CVSG. stderr: `ranged corpus reads: 1 GET(s), 262144 byte(s)`.
4. `metrics/statpack.md` — relist-count, CVSG-status and amicus-count cuts (paid scored segment).

No CourtListener MCP calls and no web searches were made.
