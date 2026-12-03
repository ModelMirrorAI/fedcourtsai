# Retrieval Log (`scotus/9526000785` — `evt-motion-disposition`)

Mode: `forward` (unrestricted pre-decision context; no queries were made for `26A785`'s own Supreme Court disposition or any third-party forecast).

## 1. `fedcourts` CLI Lookups

1. `uv run fedcourts paths --court "scotus" --docket "9526000785" --event "evt-motion-disposition" --role predictor`
   - Result: Resolved `case_id` (`scotus/9526000785`), `corpus` (`corpus/corpus.db`), and `event` path (`outcome` masked as evaluator-only). No corpus reads.
2. `uv run fedcourts query --help`
   - Result: Displayed CLI flags and filter semantics. No corpus reads.
3. `uv run fedcourts query --court scotus --citation "512 U.S. 849" --citation "587 U.S. 119" --citation "346 U.S. 137" --limit 10`
   - Stderr: `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
   - Result: 0 rows returned; CLI note explained that `citations` holds only a row's own parallel citations on 195 SCOTUS rows rather than a citation graph.
4. `uv run fedcourts query --court scotus --era 2020s --disposition granted --include-applications --limit 15`
   - Stderr: `ranged corpus reads: 3 GET(s), 786432 byte(s)`
   - Result: Returned 15 granted 2020s SCOTUS rows (primarily recent OT2026 time-extension applications such as `26A734` and `26A743`).
5. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 15`
   - Stderr: `ranged corpus reads: 38 GET(s), 9961472 byte(s)`
   - Result: Returned 15 granted non-extension 2020s SCOTUS rows (recent OT2026 certiorari grants such as `25-944`).
6. `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 15`
   - Stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Result: Returned 15 denied 2020s SCOTUS rows from cached corpus pages, including capital stay application `26A753` (*Ricardo Gonzalez v. Florida, et al.*).
7. `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 50` (filtered via Python one-liner to inspect `application_kind == "substantive"` escalation fields)
   - Stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Result: Inspected 9 recent resolved substantive denied applications (`26A753`, `26A762`, `26A776`, `26A752`, `26A729`, `26A686`, `26A715`, `26A716`, `26A698`) for `capital_case`, `response_requested`, `response_filed_at`, `referred_to_court`, and `amicus_briefs`.
8. `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 100` (filtered via Python one-liner to summarize `capital_case == true` substantive applications)
   - Stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Result: Confirmed 5 recent capital substantive denied applications (`26A753`, `26A762`, `26A776`, `26A686`, `26A716`): 5/5 had `referred_to_court: true`, 0/5 had `response_requested: true`, 4/5 had `response_filed_at` populated, and 0/5 had `amicus_briefs > 0`.

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search` (`type="r"`, `court=["ca10", "ksd"]`, `party_name="Hasan"`, `filed_after="2026-11-01"`)
   - Result (`query_id="b4392e34"`): 1 RECAP docket — *Hasan v. Sergent*, D. Kan. No. `5:26-cv-03460` (`docket_id=75170891`).
2. `mcp_courtlistener_search` (`type="o"`, `court=["ca10", "ksd"]`, `q='"Hasan" "Sergent"'`)
   - Result (`query_id="f818256c"`): 0 indexed opinions.
3. `mcp_courtlistener_search` (`type="o"`, `court=["ksd", "ca10"]`, `q='"Gray" "Sergent" OR "Hennis" "McFarland"'`)
   - Result (`query_id="c99676c8"`): 4 unrelated older Tenth Circuit tax/civil opinions.
4. `mcp_courtlistener_call_endpoint` (`endpoint_id="docket-entries"`, `num_results=40`, `query={"docket": 75170891, "fields": ["id", "entry_number", "date_filed", "description", "recap_documents"]}`)
   - Result: Returned docket entries and nested RECAP documents for D. Kan. No. `5:26-cv-03460-AWM`.
5. `mcp_courtlistener_search` (`type="r"`, `court="ca10"`, `docket_number="26-3250"`)
   - Result (`query_id="07cba04a"`): 1 RECAP docket — *Hasan v. Sergent*, 10th Cir. No. `26-3250` (`docket_id=75247063`).
6. `mcp_courtlistener_search` (`type="r"`, `court="ksd"`, `docket_number="5:18-cv-03305"`)
   - Result (`query_id="e5d0d9e2"`): 1 RECAP docket — *Gray v. Sergent*, D. Kan. No. `5:18-cv-03305` (`docket_id=14613700`).
7. `mcp_courtlistener_search` (`type="o"`, `citation="66 F.4th 844"`)
   - Result (`query_id="81beeef8"`): 0 results.
8. `mcp_courtlistener_call_endpoint` (`endpoint_id="docket-entries"`, `num_results=35`, `query={"docket": 75170891, "entry_number": 23, "fields": ["id", "entry_number", "date_filed", "description"]}`)
   - Result (`query_id="d0bdd000"`): Returned D. Kan. entry 23 (`id=487295920`, Nov. 30, 2026 Memorandum and Order by Judge Anthony W. Mattivi granting stay of execution).
9. `mcp_courtlistener_call_endpoint` (`endpoint_id="recap-documents"`, `num_results=10`, `query={"docket_entry__docket": 75170891, "document_number": 23, "fields": ["id", "document_number", "attachment_number", "description", "page_count", "is_available"]}`)
   - Result: Failed with Pydantic validation error (`document_number` requires a string or filter dict rather than integer `23`).
10. `mcp_courtlistener_call_endpoint` (`endpoint_id="docket-entries"`, `num_results=30`, `query={"docket": 75247063, "fields": ["id", "entry_number", "date_filed", "description"]}`)
    - Result (`query_id="98cc467b"`): Returned 18 docket entries on 10th Cir. No. `26-3250` through December 2, 2026 (including emergency motion to vacate stay, response, reply, and entry 17(`id=487631530`) vacating the stay).
11. `mcp_courtlistener_search` (`type="o"`, `citation="512 U.S. 849"`, `fields=["caseName", "dateFiled", "citation", "cluster_id", "opinions"]`)
    - Result (`query_id="546b997a"`): 1 result — *McFarland v. Scott*, 512 U.S. 849 (1994) (`cluster_id=117873`, lead `opinion_id=9433048`).
12. `mcp_courtlistener_call_endpoint` (`endpoint_id="recap-documents"`, `num_results=5`, `query={"docket_entry": 487295920, "fields": ["id", "document_number", "description", "page_count", "is_available"]}`)
    - Result (`query_id="75a98657"`): Returned `id=503236627` (23-page D. Kan. Order on Motion for Stay of Execution).
13. `mcp_courtlistener_read_document` (`recap_document_id=503274136`, `chunk_index=[0, 1, 2, 3]`, `chunk_size=8000`)
    - Result: Read chunks 0–3 of Government's Emergency Motion to Vacate Stay in 10th Cir. No. `26-3250` (`total_chars=73362`).
14. `mcp_courtlistener_read_document` (`opinion_id=9433048`, `chunk_index=[1, 2]`, `chunk_size=8000`)
    - Result: Read majority opinion analysis in *McFarland v. Scott*, 512 U.S. 849 (1994).
15. `mcp_courtlistener_read_document` (`recap_document_id=503236627`, `chunk_index=[0, 1, 2, 3, 4]`, `chunk_size=8000`)
    - Result: Read chunks 0–4 of Judge Mattivi's 23-page Memorandum and Order granting stay (`total_chars=48809`).
16. `mcp_courtlistener_read_document` (`recap_document_id=503274136`, `chunk_index=[4, 5, 6, 7, 8]`, `chunk_size=8000`)
    - Result: Read chunks 4–8 of Government's Emergency Motion to Vacate Stay in 10th Cir. No. `26-3250`.
17. `mcp_courtlistener_read_document` (`recap_document_id=503236627`, `chunk_index=[5, 6]`, `chunk_size=8000`)
    - Result: Read chunks 5–6 (conclusion) of Judge Mattivi's 23-page Memorandum and Order granting stay.
18. `mcp_courtlistener_call_endpoint` (`endpoint_id="recap-documents"`, `num_results=5`, `query={"docket_entry": 487631530, "fields": ["id", "document_number", "description", "page_count", "is_available"]}`)
    - Result (`query_id="cf2bb540"`): Returned `id=503585446` (6-page Tenth Circuit Order vacating stay).
19. `mcp_courtlistener_call_endpoint` (`endpoint_id="docket-entries"`, `num_results=10`, `query={"docket": 75170891, "entry_number__gte": 28, "fields": ["id", "entry_number", "date_filed", "description"]}`)
    - Result (`query_id="1e8bfb53"`): Returned entries 28–30 on D. Kan. No. `5:26-cv-03460-AWM`.
20. `mcp_courtlistener_read_document` (`recap_document_id=503585446`)
    - Result: Read full 6-page Tenth Circuit Per Curiam Order vacating stay (`total_chars=9767`, filed Dec. 2, 2026).
21. `mcp_courtlistener_search` (`type="o"`, `citation="583 U.S. 941"`, `fields=["caseName", "dateFiled", "citation", "cluster_id", "opinions"]`)
    - Result (`query_id="e34ba8da"`): 2 unrelated 1982 Supreme Court entries matching `583`/`941` across parallel reporters.
22. `mcp_courtlistener_search` (`type="o"`, `citation="517 U.S. 314"`, `fields=["caseName", "dateFiled", "citation", "cluster_id", "opinions"]`)
    - Result (`query_id="4bd036c3"`): 5 non-SCOTUS opinions matching `517`/`314`.
23. `mcp_courtlistener_search` (`type="o"`, `case_name="Dunn v. McNabb"`, `court="scotus"`, `fields=["caseName", "dateFiled", "citation", "cluster_id", "opinions"]`)
    - Result (`query_id="bfff595b"`): 3 results including *Dunn v. McNabb*, 138 S. Ct. 369 (2017) (`opinion_id=9330166`).
24. `mcp_courtlistener_read_document` (`opinion_id=9330166`)
    - Result: Read full text of *Dunn v. McNabb*, 138 S. Ct. 369 (2017) (`total_chars=1737`).

## 3. Web Searches

None attempted.
