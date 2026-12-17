# Retrieval log

- `uv run fedcourts query --help` — read the filter surface.
- `uv run fedcourts query --court scotus --docket-number 26-141` — returned the companion row (Trump v. Carroll, two distributions, no disposition recorded). stderr: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`.
- `uv run fedcourts query --court scotus --disposition granted --era modern --limit 5` — usage error (`Unknown era 'modern'`); not re-issued, since the merits anchor comes from the statpack.
- `metrics/statpack.md` — "The merits docket (granted cases)" and "Per-Justice merits votes" sections.
- websearch `web_search`: "Supreme Court grants certiorari United States v. Carroll Westfall Act Trump December 2026" — case-tracker pages and the petition; nothing on the outcome.
- websearch `web_search`: "Supreme Court agrees to hear Trump E. Jean Carroll $83 million Westfall Act case granted" — Bloomberg and NBC headlines of 16 Dec 2026 reporting the grant; background SCOTUSblog/CNN pieces from July.
- websearch `web_search`: "Supreme Court Carroll Trump December 16 2026 order granted Westfall Act petition immunity petition 26-141 held consolidated argument" — background pages only; did not establish what the Court did with No. 26-141.
- No CourtListener MCP calls.
