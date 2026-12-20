# Retrieval log

- Read `metrics/statpack.md` (salience band table, relist-count cut, originating-court cut; no CAAF row).
- `uv run fedcourts query --help`: usage text.
- `uv run fedcourts query --court scotus --docket-number "25-"`: a malformed number from my own shell extraction; no row. `ranged corpus reads: 768 GET(s), 201326592 byte(s)`.
- `uv run fedcourts query --court scotus --docket-number 25-6623`: returned the row for *Hamed Kian v. Florida* (counsel and amicus list read; output truncated before the disposition fields). `ranged corpus reads: 18 GET(s), 4718592 byte(s)`.
- `uv run fedcourts query --court scotus --disposition granted --era modern --limit 3`: refused, `modern` is not an era token.
- `uv run fedcourts query --court scotus --disposition gvr --era 2020s --limit 3`: three recent GVR rows (*Allen v. Caster*, *Anthony v. United States*, *Hackney v. United States*); general context only, not relied on. `ranged corpus reads: 4 GET(s), 1048576 byte(s)`.

No CourtListener MCP call and no web search.
