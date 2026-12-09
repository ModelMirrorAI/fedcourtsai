I checked the provisioned docket, outcome, party filings and blinded candidate records. I used the following local commands to identify and inspect the historical statpack. Each returned build `7bcde3b105cb212283905eda17b827efc188e80c` for the October 29 prediction run, with no alternative build.

```sh
uv run --no-sync fedcourts statpack-at data/cases/scotus/9026000023/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/9026000023-20261208T154346Z/codex-baseline
uv run --no-sync fedcourts statpack-at data/cases/scotus/9026000023/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/9026000023-20261208T154346Z/claude-baseline
uv run --no-sync fedcourts statpack-at data/cases/scotus/9026000023/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/9026000023-20261208T154346Z/gemini-baseline
```

There were no corpus queries, CourtListener lookups or web searches in this evaluation.
