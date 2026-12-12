The case evidence came from the staged outcome, docket, filings and blinded candidate files. I used the following local lookups to check the historical base-rate table.

```sh
uv run fedcourts statpack-at data/cases/scotus/9026000304/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/20261212T154333Z/codex-baseline
uv run fedcourts statpack-at data/cases/scotus/9026000304/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/20261212T154333Z/claude-baseline
uv run fedcourts statpack-at data/cases/scotus/9026000304/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/20261212T154333Z/gemini-baseline
git rev-parse '96ebdd342:metrics/statpack.json' '2420d5dd72e1:metrics/statpack.json'
```

All three lookups selected build `2420d5dd72e1` with no alternative. The two Git object IDs matched for the statpack JSON. I consulted the committed pack and the reconstructed federal-band table. There were no corpus queries, CourtListener lookups or web searches by the evaluator.
