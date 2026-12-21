# External Retrieval Log (`cand/75520029` / `evt-order-trial-judgment`)

Mode: `forward` (`record/context.json`). No `fedcourts query` / `open-events` corpus lookups were run. Every CourtListener MCP call and web search attempted during this run (including throttled and argument-error calls) is logged below in chronological order:

1. **CourtListener MCP — `get_endpoint_item`**
   - Query: `endpoint_id="dockets"`, `item_id=75520029`, `fields=["id", "case_name", "docket_number", "assigned_to_str", "referred_to_str", "date_filed", "date_terminated", "nature_of_suit", "cause"]`
   - Result: Returned live docket header for *Dean v. Google LLC*, `3:26-cv-16088` (filed `2026-12-15`), confirming `assigned_to_str=""`, `referred_to_str=""`, and `date_terminated=null`.

2. **CourtListener MCP — `call_endpoint`**
   - Query: `endpoint_id="docket-entries"`, `num_results=20`, `query={"docket": 75520029, "fields": ["id", "entry_number", "date_filed", "description"]}`
   - Result: Returned 2 entries (Entry 1 on `2026-12-15`, Complaint and Civil Cover Sheet; unnumbered entry on `2026-12-18`), confirming no post-snapshot filings or rulings.

3. **CourtListener MCP — `search`**
   - Query: `type="d"`, `atty_name="Meetali Jain"`, `num_results=20`
   - Result: Returned 9 federal dockets involving Plaintiff's lead counsel, including *Dean v. Google LLC* (`75520029`), *Megan Garcia v. Character Technologies, Inc.* (`69300919`, M.D. Fla.), and *A.F. v. Character Technologies, Inc.* (`69450881`, E.D. Tex.).

4. **CourtListener MCP — `search`**
   - Query: `type="d"`, `court="cand"`, `filed_after="2025-01-01"`, `party_name="Google LLC"`, `q='Gemini chatbot OR "strict liability" OR "22601" OR "DeepMind Technologies"'`, `num_results=20`
   - Result: Returned 20 of 24 matching N.D. Cal. dockets, identifying *Gavalas v. Google LLC* (`5:26-cv-01849-EKL`, `docket_id=72359502`, personal-injury product-liability action concerning Gemini) alongside *Dean v. Google LLC* (`75520029`).

5. **CourtListener MCP — `search`**
   - Query: `type="o"`, `filed_after="2023-01-01"`, `q='"Character Technologies" OR ("Gemini" AND "design defect" AND "Google") OR ("Social Media Adolescent Addiction" AND "strict" AND "product")'`, `num_results=20`
   - Result: Returned 8 opinions, including *Megan Garcia v. Character Technologies, Inc.*, 785 F. Supp. 3d 1157 (`opinion_id=11962817`, M.D. Fla. May 21, 2025) and *In re Social Media Adolescent Addiction/Personal Injury Products Liability Litigation*, 702 F. Supp. 3d 809 (`opinion_id=11847075`, N.D. Cal. Nov. 14, 2023).

6. **CourtListener MCP — `call_endpoint`**
   - Query: `endpoint_id="docket-entries"`, `num_results=50`, `query={"docket": 72359502, "fields": ["id", "entry_number", "date_filed", "description"], "order_by": "-date_filed"}`
   - Result: Returned 50 newest entries (of 65) in *Gavalas v. Google LLC* (`5:26-cv-01849-EKL`), showing Google's Rule 12(b)(6) Motion to Dismiss (`Dkt. 31`, May 13, 2026; no motion to compel arbitration), oral argument before Judge Eumi K. Lee (`Dkt. 39`, Aug. 5, 2026), Case Management & Scheduling Order (`Dkt. 49`, Nov. 25, 2026), discovery order (`Dkt. 52`, Dec. 4, 2026), and `Dkt. 53` (`2026-12-09`).

7. **CourtListener MCP — `call_endpoint`**
   - Query: `endpoint_id="docket-entries"`, `num_results=30`, `query={"docket": 69300919, "fields": ["id", "entry_number", "date_filed", "description"], "order_by": "-date_filed"}`
   - Result: Returned 30 newest entries (of 336) in *Garcia v. Character Technologies, Inc.* (`6:24-cv-01903`, M.D. Fla.), showing post-settlement deadlines, Notice of Voluntary Dismissal with Prejudice (`Dkt. 278`, Oct. 15, 2026), and Order dismissing case with prejudice (`Dkt. 280`, Oct. 19, 2026).

8. **CourtListener MCP — `call_endpoint`**
   - Query: `endpoint_id="docket-entries"`, `num_results=30`, `query={"docket": 69450881, "fields": ["id", "entry_number", "date_filed", "description"], "order_by": "-date_filed"}`
   - Result: Returned 30 newest entries (of 139) in *A.F. v. Character Technologies, Inc.* (`2:24-cv-01014`, E.D. Tex.), showing Joint Motion to Stay All Deadlines and Notice of Settlement (`Dkt. 106`, Jan. 6, 2026) and orders extending the settlement stay through late 2026.

9. **CourtListener MCP — `search_document`**
   - Query: `opinion_id=11962817`, `query="CONCLUSION"`, `snippet_size=1200`
   - Result: Returned 4 snippets from *Garcia v. Character Technologies, Inc.*, 785 F. Supp. 3d 1157 (`total_chars=113674`), locating the Rule 12(b)(6) analysis overview and conclusion.

10. **CourtListener MCP — `search`**
    - Query: `type="d"`, `court="cand"`, `filed_after="2024-10-01"`, `q='"Character Technologies" OR ("OpenAI" AND ("wrongful death" OR "product liability" OR "strict liability")) OR ("Gemini" AND ("product liability" OR "wrongful death"))'`, `num_results=20`
    - Result: Returned 20 of 52 N.D. Cal. AI chatbot personal-injury dockets, including *A.D. v. Character Technologies, Inc.* (`3:26-cv-08400-CRB`, `74645761`), *Schofield v. Altman* (`3:26-cv-03702-JSC`, `73260517`), *In re Tumbler Ridge Shooting Litigation* (`3:26-cv-03701-JSC`, `73260516`), and *Gavalas v. Google LLC* (`72359502`).

11. **CourtListener MCP — `read_document`**
    - Query: `opinion_id=11962817`, `chunk_index=[3, 13, 14]`
    - Result: Returned chunks 3, 13, and 14 (of 15) of *Garcia v. Character Technologies, Inc.*, 785 F. Supp. 3d 1157, detailing dismissal of Alphabet Inc. without prejudice on alter-ego/jurisdictional grounds and survival of core product-liability, negligence, and statutory claims against Character Technologies and Google LLC.

12. **CourtListener MCP — `call_endpoint`**
    - Query: `endpoint_id="recap-documents"`, `num_results=30`, `query={"docket_entry__docket": 72359502, "is_available": true, "fields": ["id", "document_number", "attachment_number", "description", "is_available", "page_count"]}`
    - Result: Returned available RECAP documents in *Gavalas v. Google LLC*, including Google's Motion to Dismiss (`recap_document_id=479145784`, `Dkt. 31`), Plaintiff's Opposition (`recap_document_id=483223970`, `Dkt. 37`), Google's Reply (`recap_document_id=486398792`, `Dkt. 38`), and `Dkt. 53` (`recap_document_id=504472981`).

13. **CourtListener MCP — `call_endpoint` (failed — HTTP 429 throttle)**
    - Query: `endpoint_id="docket-entries"`, `num_results=30`, `query={"docket": 74645761, "fields": ["id", "entry_number", "date_filed", "description"], "order_by": "-date_filed"}`
    - Result: Error `HTTP 429: Request was throttled. Rate limit exceeded: 25/min. Expected available in 1 second.`

14. **CourtListener MCP — `call_endpoint` (failed — HTTP 429 throttle)**
    - Query: `endpoint_id="docket-entries"`, `num_results=30`, `query={"docket": 73260517, "fields": ["id", "entry_number", "date_filed", "description"], "order_by": "-date_filed"}`
    - Result: Error `HTTP 429: Request was throttled. Rate limit exceeded: 25/min. Expected available in 1 second.`

15. **CourtListener MCP — `search_document` (failed — HTTP 429 throttle)**
    - Query: `opinion_id=11847075`, `query="design defect"`, `snippet_size=600`
    - Result: Error `HTTP 429: Request was throttled. Rate limit exceeded: 25/min. Expected available in 1 second.`

16. **CourtListener MCP — `read_document`**
    - Query: `recap_document_id=479145784`, `chunk_index=[0, 1]`
    - Result: Returned chunks 0 and 1 (of 13) of Google LLC and Alphabet Inc.'s Motion to Dismiss in *Gavalas v. Google LLC* (`5:26-cv-01849-EKL`, `Dkt. 31`), showing the Table of Contents and Table of Authorities (product-liability "not a product" arguments, UCL arguments, First Amendment speech defense, and Alphabet holding-company dismissal argument; no Section 230 or arbitration argument).

17. **CourtListener MCP — `read_document` (failed — schema argument error)**
    - Query: `recap_document_id=504472981`, `wait_for_previous=true`
    - Result: Error `Invalid arguments for tool 'read_document': Additional properties are not allowed ('wait_for_previous' was unexpected)`.

18. **CourtListener MCP — `read_document`**
    - Query: `recap_document_id=479145784`, `chunk_index=[2, 4]`
    - Result: Returned chunks 2 and 4 of Google's Motion to Dismiss in *Gavalas v. Google LLC*, covering California product-liability and First Amendment authorities and Google's Section I.A intangible-service/expressive-content arguments.

19. **CourtListener MCP — `read_document`**
    - Query: `recap_document_id=504472981`
    - Result: Returned full text (2,599 chars) of `Dkt. 53` (`2026-12-09`) in *Gavalas v. Google LLC*, confirming the parties' Stipulation and Proposed Order selecting an Early Settlement Conference with a Magistrate Judge (to be held by July 16, 2027).

20. **CourtListener MCP — `read_document`**
    - Query: `recap_document_id=483223970`, `chunk_index=[0, 1]`
    - Result: Returned chunks 0 and 1 (of 11) of Plaintiff's Opposition to Motion to Dismiss in *Gavalas v. Google LLC* (`Dkt. 37`), showing Plaintiff's Table of Contents and California authorities on design-defect, *Rowland* negligence duty, UCL, and First Amendment issues.

21. **CourtListener MCP — `call_endpoint`**
    - Query: `endpoint_id="docket-entries"`, `num_results=20`, `query={"docket": 74645761, "fields": ["id", "entry_number", "date_filed", "description"], "order_by": "-date_filed"}`
    - Result: Returned 20 newest entries in *A.D. v. Character Technologies, Inc.* (`3:26-cv-08400-CRB`), showing service on Google LLC and initial CMC scheduled for December 18, 2026.

22. **CourtListener MCP — `call_endpoint`**
    - Query: `endpoint_id="docket-entries"`, `num_results=20`, `query={"docket": 73260517, "fields": ["id", "entry_number", "date_filed", "description"], "order_by": "-date_filed"}`
    - Result: Returned 20 newest entries in *Schofield v. Altman* (`3:26-cv-03702-JSC`), showing Judge Jacqueline Scott Corley's October 28, 2026 order establishing Master Docket `3:26-cv-03701-JSC` (`Dkt. 46`) and the filing of an Amended Complaint on December 8, 2026 (`Dkt. 50`).

23. **CourtListener MCP — `search`**
    - Query: `type="o"`, `court="ca9"`, `filed_after="2025-05-01"`, `q='"Meta Platforms" AND ("product" OR "strict liability" OR "design defect")'`, `num_results=10`
    - Result: Returned 5 Ninth Circuit opinions, confirming *Jane Doe 1 v. Meta Platforms, Inc.*, 174 F.4th 1159 (9th Cir. Apr. 28, 2026).

24. **Google Web Search — `google_web_search`**
    - Query: `"Business and Professions Code" "22601" "SB 243" companion chatbot effective date`
    - Result: Confirmed that California SB 243 (Cal. Bus. & Prof. Code §§ 22601–22606) took effect on January 1, 2026 (with suicide-prevention reporting operative July 1, 2027).
