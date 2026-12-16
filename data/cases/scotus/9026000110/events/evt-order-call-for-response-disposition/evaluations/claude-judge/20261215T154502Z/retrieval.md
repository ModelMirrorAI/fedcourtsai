# Retrieval log

- No corpus queries (`fedcourts query` / `open-events`), no CourtListener MCP calls, no web searches.
- Read the committed `metrics/statpack.md` (amicus, CVSG and salience-band tables) to check candidates' quoted figures.
- `uv run fedcourts statpack-at data/cases/scotus/9026000110/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline`, and the same for `gemini-baseline`. Both resolved to build `7ea07eba62d3` (landed 2026-11-16, `alternative_sha` null). I graded codex-baseline's and gemini-baseline's base-rate figures against that build, not the committed pack.
- Everything else came from the provisioned inputs: `event.yaml`, `outcome.json`, `record/context.json`, `record/snapshots/2026-12-14.json`, the case summary of 2026-12-14, and the blinded candidate directories.
