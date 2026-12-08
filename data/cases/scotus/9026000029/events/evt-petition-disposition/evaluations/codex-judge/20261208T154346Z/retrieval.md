I checked the candidate-era statpack against the local `origin/main` history with these commands.

- `uv run fedcourts statpack-at data/cases/scotus/9026000029/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline`
- `uv run fedcourts statpack-at data/cases/scotus/9026000029/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline`
- `uv run fedcourts statpack-at data/cases/scotus/9026000029/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/claude-baseline`

All three resolved to build `7bcde3b105cb212283905eda17b827efc188e80c` with no alternative build. The remaining evidence came from the provisioned record. No corpus, CourtListener or web queries were made.
