# Retrieval Log — `cand/75074351` (`evt-order-trial-judgment`)

Mode: `forward` (`snapshot_date: 2026-12-01`). No local corpus queries (`fedcourts query` / `open-events`) and no web searches were attempted. All retrieval beyond the provisioned inputs used the CourtListener MCP server, listed chronologically below (including schema lookups and throttled `HTTP 429` calls):

1. **`mcp_courtlistener_get_endpoint_schema`** (`endpoint_id="docket-entries"`)
   - **Result:** Returned parameter and field schema for the `docket-entries` REST endpoint.
2. **`mcp_courtlistener_search`** (`type="r"`, `q='"Companion Chatbot" OR "22601"'`, `num_results=20`)
   - **Result:** Error (`HTTP 429`: rate limit `300/hour` exceeded; expected available in 72 seconds).
3. **`mcp_courtlistener_search`** (`type="o"`, `q='"Character Technologies" OR ("chatbot" AND "strict liability" AND "Google")'`, `num_results=20`)
   - **Result:** Error (`HTTP 429`: rate limit `300/hour` exceeded; expected available in 72 seconds).
4. **`mcp_courtlistener_search`** (`type="o"`, `court="cand"`, `judge="Freeman"`, `q='("strict liability" AND ("software" OR "platform" OR "algorithm" OR "chatbot" OR "Section 230")) OR ("choice of law" AND "Terms of Service" AND "Google")'`, `num_results=20`)
   - **Result:** Error (`HTTP 429`: rate limit `300/hour` exceeded; expected available in 72 seconds).
5. **`mcp_courtlistener_call_endpoint`** (`endpoint_id="docket-entries"`, `num_results=30`, `query={"docket": 75074351, "fields": ["id", "entry_number", "date_filed", "description", "recap_documents"], "order_by": "-date_filed"}`) — `query_id: 84c8acbd`
   - **Result:** Returned all 26 docket entries/annotations for `Doe v. Google LLC` (`cand/75074351`) through Entry 16 (`2026-11-23`), confirming no post-snapshot filings or dispositions and confirming that the state-court Complaint (`Entry 1-1` / `Entry 6`) is not available in RECAP (`is_available: false`).
6. **`mcp_courtlistener_search`** (`type="o"`, `q='"Character Technologies"'`, `num_results=15`) — `query_id: 8b4548a6`
   - **Result:** `count: 0` indexed judicial opinions matching `"Character Technologies"`.
7. **`mcp_courtlistener_search`** (`type="r"`, `q='"Companion Chatbot" OR "22601"'`, `num_results=15`) — `query_id: 6732e105`
   - **Result:** `count: 1890` RECAP dockets (dominated by unrelated zip-code and bankruptcy case-number `"22601"` matches).
8. **`mcp_courtlistener_search`** (`type="rd"`, `q='"Companion Chatbot" OR ("22601" AND "chatbot")'`, `num_results=15`) — `query_id: 8549cba9`
   - **Result:** `count: 21` RECAP documents, surfacing `Doe v. Google LLC` (`docket_id: 75074351`, Doc 1), `Garcia v. Character Technologies, Inc.` (`docket_id: 69300919`, M.D. Fla., Doc 86), `A.D. v. Character Technologies, Inc.` (`docket_id: 74645761`, N.D. Cal., Doc `489850959`), and `In re Character Technologies, Inc.` (`docket_id: 74951888`, Bankr. D. Del., Coalition of States Objection Doc `502018836`).
9. **`mcp_courtlistener_search`** (`type="r"`, `filed_after="2024-01-01"`, `q='"Character Technologies" OR ("chatbot" AND "Google" AND "liability")'`, `num_results=20`)
   - **Result:** Error (`HTTP 429`: rate limit `300/hour` exceeded; expected available in 23 seconds).
10. **`mcp_courtlistener_search`** (`type="o"`, `court="cand"`, `judge="Freeman"`, `q='"Section 230" OR "design defect" OR ("extraterritorial" AND "California")'`, `num_results=15`)
    - **Result:** Error (`HTTP 429`: rate limit `300/hour` exceeded; expected available in 22 seconds).
11. **`mcp_courtlistener_search_document`** (`recap_document_id=[489850959, 502018836]`, `query="2260"`, `snippet_size=500`)
    - **Result:** 0 matches in `489850959`; 1 match in `502018836` citing `Cal. Bus. & Prof. Code § 22602(b)(1)` alongside parallel state AI chatbot statutes.
12. **`mcp_courtlistener_search`** (`type="r"`, `court="cand"`, `filed_after="2025-09-01"`, `q='"Google" AND ("chatbot" OR "Gemini" OR "Qureshi" OR "EdTech Law Center")'`, `num_results=25`) — `query_id: e69dbc82`
    - **Result:** `count: 146` N.D. Cal. dockets, identifying `Doe v. Google LLC` (`75074351`), `Roe v. Google, LLC` (`71677336`, `4:25-cv-08927-AMO`, same plaintiff counsel, terminated `2026-07-13`), `Gavalas v. Google LLC` (`72359502`, `5:26-cv-01849-EKL`, San Jose Division chatbot product-liability action against Google LLC and Alphabet Inc.), `Doe v. OpenAI Foundation` (`74953817`, `3:26-cv-11781-AGT`, same plaintiff counsel), and `A.D. v. Character Technologies, Inc.` (`74645761`, `3:26-cv-08400-CRB`).
13. **`mcp_courtlistener_call_endpoint`** (`endpoint_id="docket-entries"`, `num_results=40`, `query={"docket": 71677336, "fields": ["id", "entry_number", "date_filed", "description"], "order_by": "-date_filed"}`) — `query_id: c0be59d2`
    - **Result:** Returned docket entries for `Roe v. Google, LLC` (`4:25-cv-08927-AMO`), showing Google's motion to strike/dismiss, a July 2, 2026 hearing addressing Ninth Circuit platform immunity cases (*Doe 1 v. Meta Platforms, Inc.*, 174 F.4th 1159 (9th Cir. 2026); *Estate of Bride v. Yolo Techs., Inc.*, 112 F.4th 1168 (9th Cir. 2024)), and Plaintiffs' Rule 41(a)(1)(A)(i) voluntary dismissal without prejudice on July 13, 2026 (Entry 65).
14. **`mcp_courtlistener_call_endpoint`** (`endpoint_id="docket-entries"`, `num_results=40`, `query={"docket": 72359502, "fields": ["id", "entry_number", "date_filed", "description"], "order_by": "-date_filed"}`) — `query_id: 9e828a10`
    - **Result:** Returned docket entries for `Gavalas v. Google LLC` (`5:26-cv-01849-EKL`), showing Google's Rule 12(b)(6) motion to dismiss (Entry 31), oral argument held August 5, 2026 (taken under submission), protective order, and ongoing case-management filings through November 25, 2026 (Entry 49).
15. **`mcp_courtlistener_call_endpoint`** (`endpoint_id="docket-entries"`, `num_results=30`, `query={"docket": 69300919, "fields": ["id", "entry_number", "date_filed", "description"], "order_by": "-date_filed"}`) — `query_id: e0c9e465`
    - **Result:** Returned recent docket entries for `Garcia v. Character Technologies, Inc.` (`6:24-cv-01903-ACC`), showing settlement finalization extensions, voluntary dismissal with prejudice on October 15, 2026 (Entry 278), and dismissal order entered October 19, 2026 (Entry 280).
16. **`mcp_courtlistener_call_endpoint`** (`endpoint_id="docket-entries"`, `num_results=30`, `query={"docket": 74645761, "fields": ["id", "entry_number", "date_filed", "description"], "order_by": "-date_filed"}`) — `query_id: d8a58852`
    - **Result:** Returned docket entries for `A.D. v. Character Technologies, Inc.` (`3:26-cv-08400-CRB`), showing a Suggestion of Bankruptcy as to Character Technologies (Oct. 15, 2026) and active case-management scheduling as to Google LLC and Alphabet Inc.
17. **`mcp_courtlistener_get_endpoint_schema`** (`endpoint_id="recap-documents"`)
    - **Result:** Returned parameter and field schema for the `recap-documents` REST endpoint.
18. **`mcp_courtlistener_call_endpoint`** (`endpoint_id="recap-documents"`, `num_results=30`, `query={"docket_entry": {"docket": 72359502}, "is_available": true, "fields": ["id", "document_number", "attachment_number", "description", "page_count", "is_available"], "order_by": "-id"}`) — `query_id: 4c11f446`
    - **Result:** Listed available filings in `Gavalas v. Google LLC`, including Motion to Dismiss (`479145784`, Doc 31), Opposition (`483223970`, Doc 37), Reply (`486398792`, Doc 38), and Case Management Order (`502855674`, Doc 49).
19. **`mcp_courtlistener_search`** (`type="o"`, `court="cand"`, `judge="Freeman"`, `q='"Section 230" OR "design defect" OR ("extraterritorial" AND "California")'`, `num_results=15`) — `query_id: 4a90aae5`
    - **Result:** `count: 6` opinions by Judge Beth Labson Freeman, including *NetChoice, LLC v. Bonta*, 692 F. Supp. 3d 924 (N.D. Cal. 2023) and 790 F. Supp. 3d 798 (N.D. Cal. 2025), *Ginsberg v. Google Inc.*, 586 F. Supp. 3d 998 (N.D. Cal. 2022), and *In re Google Assistant Privacy Litigation*, 457 F. Supp. 3d 797 (N.D. Cal. 2020).
20. **`mcp_courtlistener_read_document`** (`recap_document_id=502855674`)
    - **Result:** Read Doc 49 (`2026-11-25` Case Management & Scheduling Order in `Gavalas v. Google LLC`, confirming pending Rule 12 status and discovery/trial schedule).
21. **`mcp_courtlistener_read_document`** (`recap_document_id=479145784`, `chunk_index=[0, 1]`, `chunk_size=8000`)
    - **Result:** Read caption, table of contents, and table of authorities of Google LLC and Alphabet Inc.'s Motion to Dismiss in `Gavalas v. Google LLC`.
22. **`mcp_courtlistener_search`** (`type="o"`, `citation="785 F. Supp. 3d 1157"`, `num_results=5`) — `query_id: 04e01feb`
    - **Result:** `count: 0` (opinion not indexed under that reporter citation in CourtListener search).
23. **`mcp_courtlistener_read_document`** (`recap_document_id=483223970`, `chunk_index=[0, 1]`, `chunk_size=8000`)
    - **Result:** Read caption, table of contents, and table of authorities of Plaintiff's Opposition in `Gavalas v. Google LLC`.
24. **`mcp_courtlistener_call_endpoint`** (`endpoint_id="recap-documents"`, `num_results=20`, `query={"docket_entry": {"docket": 74953817}, "is_available": true, "fields": ["id", "document_number", "attachment_number", "description", "page_count", "is_available"], "order_by": "-id"}`) — `query_id: bebe53f7`
    - **Result:** Listed available RECAP documents in `Doe v. OpenAI Foundation` (`3:26-cv-11781`), including Complaint (`497068834`, Doc 1).
25. **`mcp_courtlistener_search_document`** (`recap_document_id=497068834`, `query="2260"`, `snippet_size=500`)
    - **Result:** 0 matches in `Doe v. OpenAI Foundation` Doc 1.
26. **`mcp_courtlistener_read_document`** (`recap_document_id=497068834`, `chunk_index=0`, `chunk_size=8000`)
    - **Result:** Read opening pages of `Doe v. OpenAI Foundation` Doc 1 (putative class action over children's data/privacy practices rather than Companion Chatbot Law personal injury).
27. **`mcp_courtlistener_call_endpoint`** (`endpoint_id="recap-documents"`, `num_results=20`, `query={"docket_entry": {"docket": 71677336}, "is_available": true, "fields": ["id", "document_number", "attachment_number", "description", "page_count", "is_available"], "order_by": "-id"}`) — `query_id: 61db2e7e`
    - **Result:** Listed available RECAP filings in `Roe v. Google, LLC` (`4:25-cv-08927-AMO`).
28. **`mcp_courtlistener_search`** (`type="rd"`, `q='"22601" AND "22605"'`, `num_results=15`) — `query_id: aecd2630`
    - **Result:** `count: 488` RECAP documents (unrelated numeric docket/page hits plus `Doe v. Google LLC` Notice of Removal `500322977`).
29. **`mcp_courtlistener_read_document`** (`recap_document_id=479145784`, `chunk_index=[2, 3]`, `chunk_size=8000`)
    - **Result:** Read introduction and core `Winter` / `Social Media Addiction` / First Amendment legal arguments of Google LLC and Alphabet Inc.'s Motion to Dismiss in `Gavalas v. Google LLC`.
30. **`mcp_courtlistener_read_document`** (`recap_document_id=483223970`, `chunk_index=[2, 3]`, `chunk_size=8000`)
    - **Result:** Read introduction and Rule 12(b)(6) overview of Plaintiff's Opposition in `Gavalas v. Google LLC`.
31. **`mcp_courtlistener_read_document`** (`recap_document_id=483223970`, `chunk_index=[5, 6]`, `chunk_size=8000`)
    - **Result:** Read First Amendment (*Moody*, *Snyder v. Phelps*, *Chiles v. Salazar*) and California strict-product-liability (*Garcia*, *In re Uber*) sections of Plaintiff's Opposition in `Gavalas v. Google LLC`.
