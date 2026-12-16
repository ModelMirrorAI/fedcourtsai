# Evaluator Retrieval Log (`gemini-judge`, `20261215T154502Z`)

- **Provisioned cell & record inputs read locally:**
  - `data/cases/scotus/9026000509/events/evt-petition-disposition/event.yaml`
  - `data/cases/scotus/9026000509/events/evt-petition-disposition/outcome.json`
  - `data/cases/scotus/9026000509/record/context.json`
  - `data/cases/scotus/9026000509/record/snapshots/2026-12-14.json`
  - `data/cases/scotus/9026000509/record/documents/questions-presented.txt`, `petition.txt`, and `appendix.txt`
  - `data/cases/scotus/9026000509/summaries/2026-12-14.md`
  - Blinded candidate bundles under `data/cases/scotus/9026000509/record/blinded/{claude-baseline,codex-baseline,gemini-baseline}/` (`prediction.json`, `reasoning.md`, `predicted_reasoning.md`, `retrieval.md`, `retrieval_log.json`)
- **Base-rate & prediction-time statpack verification (`fedcourts` CLI):**
  - `uv run fedcourts paths --court scotus --docket 9026000509 --event evt-petition-disposition --role evaluator`
  - `uv run fedcourts statpack-at data/cases/scotus/9026000509/record/blinded/<alias>/ --ref HEAD --out-dir /tmp/statpack-at/<alias>` for `claude-baseline`, `codex-baseline`, and `gemini-baseline` — reconstructed prediction-time statpack build `a0d62ae61654bc0a58a6437b888a34a2a248cb94` (`sha256:43224abac2bb0f0345ecf1f208a4c5c1229f4514030d2604ba6ab51a139bed19`, landed `2026-11-23T06:02:06+00:00`) and verified every candidate's cited base-rate figures against that build alongside committed `metrics/statpack.md`.
- **Corpus queries (`fedcourts query`):** None needed (no ranged corpus reads).
- **CourtListener MCP & web search calls:** None needed; all lower-court orders and docket facts required to verify the candidates' claims were present in the staged `appendix.txt`, `petition.txt`, `2026-12-14.json`, and `outcome.json`.
