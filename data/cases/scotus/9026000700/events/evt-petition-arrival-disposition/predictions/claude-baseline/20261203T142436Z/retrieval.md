# Retrieval log

- Read `metrics/statpack.md` (salience band tables).
- `uv run fedcourts query --docket-number 25-1415` (and 26-43, 26-104) without `--court` — usage error, no rows.
- `uv run fedcourts query --court scotus --disposition gvr --era modern` — usage error (unknown era), no rows.
- `uv run fedcourts query --court scotus --docket-number 25-1415 --include-open` — `ranged corpus reads: 21 GET(s), 5505024 byte(s)`; Putra v. Lopez-Campos (CA6, government petition), distributed for 9/28/2026 conference, 1 distribution, no disposition.
- `uv run fedcourts query --court scotus --docket-number 26-43 --include-open` — `ranged corpus reads: 1 GET(s), 262144 byte(s)`; Buenrostro-Mendez v. Blanche (CA5), distributed for 9/28/2026, 1 distribution, no disposition.
- `uv run fedcourts query --court scotus --docket-number 26-104 --include-open` — `ranged corpus reads: 0 GET(s), 0 byte(s)`; Rhoney v. Barbosa da Cunha (CA2, government petition), cert granted 2026-10-01.
- Web search: "Supreme Court certiorari granted 1225(b)(2)(A) mandatory detention bond hearings Lopez-Campos Buenrostro-Mendez argument" — results reported the grant in No. 26-104 and the pending sibling petitions; no forecast of this case surfaced.
- Web fetch: supremecourt.gov docket page for No. 26-104 — confirmed "Petition GRANTED" Oct 1 2026; petitioner's merits brief filed Nov 30 2026; no argument date listed.
- No CourtListener MCP calls.
