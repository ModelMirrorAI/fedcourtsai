Checked the committed `metrics/statpack.md` and used the following local commands to identify the historical statpack for the October 8 predictions.

- `uv run fedcourts statpack-at data/cases/scotus/73279966/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline`
- `uv run fedcourts statpack-at data/cases/scotus/73279966/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline`
- `uv run fedcourts statpack-at data/cases/scotus/73279966/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/claude-baseline`

All three resolved to build `1c4f550b7b758c0f5dbb4d505b8159cd8e93fee5` with no alternative build. I used its sal-v4 per-Term and paid CVSG tables. All case facts came from the provisioned record. There were no corpus, CourtListener or web lookups.
