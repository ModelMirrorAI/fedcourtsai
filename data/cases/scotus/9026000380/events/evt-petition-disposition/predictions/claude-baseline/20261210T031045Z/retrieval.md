# Retrieval log

- `uv run fedcourts query --help` — read the interface.
- `uv run fedcourts query --court scotus --disposition granted --era modern` — usage error (unknown era token).
- `uv run fedcourts query --court scotus --disposition granted --era 2020s` — `ranged corpus reads: 46 GET(s), 12058624 byte(s)`; returned recent granted rows (several SG petitions); used only as general context.
- `uv run fedcourts query --docket-number 26-530` — usage error (needs `--court`); not re-issued, the Court's docket page answered the question.
- `metrics/statpack.md` — salience-band base rates, per-Term band table, relist-count and amicus-count cuts.
- `websearch` `web_search`: "Khalil v. Trump No. 26-530 certiorari petition Supreme Court response conference" — returned the SCOTUSblog case page (docket entries through Dec. 7), a case-tracker page, two filed PDFs, and a forecasting page with model odds on whether the Court will hear *Khalil* (snippet only; not opened; disclosed in `flags.json`).
- WebFetch of supremecourt.gov docket page for No. 26-530 — confirmed government response filed Nov. 20, reply Dec. 7, distributed Dec. 9 for the Conference of Jan. 8, 2027.
- No CourtListener MCP calls.
