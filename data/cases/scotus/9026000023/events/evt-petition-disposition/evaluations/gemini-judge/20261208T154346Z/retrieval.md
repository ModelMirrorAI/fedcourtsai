No external corpus queries (`fedcourts query` / `fedcourts open-events`), CourtListener MCP lookups, or web searches were performed beyond the provisioned case inputs and committed `metrics/statpack.md`.

Local statpack history reconstruction (git-only, inside the blind):
- `uv run fedcourts statpack-at data/cases/scotus/9026000023/record/blinded/<alias>/ --ref origin/main --out-dir /tmp/statpack-at/<alias>` for `gemini-baseline`, `claude-baseline`, and `codex-baseline` -> resolved all three to build `1c4f550b7b758c0f5dbb4d505b8159cd8e93fee5` (`sha256:6686e96900da7521a4a61b621aa78c4a04231c24a834f547cd36848f501f675e`, landed `2026-09-28T08:12:04-04:00`, `sal-v4`).
