# Retrieval Log

All lookups performed beyond the provisioned inputs (`record/snapshots/2026-12-10.json`, `record/context.json`, `record/same-question.json`, and `record/documents/*`):

## 1. Corpus CLI (`fedcourts query`)

1. `uv run fedcourts query --court scotus --docket-number 26-530 && uv run fedcourts query --court scotus --docket-number 26-426 && uv run fedcourts query --court scotus --docket-number 25-1415`
   - Stderr: `ranged corpus reads: 20 GET(s), 5242880 byte(s)` (followed by `ranged corpus reads: 0 GET(s), 0 byte(s)` on the cached follow-up reads).
   - Result: Returned open companion docket `scotus/9026000530` (*Mahmoud Khalil v. Donald J. Trump, et al.*, No. 26-530, originating court `ca3`, Nos. 25-2162 & 25-2357, `date_filed: "2026-10-21"`, `distribution_count: 0`, `last_live_polled: "2026-12-08"`), granted docket `scotus/9026000426` (*Department of Homeland Security, et al. v. D.V.D., et al.*, No. 26-426, `date_cert_granted: "2026-09-29"`, `disposition: "granted"`), and docket `25-1415`.
2. `uv run fedcourts query --court scotus --citation "583 U.S. 281" --citation "596 U.S. 573" --citation "596 U.S. 328" --citation "594 U.S. 523" --limit 10`
   - Stderr: `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
   - Result: 0 rows returned, with CLI note that only 195 SCOTUS rows carry parallel reporter citations in the `citations` column.
3. `uv run fedcourts query --court scotus --era 2020s --limit 25`
   - Stderr: `ranged corpus reads: 13 GET(s), 3407872 byte(s)`
   - Result: Returned 25 recent resolved 2020s SCOTUS rows (primarily early-December 2026 resolved applications and cert petitions).
4. `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 25`
   - Stderr: `ranged corpus reads: 28 GET(s), 7340032 byte(s)`
   - Result: Returned 25 recent granted SCOTUS cases in OT2025–OT2026 (`25-1236`, `25-944`, `26-239`, etc.).
5. `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 30`
   - Stderr: `ranged corpus reads: 14 GET(s), 3670016 byte(s)`
   - Result: Returned 30 recent granted SCOTUS cases; extracted `(docket_number, petitioner_title, distribution_count, date_cert_granted)`, showing 16 of 18 granted cert petitions in that window had `distribution_count >= 2`, including all four post-Long-Conference federal grants (`26-239`, `26-204`, `25-1103`, `25-1343`) at `distribution_count = 2`.

## 2. CourtListener MCP Server

1. `mcp_courtlistener_search(type="o", court="ca3", case_name="Khalil v. President", num_results=5, fields=["caseName", "citation", "dateFiled", "cluster_id", "opinions", "docketNumber"])`
   - Result: Returned 2 clusters in Third Circuit No. 25-2162: the May 22, 2026 denial of rehearing en banc (`176 F.4th 295`, `cluster_id: 10863452`, opinion `11560734` by Judge Hardiman and dissent `11560735` by Judge Krause joined by Judges Restrepo and Freeman) and the January 15, 2026 panel decision (`opinion_id: 11241527`).
2. `mcp_courtlistener_search(type="o", court="ca2", case_name="Mahdawi v. Trump", num_results=5, fields=["caseName", "citation", "dateFiled", "cluster_id", "docketNumber"])`
   - Result: Returned 3 Second Circuit clusters in No. 25-1113: *Öztürk v. Hyde; Mahdawi v. Trump*, `155 F.4th 187` (filed `2025-09-19`, `cluster_id: 10674324`); *Mahdawi v. Trump*, `136 F.4th 443` (filed `2025-05-09`, `cluster_id: 10581661`); and *Mahdawi v. Trump* (filed `2026-07-21`, `cluster_id: 10933319`).
3. `mcp_courtlistener_search_document(opinion_id=[11241527, 11560735], query="1252(b)(9)", snippet_size=300)`
   - Result: Returned `"No text is available for this document."` for both Third Circuit opinion IDs.
4. `mcp_courtlistener_search_document(opinion_id=10933319, query="1252", snippet_size=300)`
   - Result: Returned `HTTP 404: {'detail': 'No Opinion matches the given query.'}` (`10933319` was a cluster ID rather than an opinion ID).
5. `mcp_courtlistener_search(type="o", court="scotus", citation="583 U.S. 281", num_results=3, fields=["caseName", "citation", "dateFiled", "cluster_id", "opinions"])`
   - Result: Returned *Jennings v. Rodriguez*, `583 U.S. 281` (filed `2018-02-27`, `cluster_id: 4471245`, lead `opinion_id: 4248498`).
6. `mcp_courtlistener_search_document(opinion_id=4248498, query="1252(b)(9)", snippet_size=350)`
   - Result: Returned 20 of 47 matching excerpts in *Jennings v. Rodriguez*, confirming the exact scope of Justice Alito's Part II three-Justice plurality opinion reserving challenges to initial detention or commencement of removal and Justice Thomas's concurrence (joined by Justice Gorsuch) reading § 1252(b)(9) to bar habeas detention challenges pending removal proceedings.

## 3. Web Search MCP Server (`mcp_websearch_web_search`)

1. `mcp_websearch_web_search(query='"26-530" "Khalil v. Trump" supreme court docket 2026', max_results=5)`
   - Result: Returned `supremecourt.gov` docket for No. 26-530 (confirming Oct. 19, 2026 petition, Nov. 20 Brief for Federal Respondents, Nov. 20 Free Speech for People amicus brief, and Dec. 7, 2026 reply of Mahmoud Khalil) and SCOTUSblog's QP listing for No. 26-530.
2. `mcp_websearch_web_search(query='"26-380" "Trump v. Suri" OR "Badar Khan Suri" supreme court 2026', max_results=5)`
   - Result: Returned `supremecourt.gov` docket for No. 26-380 (confirming filings through Dec. 8, 2026 reply); also returned a search snippet from `llmodds.com/market/khan-suri-supreme-court-grants-review-by-jan-31-2027` containing third-party model commentary (not opened, completely disregarded, and disclosed in `flags.json` under `forecast-exposure`).
3. `mcp_websearch_web_search(query='"26-530" "Brief for the Respondents" OR "Brief for Federal Respondents" "Suri" "26-380"', max_results=5)`
   - Result: Returned `supremecourt.gov` docket pages for Nos. 26-530 and 26-380.
4. `mcp_websearch_web_search(query='"26-530" "Khalil" "DISTRIBUTED for Conference" OR "Brief for the Respondents" 2026', max_results=5)`
   - Result: Returned SCOTUSblog and `ccrjustice.org` PDF listing for the Solicitor General's Brief for the Respondents in No. 26-530; also surfaced a snippet from `llmodds.com/market/khalil-supreme-court-grants-review-by-mar-31-2027` noting the government's Nov. 20 response in No. 26-530 agreed certiorari should be granted alongside *Suri* (third-party forecast odds in snippet completely disregarded and disclosed in `flags.json` under `forecast-exposure`).
5. `mcp_websearch_web_search(query='"26-426" "DHS v. D.V.D." OR "Department of Homeland Security v. D.V.D." oral argument December 9 2026', max_results=5)`
   - Result: Returned Supreme Court Case Tracker and legal coverage confirming *Department of Homeland Security v. D.V.D.*, No. 26-426, was argued December 9, 2026 on three QPs involving third-country removals under 8 U.S.C. § 1231(b), § 1252(f)(1), and district-court jurisdiction.
6. `mcp_websearch_web_search(query='site:ccrjustice.org OR site:supremecourt.gov "26-530" "26-380" "Suri"', max_results=5)`
   - Result: Returned `supremecourt.gov` docket for No. 26-380 (showing Dec. 9, 2026 distribution for Jan. 8, 2027 Conference) and the Oct. 20, 2026 Iowa et al. 22-State amicus brief PDF on `supremecourt.gov`.
7. `mcp_websearch_web_search(query='"26-530" "Trump v. Suri" "Brief for the Respondents" -site:llmodds.com', max_results=5)`
   - Result: Returned ACLU-hosted PDF snippet of Suri's Nov. 20, 2026 Brief in Opposition in No. 26-380 and SCOTUSblog's page for No. 26-530.
8. `mcp_websearch_web_search(query='site:supremecourt.gov/docket/docketfiles/html/public/26-530.html "DISTRIBUTED" OR "Dec 09 2026"', max_results=5)`
   - Result: Returned `supremecourt.gov` docket snippet for No. 26-530 through Dec. 7, 2026 reply (no `DISTRIBUTED` line visible in snippet).
9. `mcp_websearch_web_search(query='site:ccrjustice.org/sites/default/files/attach/2026/12/26-530 "Suri" OR "26-380" OR "grant"', max_results=5)`
   - Result: Returned 0 results (`[]`).
