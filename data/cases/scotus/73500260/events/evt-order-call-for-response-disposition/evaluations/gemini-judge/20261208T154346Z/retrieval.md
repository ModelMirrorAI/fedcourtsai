# Evaluator Retrieval Log (`gemini-judge` / `20261208T154346Z`)

- Reconstructed the historical statpack build in force when the three blinded candidates ran (`run_id = 20261029T160941Z`) to verify their `sal-v4` base-rate figures:
  - `uv run fedcourts statpack-at data/cases/scotus/73500260/record/blinded/gemini-baseline/ --ref HEAD --out-dir /home/runner/.gemini/tmp/fedcourtsai/statpack-at/gemini-baseline` -> `build_sha = 7bcde3b105cb212283905eda17b827efc188e80c` (`sha256:84feb6798b6407fea2a17fed92c36d8a8db71d12850a967d840f018295ba4641`).
- Read committed `metrics/statpack.md` and the reconstructed `statpack.md` from `7bcde3b105cb` alongside provisioned inputs under `data/cases/scotus/73500260/`.
- No `fedcourts query` / `fedcourts open-events` corpus lookups, no CourtListener MCP calls, and no web searches were performed.
