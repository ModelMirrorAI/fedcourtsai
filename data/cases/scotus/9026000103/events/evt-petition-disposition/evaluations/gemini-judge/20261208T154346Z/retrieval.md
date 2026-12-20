# Evaluator Retrieval Log (`scotus/9026000103` / `evt-petition-disposition` / `20261208T154346Z`)

## 1. CLI Path & Statpack Reconstruction (`uv run fedcourts ...`)

- `uv run fedcourts paths --court "scotus" --docket "9026000103" --event "evt-petition-disposition" --role evaluator` — resolved `case_id`, `corpus`, `event`, and `outcome` paths (no corpus query / no ranged reads).
- `uv run fedcourts statpack-at data/cases/scotus/9026000103/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline` (and identical runs for `claude-baseline` and `codex-baseline`) — reconstructed prediction-time statpack build `7ea07eba62d3` (`sha256:51adef9eb718f3df6423188358b9c32ada5eda492c113a279dca2a17bbba64c4`, landed `2026-11-16T06:03:46+00:00`) to verify the candidates' cited base-rate figures (no corpus query / no ranged reads).
- Zero `uv run fedcourts query` or `uv run fedcourts open-events` calls were needed.

## 2. CourtListener MCP Lookups

- `mcp_courtlistener_search(type="o", citation="128 F.4th 163", fields=["caseName", "dateFiled", "court_id", "citation"], num_results=3)` — verified `gemini-baseline`'s external circuit citation to *United States v. Corrigan Clay*, 128 F.4th 163 (3d Cir. Feb. 3, 2025).

## 3. Web Searches

- None (`google_web_search`, `web_fetch`, and `mcp_websearch_web_search` were not called).
