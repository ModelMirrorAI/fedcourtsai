# Retrieval log

1. `uv run fedcourts query --help` — read the interface.
2. `uv run fedcourts query --court scotus --disposition granted --include-applications --era modern` — refused: unknown era `modern` (usage text returned).
3. `uv run fedcourts query --court scotus --disposition granted --include-applications --era 2020s --limit 8` — `ranged corpus reads: 3 GET(s), 786432 byte(s)`. Returned eight recently granted time-extension applications (26A735–26A748); not comparable, not used.
4. `metrics/statpack.md`, "The interim docket (applications)" and its applicant-class table — used for the base rate.
5. WebFetch of the Court's docket page for 26A771 (`https://www.supremecourt.gov/search.aspx?filename=/docket/docketfiles/html/public/26a771.html`) on 2 Dec 2026 — one entry only, the 25 Nov 2026 submission to Justice Alito. No disposition shown.

No CourtListener MCP calls. No web searches.
