I checked the statpack in force for the three October 8 forecasts with these local commands.

```sh
uv run --no-sync fedcourts statpack-at data/cases/scotus/9026000464/record/blinded/gemini-baseline --ref origin/main
uv run --no-sync fedcourts statpack-at data/cases/scotus/9026000464/record/blinded/claude-baseline --ref origin/main
uv run --no-sync fedcourts statpack-at data/cases/scotus/9026000464/record/blinded/codex-baseline --ref origin/main
```

All three resolved to `1c4f550b7b758c0f5dbb4d505b8159cd8e93fee5` with no alternative build. I read the sal-v4 table and its underlying Term rows from that commit’s `metrics/statpack.md` and `metrics/statpack.json` using `git show`. All case evidence came from the staged record. There were no corpus queries, CourtListener lookups, or web searches by the evaluator.
