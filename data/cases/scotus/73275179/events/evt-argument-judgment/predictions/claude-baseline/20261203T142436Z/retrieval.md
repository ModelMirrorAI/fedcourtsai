# Retrieval log

Beyond the provisioned inputs:

1. `metrics/statpack.md` — "The merits docket (granted cases)" and "Per-Justice merits votes" sections (committed file).
2. `uv run fedcourts query --help` — usage.
3. `uv run fedcourts query --court scotus --era roberts --disposition reversed --limit 5` — refused: `Unknown disposition 'reversed'` (the filter takes cert dispositions only), followed by the usage text. Run twice (the second time to record this message); no rows, nothing used.
4. `uv run fedcourts query --court scotus --disposition granted --limit 5` — stderr: `ranged corpus reads: 35 GET(s), 9175040 byte(s)`. Five unrelated recent granted dockets; not used in the forecast.
5. WebFetch `https://www.supremecourt.gov/search.aspx?filename=/docket/docketfiles/html/public/25-238.html` — the Court's live docket for this case, entries from 29 Oct 2026 on, to get the links to the mootness filings. Entries matched the snapshot; no disposition shown.
6. `curl` of two PDFs from supremecourt.gov, read with `uv run fedcourts pdf-text`: Cook County's Suggestion of Mootness (5 Nov 2026) and petitioners' Response (11 Nov 2026). Read the introduction and opening argument of each.

No CourtListener MCP calls. No web searches. No forecast of this case by anyone else was sought or encountered.
