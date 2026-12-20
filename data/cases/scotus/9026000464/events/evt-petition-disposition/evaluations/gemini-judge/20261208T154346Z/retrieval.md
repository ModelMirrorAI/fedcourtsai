# Evaluator Retrieval Log

## Local Pipeline Helpers (non-corpus)

- `UV_CACHE_DIR=/tmp/uv-cache uv run fedcourts paths --court "scotus" --docket "9026000464" --event "evt-petition-disposition" --role evaluator` — resolved local event and outcome paths; no corpus query.
- `UV_CACHE_DIR=/tmp/uv-cache uv run fedcourts statpack-at data/cases/scotus/9026000464/record/blinded/<alias>/ --ref origin/main --out-dir /tmp/statpack-at/<alias>` (run for `codex-baseline`, `claude-baseline`, and `gemini-baseline`) — rebuilt prediction-time statpack build `7381fa229bc85fd781d39132a57a3dcd9025e07a` (`digest: sha256:ee2644959f1b1c8b09295bb1139e97ba360028d975e5741c04ade0e4edff8469`, landed `2026-11-14T18:36:24+00:00`) in scratch directory `/tmp/statpack-at/` to verify candidates' base-rate citations against the pack in force when they ran.

## Corpus Lookups (`fedcourts query` / `fedcourts open-events`)

- None (`used_corpus_query: false`).

## CourtListener MCP Lookups

1. `mcp_courtlistener_search(type="o", court="scotus", q='"Armed Services Board of Contract Appeals"', fields=["caseName", "dateFiled", "citation"], num_results=10)`
   - Returned `count: 6` (`query_id: "4ee16b5a"`): *Corner Post, Inc. v. Board of Governors*, 603 U.S. 799 (2024) (two cluster hits); *United States v. Testan*, 424 U.S. 392 (1976); *Crown Coat Front Co. v. United States*, 386 U.S. 503 (1967); *United States v. Anthony Grace & Sons, Inc.*, 384 U.S. 424 (1966); and *United States v. Utah Construction & Mining Co.*, 384 U.S. 394 (1966). Used solely to check `gemini-baseline`'s historical Supreme Court citation statement.

## Web Searches

- None.
