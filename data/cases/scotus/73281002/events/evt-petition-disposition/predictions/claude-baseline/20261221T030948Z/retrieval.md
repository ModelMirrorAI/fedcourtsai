# Retrieval log

- `uv run fedcourts query --help` — read the interface.
- `uv run fedcourts query --court scotus --disposition granted --era modern` — refused: unknown era token.
- `uv run fedcourts query --court scotus --disposition granted --era 2020s` — returned recent granted priors (generic). stderr: `ranged corpus reads: 46 GET(s), 12058624 byte(s)`.
- `uv run fedcourts query --docket-number 25-967` — refused: needs `--court`. Not retried; used `record/related/25-967.json`.
- `metrics/statpack.md` — paid-segment relist and CVSG cuts.
- `websearch` MCP, query "Baxter v. Philadelphia Board of Elections Pennsylvania Supreme Court date requirement decision Free and Equal Elections Clause" — snippets of Pennsylvania's and the Eakin respondents' post-CVSG supplemental briefs on supremecourt.gov (Baxter still pending; Pennsylvania alternatively asks for a hold), plus background pages.
- `websearch` MCP, query "Pennsylvania Supreme Court Baxter mail ballot date requirement ruling 2026" — only 2023–2024 background and the Eakin BIO; no Baxter decision surfaced.
- No CourtListener MCP calls.
