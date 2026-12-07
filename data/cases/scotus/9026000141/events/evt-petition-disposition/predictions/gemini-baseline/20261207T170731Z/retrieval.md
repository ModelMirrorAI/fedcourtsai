# Retrieval Log

## Local `fedcourts` CLI Calls

- `uv run fedcourts paths --court scotus --docket 9026000141 --event evt-petition-disposition --role predictor`
  - Returned workspace path mapping (`case_id scotus/9026000141`, `corpus corpus/corpus.db`, `event data/cases/scotus/9026000141/events/evt-petition-disposition/event.yaml`). No `fedcourts query`, `fedcourts stats`, or `ranged corpus reads` calls were executed against `corpus/corpus.db`.

## CourtListener MCP Calls

All CourtListener lookups were confined to lower-court Second Circuit opinions in the history of this litigation (to recover appendix text omitted from `petition.txt` under the 150,000-character cap) and cited U.S. Reports precedents. No searches were performed for Supreme Court docket activity or orders in Nos. 26-141 or 26-142.

1. `mcp_courtlistener_search(type="o", citation="175 F.4th 100", fields=["caseName", "citation", "cluster_id", "court_id", "dateFiled", "opinions"])`
   - Returned 1 result: *Carroll v. Trump*, `175 F.4th 100` (2d Cir. Apr. 29, 2026) (`cluster_id=10850252`, opinion IDs `11552680`, `11552682`, `11552681`).
2. `mcp_courtlistener_search(type="o", citation="148 F.4th 110", fields=["caseName", "citation", "cluster_id", "court_id", "dateFiled", "opinions"])`
   - Returned 1 result: *Carroll v. Trump*, `148 F.4th 110` (2d Cir. Aug. 8, 2025) (`cluster_id=10650428`, opinion ID `11812176`).
3. `mcp_courtlistener_search(type="o", citation="88 F.4th 418", fields=["caseName", "citation", "cluster_id", "court_id", "dateFiled", "opinions"])`
   - Returned 1 result: *Carroll v. Trump*, `88 F.4th 418` (2d Cir. Dec. 13, 2023) (`cluster_id=9451621`, opinion ID `11592419`).
4. `mcp_courtlistener_read_document(opinion_id=11812176, chunk_index=[0, 1, 2, 3])`
   - Returned `{"error": "No text is available for this document."}` (because `html_with_citations` was empty on the scanned F.4th entry).
5. `mcp_courtlistener_read_document(opinion_id=11592419, chunk_index=[0, 1, 2, 3])`
   - Returned `{"error": "No text is available for this document."}`.
6. `mcp_courtlistener_read_document(opinion_id=11552681, chunk_index=[0, 1, 2, 3])`
   - Returned `{"error": "No text is available for this document."}`.
7. `mcp_courtlistener_read_document(opinion_id=11552682, chunk_index=[0, 1, 2])`
   - Returned `{"error": "No text is available for this document."}`.
8. `mcp_courtlistener_search(type="o", court="ca2", case_name="Carroll v. Trump", fields=["caseName", "citation", "cluster_id", "dateFiled", "docketNumber", "opinions"])`
   - Returned 8 Second Circuit clusters in *Carroll v. Trump* (`151 F.4th 50`, `141 F.4th 366`, `175 F.4th 100`, `124 F.4th 140`, `88 F.4th 418`, `49 F.4th 759`, `66 F.4th 91`, `148 F.4th 110`).
9. `mcp_courtlistener_get_endpoint_schema(endpoint_id="opinions")`
   - Returned schema for the `opinions` REST endpoint, identifying `xml_scan` and `xml_harvard` as alternative text fields.
10. `mcp_courtlistener_get_endpoint_item(endpoint_id="opinions", item_id=11812176, fields=["id", "plain_text", "xml_harvard", "xml_scan"])`
    - Returned full text in `xml_scan` of *Carroll v. Trump*, `148 F.4th 110` (2d Cir. Aug. 8, 2025) (per curiam opinion denying Westfall Act substitution).
11. `mcp_courtlistener_get_endpoint_item(endpoint_id="opinions", item_id=11552681, fields=["id", "xml_scan"])`
    - Returned full text in `xml_scan` of Judge Menashi's dissent from denial of rehearing en banc (joined by Judge Park and Chief Judge Livingston except as to Part II.E.1), `175 F.4th 100` (2d Cir. Apr. 29, 2026).
12. `mcp_courtlistener_get_endpoint_item(endpoint_id="opinions", item_id=11552682, fields=["id", "xml_scan"])`
    - Returned full text in `xml_scan` of Senior Judge Chin's statement in support of denial of rehearing en banc, `175 F.4th 100` (2d Cir. Apr. 29, 2026).
13. `mcp_courtlistener_get_endpoint_item(endpoint_id="opinions", item_id=11592419, fields=["id", "xml_scan"])`
    - Returned full text in `xml_scan` of Judge Cabranes's opinion in *Carroll v. Trump*, `88 F.4th 418` (2d Cir. Dec. 13, 2023) (holding Presidential immunity waivable and waived).
14. `mcp_courtlistener_get_endpoint_item(endpoint_id="opinions", item_id=11552680, fields=["id", "xml_scan"])`
    - Returned full text in `xml_scan` of Judges Merriam and Kahn's concurrence in the denial of rehearing en banc (joined by Judges Robinson and Pérez), `175 F.4th 100` (2d Cir. Apr. 29, 2026).
15. `mcp_courtlistener_search(type="o", citation="442 U.S. 477", fields=["caseName", "citation", "cluster_id", "dateFiled", "opinions"])`
    - Returned 4 loose numeric matches (`477 F.3d 442`, etc.) rather than *United States v. Helstoski*, 442 U.S. 477 (1979); not pursued further as the relevant *Helstoski* passages are quoted verbatim in both `petition.txt` and `brief-in-opposition.txt`.
16. `mcp_courtlistener_search(type="o", citation="549 U.S. 225", fields=["caseName", "citation", "cluster_id", "dateFiled", "opinions"])`
    - Returned 10 loose numeric matches (`225 F. Supp. 3d 549`, `549 F.3d 225`, etc.) rather than *Osborn v. Haley*, 549 U.S. 225 (2007); not pursued further as *Osborn* is extensively quoted in `petition.txt`, `brief-in-opposition.txt`, and `148 F.4th 110`.

## Web Search Calls

- None (`mcp_websearch_web_search`, `google_web_search`, and `web_fetch` were not called).
