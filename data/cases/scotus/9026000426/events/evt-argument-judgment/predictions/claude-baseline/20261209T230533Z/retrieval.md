# Retrieval log

- `uv run fedcourts query --help` — read the interface.
- `uv run fedcourts query --court scotus --era modern --disposition reversed --limit 5` — refused (unknown disposition `reversed`; usage printed).
- `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 5` — 5 rows (unrelated granted dockets); stderr: `ranged corpus reads: 39 GET(s), 10223616 byte(s)`. Not used in the forecast.
- CourtListener MCP `search` (type `o`, court `scotus`, q `"Mullin v. Doe" 1252(g)`, filed after 2026-01-01) — 1 result: *Mullin v. Doe*, 146 S. Ct. 2121 (June 25, 2026), lead opinion by Alito, J. (TPS terminations). Snippet only; body not read.
- Base rates: `metrics/statpack.md`, "The merits docket (granted cases)" and "Per-Justice merits votes".
- No web search.
