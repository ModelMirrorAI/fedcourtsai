# Retrieval Log

All external lookups were performed via the CourtListener MCP server in `forward` mode. No local corpus queries (`fedcourts query` / `fedcourts open-events`) and no web searches were performed.

## CourtListener MCP Calls (28 total)

1. **`get_endpoint_schema`** (`endpoint_id="docket-entries"`)
   - **Result:** Returned the REST API parameter and ordering schema for `docket-entries`.
2. **`search`** (`type="r"`, `docket_number="5:26-cv-05231"`, `num_results=10`)
   - **Result:** Returned 3 RECAP docket matches across federal courts, including `arwd` docket `74767532` (*Doe 1 v. X. AI Corp.*).
3. **`search`** (`type="d"`, `q=""3205" "Grok" OR "X.AI""`)
   - **Result:** Returned 16,625 broad docket matches due to the `OR` clause matching unrelated corporate dockets; refined in call 4.
4. **`search`** (`type="d"`, `case_name="X.AI"`, `filed_after="2026-01-01"`, `num_results=25`)
   - **Result:** Returned 41 dockets (25 shown), identifying all eleven W.D. Ark. X.AI actions (including lead docket `73729630`, *Doe 3 v. X. AI Corp.*, `5:26-cv-05193`), JPML `MDL No. 3205` (`74927317`), and the parallel N.D. Cal. X.AI actions (`72185111`, `72495765`, etc.).
5. **`call_endpoint`** (`endpoint_id="docket-entries"`, `num_results=40`, `query={"docket": 74767532, "fields": ["id", "entry_number", "date_filed", "description"], "order_by": "-date_filed"}`)
   - **Result:** Returned the 40 most recent entries (of 47) on `arwd/74767532`, confirming Entry 33 (`2026-11-23`, Initial Scheduling Order) is the latest entry and the case remains undecided.
6. **`call_endpoint`** (`endpoint_id="docket-entries"`, `num_results=40`, `query={"docket": 73729630, "fields": ["id", "entry_number", "date_filed", "description"], "order_by": "-date_filed"}`)
   - **Result:** Returned all 39 entries on lead W.D. Ark. docket `5:26-cv-05193` (*Doe 3 v. X. AI Corp.*) through Entry 34 (`2026-11-23`).
7. **`call_endpoint`** (`endpoint_id="docket-entries"`, `num_results=40`, `query={"docket": 74927317, "fields": ["id", "entry_number", "date_filed", "description"], "order_by": "-date_filed"}`)
   - **Result:** Returned the 40 most recent entries (of 49) on JPML `MDL No. 3205` (*In re: x.AI/Grok Artificial Intelligence Minor Sexual Exploitation Litigation*), showing party responses/replies and the Notice of Hearing Session set for December 3, 2026.
8. **`call_endpoint`** (`endpoint_id="docket-entries"`, `num_results=50`, `query={"docket": 72185111, "fields": ["id", "entry_number", "date_filed", "description"], "order_by": "-date_filed"}`)
   - **Result:** Returned the 50 most recent entries (of 128) on N.D. Cal. `5:26-cv-00772` (*DOE v. X.AI Corp.*) through November 30, 2026, showing denial of stay/transfer motions, class consolidation, discovery orders, and case management scheduling.
9. **`call_endpoint`** (`endpoint_id="docket-entries"`, `num_results=50`, `query={"docket": 72495765, "fields": ["id", "entry_number", "date_filed", "description"], "order_by": "-date_filed"}`)
   - **Result:** Returned the 50 most recent entries (of 130) on N.D. Cal. `5:26-cv-02246` (*Doe 1 v. X.AI Corp.*) through November 30, 2026, confirming consolidation into lead case `5:26-cv-00772`.
10. **`search`** (`type="rd"`, `docket_number="MDL No. 3205"`, `available_only=true`, `order_by="entry_date_filed desc"`, `num_results=30`)
    - **Result:** Returned 13 RECAP-available documents in JPML `MDL No. 3205`, including the JPML briefs of Movants, Defendants xAI, Arkansas plaintiffs, the Arkansas Attorney General, and N.D. Cal. plaintiffs.
11. **`search`** (`type="rd"`, `court="cand"`, `docket_number="5:26-cv-00772"`, `available_only=true`, `order_by="entry_date_filed desc"`, `num_results=30`)
    - **Result:** Returned 30 (of 84) RECAP-available documents in N.D. Cal. `5:26-cv-00772`, including Judge Pitts's September 28, 2026 Order (Doc 80) and the November 16, 2026 Joint Case Management Statement (Doc 103).
12. **`search`** (`type="rd"`, `court="arwd"`, `case_name="X. AI"`, `available_only=true`, `order_by="entry_date_filed desc"`, `num_results=30`)
    - **Result:** Returned 20 RECAP-available documents across W.D. Ark. X.AI dockets, identifying Chief Judge Brooks's November 20, 2026 Consolidation & Scheduling Order (`recap_document_id=502381392` on lead docket `5:26-cv-05193`).
13. **`read_document`** (`recap_document_id=502381392`)
    - **Result:** Returned full text (4,833 chars) of Chief Judge Brooks's November 20, 2026 Order consolidating all eleven W.D. Ark. X.AI cases under `5:26-cv-05193-TLB` (*In re X.AI Litigation*) for pretrial proceedings and setting January 11, 2027 Amended Complaint and March 12, 2027 Rule 12 deadlines.
14. **`read_document`** (`recap_document_id=498987182`)
    - **Result:** Returned full text (31,187 chars) of Defendants xAI's Response in Support of Motion to Transfer Actions (`MDL No. 3205` Doc 36, filed Oct. 27, 2026), advocating centralization in W.D. Ark. before Chief Judge Brooks.
15. **`read_document`** (`recap_document_id=498987181`)
    - **Result:** Returned full text (42,688 chars) of Plaintiffs Jane Does 1–3 and Jane Doe's Opposition to § 1407 Transfer (`MDL No. 3205` Doc 35, filed Oct. 27, 2026), opposing MDL centralization and alternatively favoring W.D. Ark.
16. **`read_document`** (`recap_document_id=495317305`)
    - **Result:** Returned full text (21,964 chars) of Judge P. Casey Pitts's September 28, 2026 Order Denying Motions to Stay and Transfer (`5:26-cv-00772-PCP` Doc 80).
17. **`read_document`** (`recap_document_id=501738285`)
    - **Result:** Returned full text (34,681 chars) of the November 16, 2026 Joint Case Management Statement (`5:26-cv-00772-PCP` Doc 103), summarizing parties' legal positions, discovery status, and N.D. Cal. scheduling.
18. **`read_document`** (`recap_document_id=498987180`, `chunk_index=[0, 2, 3]`, `chunk_size=8000`)
    - **Result:** Returned chunks 0, 2, and 3 (of 9; 67,494 chars total) of the N.D. Cal. Consolidated Class Plaintiffs' JPML Response (`MDL No. 3205` Doc 34, filed Oct. 27, 2026), opposing MDL centralization and alternatively requesting N.D. Cal. before Judge Pitts.
19. **`call_endpoint`** (`endpoint_id="recap-documents"`, `num_results=30`, `query={"docket_entry__docket": 73729630, "fields": ["id", "document_number", "attachment_number", "description", "is_available", "page_count"], "is_available": true}`)
    - **Result:** Returned 6 available RECAP documents on lead docket `73729630`, confirming Entry 34 (Nov. 23, 2026 Initial Scheduling Order) is not archived in RECAP.
20. **`search`** (`type="o"`, `court="arwd"`, `judge="Brooks"`, `q=""230(c)" OR "NetChoice" OR "1595" OR "2255" OR "design defect""`, `num_results=15`)
    - **Result:** Returned 2 opinions by Judge Brooks (*United States v. Rockwell*, 207 F. Supp. 3d 915 (W.D. Ark. 2016); *Stephens Cattle Co. v. Hollingsworth* (W.D. Ark. 2020)).
21. **`search`** (`type="o"`, `court="ca8"`, `q=""230(c)" OR "18 U.S.C. § 2255" OR "18 U.S.C. § 1595""`, `num_results=15`)
    - **Result:** Returned 36 Eighth Circuit opinions (15 shown), including *Johnson v. Arden*, 614 F.3d 785 (8th Cir. 2010), and *East Coast Test Prep LLC v. Allnurses.com, Inc.*, 971 F.3d 747 (8th Cir. 2020).
22. **`search`** (`type="o"`, `filed_after="2021-01-01"`, `q="("2255" AND "230") OR "Omegle" OR "Character Technologies""`, `num_results=20`)
    - **Result:** Returned 174 opinions (20 shown), including *M.H. v. Omegle.com LLC*, 122 F.4th 1266 (11th Cir. 2024), and *Doe 1 v. Twitter, Inc.*, 148 F.4th 635 (9th Cir. 2025).
23. **`read_document`** (`opinion_id=11612374`, `chunk_index=[0, 1, 2, 3]`, `chunk_size=8000`)
    - **Result:** Error (`"No text is available for this document."`) for *Doe 1 v. Twitter, Inc.* sub-opinion record.
24. **`read_document`** (`opinion_id=11681809`, `chunk_index=[0, 1, 2]`, `chunk_size=8000`)
    - **Result:** Error (`"No text is available for this document."`) for *M.H. v. Omegle.com LLC* sub-opinion record.
25. **`search`** (`type="o"`, `q=""Masha's Law" OR ("2252A" AND "230(c)") OR "NetChoice v. Griffin""`, `num_results=15`)
    - **Result:** Returned 18 opinions (15 shown), including search snippets from *M.H. v. Omegle.com LLC*, 122 F.4th 1266 (11th Cir. 2024), and *Doe 1 v. Twitter, Inc.*, 148 F.4th 635 (9th Cir. 2025), addressing 47 U.S.C. § 230(e)(1) and civil 18 U.S.C. § 2255 claims.
26. **`search`** (`type="o"`, `filed_after="2024-01-01"`, `q=""artificial intelligence" AND ("design defect" OR "230(c)(1)" OR "strict product liability")"`, `num_results=15`)
    - **Result:** Returned 2 Ninth Circuit opinions (*Calise v. Meta Platforms, Inc.*, 103 F.4th 732 (9th Cir. 2024); *Estate of Bride v. Yolo Technologies, Inc.*, 112 F.4th 1168 (9th Cir. 2024)).
27. **`read_document`** (`opinion_id=11112827`, `chunk_index=[0, 1, 2]`, `chunk_size=8000`)
    - **Result:** Error (`"No text is available for this document."`) for *Doe 1 v. Twitter, Inc.* sibling opinion record.
28. **`read_document`** (`opinion_id=10757055`, `chunk_index=[0, 1, 2]`, `chunk_size=8000`)
    - **Result:** Error (`"No text is available for this document."`) for *M.H. v. Omegle.com LLC* sibling opinion record.
