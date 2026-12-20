# Retrieval log

- `metrics/statpack.md` (committed): relist-count, CVSG, amicus-count cuts and the salience-band per-Term table.
- `uv run fedcourts query --help` (interface check).
- `uv run fedcourts query --court scotus --disposition granted --era modern` -> usage error (unknown era token); nothing returned.
- `uv run fedcourts query --court scotus --disposition granted --era 2020s` -> `ranged corpus reads: 45 GET(s), 11730944 byte(s)`; returned recent granted SCOTUS rows (general priors, none on personal jurisdiction; not relied on).
- No CourtListener MCP calls and no web searches.
