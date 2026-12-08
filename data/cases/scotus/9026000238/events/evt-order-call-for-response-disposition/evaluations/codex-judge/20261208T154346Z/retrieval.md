I checked the statpack available when the forecasts were made with the following local lookups.

- `uv run --no-sync fedcourts statpack-at data/cases/scotus/9026000238/record/blinded/claude-baseline --ref origin/main`
- `uv run --no-sync fedcourts statpack-at data/cases/scotus/9026000238/record/blinded/codex-baseline --ref origin/main`
- `uv run --no-sync fedcourts statpack-at data/cases/scotus/9026000238/record/blinded/gemini-baseline --ref origin/main`

All three resolved to build `7bcde3b105cb212283905eda17b827efc188e80c` from October 28, 2026, with no alternative build. I read that commit’s `metrics/statpack.md` and `metrics/statpack.json` using `git show` to check the prior-Term population and the scope of the marginal tables. Case evidence came from the staged record. There were no corpus queries, CourtListener lookups or web searches.
