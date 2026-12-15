# Retrieval log (evaluator)

- Provisioned inputs only for case facts: `event.yaml`, `outcome.json`, `record/context.json`, `record/snapshots/2026-12-14.json`, `record/documents/` (questions presented; the combined briefs in opposition, including the United States' Oct 28 brief; the cert reply, grepped), and each `record/blinded/<alias>/` directory (prediction, reasoning, forecast, retrieval note, retrieval log).
- `uv run fedcourts statpack-at data/cases/scotus/9026000170/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline` — resolved build 1c4f550b7b75 (landed 2026-09-28, `alternative_sha` null); read the salience-band per-Term table from that build's `statpack.md` to check the candidates' anchor figures. All three candidates share the same prediction run id, so the one build serves all three.
- No `fedcourts query` / `open-events`, no CourtListener MCP lookup, no web search. Nothing under `data/qp-topics/` was read.
