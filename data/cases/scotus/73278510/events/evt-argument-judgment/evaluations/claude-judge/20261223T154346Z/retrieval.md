# Retrieval log

No corpus query, CourtListener MCP lookup or web search was made. Beyond the provisioned inputs (event, outcome, `record/context.json`, the three blinded candidates, and the staged writings under `record/opinion/writings/`), I consulted:

- `metrics/statpack.md` (committed) — the merits-docket section, to read which pool the stamp will draw on.
- `uv run fedcourts statpack-at data/cases/scotus/73278510/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline` — resolved build `d10986950e33` (landed 2026-10-27, no alternative), the pack in force for the candidates' shared run id; used to check each candidate's quoted base-rate figures. No `ranged corpus reads` line (not a corpus query).
- `src/fedcourtsai/pipeline/evaluate.py` — the `vote_accuracy` definition, to match it.
