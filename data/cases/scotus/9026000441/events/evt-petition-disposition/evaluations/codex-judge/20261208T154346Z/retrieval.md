Checked the prediction-time statpack with these local commands.

- `uv run fedcourts statpack-at data/cases/scotus/9026000441/record/blinded/claude-baseline/ --ref origin/main`
- `uv run fedcourts statpack-at data/cases/scotus/9026000441/record/blinded/gemini-baseline/ --ref origin/main`
- `uv run fedcourts statpack-at data/cases/scotus/9026000441/record/blinded/codex-baseline/ --ref origin/main`

All three resolved to build `aa0dd85ea5730e9beaf0ca8d779e1fda0dbe7112` with no alternative. I consulted the committed statpack and read the older tables using `git show aa0dd85ea5730e9beaf0ca8d779e1fda0dbe7112:metrics/statpack.md`. Case evidence came from the staged record. I made no corpus queries, CourtListener lookups, or web searches.
