# Retrieval Log

Mode: `forward` (`cutoff: 2026-12-30`). All lookups beyond the provisioned files under `data/cases/scotus/9026000799/` and committed workspace documentation/statpack files are listed below.

## Corpus CLI (`fedcourts`)

1. `uv run fedcourts paths --court "scotus" --docket "9026000799" --event "evt-petition-arrival-disposition" --role predictor` and `uv run fedcourts query --help`
   - Transfer: none (path resolution and CLI help output).
   - Returned: resolved predictor paths (`case_id: scotus/9026000799`, `corpus: corpus/corpus.db`, `event: .../event.yaml`) and `fedcourts query` flag documentation.
2. `uv run fedcourts query --court scotus --era 2020s --limit 10`
   - Transfer: `ranged corpus reads: 8 GET(s), 1900544 byte(s)`
   - Returned: 10 recent 2020s SCOTUS rows (recent December 2026 application dockets such as `26A859` and `26A886`).
3. `uv run fedcourts query --court scotus --originating-court ca3 --era 2020s --limit 10`
   - Transfer: none (CLI flag error: `No such option: --originating-court`).
   - Returned: CLI usage error listing valid filter options.
4. `uv run fedcourts query --court scotus --era 2020s --disposition denied --decided-before 2026 --limit 10`
   - Transfer: `ranged corpus reads: 26 GET(s), 6815744 byte(s)`
   - Returned: 10 resolved SCOTUS cert denials (including `25-1360` *Brumley v. Roake* and `25-1064` *GEO Group v. Nwauzor*), confirming `distribution_count` and `cvsg_date` representation on resolved cert rows.

## CourtListener MCP (`courtlistener`)

1. `mcp_courtlistener_search`: `{"type": "o", "court": "ca3", "case_name": "Doe v. Princeton", "num_results": 5, "fields": ["caseName", "dateFiled", "docketNumber", "citation", "cluster_id", "opinions"]}`
   - Returned: 4 Third Circuit opinions (`query_id: "8717ab0d"`), including *John Doe v. Princeton University*, 30 F.4th 335 (3d Cir. 2022) (`cluster_id: 6457423`, `opinion_id: 11583871`) and *John Doe v. Princeton University Trustees*, 184 F.4th 193 (3d Cir. July 21, 2026) (`cluster_id: 11068808`, `opinion_id: 11817786`, docket `25-2014`).
2. `mcp_courtlistener_get_endpoint_item`: `{"endpoint_id": "dockets", "item_id": 73338784, "fields": ["id", "case_name", "docket_number", "date_filed", "date_terminated", "panel_str"]}`
   - Returned: CourtListener docket metadata for Third Circuit No. `25-1804` (*Virgin Grand Estates v. Inter-Ocean Insurance*), confirming `panel_str: ""` and null filing/termination dates (consistent with `lower-court-docket.txt`).
3. `mcp_courtlistener_search_document`: `{"opinion_id": 11817786, "query": "Samford"}`
   - Returned: 9 snippets in *John Doe v. Princeton University Trustees*, 184 F.4th 193 (3d Cir. July 21, 2026), confirming that Judge Krause authored that published opinion (including footnote 13's critique of *Doe v. Samford Univ.*, 29 F.4th 675 (11th Cir. 2022)) just four weeks before joining the unanimous nonprecedential affirmance in *Virgin Grand*.

## Web Search MCP (`websearch`)

1. `mcp_websearch_web_search`: `{"query": ""Virgin Grand Estates" "Lloyd's" OR "Inter-Ocean" certiorari OR "26-799"", "max_results": 5}`
   - Returned: Official PDF copies of the Third Circuit's August 18, 2026 nonprecedential opinion in No. `25-1804` on `ca3.uscourts.gov` and `govinfo.gov`, confirming no external amicus campaign, trade-press spotlight, or third-party forecast coverage exists.
