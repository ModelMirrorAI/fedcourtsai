# Retrieval

No corpus query, CourtListener MCP lookup, or web search.

Beyond the provisioned inputs (event.yaml, outcome.json, the blinded candidates, `record/context.json`, the 2026-12-17 snapshot and summary):

- `uv run fedcourts statpack-at data/cases/scotus/9026000096/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline` (and the same for claude-baseline) — both resolved to build `ab6fb84c09a6` (landed 2026-08-15, no alternative). Read that build's `statpack.md` salience-band tables to check the candidates' quoted `federal` band figures; all three candidates' figures match it. codex-baseline ran in the same prediction run, so the same build was used for it.
