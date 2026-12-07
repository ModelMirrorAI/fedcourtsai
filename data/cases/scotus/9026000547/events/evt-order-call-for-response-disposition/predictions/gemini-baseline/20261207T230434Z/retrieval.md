# Retrieval Log

Mode: `forward` (`decided_before: null`, `cutoff: 2026-11-24`).

## 1. Corpus Queries (`fedcourts query`)

1. `uv run fedcourts query --court scotus --disposition gvr --era 2020s --limit 10`
   - Stderr: `ranged corpus reads: 44 GET(s), 11468800 byte(s)`
   - Returned 10 recent 2020s SCOTUS GVR rows (including December 2026 criminal GVRs).
2. `uv run fedcourts query --court scotus --disposition denied --era 2020s --limit 10`
   - Executed in the same shell pipeline after Query 1 (served from ranged SQLite session/page reads); returned 10 recent 2020s SCOTUS cert denials.
3. `uv run fedcourts query --court scotus --citation "464 U.S. 548" --limit 5`
   - Executed in the same shell pipeline; checked parallel-citation lookup for *McDonough Power Equipment, Inc. v. Greenwood*, 464 U.S. 548 (1984).
4. `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 15`
   - Stderr: `ranged corpus reads: 2 GET(s), 524288 byte(s)`
   - Returned 15 recent 2020s SCOTUS cert grants (OT2025–OT2026).
5. `uv run fedcourts query --court scotus --party "Florida" --era 2020s --limit 15`
   - Failed with CLI option error (`No such option: --party`; exit code 2), confirming `fedcourts query` accepts only structured schema flags (`--court`, `--docket-number`, `--topic`, `--judge`, `--citation`, `--disposition`, `--era`, etc.).
6. `uv run fedcourts query --court scotus --docket-number "25-6623" --include-open`
   - Stderr: `ranged corpus reads: 19 GET(s), 4980736 byte(s)`
   - Returned the open merits row for *Hamed Kian v. Florida*, No. 25-6623 (`date_cert_granted: 2026-06-15`, `distribution_count: 2`, full merits counsel and amicus roster including the United States and multistate coalitions).
7. `uv run fedcourts query --court scotus --docket-number "25-7483" --include-open`
   - Served from cached ranged pages (`0 GET(s), 0 byte(s)` incremental); returned open held row for *Migel Davis v. Florida*, No. 25-7483 (`distributed_for_conference: 2026-09-28`, `disposition: null`).
8. `uv run fedcourts query --court scotus --docket-number "25-7608" --include-open`
   - Returned open held row for *Jacob Justice Stephen v. Florida*, No. 25-7608 (`distributed_for_conference: 2026-09-28`, `disposition: null`).
9. `uv run fedcourts query --court scotus --docket-number "26-5346" --include-open`
   - Returned open held row for *Willie Styles, III v. Florida*, No. 26-5346 (`distributed_for_conference: 2026-10-09`, `disposition: null`).
10. `uv run fedcourts query --court scotus --docket-number "26-5506" --include-open`
    - Returned open held row for *David Jones v. Florida*, No. 26-5506 (`distributed_for_conference: 2026-11-06`, `disposition: null`).
11. `uv run fedcourts query --court scotus --docket-number "26-5896" --include-open`
    - Returned open row for *Trevante Turner v. Florida*, No. 26-5896.
12. `uv run fedcourts query --court scotus --docket-number "26-5913" --include-open`
    - Returned open row for *Carlos Fernandez v. Florida*, No. 26-5913.

## 2. CourtListener MCP Calls (`courtlistener`)

1. `mcp_courtlistener_search(type="o", q='"Kian v. Florida" OR "25-6623"')`
   - Failed with transient upstream `HTTP 504` gateway timeout from CourtListener.
2. `mcp_courtlistener_search(type="o", court="scotus", case_name="Khorrami v. Arizona", fields=["caseName", "citation", "dateFiled", "judge"], num_results=5)`
   - Succeeded (`query_id: 1623bee0`); returned `count: 0` under strict `case_name` filter.
3. `mcp_courtlistener_search(type="o", court="scotus", case_name="Cunningham v. Florida", fields=["caseName", "citation", "dateFiled", "judge"], num_results=5)`
   - Succeeded (`query_id: 91c96449`); returned `count: 0` under strict `case_name` filter.
4. `mcp_courtlistener_search(type="o", court="scotus", q='"Williams v. Florida" Khorrami OR Cunningham', fields=["caseName", "citation", "dateFiled", "judge", "cluster_id"], num_results=10)`
   - Succeeded (`query_id: 5f1452e1`); returned `count: 119` SCOTUS opinion/order clusters referencing *Williams v. Florida* (top 10 order-list entries returned).

## 3. Open-Web Searches (`websearch` MCP)

1. `mcp_websearch_web_search(query='"Kian v. Florida" "25-6623" Supreme Court', max_results=8)`
   - Returned background on *Hamed Kian v. Florida*, No. 25-6623 (`cert. granted` June 15, 2026; OT2026 review of six-person vs. twelve-person juries for serious felonies).
2. `mcp_websearch_web_search(query='"26-547" "Bean" "Florida" supremecourt.gov', max_results=8)`
   - Returned the official `supremecourt.gov` docket for No. 26-547 confirming no new entries after `Nov 23 2026: Response Requested. (Due December 23, 2026)`, plus descriptive case-tracker summaries of the questions presented (no forecasts or odds).
3. `mcp_websearch_web_search(query='"Kian v. Florida" argument date 2026 OR 2027 scotusblog OR supremecourt.gov', max_results=8)`
   - Returned SCOTUSblog and `supremecourt.gov` docket entries for *Kian v. Florida* showing merits briefing completed October 28, 2026, and oral argument participation motion by the United States.
4. `mcp_websearch_web_search(query='site:supremecourt.gov "Kian v. Florida" "25-6623"', max_results=8)`
   - Returned `supremecourt.gov` filings in *Kian* (Solicitor General's motion for divided argument supporting respondent Florida) and companion six-person-jury dockets (`26-5346`, `26-5913`).
5. `mcp_websearch_web_search(query='"Rogers v. State" "Kian v. Florida" OR "2026 WL 1862160"', max_results=8)`
   - Returned background on *Rogers v. State*, 2026 WL 1862160 (Fla. 6th DCA June 29, 2026), and `supremecourt.gov` petition PDF in No. `26-5896` distinguishing preserved vs. unpreserved *Kian* claims.
6. `mcp_websearch_web_search(query='site:supremecourt.gov "26-5896" OR "26-5346" OR "26-5913"', max_results=8)`
   - Returned `supremecourt.gov` docket pages for Florida six-person-jury trailer petitions Nos. `26-5896` and `26-5346`.
7. `mcp_websearch_web_search(query='site:supremecourt.gov "Rogers v. State" "Kian"', max_results=8)`
   - Returned `supremecourt.gov` petition PDFs citing *Rogers v. State* (`26-5896` and `26-547`).
8. `mcp_websearch_web_search(query='site:supremecourt.gov "Kian v. Florida" "Response Requested"', max_results=8)`
   - Returned `supremecourt.gov` petition/rehearing filings in earlier Florida six-person-jury dockets (`25-7608`, `24-7489`).
9. `mcp_websearch_web_search(query='site:supremecourt.gov "Kian v. Florida" "preserved" OR "supplemental" OR "Howell v. Mississippi"', max_results=8)`
   - Returned `supremecourt.gov` PDFs referencing preservation in *Kian* trailer petitions.
10. `mcp_websearch_web_search(query='"Kian v. Florida" "Williams v. Florida" "Ramos" amicus "United States" 2026', max_results=8)`
    - Returned amicus summaries (Cato Institute brief supporting Kian; *Rogers v. State* 6th DCA opinion PDF).
11. `mcp_websearch_web_search(query='site:supremecourt.gov "Kian v. Florida" "Brief in Opposition" OR "waived" OR "unpreserved"', max_results=8)`
    - Returned general `supremecourt.gov` BIO snippets on waiver/preservation (none specific to unpreserved *Kian* BIOs).
12. `mcp_websearch_web_search(query='"granted, vacated, and remanded" "Ramos v. Louisiana" supremecourt.gov 2020', max_results=8)`
    - Returned the April 27, 2020 Supreme Court Order List (`042720zor_6k47.pdf`) showing post-*Ramos* GVRs and Justice Alito's concurring statement noting that the Court left state-law preservation questions open on remand (with Justice Thomas noting he would deny cert).
