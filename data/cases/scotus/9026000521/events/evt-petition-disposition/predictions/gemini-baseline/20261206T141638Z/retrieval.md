# Retrieval Log — `scotus/9026000521` (`evt-petition-disposition`)

Mode: `forward` (`decided_before: null`, `cutoff: null`). No lookups were performed for this case's own Supreme Court docket, orders, or third-party forecasts.

## 1. `fedcourts` CLI Calls
1. `uv run fedcourts paths --court "scotus" --docket "9026000521" --event "evt-petition-disposition" --role predictor` and `uv run fedcourts query --help`
   - Result: Resolved predictor cell paths and printed CLI flag help (no corpus reads).
2. `uv run fedcourts query --court scotus --docket-number 25-349 && uv run fedcourts query --court scotus --citation "571 U.S. 277" --citation "592 U.S. 351" --limit 10`
   - Stderr read stats: `ranged corpus reads: 21 GET(s), 5505024 byte(s)` (plus the second query's ranged corpus read over the `--citation` index).
   - Result: Returned `scotus/73277465`, *Audi AG v. L. W., a Minor, By and Through His Guardian Ad Litem Jared Furze, et al.*, No. 25-349 (filed 2025-09-24; counsel Kannon K. Shanmugam / Deepak Gupta; three amicus filers; `distribution_count: 2`; `cvsg_date: null`; `disposition: "denied"` on `2026-01-20`; `has_opinion: false`). Note that `--citation` matches a case's own parallel citation rather than cases citing it.
3. `uv run fedcourts query --court scotus --attorney "Michael James Ruttinger" --before 2026-10-15 --limit 10`
   - Result: Failed CLI option check (`No such option: --attorney`, printed full `fedcourts query` flag specification; 0 corpus reads).

## 2. CourtListener MCP Calls
1. `mcp_courtlistener_search(type="o", case_name="PTI Union", fields=["caseName", "court", "dateFiled", "citation", "docketNumber", "cluster_id", "opinions", "absolute_url"], num_results=10)`
   - Result: 1 opinion cluster — *PTI Union, LLC v. Michelle McBride*, 261 N.E.3d 258 (Ind. Ct. App. May 2, 2025), No. 24A-MI-00931 (`cluster_id: 10460065`, `opinion_id: 11835575`, snippet only).
2. `mcp_courtlistener_search(type="o", case_name="Audi AG v. L.W.", fields=["caseName", "court", "dateFiled", "citation", "docketNumber", "cluster_id", "absolute_url"], num_results=5)`
   - Result: 1 opinion cluster — *L.W. v. Audi AG*, Cal. Ct. App. Jan. 15, 2025, No. C098701 (`cluster_id: 10314471`).
3. `mcp_courtlistener_search_document(opinion_id=11835575, query="Union", snippet_size=500)`
   - Result: `{"doc_type": "opinion", "doc_id": 11835575, "query": "Union", "error": "No text is available for this document."}`
4. `mcp_courtlistener_search(type="o", court="scotus", filed_after="2023-01-01", q='"personal jurisdiction" "purposeful availment"', fields=["caseName", "dateFiled", "citation", "docketNumber", "cluster_id"], num_results=10)`
   - Result: 2 cluster records for *Fuld v. Palestine Liberation Organization*, 606 U.S. 1 (June 20, 2025, No. 24-20), confirming no post-June 2025 Supreme Court merits decision on Fourteenth Amendment stream-of-commerce personal jurisdiction.

## 3. Web Searches
- None attempted.

## 4. Other Local Files Consulted
- In addition to the provisioned `event.yaml`, `record/**`, `.github/prompts/predict.md`, `schemas/*.schema.json`, and `metrics/statpack.md`, checked `sal-v10` lines in `metrics/statpack.json` to verify that `statpack.json` carries the `sal-v10` segment base rates pooled into `record/context.json`'s `cert_anchor` while `metrics/statpack.md` renders the `sal-v9` table.
