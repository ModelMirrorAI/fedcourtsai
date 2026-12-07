# Retrieval log

- `websearch.web_search`: "Kian v. Florida 25-6623 certiorari granted twelve-person jury Supreme Court" — 8 results (Wikipedia, SCOTUSblog, a case tracker, Kian reply brief, Florida BIO in No. 26-5990, Cato blog, a Florida 3d DCA opinion, NACDL amicus). Confirmed cert granted in Kian on 15 June 2026 and argument set for 13 Jan 2027. No disposition of this case and no forecast of it surfaced.
- `uv run fedcourts query --help` — usage text.
- `uv run fedcourts query --court scotus --disposition gvr --era modern` — refused: unknown era token.
- `uv run fedcourts query --court scotus --docket-number 25-6623 --include-open` — returned the Kian row (case scotus/73282277). `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
- `uv run fedcourts query --court scotus --disposition gvr --era 2020s --limit 5` — five recent GVR rows (mostly federal criminal), not specifically informative. `ranged corpus reads: 32 GET(s), 8323072 byte(s)`
- Read `metrics/statpack.md` (salience band tables, originating-court cut).
- No CourtListener MCP calls.
