# Retrieval record

No corpus queries (`fedcourts query` / `fedcourts open-events`), CourtListener MCP lookups, or web searches were performed during evaluation.

To verify the three blinded candidates' arrival-time base-rate citations against the statpack build active at their run (`20260927T182226Z`), I ran the local git-history statpack reconstructor into temporary scratch space:

- `uv run fedcourts statpack-at data/cases/scotus/9026000348/record/blinded/<alias>/ --ref HEAD --out-dir /tmp/statpack-at/<alias>`
  Resolved build SHA `2420d5dd72e1dd97585b5f0c998b82f40c3b5a32` (`digest: sha256:e9eca3b07e3f204061568dcba95bff0999a83b04ae841ed82d5898136aed485c`) for `codex-baseline`, `claude-baseline`, and `gemini-baseline`.
