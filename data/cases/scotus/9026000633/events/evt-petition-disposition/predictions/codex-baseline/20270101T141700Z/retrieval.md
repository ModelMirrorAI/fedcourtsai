# Retrieval beyond the provisioned record

## Local references and corpus

- `uv run fedcourts paths --court scotus --docket 9026000633 --event evt-petition-disposition --role predictor` resolved the case and event paths.
- `uv run fedcourts query --help` supplied the structured filters.
- `uv run fedcourts query --court scotus --merits-judgment any --case-name 'University of Maryland' --limit 3` returned *T. M.*, No. 25-197, granted December 5, 2025 and affirmed June 18, 2026. No opinion body was available in that row.
  - `ranged corpus reads: 120 GET(s), 31457280 byte(s)`
- Read the modern cert, circuit, paid relist, CVSG, amicus, Term and sal-v10 tables in `metrics/statpack.md` and pooled prior fee-class counts in `metrics/statpack.json`.

## CourtListener MCP and web search in call order

All CourtListener searches were opinion searches.

1. CourtListener `search`, scotus, case name “University of Maryland Medical System”, filed after 2026-06-01, limit 3. No hits.
2. CourtListener `search`, ca7, case name “Gilbank”, filed after 2024-01-01, limit 3. HTTP 502.
3. CourtListener `search`, ca7, case name “Gilbank v. Wood”. Four results including the August 1, 2024 en banc opinions.
4. CourtListener `search`, scotus, case name “Maryland”, docket 25-197. Returned the December 5 grant record.
5. CourtListener `read_document`, opinion 11554335. Empty opinion markup.
6. CourtListener `search_document`, opinions 11611494 and 11611496, “claim-by-claim”, 420 characters of context. One match in Hamilton’s opinion and none in Kirsch’s.
7. CourtListener `read_document`, opinion 10494528, chunk 0 at 6,500 characters. Read the en banc court’s account of the majorities, disagreement and common ground.
8. CourtListener `search`, scotus, case name “Maryland”, filed after 2026-06-16 and before 2026-06-20. No hits.
9. Websearch MCP `web_search`, `site:supremecourt.gov/opinions/25pdf "Gilbank" "University of Maryland" "review and rejection" 25-197`, limit 3. Cancelled because interactive approval was unavailable. No results received.
10. CourtListener `search`, scotus, query `"Gilbank"`, filed after 2026-06-01, limit 4. HTTP 429.
11. CourtListener `search`, same query and filters on retry. Three copies of *T. M.*, caption abbreviated “Md.”, including the revised opinion.
12. CourtListener `search_document`, opinion 11345156, “Gilbank”, 1,250 characters of context. Five matches including the Court’s discussion of the distinct review-and-rejection question on slip page 16.
13. CourtListener `read_document`, opinion 11345156, chunks 0 and 1 at 5,000 characters. Read the facts, holding and posture in the syllabus.
14. CourtListener `read_document`, opinion 11345156, chunk 2 at 5,000 characters. Read the end of the syllabus discussion and the start of the lineup.
15. CourtListener `read_document`, opinion 11345156, chunk 3 at 5,000 characters. Confirmed separate writers and dissent joiners.
