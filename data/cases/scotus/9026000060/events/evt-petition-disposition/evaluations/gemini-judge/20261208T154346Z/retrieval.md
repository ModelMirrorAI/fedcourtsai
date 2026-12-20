# Retrieval Log

No external corpus queries (`fedcourts query` / `fedcourts open-events`), CourtListener MCP lookups, or web searches were performed during evaluation.

Local historical statpack verification (`fedcourts statpack-at`, reading local statpack git history only):

- `uv run fedcourts statpack-at data/cases/scotus/9026000060/record/blinded/gemini-baseline/ --ref HEAD --out-dir /home/runner/.gemini/tmp/fedcourtsai/statpack-at/gemini-baseline` -> resolved build `1c4f550b7b758c0f5dbb4d505b8159cd8e93fee5` (`sha256:6686e96900da7521a4a61b621aa78c4a04231c24a834f547cd36848f501f675e`), landed `2026-09-28T08:12:04-04:00` (`sal-v4`).
- `uv run fedcourts statpack-at data/cases/scotus/9026000060/record/blinded/codex-baseline/ --ref HEAD --out-dir /home/runner/.gemini/tmp/fedcourtsai/statpack-at/codex-baseline` -> resolved same build `1c4f550b7b758c0f5dbb4d505b8159cd8e93fee5`.
- `uv run fedcourts statpack-at data/cases/scotus/9026000060/record/blinded/claude-baseline/ --ref HEAD --out-dir /home/runner/.gemini/tmp/fedcourtsai/statpack-at/claude-baseline` -> resolved same build `1c4f550b7b758c0f5dbb4d505b8159cd8e93fee5`.
