# Retrieval

I checked the statpack in force when each forecast was made using the following local commands.

- `uv run fedcourts statpack-at data/cases/scotus/73277388/record/blinded/gemini-baseline --ref origin/main`
- `uv run fedcourts statpack-at data/cases/scotus/73277388/record/blinded/claude-baseline --ref origin/main`
- `uv run fedcourts statpack-at data/cases/scotus/73277388/record/blinded/codex-baseline --ref origin/main`

All three resolved to `7bcde3b105cb212283905eda17b827efc188e80c`, with no alternative build. I checked the salience and amicus tables with `git show 7bcde3b105cb212283905eda17b827efc188e80c:metrics/statpack.md`. The case evidence came from the provisioned record. I made no corpus, CourtListener or web queries.
