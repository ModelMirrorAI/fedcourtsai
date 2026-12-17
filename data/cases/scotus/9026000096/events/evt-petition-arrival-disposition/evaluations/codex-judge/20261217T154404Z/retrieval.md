I checked the committed `metrics/statpack.md` and reconstructed the prediction-time tables for each alias with the following local commands.

```sh
for alias in gemini-baseline claude-baseline codex-baseline; do
  uv run --no-sync fedcourts statpack-at data/cases/scotus/9026000096/record/blinded/$alias/ --ref origin/main --out-dir /tmp/statpack-at/$alias
done
```

All three resolved to build `ab6fb84c09a602f661fc4b436c922fdc8de9c7fc` with no alternative. I checked the sal-v3 tables in the reconstructed Markdown and JSON. I made no corpus queries, CourtListener lookups or web searches.
