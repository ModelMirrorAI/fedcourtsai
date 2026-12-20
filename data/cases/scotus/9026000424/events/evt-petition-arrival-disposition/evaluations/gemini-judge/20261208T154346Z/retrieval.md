# Retrieval log

No corpus (`fedcourts query` / `fedcourts open-events`), CourtListener MCP, or web searches were performed beyond the provisioned inputs.

Local statpack history reconstruction (inside the blind):
- `uv run fedcourts statpack-at data/cases/scotus/9026000424/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/claude-baseline` -> build `1c4f550b7b758c0f5dbb4d505b8159cd8e93fee5` (`sha256:6686e96900da7521a4a61b621aa78c4a04231c24a834f547cd36848f501f675e`)
- `uv run fedcourts statpack-at data/cases/scotus/9026000424/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline` -> build `1c4f550b7b758c0f5dbb4d505b8159cd8e93fee5` (`sha256:6686e96900da7521a4a61b621aa78c4a04231c24a834f547cd36848f501f675e`)
- `uv run fedcourts statpack-at data/cases/scotus/9026000424/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline` -> build `1c4f550b7b758c0f5dbb4d505b8159cd8e93fee5` (`sha256:6686e96900da7521a4a61b621aa78c4a04231c24a834f547cd36848f501f675e`)
