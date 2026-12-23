# Retrieval Log — `scotus/9526000895` (`evt-motion-disposition`)

All lookups consulted beyond the provisioned inputs (`event.yaml`, `record/context.json`, `record/snapshots/2026-12-11.json`, `record/documents/documents.json`, `record/documents/application.txt`, and committed `metrics/statpack.md` / `metrics/statpack.json`):

## 1. Corpus CLI (`fedcourts`)

1. `uv run fedcourts paths --court "scotus" --docket "9526000895" --event "evt-motion-disposition" --role predictor`
   - Local workspace path-resolution helper (no corpus read; printed `case_id`, `corpus`, `event`, and evaluator-only `outcome` notice).
2. `uv run fedcourts query --help`
   - Checked CLI filter options (no corpus read).
3. `uv run fedcourts query --court scotus --era 2020s --disposition denied --decided-before 2026 --limit 10`
   - Transfer line: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Returned 10 resolved historical SCOTUS denied priors from OT2025 (`25-1360`, `25-835`, etc.).
4. `uv run fedcourts query --court scotus --era 2020s --disposition granted --decided-before 2026 --limit 10`
   - Transfer line: `ranged corpus reads: 58 GET(s), 15204352 byte(s)`
   - Returned 10 resolved historical SCOTUS granted priors from OT2025 (`25-1236`, `25-944`, etc.).

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search(type="o", court="ga", case_name="Lemcon USA Corp. v. Icon Technology Consulting", fields=["caseName", "citation", "dateFiled", "cluster_id", "opinions", "snippet"], num_results=5)`
   - Returned 1 match: *Lemcon USA Corp. v. Icon Technology Consulting, Inc.*, 301 Ga. 888, 804 S.E.2d 347 (2017) (`cluster_id=5749793`, `opinion_id=5601989`), cited in the Georgia Court of Appeals dismissal order (App. A).
2. `mcp_courtlistener_search(type="o", court="gaapp", case_name="Bullock v. Sand", fields=["caseName", "citation", "dateFiled", "cluster_id", "opinions", "snippet"], num_results=5)`
   - Failed validation (`Invalid value 'gaapp' for court`; error message listed valid CourtListener court IDs, identifying `gactapp` for the Court of Appeals of Georgia).
3. `mcp_courtlistener_search(type="o", court="gactapp", case_name="Bullock v. Sand", fields=["caseName", "citation", "dateFiled", "cluster_id", "opinions"], num_results=5)`
   - Returned 1 match: *Bullock v. Sand*, 260 Ga. App. 874, 581 S.E.2d 333 (2003) (`cluster_id=7921153`, `opinion_id=7870561`), cited in the Georgia Court of Appeals dismissal order (App. A).
4. `mcp_courtlistener_search(type="o", court="scotus", citation="520 U.S. 83", fields=["caseName", "citation", "dateFiled", "cluster_id", "opinions"], num_results=5)`
   - Returned *Adams v. Robertson*, 520 U.S. 83 (1997) (`cluster_id=1088003`, `opinion_id=1088003`).
5. `mcp_courtlistener_search_document(opinion_id=5601989, query="5-6-35")`
   - Returned 1 match in *Lemcon USA Corp.*, confirming that appealing an order denying a motion to set aside under `O.C.G.A. § 9-11-60(d)` requires a discretionary application under `O.C.G.A. § 5-6-35(a)(8)` and failure to file one requires dismissal.
6. `mcp_courtlistener_read_document(opinion_id=7870561)`
   - Read full text of *Bullock v. Sand* (9,207 chars), confirming that under `O.C.G.A. § 5-6-35(a)(1)` any appeal to the Georgia Court of Appeals from a superior court order reviewing a magistrate court decision requires an application for discretionary appeal regardless of posture, and direct appeals must be dismissed for lack of jurisdiction.
7. `mcp_courtlistener_search_document(opinion_id=1088003, query="1257")`
   - Returned 1 match in *Adams v. Robertson*, confirming the rule under `28 U.S.C. § 1257` that the Supreme Court will not consider a federal claim unless it was either addressed by or properly presented to the state court whose judgment is under review.
8. `mcp_courtlistener_search(type="o", court="scotus", citation="558 U.S. 183", fields=["caseName", "citation", "dateFiled", "cluster_id", "opinions"], num_results=5)`
   - Returned *Hollingsworth v. Perry*, 558 U.S. 183 (2010) (`cluster_id=1747`, lead `opinion_id=9413203`).
9. `mcp_courtlistener_search_document(opinion_id=9413203, query="reasonable probability")`
   - Returned 1 match at 558 U.S. at 190, confirming the three-prong standard for a stay pending certiorari.

## 3. Web Searches

- None attempted.
