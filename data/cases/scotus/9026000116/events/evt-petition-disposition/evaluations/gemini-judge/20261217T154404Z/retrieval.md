No external retrieval (corpus queries, CourtListener MCP lookups, or web searches) beyond the provisioned inputs.

Local statpack history check (inside the blind per `.github/prompts/evaluate.md`):
- `uv run fedcourts statpack-at data/cases/scotus/9026000116/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline` — reconstructed historical statpack build `ca0c9e1a49e2692bdc5b092cd9f868561169b8` (`sha256:9da7dbfa464075bfc7fab6e6b641ec9060684cd53259a76380a32823adf6f653`, landed `2026-11-09T14:37:29+00:00`) to verify the base-rate figures cited by all three candidates (`run_id: 20261109T171058Z`).
