The case evidence came from the provisioned outcome, docket, petition and blinded candidate files. I checked each candidate’s historical base-rate source using these local commands.

```sh
uv run --no-sync fedcourts statpack-at data/cases/scotus/9026000531/record/blinded/claude-baseline/ --ref origin/main
uv run --no-sync fedcourts statpack-at data/cases/scotus/9026000531/record/blinded/gemini-baseline/ --ref origin/main
uv run --no-sync fedcourts statpack-at data/cases/scotus/9026000531/record/blinded/codex-baseline/ --ref origin/main
```

All three resolved to build `eb6830084a187953fd58b91cb3c9125fc6775a7b`, with no alternative. I checked the sal-v4 prior-Term rows and the Fifth Circuit table in that build’s `metrics/statpack.json` and `metrics/statpack.md`. I made no corpus, CourtListener or web queries.
