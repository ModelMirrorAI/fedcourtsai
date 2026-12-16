No corpus, CourtListener or web lookups. I checked the provisioned filings, docket, blinded materials and committed statpack. I recovered the prediction-time statpack from local repository history with these commands.

- `uv run fedcourts statpack-at data/cases/scotus/73500261/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline`
- `uv run fedcourts statpack-at data/cases/scotus/73500261/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline`
- `uv run fedcourts statpack-at data/cases/scotus/73500261/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/claude-baseline`

All three resolved to build `7bcde3b105cb212283905eda17b827efc188e80c` for the October 29 run, with no alternative build.
