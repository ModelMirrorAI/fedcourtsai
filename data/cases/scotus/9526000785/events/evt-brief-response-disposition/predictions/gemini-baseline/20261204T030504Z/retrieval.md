# Retrieval Log

Mode: `forward` (`decided_before: null` in `record/context.json`). No web searches (`google_web_search` / `web_fetch`) were attempted.

## 1. Corpus CLI Lookups (`fedcourts`)

1. `uv run fedcourts paths --court "scotus" --docket "9526000785" --event "evt-brief-response-disposition" --role predictor && uv run fedcourts query --help`
   - Transfer line: *(none — path resolution and CLI `--help` inspection only)*
   - Result: Confirmed cell paths (`scotus/9526000785`) and structured filter flags for `fedcourts query`.

2. `uv run fedcourts query --court scotus --include-applications --limit 15`
   - Transfer line: `ranged corpus reads: 5 GET(s), 1179648 byte(s)`
   - Result: Returned 15 recent SCOTUS priors including OT2026 application dockets (`26A688`, `26A701`, etc.) to inspect application schema fields (`interim_reading`, `response_requested`, `referred_to_court`, `amicus_briefs`).

3. `uv run fedcourts query --court scotus --citation "512 U.S. 849" --citation "517 U.S. 314" --citation "346 U.S. 137" --citation "597 U.S. 159" --limit 10`
   - Transfer line: `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
   - Result: Returned 0 rows with coverage note (`note: citations filter: only 195 row(s) in scope (scotus) carry any reporter citation at all...`).

4. `uv run fedcourts query --court scotus --era 2020s --limit 25`
   - Transfer line: `ranged corpus reads: 7 GET(s), 1835008 byte(s)`
   - Result: Returned 25 recent 2020s SCOTUS cert petitions and substantive applications (screening out extension applications), including capital stay application `26A753` (*Ricardo Gonzalez v. Florida*).

5. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 25`
   - Transfer line: `ranged corpus reads: 39 GET(s), 10223616 byte(s)`
   - Result: Returned 25 granted 2020s SCOTUS cert petitions and substantive applications (including state warden capital stay-vacatur grant `26A428`, *Nelsen v. Pike*).

6. `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 20`
   - Transfer line: `ranged corpus reads: 0 GET(s), 0 byte(s)` *(served from warm local corpus service cache)*
   - Result: Returned 20 denied 2020s SCOTUS cert petitions and substantive applications, including five recent OT2026 private capital stay applications (`26A686`, `26A716`, `26A753`, `26A762`, `26A776`), each recording `response_requested: false`, `referred_to_court: true`, `amicus_briefs: 0`, and `interim_reading: "denied"`.

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search(type="o", case_name="Hasan v. Sergent", num_results=10, fields=["caseName", "court", "court_id", "dateFiled", "docketNumber", "docket_id", "cluster_id", "citation", "opinions"])`
   - Result: `query_id: "9005656f"`, `count: 0`, `results: []` (orders below were not yet indexed as opinion clusters).

2. `mcp_courtlistener_search(type="r", case_name="Hasan v. Sergent", num_results=10, fields=["caseName", "court", "court_id", "dateFiled", "docketNumber", "docket_id"])`
   - Result: `query_id: "f57d5954"`, `count: 2` — located both originating RECAP dockets:
     - `Hasan v. Sergent`, Tenth Circuit, No. `26-3250`, filed `2026-11-30` (`docket_id: 75247063`)
     - `Hasan v. Sergent`, D. Kan., No. `5:26-cv-03460`, filed `2026-11-24` (`docket_id: 75170891`)

3. `mcp_courtlistener_search(type="o", case_name="Gray v. Sergent", num_results=10, fields=["caseName", "court", "court_id", "dateFiled", "docketNumber", "docket_id", "cluster_id", "citation", "opinions"])`
   - Result: `query_id: "080160d8"`, `count: 0`, `results: []`.

4. `mcp_courtlistener_call_endpoint(endpoint_id="docket-entries", num_results=30, query={"docket": 75247063, "fields": ["id", "entry_number", "date_filed", "description", "recap_documents"]})`
   - Result: Returned Tenth Circuit RECAP docket entries and embedded RECAP document metadata/text for `26-3250` (including the government's motion to vacate stay, Hasan's response, and the Dec. 2, 2026 Tenth Circuit vacatur order).

5. `mcp_courtlistener_call_endpoint(endpoint_id="docket-entries", num_results=40, query={"docket": 75170891, "fields": ["id", "entry_number", "date_filed", "description", "recap_documents"]})`
   - Result: `query_id: "97642dea"`, returned D. Kan. RECAP docket entries for `5:26-cv-03460` (including Doc. 30, `recap_document_id: 503590669`, the Tenth Circuit's Dec. 2, 2026 vacatur order docketed in D. Kan., and Doc. 27, Judge Mattivi's Dec. 1, 2026 counsel-appointment order).

6. `mcp_courtlistener_search(type="r", case_name="Gray v. Sergent", num_results=10, fields=["caseName", "court", "court_id", "dateFiled", "docketNumber", "docket_id"])`
   - Result: `query_id: "f3cdc34c"`, `count: 1` — `Gray v. Sergent`, D. Kan., No. `5:18-cv-03305`, filed `2018-12-27` (`docket_id: 14613700`).

7. `mcp_courtlistener_call_endpoint(endpoint_id="recap-documents", num_results=5, query={"docket_entry__docket": 75170891, "document_number": 23, "fields": ["id", "document_number", "attachment_number", "description", "page_count", "is_available"]})`
   - Result: Validation error (`document_number` required string `"23"` rather than integer `23`).

8. `mcp_courtlistener_call_endpoint(endpoint_id="recap-documents", num_results=5, query={"docket_entry__docket": 75170891, "document_number": "23", "fields": ["id", "document_number", "attachment_number", "description", "page_count", "is_available"]})`
   - Result: `query_id: "e51fdfb4"`, returned `recap_document_id: 503236627` (Doc. 23, 23 pages, "Order on Motion for Stay of Execution").

9. `mcp_courtlistener_read_document(recap_document_id=503236627)`
   - Result: Returned full plain text (48,809 chars) of District Judge Anthony W. Mattivi's November 30, 2026 Memorandum and Order granting a stay of execution in `5:26-cv-03460`.

10. `mcp_courtlistener_read_document(recap_document_id=503590669)`
    - Result: Returned full plain text (10,267 chars) of the Tenth Circuit's December 2, 2026 Per Curiam Order (`26-3250` Doc. 17 / D. Kan. Doc. 30, before Chief Judge Holmes, Judge Tymkovich, and Judge McHugh) vacating the stay of execution.

11. `mcp_courtlistener_call_endpoint(endpoint_id="recap-documents", num_results=10, query={"docket_entry__docket": 14613700, "ordering": "-date_created", "fields": ["id", "document_number", "description", "page_count", "date_created", "is_available"]})`
    - Result: Validation error (`ordering` extra input not permitted on `RecapDocumentsEndpoint`). Not retried because `Gray v. Sergent` was already thoroughly discussed in Judge Mattivi's order and the provisioned Supreme Court briefs.
