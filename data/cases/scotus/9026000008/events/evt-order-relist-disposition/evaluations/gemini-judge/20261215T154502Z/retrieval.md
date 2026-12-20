# Evaluator Retrieval Log (`scotus/9026000008`, `evt-order-relist-disposition`, `20261215T154502Z`)

## Statpack History Reconstruction (`fedcourts statpack-at`)

- `uv run fedcourts statpack-at data/cases/scotus/9026000008/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/claude-baseline` -> resolved `build_sha = 17af8b835a9e3084235113a95a265347bd0bd2ba` (`sha256:2b5675e96b1ab1ce0cc5be1239376484033d1384e31c6becac07bf2416bc3dd5`, landed `2026-12-07T06:02:13+00:00`).
- `uv run fedcourts statpack-at data/cases/scotus/9026000008/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline` -> resolved identical `build_sha = 17af8b835a9e3084235113a95a265347bd0bd2ba`.
- `uv run fedcourts statpack-at data/cases/scotus/9026000008/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline` -> resolved identical `build_sha = 17af8b835a9e3084235113a95a265347bd0bd2ba`.

## Corpus Queries (`fedcourts query` / `open-events`)

- None (`used_corpus_query: false`).

## CourtListener MCP Lookups (Auditing Lower-Court Factual Claims in `gemini-baseline`)

- `mcp_courtlistener_get_endpoint_item` (`endpoint_id="dockets"`, `item_id=68553391`, `fields=["id", "case_name", "docket_number", "court_id"]`) -> confirmed `Polk v. Montgomery County Board of Education`, No. `8:24-cv-01487` (`mdd`).
- `mcp_courtlistener_call_endpoint` (`endpoint_id="docket-entries"`, `num_results=30`, `query={"docket": 68553391, "fields": ["id", "entry_number", "date_filed", "description"], "order_by": "-date_filed"}`) -> confirmed 53 total docket entries ending at Entry #53 on `2026-02-20` (staying district court proceedings pending Supreme Court certiorari disposition), with no June 30, 2026 motion to dismiss as moot and no October 9, 2026 stay order.
- `mcp_courtlistener_get_endpoint_item` (`endpoint_id="dockets"`, `item_id=68167486`, `fields=["id", "case_name", "docket_number", "court_id"]`) -> confirmed `68167486` (cited in `gemini-baseline/retrieval.md`) is an unrelated criminal docket (`United States v. Largo-Sangurima`, No. `3:24-mj-00214`, `txwd`).
- `mcp_courtlistener_get_endpoint_item` (`endpoint_id="recap-documents"`, `item_id=765115355`, `fields=["id", "description", "document_number"]`) -> returned HTTP 404 (`No RECAPDocument matches the given query`), confirming `recap_document_id=765115355` cited in `gemini-baseline/retrieval.md` does not exist.
- `mcp_courtlistener_search` (`type="o"`, `case_name="Polk v. Montgomery County"`, `fields=["caseName", "citation", "court_id", "dateFiled", "docketNumber", "cluster_id"]`) -> located Fourth Circuit opinion `Kimberly Polk v. Montgomery County Public Schools`, `166 F.4th 400`, No. `25-1136` (`cluster_id=10781485`, filed `2026-01-28`).
- `mcp_courtlistener_get_endpoint_item` (`endpoint_id="clusters"`, `item_id=10781485`, `fields=["id", "case_name", "sub_opinions"]`) -> retrieved opinion IDs `11576284`, `11576285`, `11248108`.
- `mcp_courtlistener_search_document` (`opinion_id=[11576284, 11576285, 11248108]`, `query="Missouri"`) -> `0` matches across the Fourth Circuit majority and dissenting opinions.

## Web Search (`websearch.web_search`)

- `mcp_websearch_web_search` (`query=""Kimberly Polk" OR "Kimberly Ann Polk" "Montgomery County" "Missouri""`, `max_results=5`) -> verified no court filing or news report mentions any relocation to Missouri or post-February 2026 mootness motion in *Polk v. Montgomery County Public Schools*.
