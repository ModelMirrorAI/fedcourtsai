# Retrieval Log (`scotus/9026000536`, `evt-order-call-for-response-disposition`)

Mode: `forward` (`decided_before: null`, `cutoff: "2026-12-11"`). All external lookups were confined to corpus base-rate/prior queries, primary federal court dockets and opinions on CourtListener, and `supremecourt.gov` / primary appellate docket records. No third-party forecasts or case-outcome predictions were sought or encountered.

## 1. `fedcourts` CLI Calls

1. `uv run fedcourts paths --court "scotus" --docket "9026000536" --event "evt-order-call-for-response-disposition" --role predictor`
   - Result: Resolved `case_id scotus/9026000536`, `corpus corpus/corpus.db`, and event path; confirmed `DECIDED_BEFORE` and `REPLAY_CUTOFF` unset (`forward` mode).
2. `uv run fedcourts query --help`
   - Result: Printed CLI usage and filter flags for `fedcourts query`.
3. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 10 && uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 10`
   - Transfer (`stderr` / stats): `ranged corpus reads: 41 GET(s), 10682368 byte(s)` (first query; second query served from cached/local slice with `0 GET(s), 0 byte(s)` or within combined output).
   - Result: Retrieved 10 recent 2020s SCOTUS cert grants and 10 recent 2020s SCOTUS cert denials for docket-signal comparison.
4. `uv run fedcourts query --court scotus --docket-number 25-1017 && uv run fedcourts query --court scotus --docket-number 25-1019 && uv run fedcourts query --court scotus --docket-number 25-1022`
   - Transfer: `ranged corpus reads: 18 GET(s), 4718592 byte(s)` (on first command; `0 GET(s), 0 byte(s)` on subsequent commands).
   - Result: Retrieved *Republican National Committee v. Mi Familia Vota* (`25-1017`, `cvsg_date: 2026-05-04`, `disposition: "granted"` on `2026-06-29`) and companion petitions *Petersen v. Mi Familia Vota* (`25-1019`, open) and *Mi Familia Vota v. RNC* (`25-1022`, open).
5. `uv run fedcourts query --court scotus --docket-number 25-962 && uv run fedcourts query --court scotus --docket-number 25-967`
   - Transfer: `ranged corpus reads: 0 GET(s), 0 byte(s)`.
   - Result: Retrieved *Republican National Committee v. Bette Eakin* (`25-962`) and *Pennsylvania v. Bette Eakin* (`25-967`), showing `cvsg_date: "2026-06-29"` and open disposition status.
6. `uv run fedcourts query --court scotus --citation "89 F.4th 459" --limit 5 && uv run fedcourts query --court scotus --citation "97 F.4th 120" --limit 5`
   - Transfer: `ranged corpus reads: 7 GET(s), 1835008 byte(s)` and `ranged corpus reads: 0 GET(s), 0 byte(s)`.
   - Result: Returned 0 rows with CLI note explaining `--citation` matches a case's own parallel reporter citations rather than cited authorities.

## 2. CourtListener MCP Calls

1. `mcp_courtlistener_search(type="o", citation="89 F.4th 459", fields=["caseName","citation","cluster_id","court_id","dateFiled","docketNumber"])`
   - Result: 1 match — *Vote.Org v. Paxton* (*Callanen*), `89 F.4th 459` (5th Cir. Dec. 15, 2023, No. `22-50536`, `cluster_id: 9452782`).
2. `mcp_courtlistener_search(type="o", court="ca11", docket_number="23-13727", fields=["caseName","citation","cluster_id","court_id","dateFiled","docketNumber"])`
   - Result: 0 opinion matches (confirming no published Eleventh Circuit opinion yet in `No. 23-13727`).
3. `mcp_courtlistener_search(type="r", court="arwd", docket_number="5:24-cv-05121", fields=["caseName","court_id","dateFiled","dateTerminated","docketNumber","docket_id"])`
   - Result: 1 RECAP docket — *Get Loud Arkansas v. Thurston*, W.D. Ark. `5:24-cv-05121`, `docket_id: 68831574`, `dateFiled: "2024-06-05"`, `dateTerminated: null`.
4. `mcp_courtlistener_call_endpoint(endpoint_id="docket-entries", num_results=15, query={"docket": 68831574, "fields": ["entry_number","date_filed","description"], "order_by": "-date_filed"})`
   - Result: 112 entries total on W.D. Ark. `5:24-cv-05121`, latest entry #99 filed `2026-10-23` (blank entry-level description; document-level descriptions fetched below).
5. `mcp_courtlistener_search(type="o", court="scotus", filed_after="2022-01-01", q='"Callanen" OR "10101(a)(2)(B)" OR "Mi Familia Vota" OR "Materiality Provision"', fields=["caseName","citation","cluster_id","dateFiled","docketNumber"])`
   - Result: 732 broad SCOTUS hits (parentheses in statutory citation caused broad token matching).
6. `mcp_courtlistener_search(type="o", court=["ca1",...,"cadc"], filed_after="2023-12-01", q='"10101(a)(2)(B)"', fields=["caseName","citation","cluster_id","court_id","dateFiled","docketNumber"])`
   - Result: 0 matches (quoted parenthetical punctuation not matched in search index).
7. `mcp_courtlistener_call_endpoint(endpoint_id="recap-documents", num_results=15, query={"docket_entry__docket": 68831574, "fields": ["id","docket_entry","document_number","description","is_available"], "order_by": "-id"})`
   - Result: Validation error (`docket_entry` is not a valid selectable field on `recap-documents`).
8. `mcp_courtlistener_search(type="o", court=["ca1",...,"cadc"], filed_after="2023-12-01", q='"10101" AND "material" AND ("signature" OR "qualified")', fields=["caseName","citation","cluster_id","court_id","dateFiled","docketNumber"])`
   - Result: 0 matches.
9. `mcp_courtlistener_search(type="o", court="scotus", case_name="Callanen", fields=["caseName","citation","cluster_id","dateFiled","docketNumber"])`
   - Result: 0 matches (no SCOTUS opinion/order under *Callanen*).
10. `mcp_courtlistener_search(type="o", court="scotus", filed_after="2023-01-01", q='"Callanen" OR "Materiality Provision" OR "Eakin" OR "Migliori"', fields=["caseName","citation","cluster_id","dateFiled","docketNumber"])`
    - Result: Upstream CourtListener HTTP 502 error.
11. `mcp_courtlistener_call_endpoint(endpoint_id="recap-documents", num_results=15, query={"docket_entry__docket": 68831574, "fields": ["id","document_number","attachment_number","description","is_available","date_created"], "order_by": "-id"})`
    - Result: Returned recent W.D. Ark. `5:24-cv-05121` document entries: Doc 94 (`2026-05-29`, USCA Mandate), Docs 95–97 (`2026-06`, extension and attorney withdrawal motions/orders), and Doc 99 (`2026-10-23`, Petition for Writ of Certiorari - Filed). Confirmed no summary-judgment or final-judgment order has been entered in the district court.
12. `mcp_courtlistener_search(type="o", filed_after="2023-12-01", q='"Materiality Provision"', fields=["caseName","citation","cluster_id","court_id","dateFiled","docketNumber"])`
    - Result: 27 opinions, including *Get Loud Arkansas v. Cole Jester*, `171 F.4th 1058` (8th Cir. 2026-03-31); *Vote.Org v. Paxton*, `89 F.4th 459` (5th Cir. 2023-12-15); *United States v. Paxton*, `148 F.4th 335` (5th Cir. 2025-08-04); *Pa. State Conf. of NAACP Branches v. Northampton Cnty. Bd. of Elections*, `97 F.4th 120` (3d Cir. 2024-03-27); *Bette Eakin v. Adams Cnty. Bd. of Elections*, `149 F.4th 291` (3d Cir. 2025-08-26); and *Mi Familia Vota v. Fontes*, `129 F.4th 691` (9th Cir. 2025-02-25).
13. `mcp_courtlistener_call_endpoint(endpoint_id="clusters", query={"id": 10660943, "fields": ["id","case_name","date_filed","sub_opinions"]})`
    - Result: Confirmed cluster metadata for *Bette Eakin v. Adams County Board of Elections* (`2025-08-26`).
14. `mcp_courtlistener_get_endpoint_item(endpoint_id="dockets", item_id=68005296, fields=["id","case_name","docket_number","date_filed","date_terminated","date_argued"])`
    - Result: *Disability Rights Florida v. Secretary, State of Florida*, No. `23-13727` (11th Cir.), `date_filed: "2023-11-13"`, `date_argued: "2025-05-08"`, `date_terminated: null`.
15. `mcp_courtlistener_call_endpoint(endpoint_id="docket-entries", num_results=10, query={"docket": 68005296, "fields": ["entry_number","date_filed","description"], "order_by": "-date_filed"})`
    - Result: Confirmed `No. 23-13727` (11th Cir.) remains pending undecided after May 8, 2025 oral argument, with Rule 28(j) supplemental authority letters filed April 2–11, 2026 addressing *Get Loud Arkansas v. Jester*.

## 3. Web Search MCP Calls (`websearch`)

1. `mcp_websearch_web_search(query='"Disability Rights Florida" "23-13727" "wet signature" OR "10101"', max_results=5)`
   - Result: Surfaced DOJ amicus brief and appellate briefs in *Disability Rights Florida v. Secretary, State of Florida*, No. `23-13727` (11th Cir.), confirming wet-signature Materiality Provision and threshold statutory issues.
2. `mcp_websearch_web_search(query='site:supremecourt.gov "Vote.org" OR "Eakin" OR "Mi Familia Vota" "10101" OR "certiorari"', max_results=5)`
   - Result: Surfaced `supremecourt.gov` cert petition and merits briefs in *RNC v. Mi Familia Vota*, No. `25-1017`.
3. `mcp_websearch_web_search(query='site:supremecourt.gov "25-1017" OR "25-1019" "10101" OR "Materiality"', max_results=5)`
   - Result: Surfaced `25-1017` appendix and SG CVSG brief showing SG recommended granting `25-1017` (NVRA) and denying `25-1019` / `25-1022`.
4. `mcp_websearch_web_search(query='site:supremecourt.gov "Vote.org v. Callanen" OR "United States v. Paxton" OR "Eakin v. Adams" "10101"', max_results=5)`
   - Result: Surfaced `supremecourt.gov` Brief in Opposition in *RNC v. Bette Eakin* / *Pennsylvania v. Bette Eakin*, Nos. `25-962` & `25-967`.
5. `mcp_websearch_web_search(query='site:supremecourt.gov "26-536" "Jester"', max_results=5)`
   - Result: Surfaced `supremecourt.gov` public docket page for `26-536` (confirming no filings after the Dec. 10, 2026 Response Requested entry) and the Nov. 23, 2026 RNC/RITE cert-stage amicus brief PDF snippet.
6. `mcp_websearch_web_search(query='site:supremecourt.gov "25-962" "Solicitor General" OR "United States" "Eakin"', max_results=5)`
   - Result: Surfaced `25-962` filings confirming *Eakin* (`149 F.4th 291`) held Pennsylvania's mail-ballot envelope date rule unconstitutional under the First and Fourteenth Amendments (*Anderson-Burdick*), not under 52 U.S.C. § 10101(a)(2)(B).
7. `mcp_websearch_web_search(query='site:supremecourt.gov "docketfiles/html/public/25-962" OR "docketfiles/html/public/25-967"', max_results=5)`
   - Result: Surfaced `supremecourt.gov` docket HTML snippets for `25-962` and `25-967`.
8. `mcp_websearch_web_search(query='site:supremecourt.gov "25-1019" "QUESTION PRESENTED" OR "Materiality" "Mi Familia Vota"', max_results=5)`
   - Result: Surfaced `25-1017` / `25-1019` QP PDF (`25-01017qp.pdf`) and briefs confirming `25-1017` was granted solely on NVRA documentary proof of citizenship, while `25-1019` (*Petersen*) raised the ungranted Materiality Provision birthplace question.
9. `mcp_websearch_web_search(query='site:supremecourt.gov "25-1019" "10101" "Mi Familia"', max_results=5)`
   - Result: Surfaced `25-1017` / `25-1019` Brief in Opposition confirming scope of claims below.
10. `mcp_websearch_web_search(query='site:supremecourt.gov "97 F.4th 120" OR "89 F.4th 459" OR "148 F.4th 335" "Petition" OR "Opposition"', max_results=5)`
    - Result: Confirmed no granted SCOTUS cert petition reviewing *Callanen* (`89 F.4th 459`), *Pa. State Conf. of NAACP* (`97 F.4th 120`), or *United States v. Paxton* (`148 F.4th 335`).
11. `mcp_websearch_web_search(query='"23-13727" "Disability Rights Florida" "11th Cir" 2025 OR 2026', max_results=5)`
    - Result: Identified CourtListener docket ID `68005296` for *Disability Rights Florida v. Secretary, State of Florida*, No. `23-13727` (11th Cir.).
