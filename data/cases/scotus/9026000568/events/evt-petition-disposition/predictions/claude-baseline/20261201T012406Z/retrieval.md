# Retrieval log

- Read committed `metrics/statpack.md` (salience-band tables, relist-count cut).
- `uv run fedcourts query --court scotus --docket-number 26-104` — returned the row for *Rhoney v. Barbosa da Cunha* (granted 2026-10-01, CA2, federal petitioner, undecided). stderr: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`.
- `uv run fedcourts query --court scotus --disposition gvr --era modern` — failed with a usage error (`Unknown era 'modern'`); not retried, nothing returned.
- `uv run fedcourts query --help` — usage text only.
- Also read the pipeline case summary `data/cases/scotus/9026000568/summaries/2026-11-23.md` (a neutral description of the petition; contains no forecast).
- No CourtListener MCP calls and no web searches.
