# Retrieval log

- No corpus queries (`fedcourts query` / `fedcourts open-events`), CourtListener MCP lookups, or web searches were performed during evaluation.
- Reconstructed the contemporaneous statpack build in force when the three candidates ran (`20261006T142731Z`) via local git statpack history:
  - `uv run fedcourts statpack-at data/cases/scotus/9026000170/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/claude-baseline` -> `build_sha` `1c4f550b7b758c0f5dbb4d505b8159cd8e93fee5` (`sha256:6686e96900da7521a4a61b621aa78c4a04231c24a834f547cd36848f501f675e`), `alternative_sha: null` (same build resolved for `codex-baseline` and `gemini-baseline`).
