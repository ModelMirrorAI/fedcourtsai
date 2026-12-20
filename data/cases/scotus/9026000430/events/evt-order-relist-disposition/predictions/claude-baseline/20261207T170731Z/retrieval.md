# Retrieval log

- `uv run fedcourts query --help` — read the interface.
- `uv run fedcourts query --docket-number 25-1325` — refused (needs `--court`).
- `uv run fedcourts query --court scotus --disposition granted --era roberts` — refused (unknown era token).
- `uv run fedcourts query --court scotus --docket-number 25-1325 --include-open` — `ranged corpus reads: 21 GET(s), 5505024 byte(s)`. Returned Oklahoma v. United States (CA6), open, distribution_count 2, distributed for conference 2026-12-04.
- `uv run fedcourts query --court scotus --disposition gvr --era 2020s --limit 4` — `ranged corpus reads: 28 GET(s), 7274496 byte(s)`. Four unrelated GVR rows; not used.
- `metrics/statpack.md` — relist-count cut and sal-v10 band table.
- websearch `web_search`: "Oklahoma v. United States 25-1325 Horseracing Integrity and Safety Act certiorari Supreme Court" — returned 2024–2025 coverage of the earlier round (the June 2025 GVRs) and the SG's opposition memo on this docket; nothing about this petition's disposition and no forecast.
- No CourtListener MCP calls.
