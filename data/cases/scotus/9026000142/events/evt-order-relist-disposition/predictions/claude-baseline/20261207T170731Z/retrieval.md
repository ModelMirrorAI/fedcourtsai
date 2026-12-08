# Retrieval log

Corpus:
- `uv run fedcourts query --help`: read the interface.
- `uv run fedcourts query --court scotus --docket-number 25-573`: returned Trump v. Carroll (the $5M-verdict petition), disposition denied 2026-06-29. stderr: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`.
- `uv run fedcourts query --court scotus --disposition granted --era roberts`: usage error (unknown era token); not retried.
- `metrics/statpack.md`: relist-count, CVSG, amicus and salience-band tables.

Web search (`websearch` MCP), three calls:
1. "Supreme Court Trump Carroll petition Westfall Act United States v. Carroll 26-142 conference relist": case trackers and news restating the docket (petitions filed July 28, BIO Oct 30, Dec 4 conference); a note that No. 25-573 was denied June 29, 2026.
2. "Supreme Court denies Trump petition Carroll $5 million verdict certiorari 25-573": confirmed cert denied 2026-06-29 with no noted dissent, rehearing denied 2026-08-17.
3. "Supreme Court order list December 7 2026 Trump Carroll $83.3 million relist": previews of the Dec 4 conference only; nothing reporting a disposition of this petition. No forecast or stated odds of this case surfaced.

CourtListener MCP: not used.
