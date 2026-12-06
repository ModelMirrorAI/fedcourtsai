# Retrieval log

- Read `metrics/statpack.md`, "The interim docket (applications)" section and its applicant-class table (base rates).
- `uv run fedcourts query --court scotus --docket-number 26A785` — returned the earlier application's row (denied 2026-12-04, referred to the Court, response filed 2026-12-03). stderr: `ranged corpus reads: 21 GET(s), 5373952 byte(s)`.
- `uv run fedcourts query --court scotus --docket-number 26-6325` — no row for the linked petition. stderr: `ranged corpus reads: 747 GET(s), 195690496 byte(s)`.
- `uv run fedcourts query --court scotus --disposition granted --era modern --include-applications --limit 5` — rejected as a usage error (`modern` is not an era token); not re-issued.
- `uv run fedcourts query --help` — read the interface.
- WebFetch of the Court's docket page for No. 26A785 (the earlier, separate application; supremecourt.gov) — showed application Dec 2, response and reply Dec 3, referral and denial Dec 4, no dissent noted.
- No CourtListener MCP calls. No web search. I did not open the live docket page for No. 26A800.
