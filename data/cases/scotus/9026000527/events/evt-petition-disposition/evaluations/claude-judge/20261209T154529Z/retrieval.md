# Retrieval

- No corpus query, CourtListener MCP lookup or web search.
- `uv run fedcourts statpack-at data/cases/scotus/9026000527/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline` — rebuilt the statpack the candidates were placed against (build `eb2335247f8a`, digest `sha256:25e503d6…5e55e2`, `alternative_sha` null; all three candidates carry the same frozen digest) to check their quoted base-rate cuts. Reads only the statpack's history; no `ranged corpus reads` line.
- Otherwise only the provisioned inputs: event, outcome, `record/context.json`, the 2026-12-07 snapshot, the petition and questions presented, the case summary, and the three blinded candidates.
