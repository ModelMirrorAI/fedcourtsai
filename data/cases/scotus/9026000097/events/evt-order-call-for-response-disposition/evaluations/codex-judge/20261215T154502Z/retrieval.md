Used the local statpack history to check the figures each candidate cited. These commands each returned build `7bcde3b105cb212283905eda17b827efc188e80c` for prediction run `20261029T160941Z`, with no alternative build.

```sh
uv run fedcourts statpack-at data/cases/scotus/9026000097/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline
uv run fedcourts statpack-at data/cases/scotus/9026000097/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/claude-baseline
uv run fedcourts statpack-at data/cases/scotus/9026000097/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline
```

Case facts came from the staged record. There were no corpus queries, CourtListener lookups or web searches by the evaluator.
