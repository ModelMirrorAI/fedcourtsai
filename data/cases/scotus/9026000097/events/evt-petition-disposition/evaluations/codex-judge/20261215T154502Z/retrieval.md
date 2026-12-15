Used the staged record, the committed statpack, and the following local lookups of the prediction-time statpack. All three identified build `eb6830084a187953fd58b91cb3c9125fc6775a7b`, with no alternative build. No corpus, CourtListener, or web lookup was made.

- `uv run --frozen --no-sync fedcourts statpack-at data/cases/scotus/9026000097/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline`
- `uv run --frozen --no-sync fedcourts statpack-at data/cases/scotus/9026000097/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/claude-baseline`
- `uv run --frozen --no-sync fedcourts statpack-at data/cases/scotus/9026000097/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline`
