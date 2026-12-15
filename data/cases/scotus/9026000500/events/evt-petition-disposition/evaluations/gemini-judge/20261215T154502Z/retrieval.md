# Evaluator Retrieval Log — `scotus/9026000500` (`evt-petition-disposition`, `gemini-judge`, `20261215T154502Z`)

## 1. Provisioned Workspace & Case Artifacts Inspected
- Prompt and schemas: `.github/prompts/evaluate.md`, `schemas/evaluation.schema.json`, `schemas/agent_flags.schema.json`, `schemas/agent_tooling.schema.json`.
- Event and outcome records: `data/cases/scotus/9026000500/events/evt-petition-disposition/event.yaml`, `data/cases/scotus/9026000500/events/evt-petition-disposition/outcome.json`.
- Case record and filings: `data/cases/scotus/9026000500/record/context.json`, `data/cases/scotus/9026000500/record/snapshots/2026-12-14.json`, `data/cases/scotus/9026000500/record/documents/documents.json`, `data/cases/scotus/9026000500/record/documents/questions-presented.txt`, `data/cases/scotus/9026000500/record/documents/petition.txt`, `data/cases/scotus/9026000500/record/documents/appendix.txt`.
- Current statpack: `metrics/statpack.md`.
- Blinded candidate bundles (`claude-baseline`, `gemini-baseline`, `codex-baseline`): `prediction.json`, `reasoning.md`, `predicted_reasoning.md`, `retrieval.md`, and `retrieval_log.json` under `data/cases/scotus/9026000500/record/blinded/<alias>/`.

## 2. Historical Statpack Reconstruction (`fedcourts statpack-at`)
- Executed `uv run fedcourts statpack-at data/cases/scotus/9026000500/record/blinded/<alias>/ --ref origin/main --out-dir /tmp/statpack-at/<alias>` for `claude-baseline`, `gemini-baseline`, and `codex-baseline`.
- All three resolved to commit `81baa3c7cb093f88431da08b341dd98cb21298a7` (`landed_at: 2026-12-01T21:04:57+00:00`, `digest: sha256:76409158d6699efccd41f2a12dc63b157ef05e500bece67d03a42949643cfa5e`).
- Used `/tmp/statpack-at/claude-baseline/statpack.md` to verify the exact contemporary counts and tables cited by all three candidates (`ca4` `n = 3,287`, zero-relist bucket `n = 10,328` of `13,840`, zero-amicus paid table `n = 11,215`, CVSG table `166` of `13,840`, and the `sal-v9` rendered segment table).

## 3. Corpus Query CLI, CourtListener MCP, and Web Search
- `fedcourts query`: Not used (`used_corpus_query: false`); the provisioned appendix (`App. 1a–56a`), petition, candidates' logged retrieval outputs, and `fedcourts statpack-at` were sufficient to verify all cited facts, holdings, and base-rate counts.
- CourtListener MCP: None called.
- Web search: None called.
