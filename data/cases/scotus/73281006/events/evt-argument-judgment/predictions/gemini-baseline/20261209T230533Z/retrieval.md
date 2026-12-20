# Retrieval Log

Consultations beyond the provisioned inputs in `data/cases/scotus/73281006/record/` (and the committed repository `metrics/statpack.md`, `metrics/statpack.json`, and `data/schedule/schedule.json`):

## 1. Local Corpus Queries (`fedcourts query`)

1. `uv run fedcourts query "Williamson County ripeness finality First Amendment RLUIPA" --court scotus --stage cert --limit 10`
   - **Result:** CLI usage error (`No such option: --stage`; `fedcourts query` accepts structured filter flags only, not positional text arguments). No corpus bytes read.
2. `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 15`
   - **Stderr:** `ranged corpus reads: 46 GET(s), 12058624 byte(s)`
   - **Result:** Returned 15 granted 2020s SCOTUS docket metadata rows (e.g., *Abrams v. United States*, No. 25-1236, and recent OT2025/OT2026 grants) confirming corpus indexing structure.

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search(type="o", court="scotus", case_name="First Choice Women's Resource", fields=["caseName", "dateFiled", "citation", "judge", "cluster_id", "opinions", "absolute_url"], num_results=5)`
   - **Result:** Returned *First Choice Women's Resource Centers, Inc. v. Davenport*, 146 S. Ct. 1114 (decided Apr. 29, 2026), `cluster_id=10850133` / `11074618`, lead opinion authored by Justice Gorsuch (`opinion_id=11317513`).
2. `mcp_courtlistener_get_endpoint_item(endpoint_id="clusters", item_id=10850133, fields=["id", "case_name", "date_filed", "judges", "syllabus", "sub_opinions"])`
   - **Result:** Returned syllabus and sub-opinion metadata for *First Choice Women's Resource Centers, Inc. v. Davenport*, confirming Justice Gorsuch delivered the opinion for a unanimous 9–0 Court with no separate opinions.
3. `mcp_courtlistener_read_document(opinion_id=11317513, chunk_index=0, chunk_size=4000)` and `mcp_courtlistener_read_document(opinion_id=11317513, chunk_index=15, chunk_size=4000)` and `mcp_courtlistener_read_document(opinion_id=11317513, chunk_index=[13, 14], chunk_size=4000)`
   - **Result:** Read opening and concluding reasoning/judgment of *First Choice Women's Resource Centers, Inc. v. Davenport*, 146 S. Ct. 1114 (2026), confirming its Article III § 1983 chilling-effect analysis and its judgment reversing and remanding the Third Circuit's decision.
4. `mcp_courtlistener_search(type="o", court="scotus", case_name="Pakdel v. City and County of San Francisco", fields=["caseName", "dateFiled", "citation", "opinions"], num_results=3)`
   - **Result:** Returned *Pakdel v. City and County of San Francisco*, 594 U.S. 474, 141 S. Ct. 2226 (decided June 28, 2021) (per curiam), `opinion_id=11571283`.
5. `mcp_courtlistener_search(type="o", court="scotus", case_name="Susan B. Anthony List v. Driehaus", fields=["caseName", "dateFiled", "citation", "opinions"], num_results=3)`
   - **Result:** Returned *Susan B. Anthony List v. Driehaus*, 573 U.S. 149, 134 S. Ct. 2334 (decided June 16, 2014), confirming Justice Thomas delivered the unanimous opinion of the Court.
6. `mcp_courtlistener_read_document(opinion_id=11571283)`
   - **Result:** Returned `"No text is available for this document"` on CourtListener record `11571283`.

## 3. Web Searches (`mcp_websearch_web_search`)

1. `mcp_websearch_web_search(query=""Supreme Court" "December 2026" argument calendar "University Heights"", max_results=5)`
   - **Result:** Returned snippets from the Supreme Court's December 2026 Monthly Argument Calendar PDF (session beginning Nov. 30, 2026 through Dec. 9, 2026, showing *Grand v. City of University Heights* argued Dec. 9 alongside *DHS v. D.V.D.*) and general case-tracker metadata summarizing the question presented and argument date (no outcome forecasts or stated odds).
2. `mcp_websearch_web_search(query=""Crowther" "Wassily" "Khaya" "International Partners for Ethical Care" "December 2026" "Supreme Court"", max_results=5)`
   - **Result:** Returned a Nov. 6, 2026 calendar summary confirming the eight originally scheduled merits arguments in the Nov. 30 – Dec. 9, 2026 sitting (plus *DHS v. D.V.D.*, totaling nine arguments in the sitting) and noting Solicitor General divided-argument grants.
3. `mcp_websearch_web_search(query=""Pakdel v. City" "judgment of the Ninth Circuit is" OR "vacated and remanded" OR "reversed and remanded"", max_results=5)`
   - **Result:** Confirmed that in *Pakdel v. City & County of San Francisco*, 594 U.S. 474 (2021) (per curiam), the Supreme Court vacated the Ninth Circuit's judgment and remanded for further proceedings.
