# Retrieval Log (`cand/68889092` / `evt-motion-trial-summary-judgment-693`)

All external retrieval calls were executed via the configured CourtListener MCP server in `forward` mode. No `fedcourts query` / `open-events` corpus lookups and no web searches were attempted (`uv run fedcourts paths` was run per prompt instructions to verify case/event paths).

1. **`mcp_courtlistener_search`** (`type="o"`, `court="ca9"`, `case_name="Doe 1 v. GitHub"`, `filed_before="2026-12-01"`, `num_results=5`, `fields=["cluster_id", "caseName", "dateFiled", "citation", "opinions"]`)
   - **Result:** `count: 0` (`query_id: 3b14e45a`). No match under `"Doe 1 v. GitHub"` because the Ninth Circuit caption omits `"1"`.
2. **`mcp_courtlistener_search`** (`type="o"`, `court="cand"`, `judge="Eumi Lee"`, `q=""summary judgment""`, `filed_before="2026-12-01"`, `num_results=15`, `fields=["cluster_id", "caseName", "dateFiled", "docketNumber", "opinions"]`)
   - **Result:** `count: 0` (`query_id: e962bef0`). No match on `judge="Eumi Lee"` filter formatting.
3. **`mcp_courtlistener_search`** (`type="o"`, `court="ca9"`, `docket_number="24-7700"`, `filed_before="2026-12-01"`, `num_results=5`, `fields=["cluster_id", "caseName", "dateFiled", "opinions"]`)
   - **Result:** `count: 1` (`query_id: 3f461df7`). Returned *Doe v. Github, Inc.*, No. 24-7700 (9th Cir. filed Sept. 16, 2026), `cluster_id: 10974713`, `opinion_id: 11442341`.
4. **`mcp_courtlistener_search`** (`type="o"`, `court="cand"`, `q=""Eumi K. Lee" "summary judgment" NOT Anthropic NOT Concord"`, `filed_before="2026-12-01"`, `num_results=15`, `fields=["cluster_id", "caseName", "dateFiled", "docketNumber", "opinions"]`)
   - **Result:** `count: 4` (`query_id: 0cab37e1`). Returned four unrelated civil orders by Judge Eumi K. Lee, including *HDMI Licensing Administrator, Inc. v. Availink Inc.*, No. 22-cv-06947-EKL (`opinion_id: 11624482`, Dec. 31, 2025 order on cross-motions for summary judgment, and `opinion_id: 11612921`, Jan. 20, 2026 reconsideration order), *John Thornhill v. McLane Foodservice, Inc.*, No. 25-cv-07475-EKL (`opinion_id: 11609948`, Jan. 16, 2026), and *Antonio Rubio-Leon v. Fresh Harvest, Inc.*, No. 24-cv-03375-EKL (`opinion_id: 11614332`, Sept. 16, 2025).
5. **`mcp_courtlistener_read_document`** (`opinion_id=11442341`, `chunk_index=[0, 1, 2, 3]`, `chunk_size=8000`)
   - **Result:** Returned chunks 0–3 (of 5, `total_chars: 35021`) of *Doe v. Github, Inc.*, No. 24-7700 (9th Cir. Sept. 16, 2026).
6. **`mcp_courtlistener_search`** (`type="o"`, `court="ca3"`, `docket_number="25-2153"`, `filed_before="2026-12-01"`, `num_results=5`, `fields=["cluster_id", "caseName", "dateFiled", "opinions"]`)
   - **Result:** `count: 1` (`query_id: 0041ff81`). Returned *Thomson Reuters Enterprise Centre GmbH v. Ross Intelligence Inc*, No. 25-2153 (3d Cir. filed Sept. 29/30, 2026), `cluster_id: 10988837`, `opinion_id: 11456501`.
7. **`mcp_courtlistener_read_document`** (`opinion_id=11442341`, `chunk_index=4`, `chunk_size=8000`)
   - **Result:** Returned chunk 4 (conclusion) of *Doe v. Github, Inc.*, No. 24-7700 (9th Cir. Sept. 16, 2026).
8. **`mcp_courtlistener_read_document`** (`opinion_id=11456501`, `chunk_index=[0, 1, 2, 3, 4]`, `chunk_size=8000`)
   - **Result:** Returned chunks 0–4 (of 8, `total_chars: 56999`) of *Thomson Reuters Enterprise Centre GmbH v. Ross Intelligence Inc*, No. 25-2153 (3d Cir. Sept. 29, 2026), covering factual background, originality, and Fair Use Factor 1 (including footnote 7 distinguishing generative AI LLMs in *Bartz* and *Kadrey*).
