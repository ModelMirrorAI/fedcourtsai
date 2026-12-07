# Retrieval Log

Mode: `forward` (`snapshot_date: 2026-12-07`, `cutoff: 2026-12-08`). All external lookups stayed strictly within pre-decision docket facts, companion petitions, and historical corpus priors.

## 1. Local Corpus CLI (`fedcourts`)

1. `uv run fedcourts paths --court "scotus" --docket "9026000201" --event "evt-order-relist-disposition" --role predictor` (chained with `env` check and `uv run fedcourts query --help`)
   - Resolved case/event paths and printed `fedcourts query` flag documentation.
2. `uv run fedcourts query --court scotus --docket-number "25-1325"` (chained in one shell command with `--docket-number "24-429"`, `"24A287"`, and `"26-334"`)
   - `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - Returned `scotus/73500226` (*Oklahoma v. United States*, No. 25-1325, Sixth Circuit No. 22-5487, `distribution_count: 2`, `distributed_for_conference: "2026-12-04"`, `disposition: null`); combined output truncated after the first full JSON row.
3. `uv run fedcourts query --case-id "scotus/73500226" --entries` (chained with `uv run fedcourts query --court scotus --party "Horseracing" --filed-after 2026-01-01 --limit 20`)
   - Failed immediately with CLI usage error: `No such option: --case-id` (second chained command did not execute).
4. `uv run fedcourts query --court scotus --docket-number "26-430" --full` (chained with `--docket-number "25-1325" --full`)
   - `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Returned `scotus/9026000430` (*National Horsemen's Benevolent and Protective Association, et al. v. Horseracing Integrity and Safety Authority, Incorporated, et al.*, No. 26-430, filed `2026-09-30`, `distribution_count: 2`, `distributed_for_conference: "2026-12-11"`, `disposition: null`).
5. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 10` (chained with `--disposition gvr --limit 10`)
   - `ranged corpus reads: 39 GET(s), 10158080 byte(s)`
   - Returned recent 2020s SCOTUS granted petitions (including *James P. Abrams v. United States*, No. 25-1236, granted `2026-12-04` with `distribution_count: 3`).

## 2. CourtListener MCP (`courtlistener`)

1. `mcp_courtlistener_search(type="o", case_name="Walmsley v. Federal Trade Commission", filed_after="2025-07-01", fields=["caseName", "court", "dateFiled", "docketNumber", "citation", "status"])`
   - Returned `count: 0`, `results: []` (`query_id: 83a97189`), indicating no post-remand Eighth Circuit opinion in *Walmsley* was indexed.
2. `mcp_courtlistener_call_endpoint(endpoint_id="docket-entries", num_results=10, query={"docket": 67655496, "fields": ["id", "date_filed", "entry_number", "description"], "order_by": "-date_filed"})`
   - Returned `count: 117` (`query_id: 1c83113c`), showing the 10 latest entries in *Bill Walmsley v. FTC*, No. 23-2687 (8th Cir.): June 15–17, 2026 Rule 28(j) letters and October 30, 2026 DOJ counsel withdrawal/appearance entries, confirming the Eighth Circuit had not yet issued a remand decision.
3. `mcp_courtlistener_call_endpoint(endpoint_id="docket-entries", num_results=15, query={"docket": 67415386, "date_filed__gte": "2026-06-11", "fields": ["id", "date_filed", "entry_number", "description"], "order_by": "date_filed"})`
   - Returned `count: 8` (`query_id: dec66a3a`), showing post-opinion entries on Fifth Circuit docket No. 23-10520, including the July 13, 2026 unopposed motion to stay issuance of the mandate (entry 367) and the Fifth Circuit's stay of mandate pending certiorari.
4. `mcp_courtlistener_search(type="o", court="scotus", case_name="National Horsemen", fields=["caseName", "dateFiled", "docketNumber", "citation", "cluster_id"])`
   - Returned `count: 0`, `results: []` (`query_id: 83468c6f`).

## 3. Web Search MCP (`websearch`)

1. `mcp_websearch_web_search(query='"26-201" OR "26-199" "National Horsemen" Supreme Court', max_results=5)`
   - Returned 5 results: Gulf Coast Racing's consolidated response PDF on `supremecourt.gov`, a procedural docket summary for No. 26-199, and an Earthjustice litigation summary identifying the related cross-petition *National Horsemen's Benevolent & Protective Ass'n v. HISA*, No. 26-430. No forecasts or probability estimates appeared.
2. `mcp_websearch_web_search(query='"Walmsley" "Federal Trade Commission" "Eighth Circuit" 2026', max_results=5)`
   - Returned 5 results including the CourtListener docket URL (`docket/67655496`) for *Bill Walmsley v. FTC* (8th Cir. No. 23-2687) and background briefs from 2024.
3. `mcp_websearch_web_search(query='"25-1325" "Oklahoma v. United States" Supreme Court', max_results=5)`
   - Returned `supremecourt.gov` docket snippet for No. 25-1325 showing that *Oklahoma v. United States* was originally distributed September 16, 2026 for the October 9, 2026 Conference, rescheduled on September 21, 2026, and redistributed on November 4, 2026 for the December 4, 2026 Conference alongside Nos. 26-199 and 26-201, plus snippets of the government's October 13, 2026 opposition in the cross-petitions.
4. `mcp_websearch_web_search(query='"Horseracing Integrity" "Supreme Court" "December" 2026', max_results=5)`
   - Returned procedural docket tracker pages for No. 26-332 (updated November 12, 2026) and `supremecourt.gov` docket search entries; no forecasts or odds surfaced.
