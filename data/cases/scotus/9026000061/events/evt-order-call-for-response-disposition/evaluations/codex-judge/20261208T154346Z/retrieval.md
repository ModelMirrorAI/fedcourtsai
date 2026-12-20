I checked the prediction-time base-rate tables with these local statpack-history lookups.

```sh
uv run fedcourts statpack-at data/cases/scotus/9026000061/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline
uv run fedcourts statpack-at data/cases/scotus/9026000061/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/claude-baseline
uv run fedcourts statpack-at data/cases/scotus/9026000061/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline
```

All three resolved to build `7bcde3b105cb212283905eda17b827efc188e80c` with no alternative build. These commands read local history and emitted no ranged corpus reads line. The case evidence came from the staged record. I made no corpus queries, CourtListener lookups or web searches.
