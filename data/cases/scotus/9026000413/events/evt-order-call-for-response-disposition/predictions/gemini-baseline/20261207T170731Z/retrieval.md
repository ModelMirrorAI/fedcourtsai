# Retrieval Log — `scotus/9026000413` (`evt-order-call-for-response-disposition`)

Mode: `forward` (`decided_before: null`, provisioned snapshot `2026-11-13.json`). No queries were made for No. 26-413's own post-snapshot docket or disposition, and no external forecasts surfaced.

## 1. Corpus CLI Lookups (`fedcourts query` and `fedcourts open-events`)

1. `uv run fedcourts query --court scotus --docket-number 25-1383`
   - stderr: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - result: Returned 1 open row (`scotus/73500284`, *Indian Harbor Insurance Company v. Town of Vinton, Louisiana*, `date_filed: "2026-06-15"`, `distributed_for_conference: "2026-11-06"`, `distribution_count: 2`, `disposition: null`, petitioner counsel Shay Dvoretzky, respondent counsel Thomas More Flanagan, amici APCIA via Lori Daigle Barker and Dr. Crina Baltag et al. via Shari L. Klevens).
2. `uv run fedcourts query --court scotus --docket-number 25-1427` *(first run inside batch with #1, #3, #4; re-run standalone in #10 below because batch stdout was truncated in display)*
   - stderr (standalone re-run): `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - result: Returned 1 resolved row (`scotus/73550516`, *Independent Specialty Insurance Company v. Apex Hospitality Group, L.L.C.*, `originating_court: "ca5"`, `originating_docket_number: "25-30107"`, `date_filed: "2026-06-29"`, `distributed_for_conference: "2026-09-28"`, `distribution_count: 1`, `disposition: "dismissed"`, `date_decided: "2026-10-20"`), verifying the entry in `record/same-question.json`.
3. `uv run fedcourts query --court scotus --citation "590 U.S. 432"` *(run inside initial 4-query batch; output fell past display truncation boundary and was not re-run because GE Energy's holding was already detailed in `petition.txt` and `Town of Vinton`)*
4. `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 10` *(run inside initial 4-query batch; output fell past display truncation boundary)*
5. `uv run fedcourts open-events --court scotus --docket-number 25-1383`
   - stderr / note: `note: docket number 25-1383 -> scotus/73500284`
   - result: Listed open events `evt-order-call-for-response-disposition` and `evt-petition-disposition`.
6. `uv run fedcourts query --court scotus --docket-number 26-53`
   - stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - result: Returned 1 open row (`scotus/9026000053`, *Indian Harbor Insurance Company, et al. v. One Lakeside Plaza, L.L.C.*, `originating_court: "ca5"`, `date_filed: "2026-07-13"`, `distributed_for_conference: "2026-11-06"`, `distribution_count: 2`, `disposition: null`, counsel Raffi Melkonian / Lewis Scott Joanen).
7. `uv run fedcourts query --court scotus --docket-number 26-507` *(run in batch with #6, #8, #9 and re-run standalone in #11 below)*
   - stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - result: Returned 1 open row (`scotus/9026000507`, *Jump Trading, LLC, et al. v. Taewoo Kim, et al.*, `originating_court: "ca7"`, attorneys Roman Martinez V and Jordan Ari Goldstein, `disposition: null`).
8. `uv run fedcourts open-events --court scotus --docket-number 26-53` *(run in batch with #6–#9; output fell past display truncation boundary)*
9. `uv run fedcourts open-events --court scotus --docket-number 26-507` *(run in batch with #6–#9; output fell past display truncation boundary)*
10. `uv run fedcourts query --court scotus --docket-number 25-1427` *(standalone re-read of #2)*
    - stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`
    - result: Full JSON row for `scotus/73550516` (*Independent Specialty Insurance Company v. Apex Hospitality Group, L.L.C.*), confirming `disposition: "dismissed"` on `2026-10-20`.
11. `uv run fedcourts query --court scotus --docket-number 26-507` *(standalone re-read of #7)*
    - stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`
    - result: Confirmed open row for `scotus/9026000507`.
12. `uv run fedcourts query --court scotus --docket-number 26-228`
    - stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`
    - result: Returned 1 resolved row (`scotus/9026000228`, *FCA US, LLC, a Delaware Corporation v. Jeffrey Olson*, `originating_court: "ca9"`, `date_filed: "2026-08-21"`, `disposition: "denied"`, `date_decided: "2026-10-13"`), confirming that the delegation-clause companion cited on QP 1 of *Jump Trading* (No. 26-507) had already been denied.

## 2. CourtListener MCP Lookups (`courtlistener`)

1. `mcp_courtlistener_search` — `{"type": "o", "court": "ca5", "case_name": "Town of Vinton v. Indian Harbor", "num_results": 5, "fields": ["caseName", "dateFiled", "docketNumber", "citation", "cluster_id", "opinions"]}`
   - result: 1 hit (`query_id: 2e7b88aa`): *Town of Vinton v. Indian Harbor*, No. 24-30035, filed `2025-12-08`, `cluster_id: 10749397`, `opinion_id: 11215982`.
2. `mcp_courtlistener_search` — `{"type": "o", "court": "ca7", "case_name": "Kim v. Jump Trading", "num_results": 5, "fields": ["caseName", "dateFiled", "docketNumber", "citation", "cluster_id", "opinions"]}`
   - result: 1 hit (`query_id: 0878ebc4`): *Taewoo Kim v. Jump Trading, LLC*, No. 25-1964, filed `2026-08-13`, `cluster_id: 10947384`, `opinion_id: 11414970` (PDF text snippet showed garbled font encoding).
3. `mcp_courtlistener_read_document` — `{"opinion_id": 11215982}`
   - result: Full text (21,528 chars) of the Fifth Circuit's published opinion in *Town of Vinton v. Indian Harbor Insurance Co.*, No. 24-30035 (Dec. 8, 2025) (Ho, J., joined by Haynes and Oldham, JJ.), confirming that the municipal plaintiffs there had dismissed the foreign insurers with prejudice in the district court before appeal.

## 3. Open-Web Searches (`websearch` MCP server)

1. `mcp_websearch_web_search` — `{"query": "site:supremecourt.gov "25-1383" "Town of Vinton"", "max_results": 5}`
   - result: Returned official `supremecourt.gov` docket for No. 25-1383 (docketed June 15, 2026; waiver July 2; distributed July 8 for 9/28/2026; APCIA and Baltag et al. amicus briefs July 10 & 15; Response Requested July 27; BIO filed Aug. 26) plus amicus PDF snippets.
2. `mcp_websearch_web_search` — `{"query": ""25-1383" "Indian Harbor" "Town of Vinton" certiorari", "max_results": 5}`
   - result: Returned `supremecourt.gov` docket/PDFs for No. 25-1383 and a Sept. 8, 2026 CPR news summary noting No. 25-1383 was scheduled for the Sept. 28 conference (factual reporting only; no forecast).
3. `mcp_websearch_web_search` — `{"query": "site:supremecourt.gov "Jump Trading" OR "Calcasieu" "Indian Harbor"", "max_results": 5}`
   - result: Surfaced `supremecourt.gov` reply brief PDF in companion case No. 26-53 (*Indian Harbor Insurance Co. v. One Lakeside Plaza, L.L.C.*, filed Aug. 26, 2026) and reply brief PDF in No. 25-1383 (filed Sept. 9, 2026), both discussing Judge Easterbrook's Aug. 13, 2026 Seventh Circuit decision in *Kim v. Jump Trading, LLC*.
4. `mcp_websearch_web_search` — `{"query": "site:supremecourt.gov/docket/docketfiles/html/public/ "25-1383" OR "26-53" OR "26-507"", "max_results": 5}`
   - result: Surfaced official `supremecourt.gov` docket for **No. 26-507 (*Jump Trading, LLC v. Taewoo Kim*)** (petition filed Oct. 8, 2026, docketed Oct. 15; respondent extension motion Oct. 30; petitioner response Nov. 2; Clerk order **Nov. 3, 2026** extending response deadline in part to **December 14, 2026**) alongside No. 25-1383's docket.
5. `mcp_websearch_web_search` — `{"query": "site:supremecourt.gov "25-1383" ("Solicitor General" OR "GRANTED" OR "DENIED" OR "DISTRIBUTED for Conference of 11" OR "DISTRIBUTED for Conference of 12" OR "Order List")", "max_results": 5}`
   - result: Surfaced the tail of No. 25-1383's `supremecourt.gov` docket: `Sep 09 2026 | Reply of petitioners filed`, `Oct 21 2026 | DISTRIBUTED for Conference of 11/6/2026`, and **`Nov 03 2026 | Rescheduled.`**, with no grant, denial, or CVSG order entered thereafter.
6. `mcp_websearch_web_search` — `{"query": "site:supremecourt.gov/docket/docketfiles/html/public/26-53.html OR site:supremecourt.gov "26-53" "One Lakeside" "Rescheduled" OR "Response Requested"", "max_results": 5}`
   - result: Returned BIO PDF snippet in No. 26-53 (*One Lakeside*, filed Aug. 12, 2026), detailing respondent's Service-of-Suit endorsement vehicle argument, plus unrelated older dockets (`21-53`).
7. `mcp_websearch_web_search` — `{"query": "site:supremecourt.gov "26-507" "25-1383" OR "Jump Trading" "Question Presented"", "max_results": 5}`
   - result: Returned No. 26-507 docket counsel metadata (Roman Martinez V / Latham & Watkins for petitioners; Jordan Ari Goldstein / Selendy Gay for respondents) and the Nov. 3, 2026 extension order to Dec. 14, 2026.
8. `mcp_websearch_web_search` — `{"query": "site:supremecourt.gov "25-1383" "vehicle" OR "dismissed the foreign" OR "waived" "Brief for Respondents" OR "Opposition"", "max_results": 5}`
   - result: Returned APCIA amicus brief snippet in No. 25-1383 addressing respondents' voluntary dismissal of claims against the foreign insurers in *Town of Vinton*.
9. `mcp_websearch_web_search` — `{"query": "site:supremecourt.gov ("Docket for 26-53" OR "Docket for 26-228")", "max_results": 5}`
   - result: Returned BIO PDF in No. 26-228 (*FCA US LLC v. Olson*) and cert petition PDF snippet in No. 26-507 (*Jump Trading*, filed Oct. 8, 2026).
10. `mcp_websearch_web_search` — `{"query": "site:supremecourt.gov "Jump Trading" "Vinton" "25-1383"", "max_results": 5}`
    - result: Returned snippets from No. 26-413's own already-provisioned cert petition PDF (Sept. 21, 2026) and No. 26-507's cert petition PDF (Oct. 8, 2026) cross-referencing *Town of Vinton* (No. 25-1383).
11. `mcp_websearch_web_search` — `{"query": "site:supremecourt.gov "26-53" "One Lakeside" "11/6/2026" OR "Rescheduled"", "max_results": 5}`
    - result: Returned only unrelated older oral argument transcripts (`09-158`, `08-1332`); added no new information beyond the corpus row for No. 26-53 (`distributed_for_conference: "2026-11-06"`, `distribution_count: 2`, `disposition: null`).
