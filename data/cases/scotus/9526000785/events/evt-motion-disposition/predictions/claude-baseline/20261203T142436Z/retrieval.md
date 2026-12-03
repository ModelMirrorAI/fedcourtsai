# Retrieval log

- `metrics/statpack.md` — interim-docket section and applicant-class table; `metrics/statpack.json` — per-Term `finer_granted` / `finer_resolved` counts (pooled 2016–2025: 156/1337).
- `uv run fedcourts query --help` — usage.
- `uv run fedcourts query --court scotus --disposition granted --era modern --include-applications --limit 5` — returned usage text only (flag error); no rows.
- `uv run fedcourts query --court scotus --disposition granted --include-applications --limit 5` — `ranged corpus reads: 3 GET(s), 786432 byte(s)`; five recent granted extension applications, not informative for a capital stay.
- `uv run fedcourts query --court scotus --disposition denied --include-applications --limit 5` — `ranged corpus reads: 0 GET(s), 0 byte(s)`; recent denied applications, including several capital stay applications (Gonzalez v. Florida / Comerford), consistent with the capital-private base rate; not otherwise relied on.
- No CourtListener MCP calls, no web searches, no visit to the Court's live docket.
