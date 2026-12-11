# Retrieval log

- `uv run fedcourts query --help` — read the interface.
- `uv run fedcourts query --court scotus --disposition granted --era roberts` — usage error (era must be a decade token); nothing returned.
- `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 5` — `ranged corpus reads: 34 GET(s), 8716288 byte(s)`; returned five recent grants (this docket, 26-199, and three unrelated ones); no use beyond confirming the companion's row.
- `uv run fedcourts query --docket-number 25-1325 --include-open` — usage error (needs `--court`); not retried.
- `metrics/statpack.md` — merits docket section and per-Justice votes section.
- CourtListener MCP `search` (opinions, scotus, "Consumers' Research" "private nondelegation", filed after 2025-06-01) — returned FCC v. Consumers' Research, 606 U.S. 656 (2025), with the writings' authors (Kagan majority; Kavanaugh and Jackson concurrences; Gorsuch dissent joined by Thomas and Alito).
- No web searches.
