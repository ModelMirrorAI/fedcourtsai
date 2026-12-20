# Retrieval log

- `curl https://www.supremecourt.gov/RSS/Cases/JSON/26-304.json` — live docket of United States v. Jackson (CA9), the same-question petition: BIO 2 Nov, reply 17 Nov, distributed for 12/4/2026, redistributed 7 Dec for 12/11/2026. No disposition.
- `curl https://www.supremecourt.gov/RSS/Cases/JSON/26-348.json` — this case's live docket; identical to the provisioned snapshot. No disposition.
- `ls data/cases/scotus/9026000304/` — directory listing only (events/, summaries/); nothing opened.
- `metrics/statpack.md` — relist-count cut (paid scored segment) and the sal-v10 band table.
- `uv run fedcourts query --help`
- `uv run fedcourts query --court scotus --disposition gvr --limit 5` — stderr: `ranged corpus reads: 35 GET(s), 9109504 byte(s)`. Returned five recent GVR rows (four criminal petitions against the United States, one civil); not informative for this case.
- No CourtListener MCP calls and no web searches.
