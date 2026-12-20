# Retrieval Log — `scotus/9026000493` (`evt-petition-disposition`)

Mode in `record/context.json`: `forward` (`snapshot_date: "2026-12-07"`, `cutoff: null`). No outcome or third-party forecast of this case was sought or encountered.

## 1. Local `fedcourts` CLI Calls

1. `uv run fedcourts paths --court "scotus" --docket "9026000493" --event "evt-petition-disposition" --role predictor`
   - Result: Resolved `case_id` (`scotus/9026000493`), corpus path, and `event.yaml` path (0 ranged reads).
2. `uv run fedcourts query --help`
   - Result: Printed CLI filter options including `--docket-number`, `--court`, `--disposition`, and `--era` (0 ranged reads).
3. `uv run fedcourts query --court scotus --docket-number 26-644`
   - Transfer: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - Result: Returned 1 open row (`scotus/9026000644`, `Marin Lopez, et al. v. Eduardo Ramirez, et al.`, filed `2026-11-17`, petitioner counsel `Paul Whitfield Hughes III`, `distribution_count: 0`, `salience_score: 0.0337`, `salience_selected: false`).
4. `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 5`
   - Transfer: `ranged corpus reads: 35 GET(s), 9109504 byte(s)`
   - Result: Returned 5 resolved 2020s granted SCOTUS cert rows (led by `scotus/73272488`, `James P. Abrams v. United States`).
5. `uv run fedcourts query --court scotus --disposition denied --era 2020s --limit 5`
   - Transfer: Executed in the same compound shell command immediately after query #4 (ranged-read stderr line emitted after the stdout truncation boundary; same ranged backend).
   - Result: Returned 5 resolved 2020s denied SCOTUS cert rows.

## 2. CourtListener MCP Calls

1. `mcp_courtlistener_search(type="r", court="txsd", docket_number="7:20-cv-00033", fields=["docket_id", "caseName", "docketNumber", "dateFiled", "dateTerminated", "assignedTo"])`
   - Result: Returned 1 RECAP docket (`docket_id: 16802039`, `Lopez v. Rio Grande City Consolidated Independent School District`, `dateFiled: "2020-02-04"`, `dateTerminated: null`).
2. `mcp_courtlistener_get_endpoint_item(endpoint_id="dockets", item_id=73128952, fields=["id", "case_name", "docket_number", "date_filed", "date_terminated"])`
   - Result: Returned Fifth Circuit docket `73128952` (`Lopez v. Ramirez`, `25-40170`, `date_terminated: null`).
3. `mcp_courtlistener_search(type="o", court="scotus", case_name="Geo Group v. Menocal", fields=["caseName", "citation", "dateFiled", "cluster_id", "opinions"])`
   - Result: Returned 4 cluster entries for `Geo Group, Inc. v. Alejandro Menocal` (decided `2026-02-25`, `146 S. Ct. 774`, clusters `11075703`, `10800194`, etc., confirming majority and Thomas/Alito concurrences).
4. `mcp_courtlistener_search(type="o", court="ca5", case_name="Wertenbroch v. Hardeman", fields=["caseName", "citation", "dateFiled", "cluster_id", "opinions"])`
   - Result: Returned 1 published opinion (`Wertenbroch v. Hardeman`, `178 F.4th 186`, 5th Cir. `2026-06-03`, cluster `10869840`, opinion `11565321`).
5. `mcp_courtlistener_search(type="rd", docket_number="7:20-cv-00033", entry_date_filed_after="2026-04-01", order_by="entry_date_filed desc", fields=["entry_date_filed", "document_number", "description", "short_description"])`
   - Result: Returned 7 SDTX docket entries between `2026-08-04` and `2026-11-20` (Notice of Reassignment, USCA Orders, Set/Reset Deadlines, Mail Returned Undeliverable, Status Report, Oral Order), confirming no post-remand motion to dismiss or qualified-immunity order had been entered.
6. `mcp_courtlistener_search_document(opinion_id=11550979, query="category")`
   - Result: Error `"No text is available for this document."` (`11550979` in cluster `11075703` carried no full text; retried on slip-opinion id `11266870` below).
7. `mcp_courtlistener_search(type="o", q=""qualified immunity" "mediation" "collateral order"", num_results=15, fields=["caseName", "court_id", "dateFiled", "citation", "snippet"])`
   - Result: Returned 22 total matches (15 shown), including `Lopez v. Ramirez`, `181 F.4th 593` (5th Cir. 2026); `Ellis v. Salt Lake City Corp.`, `147 F.4th 1206` (10th Cir. 2025); and `Machelle Pearson v. MDOC`, `170 F.4th 1027` (6th Cir. 2026).
8. `mcp_courtlistener_call_endpoint(endpoint_id="docket-entries", num_results=20, query={"docket": 16802039, "date_filed__gte": "2026-04-01", "fields": ["id", "entry_number", "date_filed", "description", "recap_documents"]})`
   - Result: Returned full RECAP entry metadata for the post-April 2026 SDTX entries (`is_available: false` on Doc. 157 Status Report and Nov. 20, 2026 Oral Order).
9. `mcp_courtlistener_search_document(opinion_id=11266870, query="category")`
   - Result: Returned 4 snippets from `Geo Group, Inc. v. Menocal` (`total_chars: 91483`), confirming the Court's restatement that collateral-order decisions are identified "by category, not case-specific circumstances."
10. `mcp_courtlistener_search(type="o", citation="147 F.4th 1206", fields=["caseName", "opinions", "cluster_id"])`
    - Result: Returned `Ellis v. Salt Lake City Corporation` (10th Cir. `2025-08-05`, cluster `10647959`, opinion `11856571`).
11. `mcp_courtlistener_search(type="o", citation="170 F.4th 1027", fields=["caseName", "opinions", "cluster_id"])`
    - Result: Returned `Machelle Pearson v. MDOC` (6th Cir. `2026-03-26`, cluster `10816966`, opinions `11855335`, `11855336`).
12. `mcp_courtlistener_search(type="o", citation="91 F.3d 1445", fields=["caseName", "court_id", "dateFiled", "citeCount", "cluster_id", "opinions"])`
    - Result: Returned `In re Bouchard Transportation Co. v. Florida Department of Environmental Protection`, `91 F.3d 1445` (11th Cir. `1996-08-20`, `citeCount: 52`).
13. `mcp_courtlistener_search(type="o", docket_number="25-40170", fields=["caseName", "dateFiled", "citation", "cluster_id", "opinions"])`
    - Result: Returned `Lopez v. Ramirez`, `181 F.4th 593` (5th Cir. `2026-07-09` en banc denial and dissents; the withdrawn April 1, 2026 panel opinion was not separately indexed).
14. `mcp_courtlistener_search(type="o", q=""91 F.3d 1445" "qualified immunity"", num_results=15, fields=["caseName", "court_id", "dateFiled", "citation"])`
    - Result: Returned 7 opinions citing *Bouchard* alongside qualified immunity, identifying `Jeffrey Paul Howe v. City of Enterprise`, `861 F.3d 1300` (11th Cir. `2017-07-06`).
15. `mcp_courtlistener_search(type="o", citation="861 F.3d 1300", fields=["caseName", "cluster_id", "opinions"])`
    - Result: Returned cluster `4406633` and opinion `4183886` for `Howe v. City of Enterprise`.
16. `mcp_courtlistener_read_document(opinion_id=4183886)`
    - Result: Returned full opinion text (`9,986` chars) of `Howe v. City of Enterprise`, `861 F.3d 1300` (11th Cir. 2017), confirming the Eleventh Circuit extended *Bouchard Transportation* to qualified-immunity motions deferred pending settlement discussions and Rule 26(f) discovery planning.

## 3. Open-Web Searches

- None attempted.
