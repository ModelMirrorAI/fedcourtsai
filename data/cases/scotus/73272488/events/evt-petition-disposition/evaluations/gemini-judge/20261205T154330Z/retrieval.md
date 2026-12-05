# Retrieval log

No corpus queries (`fedcourts query` / `open-events`), CourtListener MCP lookups, or web searches were performed.

Local repository context consulted alongside the provisioned case inputs:
- `metrics/statpack.md` (committed statpack)
- `uv run fedcourts statpack-at data/cases/scotus/73272488/record/blinded/<alias>/ --ref origin/main --out-dir /tmp/statpack-at/<alias>` for `codex-baseline`, `claude-baseline`, and `gemini-baseline` (reconstructed historical statpack build `886549a3ac32bdba039691b6d2ca7dc57bb72561`, `sha256:1d7fbb9fce0582c4e5a8b7dbbb54fb504532c2bdd7ef8b9946c8145115860bde`, to verify each candidate's `sal-v4` base-rate citations)
