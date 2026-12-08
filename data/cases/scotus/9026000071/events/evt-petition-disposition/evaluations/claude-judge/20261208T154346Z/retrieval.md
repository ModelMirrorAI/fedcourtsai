# Retrieval

- No corpus query (`fedcourts query` / `open-events`), no CourtListener MCP lookup, no web search.
- `uv run fedcourts statpack-at data/cases/scotus/9026000071/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline` resolved build `0918fb18e74f` (landed 2026-10-09, `alternative_sha` null). From its `statpack.json` I re-pooled the sal-v4 `elevated` reached-band rate over Terms 2017-2025 to check the candidates' anchor figures (all three candidates share prediction run id 20261011T142504Z, so one build serves all three).
- Otherwise only the provisioned inputs: event.yaml, outcome.json, record/context.json, the 2026-12-07 snapshot and summary, the cert-stage documents, and each candidate's staged files and retrieval log.
