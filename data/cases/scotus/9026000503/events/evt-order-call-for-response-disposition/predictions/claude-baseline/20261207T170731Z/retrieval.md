# Retrieval log

- `websearch` `web_search`: "Hodges v. Gloria Supreme Court certiorari San Diego police advisory board Elrod Branti Pickering" — returned the petition PDF and the extension-application attachment on supremecourt.gov plus unrelated pages. No disposition claim and no third-party forecast surfaced.
- `uv run fedcourts query --court scotus --disposition granted --era modern --limit 5` — usage error (`--era` takes a decade); reissued.
- `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 5` — returned 5 granted priors (first: Abrams v. United States, 25-1236); generic, not used for the number. stderr: `ranged corpus reads: 39 GET(s), 10158080 byte(s)`.
- `uv run fedcourts query --help` — read the flag surface.
- `metrics/statpack.md` — salience-band table (sal-v10) and the paid relist-count cut.
- No CourtListener MCP calls.
