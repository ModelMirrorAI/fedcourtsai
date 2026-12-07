# Retrieval log

- Read `metrics/statpack.md` (relist-count and amicus-count cuts, paid scored segment).
- `uv run fedcourts query --help` (usage).
- `uv run fedcourts query --court scotus --docket-number 26-96` — returned the companion docket's row (open; SG petitioner). stderr: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`. I read only the head of the row; it added nothing beyond the staged `record/related/26-96.json`.
- `uv run fedcourts query --court scotus --disposition granted --era modern` — refused: unknown era `modern` (usage error). Not re-issued.
- No CourtListener MCP lookups and no web searches.
