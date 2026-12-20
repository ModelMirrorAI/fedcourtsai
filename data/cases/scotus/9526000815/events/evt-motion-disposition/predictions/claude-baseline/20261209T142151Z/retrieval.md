# Retrieval log

- `metrics/statpack.md` and `metrics/statpack.json` — the interim-docket section and applicant-class table (committed base rates).
- `uv run fedcourts query --help` — usage.
- `uv run fedcourts query --court scotus --docket-number 26-6349` — the linked cert petition's row: docketed 2026-12-08, capital, from CA11 No. 26-14376, no distribution, no disposition. stderr: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`.
- `uv run fedcourts query --court scotus --era modern --disposition granted --include-applications --limit 5` — usage error (unknown era token); no rows.
- `uv run fedcourts query --court scotus --era 2020s --disposition granted --include-applications --limit 5` — five granted time-extension applications from Dec 2026; not useful. stderr: `ranged corpus reads: 28 GET(s), 7340032 byte(s)`.
- CourtListener MCP `search` (opinions, q="Willie Seth Crain", newest first) — 7 results, all 2019 or earlier (CA11 2019 on counsel motion; SCOTUS 2019 cert denial in No. 18-6882 with a Sotomayor dissent; Florida Supreme Court 2018, 2011, 2004). Nothing on the 2026 proceedings.
- No web searches.
