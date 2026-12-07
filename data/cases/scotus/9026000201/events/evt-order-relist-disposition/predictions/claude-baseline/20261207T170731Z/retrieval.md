# Retrieval log

- `uv run fedcourts query --help` — read usage.
- `uv run fedcourts query --court scotus --citation "606 U.S. 656"` — stderr: `ranged corpus reads: 10 GET(s), 2621440 byte(s)`; returned no rows, with a `note:` that the citation column is sparsely filled (coverage gap). Not retried.
- `metrics/statpack.md` — read the relist-count, CVSG, amicus-count cuts and the sal-v10 segment band table.
- `websearch` `web_search`: "Oklahoma v. United States 25-1325 Horseracing Integrity and Safety Act certiorari Supreme Court" — 5 results: the federal respondents' brief in No. 25-1325 (supremecourt.gov), reports of the June 30, 2025 GVRs, a 2024 article on the stay of the Fifth Circuit mandate, and the 2024 SG opposition in No. 23-402. Nothing claimed a disposition of No. 26-201; no third-party forecast surfaced.
- No CourtListener MCP calls.
