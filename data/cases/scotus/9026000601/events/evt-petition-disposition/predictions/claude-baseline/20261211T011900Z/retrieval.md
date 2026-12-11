# Retrieval log

- `uv run fedcourts query --help` — read the interface.
- `uv run fedcourts query --court scotus --disposition granted --era modern` — rejected: unknown era token; no rows.
- `uv run fedcourts query --court scotus --disposition denied --era 2020s` — returned recent denied SCOTUS rows (generic priors, none on point); the `ranged corpus reads` stderr line was not captured in my truncated output.
- `metrics/statpack.md` — "Cert petitions by relist count (paid scored segment)" cut (relist 0: granted 1.3%, gvr 0.5%, n=10,328 resolved).
- No CourtListener MCP lookups and no web searches.
