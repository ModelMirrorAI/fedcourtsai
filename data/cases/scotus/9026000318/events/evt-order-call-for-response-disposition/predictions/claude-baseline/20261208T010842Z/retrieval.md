# Retrieval log

1. `uv run fedcourts query --help` — read the filter surface.
2. `uv run fedcourts query --court scotus --disposition granted --limit 5` — returned five recent granted SCOTUS rows (Abrams v. United States; Robinhood Markets v. Sodha; Mullin v. RAICES; Mullin v. Friends of the Ruidosa Church; Goldman Sachs Bank USA v. Brown). stderr: `ranged corpus reads: 39 GET(s), 10158080 byte(s)`. Not case-specific; not used in the number.
3. `metrics/statpack.md` — salience-band tables (baseline reached rates by Term).
4. WebFetch of the Court's docket page for No. 26-318 (supremecourt.gov) — forward-mode check of current docket state: still pending; response time extended to Dec. 15, 2026 after a contested extension motion; no BIO or amicus brief yet. No disposition claimed.

No CourtListener MCP calls and no web searches were made.
