# Retrieval Log

- Reconstructed the prediction-time statpack build pinned by the three blinded candidates (`run_id = 20261123T011140Z`, `statpack_digest = sha256:a7d6f5cde0a4c0e9f80d0491dd08e65cd303aa7b14ce6ec1133e915c88af92a4` -> commit `50244479fc2d73e7de2ccedfad5787bdd1b56f72`):
  - `uv run fedcourts statpack-at data/cases/scotus/9026000304/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline`
- No `fedcourts query` / `open-events` corpus lookups, no CourtListener MCP calls, and no web searches beyond the provisioned inputs.
