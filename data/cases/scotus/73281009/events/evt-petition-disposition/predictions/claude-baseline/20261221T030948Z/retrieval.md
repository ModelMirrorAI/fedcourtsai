# Retrieval log

- `uv run fedcourts query --help` — read the interface.
- `uv run fedcourts query --court scotus --disposition granted --era modern --limit 5` — refused: unknown era token (usage text returned).
- `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 4` — returned four recent granted SCOTUS rows (Dep't of the Interior v. Shoshone-Bannock Tribes; J.R. Simplot v. Shoshone-Bannock Tribes; United States v. Carroll; Davenport v. Ass'n of N.J. Rifle & Pistol Clubs); none bears on this case, not used. stderr: `ranged corpus reads: 6 GET(s), 1572864 byte(s)`.
- `metrics/statpack.md` — CVSG-status cut, relist-count cut, salience-band table (sal-v10).
- `websearch` `web_search`: "Baxter v. Philadelphia Board of Elections Pennsylvania Supreme Court decision mail ballot date requirement Free and Equal Elections Clause" — 5 results; the useful one was a snippet of Pennsylvania's own post-CVSG supplemental brief on this docket (supremecourt.gov, filed 2026-12-16) indicating Baxter was still pending and could affect review. No result claimed a disposition of this petition, and no third-party forecast surfaced.
- No CourtListener MCP lookups.
