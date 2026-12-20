# Evaluator retrieval log

Beyond the provisioned cell inputs (`event.yaml`, `outcome.json`, `record/context.json`, `record/snapshots/2026-12-07.json`, `record/documents/*`, and `record/blinded/candidate-{a,b,c}/*`) and the committed `metrics/statpack.md`:

- Rebuilt the prediction-time statpack in force at the candidates' run (`run_id: 20260927T182226Z`) to verify their `sal-v4` base-rate anchors:
  - `uv run fedcourts statpack-at data/cases/scotus/9026000386/record/blinded/gemini-baseline/ --ref origin/main --out-dir /home/runner/.gemini/tmp/fedcourtsai/statpack-at` (also checked for `codex-baseline` and `claude-baseline`; all three resolved to build `2420d5dd72e1dd97585b5f0c998b82f40c3b5a32`, `sha256:e9eca3b07e3f204061568dcba95bff0999a83b04ae841ed82d5898136aed485c`, landed `2026-09-26T08:09:47-04:00`).
- No `fedcourts query` or `fedcourts open-events` corpus queries, no CourtListener MCP calls, and no web searches were made.
