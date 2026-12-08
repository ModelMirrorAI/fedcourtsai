I checked the candidates’ historical base-rate references against the committed statpack history. Each command returned build `eb6830084a18` and possible alternative `886549a3ac32`. Both builds’ sal-v4 tables agree on the pre-2025 baseline-band figures.

- `uv run fedcourts statpack-at data/cases/scotus/73539054/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline`
- `uv run fedcourts statpack-at data/cases/scotus/73539054/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline`
- `uv run fedcourts statpack-at data/cases/scotus/73539054/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/claude-baseline`

Case facts came from the provisioned outcome, docket and briefing. There were no corpus, CourtListener or web lookups.
