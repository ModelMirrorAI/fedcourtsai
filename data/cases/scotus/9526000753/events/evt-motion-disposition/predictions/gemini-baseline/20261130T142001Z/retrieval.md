# Retrieval Log

Mode: `forward` (`decided_before: null`). No web searches (`google_web_search` / `web_fetch`) were attempted. All external lookups used the `fedcourts` CLI and the CourtListener MCP server.

## 1. `fedcourts` CLI Lookups

1. `uv run fedcourts paths --court "scotus" --docket "9526000753" --event "evt-motion-disposition" --role predictor`
   - Returned case, corpus, and event paths (`scotus/9526000753`, `corpus/corpus.db`, `event.yaml`).
2. `uv run fedcourts query --help` (run twice, once full and once piped to `tail -n 30`)
   - Inspected CLI query options.
3. `uv run fedcourts query --court scotus --docket-number 26-6246`
   - Stderr: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - Returned Gonzalez's linked certiorari petition (`scotus/9026006246`, filed `2026-11-29`, open).
4. `uv run fedcourts query --court scotus --docket-number 26-76`
   - Stderr: `ranged corpus reads: 1 GET(s), 262144 byte(s)` (first call) and `ranged corpus reads: 0 GET(s), 0 byte(s)` (cached repeat inspect)
   - Returned *Michael James Jackson v. Florida* (`scotus/9026000076`), `distributed_for_conference: "2026-12-11"`, `distribution_count: 3`, `salience_score: 0.399`, open.
5. `uv run fedcourts query --court scotus --docket-number 26-78`
   - Stderr: `ranged corpus reads: 1 GET(s), 262144 byte(s)` (first call) and `ranged corpus reads: 0 GET(s), 0 byte(s)` (cached repeat inspect)
   - Returned *Michael H. Hunt v. Florida* (`scotus/9026000078`), `distributed_for_conference: "2026-12-11"`, `distribution_count: 2`, `salience_score: 0.083`, open.
6. `uv run fedcourts query --court scotus --docket-number 25-6623`
   - Stderr: `ranged corpus reads: 2 GET(s), 524288 byte(s)` / cached `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Returned *Hamed Kian v. Florida* (`scotus/73282277`), cert granted `2026-06-15`, non-capital Sixth Amendment jury-size case.
7. `uv run fedcourts query --court scotus --docket-number 25A926`
   - Stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)` (served from local/cached pages)
   - Returned *Melvin Trotter v. Florida, et al.* (`scotus/72322428`), capital stay application denied `2026-02-24`, `referred_to_court: true`, `response_requested: false`, `amicus_briefs: 0`.
8. `uv run fedcourts query --court scotus --docket-number 25-6853`
   - Stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Returned *Melvin Trotter v. Florida, et al.* (`scotus/73283127`), linked cert petition denied `2026-02-24`.
9. `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 15`
   - Stderr: `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
   - Returned 15 recent denied 2020s SCOTUS rows, including *Ian Buenaventura v. Leslie Buot* (`26A729`), *Thomas M. Overton v. Florida, et al.* (`26-6154` / `26A686`), and *Reinaldo Dennes v. Texas* (`26A716`).
10. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 15`
    - Stderr: `ranged corpus reads: 29 GET(s), 7602176 byte(s)`
    - Returned 15 recent granted 2020s SCOTUS rows (cert grants and *Mullin v. Friends of the Ruidosa Church*, `26A560`).
11. `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 80 | grep '"application_kind":"substantive"'`
    - Stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`
    - Returned substantive denied applications in the top 80 recent rows (`26A729`, `26A686` *Overton v. Florida*, `26A716` *Dennes v. Texas*).
12. `uv run fedcourts query --court scotus --era 2020s --include-applications --limit 100 | grep '"capital_case":true' | grep '"application_kind":"substantive"'`
    - Stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`
    - Returned recent substantive capital applications (`26A686` *Overton v. Florida*, denied `2026-11-19` with `referred_to_court: true`, `response_requested: false`, `response_filed_at: "2026-11-17"`, `amicus_briefs: 0`; and `26A716` *Dennes v. Texas*, denied `2026-11-19` with `referred_to_court: true`, `response_requested: false`, `amicus_briefs: 0`).
13. `uv run fedcourts query --court scotus --era 2020s --disposition granted --include-applications --limit 100 | grep '"application_kind":"substantive"'`
    - Stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`
    - Returned `26A560` (*Mullin v. Friends of the Ruidosa Church*, non-capital federal stay granted `2026-11-09`); zero capital stay grants in the top 100 recent granted rows.

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search(type="o", court="scotus", case_name="Trotter v. Florida", filed_after="2026-01-01", num_results=10)`
   - Returned 0 results (`query_id: c21e1758`).
2. `mcp_courtlistener_search(type="o", court="scotus", q=""application for stay of execution" Florida", filed_after="2025-01-01", num_results=20)`
   - Returned 0 results (`query_id: 0499de9c`).
3. `mcp_courtlistener_search(type="d", court="flsd", case_name="Gonzalez", docket_number="1:08-cv-22909", num_results=5)`
   - Returned 1 result (`query_id: 829ae465`): *Gonzalez v. Secretary, Florida Department of Corrections*, No. `1:08-cv-22909` (S.D. Fla., `docket_id: 12433250`), the federal habeas docket cited on page 1 of the stay application.
4. `mcp_courtlistener_get_endpoint_schema(endpoint_id="docket-entries")`
   - Retrieved schema for `docket-entries` endpoint.
5. `mcp_courtlistener_search(type="o", court="scotus", q="Trotter Florida Sotomayor", filed_after="2025-01-01", num_results=15)`
   - Returned 1 unrelated merits opinion (*Medina v. Planned Parenthood South Atlantic*, `606 U.S. 357`; `query_id: 377df578`).
6. `mcp_courtlistener_search(type="o", court="ca11", q="Guardado Florida", filed_after="2026-01-01", num_results=10)`
   - Returned 0 results (`query_id: 6e0c3079`).
7. `mcp_courtlistener_call_endpoint(endpoint_id="docket-entries", num_results=10, query={"docket": 12433250, "fields": ["id", "entry_number", "date_filed", "description"], "order_by": "-date_filed"})`
   - Returned recent entry metadata (entries 49–58, filed `2026-11-27` through `2026-11-30`, empty top-level descriptions; `query_id: dc414f4d`).
8. `mcp_courtlistener_search(type="o", court="scotus", docket_number="25-6853", num_results=5)`
   - Returned 0 results (`query_id: f9dfd520`).
9. `mcp_courtlistener_search(type="o", court="scotus", citation="140 S. Ct. 25", num_results=5)`
   - Returned 18 results matching `25` in parallel citations (`query_id: 2d498074`), none being *Bowles v. Florida*.
10. `mcp_courtlistener_search(type="rd", court="flsd", docket_number="1:08-cv-22909", entry_date_filed_after="2026-11-20", order_by="entry_date_filed desc", num_results=15)`
    - Returned 22 RECAP document entries (`query_id: ec16fef2`), confirming ECF No. 48 (`2026-11-24` order denying expedited stay motion), ECF Nos. 49–51 (`2026-11-27` emergency Rule 60(b) and stay motions), ECF No. 57 (`2026-11-29` order on emergency motions and motion to stay), and ECF No. 58 (`2026-11-30` Notice of Appeal).
11. `mcp_courtlistener_search(type="o", court="scotus", case_name="Bowles v. Florida", num_results=5)`
    - Returned 4 earlier *Bowles v. Florida* certiorari denial entries from 2002 and 2018 (`query_id: f8d704c9`).
12. `mcp_courtlistener_search(type="o", court="scotus", q="Bowles Florida Kafkaesque Sotomayor", filed_after="2019-08-01", filed_before="2019-09-01", num_results=5)`
    - Returned 0 results (`query_id: ef75c0e4`).
