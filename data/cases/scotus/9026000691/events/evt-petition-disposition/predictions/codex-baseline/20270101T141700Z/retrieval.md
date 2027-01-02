# Retrieval log

## Local references and corpus

- `uv run fedcourts paths --court scotus --docket 9026000691 --event evt-petition-disposition --role predictor` confirmed the case and event paths.
- `uv run fedcourts query --help` supplied the filter and output conventions.
- Read the modern cert, circuit, relist, CVSG, amicus, Term and sal-v10 tables in `metrics/statpack.md` and fee-class counts in `metrics/statpack.json`.
- `uv run fedcourts query --court scotus --merits-judgment any --case-name Wilkinson --limit 3` returned Wilkinson v. Garland (22-666, reversed) and Pereida v. Wilkinson (19-438, affirmed).

  `ranged corpus reads: 120 GET(s), 31457280 byte(s)`

- `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 150` returned 150 records. A local caption filter for Attorney General, Blanche or Bondi identified Ozurumba (25-1343) and Wassily (25-842) among pending grants and Urias-Orellana (24-777) among decided ones. This was a limited screen for other cases that could lead to a remand.

  `ranged corpus reads: 120 GET(s), 31260672 byte(s)`

## CourtListener MCP

Each numbered entry records one call. Opinion reads below refer to the relevant portions of the documents returned.

1. `search` for Gonzalez-Juarez v. Bondi in ca9 found 137 F.4th 996.
2. `search` for Wilkinson v. Garland in scotus returned versions of 601 U.S. 209.
3. `search` for published opinions after March 19, 2024 matching `"Wilkinson" AND "exceptional and extremely unusual hardship" AND "standard of review" AND "sister circuits"` returned 12 of 14 hits, including Toalombo Yanez and Martinez-Lara.
4. `read_document` 11066693, Wilkinson, confirmed deferential review of the mixed question.
5. `read_document` 11853159, Gonzalez-Juarez, adopted substantial evidence for hardship.
6. `read_document` 11547004, Toalombo Yanez, expressly chose clear error over substantial evidence.
7. `read_document` 11628019, Martinez-Lara, applied substantial evidence.
8. `search` for Urias-Orellana v. Bondi in scotus located the March 4, 2026 decision.
9. `search` for Ozurumba in ca4 found 153 F.4th 396.
10. `search` for Wassily in ca2 found 150 F.4th 100.
11. `read_document` 12141089, Urias-Orellana, addressed review of persecution determinations.
12. `read_document` 11565631, Ozurumba, concerned the material-support bar.
13. `read_document` 11552169, Wassily, concerned adjustment after termination of asylum.
14. `search` in ca2 after March 4, 2026 for `"Toalombo" AND "Urias-Orellana"` found Diaz and Al Saidi.
15. `read_document` 11522922, Diaz, reaffirmed clear error for cancellation hardship.
16. `read_document` 11406051, Al Saidi, discussed substantial evidence in the context of torture protection.

## Web search

`websearch.web_search` for `site:supremecourt.gov "hardship" "clear error" "Wilkinson" "substantial evidence" cancellation removal standard of review 2026 questions presented` was cancelled because interactive approval was unavailable in exec mode. No results returned.
