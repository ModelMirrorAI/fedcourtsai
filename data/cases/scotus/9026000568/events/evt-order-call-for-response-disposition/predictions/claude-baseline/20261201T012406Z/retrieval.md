# Retrieval log

- `uv run fedcourts paths --court scotus --docket 9026000568 --event evt-order-call-for-response-disposition --role predictor` — resolved paths.
- `uv run fedcourts query --help` — read the flags.
- `uv run fedcourts query --court scotus --docket-number 26-104` — returned the lead case's row (Rhoney v. Barbosa da Cunha, from CA2, granted 2026-10-01, one distribution, undecided). stderr: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`.
- `uv run fedcourts query --court scotus --disposition gvr --era 2020s` — 20 recent GVR rows, read for shape only (captions and distribution counts); none used specifically. stderr: `ranged corpus reads: 47 GET(s), 12320768 byte(s)`.
- `metrics/statpack.md` — relist-count, CVSG-status and salience-band tables (sal-v9).

No CourtListener MCP call and no web search was made.
