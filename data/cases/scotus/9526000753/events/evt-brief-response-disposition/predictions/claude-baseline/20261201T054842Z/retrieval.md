# Retrieval log

Beyond the provisioned inputs:

- `metrics/statpack.md` — "The interim docket (applications)" section and "Substantive applications by applicant class" table (committed file, read locally).
- `uv run fedcourts query --help` — read usage.
- `uv run fedcourts query --court scotus --docket-number 26-76` — returned Jackson v. Florida, pending, capital, distribution_count 3, conference 2026-12-11. stderr: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
- `uv run fedcourts query --court scotus --docket-number 26-78` — returned Hunt v. Florida, pending, capital, distribution_count 2, conference 2026-12-11. stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`
- `uv run fedcourts query --court scotus --docket-number 26-6246` — returned the linked cert petition, Gonzalez v. Florida, filed 2026-11-29, no distribution, no disposition. stderr: `ranged corpus reads: 1 GET(s), 262144 byte(s)`
- One further `uv run fedcourts query ... --help` invocation whose output was discarded (no rows read).
- `uv run fedcourts query --court scotus --disposition denied --era 2020s --include-applications` — 20 most recent denied rows; among them two capital stay applications denied 2026-11-19 with their linked petitions (26A686 Overton v. Florida, 26A716 Dennes v. Texas). stderr: `ranged corpus reads: 10 GET(s), 2621440 byte(s)`

No CourtListener MCP calls, no web searches, and no visit to the Court's live docket page.
