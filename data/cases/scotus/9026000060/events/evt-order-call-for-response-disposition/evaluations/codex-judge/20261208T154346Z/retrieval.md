# Retrieval

- `uv run fedcourts statpack-at data/cases/scotus/9026000060/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline`
- `uv run fedcourts statpack-at data/cases/scotus/9026000060/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/claude-baseline`
- `uv run fedcourts statpack-at data/cases/scotus/9026000060/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline`

Each local lookup selected statpack build `7bcde3b105cb212283905eda17b827efc188e80c` for the October 29 prediction run. I checked the candidates’ base-rate use against that build. Case facts came from the staged record. There were no corpus queries, CourtListener lookups or web searches.
