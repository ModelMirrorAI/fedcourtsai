I used the staged case record, the committed interim table in `metrics/statpack.md` and the prediction-time version of that table. I made no corpus queries, CourtListener calls or web searches.

- `uv run fedcourts statpack-at data/cases/scotus/9526000458/record/blinded/gemini-baseline --ref origin/main`
- `uv run fedcourts statpack-at data/cases/scotus/9526000458/record/blinded/claude-baseline --ref origin/main`
- `uv run fedcourts statpack-at data/cases/scotus/9526000458/record/blinded/codex-baseline --ref origin/main`
- `git show 1c4f550b7b758c0f5dbb4d505b8159cd8e93fee5:metrics/statpack.md | grep -A 20 '^## The interim docket'`

All three run identifiers resolved to the same build with no alternative.
