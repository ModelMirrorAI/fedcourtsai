# Retrieval log

Corpus (fedcourts):
- `uv run fedcourts query --docket-number 25-238` and `--docket-number 25-566`: usage error (needs `--court`); no rows.
- `uv run fedcourts query --court scotus --disposition gvr --era roberts`: usage error (unknown era); no rows.
- `uv run fedcourts query --court scotus --docket-number 25-238 --include-open`: returned the Viramontes v. Cook County row (open). `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
- `uv run fedcourts query --court scotus --docket-number 25-566 --include-open`: returned the Grant v. Higgins row (open). `ranged corpus reads: 1 GET(s), 262144 byte(s)`
- `uv run fedcourts query --court scotus --disposition gvr --era 2020s --limit 5`: five recent GVR rows, read for shape only. `ranged corpus reads: 31 GET(s), 8126464 byte(s)`
- `uv run fedcourts query --help`.
- Read `metrics/statpack.md` salience-band tables.

Web:
- WebSearch "Viramontes v. Cook County Supreme Court oral argument AR-15 Grant v. Higgins": confirmed cert granted June 30, 2026, argument set December 2, 2026, Solicitor General supporting challengers, reported mootness dispute in Viramontes. Result titles only were used; no forecast of No. 26-541 surfaced.
- WebFetch of the Court's docket page for No. 26-541: same four entries as the snapshot, nothing later.

CourtListener MCP: not used.
