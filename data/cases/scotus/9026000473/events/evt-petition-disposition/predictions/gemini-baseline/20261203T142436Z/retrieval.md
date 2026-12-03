# Retrieval Log

Mode: `forward` (`snapshot_date: 2026-12-03`, `cutoff: null`, `decided_before: null`). No lookups were attempted for this case (`Sligo Creek Center v. Department of Health and Human Services`, No. 26-473 / `scotus/9026000473` / CA4 No. 25-1669) or for any external forecasts of it. No web searches were run.

## Local CLI & Corpus Queries (`uv run fedcourts ...`)

1. `uv run fedcourts paths --court "scotus" --docket "9026000473" --event "evt-petition-disposition" --role predictor` and `uv run fedcourts query --help`
   - Resolved cell paths and inspected available `fedcourts query` flags.
2. `uv run fedcourts query --court scotus --citation "603 U.S. 109" --limit 25` (chained with `--party "Sun Valley"`, `--party "Axalta"`, `--party "Tobacco Barn"`)
   - Output stderr/note: `ranged corpus reads: 10 GET(s), 2621440 byte(s)` and `note: citations filter: only 195 row(s) in scope (scotus) carry any reporter citation at all, and the column holds a case's OWN parallel cites...` (0 rows returned).
   - The chained `--party "Sun Valley"` call exited with CLI usage error `No such option: --party` (`fedcourts query` has no party-name filter), preventing the remaining two chained `--party` calls from executing.
3. `uv run fedcourts query --court scotus --docket-number "25-966" --include-open` (chained with `uv run fedcourts query --court scotus --disposition gvr --era 2020s --limit 10`)
   - Output stderr: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`.
   - Returned open SCOTUS merits row `scotus/73281007` (*Department of Labor, et al. v. Sun Valley Orchards, LLC*, No. 25-966) and 10 resolved 2020s GVR rows.
4. `uv run fedcourts query --court scotus --attorney "Oliver James Dunford" --include-open --limit 20` (chained with `--attorney "D. John Sauer" --disposition gvr --limit 20`)
   - Exited with CLI usage error `No such option: --attorney`, preventing the chained second command from running.
5. `uv run fedcourts query --court scotus --disposition gvr --era 2020s --limit 15`
   - Output stderr: `ranged corpus reads: 2 GET(s), 524288 byte(s)`.
   - Returned 15 resolved 2020s SCOTUS `gvr` priors (`25-1421`, `26-5528`, `25-442`, etc.).
6. `uv run fedcourts query --court scotus --disposition gvr --era 2020s --limit 3`
   - Output stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`.
   - Inspected full JSON schema (`distribution_count`, `cvsg_date`, `salience_score`) on 3 resolved GVR rows (`25-1421`, `26-5528`, `25-442`).

## CourtListener MCP Calls

1. `mcp_courtlistener_search` (`type="oa"`, `case_name="Sun Valley Orchards"`, `fields=["caseName","court_id","docketNumber","dateFiled","dateArgued","id","docket_id"]`)
   - Returned 2 oral argument records, including *Department of Labor v. Sun Valley Orchards, LLC*, SCOTUS No. 25-966 (`id=107542`, `dateArgued="2026-11-10"`), plus a warning that `dateFiled` is not a valid `oa` field.
2. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `q='"Jarkesy" AND ("AT&T" OR "Verizon")'`, `fields=["caseName","citation","dateFiled","cluster_id","opinions","docketNumber"]`)
   - Returned 3 SCOTUS opinion clusters, led by *FCC v. AT&T*, No. 25-406 (`cluster_id=10870061`, `opinion_id=11337518`, decided `2026-06-04`).
3. `mcp_courtlistener_search` (`type="o"`, `case_name="Texas Tobacco Barn"`, `fields=["caseName","citation","court_id","dateFiled","cluster_id","opinions","docketNumber"]`)
   - Returned 1 opinion cluster: *Texas Tobacco Barn v. HHS*, 5th Cir. No. 25-60200 (`cluster_id=10883010`, decided `2026-06-30`).
4. `mcp_courtlistener_read_document` (`opinion_id=11337518`, `chunk_index=[0, 1]`, `chunk_size=8000`)
   - Read opening syllabus chunks of *FCC v. AT&T*, No. 25-406 (`total_chars=71990`), confirming it resolved the § 504(a) de novo collection-trial issue rather than *Atlas Roofing* / public rights.
5. `mcp_courtlistener_get_endpoint_item` (`endpoint_id="audio"`, `item_id=107542`, `fields=["id","case_name","date_argued","stt_transcript","stt_status"]`)
   - Failed with validation error: `Invalid fields: ['date_argued']`.
6. `mcp_courtlistener_search` (`type="d"`, `court="scotus"`, `q='"Axalta" OR "Tobacco Barn" OR "Atlas Roofing"'`, `fields=["caseName","docketNumber","dateFiled","docket_id"]`)
   - Returned 0 SCOTUS docket results.
7. `mcp_courtlistener_get_endpoint_item` (`endpoint_id="audio"`, `item_id=107542`, `fields=["id","case_name","stt_status","stt_transcript"]`)
   - Succeeded; returned speech-to-text transcript (101,423 characters) of the November 10, 2026 SCOTUS oral argument in *Department of Labor v. Sun Valley Orchards, LLC*, No. 25-966.
8. `mcp_courtlistener_search` (`type="d"`, `case_name="Axalta Coating"`, `fields=["caseName","court_id","docketNumber","dateFiled","docket_id"]`)
   - Returned 40 dockets, including *Axalta Coating Systems LLC v. FAA*, 3d Cir. No. 23-2376 (`docket_id=68129766`), and no SCOTUS docket.
9. `mcp_courtlistener_search` (`type="d"`, `case_name="Texas Tobacco Barn"`, `fields=["caseName","court_id","docketNumber","dateFiled","docket_id"]`)
   - Returned 1 docket: *Texas Tobacco Barn v. HHS*, 5th Cir. No. 25-60200 (`docket_id=71164451`), and no SCOTUS docket.
10. `mcp_courtlistener_search` (`type="d"`, `court="scotus"`, `q='"Tobacco Barn" OR "25-60200" OR "23-2376"'`, `fields=["caseName","docketNumber","dateFiled","docket_id"]`)
    - Returned 0 results.
11. `mcp_courtlistener_get_endpoint_schema` (`endpoint_id="docket-entries"`)
    - Retrieved parameter and field schema for `docket-entries`.
12. `mcp_courtlistener_call_endpoint` (`endpoint_id="docket-entries"`, `num_results=10`, `query={"docket": 68129766, "fields": ["date_filed", "description", "entry_number"], "order_by": "-date_filed"}`)
    - Returned latest 10 entries in *Axalta Coating Systems LLC v. FAA* (3d Cir. No. 23-2376), confirming mandate issued Sept. 5, 2025 with no cert petition.
13. `mcp_courtlistener_call_endpoint` (`endpoint_id="docket-entries"`, `num_results=10`, `query={"docket": 71164451, "fields": ["date_filed", "description", "entry_number"], "order_by": "-date_filed"}`)
    - Returned latest 10 captured RECAP entries (through Feb. 2, 2026 oral argument) in *Texas Tobacco Barn v. HHS* (5th Cir. No. 25-60200).
14. `mcp_courtlistener_read_document` (`opinion_id=11337518`, `chunk_index=[0, 1]`, `chunk_size=5000`)
    - Re-read opening syllabus chunks of *FCC v. AT&T* at 5,000-character chunk size to inspect complete syllabus holding.
15. `mcp_courtlistener_search` (`type="d"`, `court="scotus"`, `party_name="Tobacco Barn"`, `filed_after="2026-06-30"`, `fields=["caseName","docketNumber","dateFiled","docket_id"]`)
    - Returned 0 results.
16. `mcp_courtlistener_search` (`type="d"`, `court="scotus"`, `party_name="Sun Valley"`, `filed_after="2026-01-01"`, `fields=["caseName","docketNumber","dateFiled","docket_id"]`)
    - Returned 0 results.
