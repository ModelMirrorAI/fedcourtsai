# Retrieval log

Corpus (`fedcourts`):
- `uv run fedcourts query --help` — read the flags.
- `uv run fedcourts query --court scotus --docket-number 25-966` (run twice) — `ranged corpus reads: 21 GET(s), 5505024 byte(s)` on the first run. Returned *Department of Labor v. Sun Valley Orchards*: cert granted 2026-04-27, 2 distributions, undecided.
- `uv run fedcourts query --court scotus --docket-number 25-406` (run twice) — `ranged corpus reads: 1 GET(s), 262144 byte(s)` on the first run. Returned *FCC v. AT&T*: granted 2026-01-09, `merits_decided` 2026-06-04, `merits_judgment` reversed.
- `uv run fedcourts query --court scotus --disposition gvr --era roberts --limit 5` — refused: unknown era token (usage error). Not retried.

Base rates: `metrics/statpack.md` (salience-band table, relist-count, amicus-count and originating-court cuts).

CourtListener MCP: no calls. Web: no searches.
