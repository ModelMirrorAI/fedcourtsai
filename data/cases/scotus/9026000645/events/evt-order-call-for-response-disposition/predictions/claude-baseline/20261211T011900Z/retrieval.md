# Retrieval log

- `websearch.web_search`: "Gorsuch statement respecting denial certiorari Seventh Amendment incorporation states Bombolis Thomas v. Humboldt County" — returned the Oct 14 2025 denial of No. 24-1180 with Justice Gorsuch's statement (SCOTUSblog, Law360, Volokh snippets). Used.
- `websearch.web_search`: "Center for Excellence in Higher Education CollegeAmerica Colorado Supreme Court Seventh Amendment jury trial certiorari petition" — returned third-party tracker pages for No. 26-645 (status "pending", QP text; no forecast, no disposition) and the 2023 Colorado Supreme Court opinion (529 P.3d 599) snippets. Background only.
- `uv run fedcourts query --court scotus --docket-number 24-1180` — returned the Thomas v. Humboldt County row (denied 2025-10-14, distribution_count 3, three amici). stderr: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`.
- `uv run fedcourts query --court scotus --disposition granted --era roberts --limit 3` — usage error (unknown era token); not re-issued.
- `uv run fedcourts query --help` — read.
- `metrics/statpack.md` — salience-band table (sal-v10) and relist-count cut.
- No CourtListener MCP calls.
