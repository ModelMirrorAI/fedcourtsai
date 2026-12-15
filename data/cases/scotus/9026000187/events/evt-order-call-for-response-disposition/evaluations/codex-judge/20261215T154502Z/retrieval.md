# Retrieval

I checked the forecasts’ historical base-rate references against the statpack in force on October 29. All three local lookups resolved build `7bcde3b105cb212283905eda17b827efc188e80c` with no alternative build.

- `uv run fedcourts statpack-at data/cases/scotus/9026000187/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline`
- `uv run fedcourts statpack-at data/cases/scotus/9026000187/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline`
- `uv run fedcourts statpack-at data/cases/scotus/9026000187/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/claude-baseline`

All case evidence came from the provisioned record. There were no corpus queries, CourtListener lookups, or web searches.
