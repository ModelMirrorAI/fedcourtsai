Read the staged outcome, docket, filings and blinded candidate records, and checked the committed interim statpack. All three candidates recorded the same statpack digest. Reconstructed their frozen build with the following local command.

```sh
uv run --no-sync fedcourts statpack-at data/cases/scotus/9526000815/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline
```

The command resolved build `17af8b835a9e3084235113a95a265347bd0bd2ba`, matching the digest recorded by all three candidates. No corpus queries, CourtListener lookups or web searches were made.
