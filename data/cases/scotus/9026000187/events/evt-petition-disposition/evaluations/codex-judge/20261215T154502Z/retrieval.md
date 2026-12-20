No corpus, CourtListener, or web lookups were used. Case facts came from the staged docket, briefs, appendix, outcome, and blinded candidate files.

I checked the local statpack for each October 8 forecast using the following commands.

```sh
uv run --no-sync fedcourts statpack-at data/cases/scotus/9026000187/record/blinded/codex-baseline/ --ref origin/main
uv run --no-sync fedcourts statpack-at data/cases/scotus/9026000187/record/blinded/gemini-baseline/ --ref origin/main
uv run --no-sync fedcourts statpack-at data/cases/scotus/9026000187/record/blinded/claude-baseline/ --ref origin/main
```

All three resolved to build `1c4f550b7b758c0f5dbb4d505b8159cd8e93fee5`, with no alternative build. I checked its sal-v4 prior-Term rows via `git show` on `metrics/statpack.md` and `metrics/statpack.json`.
