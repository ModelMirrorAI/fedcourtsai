# Evaluator Retrieval Log — `scotus/9026000109` (`evt-order-relist-disposition`)

- Read provisioned cell and record files under `data/cases/scotus/9026000109/`:
  - `events/evt-order-relist-disposition/event.yaml` and `outcome.json`
  - `record/context.json`, `record/snapshots/2026-12-17.json`, and `record/documents/` (`documents.json`, `questions-presented.txt`, `petition.txt`, `brief-in-opposition.txt`, `cert-reply.txt`, `appendix.txt`)
  - Blinded candidate packages under `record/blinded/gemini-baseline/`, `record/blinded/codex-baseline/`, and `record/blinded/claude-baseline/` (`prediction.json`, `reasoning.md`, `predicted_reasoning.md`, `retrieval.md`, `retrieval_log.json`)
- Read `metrics/statpack.md` and reconstructed each candidate's prediction-time statpack build (`17af8b835a9e`, `sha256:2b5675e96b1ab1ce0cc5be1239376484033d1384e31c6becac07bf2416bc3dd5`) into `/tmp/statpack-at/<alias>` via `uv run fedcourts statpack-at` to verify every base-rate and conditional-slice figure cited by the candidates against the exact statpack build in force on `2026-12-07`.
- Ran `uv run fedcourts paths --role evaluator --court scotus --docket 9026000109 --event evt-order-relist-disposition` to confirm cell path conventions.
- No external CourtListener MCP queries, web searches, or `fedcourts query` database lookups were needed because the provisioned briefs, appendix, snapshot, outcome, and reconstructed statpack settled every factual, procedural, and base-rate claim under review.
