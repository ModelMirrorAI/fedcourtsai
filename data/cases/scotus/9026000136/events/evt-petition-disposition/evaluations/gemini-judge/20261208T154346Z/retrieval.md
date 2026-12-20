# Retrieval Log

- `uv run fedcourts statpack-at data/cases/scotus/9026000136/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/claude-baseline` -> reconstructed prediction-time statpack build `eb2335247f8a92cf928ff9b75d878c57f01acea2` (`sha256:25e503d614f67cd9f396993ea846302b54a24c202e68287b7c893383385e55e2`, landed `2026-11-02T16:16:59-05:00`); repeated for `gemini-baseline` and `codex-baseline` (same build).
- `uv run fedcourts paths --court scotus --docket 9026000136 --event evt-petition-disposition --role evaluator` -> verified case/event/outcome paths (no ranged corpus reads).
- No `fedcourts query` / `open-events` corpus lookups, no CourtListener MCP calls, and no web searches beyond the provisioned inputs and `statpack-at` history check.
