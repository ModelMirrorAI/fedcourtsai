# Retrieval log — `gemini-judge` / `20261208T154346Z`

No corpus queries (`fedcourts query` / `open-events`), CourtListener MCP lookups, or open-web searches were executed beyond the provisioned record and local statpack history reconstruction.

## Local pipeline commands

- `uv run fedcourts statpack-at data/cases/scotus/73279966/record/blinded/<alias>/ --ref origin/main --out-dir /tmp/statpack-at/<alias>` (run for `codex-baseline`, `gemini-baseline`, and `claude-baseline`): resolved prediction-time statpack build `1c4f550b7b758c0f5dbb4d505b8159cd8e93fee5` (`sha256:6686e96900da7521a4a61b621aa78c4a04231c24a834f547cd36848f501f675e`, landed `2026-09-28T08:12:04-04:00`) to verify each candidate's `sal-v4` and paid-segment base-rate citations fairly after the repository's committed `metrics/statpack.md` advanced to `sal-v10`.
- `uv run fedcourts paths --court scotus --docket 73279966 --event evt-petition-disposition --role evaluator`: path resolution check only.
