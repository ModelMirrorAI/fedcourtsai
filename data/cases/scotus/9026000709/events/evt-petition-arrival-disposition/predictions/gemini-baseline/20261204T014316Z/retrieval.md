# Retrieval Log — `scotus/9026000709` (`evt-petition-arrival-disposition`)

Mode in `record/context.json`: `forward` (`cutoff: 2026-12-04`, `decided_before: null`). In compliance with the prompt rules, no lookup of this case's own Supreme Court docket, subsequent history, or any external forecast was attempted. All lookups beyond the provisioned `record/` directory are logged below in chronological order.

## 1. `fedcourts` CLI Lookups

1. `uv run fedcourts paths --court "scotus" --docket "9026000709" --event "evt-petition-arrival-disposition" --role predictor` and `uv run fedcourts query --help`
   - Result: Resolved `case_id` (`scotus/9026000709`), `corpus` (`corpus/corpus.db`), and `event` path, and printed `fedcourts query` flag documentation. No ranged corpus reads.
2. `uv run fedcourts query --court scotus --era 2020s --limit 10 2>&1`
   - Stderr: `ranged corpus reads: 4 GET(s), 1048576 byte(s)`
   - Result: Returned 10 resolved 2020s SCOTUS prior rows confirming corpus connectivity and schema fields.
3. `uv run fedcourts query --court scotus --party Oklahoma --era 2020s --decided-before 2026-12-03 --limit 25 2>&1` (chained with `&& uv run fedcourts query --court scotus --attorney "Mark David Myers" --decided-before 2026-12-03 --limit 10 2>&1`)
   - Result: Failed immediately with CLI usage error `No such option: --party` (second command in `&&` chain did not execute). No ranged corpus reads.
4. `uv run fedcourts query --court scotus --disposition granted --era 2020s --decided-before 2026-12-03 --limit 15 2>&1` and `uv run fedcourts query --court scotus --disposition summary-reversal --era 2020s --decided-before 2026-12-03 --limit 15 2>&1`
   - Stderr: `note: replay cutoff 2026-12-03 (from --decided-before) ...` and `ranged corpus reads: 40 GET(s), 10485760 byte(s)` (plus ranged reads on the `summary-reversal` query).
   - Result: Returned 15 resolved 2020s SCOTUS cert grants (illustrating salience/CVSG/distribution patterns among recent grants) and 0 `summary-reversal` rows in the 2020s slice prior to `2026-12-03`.

## 2. CourtListener MCP Lookups (General Precedent Only)

1. `mcp_courtlistener_search(type="o", court="scotus", q='"Bi-Metallic" ratemaking "due process"', fields=["caseName", "citation", "dateFiled", "cluster_id", "snippet"], num_results=10)`
   - Result (`query_id: 84ac3e37`): 2 matches — *United States v. Florida East Coast Railway Co.*, 410 U.S. 224 (1973) (`cluster_id: 108715`), and *Vermont Yankee Nuclear Power Corp. v. NRDC*, 435 U.S. 519 (1978) (`cluster_id: 109827`) (plus warning that `snippet` is not a valid return field).
2. `mcp_courtlistener_search(type="o", court="scotus", q='"ratepayer" OR "utility customers" "due process" notice ratemaking', fields=["caseName", "citation", "dateFiled", "cluster_id", "snippet"], num_results=10)`
   - Result (`query_id: ee93b7ed`): 0 matches.
3. `mcp_courtlistener_search(type="o", court="scotus", q='"first raised" "petition for rehearing" "state court" jurisdiction "1257"', fields=["caseName", "citation", "dateFiled", "cluster_id", "snippet"], num_results=10)`
   - Result (`query_id: 29556d3a`): 1 match — *Hanson v. Denckla*, 357 U.S. 235 (1958) (`cluster_id: 105728`).
4. `mcp_courtlistener_search(type="o", q='"Holt v. Yonce" OR ("ratepayers" "property interest" "just and reasonable" "due process" "Bi-Metallic")', fields=["caseName", "citation", "dateFiled", "cluster_id", "court_id"], num_results=10)`
   - Result (`query_id: f9c42127`): 24 total matches (10 returned), including *Holt v. Yonce*, 370 F. Supp. 374 (D.S.C. 1973) (`cluster_id: 1801404`), *aff'd mem.*, 415 U.S. 969 (1974) (`cluster_id: 8997164`), and *State ex rel. Spire v. Northwestern Bell Telephone Co.*, 233 Neb. 262, 445 N.W.2d 284 (1989) (`cluster_id: 1892588`).
5. `mcp_courtlistener_search(type="o", court="scotus", q='"Herndon v. Georgia" OR ("petition for rehearing" "state court" "federal question" "first time" "unanticipated")', fields=["caseName", "citation", "dateFiled", "cluster_id", "syllabus"], num_results=10)`
   - Result (`query_id: 474d09d9`): 23 total matches (10 returned), including *Herndon v. Georgia*, 295 U.S. 441 (1935) (`cluster_id: 102468`) and *Harris v. Reed*, 489 U.S. 255 (1989) (`cluster_id: 112205`).
6. `mcp_courtlistener_search(type="o", court="scotus", q='"Wright v. Central Kentucky Natural Gas" OR ("utility" "customers" "vested right" "rates" "Fourteenth Amendment")', fields=["caseName", "citation", "dateFiled", "cluster_id", "syllabus"], num_results=10)`
   - Result (`query_id: cdcc99fa`): 3 matches, including *Wright v. Central Kentucky Natural Gas Co.*, 297 U.S. 537 (1936) (`cluster_id: 102625`).
7. `mcp_courtlistener_get_endpoint_item(endpoint_id="clusters", item_id=1801404 | 102625 | 1892588 | 102468, fields=["id", "case_name", "sub_opinions"])` (4 parallel item calls)
   - Result: Resolved sub-opinion IDs `1801404`, `102625`, `1892588`/`9692633`, and `9418850`/`102468`.
8. `mcp_courtlistener_read_document(opinion_id=1801404, chunk_index=0, chunk_size=12000)` and `mcp_courtlistener_read_document(opinion_id=1801404, chunk_index=[1, 2], chunk_size=12000)`
   - Result: Read full three-judge district court opinion in *Holt v. Yonce*, 370 F. Supp. 374 (D.S.C. 1973) (rejecting residential utility customers' Fourteenth Amendment due process challenge to rate increases taking effect without prior hearing; summarily affirmed by the U.S. Supreme Court at 415 U.S. 969 (1974)).
9. `mcp_courtlistener_read_document(opinion_id=102625, chunk_index=0, chunk_size=12000)`
   - Result: Read full per curiam opinion in *Wright v. Central Kentucky Natural Gas Co.*, 297 U.S. 537 (1936) (holding utility customers possess no vested Fourteenth Amendment right in existing rates).
10. `mcp_courtlistener_search_document(opinion_id=[1892588, 9692633], query="due process", snippet_size=400)`
    - Result: Returned 20 of 38 matches in *State ex rel. Spire v. Northwestern Bell Telephone Co.*, 233 Neb. 262, 445 N.W.2d 284 (1989) (collecting precedent that ratepayers lack procedural due process rights in legislative rate review).
11. `mcp_courtlistener_read_document(opinion_id=9418850, chunk_index=0, chunk_size=10000)` and `mcp_courtlistener_read_document(opinion_id=9418850, chunk_index=1, chunk_size=10000)`
    - Result: Read full opinion in *Herndon v. Georgia*, 295 U.S. 441 (1935) (holding that a Fourteenth Amendment claim first raised on rehearing before a state supreme court comes too late for U.S. Supreme Court jurisdiction where the state court applied an established state rule).

## 3. Repository Files Consulted Outside `record/`

- `.github/prompts/predict.md`, `schemas/prediction.schema.json`, `schemas/agent_tooling.schema.json`, `schemas/agent_flags.schema.json` (contract and schemas).
- `metrics/statpack.md` and `metrics/statpack.json` (base-rate tables, `sal-v10` segment rows, and the `Supreme Court of Oklahoma` originating-court row: 27 resolved, 25 denied, 2 granted).
- `src/fedcourtsai/pipeline/claims.py` (verified `cert-v3` mandatory claim set and `_resolve_relist_increment` comparison `outcome.signals.distribution_count > context.distribution_count` for `distribution_count == 0` arrival cells).

## 4. Web Searches

None attempted.
