# Retrieval log

- No `fedcourts query` / `open-events` corpus lookups, no CourtListener MCP calls, no web searches.
- `uv run fedcourts statpack-at data/cases/scotus/9026000061/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline` — resolved build `7bcde3b105cb` (landed 2026-10-28, run id taken from the document, no recorded digest, no alternative build). Read its `statpack.md` band table (sal-v4) to check the candidates' quoted anchor figures. All three candidates share the prediction run id, so this one build was used for all three.
- Otherwise only the provisioned inputs: the event, outcome, `record/context.json`, the 2026-12-07 snapshot, the staged petition, appendix and brief in opposition (searched for specific passages), and the three blinded candidate directories.
