# Retrieval log

Corpus (`fedcourts`):
- `uv run fedcourts query --court scotus --docket-number 25-573` — returned the sibling petition (Trump v. Carroll, $5M verdict): denied 2026-06-29. stderr: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`.
- `uv run fedcourts query --court scotus --docket-number 26-142` — companion United States v. Carroll: pending, distribution_count 2, distributed for conference 2026-12-11. stderr: `ranged corpus reads: 1 GET(s), 262144 byte(s)`.
- `uv run fedcourts query --court scotus --disposition granted --era modern` — usage error (unknown era token); not re-issued.
- `uv run fedcourts query --help` — read the flag list.
- Read `metrics/statpack.md`: relist-count, CVSG, amicus-count cuts and the salience-band per-Term table.

Web search (`websearch` MCP), 3 calls:
1. "Supreme Court Trump v. Carroll certiorari $83.3 million presidential immunity petition conference relist" — background news on the petition and the stay of the mandate; one Dec 4 article noting the Dec 4 conference and that No. 25-573 was denied June 29, 2026.
2. "Supreme Court Trump Carroll $5 million verdict petition 25-573 certiorari order" — confirmed No. 25-573 cert denied June 29, 2026 without noted dissent, rehearing denied Aug 17, 2026.
3. "Supreme Court Carroll $83.3 million Trump petition December 7 2026 order list relisted justices" — nothing reporting a disposition of No. 26-141; previews only.

CourtListener MCP: not used.
