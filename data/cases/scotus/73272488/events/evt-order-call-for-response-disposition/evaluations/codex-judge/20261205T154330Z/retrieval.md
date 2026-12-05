I consulted the provisioned record and the contemporaneous statpack. I ran these local commands.

- `uv run fedcourts statpack-at data/cases/scotus/73272488/record/blinded/gemini-baseline/ --ref origin/main`
- `uv run fedcourts statpack-at data/cases/scotus/73272488/record/blinded/codex-baseline/ --ref origin/main`
- `uv run fedcourts statpack-at data/cases/scotus/73272488/record/blinded/claude-baseline/ --ref origin/main`

All three resolved to build `7bcde3b105cb212283905eda17b827efc188e80c`, with no alternative build. I read `metrics/statpack.md` and the prior-Term baseline denominators in `metrics/statpack.json` at that commit using `git show`. These lookups read local statpack history. I made no corpus queries, CourtListener requests or web searches.
