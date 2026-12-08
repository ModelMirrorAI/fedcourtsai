# Retrieval log

- Read `metrics/statpack.md` (salience band table, relist cut, originating-court cut).
- `uv run fedcourts query --help`
- `uv run fedcourts query --court scotus --docket-number 22-601` — returned Lake v. NextEra row (CVSG 2023-03-06, cert denied 2023-12-11). stderr: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
- `uv run fedcourts query --court scotus --docket-number 24-1027` — returned Invenergy Thermal v. Sixkiller row (denied 2025-10-06, distribution_count 2). stderr: `ranged corpus reads: 1 GET(s), 262144 byte(s)`
- `uv run fedcourts query --court scotus --docket-number 26-318` — returned this docket's own row, open, one distribution, nothing beyond the snapshot. stderr: `ranged corpus reads: 1 GET(s), 262144 byte(s)`
- `websearch` `web_search`: "PacifiCorp v. Sixkiller Supreme Court certiorari Tracy dormant Commerce Clause Climate Commitment Act" — climate litigation database entries (response requested Oct. 27, 2026; Invenergy denial), a case-tracker page for 26-318 (status "petition pending", no forecast in the snippet), Justia listing of the Ninth Circuit opinion. Nothing claiming a disposition.
- `websearch` `web_search`: "Energy Michigan v. Michigan Public Service Commission Sixth Circuit Tracy certiorari petition Supreme Court" — snippet of the Invenergy cert reply discussing how Washington distinguished Energy Michigan; Sixth Circuit opinion PDF listing; news on the Sixth Circuit ruling.
- No CourtListener MCP calls.
