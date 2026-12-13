# Retrieval log

- Reconstructed the prediction-time statpack (`sal-v3`, `build_sha: 02dd6a20fccc232651e3e13cdea3da3066e41c5b`, digest `sha256:5b70d73d2cadac0dff2091d5aa32536fb116a3366f76592493006ca63337d0cc`) from local git history via `uv run fedcourts statpack-at data/cases/scotus/9026000201/record/blinded/<alias>/ --ref origin/main --out-dir /tmp/statpack-at/<alias>` to check each candidate's base-rate usage.
- No `fedcourts query` / `open-events` corpus lookups, CourtListener MCP lookups, or web searches beyond the provisioned inputs.
