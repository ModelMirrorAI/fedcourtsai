Consulted the staged record and the historical statpack. Each local command resolved build `7bcde3b105cb212283905eda17b827efc188e80c` for the October 29 forecasts.

- `uv run fedcourts statpack-at data/cases/scotus/9026000019/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline`
- `uv run fedcourts statpack-at data/cases/scotus/9026000019/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline`
- `uv run fedcourts statpack-at data/cases/scotus/9026000019/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/claude-baseline`

No corpus queries, CourtListener lookups or web searches.
