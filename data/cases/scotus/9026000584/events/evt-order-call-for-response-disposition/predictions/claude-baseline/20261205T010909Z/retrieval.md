# Retrieval log

- `uv run fedcourts query --help` (flag reference; no corpus read).
- `uv run fedcourts query --court scotus --docket-number 25-107` — stderr: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`. Returned Gilliam v. Gerregano (the prior petition on the same question, cited in this petition): denied 2025-12-08, distribution_count 2, no CVSG, five amicus filers listed.
- `metrics/statpack.md` — modern cert dispositions, relist/CVSG/amicus cuts, per-Term table, and the salience-band segment table (headed sal-v9).
- `curl https://www.supremecourt.gov/RSS/Cases/JSON/26-584.json` — the Court's live docket for this case (forward mode); same four entries as the snapshot, nothing after the Dec 1 response request.
- No CourtListener MCP calls and no web searches.
