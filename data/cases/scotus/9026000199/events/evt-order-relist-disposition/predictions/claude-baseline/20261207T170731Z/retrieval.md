# Retrieval log

- `uv run fedcourts query --court scotus --disposition granted --era modern` — usage error (unknown era); no rows.
- `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 3` — `ranged corpus reads: 37 GET(s), 9633792 byte(s)`; three recent granted priors (Abrams v. United States; Robinhood Markets v. Sodha; Mullin v. RAICES), used only as a sanity check on the grant population.
- `uv run fedcourts query --docket-number 25-1325 --include-open` — usage error (needs `--court`).
- `uv run fedcourts query --court scotus --docket-number 25-1325 --include-open` — `ranged corpus reads: 17 GET(s), 4456448 byte(s)`; Oklahoma v. United States, pending, distribution_count 2, no disposition.
- `metrics/statpack.md` — relist-count cut (paid scored segment).
- `websearch.web_search`: "Oklahoma v. United States 25-1325 Horseracing Integrity and Safety Act certiorari Supreme Court" — returned the SG's response brief in 25-1325, coverage of the June 2025 GVR and the October 2024 stay, and an older SG brief in No. 23-402. Nothing on this petition's disposition; no forecasts.
- No CourtListener MCP calls.
