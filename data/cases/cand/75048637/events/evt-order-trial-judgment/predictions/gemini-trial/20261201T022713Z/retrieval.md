# Retrieval Log

Mode: `forward` (`snapshot_date: 2026-12-01`). No `fedcourts` corpus queries and no web searches were attempted. All retrieval beyond the provisioned inputs used the CourtListener MCP server (17 calls total, including 3 error/throttled calls disclosed below):

1. **`mcp_courtlistener_search`** (`type="r"`, `court="cand"`, `docket_number="3:26-cv-03701"`, `fields=["docket_id", "caseName", "docketNumber", "dateFiled", "dateTerminated", "assignedTo"]`)
   - **Returned**: 1 RECAP docket: `docket_id=73260511`, *In re Tumbler Ridge Shooting Litigation*, `3:26-cv-03701`, assigned to District Judge Jacqueline Scott Corley, filed `2026-04-29`, `dateTerminated=null`.
2. **`mcp_courtlistener_call_endpoint`** (`endpoint_id="docket-entries"`, `num_results=30`, `query={"docket": 75048637, "fields": ["id", "entry_number", "date_filed", "description"], "order_by": "-date_filed,-entry_number"}`)
   - **Returned**: Validation error (`order_by` accepts a single sort field such as `-date_filed`, not comma-separated fields).
3. **`mcp_courtlistener_call_endpoint`** (`endpoint_id="docket-entries"`, `num_results=30`, `query={"docket": 75048637, "fields": ["id", "entry_number", "date_filed", "description", "recap_documents"], "order_by": "-date_filed"}`)
   - **Returned**: All 17 docket entries on `cand/75048637` (*M.L. v. Altman*, latest entry `ECF No. 18` on `2026-11-12`), confirming no new filings or dispositive orders since the `2026-12-01.json` snapshot.
4. **`mcp_courtlistener_call_endpoint`** (`endpoint_id="docket-entries"`, `num_results=100`, `query={"docket": 73260511, "fields": ["id", "entry_number", "date_filed", "description"], "order_by": "-date_filed"}`)
   - **Returned**: 100 most recent docket entries (of 120) on lead master docket `3:26-cv-03701-JSC` (*In re Tumbler Ridge Shooting Litigation*, through `ECF No. 100` on `2026-11-27`), confirming the coordinated litigation remains undecided and identifying `ECF No. 29` (Motion to Dismiss for Forum Non Conveniens), `ECF No. 74` (Individual Plaintiffs' FNC Opposition), `ECF No. 85` (Defendants' Omnibus Rule 12(b)(6) Motion to Dismiss), `ECF Nos. 91 & 98` (amicus curiae motions by NetChoice and Chamber of Progress), and `ECF No. 96` (Joint Discovery Letter Brief).
5. **`mcp_courtlistener_call_endpoint`** (`endpoint_id="recap-documents"`, `num_results=50`, `query={"docket_entry__docket": 73260511, "docket_entry__entry_number__in": "29,58,74,85,91,96,98", "fields": ["id", "docket_entry", "document_number", "attachment_number", "description", "is_available", "page_count"], "is_available": true}`)
   - **Returned**: Validation error (`docket_entry__entry_number__in` filter key not supported on `recap-documents`).
6. **`mcp_courtlistener_call_endpoint`** (`endpoint_id="recap-documents"`, `num_results=100`, `query={"docket_entry__docket": 73260511, "fields": ["id", "document_number", "attachment_number", "description", "is_available", "page_count"], "is_available": true}`)
   - **Returned**: Available RECAP documents on lead master docket `73260511`, supplying `recap_document_id` values for `Doc 29` (`492249996`), `Doc 58` (`499055129`), `Doc 74` (`500485023`), `Doc 85` (`502080362`), `Doc 91-1` (`502524801`), `Doc 96` (`502723765`), and `Doc 98-1` (`502870048`).
7. **`mcp_courtlistener_read_document`** (`recap_document_id=492249996`)
   - **Returned**: Full plain text (`70,969` characters, 27 pages) of Defendants' Motion to Dismiss for Forum Non Conveniens (`3:26-cv-03701-JSC`, `ECF No. 29`, deemed filed in `M.L. v. Altman` per `ECF No. 18`).
8. **`mcp_courtlistener_read_document`** (`recap_document_id=500485023`)
   - **Returned**: Full plain text (`78,817` characters, 30 pages) of Individual Plaintiffs' Opposition to Motion to Dismiss for Forum Non Conveniens (`3:26-cv-03701-JSC`, `ECF No. 74`, deemed filed in `M.L. v. Altman` per `ECF No. 18`).
9. **`mcp_courtlistener_read_document`** (`recap_document_id=502080362`, `chunk_index=[0,1,2,3,4,5,6,7,8,9]`, `chunk_size=15000`)
   - **Returned**: Chunks 0–9 (first `150,000` of `162,817` characters across 11 chunks, 54 pages) of Defendants' Omnibus Motion to Dismiss for Failure to State a Claim Under Rule 12(b)(6) (`3:26-cv-03701-JSC`, `ECF No. 85`, governing `M.L. v. Altman` per `ECF No. 18`).
10. **`mcp_courtlistener_read_document`** (`recap_document_id=502723765`)
    - **Returned**: Full plain text (`25,735` characters, 7 pages) of the November 24, 2026 Joint Discovery Letter Brief (`3:26-cv-03701-JSC`, `ECF No. 96`) regarding discovery during pending motions to dismiss.
11. **`mcp_courtlistener_read_document`** (`recap_document_id=502080362`, `chunk_index=[4,5,6,7,8,9,10]`, `chunk_size=15000`)
    - **Returned**: Chunks 4–10 (completing all `162,817` characters through chunk 10) of Defendants' Omnibus Rule 12(b)(6) Motion to Dismiss (`ECF No. 85`).
12. **`mcp_courtlistener_search`** (`type="o"`, `court="cand"`, `judge="Corley"`, `q='"forum non conveniens"'`, `fields=["caseName", "dateFiled", "citation", "docketNumber", "judge", "cluster_id", "snippet"]`)
    - **Returned**: 1 published opinion by Judge Corley: *T & M Solar & Air Conditioning, Inc. v. Lennox International Inc.*, 83 F. Supp. 3d 855 (N.D. Cal. 2015).
13. **`mcp_courtlistener_search`** (`type="o"`, `court="cand"`, `q='"Character Technologies" OR ("ChatGPT" AND ("strict liability" OR "duty to warn" OR "negligence")) OR ("Social Media Adolescent" AND "strict products liability")'`, `fields=["caseName", "dateFiled", "citation", "docketNumber", "judge", "cluster_id", "snippet"]`)
    - **Returned**: 1 published opinion: *Paul Tremblay v. OpenAI, Inc.*, 742 F. Supp. 3d 1054 (N.D. Cal. 2024).
14. **`mcp_courtlistener_search`** (`type="r"`, `court="cand"`, `party_name="OpenAI"`, `nature_of_suit="365"`, `fields=["caseName", "docketNumber", "docket_id", "dateFiled", "dateTerminated", "assignedTo", "suitNature"]`)
    - **Returned**: 13 N.D. Cal. product-liability dockets against OpenAI (all coordinated Tumbler Ridge actions, including *Province of British Columbia v. Altman*, `3:26-cv-10743`, `docket_id=74825372`, and sibling suits `M.T. v. Altman` and `N.K. v. Altman`), all active (`dateTerminated=null`).
15. **`mcp_courtlistener_search`** (`type="rd"`, `court="cand"`, `description="Order"`, `q='"forum non conveniens" AND "Corley"'`, `fields=["caseName", "docketNumber", "docket_id", "dateFiled", "assignedTo"]`)
    - **Returned**: 268 matching RECAP document IDs across N.D. Cal. orders mentioning *forum non conveniens* and Judge Corley.
16. **`mcp_courtlistener_call_endpoint`** (`endpoint_id="recap-documents"`, `num_results=30`, `query={"docket_entry__docket": 74825372, "fields": ["id", "document_number", "attachment_number", "description", "is_available", "page_count"], "is_available": true}`)
    - **Returned**: Available RECAP documents on `3:26-cv-10743-JSC` (*Province of British Columbia v. Altman*), confirming parallel FNC briefing (`Doc 18` motion; `Doc 32` opposition, 31 pages).
17. **`mcp_courtlistener_search`** (`type="o"`, `citation="785 F. Supp. 3d 1157"`, `fields=["caseName", "dateFiled", "citation", "court_id", "cluster_id", "opinions"]`)
    - **Returned**: Rate-limit error (`HTTP 429: Request was throttled. Rate limit exceeded: 300/hour. Expected available in 57 seconds`). Proceeded without retrying because the master-docket briefs already thoroughly discussed *Garcia v. Character Technologies, Inc.*, 785 F. Supp. 3d 1157 (M.D. Fla. 2025).
