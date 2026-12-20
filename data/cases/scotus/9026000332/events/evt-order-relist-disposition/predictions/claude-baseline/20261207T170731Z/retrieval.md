# Retrieval log

Web search (`websearch` MCP):
1. `Oklahoma v. United States 25-1325 Horseracing Integrity and Safety Act certiorari Supreme Court` — background on the 2025 GVRs and a link to the government's opposition memorandum (already provisioned). No disposition of this petition.
2. `Supreme Court HISA petitions relisted Fifth Circuit enforcement private nondelegation FTC v. National Horsemen's 26-201` — commentary on the June 2026 Fifth Circuit decision and the Gulf Coast response in Nos. 26-199/26-201. No disposition, no forecast.

Corpus (`uv run fedcourts ...`):
1. `query --help` — usage.
2. `query --court scotus --era modern --disposition granted --limit 5` — refused: unknown era `modern`.
3. `query --court scotus --docket-number 25-1325 --include-open --limit 3` — `ranged corpus reads: 21 GET(s), 5505024 byte(s)`; Oklahoma v. United States, open, distribution count 2, conference 12/4/2026.
4. `query --court scotus --docket-number 24-475 --include-open --limit 3` — `ranged corpus reads: 1 GET(s), 262144 byte(s)`; Braidwood cross-petition, cert denied 2025-01-13.
5. `query --court scotus --docket-number 24-433 --include-open --limit 3` — `ranged corpus reads: 0 GET(s), 0 byte(s)`; the Authority's earlier petition (row returned, details not read).
6. `query --court scotus --docket-number 24-489 --include-open --limit 3` — `ranged corpus reads: 0 GET(s), 0 byte(s)`; Gulf Coast's earlier cross-petition, disposition `gvr`, 2025-06-30, distribution count 3.
7. Lookups 3 and 6 repeated with `--limit 1` to print the status fields (stderr not captured).

Base rates: `metrics/statpack.md` (relist-count cut, CVSG cut, salience band table).

No CourtListener MCP calls. Also read `summaries/2026-11-08.md` in the case directory (a pipeline summary of the pre-relist docket; no forecast in it).
