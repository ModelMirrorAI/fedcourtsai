I checked the statpack used for the forecasts with the following local commands.

```sh
uv run fedcourts statpack-at data/cases/scotus/9026000136/record/blinded/claude-baseline --ref origin/main
uv run fedcourts statpack-at data/cases/scotus/9026000136/record/blinded/gemini-baseline --ref origin/main
uv run fedcourts statpack-at data/cases/scotus/9026000136/record/blinded/codex-baseline --ref origin/main
```

Each frozen cert anchor resolved to build `eb2335247f8a92cf928ff9b75d878c57f01acea2`. I read that build’s `metrics/statpack.md` and checked the relist-bucket definition in `src/fedcourtsai/analytics.py`. All case evidence came from the staged record. External corpus, CourtListener and web lookups totaled zero.
