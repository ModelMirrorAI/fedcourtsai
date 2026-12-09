I used the blinded predictions, their retrieval logs, the staged docket and filings, and the committed outcome. To check base-rate use against the build identified by all three frozen predictions, I ran

```sh
uv run fedcourts statpack-at data/cases/scotus/9026000529/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/claude-baseline
```

The matching build was `8a8367f41747b2b3df1f3e246d97ba24704a69fd`. I checked the sal-v8 risk-set table, the procedural cuts and the CAAF-origin row in that build. I made no corpus queries, CourtListener lookups or web searches.
