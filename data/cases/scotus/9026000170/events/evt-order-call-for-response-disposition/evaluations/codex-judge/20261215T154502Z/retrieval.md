Checked the historical statpack for each blinded prediction with the following commands.

```sh
UV_CACHE_DIR=/tmp/uv-cache uv run --no-sync fedcourts statpack-at data/cases/scotus/9026000170/record/blinded/codex-baseline/ --ref origin/main
UV_CACHE_DIR=/tmp/uv-cache uv run --no-sync fedcourts statpack-at data/cases/scotus/9026000170/record/blinded/claude-baseline/ --ref origin/main
UV_CACHE_DIR=/tmp/uv-cache uv run --no-sync fedcourts statpack-at data/cases/scotus/9026000170/record/blinded/gemini-baseline/ --ref origin/main
```

Each lookup returned build `7bcde3b105cb212283905eda17b827efc188e80c` for the October 29 prediction run, with no alternative build. I read only that commit’s `metrics/statpack.md` and `metrics/statpack.json` to verify the candidates’ use of base rates. These were local statpack-history lookups. All case facts came from the provisioned inputs. I made no corpus queries, CourtListener lookups or web searches.
