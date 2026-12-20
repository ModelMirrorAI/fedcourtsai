# Retrieval log

- `metrics/statpack.md` — read the relist-count, CVSG-status, salience-band and per-Term "Segment base rate by salience band (sal-v10)" sections.
- `uv run fedcourts query --help` — read the interface.
- `uv run fedcourts query --court scotus --era modern --disposition granted --limit 5` — rejected: unknown era `modern` (usage error, no rows).
- `uv run fedcourts query --docket-number 25-1349 --include-open` — rejected: `--docket-number` needs `--court` (usage error, no rows). Not retried.
- `uv run fedcourts query --court scotus --era 2020s --disposition gvr --limit 3` — returned three recent GVRs in federal criminal cases (Anthony, Hackney, Jackson v. United States); not relevant to this case beyond confirming the GVR label's shape. stderr: `ranged corpus reads: 29 GET(s), 7602176 byte(s)`.
- `websearch` `web_search`: "Marschner v. Marschner Supreme Court certiorari granted USFSPA indemnification 25-1349" — 5 results (an amicus press release, Ballotpedia, a LinkedIn article, the Marschner petition PDF, the NAAG Supreme Court Report). Confirmed cert was granted in No. 25-1349 on October 1, 2026, the question presented, and a reported argument date of January 19, 2027. Nothing about this case's own disposition and no forecast of it surfaced.
- No CourtListener MCP calls.
