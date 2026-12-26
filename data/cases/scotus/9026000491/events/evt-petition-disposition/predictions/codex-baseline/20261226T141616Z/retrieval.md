## Local references and corpus

- `uv run fedcourts paths --court scotus --docket 9026000491 --event evt-petition-disposition --role predictor` resolved the case and event paths. `uv run fedcourts query --help` supplied the filter syntax.
- Read the cert tables in `metrics/statpack.md` and pooled prior-Term fee-class and federal reached counts from `metrics/statpack.json`.
- `uv run fedcourts query --court scotus --merits-judgment any --case-name 'CASA' --limit 3` returned no matching judged row. `ranged corpus reads: 120 GET(s), 31457280 byte(s)`
- `uv run fedcourts query --court scotus --docket-number 26-426` returned the separate DHS v. D. V. D. docket, with no summary of the questions. `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
- `uv run fedcourts query --court scotus --merits-judgment any --case-name Department --disposition granted --decided-before 2026 --limit 12` returned twelve grants with two to nine distributions, including state parties and agency respondents. `ranged corpus reads: 117 GET(s), 30670848 byte(s)`

## CourtListener MCP

1. Opinion search for Trump v. CASA in scotus, June 26–28, 2025, located combined opinion 11243403 and revisions.
2. Opinion search for United States v. Texas in scotus, June 22–24, 2023, located combined opinion 10516263 and a separate set of opinions.
3. Opinion search for Corner Post in scotus, June 30–July 2, 2024, located the Kavanaugh concurrence 11543366.
4. `search_document` on 11243403 for “Administrative Procedure Act” found separate writings.
5. `search_document` on 10516263 and 11543366 for “vacatur” found the Gorsuch and Kavanaugh discussions of statutory authority and relief for unregulated plaintiffs.
6. `search_document` on 11243403 for “agency action” located the majority's reservation in footnote 10.
7. `search_document` on 10516263 for “sooner or later” confirmed the discussion at page 702 of eventual review and the value of lower-court analysis.
8. Opinion search for Texas Medical Association in ca5, July 1, 2024 through January 1, 2025, found the earlier case No. 23-40217, 110 F.4th 762.
9. `search_document` on 11617314 and 11617315 for “one independent” located the single-process language in the former.
10. `search_document` on 11617314 for “party-specific” located the uniformity rationale at page 780.

## Web search

The websearch MCP request for `site:supremecourt.gov "26-426" "D. V. D." questions presented vacatur 1252(f)(1)` was cancelled because interactive approval was unavailable. It returned no results to consider.
