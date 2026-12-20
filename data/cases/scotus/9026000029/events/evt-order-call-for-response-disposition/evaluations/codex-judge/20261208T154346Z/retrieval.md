I checked the historical statpack used for all three forecasts with these local lookups.

- `uv run fedcourts statpack-at data/cases/scotus/9026000029/record/blinded/gemini-baseline/ --ref origin/main`
- `uv run fedcourts statpack-at data/cases/scotus/9026000029/record/blinded/codex-baseline/ --ref origin/main`
- `uv run fedcourts statpack-at data/cases/scotus/9026000029/record/blinded/claude-baseline/ --ref origin/main`

Each lookup identified build `7bcde3b105cb212283905eda17b827efc188e80c` with no alternative. I read the sal-v4 and amicus tables from that commit’s `metrics/statpack.md`. All case evidence came from the provisioned inputs.
