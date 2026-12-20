I checked the committed statpack and used the following local commands to recover the statpack in force for the three predictions.

```sh
UV_CACHE_DIR=/tmp/uv-cache uv run --offline --no-sync fedcourts statpack-at data/cases/scotus/9026000529/record/blinded/codex-baseline --ref origin/main --out-dir /tmp/statpack-at/codex-baseline
UV_CACHE_DIR=/tmp/uv-cache uv run --offline --no-sync fedcourts statpack-at data/cases/scotus/9026000529/record/blinded/gemini-baseline --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline
UV_CACHE_DIR=/tmp/uv-cache uv run --offline --no-sync fedcourts statpack-at data/cases/scotus/9026000529/record/blinded/claude-baseline --ref origin/main --out-dir /tmp/statpack-at/claude-baseline
```

All three resolved by prediction run ID to build `eb6830084a187953fd58b91cb3c9125fc6775a7b`, with no alternative build. I used its sal-v4 risk-set table and CAAF row. There were no live corpus, CourtListener, or web lookups by the evaluator.
