# Retrieval

I checked the staged record and the committed interim section of `metrics/statpack.md`. To verify the historical counts used on October 7, I reconstructed the statpack for each blinded candidate.

- `uv run fedcourts statpack-at data/cases/scotus/9526000458/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/claude-baseline`
- `uv run fedcourts statpack-at data/cases/scotus/9526000458/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline`
- `uv run fedcourts statpack-at data/cases/scotus/9526000458/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline`

All three returned the September 28 build `1c4f550b7b758c0f5dbb4d505b8159cd8e93fee5` with no alternative build. These local history checks produced no ranged corpus reads line. I made no corpus queries, CourtListener lookups or web searches.
