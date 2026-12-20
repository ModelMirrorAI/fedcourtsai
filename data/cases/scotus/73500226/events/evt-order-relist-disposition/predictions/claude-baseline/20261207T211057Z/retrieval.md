# Retrieval log

- Read `metrics/statpack.md` (relist-count cut, paid scored segment).
- `curl https://www.supremecourt.gov/RSS/Cases/JSON/26-199.json`, `.../26-201.json`, `.../25-1325.json` — the Court's own docket JSON for the two Fifth Circuit companion petitions and this case (forward mode). Returned docket entries; 26-199 and 26-201 both distributed for 12/4/2026 and redistributed Dec 7 for 12/11/2026; no dispositions.
- `uv run fedcourts query --court scotus --docket-number 26-199` — one row (companion petition metadata). stderr: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`.
- `uv run fedcourts query --court scotus --docket-number 26-201` — one row. stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`.
- `uv run fedcourts query --court scotus --disposition gvr --era modern` — refused as a usage error (`Unknown era 'modern'`); not retried.
- `uv run fedcourts query --help`.
- No CourtListener MCP calls and no web searches.
