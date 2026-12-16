I checked the committed statpack and reconstructed the prediction-time build for each candidate from the statpack history. All three lookups selected sal-v4 build `1c4f550b7b758c0f5dbb4d505b8159cd8e93fee5`, with no alternative build.

- `uv run --no-sync fedcourts statpack-at data/cases/scotus/9026000170/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/claude-baseline`
- `uv run --no-sync fedcourts statpack-at data/cases/scotus/9026000170/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline`
- `uv run --no-sync fedcourts statpack-at data/cases/scotus/9026000170/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline`

Case evidence came from the staged record. I made no corpus queries, CourtListener lookups or web searches.
