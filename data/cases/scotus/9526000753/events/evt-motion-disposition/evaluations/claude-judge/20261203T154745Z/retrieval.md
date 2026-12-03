# Retrieval log

- `uv run fedcourts statpack-at data/cases/scotus/9526000753/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/claude-baseline` — resolved the candidates' shared `statpack_digest` (`sha256:fd566345…`) to build `b64a740008f6` (landed 2026-11-30T06:08Z, `alternative_sha` null). All three candidates froze the same digest, so this one build served for all; I read its interim applicant-class table and per-Term `applicant_cuts`.
- Provisioned inputs only otherwise: `event.yaml`, `outcome.json`, `record/context.json`, `record/snapshots/2026-12-03.json`, `record/documents/application.txt` and the head of `application-response.txt`, and each `record/blinded/<alias>/` directory.

No corpus query, no CourtListener MCP lookup, no web search.
