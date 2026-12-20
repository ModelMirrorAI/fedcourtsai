# Retrieval log

- `uv run fedcourts query --court scotus --disposition granted --era roberts` — usage error (unknown era); no rows.
- `uv run fedcourts query --help` — read the interface.
- `uv run fedcourts query --docket-number 25-1349 --include-open` — usage error (needs `--court`); no rows.
- `uv run fedcourts query --court scotus --disposition gvr --era 2020s --limit 5` — `ranged corpus reads: 36 GET(s), 9371648 byte(s)`; five recent GVR rows (four criminal v. United States, one civil), unrelated; not used.
- `uv run fedcourts query --court scotus --docket-number 25-1349 --include-open` — `ranged corpus reads: 17 GET(s), 4456448 byte(s)`; Marschner v. Marschner, from the Supreme Court of North Dakota, `date_cert_granted` 2026-10-01, distributed once. Used: confirms the grant the supplemental brief reports.
- `metrics/statpack.md` — salience-band table (sal-v10) and relist-count cut.
- websearch `web_search`: "Marschner v. Marschner 25-1349 Supreme Court certiorari granted USFSPA indemnification" — five results (general USFSPA commentary; one social-media post noting the former spouse sought Supreme Court review after the North Dakota ruling). No forecast of either case surfaced; nothing used beyond background.
- No CourtListener MCP calls.
