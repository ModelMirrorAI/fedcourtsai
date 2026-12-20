I checked the candidates’ base-rate citations against the historical statpack. All three predictions contain the same frozen digest.

```sh
UV_CACHE_DIR=/tmp/uv-cache uv run --no-sync fedcourts statpack-at data/cases/scotus/9026000527/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline
```

The command identified build `eb2335247f8a92cf928ff9b75d878c57f01acea2` with an exact digest match and no alternative build. It read local statpack history. There were no corpus queries, CourtListener lookups or web searches.
