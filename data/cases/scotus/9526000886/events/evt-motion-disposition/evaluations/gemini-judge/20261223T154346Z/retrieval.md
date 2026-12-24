# Evaluator Retrieval Log — `scotus/9526000886` (`evt-motion-disposition`)

- **Provisioned inputs and committed statpack:** Read `event.yaml`, `outcome.json`, `record/context.json`, `record/snapshots/2026-12-22.json`, `record/documents/documents.json`, `record/documents/application.txt` (in full, lines 1–1559), all staged candidate artifacts under `record/blinded/{gemini-baseline,claude-baseline,codex-baseline}/`, and the interim docket sections of `metrics/statpack.md` and `metrics/statpack.json`.
- **Corpus CLI (`fedcourts query` / `fedcourts open-events`):** None attempted.
- **CourtListener MCP lookups:**
  1. `mcp_courtlistener_search(type="o", citation="653 F.3d 702", fields=["caseName", "dateFiled", "citation", "court_id"], num_results=3)` — failed with `MCP error -32001: Request timed out`.
  2. `mcp_courtlistener_search(type="o", citation="512 F.3d 742", fields=["caseName", "dateFiled", "citation", "court_id"], num_results=3)` — failed with `MCP error -32001: Request timed out`.
- **Web searches:** None attempted.
