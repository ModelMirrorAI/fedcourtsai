# Retrieval

- No corpus query (`fedcourts query` / `open-events`), no CourtListener MCP call, no web search.
- `metrics/statpack.md`, "The merits docket (granted cases)" section, read for the committed counts.
- `uv run fedcourts statpack-at data/cases/scotus/73278510/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline` — resolved build `ab6fb84c09a6` (landed 2026-08-15, `alternative_sha` null); read its merits table to check the candidates' quoted base-rate figures. It reads the statpack's own history only.
- Otherwise only the provisioned inputs: `event.yaml`, `outcome.json`, `record/blinded/<alias>/`, `record/opinion/writings.json` and the two staged writings.
