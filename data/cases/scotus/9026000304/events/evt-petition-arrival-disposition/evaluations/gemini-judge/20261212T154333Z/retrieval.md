# Retrieval log

- Rebuilt the historical statpack build each blinded candidate was placed against (`2420d5dd72e1dd97585b5f0c998b82f40c3b5a32`, `sha256:e9eca3b07e3f204061568dcba95bff0999a83b04ae841ed82d5898136aed485c`) via `uv run fedcourts statpack-at data/cases/scotus/9026000304/record/blinded/<alias>/ --ref origin/main --out-dir /tmp/statpack-at/<alias>` for `codex-baseline`, `claude-baseline`, and `gemini-baseline` (local git history read; no corpus transfer line).
- No `fedcourts query` or `fedcourts open-events` corpus lookups, no CourtListener MCP lookups, and no web searches were performed beyond the provisioned inputs.
