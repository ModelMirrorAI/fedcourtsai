# Evaluator Retrieval Log (`scotus/9026000279`, `evt-petition-disposition`)

No corpus (`fedcourts query` / `open-events`), CourtListener MCP, or web searches were made beyond the provisioned repository inputs and local statpack-history reconstruction:

1. `uv run fedcourts paths --court scotus --docket 9026000279 --event evt-petition-disposition --role evaluator` — verified canonical case, event, and outcome paths (no ranged corpus transfer).
2. `uv run fedcourts statpack-at data/cases/scotus/9026000279/record/blinded/<alias>/ --ref origin/main --out-dir ...` — reconstructed contemporary statpack builds `00ea7cdbd898` (`gemini-baseline`) and `a0d62ae61654` (`claude-baseline`, `codex-baseline`) from local `metrics/statpack.json` git history to verify each candidate's cited statpack figures against the build in force at its prediction run.
3. Read committed `metrics/statpack.md` alongside the provisioned case files under `data/cases/scotus/9026000279/`.
