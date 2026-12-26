# Retrieval log

No corpus query, CourtListener MCP lookup or web search.

Beyond the provisioned inputs I read the committed `metrics/statpack.md` (merits section) and ran one statpack rebuild to check candidates' base-rate figures against the build they were placed against:

- `uv run fedcourts statpack-at data/cases/scotus/73278510/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline` → build d10986950e33 (landed 2026-10-27), `alternative_sha` null. No `ranged corpus reads` line (it reads the statpack's git history only). All three candidates ran under the same run id, so I used this one build for all three.

I also read `src/fedcourtsai/pipeline/evaluate.py` (`vote_accuracy`) to match its definition.
