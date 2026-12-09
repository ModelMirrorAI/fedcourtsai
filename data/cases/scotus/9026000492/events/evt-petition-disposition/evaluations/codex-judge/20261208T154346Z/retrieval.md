Checked the historical statpack for each candidate using the following local commands.

- `uv run fedcourts statpack-at data/cases/scotus/9026000492/record/blinded/claude-baseline --ref origin/main`
- `uv run fedcourts statpack-at data/cases/scotus/9026000492/record/blinded/gemini-baseline --ref origin/main`
- `uv run fedcourts statpack-at data/cases/scotus/9026000492/record/blinded/codex-baseline --ref origin/main`

All three resolved to build `7ea07eba62d321e1f52ef4712b1dfecf7cda8ede` with no alternative. Read the relevant tables using `git show 7ea07eba62d321e1f52ef4712b1dfecf7cda8ede:metrics/statpack.md`. No corpus, CourtListener, or web lookups were made.
