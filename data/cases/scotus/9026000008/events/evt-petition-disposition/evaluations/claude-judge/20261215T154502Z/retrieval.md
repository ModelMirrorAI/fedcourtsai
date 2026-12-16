# Retrieval

No corpus query, CourtListener lookup or web search.

- `uv run fedcourts statpack-at data/cases/scotus/9026000008/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline` rebuilt the statpack the candidates were placed against (build `ca0c9e1a49e2`, digest `sha256:9da7dbfa464075bfc7fab6e6b641ec9060684cd53259a76380a32823adf6f653`, `alternative_sha` null). All three candidates carry the same digest, so I graded their base-rate figures against that one build. It printed no `ranged corpus reads` line.
- Everything else came from the provisioned inputs: the event and outcome files, `record/context.json`, the 2026-12-14 snapshot, the staged documents, and the three blinded candidate directories.
