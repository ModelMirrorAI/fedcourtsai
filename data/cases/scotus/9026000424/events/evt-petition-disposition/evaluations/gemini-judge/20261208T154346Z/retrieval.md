# Evaluator Retrieval Log — `scotus/9026000424` / `evt-petition-disposition` (`20261208T154346Z`)

- Rebuilt the prediction-time statpack build (`7ea07eba62d321e1f52ef4712b1dfecf7cda8ede`, `sha256:51adef9eb718f3df6423188358b9c32ada5eda492c113a279dca2a17bbba64c4`, `sal-v8`) from local git history to verify each candidate's quoted base-rate figures:
  - `uv run fedcourts statpack-at data/cases/scotus/9026000424/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline` (and into `/home/runner/.gemini/tmp/fedcourtsai/statpack-at/gemini-baseline` for direct file reading)
  - `uv run fedcourts statpack-at data/cases/scotus/9026000424/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/claude-baseline`
  - `uv run fedcourts statpack-at data/cases/scotus/9026000424/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline`
- No `fedcourts query` / `open-events` corpus lookups, no CourtListener MCP calls, and no web searches beyond the provisioned inputs.
